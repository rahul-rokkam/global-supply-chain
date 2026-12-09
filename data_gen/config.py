"""Shared constants for the Halcyon Defense Systems demo dataset (all synthetic)."""
import os
from datetime import date

CATALOG = "rahul_rokkam"
SCHEMA = "halcyon_scm"
FQ = f"{CATALOG}.{SCHEMA}"
VOLUME = "raw"
VOLUME_PATH = f"/Volumes/{CATALOG}/{SCHEMA}/{VOLUME}"
PROFILE = "fevm-global-supply-chain"
WAREHOUSE_ID = "<warehouse-id>"

# Demo "today". The story was authored with BASE_TODAY = 2026-12-03; every date is generated as that
# literal shifted by SHIFT, so all offsets (and hero numbers) are identical for any demo_today.
# Override with GSC_DEMO_TODAY=YYYY-MM-DD; default is the run date.
BASE_TODAY = date(2026, 12, 3)
DEMO_TODAY = date.fromisoformat(os.environ["GSC_DEMO_TODAY"]) if os.environ.get("GSC_DEMO_TODAY") else date.today()
SHIFT = DEMO_TODAY - BASE_TODAY
TODAY = DEMO_TODAY
SEED = 20261203  # fixed: never derive from the date

# Rebuilt backend (B00): raw landing and pipeline target. The legacy load.py still targets SCHEMA.
SCHEMA_V2 = "halcyon_scm_v2"
FQ_V2 = f"{CATALOG}.{SCHEMA_V2}"
LANDING_PATH = f"/Volumes/{CATALOG}/{SCHEMA_V2}/landing"

# ---- Hero storyline -------------------------------------------------------
HERO_PROGRAM = "VANGUARD-GPI"
DONOR_PROGRAM = "TALON-SR"
LATE_SUPPLIER_ID = "SUP-0117"     # Corvane Navigation
NEW_SUPPLIER_ID = "SUP-0042"      # Brightwater Inertial
HERO_PART_ID = "PRT-VGP-0007"     # IMU-T7
DONOR_PART_ID = "PRT-TSR-0030"    # NU-30B
HERO_PO = "4501-22817"
HERO_MILESTONE_ID = "MS-VGP-L1"
DELAY_DAYS = 42                   # +6 weeks
NSN = "6605-01-734-2218"
SCD = "7731-IMU-04"
QTP = "QTP-IMU-118"
