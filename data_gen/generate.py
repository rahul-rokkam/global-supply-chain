"""Generate the synthetic Halcyon Defense Systems dataset as parquet files.

Usage:  .venv/bin/python data_gen/generate.py   (writes data_gen/out/*.parquet)

Everything is fictional. Hero records are planted deterministically; the bulk
data is seeded random so reruns are identical.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

import config as C

OUT = Path(__file__).parent / "out"
rng = np.random.default_rng(C.SEED)
TODAY = C.TODAY
D = timedelta


def d(s: str) -> date:
    """A story date authored against BASE_TODAY, shifted to the demo's today."""
    return date.fromisoformat(s) + C.SHIFT


def ts(s: str) -> pd.Timestamp:
    return pd.Timestamp(s) + C.SHIFT


def fd(x: date) -> str:  # "14 December" style, for prose
    return f"{x.day} {x:%B}"


# --------------------------------------------------------------------------
# Programs
# --------------------------------------------------------------------------
PROGRAMS = [
    ("VANGUARD-GPI", "Glide Phase Interceptor - Lot 1 production readiness", "Missile Defense Agency",
     "Competitive downselect (EMD to MYP)", 9_000_000_000, "Production readiness", "Huntsville, AL", "Alex Morgan"),
    ("TALON-SR", "Short-range hit-to-kill interceptor", "U.S. Army PEO M&S",
     "FFP production Lot 4", 1_850_000_000, "Full-rate production", "Tucson, AZ", "Dana Whitfield"),
    ("ORION-TRK", "LEO missile-tracking satellite payload", "Space Development Agency",
     "CPIF Tranche 3", 2_400_000_000, "Integration & test", "Denver, CO", "Marcus Bell"),
    ("KESTREL-CM", "Long-range subsonic cruise missile", "U.S. Navy PEO U&W",
     "FPIF Lot 2", 3_100_000_000, "Low-rate initial production", "Orlando, FL", "Grace Liu"),
    ("RAMPART-AD", "Mobile air-defense radar", "U.S. Army PEO M&S",
     "FFP production", 1_200_000_000, "Full-rate production", "Andover, MA", "Omar Haddad"),
    ("CINDER-SRM", "Solid rocket motor family", "Multiple (internal supplier)",
     "Internal work authorization", 650_000_000, "Production", "Ogden, UT", "Elena Petrova"),
]
PROG_PREFIX = {"VANGUARD-GPI": "VGP", "TALON-SR": "TSR", "ORION-TRK": "ORN",
               "KESTREL-CM": "KCM", "RAMPART-AD": "RAD", "CINDER-SRM": "CSR"}

programs = pd.DataFrame(PROGRAMS, columns=[
    "program_id", "program_name", "customer", "contract_type", "contract_value_usd",
    "phase", "site", "program_manager"])
programs["description"] = programs["program_name"]
programs["program_name"] = programs["program_id"]

# --------------------------------------------------------------------------
# Suppliers (412)
# --------------------------------------------------------------------------
STATES = ["CA", "TX", "AZ", "CO", "FL", "AL", "MA", "UT", "OH", "PA", "VA", "NH", "CT", "MN", "WA", "NY", "NJ", "IL", "MI", "GA"]
CITY = {"CA": "Torrance", "TX": "Plano", "AZ": "Chandler", "CO": "Colorado Springs", "FL": "Melbourne",
        "AL": "Madison", "MA": "Lowell", "UT": "Clearfield", "OH": "Dayton", "PA": "Lancaster",
        "VA": "Chantilly", "NH": "Nashua", "CT": "Wallingford", "MN": "Eden Prairie", "WA": "Kent",
        "NY": "Rochester", "NJ": "Moorestown", "IL": "Elk Grove", "MI": "Grand Rapids", "GA": "Marietta"}
COMMODITIES = {
    "Inertial & GNC": ["IMU", "GYRO", "ACCELEROMETER", "STAR TRACKER"],
    "Seekers & EO/IR": ["SEEKER", "FOCAL PLANE ARRAY", "DOME", "CRYOCOOLER"],
    "Microelectronics": ["FPGA, RAD-HARD", "PROCESSOR BOARD", "ASIC", "MEMORY MODULE"],
    "Propulsion & DACS": ["THRUSTER, DACS", "VALVE, PROPELLANT", "IGNITER", "NOZZLE THROAT INSERT"],
    "Energetics": ["INITIATOR", "SAFE-ARM DEVICE", "WARHEAD SUBASSY"],
    "Power": ["THERMAL BATTERY", "POWER CONDITIONER", "DC-DC CONVERTER"],
    "Structures & Composites": ["AIRFRAME SECTION", "MOTOR CASE", "FIN", "RADOME"],
    "RF & Datalink": ["TRANSCEIVER, DATALINK", "ANTENNA ARRAY", "RF FRONT END"],
    "Actuation": ["ACTUATOR, FIN", "GIMBAL", "SERVO AMPLIFIER"],
    "Interconnect": ["HARNESS", "CONNECTOR, MIL-DTL-38999", "CABLE ASSY, RF"],
    "Machined & Castings": ["BULKHEAD", "HOUSING", "FORGING", "CASTING"],
}
PRE = ["Apex", "Summit", "Ridgeline", "Harbor", "Northfield", "Granite", "Bluewater", "Cascade", "Ironwood",
       "Meridian", "Pinecrest", "Redstone", "Silverline", "Stonebridge", "Westfall", "Clearwater", "Falcon",
       "Liberty", "Keystone", "Pioneer", "Sterling", "Trident", "Vector", "Highland", "Lakeshore", "Oakmont",
       "Riverside", "Copperhead", "Eastgate", "Frontier", "Ashford", "Beacon", "Crescent", "Dunmore", "Evergreen"]
SUF = {"Inertial & GNC": ["Navigation", "Guidance", "Sensors"], "Seekers & EO/IR": ["Optics", "Photonics", "Imaging"],
       "Microelectronics": ["Microsystems", "Semiconductor", "Electronics"], "Propulsion & DACS": ["Propulsion", "Dynamics", "Thrust"],
       "Energetics": ["Energetics", "Ordnance", "Pyrotechnics"], "Power": ["Power Systems", "Energy", "Electric"],
       "Structures & Composites": ["Composites", "Structures", "Aerostructures"], "RF & Datalink": ["RF Systems", "Communications", "Microwave"],
       "Actuation": ["Motion", "Controls", "Actuation"], "Interconnect": ["Interconnect", "Cable", "Wire & Harness"],
       "Machined & Castings": ["Precision", "Machining", "Foundry"]}

