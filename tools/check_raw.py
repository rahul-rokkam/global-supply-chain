"""B02 acceptance: recompute the fixed story numbers from the raw landing files alone (no generator tables).

Usage:  .venv/bin/python -I tools/check_raw.py [data_gen/build]
Prints each number next to the answer-key value; exits 1 on a mismatch. A local stand-in for what B03 to B05 must do.
"""
import glob
import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BUILD = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data_gen" / "build"
L = BUILD / "landing"
reg = json.loads((L / "_registry.json").read_text())
T = date.fromisoformat(reg["demo_today"])
key = json.loads((ROOT / "evidence" / "answer_key.json").read_text())
sid = lambda lifnr: f"SUP-{int(lifnr) - 100000:04d}"
sd = lambda s: pd.to_datetime(s, format="%Y%m%d", errors="coerce")


def csvs(pattern, sep=","):
    return pd.concat([pd.read_csv(f, sep=sep, dtype=str, keep_default_na=False) for f in sorted(glob.glob(str(L / pattern)))],
                     ignore_index=True)


# --- SAP purchasing + receipts (dedup, drop quarantine rows, join receipts)
po = csvs("sap/po/*/EKPO_*.csv")
landed_po = len(po)
po["MATNR"] = po.MATNR.str.strip().str.upper()
po = po.drop_duplicates(["EBELN", "EBELP"])
po = po[(po.EINDT != "") & (po.MENGE.astype(int) > 0)]
gr = csvs("sap/gr/*/MSEG_*.csv")
po = po.merge(gr[["EBELN", "EBELP", "BUDAT"]], on=["EBELN", "EBELP"], how="left")
po["supplier_id"] = po.LIFNR.map(sid)
po["promise"], po["receipt"] = sd(po.EINDT), sd(po.BUDAT)
po["on_time"] = (po.receipt <= po.promise).where(po.receipt.notna())
t = pd.Timestamp(T)
y1, y2 = t - pd.DateOffset(months=12), t - pd.DateOffset(months=24)


def otd(s, lo, hi):
    x = po[(po.supplier_id == s) & (po.receipt >= lo) & (po.receipt < hi)]
    return round(100 * x.on_time.astype(float).mean())


# --- PLM, stock, QMS, vendors
items = pd.read_json(next((L / "plm/items").glob("*.jsonl")), lines=True)
vend = csvs("sap/vendors/LFA1_full_*.csv", sep=";")
mard = csvs("sap/stock/MARD_*.csv", sep=";")
resb = csvs("sap/stock/RESB_*.csv", sep=";")
qms = csvs("qms/NCR_*.csv")
progs = csvs("sap/programs/PROJ_full.csv")
plant_prog = dict(zip(progs.WERKS, progs.PSPID))
cage_sup = dict(zip(vend.ZZCAGE, vend.LIFNR.map(sid)))
mer = pd.read_parquet(next((L / "meridian/financial_risk").glob("as_of=*/part-00000.parquet")))
duns = dict(zip(vend.LIFNR.map(sid), vend.ZZDUNS))

# keyword search ("Corvane IMU-T7") over stock on hand, as inventory_search.sql does
items["mpn"] = items.avl.map(lambda a: a[0]["mfr_part_number"].strip().upper())
items["sup"] = items.avl.map(lambda a: cage_sup.get(a[0]["cage"]))
sname = dict(zip(vend.LIFNR.map(sid), vend.NAME1))
inv = mard.assign(LABST=mard.LABST.astype(int), program=mard.WERKS.map(plant_prog)).merge(
    items[["part_number", "object_name", "mpn", "sup", "item_id"]], left_on="MATNR", right_on="part_number", how="left")
hay = (inv.part_number + " " + inv.object_name + " " + inv.sup.map(sname).fillna("") + " " + inv.mpn).str.lower()
kw = int(((inv.LABST > 0) & hay.str.contains("corvane") & hay.str.contains("imu-t7")).sum())

donor = inv[(inv.item_id == "PRT-TSR-0030") & (inv.program == "TALON-SR")]
donor_need = resb[resb.MATNR == "TSR-NAV-3021"].BDTER.min()

