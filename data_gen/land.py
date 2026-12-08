"""B02: upload data_gen/build/{landing,holdback} to UC volumes in rahul_rokkam.halcyon_scm_v2.

Usage:  .venv/bin/python -I data_gen/land.py [--reset] [--release-holdback]

- Creates the schema and the volumes `landing` and `holdback` if missing.
- Idempotent: files are overwritten in place. If the volume already holds a different demo_today, it refuses
  unless --reset (wipes both volumes; the pipeline then needs a full refresh, since its checkpoints point at old files).
- --release-holdback copies the held-back files into landing (the live "new data arrives" step, B11).
"""
import argparse
import io
import json
import sys
from pathlib import Path

from databricks.sdk import WorkspaceClient
from databricks.sdk.errors import NotFound
from databricks.sdk.service.sql import StatementState

import config as C

BUILD = Path(__file__).resolve().parent / "build"
VOL = {"landing": f"/Volumes/{C.CATALOG}/{C.SCHEMA_V2}/landing", "holdback": f"/Volumes/{C.CATALOG}/{C.SCHEMA_V2}/holdback"}
w = WorkspaceClient(profile=C.PROFILE)


def sql(stmt: str):
    r = w.statement_execution.execute_statement(statement=stmt, warehouse_id=C.WAREHOUSE_ID, wait_timeout="50s")
    while r.status.state in (StatementState.PENDING, StatementState.RUNNING):
        r = w.statement_execution.get_statement(r.statement_id)
    if r.status.state != StatementState.SUCCEEDED:
        raise RuntimeError(r.status.error.message.splitlines()[0])


def remote_files(root: str):
    try:
        for e in w.files.list_directory_contents(root):
            if e.is_directory:
                yield from remote_files(e.path)
            else:
                yield e.path
    except NotFound:
        return


def wipe(root: str) -> int:
    n = 0
    for p in list(remote_files(root)):
        w.files.delete(p)
        n += 1
    return n


def upload(local_root: Path, vol: str) -> int:
    n = 0
    for f in sorted(p for p in local_root.rglob("*") if p.is_file()):
        with open(f, "rb") as fh:
            w.files.upload(f"{vol}/{f.relative_to(local_root).as_posix()}", fh, overwrite=True)
        n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true")
    ap.add_argument("--release-holdback", action="store_true")
    a = ap.parse_args()

    if a.release_holdback:
        n = upload(BUILD / "holdback", VOL["landing"])
        print(json.dumps({"released_holdback_files": n}))
        return

    local = json.loads((BUILD / "landing" / "_registry.json").read_text())
    sql(f"CREATE SCHEMA IF NOT EXISTS {C.FQ_V2} COMMENT 'Halcyon Defense Systems (fictional) - VANGUARD-GPI rebuilt backend. "
        "Raw source-system exports in volume landing, processed by the Lakeflow pipeline. Synthetic.'")
    sql(f"CREATE VOLUME IF NOT EXISTS {C.FQ_V2}.landing COMMENT 'Raw source-system exports as delivered (SAP, PLM, MES, P6, QMS, portal, Meridian, PDFs)'")
    sql(f"CREATE VOLUME IF NOT EXISTS {C.FQ_V2}.holdback COMMENT 'Files held back for the live new-data-arrives run'")

    try:
        remote = json.loads(w.files.download(f"{VOL['landing']}/_registry.json").contents.read())
    except NotFound:
        remote = None
    wiped = 0
    if remote and remote["demo_today"] != local["demo_today"]:
        if not a.reset:
            sys.exit(f"Volume holds demo_today={remote['demo_today']}, build has {local['demo_today']}. "
                     "Re-run with --reset (then full-refresh the pipeline).")
    if a.reset:
        wiped = wipe(VOL["landing"]) + wipe(VOL["holdback"])
    n_land = upload(BUILD / "landing", VOL["landing"])
    n_hold = upload(BUILD / "holdback", VOL["holdback"])
    print(json.dumps({"schema": C.FQ_V2, "demo_today": local["demo_today"], "wiped": wiped,
                      "uploaded_landing": n_land, "uploaded_holdback": n_hold}))


if __name__ == "__main__":
    main()
