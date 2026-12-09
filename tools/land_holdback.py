"""B11: land held-back data as if it just arrived (the file-arrival trigger then runs the rebuild job).

Usage:  .venv/bin/python tools/land_holdback.py [email|receipts]      (default: email)
  email     the non-hero delay notice EM-3001, dated demo_today, into landing/portal/inbox/<date>/
  receipts  the late SAP receipts batch, into landing/sap/gr/202609/
"""
import sys
from pathlib import Path

from databricks.sdk import WorkspaceClient

ROOT = Path(__file__).resolve().parents[1]
HOLD = ROOT / "data_gen" / "build" / "holdback"
LAND = "/Volumes/rahul_rokkam/halcyon_scm_v2/landing"
what = sys.argv[1] if len(sys.argv) > 1 else "email"
pattern = {"email": "portal/inbox/*/EM-3001.json", "receipts": "sap/gr/*/MSEG_*_2.csv"}[what]
w = WorkspaceClient(profile="fevm-global-supply-chain")
for f in HOLD.glob(pattern):
    target = f"{LAND}/{f.relative_to(HOLD).as_posix()}"
    w.files.upload(target, f.open("rb"), overwrite=True)
    print("landed", target)
