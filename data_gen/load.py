"""Upload generated parquet + the datasheet PDF to a UC volume and (re)create Delta tables.

Usage:  .venv/bin/python data_gen/load.py
"""
import json
from pathlib import Path

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

import config as C

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).parent / "out"
w = WorkspaceClient(profile=C.PROFILE)


def sql(stmt: str):
    r = w.statement_execution.execute_statement(statement=stmt, warehouse_id=C.WAREHOUSE_ID, wait_timeout="50s")
    while r.status.state in (StatementState.PENDING, StatementState.RUNNING):
        r = w.statement_execution.get_statement(r.statement_id)
    if r.status.state != StatementState.SUCCEEDED:
        raise RuntimeError(f"{r.status.error.message}\n--- {stmt[:300]}")
    return r


def q(s: str) -> str:
    return s.replace("'", "''")


if __name__ == "__main__":
    sql(f"CREATE SCHEMA IF NOT EXISTS {C.FQ}")
    sql(f"COMMENT ON SCHEMA {C.FQ} IS 'Halcyon Defense Systems (fictional) - VANGUARD-GPI supply chain demo. "
        "Unified digital thread: ERP, MES, PLM, QMS, supplier portal, schedule, and Meridian third-party risk data. Synthetic.'")
    sql(f"CREATE VOLUME IF NOT EXISTS {C.FQ}.{C.VOLUME} COMMENT 'Raw landing zone: staged files and unstructured documents'")

    comments = json.loads((OUT / "_comments.json").read_text())
    for name in comments:
        with open(OUT / f"{name}.parquet", "rb") as f:
            w.files.upload(f"{C.VOLUME_PATH}/stage/{name}.parquet", f, overwrite=True)
    with open(ROOT / "assets" / "Brightwater_NU-30B_Datasheet.pdf", "rb") as f:
        w.files.upload(f"{C.VOLUME_PATH}/docs/Brightwater_NU-30B_Datasheet.pdf", f, overwrite=True)
    with open(ROOT / "assets" / "Corvane_Delay_Notice_4501-22817.pdf", "rb") as f:
        w.files.upload(f"{C.VOLUME_PATH}/docs/Corvane_Delay_Notice_4501-22817.pdf", f, overwrite=True)
    print("uploaded")

    for name, comment in comments.items():
        sql(f"CREATE OR REPLACE TABLE {C.FQ}.{name} COMMENT '{q(comment)}' AS "
            f"SELECT * FROM read_files('{C.VOLUME_PATH}/stage/{name}.parquet', format => 'parquet')")
        n = sql(f"SELECT COUNT(*) FROM {C.FQ}.{name}").result.data_array[0][0]
        print(f"{name:36s} {n:>7s}")
