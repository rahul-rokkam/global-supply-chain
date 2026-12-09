"""B11 evidence: writes evidence/11_job_run.md for the given rebuild-job runs (task states, durations, summary lines).

Usage:  .venv/bin/python tools/job_evidence.py <label>=<run_id> [<label>=<run_id> ...] [--note "text"]...
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from databricks.sdk import WorkspaceClient

ROOT = Path(__file__).resolve().parents[1]
w = WorkspaceClient(profile="fevm-global-supply-chain")
args = sys.argv[1:]
notes = [args[i + 1] for i, a in enumerate(args) if a == "--note"]
note_idx = {i + 1 for i, a in enumerate(args) if a == "--note"}
runs = [a.split("=", 1) for i, a in enumerate(args) if i not in note_idx and a != "--note" and "=" in a]


def summary(task_run_id):
    try:
        out = w.api_client.do("GET", "/api/2.2/jobs/runs/get-output", query={"run_id": task_run_id})
    except Exception as e:  # noqa: BLE001
        return f"(no output: {e.__class__.__name__})"
    lines = [l for l in (out.get("logs") or "").splitlines() if l.startswith("{")]
    return lines[-1][:400] if lines else ""


md = [f"# B11 rebuild job runs", "", f"Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} by tools/job_evidence.py.", "",
      "Job `halcyon-backend-job`: governance_setup -> pipeline -> ai_extract -> publish -> evaluate / match -> publish_scenarios "
      "-> schedule_engine -> semantics -> genie_refresh -> smoke_test (tools/answer_key.py --check). max_concurrent_runs 1 "
      "with queueing; file-arrival trigger on landing/portal/inbox/ plus manual runs; email on failure "
      "(DECISIONS.md #41-42). Deploy with tools/deploy_backend.sh (development mode pauses triggers on each deploy).", ""]
md += [f"- {n}" for n in notes] + ([""] if notes else [])
for label, rid in runs:
    r = w.api_client.do("GET", "/api/2.2/jobs/runs/get", query={"run_id": rid})
    start, end = r.get("start_time", 0), r.get("end_time", 0)
    md += [f"## {label}: run {rid}", "",
           f"Trigger: {r.get('trigger')} · state: {r['state'].get('result_state')} · duration: {(end - start) / 60000:.1f} min", "",
           "| task | state | minutes | summary |", "|---|---|---|---|"]
    tasks = sorted(r.get("tasks", []), key=lambda t: t.get("start_time", 0))
    for t in tasks:
        mins = (t.get("end_time", 0) - t.get("start_time", 0)) / 60000 if t.get("end_time") else 0
        md.append(f"| {t['task_key']} | {t['state'].get('result_state', t['state'].get('life_cycle_state'))} | {mins:.1f} | "
                  f"{summary(t['run_id']).replace('|', '/') if 'pipeline_task' not in t else '(pipeline update)'} |")
    md.append("")
(ROOT / "evidence" / "11_job_run.md").write_text("\n".join(md) + "\n")
print("wrote evidence/11_job_run.md")
