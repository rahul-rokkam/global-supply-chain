"""B02: write the raw source-system exports (what each system would send), not finished tables.

Usage:  .venv/bin/python data_gen/export_raw.py      (writes data_gen/build/landing/ and data_gen/build/holdback/)
        GSC_DEMO_TODAY=YYYY-MM-DD to pin the demo date (default: today)

Design: BACKEND_PLAN.md section 3. generate.py remains the single story model (seeded, unchanged numbers); this
module only re-shapes it into source-system files and plants mess with its own RNG (SEED + 2), so the clean
records and the hero numbers are untouched. Planted counts are written to build/planted.json.

Not exported (computed downstream): milestone_impact, part_spec_extract, part_equivalence*, the supplier_emails
x_*/category/priority fields, documents.text, ontology_*, po on_time/days_late, inventory transferable,
parts single_source/long_lead.
"""
from __future__ import annotations

import csv
import json
import shutil
from datetime import date, datetime, timedelta
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

import numpy as np
import pandas as pd

import config as C
import decoys as DC
import generate as G
import make_delay_notice
import make_docs

BUILD = Path(__file__).resolve().parent / "build"
LAND = BUILD / "landing"
HOLD = BUILD / "holdback"
rng = np.random.default_rng(C.SEED + 2)  # mess and noise only; never the story RNG
T = C.TODAY
D = timedelta
planted: dict[str, object] = {}

HERO_SUPS = {C.LATE_SUPPLIER_ID, C.NEW_SUPPLIER_ID}
PROTECTED_PARTS = set(G.planted_ids) | {x["part_id"] for x in DC.NEW_DECOYS}
PROTECTED_POS = {C.HERO_PO, "4501-19734", "4501-23401", "4501-23402", "4501-23410", "4501-23411"}
PLANT = {"VANGUARD-GPI": "HU01", "TALON-SR": "TU01", "ORION-TRK": "DE01", "KESTREL-CM": "OR01",
         "RAMPART-AD": "AN01", "CINDER-SRM": "OG01"}


# ---------------------------------------------------------------- helpers
def lifnr(sid: str) -> str:
    """SAP vendor number. Conform rule (pipeline): supplier_id = 'SUP-' || lpad(int(LIFNR) - 100000, 4, '0')."""
    return f"{100000 + int(sid[4:]):010d}"


def _d(x):
    if x is None or (isinstance(x, float) and np.isnan(x)) or x is pd.NaT:
        return None
    if isinstance(x, pd.Timestamp):
        return x.date()
    return x


def sap_date(x) -> str:
    x = _d(x)
    return "" if x is None else x.strftime("%Y%m%d")


def iso(x) -> str:
    x = _d(x)
    return "" if x is None else x.isoformat()


def b(x) -> str:  # SAP checkbox
    return "X" if bool(x) else ""


def write_csv(path: Path, rows: list[dict], sep: str = ","):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), delimiter=sep)
        w.writeheader()
        w.writerows(rows)


def write_jsonl(path: Path, rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r, default=str) + "\n")


def manifest(path: Path, data_file: str, rows: list[dict], qty_col: str):
    path.write_text(json.dumps({"file": data_file, "record_count": len(rows),
                                "control_total_qty": float(sum(float(r[qty_col] or 0) for r in rows)),
                                "generated_at": f"{T}T23:30:00"}, indent=2))


def ym(x) -> str:
    return _d(x).strftime("%Y%m")


# ---------------------------------------------------------------- SAP: projects, vendors, material valuation
def export_sap_master():
    rows = [dict(PSPID=p.program_id, POST1=p.description, KUNNR_NAME=p.customer, ZZCONTRACT_TYPE=p.contract_type,
                 ZZPHASE=p.phase, WERKS=PLANT[p.program_id], ZZSITE=p.site, ZZPM_NAME=p.program_manager,
                 ZZCONTRACT_VALUE=int(p.contract_value_usd)) for p in G.programs.itertuples()]
    write_csv(LAND / "sap/programs/PROJ_full.csv", rows)

    vend = [dict(LIFNR=lifnr(s.supplier_id), NAME1=s.supplier_name, ORT01=s.hq_city, REGIO=s.hq_state, LAND1="US",
                 ZZCAGE=s.cage_code, ZZDUNS=s.duns, SPERR="" if s.status == "Active" else "X",
                 ZZAS9100=b(s.as9100_certified), ZZITAR=b(s.itar_registered), ZZSMALLBUS=b(s.small_business),
                 ZZCOMMODITY=s.commodity_focus) for s in G.suppliers.itertuples()]
    write_csv(LAND / f"sap/vendors/LFA1_full_{T:%Y%m%d}.csv", vend, sep=";")
    # Delta file a day later: 15 non-hero vendors moved HQ city (latest file wins in silver).
    pool = [v for v in vend if int(v["LIFNR"]) - 100000 not in (117, 42)]
    idx = rng.choice(len(pool), 15, replace=False)
    delta = [{**pool[i], "ORT01": pool[i]["ORT01"] + " (Relocated)"} for i in sorted(idx)]
    write_csv(LAND / f"sap/vendors/LFA1_delta_{T + D(days=1):%Y%m%d}.csv", delta, sep=";")
    planted["vendor_delta_rows"] = len(delta)

    mbew = [dict(MATNR=p.part_number, BWKEY=PLANT[p.program_id], STPRS=p.unit_cost_usd) for p in G.parts.itertuples()]
    mbew += [dict(MATNR=x["part_number"], BWKEY=PLANT[x["program_id"]], STPRS=x["unit_cost_usd"]) for x in DC.NEW_DECOYS]
    write_csv(LAND / "sap/material/MBEW_full.csv", mbew, sep=";")