suppliers_rows = []
used = set()
commodity_names = list(COMMODITIES)
for i in range(1, 413):
    sid = f"SUP-{i:04d}"
    if sid == C.LATE_SUPPLIER_ID:
        name, comm, st = "Corvane Navigation", "Inertial & GNC", "NH"
    elif sid == C.NEW_SUPPLIER_ID:
        name, comm, st = "Brightwater Inertial", "Inertial & GNC", "MN"
    else:
        while True:
            comm = commodity_names[rng.integers(len(commodity_names))]
            name = f"{PRE[rng.integers(len(PRE))]} {SUF[comm][rng.integers(3)]}"
            if name not in used and name not in ("Corvane Navigation", "Brightwater Inertial"):
                break
        st = STATES[rng.integers(len(STATES))]
    used.add(name)
    suppliers_rows.append(dict(
        supplier_id=sid, supplier_name=name, commodity_focus=comm,
        cage_code=f"{rng.integers(1, 9)}{''.join(rng.choice(list('ABCDEFGHJKLMNPQRSTUVWXYZ0123456789'), 4))}",
        duns=f"{rng.integers(10**8, 10**9 - 1):09d}",
        hq_city=CITY[st], hq_state=st, country="USA",
        small_business=bool(rng.random() < 0.55), as9100_certified=bool(rng.random() < 0.9),
        itar_registered=True, status="Active"))
suppliers = pd.DataFrame(suppliers_rows)
suppliers.loc[suppliers.supplier_id == C.LATE_SUPPLIER_ID, ["cage_code", "small_business"]] = ["3KV71", True]
suppliers.loc[suppliers.supplier_id == C.NEW_SUPPLIER_ID, ["cage_code", "small_business"]] = ["6BW42", False]
sup_by_comm = suppliers.groupby("commodity_focus")["supplier_id"].apply(list).to_dict()
for k in sup_by_comm:  # hero suppliers only get planted parts
    sup_by_comm[k] = [s for s in sup_by_comm[k] if s not in (C.LATE_SUPPLIER_ID, C.NEW_SUPPLIER_ID)]

# --------------------------------------------------------------------------
# Parts (~2,500)
# --------------------------------------------------------------------------
LEAD = {"Inertial & GNC": (30, 44), "Seekers & EO/IR": (34, 56), "Microelectronics": (26, 52),
        "Propulsion & DACS": (24, 48), "Energetics": (30, 60), "Power": (16, 36),
        "Structures & Composites": (18, 40), "RF & Datalink": (16, 34), "Actuation": (16, 30),
        "Interconnect": (6, 20), "Machined & Castings": (10, 44)}
UNIT = {"Inertial & GNC": (60e3, 220e3), "Seekers & EO/IR": (150e3, 900e3), "Microelectronics": (8e3, 90e3),
        "Propulsion & DACS": (20e3, 260e3), "Energetics": (4e3, 60e3), "Power": (6e3, 45e3),
        "Structures & Composites": (15e3, 180e3), "RF & Datalink": (12e3, 140e3), "Actuation": (9e3, 70e3),
        "Interconnect": (300, 9e3), "Machined & Castings": (1.5e3, 40e3)}

parts_rows = []
# Planted hero parts first.
PLANTED = [
    # part_id, program, part_number, nomenclature, supplier, supplier_pn, commodity, lead, single, unit_cost, nsn, scd
    (C.HERO_PART_ID, "VANGUARD-GPI", "VGP-IMU-T7", "IMU, TACTICAL, FOG, IMU-T7", C.LATE_SUPPLIER_ID, "CNV-T7-100",
     "Inertial & GNC", 40, True, 192_500, C.NSN, C.SCD),
    (C.DONOR_PART_ID, "TALON-SR", "TSR-NAV-3021", "NAV UNIT, FOG, 3-AXIS", C.NEW_SUPPLIER_ID, "NU-30B",
     "Inertial & GNC", 36, True, 186_400, C.NSN, None),  # TALON-SR master never captured the SCD
    ("PRT-VGP-0003", "VANGUARD-GPI", "VGP-SKR-0410", "SEEKER, IR, DUAL-BAND", None, None, "Seekers & EO/IR", 52, True, 840_000, None, "7731-SKR-02"),
    ("PRT-VGP-0011", "VANGUARD-GPI", "VGP-DAC-0220", "THRUSTER, DACS, 4-AXIS", None, None, "Propulsion & DACS", 44, True, 238_000, None, "7731-DAC-01"),
    ("PRT-VGP-0014", "VANGUARD-GPI", "VGP-SRM-0101", "MOTOR CASE, COMPOSITE, STAGE 2", None, None, "Structures & Composites", 38, True, 176_000, None, None),
    ("PRT-VGP-0019", "VANGUARD-GPI", "VGP-FPG-0330", "FPGA, RAD-HARD, FLIGHT COMPUTER", None, None, "Microelectronics", 48, True, 64_000, None, None),
    ("PRT-VGP-0022", "VANGUARD-GPI", "VGP-BAT-0115", "THERMAL BATTERY, 28V", None, None, "Power", 30, False, 22_000, None, None),
    # Corvane's other parts
    ("PRT-VGP-0031", "VANGUARD-GPI", "VGP-GYR-0105", "GYRO, RATE, ROLL CHANNEL", C.LATE_SUPPLIER_ID, "CNV-RG-12", "Inertial & GNC", 34, True, 41_000, None, None),
    ("PRT-KCM-0044", "KESTREL-CM", "KCM-ACC-0610", "ACCELEROMETER, 3-AXIS, NAV", C.LATE_SUPPLIER_ID, "CNV-AX3", "Inertial & GNC", 30, False, 18_500, None, None),
    # Brightwater's other parts (4 programs total)
    ("PRT-TSR-0034", "TALON-SR", "TSR-GYR-3040", "GYRO, RATE, 2-AXIS", C.NEW_SUPPLIER_ID, "RG-22", "Inertial & GNC", 28, False, 36_000, None, None),
    ("PRT-ORN-0051", "ORION-TRK", "ORN-STR-1102", "STAR TRACKER, AUTONOMOUS", C.NEW_SUPPLIER_ID, "ST-9", "Inertial & GNC", 38, True, 158_000, None, None),
    ("PRT-ORN-0055", "ORION-TRK", "ORN-IRU-1110", "INERTIAL REFERENCE UNIT, SPACE", C.NEW_SUPPLIER_ID, "IRU-4S", "Inertial & GNC", 44, True, 410_000, None, None),
    ("PRT-KCM-0049", "KESTREL-CM", "KCM-NAV-0702", "NAV UNIT, FOG, CRUISE", C.NEW_SUPPLIER_ID, "NU-40C", "Inertial & GNC", 36, False, 151_000, None, None),
    ("PRT-RAD-0061", "RAMPART-AD", "RAD-GYR-2204", "GYRO, ANTENNA STABILIZATION", C.NEW_SUPPLIER_ID, "RG-30A", "Inertial & GNC", 26, False, 29_000, None, None),
    # Decoy inertial parts that keyword "IMU" would surface but do not match spec
    ("PRT-KCM-0047", "KESTREL-CM", "KCM-IMU-0705", "IMU, MEMS, NAV-GRADE", None, None, "Inertial & GNC", 22, False, 38_000, "6605-01-688-1290", None),
    ("PRT-RAD-0066", "RAMPART-AD", "RAD-IMU-2210", "IMU, MEMS, INDUSTRIAL", None, None, "Inertial & GNC", 14, False, 9_800, None, None),
]
planted_ids = set()
for (pid, prog, pn, nom, sup, spn, comm, lead, single, cost, nsn, scd) in PLANTED:
    if sup is None:
        sup = sup_by_comm[comm][rng.integers(len(sup_by_comm[comm]))]
        spn = f"{''.join(rng.choice(list('ABCDEFGHJKLMNPRSTUVWXYZ'), 2))}-{rng.integers(100, 9999)}"
    parts_rows.append(dict(part_id=pid, program_id=prog, part_number=pn, nomenclature=nom, commodity=comm,
                           primary_supplier_id=sup, supplier_part_number=spn, lead_time_weeks=lead,
                           single_source=single, long_lead=lead >= 26, unit_cost_usd=float(cost),
                           nsn=nsn, scd_number=scd, export_control="ITAR"))
    planted_ids.add(pid)

