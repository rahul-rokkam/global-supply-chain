"""B08: run src/governance/proof.py as the app service principal in a temporary job, then clean up.

Creates nothing permanent: grants the SP CAN_READ on the one synced proof file, creates a one-task serverless job that
runs as the SP, prints the probe's JSON, then deletes the job and removes the file permission.
Usage:  .venv/bin/python tools/governance_proof.py      (after `databricks bundle deploy`)
"""
import json
import time

from databricks.sdk import WorkspaceClient

PROFILE, SP = "fevm-global-supply-chain", "<app-sp-application-id>"
w = WorkspaceClient(profile=PROFILE)
me = w.current_user.me().user_name
path = f"/Workspace/Users/{me}/.bundle/halcyon-backend/dev/files/src/governance/proof.py"
oid = w.workspace.get_status(path).object_id
w.api_client.do("PATCH", f"/api/2.0/permissions/files/{oid}",
                body={"access_control_list": [{"service_principal_name": SP, "permission_level": "CAN_READ"}]})
job = w.api_client.do("POST", "/api/2.2/jobs/create", body={
    "name": "tmp-b08-governance-proof-as-app-sp", "run_as": {"service_principal_name": SP},
    "environments": [{"environment_key": "default", "spec": {"client": "4"}}],
    "tasks": [{"task_key": "proof", "environment_key": "default",
               "spark_python_task": {"python_file": path, "parameters": ["--catalog", "rahul_rokkam", "--schema", "halcyon_scm_v2"]}}]})
jid = job["job_id"]
try:
    rid = w.api_client.do("POST", "/api/2.2/jobs/run-now", body={"job_id": jid})["run_id"]
    while True:
        run = w.api_client.do("GET", "/api/2.2/jobs/runs/get", query={"run_id": rid})
        if run["state"]["life_cycle_state"] in ("TERMINATED", "INTERNAL_ERROR", "SKIPPED"):
            break
        time.sleep(10)
    task_rid = run["tasks"][0]["run_id"]
    out = w.api_client.do("GET", "/api/2.2/jobs/runs/get-output", query={"run_id": task_rid})
    lines = [l for l in (out.get("logs") or "").splitlines() if l.startswith("{")]
    print(lines[-1] if lines else json.dumps({"state": run["state"], "error": out.get("error", "")[:500]}))
finally:
    w.api_client.do("POST", "/api/2.2/jobs/delete", body={"job_id": jid})
    w.api_client.do("PUT", f"/api/2.0/permissions/files/{oid}", body={"access_control_list": []})
    print(json.dumps({"cleanup": {"job_deleted": jid, "file_permission_removed": path}}))