# ---------------------------------------------------------------- SAP: purchasing + goods receipts
def export_sap_po():
    parts = G.parts.set_index("part_id")
    po = G.po.copy()
    # Fix a legacy collision: four random lines reused the planted Lot 2/3 PO numbers. Renumber the random ones.
    clash = po.po_number.isin(PROTECTED_POS) & ~po.supplier_id.isin(HERO_SUPS) & (po.po_number != "4501-19734")
    po.loc[clash, "po_number"] = [f"4507-{k + 1:05d}" for k in range(int(clash.sum()))]
    planted["fixed_legacy_po_number_collisions"] = int(clash.sum())
    lines, receipts = [], []
    for r in po.itertuples():
        matnr = parts.loc[r.part_id, "part_number"]
        lines.append(dict(EBELN=r.po_number, EBELP=f"{int(r.po_line):05d}", MATNR=matnr, LIFNR=lifnr(r.supplier_id),
                          PS_PSP_PNR=f"{r.program_id}.01", MENGE=int(r.quantity), NETPR=float(r.unit_price_usd),
                          BEDAT=sap_date(r.order_date), EINDT=sap_date(r.promise_date),
                          ZZ_REV_EINDT=sap_date(r.revised_promise_date),
                          ZZ_STATUS=r.status if str(r.status).startswith("Open -") else "", TXZ01=r.line_text,
                          _protected=r.po_number in PROTECTED_POS or r.supplier_id in HERO_SUPS))
        if _d(r.receipt_date) is not None:
            receipts.append(dict(MBLNR=f"50{len(receipts) + 1:08d}", MJAHR=_d(r.receipt_date).year, BWART="101",
                                 EBELN=r.po_number, EBELP=f"{int(r.po_line):05d}", MATNR=matnr,
                                 BUDAT=sap_date(r.receipt_date), MENGE=int(r.quantity),
                                 _protected=r.supplier_id in HERO_SUPS))

    # Mess 1: trailing spaces / lower case on ~2% of non-protected lines (MATNR and TXZ01).
    n_ws = 0
    for ln in lines:
        if not ln["_protected"] and rng.random() < 0.02:
            ln["MATNR"] = ln["MATNR"].lower() + "  "
            ln["TXZ01"] = ln["TXZ01"] + "   "
            n_ws += 1
    planted["po_whitespace_case_rows"] = n_ws

    # Mess 2: extra bad lines (new PO numbers, never part of the clean data): missing promise date, bad quantity.
    unprot = [ln for ln in lines if not ln["_protected"]]
    bad = []
    for k, i in enumerate(rng.choice(len(unprot), 92, replace=False)):
        src = dict(unprot[i])
        src["EBELN"] = f"4509-{k + 1:05d}"
        if k < 80:
            src["EINDT"] = ""
        else:
            src["MENGE"] = int(rng.choice([0, -1, -5]))
        bad.append(src)
    lines += bad
    planted["po_missing_promise_date"] = 80
    planted["po_bad_quantity"] = 12

    # Group by order month; mess 3: re-sent month (160 lines of month M repeated in month M+1's file).
    by_month: dict[str, list[dict]] = {}
    for ln in lines:
        by_month.setdefault(ln["BEDAT"][:6], []).append(ln)
    months = sorted(by_month)
    m_resend = months[-7]
    m_next = months[months.index(m_resend) + 1]
    pool = [ln for ln in by_month[m_resend] if not ln["_protected"] and not ln["EBELN"].startswith("4509")]
    dup = [pool[i] for i in sorted(rng.choice(len(pool), 160, replace=False))]
    by_month[m_next] = by_month[m_next] + dup
    planted["po_duplicate_lines"] = {"count": 160, "first_sent": m_resend, "resent_in": m_next}

    for m in months:
        rows = [{k: v for k, v in ln.items() if not k.startswith("_")} for ln in by_month[m]]
        folder = LAND / f"sap/po/{m}"
        write_csv(folder / f"EKPO_{m}.csv", rows)
        manifest(folder / f"MANIFEST_EKPO_{m}.json", f"EKPO_{m}.csv", rows, "MENGE")
    planted["po_files"] = len(months)

    # Goods receipts by posting month, plus 20 orphan receipts; one month's second batch arrives late (holdback).
    orphans = []
    for k in range(20):
        r0 = receipts[int(rng.integers(len(receipts)))]
        orphans.append({**r0, "MBLNR": f"59{k + 1:08d}", "EBELN": f"4508-{k + 1:05d}", "_protected": False})
    receipts += orphans
    planted["gr_orphan_receipts"] = 20
    gr_month: dict[str, list[dict]] = {}
    for r in receipts:
        gr_month.setdefault(r["BUDAT"][:6], []).append(r)
    gmonths = sorted(gr_month)
    m_late = gmonths[-4]
    for m in gmonths:
        rows = gr_month[m]
        main = [x for x in rows if not (m == m_late and not x["_protected"] and int(x["MBLNR"][-1]) % 2 == 0)]
        late = [x for x in rows if x not in main]
        clean = lambda xs: [{k: v for k, v in x.items() if not k.startswith("_")} for x in xs]
        folder = LAND / f"sap/gr/{m}"
        write_csv(folder / f"MSEG_{m}.csv", clean(main))
        if late:
            write_csv(HOLD / f"sap/gr/{m}/MSEG_{m}_2.csv", clean(late))
        manifest(folder / f"MANIFEST_MSEG_{m}.json", f"MSEG_{m}.csv + MSEG_{m}_2.csv" if late else f"MSEG_{m}.csv",
                 clean(rows), "MENGE")
        if late:
            planted["gr_late_file"] = {"month": m, "rows": len(late), "held_back": f"holdback/sap/gr/{m}/MSEG_{m}_2.csv"}
    planted["gr_files"] = len(gmonths)