counters = {p: 100 for p in PROG_PREFIX}
for prog, prefix in PROG_PREFIX.items():
    n = 412 if prog != "CINDER-SRM" else 340
    for _ in range(n):
        counters[prog] += 1
        pid = f"PRT-{prefix}-{counters[prog]:04d}"
        comm = commodity_names[rng.integers(len(commodity_names))]
        base = COMMODITIES[comm][rng.integers(len(COMMODITIES[comm]))]
        if base.startswith("IMU") or base.startswith("NAV UNIT"):
            base = "GYRO"
        nom = f"{base}, {rng.choice(['ASSY', 'SUBASSY', 'TYPE II', 'TYPE IV', 'FLIGHT', 'QUAL', 'MOD 2', 'BLOCK 1'])}"
        lo, hi = LEAD[comm]
        lead = int(rng.integers(lo, hi + 1))
        long_lead = lead >= 26
        single = bool(rng.random() < (0.605 if long_lead else 0.22))
        ulo, uhi = UNIT[comm]
        sup = sup_by_comm[comm][rng.integers(len(sup_by_comm[comm]))]
        parts_rows.append(dict(
            part_id=pid, program_id=prog, part_number=f"{prefix}-{comm[:3].upper()}-{counters[prog]:04d}",
            nomenclature=nom, commodity=comm, primary_supplier_id=sup,
            supplier_part_number=f"{''.join(rng.choice(list('ABCDEFGHJKLMNPRSTUVWXYZ'), 2))}-{rng.integers(100, 9999)}",
            lead_time_weeks=lead, single_source=single, long_lead=long_lead,
            unit_cost_usd=float(round(rng.uniform(ulo, uhi), -1)),
            nsn=None if rng.random() < 0.7 else f"{rng.choice(['5998', '5962', '1410', '1420', '5935', '6130'])}-01-{rng.integers(100, 999)}-{rng.integers(1000, 9999)}",
            scd_number=None, export_control="ITAR" if rng.random() < 0.8 else "EAR99"))
parts = pd.DataFrame(parts_rows).drop_duplicates("part_id")

# --------------------------------------------------------------------------
# PO lines with 24 months of delivery history (~18k)
# --------------------------------------------------------------------------
sup_otd = {s: float(np.clip(rng.beta(14, 2.6), 0.6, 0.99)) for s in suppliers.supplier_id}
sup_otd[C.NEW_SUPPLIER_ID] = 0.965


def p_on_time(sid: str, promise: date) -> float:
    if sid == C.LATE_SUPPLIER_ID:  # Corvane deteriorates over the last 12 months
        return 0.94 if promise < d("2025-12-01") else 0.45
    return sup_otd[sid]


START = d("2024-06-01")
po_rows = []
po_counter = 22000
for p in parts.itertuples():
    n_lines = int(rng.integers(4, 11))
    if p.primary_supplier_id in (C.LATE_SUPPLIER_ID, C.NEW_SUPPLIER_ID):
        n_lines = int(rng.integers(14, 22))
    for _ in range(n_lines):
        po_counter += 1
        order = START + D(days=int(rng.integers(0, (TODAY - START).days - 30)))
        promise = order + D(weeks=int(p.lead_time_weeks))
        if promise > TODAY + D(days=200):
            continue
        late = rng.random() > p_on_time(p.primary_supplier_id, promise)
        slip = int(rng.integers(8, 70)) if late else int(rng.integers(-6, 1))
        receipt = promise + D(days=slip)
        qty = int(rng.integers(1, 12)) if p.unit_cost_usd > 50_000 else int(rng.integers(5, 80))
        open_line = receipt > TODAY
        po_rows.append(dict(
            po_number=f"4501-{po_counter:05d}", po_line=10, program_id=p.program_id, part_id=p.part_id,
            supplier_id=p.primary_supplier_id, quantity=qty, unit_price_usd=p.unit_cost_usd,
            order_date=order, promise_date=promise, revised_promise_date=None,
            receipt_date=None if open_line else receipt,
            days_late=None if open_line else max(slip, 0),
            on_time=None if open_line else bool(slip <= 0),
            status="Open" if open_line else "Received", line_text=f"{p.nomenclature} P/N {p.supplier_part_number}"))
po = pd.DataFrame(po_rows)
po = po[po.po_number != C.HERO_PO]
hero_line = dict(
    po_number=C.HERO_PO, po_line=10, program_id=C.HERO_PROGRAM, part_id=C.HERO_PART_ID,
    supplier_id=C.LATE_SUPPLIER_ID, quantity=8, unit_price_usd=192_500.0,
    order_date=d("2026-03-09"), promise_date=d("2026-12-14"), revised_promise_date=d("2026-12-14") + D(days=C.DELAY_DAYS),
    receipt_date=None, days_late=None, on_time=None, status="Open - supplier delay notice",
    line_text=f"IMU, TACTICAL FOG, CNV-T7-100, PER SCD {C.SCD} REV C, QUAL PER {C.QTP}")
donor_line = dict(
    po_number="4501-19734", po_line=10, program_id=C.DONOR_PROGRAM, part_id=C.DONOR_PART_ID,
    supplier_id=C.NEW_SUPPLIER_ID, quantity=8, unit_price_usd=186_400.0,
    order_date=d("2025-11-17"), promise_date=d("2026-07-27"), revised_promise_date=None,
    receipt_date=d("2026-07-24"), days_late=0, on_time=True, status="Received",
    line_text=f"NAV UNIT FOG 3-AXIS NU-30B IAW HDS SCD {C.SCD} REV C, ATP PER {C.QTP}, CoC REQD")
# Keep the story clean: VANGUARD's only open Corvane orders are the delayed Lot 1 PO plus planned Lot 2/3 orders.
po = po[~((po.supplier_id == C.LATE_SUPPLIER_ID) & (po.program_id == C.HERO_PROGRAM) & po.receipt_date.isna())]
planned = []
for num, pid, part_desc, qty, prom, lot in [
    ("4501-23401", C.HERO_PART_ID, "IMU, TACTICAL FOG, CNV-T7-100", 12, "2027-06-14", "Lot 2"),
    ("4501-23402", C.HERO_PART_ID, "IMU, TACTICAL FOG, CNV-T7-100", 18, "2027-10-11", "Lot 3"),
    ("4501-23410", "PRT-VGP-0031", "GYRO, RATE, ROLL CHANNEL CNV-RG-12", 24, "2027-05-17", "Lot 2"),
    ("4501-23411", "PRT-VGP-0031", "GYRO, RATE, ROLL CHANNEL CNV-RG-12", 36, "2027-09-20", "Lot 3"),
]:
    price = float(parts.set_index("part_id").loc[pid, "unit_cost_usd"])
    planned.append(dict(po_number=num, po_line=10, program_id=C.HERO_PROGRAM, part_id=pid, supplier_id=C.LATE_SUPPLIER_ID,
                        quantity=qty, unit_price_usd=price, order_date=d("2026-11-02"), promise_date=d(prom),
                        revised_promise_date=None, receipt_date=None, days_late=None, on_time=None,
                        status=f"Open - {lot}, not yet in production", line_text=f"{part_desc} {lot} PER SCD {C.SCD} REV C" if pid == C.HERO_PART_ID else f"{part_desc} {lot}"))
