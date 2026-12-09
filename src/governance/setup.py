"""B08 governance setup (job task, FIRST in the run: the pipeline's row filter and masks reference these functions).

Option (b), DECISIONS.md #28-31: real Unity Catalog row filter and column masks, driven by the `entitlements` table
keyed on the identity that runs the query: the app service principal for app SQL, the signed-in user for Genie
(the AppKit Genie plugin runs on behalf of the user). The demo persona is a row in that table; switching persona in
a test is an UPDATE of one row. Seed rows are inserted only when missing, so a manual switch survives reruns.

Policies (attached in src/pipeline/30_gold.sql and src/ai/publish.py):
  gov_program_boundary          row filter on inventory_index: other programs' rows only when transferable
  gov_mask_cross_program_*      masks on inventory_index.unit_cost_usd / allocated_wo / need_date and
                                po_lines.unit_price_usd for rows owned by another program
  gov_mask_itar_text            mask on documents.text unless the identity is an ITAR US person
Function bodies use literal object names (no parameters or IDENTIFIER() inside them).

Usage: setup.py --catalog C --schema S --app_sp <application id>     Prints a one-line JSON summary.
"""
import argparse
import json

from pyspark.sql import SparkSession

p = argparse.ArgumentParser()
p.add_argument("--catalog", required=True)
p.add_argument("--schema", required=True)
p.add_argument("--app_sp", required=True, help="application id of the app service principal")
args = p.parse_args()
FQ = f"{args.catalog}.{args.schema}"
spark = SparkSession.builder.getOrCreate()
me = spark.sql("SELECT current_user()").collect()[0][0]

spark.sql(f"""CREATE TABLE IF NOT EXISTS {FQ}.entitlements (
  principal STRING NOT NULL, persona STRING, program STRING, can_see_cross_program_commercials BOOLEAN,
  itar_us_person BOOLEAN, note STRING, CONSTRAINT pk_entitlements PRIMARY KEY (principal))
  COMMENT 'Entitlements: who (the identity running the query) sees which program, cross-program commercials and ITAR data. Drives the UC row filter and column masks.'""")
seed = [
    (args.app_sp, "Alex Morgan (Program Manager) via the app", "VANGUARD-GPI", False, True,
     "App service principal: runs the app's SQL queries"),
    (me, "Alex Morgan (Program Manager) via Genie", "VANGUARD-GPI", False, True,
     "Signed-in presenter: Genie runs on behalf of this user; also the job identity"),
]
spark.sql(f"COMMENT ON TABLE {FQ}.entitlements IS 'Entitlements: who (the identity running the query) sees which program, cross-program commercials and ITAR data. Drives the UC row filter and column masks.'")
spark.createDataFrame(seed, "principal STRING, persona STRING, program STRING, can_see_cross_program_commercials BOOLEAN, "
                            "itar_us_person BOOLEAN, note STRING").createOrReplaceTempView("seed")
spark.sql(f"MERGE INTO {FQ}.entitlements t USING seed s ON t.principal = s.principal WHEN NOT MATCHED THEN INSERT *")

ENT = f"{FQ}.entitlements"
entitled = (f"EXISTS (SELECT 1 FROM {ENT} e WHERE e.principal = current_user() "
            f"AND (e.program = row_program OR e.can_see_cross_program_commercials))")
spark.sql(f"""CREATE OR REPLACE FUNCTION {FQ}.gov_program_boundary(row_program STRING, transferable BOOLEAN)
RETURNS BOOLEAN
COMMENT 'Row filter program_boundary: rows owned by other programs are visible only when transferable = TRUE (stock not needed within 120 days).'
RETURN coalesce(transferable, false) OR {entitled}""")
for typ in ("DOUBLE", "STRING", "DATE"):
    spark.sql(f"""CREATE OR REPLACE FUNCTION {FQ}.gov_mask_cross_program_{typ.lower()}(v {typ}, row_program STRING)
RETURNS {typ}
COMMENT 'Column mask mask_cross_program_commercials: NULL unless the identity is entitled to the owning program.'
RETURN CASE WHEN {entitled} THEN v END""")
spark.sql(f"""CREATE OR REPLACE FUNCTION {FQ}.gov_mask_itar_text(v STRING)
RETURNS STRING
COMMENT 'Column mask for export_control = controlled (ITAR): text visible only to ITAR US persons.'
RETURN CASE WHEN EXISTS (SELECT 1 FROM {ENT} e WHERE e.principal = current_user() AND e.itar_us_person) THEN v
            ELSE '[ITAR controlled: US persons only]' END""")

# The app reads v2 after cutover; approved to grant now and keep (DECISIONS.md #32). SELECT goes on the gold
# consumption tables only: a schema-wide SELECT would let the app SP read unmasked silver tables (#33).
CONSUMPTION = ["programs", "suppliers", "parts_master", "po_lines", "inventory_index", "milestones", "work_orders",
               "wo_materials", "schedule_dependencies", "schedule_scenarios", "milestone_impact", "schedule_projection",
               "supplier_emails", "documents", "part_spec_extract", "part_equivalence", "part_equivalence_evidence",
               "quality_escapes", "meridian_supplier_financial_risk", "meridian_firmographics", "source_systems",
               "assemblies", "glossary", "ontology_entities", "ontology_relationships", "ai_gateway_usage", "demo_calendar", "metric_view_fields", "milestone_deliverables", "work_order_parts",
               "mv_milestone_readiness", "mv_inventory_availability", "mv_supplier_performance"]
existing = {r.tableName for r in spark.sql(f"SHOW TABLES IN {FQ}").collect()}
spark.sql(f"GRANT USE SCHEMA ON SCHEMA {FQ} TO `{args.app_sp}`")
spark.sql(f"REVOKE SELECT ON SCHEMA {FQ} FROM `{args.app_sp}`")  # idempotent; removes the first, too-broad grant
granted = []
# The governance lens reads each policy's rule text from information_schema.routines, which lists only functions the
# reader can EXECUTE (cutover, approved 2026-12-09).
for fn in ("gov_program_boundary", "gov_mask_cross_program_double", "gov_mask_cross_program_string",
           "gov_mask_cross_program_date", "gov_mask_itar_text"):
    spark.sql(f"GRANT EXECUTE ON FUNCTION {FQ}.{fn} TO `{args.app_sp}`")
for t in CONSUMPTION:
    if t in existing:
        spark.sql(f"GRANT SELECT ON TABLE {FQ}.{t} TO `{args.app_sp}`")
        granted.append(t)

rows = [r.asDict() for r in spark.sql(f"SELECT principal = '{me}' AS is_me, persona, program, can_see_cross_program_commercials, itar_us_person FROM {ENT}").collect()]
print(json.dumps({"task": "governance_setup", "entitlements": rows, "app_sp_select_tables": len(granted),
                  "functions": ["gov_program_boundary", "gov_mask_cross_program_double", "gov_mask_cross_program_string",
                                "gov_mask_cross_program_date", "gov_mask_itar_text"]}, default=str))
