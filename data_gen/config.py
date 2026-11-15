"""Shared constants for the Halcyon Defense Systems demo dataset (all synthetic)."""
from datetime import date

CATALOG = "rahul_rokkam"
SCHEMA = "halcyon_scm"
FQ = f"{CATALOG}.{SCHEMA}"
VOLUME = "raw"
VOLUME_PATH = f"/Volumes/{CATALOG}/{SCHEMA}/{VOLUME}"
PROFILE = "fevm-global-supply-chain"
WAREHOUSE_ID = "<warehouse-id>"

# Demo "today". Every relative date in the story is computed from this.
TODAY = date(2026, 12, 3)
SEED = 20261203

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