po = pd.concat([po, pd.DataFrame([hero_line, donor_line] + planned)], ignore_index=True)
po["po_line_id"] = po.po_number + "-" + po.po_line.astype(str)

# --------------------------------------------------------------------------
# Quality escapes
# --------------------------------------------------------------------------
QE_TEXT = ["Dimensional nonconformance on mating flange", "Missing CoC / traceability gap",
           "Solder joint voids found in X-ray", "Calibration drift at cold temp extreme",
           "FOD found at receiving inspection", "Wrong revision shipped", "Seal leak at proof test",
           "Bias stability out of tolerance at ATP", "Counterfeit-risk part substitution flagged"]
qe_rows = []
for s in suppliers.supplier_id:
    lam = 7 if s == C.LATE_SUPPLIER_ID else (1 if s == C.NEW_SUPPLIER_ID else rng.uniform(0.2, 3.0))
    n = 7 if s == C.LATE_SUPPLIER_ID else (1 if s == C.NEW_SUPPLIER_ID else int(rng.poisson(lam)))
    sp = parts[parts.primary_supplier_id == s]
    if sp.empty:
        continue
    for k in range(n):
        p = sp.iloc[int(rng.integers(len(sp)))]
        dt_ = START + D(days=int(rng.integers(0, (TODAY - START).days)))
        if s == C.LATE_SUPPLIER_ID:
            txt = ["Bias stability out of tolerance at ATP", "Calibration drift at cold temp extreme",
                   "Missing CoC / traceability gap", "Bias stability out of tolerance at ATP",
                   "Seal leak at proof test", "Wrong revision shipped", "Solder joint voids found in X-ray"][k]
        else:
            txt = QE_TEXT[int(rng.integers(len(QE_TEXT)))]
        qe_rows.append(dict(escape_id=f"QE-{len(qe_rows) + 1:05d}", supplier_id=s, part_id=p.part_id,
                            program_id=p.program_id, detected_date=dt_,
                            severity=str(rng.choice(["Critical", "Major", "Minor"], p=[0.15, 0.45, 0.4])),
                            description=txt, disposition=str(rng.choice(["RTV", "Rework", "Use-as-is (MRB)", "Scrap"]))))
quality = pd.DataFrame(qe_rows)

# --------------------------------------------------------------------------
# Inventory index (enterprise-wide, all programs)
# --------------------------------------------------------------------------
inv_rows = []
for p in parts.itertuples():
    if rng.random() < 0.55 or p.part_id in planted_ids:
        site = programs.set_index("program_id").loc[p.program_id, "site"]
        on_hand = int(rng.integers(0, 6)) if p.unit_cost_usd > 50_000 else int(rng.integers(0, 120))
        alloc = int(rng.integers(0, on_hand + 1))
        inv_rows.append(dict(inventory_id=f"INV-{len(inv_rows) + 1:05d}", program_id=p.program_id, site=site,
                             part_id=p.part_id, part_number=p.part_number, nomenclature=p.nomenclature,
                             supplier_id=p.primary_supplier_id, qty_on_hand=on_hand, qty_allocated=alloc,
                             unit_cost_usd=p.unit_cost_usd, allocated_wo=None, need_date=None,
                             transferable=False, storage_location=f"{p.program_id[:3]}-STORES-{rng.integers(1, 9)}"))
inventory = pd.DataFrame(inv_rows)
# Hero: VANGUARD has zero IMU-T7 on hand. TALON-SR holds 8 NU-30B not needed until Q3 2027.
inventory.loc[inventory.part_id == C.HERO_PART_ID, ["qty_on_hand", "qty_allocated"]] = [0, 0]
m = inventory.part_id == C.DONOR_PART_ID
inventory.loc[m, ["qty_on_hand", "qty_allocated", "allocated_wo", "need_date", "transferable", "storage_location"]] = \
    [8, 8, "WO-TSR-2210", d("2027-08-16"), True, "TSR-BONDED-STORES-2"]
for pid in ("PRT-KCM-0047", "PRT-RAD-0066"):
    inventory.loc[inventory.part_id == pid, ["qty_on_hand", "transferable"]] = [6, True]
inventory["need_date"] = pd.to_datetime(inventory["need_date"]).dt.date