# ---------------------------------------------------------------- SAP: stock + reservations
def export_sap_stock():
    inv = G.inventory
    mard, resb = [], []
    decoy_old = {"PRT-KCM-0047", "PRT-RAD-0066"}
    for r in inv.itertuples():
        w = PLANT[r.program_id]
        mard.append(dict(MATNR=r.part_number, WERKS=w, LGORT=r.storage_location, LABST=int(r.qty_on_hand)))
        if int(r.qty_allocated) > 0:
            if r.part_id == C.DONOR_PART_ID:
                aufnr, bdter = r.allocated_wo, _d(r.need_date)
            elif r.part_id in decoy_old:
                aufnr, bdter = f"WO-{r.program_id[:3]}-{4000 + len(resb)}", T + D(days=200)
            else:
                aufnr, bdter = f"WO-{r.program_id[:3]}-{4000 + len(resb)}", T + D(days=int(rng.integers(15, 420)))
            resb.append(dict(RSNUM=f"{9000000 + len(resb)}", RSPOS="0001", MATNR=r.part_number, WERKS=w,
                             LGORT=r.storage_location, BDMNG=int(r.qty_allocated), AUFNR=aufnr, BDTER=sap_date(bdter)))
    for x in DC.NEW_DECOYS:
        mard.append(dict(MATNR=x["part_number"], WERKS=PLANT[x["program_id"]], LGORT=f"{x['program_id'][:3]}-STORES-3",
                         LABST=x["qty_on_hand"]))
    write_csv(LAND / f"sap/stock/MARD_{T:%Y%m%d}.csv", mard, sep=";")
    write_csv(LAND / f"sap/stock/RESB_{T:%Y%m%d}.csv", resb, sep=";")


