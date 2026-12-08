"""B08 proof probe: runs as whatever identity executes it (the app SP in tools/governance_proof.py) and prints one JSON
line with what that identity sees. Read-only.

Usage: proof.py --catalog C --schema S
"""
import argparse
import json

from pyspark.sql import SparkSession

p = argparse.ArgumentParser()
p.add_argument("--catalog", required=True)
p.add_argument("--schema", required=True)
args = p.parse_args()
S = f"{args.catalog}.{args.schema}"
spark = SparkSession.builder.getOrCreate()


def q(sql):
    return [r.asDict() for r in spark.sql(sql).collect()]


out = {"identity": q("SELECT current_user() AS u")[0]["u"]}
out["donor_inventory"] = q(f"""SELECT i.program_id, i.site, i.qty_on_hand, i.unit_cost_usd, i.allocated_wo,
  CAST(i.need_date AS STRING) AS need_date, i.transferable
FROM {S}.inventory_index i JOIN {S}.programs pr ON pr.program_id = i.program_id WHERE i.part_id = 'PRT-TSR-0030'""")
out["row_filter"] = q(f"""SELECT count(*) AS visible_rows, count_if(program_id = 'VANGUARD-GPI') AS own_program_rows,
  count_if(program_id <> 'VANGUARD-GPI' AND NOT transferable) AS other_program_non_transferable_rows
FROM {S}.inventory_index""")[0]
out["join_on_masked_column"] = q(f"""SELECT count(*) AS matches FROM {S}.inventory_index i JOIN {S}.parts_master p
  ON p.part_id = i.part_id AND i.unit_cost_usd = p.unit_cost_usd WHERE i.part_id = 'PRT-TSR-0030'""")[0]
out["po_price_masked"] = q(f"""SELECT count_if(program_id <> 'VANGUARD-GPI') AS other_program_lines,
  count_if(program_id <> 'VANGUARD-GPI' AND unit_price_usd IS NOT NULL) AS other_program_prices_visible,
  count_if(program_id = 'VANGUARD-GPI' AND unit_price_usd IS NOT NULL) AS own_program_prices_visible FROM {S}.po_lines""")[0]
out["itar_documents_text"] = q(f"SELECT substr(text, 1, 40) AS text FROM {S}.documents WHERE doc_id = 'DOC-DS-NU30B'")[0]["text"]
try:
    spark.sql(f"SELECT count(*) FROM {S}.silver_inventory").collect()
    out["denied_read_silver_inventory"] = "ALLOWED (unexpected)"
except Exception as e:  # noqa: BLE001  record only the status
    msg = str(e)
    out["denied_read_silver_inventory"] = next((c for c in ("PERMISSION_DENIED", "INSUFFICIENT_PERMISSIONS", "TABLE_OR_VIEW_NOT_FOUND")
                                                if c in msg), "ERROR")
print(json.dumps({"task": "governance_proof", **out}, default=str))