# --------------------------------------------------------------------------
# Lot 1 schedule: assemblies, work orders, materials, dependencies, milestones
# --------------------------------------------------------------------------
milestones = pd.DataFrame([
    dict(milestone_id=C.HERO_MILESTONE_ID, program_id=C.HERO_PROGRAM,
         milestone_name="Lot 1 Production Readiness - 6 AURs delivered for flight qualification",
         due_date=d("2027-01-29"), source_selection_factor="Factor 2: Production Readiness (evaluated)",
         description="Contractual deliverable. Evaluated in the GPI production downselect as evidence of manufacturing maturity."),
    dict(milestone_id="MS-VGP-PRR", program_id=C.HERO_PROGRAM, milestone_name="Production Readiness Review (PRR)",
         due_date=d("2027-02-23"), source_selection_factor="Factor 2: Production Readiness",
         description="Government PRR following Lot 1 delivery."),
    dict(milestone_id="MS-TSR-L5", program_id=C.DONOR_PROGRAM, milestone_name="Lot 5 Guidance Section Build Start",
         due_date=d("2027-08-16"), source_selection_factor=None, description="TALON-SR Lot 5 guidance build start."),
])
assemblies = pd.DataFrame([
    dict(assembly_id="ASM-VGP-GS", program_id=C.HERO_PROGRAM, assembly_name="Guidance Section", parent_assembly_id="ASM-VGP-AUR"),
    dict(assembly_id="ASM-VGP-PS", program_id=C.HERO_PROGRAM, assembly_name="Propulsion Section (DACS)", parent_assembly_id="ASM-VGP-AUR"),
    dict(assembly_id="ASM-VGP-MS", program_id=C.HERO_PROGRAM, assembly_name="Stage 2 Motor Section", parent_assembly_id="ASM-VGP-AUR"),
    dict(assembly_id="ASM-VGP-AUR", program_id=C.HERO_PROGRAM, assembly_name="All-Up Round (AUR)", parent_assembly_id=None),
    dict(assembly_id="ASM-TSR-GS", program_id=C.DONOR_PROGRAM, assembly_name="TALON-SR Guidance Section", parent_assembly_id=None),
])
# Baseline plan: IMU-T7 receipt 2026-12-14 -> 23-day chain -> 2027-01-06, 23 days ahead of 2027-01-29.
IMU_PROMISE = d("2026-12-14")
work_orders = pd.DataFrame([
    dict(wo_id="WO-VGP-RI-0412", program_id=C.HERO_PROGRAM, assembly_id="ASM-VGP-GS", wo_type="Receiving inspection & ATP",
         description="Receiving inspection and acceptance test of IMU-T7 (8 units)", duration_days=3,
         planned_start=IMU_PROMISE, planned_finish=IMU_PROMISE + D(days=3), status="Awaiting material"),
    dict(wo_id="WO-VGP-GS-0412", program_id=C.HERO_PROGRAM, assembly_id="ASM-VGP-GS", wo_type="Assembly",
         description="Guidance Section build: seeker, IMU-T7, flight computer integration (6 sets)", duration_days=9,
         planned_start=IMU_PROMISE + D(days=3), planned_finish=IMU_PROMISE + D(days=12), status="Planned"),
    dict(wo_id="WO-VGP-PS-0388", program_id=C.HERO_PROGRAM, assembly_id="ASM-VGP-PS", wo_type="Assembly",
         description="DACS propulsion section build (6 sets)", duration_days=12,
         planned_start=d("2026-12-01"), planned_finish=d("2026-12-13"), status="In work"),
    dict(wo_id="WO-VGP-MS-0391", program_id=C.HERO_PROGRAM, assembly_id="ASM-VGP-MS", wo_type="Assembly",
         description="Stage 2 motor section build (6 sets)", duration_days=14,
         # Planned to finish before the guidance section even in the transfer scenario, so the IMU stays the
         # driving path and the critical-path engine (B04) reproduces the 32-day margin (was 7-21 Dec: 28 days).
         planned_start=d("2026-12-02"), planned_finish=d("2026-12-16"), status="In work"),
    dict(wo_id="WO-VGP-AUR-0107", program_id=C.HERO_PROGRAM, assembly_id="ASM-VGP-AUR", wo_type="Integration & test",
         description="AUR integration, functional test and environmental screening (6 rounds)", duration_days=9,
         planned_start=IMU_PROMISE + D(days=12), planned_finish=IMU_PROMISE + D(days=21), status="Planned"),
    dict(wo_id="WO-VGP-ACC-0107", program_id=C.HERO_PROGRAM, assembly_id="ASM-VGP-AUR", wo_type="Acceptance & delivery",
         description="Government source inspection, DD250 and ship", duration_days=2,
         planned_start=IMU_PROMISE + D(days=21), planned_finish=IMU_PROMISE + D(days=23), status="Planned"),
    dict(wo_id="WO-TSR-2210", program_id=C.DONOR_PROGRAM, assembly_id="ASM-TSR-GS", wo_type="Assembly",
         description="TALON-SR Lot 5 guidance section build", duration_days=15,
         planned_start=d("2027-08-16"), planned_finish=d("2027-08-31"), status="Planned"),
])
wo_materials = pd.DataFrame([
    dict(wo_id="WO-VGP-RI-0412", part_id=C.HERO_PART_ID, qty_required=8, material_status="Short - PO open"),
    dict(wo_id="WO-VGP-GS-0412", part_id=C.HERO_PART_ID, qty_required=6, material_status="Short - PO open"),
    dict(wo_id="WO-VGP-GS-0412", part_id="PRT-VGP-0003", qty_required=6, material_status="Kitted"),
    dict(wo_id="WO-VGP-GS-0412", part_id="PRT-VGP-0019", qty_required=6, material_status="Kitted"),
    dict(wo_id="WO-VGP-PS-0388", part_id="PRT-VGP-0011", qty_required=6, material_status="Kitted"),
    dict(wo_id="WO-VGP-MS-0391", part_id="PRT-VGP-0014", qty_required=6, material_status="Kitted"),
    dict(wo_id="WO-VGP-AUR-0107", part_id="PRT-VGP-0022", qty_required=6, material_status="Kitted"),
    dict(wo_id="WO-TSR-2210", part_id=C.DONOR_PART_ID, qty_required=8, material_status="Allocated"),
])
dependencies = pd.DataFrame([
    dict(predecessor="PO " + C.HERO_PO, successor="WO-VGP-RI-0412", dep_type="Material receipt", lag_days=0),
    dict(predecessor="WO-VGP-RI-0412", successor="WO-VGP-GS-0412", dep_type="Finish-to-start", lag_days=0),
    dict(predecessor="WO-VGP-GS-0412", successor="WO-VGP-AUR-0107", dep_type="Finish-to-start", lag_days=0),
    dict(predecessor="WO-VGP-PS-0388", successor="WO-VGP-AUR-0107", dep_type="Finish-to-start", lag_days=0),
    dict(predecessor="WO-VGP-MS-0391", successor="WO-VGP-AUR-0107", dep_type="Finish-to-start", lag_days=0),
    dict(predecessor="WO-VGP-AUR-0107", successor="WO-VGP-ACC-0107", dep_type="Finish-to-start", lag_days=0),
    dict(predecessor="WO-VGP-ACC-0107", successor=C.HERO_MILESTONE_ID, dep_type="Milestone", lag_days=0),
])

# Milestone impact scenarios (critical-path roll-up)
CHAIN = 23
due = d("2027-01-29")
scen = []
for name, receipt, note in [
    ("Baseline (supplier promise)", IMU_PROMISE, "Corvane original promise date"),
    ("Corvane revised date (+6 weeks)", IMU_PROMISE + D(days=C.DELAY_DAYS), "Per Corvane delay notice"),
    ("Expedite from Corvane", IMU_PROMISE + D(days=C.DELAY_DAYS - 4), "Corvane says expedite recovers at most 4 days (line down)"),
    ("New order from Brightwater", TODAY + D(weeks=36), "36-week lead time on a new order"),
    ("Transfer 8x NU-30B from TALON-SR", TODAY + D(days=2), "Inter-program transfer, Tucson to Huntsville"),
]:
    finish = receipt + D(days=CHAIN)
    var = (finish - due).days
    scen.append(dict(milestone_id=C.HERO_MILESTONE_ID, scenario=name, imu_receipt_date=receipt,
                     projected_lot1_completion=finish, milestone_due_date=due, days_late=max(var, 0),
                     schedule_margin_days=-var, meets_milestone=var <= 0,
                     critical_path="PO 4501-22817 > WO-VGP-RI-0412 > WO-VGP-GS-0412 > WO-VGP-AUR-0107 > WO-VGP-ACC-0107 > Lot 1",
                     notes=note))
milestone_impact = pd.DataFrame(scen)

