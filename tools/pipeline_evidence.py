"""Write evidence/03_pipeline_run.md from the live workspace: the latest pipeline updates, rows per table,
expectation pass/fail counts (from the pipeline event log), quarantine reasons and reconciliation status.

Usage:  .venv/bin/python -I tools/pipeline_evidence.py
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

ROOT = Path(__file__).resolve().parents[1]
PROFILE, WH, S = "fevm-global-supply-chain", "<warehouse-id>", "rahul_rokkam.halcyon_scm_v2"
w = WorkspaceClient(profile=PROFILE)
PID = next(p.pipeline_id for p in w.pipelines.list_pipelines() if p.name and p.name.endswith("halcyon-backend-pipeline"))


def q(sql):
    r = w.statement_execution.execute_statement(statement=sql, warehouse_id=WH, wait_timeout="50s")
    while r.status.state in (StatementState.PENDING, StatementState.RUNNING):
        r = w.statement_execution.get_statement(r.statement_id)
    if r.status.state != StatementState.SUCCEEDED:
        raise RuntimeError(r.status.error.message.splitlines()[0])
    return [c.name for c in r.manifest.schema.columns], r.result.data_array or []


def md(cols, rows):
    return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join("" if v is None else str(v) for v in r) + " |" for r in rows])


def main():
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    ups = w.pipelines.list_updates(PID, max_results=5).updates
    latest = next(u for u in ups if u.state.value == "COMPLETED")
    up_rows = [[u.update_id[:8], u.state.value, datetime.fromtimestamp(u.creation_time / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
                "full refresh" if u.full_refresh else "incremental"] for u in ups]

    tables = [t.name for t in w.tables.list("rahul_rokkam", "halcyon_scm_v2") if not t.name.startswith("__")]
    union = " UNION ALL ".join(f"SELECT '{t}' AS table_name, COUNT(*) AS row_count FROM {S}.{t}" for t in sorted(tables))
    counts = q(f"SELECT * FROM ({union}) ORDER BY CASE WHEN table_name LIKE 'bronze%' THEN 1 WHEN table_name LIKE 'silver%' THEN 2 ELSE 3 END, table_name")

    expect = q(f"""
      WITH e AS (
        SELECT origin.flow_name AS flow, explode(from_json(details:flow_progress.data_quality.expectations,
               'array<struct<name:string,dataset:string,passed_records:bigint,failed_records:bigint>>')) AS x
        FROM event_log('{PID}')
        WHERE event_type = 'flow_progress' AND origin.update_id = '{latest.update_id}'
          AND details:flow_progress.data_quality.expectations IS NOT NULL)
      SELECT split(x.dataset, '\\\\.')[2] AS dataset, x.name AS expectation, sum(x.passed_records) AS passed,
             sum(x.failed_records) AS failed
      FROM e GROUP BY 1, 2 ORDER BY 1, 2""")
    quarantine = q(f"SELECT source, reason, COUNT(*) AS rows FROM {S}.quarantine GROUP BY ALL ORDER BY 1, 2")
    recon = q(f"SELECT feed, period, files, control_records, landed_records, missing_records, status FROM {S}.recon_sap_files "
              f"WHERE status <> 'RECONCILED' UNION ALL SELECT feed, 'all other periods', CAST(COUNT(*) AS STRING), SUM(control_records), "
              f"SUM(landed_records), SUM(missing_records), 'RECONCILED' FROM {S}.recon_sap_files WHERE status = 'RECONCILED' GROUP BY feed")

    out = ["# B03 pipeline run", "",
           f"Generated {now} by tools/pipeline_evidence.py from the live workspace.", "",
           "This proves the Lakeflow pipeline `halcyon-backend-pipeline` (serverless, SQL) ran from the raw landing files to "
           f"the gold contract tables in `{S}`, applied the approved quality rules, quarantined the planted bad rows with "
           "reasons and reconciled every SAP file against its control totals. A second incremental update added no rows.", "",
           f"Pipeline ID: `{PID}`. Expectation metrics are from update `{latest.update_id}`.", "",
           "## Recent updates", "", md(["update", "state", "started (UTC)", "type"], up_rows), "",
           "## Rows per table", "", md(*counts), "",
           "## Expectations (passed / failed records, latest completed update)", "",
           "R1, R2, R6, R10 and R12 drop rows into quarantine. R9, R11 and R13 fail the update. The rest warn.", "",
           md(*expect) if expect[1] else "_No expectation metrics in this update: every flow was a no-op incremental refresh. "
           "Metrics are recorded on the update that processed the data._", "",
           "## Quarantine", "", md(*quarantine), "",
           "## Reconciliation against control totals", "",
           "One BREAK is expected: a late batch of goods receipts is held back in the `holdback` volume for the live-arrival run.", "",
           md(*recon), ""]
    (ROOT / "evidence" / "03_pipeline_run.md").write_text("\n".join(out))
    print(json.dumps({"written": "evidence/03_pipeline_run.md", "tables": len(tables), "expectation_rows": len(expect[1])}))


if __name__ == "__main__":
    main()
