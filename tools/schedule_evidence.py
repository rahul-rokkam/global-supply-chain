"""B04 evidence: writes evidence/04_schedule_engine.md from the live v2 tables.

Usage:  .venv/bin/python -I tools/schedule_evidence.py [--schema halcyon_scm_v2]
"""
import argparse
from datetime import datetime, timezone
from pathlib import Path

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

ROOT = Path(__file__).resolve().parents[1]
CATALOG, WAREHOUSE_ID, PROFILE = "rahul_rokkam", "<warehouse-id>", "fevm-global-supply-chain"


def table(w, sql):
    r = w.statement_execution.execute_statement(statement=sql, warehouse_id=WAREHOUSE_ID, wait_timeout="50s")
    while r.status.state in (StatementState.PENDING, StatementState.RUNNING):
        r = w.statement_execution.get_statement(r.statement_id)
    if r.status.state != StatementState.SUCCEEDED:
        raise RuntimeError(r.status.error.message)
    cols = [c.name for c in r.manifest.schema.columns]
    rows = r.result.data_array or []
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join("" if v is None else str(v) for v in row) + " |" for row in rows]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--schema", default="halcyon_scm_v2")
    a = ap.parse_args()
    S = f"{CATALOG}.{a.schema}"
    w = WorkspaceClient(profile=PROFILE)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    doc = f"""# B04 schedule impact engine

Generated {now} by tools/schedule_evidence.py from `{S}` in the live workspace.

The job `halcyon-backend-job` refreshes the pipeline, then runs `src/schedule/schedule_engine.py`: a forward (early-date)
pass over the Primavera P6 network (`silver_p6_activities`, `silver_p6_relationships`) for each supply scenario in
`schedule_scenarios`, followed by a walk back along the driving predecessors to find the critical path.
Nothing in `milestone_impact` is typed in.

## Scenario inputs (`schedule_scenarios`)

{table(w, f"SELECT scenario_id, scenario, imu_receipt_date, receipt_basis FROM {S}.schedule_scenarios ORDER BY sort_order")}

## Result (`milestone_impact`)

{table(w, f"SELECT scenario_id, imu_receipt_date, projected_lot1_completion, milestone_due_date, days_late, schedule_margin_days, meets_milestone FROM {S}.milestone_impact ORDER BY sort_order")}

## Critical path, Corvane revised scenario (`schedule_projection`)

{table(w, f"SELECT path_seq, activity_id, activity_name, duration_days, early_start, early_finish, driving_predecessor FROM {S}.schedule_projection WHERE scenario_id = 'corvane_revised' AND on_critical_path ORDER BY path_seq")}

## Near-critical work: the Stage 2 work orders feeding integration, per scenario

Float to the driving predecessor of WO-VGP-AUR-0107 (days). Decision 11 (motor WO planned 5 days earlier) is what keeps
the transfer margin at 32: with 1 day of float the motor WO does not drive.

{table(w, f'''WITH aur AS (SELECT scenario_id, early_start FROM {S}.schedule_projection WHERE activity_id = 'WO-VGP-AUR-0107')
SELECT p.scenario_id, p.activity_id, p.early_finish, datediff(aur.early_start, p.early_finish) AS float_days, p.on_critical_path
FROM {S}.schedule_projection p JOIN {S}.schedule_dependencies d ON d.predecessor = p.activity_id AND d.successor = 'WO-VGP-AUR-0107'
JOIN aur USING (scenario_id) JOIN {S}.schedule_scenarios s USING (scenario_id) ORDER BY s.sort_order, p.activity_id''')}
"""
    (ROOT / "evidence" / "04_schedule_engine.md").write_text(doc)
    print("wrote evidence/04_schedule_engine.md")


if __name__ == "__main__":
    main()