# --------------------------------------------------------------------------
# Unstructured text: supplier emails, document excerpts, spec extracts
# --------------------------------------------------------------------------
new_date = (IMU_PROMISE + D(days=C.DELAY_DAYS))
emails = pd.DataFrame([
    dict(email_id="EM-1001", received_at=ts("2026-12-03 07:42"), from_name="Mark Hollis",
         from_address="m.hollis@corvane-nav.example", supplier_id=C.LATE_SUPPLIER_ID,
         subject=f"URGENT: IMU-T7 revised ship date - HDS PO {C.HERO_PO}",
         body=(f"Alex,\n\nI'm writing to let you know about a production issue affecting your order. "
               f"On Monday our fiber-optic gyro coil winding line in Nashua went down after a failure in the "
               f"precision winding spindle. The replacement spindle comes from a single overseas source, and we "
               f"don't expect the line to be requalified for about five weeks.\n\n"
               f"As a result, the 8 IMU-T7 units (CNV-T7-100) on PO {C.HERO_PO} will not ship on {fd(IMU_PROMISE)}. "
               f"Our revised ship date is {new_date:%d %B %Y}. We looked at expediting, but with the line down "
               f"the most we can recover is about four days. We have no finished-goods inventory of this "
               f"configuration.\n\nI'm sorry for the impact this has on VANGUARD. I'll send weekly updates on "
               f"the spindle replacement and requalification.\n\nMark Hollis\nDirector, Customer Programs\n"
               f"Corvane Navigation | Nashua, NH"),
         category="Supplier delay notice", priority="Critical",
         x_part_number="CNV-T7-100 (HDS VGP-IMU-T7)", x_po_number=C.HERO_PO, x_original_date=IMU_PROMISE,
         x_revised_date=new_date, x_delay_days=C.DELAY_DAYS,
         x_root_cause="FOG coil winding line down (spindle failure); requalification ~5 weeks",
         x_expedite_possible="No - max 4 days recovery", x_confidence=0.97),
    dict(email_id="EM-1002", received_at=ts("2026-12-02 16:10"), from_name="Ridgeline Composites ASN",
         from_address="asn@ridgeline-comp.example", supplier_id=None,
         subject="ASN: Motor case stage 2 - 6 units shipped", body=f"Advance ship notice. 6 units shipped via FedEx Freight. ETA {d('2026-12-05'):%m/%d}.",
         category="Advance ship notice", priority="Normal", x_part_number="VGP-SRM-0101", x_po_number="4501-23110",
         x_original_date=d("2026-12-05"), x_revised_date=d("2026-12-05"), x_delay_days=0, x_root_cause=None,
         x_expedite_possible=None, x_confidence=0.93),
    dict(email_id="EM-1003", received_at=ts("2026-12-02 11:25"), from_name="Summit Optics Quality",
         from_address="quality@summit-optics.example", supplier_id=None,
         subject="Seeker dome lot 24-118 CoC attached", body="Certificate of conformance attached for seeker dome lot 24-118.",
         category="Quality document", priority="Normal", x_part_number="VGP-SKR-0410", x_po_number="4501-22931",
         x_original_date=None, x_revised_date=None, x_delay_days=None, x_root_cause=None, x_expedite_possible=None,
         x_confidence=0.9),
    dict(email_id="EM-1004", received_at=ts("2026-12-01 09:03"), from_name="Granite Microsystems",
         from_address="sales@granite-micro.example", supplier_id=None,
         subject=f"{d('2027-02-01').year} pricing update - rad-hard FPGA", body=f"Effective {d('2027-02-01'):%b} 1, {d('2027-02-01').year}, pricing on rad-hard FPGAs increases 4.5%.",
         category="Commercial notice", priority="Low", x_part_number="VGP-FPG-0330", x_po_number=None,
         x_original_date=None, x_revised_date=None, x_delay_days=None, x_root_cause=None, x_expedite_possible=None,
         x_confidence=0.88),
])

DATASHEET_PATH = f"{C.VOLUME_PATH}/docs/Brightwater_NU-30B_Datasheet.pdf"
docs = pd.DataFrame([
    dict(doc_id="DOC-DS-NU30B", doc_type="Supplier datasheet (PDF)", program_id=C.DONOR_PROGRAM, part_id=C.DONOR_PART_ID,
         source_system="PLM (Teamcenter) - supplier data", title="Brightwater Inertial NU-30B Navigation Unit Datasheet, Rev D",
         file_path=DATASHEET_PATH,
         text=(f"NU-30B tactical-grade 3-axis fiber-optic gyro navigation unit. Gyro bias stability 0.05 deg/hr. ARW 0.012 "
               f"deg/rt-hr. Accelerometer bias 50 ug. Mass 0.74 kg. 12 W at 28 VDC. MIL-DTL-38999 Series III 37-pin. "
               f"-54 to +85 C. Built to HDS SCD {C.SCD} Rev C. NSN {C.NSN}. Qualified per {C.QTP}.")),
    dict(doc_id="DOC-ECN-0319", doc_type="Engineering change notice", program_id=None, part_id=None,
         source_system="PLM (Teamcenter)", title=f"ECN-24-0319: Add second approved source to SCD {C.SCD}",
         file_path=None,
         text=(f"Engineering Change Notice ECN-24-0319 (approved {d('2024-09-12')}). Source control drawing {C.SCD} "
               f"(IMU, tactical, fiber-optic gyro) is revised to Rev C to list two approved sources: "
               f"(1) Corvane Navigation, CAGE 3KV71, P/N CNV-T7-100; (2) Brightwater Inertial, CAGE 6BW42, "
               f"P/N NU-30B. Both sources are interchangeable for form, fit and function. Both qualified to {C.QTP}.")),
    dict(doc_id="DOC-FAI-NU30B", doc_type="First Article Inspection (AS9102)", program_id=C.DONOR_PROGRAM, part_id=C.DONOR_PART_ID,
         source_system="QMS", title="FAIR 25-0412: Brightwater NU-30B, TALON-SR",
         file_path=None,
         text=(f"AS9102 First Article Inspection Report 25-0412. Part NU-30B, Brightwater Inertial, CAGE 6BW42. "
               f"Drawing: HDS SCD {C.SCD} Rev C. 62 of 62 characteristics accepted. Functional acceptance per "
               f"{C.QTP}: bias stability 0.041 deg/hr (req 0.05 max). Result: ACCEPT. Inspector: R. Okafor.")),
    dict(doc_id="DOC-RCV-TSR-0724", doc_type="Receiving inspection record", program_id=C.DONOR_PROGRAM, part_id=C.DONOR_PART_ID,
         source_system="ERP (SAP S/4HANA QM)", title="Receiving inspection: PO 4501-19734, 8x NU-30B",
         file_path=None,
         text=(f"Received 8 units NU-30B against PO 4501-19734 on {d('2026-07-24')}. CoC and ATP data packages complete. "
               f"Stored in bonded stores TSR-BONDED-STORES-2. Allocated to Lot 5 guidance build WO-TSR-2210 (need {d('2027-08-16')}).")),
    dict(doc_id="DOC-PO-22817", doc_type="Purchase order line text", program_id=C.HERO_PROGRAM, part_id=C.HERO_PART_ID,
         source_system="ERP (SAP S/4HANA MM)", title=f"PO {C.HERO_PO} line 10", file_path=None, text=hero_line["line_text"]),
    dict(doc_id="DOC-PO-19734", doc_type="Purchase order line text", program_id=C.DONOR_PROGRAM, part_id=C.DONOR_PART_ID,
         source_system="ERP (SAP S/4HANA MM)", title="PO 4501-19734 line 10", file_path=None, text=donor_line["line_text"]),
])

SPEC_ATTRS = ["Gyro bias stability", "Angle random walk", "Accelerometer bias", "Sensing axes", "Mass",
              "Power", "Input voltage", "Connector", "Operating temperature", "Envelope", "Data interface", "Shock"]