# ---------------------------------------------------------------- Teamcenter PLM
def export_plm():
    sup = G.suppliers.set_index("supplier_id")
    by_comm = G.suppliers[~G.suppliers.supplier_id.isin(HERO_SUPS)].groupby("commodity_focus")["supplier_id"].apply(list)
    # Mess: 3 non-hero suppliers carry a superseded CAGE in PLM (resolved through the supersession file).
    old_cage_sups = list(rng.choice(sorted(set(G.parts.primary_supplier_id) - HERO_SUPS), 3, replace=False))
    supersession, old_cage = [], {}
    for s in old_cage_sups:
        oc = "0" + sup.loc[s, "cage_code"][1:]
        old_cage[s] = oc
        supersession.append(dict(old_cage=oc, new_cage=sup.loc[s, "cage_code"], effective=iso(T - D(days=400)),
                                 reason="CAGE reassigned after facility move"))
    write_jsonl(LAND / "plm/cage_supersession/cage_supersession.jsonl", supersession)
    planted["plm_superseded_cage_suppliers"] = len(old_cage_sups)

    items, n_pn = [], 0
    for p in G.parts.itertuples():
        cage = old_cage.get(p.primary_supplier_id, sup.loc[p.primary_supplier_id, "cage_code"])
        mpn = p.supplier_part_number
        if p.part_id not in PROTECTED_PARTS and rng.random() < 0.05:
            mpn = (mpn.lower() if rng.random() < 0.5 else f" {mpn} ")
            n_pn += 1
        avl = [dict(cage=cage, mfr_part_number=mpn, status="Approved", preferred=True)]
        if not p.single_source:
            alt = by_comm[p.commodity][int(rng.integers(len(by_comm[p.commodity])))]
            if alt == p.primary_supplier_id:
                alt = by_comm[p.commodity][0] if by_comm[p.commodity][0] != alt else by_comm[p.commodity][1]
            avl.append(dict(cage=sup.loc[alt, "cage_code"], mfr_part_number=f"{rng.integers(100, 9999)}-A",
                            status="Approved", preferred=False))
        items.append(dict(item_id=p.part_id, item_revision="B", part_number=p.part_number, object_name=p.nomenclature,
                          commodity=p.commodity, owning_program=p.program_id, lead_time_wk=int(p.lead_time_weeks),
                          nsn=p.nsn if isinstance(p.nsn, str) else None,
                          scd_ref=p.scd_number if isinstance(p.scd_number, str) else None,
                          export_control=p.export_control, avl=avl, last_modified=f"{T - D(days=3)}T18:00:00Z"))
    for x in DC.NEW_DECOYS:
        items.append(dict(item_id=x["part_id"], item_revision="A", part_number=x["part_number"], object_name=x["nomenclature"],
                          commodity="Inertial & GNC", owning_program=x["program_id"], lead_time_wk=x["lead_time_weeks"],
                          nsn=None, scd_ref=None, export_control="ITAR",
                          avl=[dict(cage=x["cage"], mfr_part_number=x["supplier_part_number"], status="Approved", preferred=True)],
                          last_modified=f"{T - D(days=3)}T18:00:00Z"))
    write_jsonl(LAND / f"plm/items/items_{T:%Y%m%d}.jsonl", items)
    planted["plm_mfr_pn_format_noise"] = n_pn

    # The two new decoys' suppliers are not in SAP: they reach the vendor master through a PLM-only supplier list.
    write_jsonl(LAND / "plm/external_suppliers/external_suppliers.jsonl",
                [dict(cage=x["cage"], name=x["supplier_name"], status="Approved (PLM only, no SAP vendor)") for x in DC.NEW_DECOYS])

    bom = [dict(assembly_id=a.assembly_id, assembly_name=a.assembly_name,
                parent_assembly_id=a.parent_assembly_id if isinstance(a.parent_assembly_id, str) else None,
                owning_program=a.program_id) for a in G.assemblies.itertuples()]
    write_jsonl(LAND / "plm/bom/assemblies.jsonl", bom)

    ecns = [dict(ecn_id="ECN-24-0319", approved_on=iso(G.d("2024-09-12")), change_class="II", affected_scd=C.SCD,
                 title=f"Add second approved source to SCD {C.SCD}", doc_id="DOC-ECN-0319")]
    pool = G.parts[~G.parts.part_id.isin(PROTECTED_PARTS)]
    for k in range(39):
        p = pool.iloc[int(rng.integers(len(pool)))]
        ecns.append(dict(ecn_id=f"ECN-{rng.choice([24, 25, 26])}-{1000 + k}", approved_on=iso(T - D(days=int(rng.integers(30, 800)))),
                         change_class=str(rng.choice(["I", "II"], p=[0.2, 0.8])), affected_scd=None,
                         title=str(rng.choice(["Revise drawing note", "Update finish callout", "Correct tolerance stack",
                                               "Add marking requirement", "Revise test fixture reference"])) + f" ({p.part_number})",
                         doc_id=None))
    write_jsonl(LAND / "plm/ecn/ecn_events.jsonl", ecns)
    planted["plm_ecns"] = len(ecns)


# ---------------------------------------------------------------- documents (PDFs + PLM registry)
def export_docs():
    out = LAND / "docs"
    out.mkdir(parents=True, exist_ok=True)
    make_docs.OUT = out
    make_docs.main()
    make_delay_notice.main(out / "Corvane_Delay_Notice_4501-22817.pdf")
    shutil.copy(Path(__file__).resolve().parents[1] / "assets" / "Brightwater_NU-30B_Datasheet.pdf", out)

    parts, sups = G.parts.set_index("part_id"), G.suppliers.set_index("supplier_id")
    vp = lambda f: f"{C.LANDING_PATH}/docs/{f}"
    reg = [
        dict(doc_id="DOC-DS-NU30B", doc_type="Supplier datasheet (PDF)", program_id=C.DONOR_PROGRAM, part_id=C.DONOR_PART_ID,
             title="Brightwater Inertial NU-30B Navigation Unit Datasheet, Rev D", file_path=vp("Brightwater_NU-30B_Datasheet.pdf")),
        dict(doc_id="DOC-DS-CNVT7", doc_type="Supplier datasheet (PDF)", program_id=C.HERO_PROGRAM, part_id=C.HERO_PART_ID,
             title="Corvane Navigation CNV-T7-100 (IMU-T7) Datasheet, Rev B", file_path=vp("Corvane_CNV-T7-100_Datasheet.pdf")),
    ]
    for pid in ("PRT-KCM-0047", "PRT-RAD-0066"):
        p, s = parts.loc[pid], sups.loc[parts.loc[pid, "primary_supplier_id"]]
        f = f"{s.supplier_name.replace(' ', '_')}_{p.supplier_part_number}_Datasheet.pdf"
        reg.append(dict(doc_id=f"DOC-DS-{p.supplier_part_number}", doc_type="Supplier datasheet (PDF)", program_id=p.program_id,
                        part_id=pid, title=f"{s.supplier_name} {p.supplier_part_number} Datasheet", file_path=vp(f)))
    for x in DC.NEW_DECOYS:
        f = f"{x['supplier_name'].replace(' ', '_')}_{x['supplier_part_number']}_Datasheet.pdf"
        reg.append(dict(doc_id=f"DOC-DS-{x['supplier_part_number']}", doc_type="Supplier datasheet (PDF)", program_id=x["program_id"],
                        part_id=x["part_id"], title=f"{x['supplier_name']} {x['supplier_part_number']} Datasheet", file_path=vp(f)))
    reg += [
        dict(doc_id="DOC-ECN-0319", doc_type="Engineering change notice", program_id=None, part_id=None,
             title=f"ECN-24-0319: Add second approved source to SCD {C.SCD}", file_path=vp("ECN-24-0319.pdf")),
        dict(doc_id="DOC-FAI-NU30B", doc_type="First Article Inspection (AS9102)", program_id=C.DONOR_PROGRAM, part_id=C.DONOR_PART_ID,
             title="FAIR 25-0412: Brightwater NU-30B, TALON-SR", file_path=vp("FAIR-25-0412.pdf")),
        dict(doc_id="DOC-RCV-TSR-0724", doc_type="Receiving inspection record", program_id=C.DONOR_PROGRAM, part_id=C.DONOR_PART_ID,
             title="Receiving inspection: PO 4501-19734, 8x NU-30B", file_path=vp("RCV-TSR-0724.pdf")),
        dict(doc_id="DOC-DN-22817", doc_type="Supplier delay notice (PDF)", program_id=C.HERO_PROGRAM, part_id=C.HERO_PART_ID,
             title=f"Corvane delay notice, PO {C.HERO_PO}", file_path=vp("Corvane_Delay_Notice_4501-22817.pdf")),
    ]
    for r in reg:
        r["source_system"] = "PLM (Teamcenter) - document registry"
    write_jsonl(LAND / "plm/documents/documents.jsonl", reg)
    planted["pdf_documents"] = len(list(out.glob("*.pdf")))