# P6 critical path: forward pass from IMU receipt through FS links to Lot 1
root = ET.parse(next((L / "p6").glob("IMS_*.xml"))).getroot()
acts = {a.get("Id"): a for a in root.iter("Activity")}
rels = [(r.get("Predecessor"), r.get("Successor")) for r in root.iter("Relationship")]
dur = {k: int(a.findtext("Duration", "0d")[:-1]) for k, a in acts.items()}
due = pd.Timestamp(acts["MS-VGP-L1"].findtext("TargetFinish")[:10])


def finish(node, imu_receipt, memo=None):
    memo = {} if memo is None else memo
    if node in memo:
        return memo[node]
    preds = [p for p, s in rels if s == node]
    if node.startswith("PO "):
        val = imu_receipt
    elif acts[node].get("Type") == "FinishMilestone":
        val = max(finish(p, imu_receipt, memo) for p in preds)
    elif preds:  # driven by predecessors (as soon as possible)
        val = max(finish(p, imu_receipt, memo) for p in preds) + pd.Timedelta(days=dur.get(node, 0))
    else:
        val = pd.Timestamp(acts[node].findtext("PlannedFinish")[:10])
    memo[node] = val
    return val


promise = pd.Timestamp(acts["PO 4501-22817"].findtext("TargetFinish")[:10])
# delay from the email text (stand-in for B05's ai_extract): revised date written in prose
em = json.loads(next((L / "portal/inbox").glob("*/EM-1001.json")).read_text())
m = re.search(r"revised ship date is (\d{1,2} \w+ \d{4})", em["body_text"])
revised = pd.Timestamp(pd.to_datetime(m.group(1), format="%d %B %Y"))
delay = (revised - promise).days
margin = lambda receipt: (due - finish("MS-VGP-L1", receipt)).days

got = {
    "margin_baseline": margin(promise),
    "delay_days": delay,
    "days_late_revised": -margin(revised),
    "days_late_expedite": -margin(revised - pd.Timedelta(days=4)),
    "margin_after_transfer": margin(pd.Timestamp(T + timedelta(days=2))),
    "keyword_hits": kw,
    "programs": len(progs),
    "donor_qty": int(donor.LABST.sum()),
    "corvane_otd_prior_12m": otd("SUP-0117", y2, y1),
    "corvane_otd_12m": otd("SUP-0117", y1, t + pd.Timedelta(days=1)),
    "corvane_escapes_24m": int(((qms.SUPPLIER_CAGE.map(cage_sup) == "SUP-0117") & (pd.to_datetime(qms.DETECTED_ON) >= y2)).sum()),
    "corvane_stress_class": f"{mer.set_index('duns').loc[duns['SUP-0117'], 'financial_stress_class']} ({mer.set_index('duns').loc[duns['SUP-0117'], 'risk_trend']})",
    "brightwater_stress_class": f"{mer.set_index('duns').loc[duns['SUP-0042'], 'financial_stress_class']} ({mer.set_index('duns').loc[duns['SUP-0042'], 'risk_trend']})",
    "corvane_open_orders": int(((po.supplier_id == "SUP-0117") & po.PS_PSP_PNR.str.startswith("VANGUARD-GPI") & po.receipt.isna()
                               & (po.EBELN != "4501-22817") & (po.MATNR == "VGP-IMU-T7")).sum()),
}
rel = {"lot1_due_offset": ((due.date() - T).days, 57), "donor_need_offset": ((sd(pd.Series([donor_need]))[0].date() - T).days, 256)}

bad = 0
for k, v in got.items():
    exp = key["values"][k]
    ok = str(v) == str(exp)
    bad += not ok
    print(f"{'OK ' if ok else 'BAD'} {k:28s} raw={v!s:<18} answer_key={exp}")
for k, (v, exp) in rel.items():
    ok = v == exp
    bad += not ok
    print(f"{'OK ' if ok else 'BAD'} {k:28s} raw={v!s:<18} expected={exp} (days after demo_today)")
print(json.dumps({"demo_today": str(T), "landed_po_rows": landed_po, "clean_po_rows": len(po), "mismatches": bad}))
sys.exit(1 if bad else 0)