SPEC = {
    C.HERO_PART_ID: ["0.05 deg/hr", "0.012 deg/rt-hr", "50 ug", "3 gyro + 3 accel", "0.75 kg", "12 W", "28 VDC",
                     "MIL-DTL-38999 Ser III 37-pin", "-54 to +85 C", "102 x 102 x 95 mm", "RS-422 @ 2 kHz", "100 g, 6 ms"],
    C.DONOR_PART_ID: ["0.05 deg/hr", "0.012 deg/rt-hr", "50 ug", "3 gyro + 3 accel", "0.74 kg", "12 W", "28 VDC",
                      "MIL-DTL-38999 Ser III 37-pin", "-54 to +85 C", "102 x 102 x 95 mm", "RS-422 @ 2 kHz", "100 g, 6 ms"],
    "PRT-KCM-0047": ["1.0 deg/hr", "0.15 deg/rt-hr", "500 ug", "3 gyro + 3 accel", "0.31 kg", "4 W", "28 VDC",
                     "Micro-D 25-pin", "-40 to +85 C", "64 x 64 x 48 mm", "RS-422 @ 400 Hz", "50 g, 11 ms"],
    "PRT-RAD-0066": ["10 deg/hr", "0.3 deg/rt-hr", "2 mg", "3 gyro + 3 accel", "0.18 kg", "2 W", "5-36 VDC",
                     "M12 8-pin", "-40 to +70 C", "50 x 50 x 32 mm", "CAN 2.0B", "30 g, 11 ms"],
}
SPEC_SRC = {C.HERO_PART_ID: "DOC-PO-22817 / Corvane CNV-T7 datasheet", C.DONOR_PART_ID: "DOC-DS-NU30B",
            "PRT-KCM-0047": "KESTREL-CM supplier datasheet", "PRT-RAD-0066": "RAMPART-AD supplier datasheet"}
spec_rows = [dict(part_id=pid, attribute=a, value=v, source_doc=SPEC_SRC[pid], extracted_by="ai_parse_document + ai_extract")
             for pid, vals in SPEC.items() for a, v in zip(SPEC_ATTRS, vals)]
spec_extract = pd.DataFrame(spec_rows)

# Equivalence candidates for IMU-T7 (precomputed match scores)
cands = [
    (C.DONOR_PART_ID, C.DONOR_PROGRAM, C.NEW_SUPPLIER_ID, 0.97, True, True, True, True, 0.91),
    ("PRT-KCM-0047", "KESTREL-CM", None, 0.41, False, False, False, False, 0.72),
    ("PRT-RAD-0066", "RAMPART-AD", None, 0.18, False, False, False, False, 0.64),
]
eq_rows, ev_rows = [], []
for rank, (cpid, cprog, csup, spec_sim, nsn_m, scd_m, qtp_m, ecn_m, txt_sim) in enumerate(cands, 1):
    cpart = parts.set_index("part_id").loc[cpid]
    csup = cpart.primary_supplier_id
    overall = round(0.4 * spec_sim + 0.15 * nsn_m + 0.15 * scd_m + 0.1 * qtp_m + 0.1 * ecn_m + 0.1 * txt_sim, 3)
    eq_rows.append(dict(target_part_id=C.HERO_PART_ID, candidate_part_id=cpid, candidate_part_number=cpart.part_number,
                        candidate_nomenclature=cpart.nomenclature, candidate_supplier_part_number=cpart.supplier_part_number,
                        candidate_program_id=cprog, candidate_supplier_id=csup, spec_similarity=spec_sim,
                        nsn_match=nsn_m, scd_match=scd_m, qualification_match=qtp_m, ecn_approved_alternate=ecn_m,
                        text_similarity=txt_sim, match_score=overall, match_rank=rank,
                        verdict="Approved alternate - form/fit/function equivalent" if rank == 1 else "Not equivalent - spec mismatch"))
ev = [
    ("NSN cross-reference", True, f"Both part numbers map to NSN {C.NSN}", "DOC-DS-NU30B"),
    ("Source control drawing", True, f"NU-30B built to HDS SCD {C.SCD} Rev C (found in PO 4501-19734 text, not in part master)", "DOC-PO-19734"),
    ("Datasheet specs (12 attributes)", True, "11 of 12 exact; mass within 0.01 kg (0.74 vs 0.75)", "DOC-DS-NU30B"),
    ("Qualification record", True, f"FAIR 25-0412 accepted to {C.QTP}; bias stability 0.041 deg/hr", "DOC-FAI-NU30B"),
    ("Engineering approval", True, f"ECN-24-0319 lists NU-30B as approved second source on SCD {C.SCD}", "DOC-ECN-0319"),
    ("PO text semantic match", True, "'NAV UNIT FOG 3-AXIS' ~ 'IMU, TACTICAL FOG' (similarity 0.91)", "DOC-PO-19734"),
]
for sig, ok, det, src in ev:
    ev_rows.append(dict(target_part_id=C.HERO_PART_ID, candidate_part_id=C.DONOR_PART_ID, signal=sig, matched=ok,
                        detail=det, source_doc_id=src))
for cpid, det in [("PRT-KCM-0047", "MEMS, bias stability 1.0 deg/hr (20x worse); different connector"),
                  ("PRT-RAD-0066", "Industrial MEMS, 10 deg/hr; not qualified for flight")]:
    ev_rows.append(dict(target_part_id=C.HERO_PART_ID, candidate_part_id=cpid, signal="Datasheet specs (12 attributes)",
                        matched=False, detail=det, source_doc_id=None))
equivalence = pd.DataFrame(eq_rows)
evidence = pd.DataFrame(ev_rows)

# --------------------------------------------------------------------------
# Meridian Risk Intelligence (third-party, via Open Sharing / Marketplace)
# --------------------------------------------------------------------------
fin_rows, firmo_rows = [], []
for s in suppliers.itertuples():
    if s.supplier_id == C.LATE_SUPPLIER_ID:
        fsc, fail_pct, paydex, trend, emp, rev, yrs, own, dpct = 4, 88, 61, "Deteriorating", 240, 58e6, 19, "Private (PE-backed, 2023 LBO)", 0.92
    elif s.supplier_id == C.NEW_SUPPLIER_ID:
        fsc, fail_pct, paydex, trend, emp, rev, yrs, own, dpct = 1, 9, 80, "Stable", 1100, 412e6, 34, "Private (family-owned)", 0.64
    else:
        fsc = int(rng.choice([1, 2, 3, 4, 5], p=[0.3, 0.33, 0.22, 0.11, 0.04]))
        fail_pct = int(np.clip(fsc * 18 + rng.integers(-12, 12), 1, 99))
        paydex = int(np.clip(84 - fsc * 5 + rng.integers(-4, 5), 30, 90))
        trend = str(rng.choice(["Improving", "Stable", "Deteriorating"], p=[0.2, 0.62, 0.18]))
        emp = int(rng.lognormal(5.3, 1.0))
        rev = float(round(emp * rng.uniform(160e3, 320e3), -5))
        yrs = int(rng.integers(6, 70))
        own = str(rng.choice(["Private", "Private (PE-backed)", "Public", "Subsidiary of public co."]))
        dpct = float(round(rng.uniform(0.2, 1.0), 2))
    fin_rows.append(dict(duns=s.duns, legal_name=s.supplier_name + (" LLC" if s.small_business else " Inc."),
                         financial_stress_class=fsc, failure_score_percentile=fail_pct, paydex=paydex,
                         risk_trend=trend, as_of_date=d("2026-11-30")))
    firmo_rows.append(dict(duns=s.duns, legal_name=s.supplier_name + (" LLC" if s.small_business else " Inc."),
                           employees=emp, annual_revenue_usd=rev, years_in_business=yrs, ownership=own,
                           defense_revenue_pct=dpct, hq_state=s.hq_state))