# ---------------------------------------------------------------- MES + P6
def export_mes_p6():
    wos = G.work_orders.copy()
    mats = G.wo_materials.copy()
    deps = [dict(pred=r.predecessor, succ=r.successor, type="FS", lag=int(r.lag_days)) for r in G.dependencies.itertuples()]
    milestones = G.milestones.copy()
    # Noise: one 10-step build chain per other program, ending in its own milestone (never touches Lot 1).
    parts = G.parts
    extra_wo, extra_mat, extra_ms = [], [], []
    for prog in ["TALON-SR", "ORION-TRK", "KESTREL-CM", "RAMPART-AD", "CINDER-SRM"]:
        pre = prog[:3]
        start = T - D(days=int(rng.integers(20, 60)))
        prev = None
        pp = parts[parts.program_id == prog]
        for k in range(10):
            dur = int(rng.integers(3, 16))
            wid = f"WO-{pre}-{5100 + k}"
            fin = start + D(days=dur)
            extra_wo.append(dict(wo_id=wid, program_id=prog, assembly_id=None, wo_type=str(rng.choice(["Assembly", "Test", "Machining", "Inspection"])),
                                 description=f"{prog} build step {k + 1}", duration_days=dur, planned_start=start,
                                 planned_finish=fin, status="Complete" if fin < T else ("In work" if start <= T else "Planned")))
            extra_mat.append(dict(wo_id=wid, part_id=pp.iloc[int(rng.integers(len(pp)))].part_id, qty_required=int(rng.integers(1, 10)),
                                  material_status=str(rng.choice(["Kitted", "Issued", "Short - PO open"], p=[0.6, 0.3, 0.1]))))
            if prev:
                deps.append(dict(pred=prev, succ=wid, type="FS", lag=0))
            prev, start = wid, fin
        ms = f"MS-{pre}-B{int(rng.integers(2, 9))}"
        extra_ms.append(dict(milestone_id=ms, program_id=prog, milestone_name=f"{prog} build complete", due_date=start + D(days=int(rng.integers(5, 30))),
                             source_selection_factor=None, description=f"{prog} internal build milestone."))
        deps.append(dict(pred=prev, succ=ms, type="FS", lag=0))
    wos = pd.concat([wos, pd.DataFrame(extra_wo)], ignore_index=True)
    mats = pd.concat([mats, pd.DataFrame(extra_mat)], ignore_index=True)
    milestones = pd.concat([milestones, pd.DataFrame(extra_ms)], ignore_index=True)
    # B10: the customer's source selection decision, 46 days after demo_today (the app used to type this date in).
    # No logic ties, so it never moves the Lot 1 critical path. No RNG draws.
    milestones = pd.concat([milestones, pd.DataFrame([dict(
        milestone_id="MS-VGP-SSD", program_id=C.HERO_PROGRAM, milestone_name="Source selection decision (Missile Defense Agency)",
        due_date=T + D(days=46), source_selection_factor="Award decision",
        description="Customer source selection decision. Lot 1 production readiness is an evaluated factor.")])], ignore_index=True)
    planted["mes_noise_work_orders"] = len(extra_wo)

    pn = dict(zip(parts.part_id, parts.part_number))
    write_csv(LAND / f"mes/work_orders/WO_{T:%Y%m%d}.csv",
              [dict(WO_NO=r.wo_id, WO_TYPE=r.wo_type, ASSY=r.assembly_id if isinstance(r.assembly_id, str) else "", DESC=r.description,
                    DUR_D=int(r.duration_days), PLAN_START=iso(r.planned_start), PLAN_END=iso(r.planned_finish), STATUS=r.status,
                    PROGRAM=r.program_id) for r in wos.itertuples()])
    write_csv(LAND / f"mes/materials/WOMAT_{T:%Y%m%d}.csv",
              [dict(WO_NO=r.wo_id, PART=pn[r.part_id], QTY_REQ=int(r.qty_required), MAT_STATUS=r.material_status) for r in mats.itertuples()])

    # P6 XML export: activities (milestones, work orders, the PO receipt) and relationships.
    po = G.po.set_index("po_number")
    acts = []
    for r in milestones.itertuples():
        udf = "".join(f"<UDF Name={quoteattr(k)}>{escape(str(v))}</UDF>" for k, v in
                      (("SourceSelectionFactor", r.source_selection_factor), ("Description", r.description)) if isinstance(v, str))
        acts.append(f'  <Activity Id={quoteattr(r.milestone_id)} Type="FinishMilestone" WBS={quoteattr(r.program_id)}>'
                    f"<Name>{escape(r.milestone_name)}</Name><TargetFinish>{iso(r.due_date)}T17:00:00</TargetFinish>{udf}</Activity>")
    for r in wos.itertuples():
        acts.append(f'  <Activity Id={quoteattr(r.wo_id)} Type="TaskDependent" WBS={quoteattr(r.program_id)}>'
                    f"<Name>{escape(r.description)}</Name><Duration>{int(r.duration_days)}d</Duration>"
                    f"<PlannedStart>{iso(r.planned_start)}T08:00:00</PlannedStart><PlannedFinish>{iso(r.planned_finish)}T17:00:00</PlannedFinish></Activity>")
    hero = po.loc[C.HERO_PO]
    acts.append(f'  <Activity Id={quoteattr("PO " + C.HERO_PO)} Type="MaterialReceipt" WBS={quoteattr(C.HERO_PROGRAM)}>'
                f"<Name>IMU-T7 receipt, PO {C.HERO_PO}</Name><TargetFinish>{iso(hero.promise_date)}T17:00:00</TargetFinish></Activity>")
    rels = [f'  <Relationship Predecessor={quoteattr(x["pred"])} Successor={quoteattr(x["succ"])} Type="{x["type"]}" Lag="{x["lag"]}d"/>'
            for x in deps]
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           f'<P6Export Project="HDS-IMS" DataDate="{T}T06:00:00" ExportedBy="p6-integration">\n'
           "<Activities>\n" + "\n".join(acts) + "\n</Activities>\n<Relationships>\n" + "\n".join(rels) + "\n</Relationships>\n</P6Export>\n")
    (LAND / "p6").mkdir(parents=True, exist_ok=True)
    (LAND / f"p6/IMS_{T:%Y%m%d}.xml").write_text(xml)
    planted["p6_activities"], planted["p6_relationships"] = len(acts), len(rels)


