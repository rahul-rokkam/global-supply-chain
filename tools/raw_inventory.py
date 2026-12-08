"""Write evidence/02_raw_inventory.md: what is in the landing and holdback volumes (live listing), a short
sample of each file type, the planted mess, and the raw-only recomputation of the fixed numbers.

Usage:  .venv/bin/python tools/raw_inventory.py
"""
import json
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from databricks.sdk import WorkspaceClient

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "data_gen" / "build"
w = WorkspaceClient(profile="fevm-global-supply-chain")
VOLS = {"landing": "/Volumes/rahul_rokkam/halcyon_scm_v2/landing", "holdback": "/Volumes/rahul_rokkam/halcyon_scm_v2/holdback"}


def walk(p):
    for e in w.files.list_directory_contents(p):
        if e.is_directory:
            yield from walk(e.path)
        else:
            yield e


def group(path: str, vol: str) -> str:
    rel = path[len(vol) + 1:]
    parts = rel.split("/")
    return "/".join(parts[:2]) if parts[0] in ("sap", "plm", "mes", "portal", "meridian") else parts[0]


def sample(rel: str, n=3) -> str:
    f = next(iter(sorted((BUILD / "landing").glob(rel))), None)
    if f is None:
        return ""
    if f.suffix == ".json":
        return json.dumps(json.loads(f.read_text()), indent=1)[:700]
    return "\n".join(f.read_text().splitlines()[: n + 1])[:900]


def main():
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    reg = json.loads((BUILD / "landing" / "_registry.json").read_text())
    planted = json.loads((BUILD / "planted.json").read_text())
    out = ["# B02 raw inventory", "",
           f"Generated {now} by tools/raw_inventory.py from the live workspace (volume listing) and the local build "
           "it was uploaded from.", "",
           "This proves the raw source-system exports landed, shows what each looks like, and lists the planted mess "
           "with counts. The last section recomputes every fixed story number from these raw files alone.", "",
           f"`demo_today` = **{reg['demo_today']}** (story authored at {reg['base_today']}, shifted {reg['shift_days']} days; seed {reg['seed']}).", ""]
    for vol, root in VOLS.items():
        stats = defaultdict(lambda: [0, 0])
        for e in walk(root):
            g = group(e.path, root)
            stats[g][0] += 1
            stats[g][1] += e.file_size or 0
        out += [f"## Volume `{vol}`", "", "| Folder | Files | KB |", "|---|---:|---:|"]
        out += [f"| `{g}` | {n} | {kb / 1024:,.0f} |" for g, (n, kb) in sorted(stats.items())]
        out += [f"| **total** | **{sum(v[0] for v in stats.values())}** | |", ""]

    out += ["## Samples", ""]
    for title, rel in [("SAP purchasing (EKPO)", "sap/po/*/EKPO_*.csv"), ("SAP PO manifest", "sap/po/*/_MANIFEST_*.json"),
                       ("SAP goods receipts (MSEG)", "sap/gr/*/MSEG_*.csv"), ("SAP vendors (LFA1, `;`)", "sap/vendors/LFA1_full_*.csv"),
                       ("SAP stock (MARD)", "sap/stock/MARD_*.csv"), ("SAP reservations (RESB)", "sap/stock/RESB_*.csv"),
                       ("PLM items (JSON lines)", "plm/items/*.jsonl"), ("PLM document registry", "plm/documents/documents.jsonl"),
                       ("MES work orders", "mes/work_orders/*.csv"), ("P6 schedule (XML)", "p6/*.xml"), ("QMS NCRs", "qms/NCR_*.csv"),
                       ("Portal message (hero)", "portal/inbox/*/EM-1001.json")]:
        out += [f"### {title}", "```", sample(rel), "```", ""]

    out += ["## Planted mess", "", "| Item | Value |", "|---|---|"]
    out += [f"| `{k}` | {json.dumps(v) if isinstance(v, dict) else v} |" for k, v in planted.items() if k != "demo_today"]
    chk = subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "check_raw.py")], capture_output=True, text=True)
    out += ["", "## Fixed numbers recomputed from raw files only (tools/check_raw.py)", "", "```", chk.stdout.strip(), "```", ""]
    (ROOT / "evidence" / "02_raw_inventory.md").write_text("\n".join(out))
    print(json.dumps({"written": "evidence/02_raw_inventory.md", "check_raw_exit": chk.returncode}))


if __name__ == "__main__":
    main()