mer_fin = pd.DataFrame(fin_rows)
mer_firmo = pd.DataFrame(firmo_rows)

# --------------------------------------------------------------------------
# Digital thread source systems + ontology metadata
# --------------------------------------------------------------------------
source_systems = pd.DataFrame([
    dict(system="ERP", product="SAP S/4HANA", domain="Purchase orders, inventory, receipts", feeds="po_lines, inventory_index", cadence="15 min CDC"),
    dict(system="MES", product="Siemens Opcenter", domain="Work orders, build status", feeds="work_orders, wo_materials", cadence="5 min"),
    dict(system="PLM", product="Siemens Teamcenter", domain="Parts, drawings, SCDs, ECNs", feeds="parts_master, documents", cadence="Hourly"),
    dict(system="QMS", product="ETQ Reliance", domain="FAI, escapes, MRB", feeds="quality_escapes, documents", cadence="Hourly"),
    dict(system="Supplier portal", product="SAP Ariba", domain="Supplier notices, ASNs, CoCs", feeds="supplier_emails", cadence="Streaming"),
    dict(system="Schedule", product="Oracle Primavera P6", domain="IMS, milestones, dependencies", feeds="milestones, schedule_dependencies", cadence="Nightly"),
    dict(system="Third-party risk", product="Meridian Risk Intelligence", domain="Supplier financial health", feeds="meridian_*", cadence="Open Sharing (daily)"),
])
onto_entities = pd.DataFrame([
    ("Program", "programs", "A funded HDS program (contract)"),
    ("Milestone", "milestones", "Contractual or evaluated schedule event"),
    ("Assembly", "assemblies", "Built-up section of the deliverable"),
    ("Work Order", "work_orders", "Shop-floor job in MES"),
    ("Part", "parts_master", "Configuration-controlled item in PLM"),
    ("Purchase Order", "po_lines", "Supplier order line in ERP"),
    ("Supplier", "suppliers", "Approved supplier"),
    ("Inventory", "inventory_index", "On-hand stock by program and site"),
    ("Document", "documents", "Datasheets, FAIs, ECNs, notices"),
], columns=["entity", "table_name", "description"])
onto_rel = pd.DataFrame([
    ("Program", "Milestone", "program_id"), ("Milestone", "Work Order", "milestone_id"),
    ("Work Order", "Assembly", "assembly_id"), ("Work Order", "Part", "part_id"),
    ("Part", "Purchase Order", "part_id"), ("Purchase Order", "Supplier", "supplier_id"),
    ("Part", "Supplier", "primary_supplier_id"), ("Part", "Inventory", "part_id"),
    ("Inventory", "Program", "program_id"), ("Document", "Part", "part_id"),
    ("Assembly", "Assembly", "parent_assembly_id"), ("Purchase Order", "Program", "program_id"),
], columns=["from_entity", "to_entity", "join_key"])

# --------------------------------------------------------------------------
TABLES = {
    "programs": (programs, "HDS programs and contracts (synthetic)."),
    "suppliers": (suppliers, "Approved suppliers with CAGE and DUNS identifiers."),
    "parts_master": (parts, "PLM part master: part numbers, nomenclature, NSN, SCD, lead time, sourcing flags."),
    "po_lines": (po, "ERP purchase order lines with promise, revised and receipt dates (24 months)."),
    "quality_escapes": (quality, "QMS supplier quality escapes."),
    "inventory_index": (inventory, "Enterprise inventory by program and site. Cross-program fields are governed by program-boundary policy."),
    "milestones": (milestones, "Integrated master schedule milestones (P6)."),
    "assemblies": (assemblies, "Deliverable assembly structure."),
    "work_orders": (work_orders, "MES work orders for the Lot 1 build and related programs."),
    "wo_materials": (wo_materials, "Material requirements by work order."),
    "schedule_dependencies": (dependencies, "IMS logic links from PO receipts through work orders to milestones."),
    "milestone_impact": (milestone_impact, "Critical-path roll-up of Lot 1 completion under supply scenarios."),
    "supplier_emails": (emails, "Supplier notices ingested from the portal and inbox, with ai_extract fields (x_*)."),
    "documents": (docs, "Unstructured documents: datasheets, ECNs, FAIs, receiving records, PO text."),
    "part_spec_extract": (spec_extract, "Specs extracted from datasheets with ai_parse_document + ai_extract."),
    "part_equivalence": (equivalence, "Form-fit-function equivalent candidates scored across all programs."),
    "part_equivalence_evidence": (evidence, "Per-signal evidence trail for each equivalence candidate."),
    "meridian_supplier_financial_risk": (mer_fin, "Meridian Risk Intelligence financial stress scores (Open Sharing / Marketplace). Class 1 = lowest risk, 5 = highest."),
    "meridian_firmographics": (mer_firmo, "Meridian Risk Intelligence firmographics (Open Sharing / Marketplace)."),
    "source_systems": (source_systems, "Digital thread source systems feeding the lakehouse."),
    "ontology_entities": (onto_entities, "Business ontology entities mapped to UC tables."),
    "ontology_relationships": (onto_rel, "Business ontology relationships and join keys."),
}

if __name__ == "__main__":
    # Legacy path (parquet -> load.py -> halcyon_scm, the live demo). Dates now roll by default, so require an
    # explicit pin to avoid silently shifting the live demo. The rebuilt backend uses export_raw.py instead.
    import os, sys
    if not os.environ.get("GSC_DEMO_TODAY"):
        sys.exit("Legacy parquet build: set GSC_DEMO_TODAY=2026-12-03 to reproduce halcyon_scm (B02+ uses export_raw.py).")
    OUT.mkdir(exist_ok=True)
    meta = {}
    for name, (df, comment) in TABLES.items():
        df = df.copy()
        for col in df.columns:  # normalise date columns for parquet
            if df[col].map(lambda v: isinstance(v, date) and not isinstance(v, pd.Timestamp)).any():
                df[col] = pd.to_datetime(df[col]).dt.date
        for col in df.select_dtypes(include=["datetime64[ns]"]).columns:
            df[col] = df[col].astype("datetime64[us]")
        df.to_parquet(OUT / f"{name}.parquet", index=False)
        meta[name] = comment
        print(f"{name:36s} {len(df):>7,d} rows")
    (OUT / "_comments.json").write_text(json.dumps(meta, indent=2))
    ll = parts[parts.long_lead]
    print(f"\nsuppliers={len(suppliers)}  long-lead single-source={ll.single_source.mean():.0%}")
    hist = po[po.on_time.notna()]
    for sid in (C.LATE_SUPPLIER_ID, C.NEW_SUPPLIER_ID):
        h = hist[hist.supplier_id == sid]
        print(sid, f"OTD={h.on_time.mean():.0%} lines={len(h)} programs={po[po.supplier_id == sid].program_id.nunique()}")
    print(milestone_impact[["scenario", "projected_lot1_completion", "days_late", "schedule_margin_days"]].to_string())