# ---------------------------------------------------------------- QMS
def export_qms():
    parts, sup = G.parts.set_index("part_id"), G.suppliers.set_index("supplier_id")
    rows = [dict(NCR_NO=q.escape_id, DETECTED_ON=iso(q.detected_date), PART=parts.loc[q.part_id, "part_number"],
                 SUPPLIER_CAGE=sup.loc[q.supplier_id, "cage_code"], PROGRAM=q.program_id, SEVERITY=q.severity,
                 DISPOSITION=q.disposition, DESCRIPTION=q.description) for q in G.quality.itertuples()]
    by: dict[str, list] = {}
    for r in rows:
        by.setdefault(r["DETECTED_ON"][:7].replace("-", ""), []).append(r)
    for m, rs in by.items():
        write_csv(LAND / f"qms/NCR_{m}.csv", rs)


# ---------------------------------------------------------------- supplier portal / inbox
def export_inbox():
    def msg(mid, at, frm_name, frm_addr, subject, body, channel, vendor=None, attachments=()):
        return dict(message_id=mid, channel=channel, received_at=at.isoformat(timespec="minutes"),
                    from_={"name": frm_name, "address": frm_addr}, to=["vanguard-pm@halcyon-defense.example"],
                    subject=subject, body_text=body, portal_vendor_lifnr=lifnr(vendor) if vendor else None,
                    attachments=list(attachments))

    out, truth = [], []
    parts_by_pn = G.parts.set_index("part_number")
    # B05 eval truth for the 4 authored messages: only what the subject and body actually state.
    AUTHORED_TRUTH = {
        "EM-1001": dict(category="Supplier delay notice", priority="Critical", po_number=C.HERO_PO,
                        supplier_part_number="CNV-T7-100", original_ship_date=iso(G.IMU_PROMISE),
                        revised_ship_date=iso(G.new_date), expedite_possible="No", expedite_recovery_days=4,
                        root_cause_stated=True),
        "EM-1002": dict(category="Advance ship notice", priority="Normal", po_number=None, supplier_part_number=None,
                        original_ship_date=None, revised_ship_date=None, expedite_possible="Not stated",
                        expedite_recovery_days=None, root_cause_stated=False),
        "EM-1003": dict(category="Quality document", priority="Normal", po_number=None, supplier_part_number=None,
                        original_ship_date=None, revised_ship_date=None, expedite_possible="Not stated",
                        expedite_recovery_days=None, root_cause_stated=False),
        "EM-1004": dict(category="Commercial notice", priority="Low", po_number=None, supplier_part_number=None,
                        original_ship_date=None, revised_ship_date=None, expedite_possible="Not stated",
                        expedite_recovery_days=None, root_cause_stated=False),
    }
    for e in G.emails.itertuples():
        truth.append(dict(message_id=e.email_id, hero=e.email_id == "EM-1001", **AUTHORED_TRUTH[e.email_id]))
        att = [f"{C.LANDING_PATH}/docs/Corvane_Delay_Notice_4501-22817.pdf"] if e.email_id == "EM-1001" else []
        vendor = e.supplier_id if isinstance(e.supplier_id, str) else None
        out.append(msg(e.email_id, e.received_at, e.from_name, e.from_address, e.subject, e.body,
                       "portal" if vendor else "inbox", vendor, att))

    # Noise: ASNs, CoCs, pricing, a no-delay confirmation and one vague notice with no date.
    open_lines = G.po[(G.po.receipt_date.isna()) & (~G.po.po_number.isin(PROTECTED_POS)) & (~G.po.supplier_id.isin(HERO_SUPS))]
    sup = G.suppliers.set_index("supplier_id")
    parts = G.parts.set_index("part_id")
    kinds = ["asn"] * 14 + ["coc"] * 9 + ["price"] * 6 + ["confirm"] * 2 + ["vague"] * 1
    for k, kind in enumerate(kinds):
        ln = open_lines.iloc[int(rng.integers(len(open_lines)))]
        s, p = sup.loc[ln.supplier_id], parts.loc[ln.part_id]
        at = pd.Timestamp(T) - pd.Timedelta(days=int(rng.integers(1, 28)), minutes=int(rng.integers(0, 600)))
        dom = s.supplier_name.lower().replace(" ", "-") + ".example"
        if kind == "asn":
            subj, body = (f"ASN: PO {ln.po_number} - {int(ln.quantity)} units shipped",
                          f"Advance ship notice for PO {ln.po_number}, {p.nomenclature} P/N {p.supplier_part_number}. "
                          f"{int(ln.quantity)} units shipped. ETA {(_d(ln.promise_date)):%m/%d}.")
        elif kind == "coc":
            subj, body = (f"CoC for PO {ln.po_number}", f"Certificate of conformance attached for {p.nomenclature}, lot {rng.integers(20, 26)}-{rng.integers(100, 999)}.")
        elif kind == "price":
            subj, body = (f"{T.year + 1} pricing update", f"Effective {(T + D(days=60)):%b %d, %Y}, list pricing on {s.commodity_focus.lower()} parts increases {rng.integers(2, 7)}.{rng.integers(0, 9)}%.")
        elif kind == "confirm":
            subj, body = (f"Ship date confirmed - PO {ln.po_number}",
                          f"Confirming PO {ln.po_number} ({p.nomenclature}) remains on schedule for {(_d(ln.promise_date)):%d %B %Y}. No change.")
        else:
            subj, body = (f"Possible schedule impact - PO {ln.po_number}",
                          f"We are seeing a sub-tier constraint that may affect PO {ln.po_number} ({p.nomenclature}). "
                          "We will advise on any change to the ship date once we know more.")
        out.append(msg(f"EM-2{k + 1:03d}", at, f"{s.supplier_name} Customer Service", f"service@{dom}", subj, body,
                       "portal", ln.supplier_id))
        pd_ = iso(_d(ln.promise_date))
        t = {"asn": dict(category="Advance ship notice", priority="Normal", po_number=ln.po_number,
                         supplier_part_number=p.supplier_part_number, original_ship_date=None, revised_ship_date=None),
             "coc": dict(category="Quality document", priority="Normal", po_number=ln.po_number, supplier_part_number=None,
                         original_ship_date=None, revised_ship_date=None),
             "price": dict(category="Commercial notice", priority="Low", po_number=None, supplier_part_number=None,
                           original_ship_date=None, revised_ship_date=None),
             "confirm": dict(category="Schedule confirmation", priority="Normal", po_number=ln.po_number,
                             supplier_part_number=None, original_ship_date=pd_, revised_ship_date=pd_),
             "vague": dict(category="Schedule risk notice", priority="High", po_number=ln.po_number,
                           supplier_part_number=None, original_ship_date=None, revised_ship_date=None)}[kind]
        truth.append(dict(message_id=f"EM-2{k + 1:03d}", hero=False, **t, expedite_possible="Not stated",
                          expedite_recovery_days=None, root_cause_stated=kind == "vague"))
    planted["inbox_noise_messages"] = len(kinds)
    planted["inbox_no_date_notice"] = 1
    planted["inbox_no_change_confirmations"] = 2

    for m in out:
        day = m["received_at"][:10].replace("-", "")
        m["from"] = m.pop("from_")
        p = LAND / f"portal/inbox/{day}/{m['message_id']}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(m, indent=2))

    # Holdback (live arrival, B11): a non-hero delay notice dated today.
    ln = G.po[(G.po.program_id == "TALON-SR") & G.po.receipt_date.isna() & ~G.po.supplier_id.isin(HERO_SUPS)].iloc[0]
    s, p = sup.loc[ln.supplier_id], parts.loc[ln.part_id]
    new = _d(ln.promise_date) + D(days=9)
    hm = msg("EM-3001", pd.Timestamp(T) + pd.Timedelta(hours=10, minutes=15), f"{s.supplier_name} Program Office",
             f"programs@{s.supplier_name.lower().replace(' ', '-')}.example", f"Revised ship date - PO {ln.po_number}",
             f"Due to a test-equipment outage, {int(ln.quantity)} units of {p.nomenclature} (P/N {p.supplier_part_number}) on "
             f"PO {ln.po_number} will ship {new:%d %B %Y} instead of {(_d(ln.promise_date)):%d %B %Y}. Expedite is not possible.",
             "portal", ln.supplier_id)
    hm["from"] = hm.pop("from_")
    hp = HOLD / f"portal/inbox/{T:%Y%m%d}/{hm['message_id']}.json"
    hp.parent.mkdir(parents=True, exist_ok=True)
    hp.write_text(json.dumps(hm, indent=2))
    planted["holdback_message"] = {"message_id": "EM-3001", "po": ln.po_number, "delay_days": 9}
    truth.append(dict(message_id="EM-3001", hero=False, category="Supplier delay notice", priority="High",
                      po_number=ln.po_number, supplier_part_number=p.supplier_part_number,
                      original_ship_date=iso(_d(ln.promise_date)), revised_ship_date=iso(new), expedite_possible="No",
                      expedite_recovery_days=None, root_cause_stated=True))
    tp = BUILD / "truth" / "inbox_truth.json"
    tp.parent.mkdir(parents=True, exist_ok=True)
    tp.write_text(json.dumps(truth, indent=2, default=str))
    planted["inbox_truth_rows"] = len(truth)
    planted["inbox_messages_landed"] = len(out)


