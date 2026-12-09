"""B11 demo reset (job task): put the held-back data back in holdback so a rehearsal starts clean.

Removes the held-back files from landing/ (the live-arrival delay notice EM-3001 and the late SAP receipts batch),
deletes the rows they produced in bronze and in the AI extraction table, and leaves the rest untouched. The rebuild
job then runs (next task) and every downstream table returns to the pre-arrival state.
Lakebase app tables (transfers, shares, logs) are reset in the app with Shift+Alt+X, which runs as the app identity
that owns them.

Usage: demo_reset.py --catalog C --schema S     Prints a one-line JSON summary.
"""
import argparse
import json

from databricks.sdk import WorkspaceClient
from pyspark.sql import SparkSession

p = argparse.ArgumentParser()
p.add_argument("--catalog", required=True)
p.add_argument("--schema", required=True)
args = p.parse_args()
S = f"`{args.catalog}`.`{args.schema}`"
LAND = f"/Volumes/{args.catalog}/{args.schema}/landing"
HELD = {"email": ("portal/inbox", "EM-3001.json"), "receipts": ("sap/gr/202609", "MSEG_202609_2.csv")}
spark = SparkSession.builder.getOrCreate()
w = WorkspaceClient()

removed = []
for kind, (folder, name) in HELD.items():
    paths = []  # held-back emails may sit in any dated sub-folder of the inbox
    if kind == "email":
        for d in w.files.list_directory_contents(f"{LAND}/{folder}"):
            if d.is_directory:
                paths += [f.path for f in w.files.list_directory_contents(d.path) if f.path.endswith(name)]
    else:
        paths = [f.path for f in w.files.list_directory_contents(f"{LAND}/{folder}") if f.path.endswith(name)]
    for path in paths:
        w.files.delete(path)
        removed.append(path)

n_msg = spark.sql(f"DELETE FROM {S}.bronze_portal_messages WHERE message_id = 'EM-3001'").collect()
n_gr = spark.sql(f"DELETE FROM {S}.bronze_sap_gr WHERE _source_file LIKE '%MSEG_202609_2.csv'").collect()
n_ai = spark.sql(f"DELETE FROM {S}.ai_email_extraction WHERE email_id = 'EM-3001'").collect()
print(json.dumps({"task": "demo_reset", "files_removed": removed,
                  "rows_deleted": {"bronze_portal_messages": n_msg[0][0] if n_msg else None,
                                   "bronze_sap_gr": n_gr[0][0] if n_gr else None,
                                   "ai_email_extraction": n_ai[0][0] if n_ai else None}}))