# ---------------------------------------------------------------- Meridian (simulated Open Sharing delivery)
def export_meridian():
    as_of = iso(G.d("2026-11-30"))
    for name, df in (("financial_risk", G.mer_fin), ("firmographics", G.mer_firmo)):
        folder = LAND / f"meridian/{name}/as_of={as_of}"
        folder.mkdir(parents=True, exist_ok=True)
        df2 = df.copy()
        for c in df2.columns:
            if c.endswith("_date"):
                df2[c] = pd.to_datetime(df2[c]).dt.date
        df2.to_parquet(folder / "part-00000.parquet", index=False)
    (LAND / "meridian/DELIVERY.json").write_text(json.dumps({
        "provider": "Meridian Risk Intelligence (fictional)", "delivery": "Simulated Open Sharing feed",
        "as_of": as_of, "datasets": ["financial_risk", "firmographics"]}, indent=2))


# ---------------------------------------------------------------- registry + main
def write_registry():
    systems = [dict(r._asdict()) for r in G.source_systems.drop(columns=[], errors="ignore").itertuples(index=False)]
    folders = {"SAP S/4HANA": ["sap/"], "Teamcenter": ["plm/"], "MES": ["mes/"], "Primavera P6": ["p6/"], "QMS": ["qms/"],
               "Supplier portal": ["portal/"], "Meridian": ["meridian/"]}
    (LAND / "registry.json").write_text(json.dumps({
        "demo_today": iso(T), "base_today": iso(C.BASE_TODAY), "shift_days": C.SHIFT.days, "seed": C.SEED,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "supplier_id_rule": "supplier_id = 'SUP-' || lpad(cast(LIFNR as int) - 100000, 4, '0')",
        "systems": systems, "folders": folders}, indent=2, default=str))


def main():
    shutil.rmtree(BUILD, ignore_errors=True)
    LAND.mkdir(parents=True)
    HOLD.mkdir(parents=True)
    for fn in (export_sap_master, export_sap_po, export_sap_stock, export_plm, export_docs, export_mes_p6,
               export_qms, export_inbox, export_meridian, write_registry):
        fn()
    (BUILD / "planted.json").write_text(json.dumps({"demo_today": iso(T), **planted}, indent=2, default=str))
    files = [p for p in BUILD.rglob("*") if p.is_file()]
    print(json.dumps({"demo_today": iso(T), "files": len(files), "landing_files": len(list(LAND.rglob("*.*"))),
                      "holdback_files": len(list(HOLD.rglob("*.*"))), "planted": planted}, default=str))


if __name__ == "__main__":
    main()
