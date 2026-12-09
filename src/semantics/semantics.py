"""B07 semantic layer and ontology (job task, last in the run, so it regenerates after every pipeline run).

1. Keys: re-adds declared keys that a pipeline refresh drops (FKs from task-built tables to pipeline MVs), and keys
   for the engine's tables, so the ontology sees every relationship.
2. Metric views (YAML): mv_milestone_readiness, mv_inventory_availability, mv_supplier_performance.
3. Glossary: the business terms (moved from the app's knowledge.ts) as a table, plus the definitions as column
   comments so Genie sees them. Dates come from the data, not literals.
4. Tags (DECISIONS.md #25-27): certified, system_of_record, ai_generated, export_control (= controlled, the governed
   policy's allowed value) + export_regime = ITAR, external, open_sharing, and the business owner as business_owner.
   data_owner and source_system are governed policies on the shared metastore with incompatible values, so not used.
5. Ontology: ontology_entities and ontology_relationships generated from information_schema.

Usage: semantics.py --catalog C --schema S     Prints a one-line JSON summary.
"""
import argparse
import json

from pyspark.sql import SparkSession

p = argparse.ArgumentParser()
p.add_argument("--catalog", required=True)
p.add_argument("--schema", required=True)
p.add_argument("--workspace_id", required=True)
p.add_argument("--llm_endpoint", required=True)
p.add_argument("--embedding_endpoint", required=True)
p.add_argument("--pipeline_dir", help="src/pipeline folder: foreign keys declared there are added to the ontology when a "
               "pipeline refresh has dropped them from information_schema")
args = p.parse_args()
CAT, SCH = args.catalog, args.schema
S = f"`{CAT}`.`{SCH}`"
spark = SparkSession.builder.getOrCreate()
q = lambda t: "'" + str(t).replace("\\", "\\\\").replace("'", "\\'") + "'"
rows = lambda sql: [r.asDict() for r in spark.sql(sql).collect()]

TYPES = {r["table_name"]: r["table_type"] for r in rows(
    f"SELECT table_name, table_type FROM `{CAT}`.information_schema.tables WHERE table_schema = '{SCH}'")}


def kind(t):
    return {"MATERIALIZED_VIEW": "MATERIALIZED VIEW", "STREAMING_TABLE": "STREAMING TABLE", "VIEW": "VIEW",
            "METRIC_VIEW": "VIEW"}.get(TYPES.get(t, "MANAGED"), "TABLE")


# ---------------------------------------------------------------- 0. ontology bridges (B10, DECISIONS.md #39)
# Two business links that had no declared key: which assemblies a milestone delivers (the assemblies of the work
# orders that directly precede it in the P6 network) and which parts a work order consumes (wo_materials).
for name, cols, comment, select in (
    ("milestone_deliverables",
     f"milestone_id STRING NOT NULL, assembly_id STRING NOT NULL, via_wo_id STRING, "
     f"CONSTRAINT pk_milestone_deliverables PRIMARY KEY (milestone_id, assembly_id)",
     "Assemblies each milestone delivers: the assemblies of the work orders that directly precede it in the P6 network.",
     f"""SELECT d.successor, w.assembly_id, min(w.wo_id) FROM {S}.schedule_dependencies d
         JOIN {S}.work_orders w ON w.wo_id = d.predecessor JOIN {S}.milestones m ON m.milestone_id = d.successor
         WHERE w.assembly_id IS NOT NULL GROUP BY d.successor, w.assembly_id"""),
    ("work_order_parts",
     "wo_id STRING NOT NULL, part_id STRING NOT NULL, qty_required BIGINT, "
     "CONSTRAINT pk_work_order_parts PRIMARY KEY (wo_id, part_id)",
     "Parts each work order consumes (from MES material requirements).",
     f"""SELECT wo_id, part_id, sum(qty_required) FROM {S}.wo_materials
         WHERE part_id IS NOT NULL AND wo_id IN (SELECT wo_id FROM {S}.work_orders) GROUP BY wo_id, part_id"""),
):
    spark.sql(f"CREATE TABLE IF NOT EXISTS {S}.{name} ({cols}) COMMENT {q(comment)}")
    spark.sql(f"COMMENT ON TABLE {S}.{name} IS {q(comment)}")
    spark.sql(f"INSERT OVERWRITE {S}.{name} {select}")
    TYPES[name] = "MANAGED"

# ---------------------------------------------------------------- 1. keys
def constraints():
    return {(r["table_name"], r["constraint_name"]) for r in rows(
        f"SELECT table_name, constraint_name FROM `{CAT}`.information_schema.table_constraints WHERE table_schema = '{SCH}'")}


have = constraints()
KEYS = [  # (table, name, NOT NULL columns, constraint clause)
    ("milestone_impact", "pk_milestone_impact", ["milestone_id", "scenario_id"], "PRIMARY KEY (milestone_id, scenario_id)"),
    ("milestone_impact", "fk_mi_milestone", [], f"FOREIGN KEY (milestone_id) REFERENCES {S}.milestones"),
    ("schedule_projection", "pk_schedule_projection", ["milestone_id", "scenario_id", "activity_id"],
     "PRIMARY KEY (milestone_id, scenario_id, activity_id)"),
    ("schedule_projection", "fk_sp_impact", [], f"FOREIGN KEY (milestone_id, scenario_id) REFERENCES {S}.milestone_impact"),
    ("schedule_scenarios", "fk_ss_milestone", [], f"FOREIGN KEY (milestone_id) REFERENCES {S}.milestones"),
    ("part_spec_extract", "fk_pse_part", [], f"FOREIGN KEY (part_id) REFERENCES {S}.parts_master"),
    ("part_equivalence_evidence", "fk_pee_equivalence", [],
     f"FOREIGN KEY (target_part_id, candidate_part_id) REFERENCES {S}.part_equivalence"),
    ("part_equivalence", "fk_pe_target", [], f"FOREIGN KEY (target_part_id) REFERENCES {S}.parts_master"),
    ("part_equivalence", "fk_pe_candidate", [], f"FOREIGN KEY (candidate_part_id) REFERENCES {S}.parts_master"),
    ("supplier_emails", "fk_em_supplier", [], f"FOREIGN KEY (supplier_id) REFERENCES {S}.suppliers"),
    ("milestone_deliverables", "fk_md_milestone", [], f"FOREIGN KEY (milestone_id) REFERENCES {S}.milestones"),
    ("milestone_deliverables", "fk_md_assembly", [], f"FOREIGN KEY (assembly_id) REFERENCES {S}.assemblies"),
    ("work_order_parts", "fk_wop_wo", [], f"FOREIGN KEY (wo_id) REFERENCES {S}.work_orders"),
    ("work_order_parts", "fk_wop_part", [], f"FOREIGN KEY (part_id) REFERENCES {S}.parts_master"),
    ("glossary", "pk_glossary", ["term"], "PRIMARY KEY (term)"),
]
added = []
for t, name, notnull, clause in KEYS:
    if (t, name) in have or t not in TYPES and t != "glossary":
        continue
    if t == "glossary":
        continue  # created with its key below
    for col in notnull:
        spark.sql(f"ALTER TABLE {S}.{t} ALTER COLUMN {col} SET NOT NULL")
    spark.sql(f"ALTER TABLE {S}.{t} ADD CONSTRAINT {name} {clause}")
    added.append(name)
    have = constraints()

# information_schema can lag a just-added key; wait until every re-added key is visible so the ontology
# (step 5) is complete on every run, not only on the next one.
import time  # noqa: E402
FK_VISIBLE = f"""SELECT count(DISTINCT tc.constraint_name) = (SELECT count(*) FROM `{CAT}`.information_schema.table_constraints
      WHERE table_schema = '{SCH}' AND constraint_type = 'FOREIGN KEY')
  FROM `{CAT}`.information_schema.table_constraints tc
  JOIN `{CAT}`.information_schema.key_column_usage k ON k.constraint_schema = tc.constraint_schema AND k.constraint_name = tc.constraint_name
  JOIN `{CAT}`.information_schema.constraint_column_usage u ON u.constraint_schema = tc.constraint_schema AND u.constraint_name = tc.constraint_name
  WHERE tc.table_schema = '{SCH}' AND tc.constraint_type = 'FOREIGN KEY'"""
for _ in range(30):
    if all((t, n) in constraints() for t, n, _, _ in KEYS if n in added) and spark.sql(FK_VISIBLE).collect()[0][0]:
        break
    time.sleep(10)

# ---------------------------------------------------------------- 2. metric views
cal = rows(f"SELECT CAST(demo_today AS STRING) AS t FROM {S}.demo_calendar")[0]["t"]
lot1 = rows(f"SELECT CAST(due_date AS STRING) AS d, milestone_name FROM {S}.milestones WHERE milestone_id = 'MS-VGP-L1'")[0]
MV = {
    "mv_milestone_readiness": ("Program Controls", f"""
version: 1.1
comment: "Projected milestone completion and schedule margin per supply scenario, from the schedule engine."
source: {CAT}.{SCH}.milestone_impact
joins:
  - name: ms
    source: {CAT}.{SCH}.milestones
    on: source.milestone_id = ms.milestone_id
dimensions:
  - name: milestone
    expr: ms.milestone_name
    synonyms: ["Lot 1", "delivery milestone"]
  - name: milestone_id
    expr: source.milestone_id
  - name: scenario
    expr: source.scenario
    synonyms: ["supply scenario", "option"]
  - name: scenario_id
    expr: source.scenario_id
  - name: due_date
    expr: source.milestone_due_date
  - name: meets_milestone
    expr: source.meets_milestone
  - name: critical_path
    expr: source.critical_path
    comment: "Driving path from the IMU receipt to the milestone, in order."
measures:
  - name: days_late
    expr: GREATEST(MAX(DATEDIFF(source.projected_lot1_completion, source.milestone_due_date)), 0)
    comment: "Days the projected completion falls after the due date (0 if on time)."
    synonyms: ["slip", "how late", "delay to milestone"]
  - name: schedule_margin_days
    expr: MIN(DATEDIFF(source.milestone_due_date, source.projected_lot1_completion))
    comment: "Float: days of margin before the milestone; negative = days late."
    synonyms: ["float", "margin", "schedule margin"]
  - name: projected_completion
    expr: MAX(source.projected_lot1_completion)
  - name: imu_receipt_date
    expr: MAX(source.imu_receipt_date)
"""),
    "mv_inventory_availability": ("Enterprise Materials", f"""
version: 1.1
comment: "On-hand and transferable stock by part, program and site across all programs."
source: {CAT}.{SCH}.inventory_index
joins:
  - name: pm
    source: {CAT}.{SCH}.parts_master
    on: source.part_id = pm.part_id
dimensions:
  - name: part_id
    expr: source.part_id
  - name: part
    expr: source.part_number
    synonyms: ["part number", "P/N"]
  - name: nomenclature
    expr: source.nomenclature
  - name: supplier_part_number
    expr: pm.supplier_part_number
  - name: program
    expr: source.program_id
  - name: site
    expr: source.site
  - name: transferable
    expr: source.transferable
measures:
  - name: qty_on_hand
    expr: SUM(source.qty_on_hand)
    synonyms: ["stock", "on hand"]
  - name: transferable_qty
    expr: SUM(source.qty_on_hand) FILTER (WHERE source.transferable)
    comment: "Units on hand that the owning program does not need within 120 days."
    synonyms: ["available to transfer", "spare stock"]
  - name: programs_with_stock
    expr: COUNT(DISTINCT source.program_id) FILTER (WHERE source.qty_on_hand > 0)
"""),
    "mv_supplier_performance": ("Supply Chain Analytics", f"""
version: 1.1
comment: "Supplier delivery and quality performance. One event per received PO line or quality escape; filter event_date for time windows."
source: >-
  SELECT supplier_id, program_id, 'receipt' AS event_type, receipt_date AS event_date, on_time, days_late,
         quantity * unit_price_usd AS spend_usd, CAST(NULL AS STRING) AS escape_id
  FROM {CAT}.{SCH}.po_lines WHERE on_time IS NOT NULL
  UNION ALL
  SELECT supplier_id, program_id, 'escape', detected_date, NULL, NULL, NULL, escape_id
  FROM {CAT}.{SCH}.quality_escapes
joins:
  - name: supplier
    source: {CAT}.{SCH}.suppliers
    on: source.supplier_id = supplier.supplier_id
dimensions:
  - name: supplier
    expr: supplier.supplier_name
    synonyms: ["vendor", "supplier name"]
  - name: supplier_id
    expr: source.supplier_id
  - name: program_id
    expr: source.program_id
  - name: event_date
    expr: source.event_date
    comment: "Receipt date for deliveries, detected date for quality escapes."
  - name: quarter
    expr: DATE_TRUNC('QUARTER', source.event_date)
  - name: month
    expr: DATE_TRUNC('MONTH', source.event_date)
measures:
  - name: received_lines
    expr: COUNT(1) FILTER (WHERE source.event_type = 'receipt')
  - name: otd_pct
    expr: ROUND(100.0 * AVG(CASE WHEN source.on_time THEN 1.0 ELSE 0.0 END) FILTER (WHERE source.event_type = 'receipt'), 1)
    comment: "On-time delivery: share of received PO lines received on or before the promise date, in percent."
    synonyms: ["OTD", "on-time delivery", "on time %"]
  - name: avg_days_late
    expr: ROUND(AVG(GREATEST(source.days_late, 0)) FILTER (WHERE source.event_type = 'receipt'), 1)
  - name: spend_usd
    expr: SUM(source.spend_usd)
  - name: programs_supported
    expr: COUNT(DISTINCT source.program_id) FILTER (WHERE source.event_type = 'receipt')
    synonyms: ["HDS programs"]
  - name: escapes
    expr: COUNT(source.escape_id)
    comment: "Quality escapes: defects found after acceptance. Filter event_date for the window (escapes_24m = last 24 months)."
    synonyms: ["quality escapes", "escapes_24m", "defects"]
"""),
}
for name, (_, yaml) in MV.items():
    if TYPES.get(name) not in (None, "METRIC_VIEW", "VIEW"):
        spark.sql(f"DROP TABLE {S}.{name}")
    spark.sql(f"CREATE OR REPLACE VIEW {S}.{name} WITH METRICS LANGUAGE YAML AS $$\n{yaml.strip()}\n$$")
TYPES.update({n: "METRIC_VIEW" for n in MV})
# Metric view fields as a table (information_schema.views does not list metric views): what the app's
# "Knowledge used" popup shows. Parsed from the same YAML that defines the views.
import yaml  # noqa: E402
mv_rows = []
for name, (owner, y) in MV.items():
    d = yaml.safe_load(y)
    for field_kind in ("measure", "dimension"):
        for item in d.get(field_kind + "s", []):
            mv_rows.append((name, owner, d.get("comment"), field_kind, item["name"], item["expr"], item.get("comment")))
spark.createDataFrame(mv_rows, "metric_view STRING, owner STRING, view_comment STRING, kind STRING, name STRING, expr STRING, comment STRING") \
    .write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{S}.metric_view_fields")
TYPES["metric_view_fields"] = "MANAGED"

# ---------------------------------------------------------------- 3. glossary
due = lot1["d"]
GLOSSARY = [  # term, definition, maps_to, owner, column to carry the definition (or None)
    ("Lot 1", f"First production lot: 6 interceptors for flight qualification. Milestone MS-VGP-L1, due {due}.",
     "milestones.milestone_id", "Program Controls", "milestones.milestone_id"),
    ("Milestone", "A contract event with a fixed due date that counts in source selection. Met only if every assembly is complete.",
     "milestones", "Program Controls", "milestones.due_date"),
    ("Slip / delay", "Days between the supplier's revised ship date and the committed promise date.",
     "supplier_emails.x_delay_days", "Procurement", "supplier_emails.x_delay_days"),
    ("Float", "Schedule margin: days an item can slip before the milestone moves. Negative = days late.",
     "mv_milestone_readiness.schedule_margin_days", "Program Controls", "milestone_impact.schedule_margin_days"),
    ("IMU", "Inertial measurement unit, the navigation sensor. Halcyon part VGP-IMU-T7, single-source from Corvane.",
     "parts_master.part_number", "Engineering", None),
    ("Form-fit-function equivalent", "A part that fits, connects and performs the same, and is approved as an alternate on the source control drawing. Proposed by the match score; engineering approves.",
     "part_equivalence", "Engineering", "part_equivalence.propose_to_engineering"),
    ("NSN", "National Stock Number: the government ID that links the same item across part numbers.",
     "parts_master.nsn", "Engineering", "parts_master.nsn"),
    ("Qualification record", "Evidence that a part passed the environmental and performance tests the program requires (for example a First Article Inspection to the QTP).",
     "documents (doc_type First Article Inspection)", "Quality", None),
    ("On-time delivery (OTD)", "Share of PO lines received on or before the promise date.",
     "mv_supplier_performance.otd_pct", "Supply Chain Analytics", "po_lines.on_time"),
    ("Quality escape", "A defect found after the part was accepted.",
     "mv_supplier_performance.escapes", "Quality", "quality_escapes.escape_id"),
    ("Financial stress", "Meridian Risk class from 1 (low) to 5 (high), received through Open Sharing (simulated).",
     "meridian_supplier_financial_risk.financial_stress_class", "Meridian Risk (Open Sharing)",
     "meridian_supplier_financial_risk.financial_stress_class"),
    ("HDS programs", "Halcyon Defense Systems programs that buy from a supplier.",
     "mv_supplier_performance.programs_supported", "Program Controls", None),
    ("Match score", "B06 equivalence score: NSN 16 + SCD 12 + ECN 20 + qualification 16 + 36 x share of the 12 specs that match exactly, divided by 100. Deterministic; not set by AI.",
     "part_equivalence.match_score", "Engineering", "part_equivalence.match_score"),
]
spark.sql(f"""CREATE TABLE IF NOT EXISTS {S}.glossary (term STRING NOT NULL, definition STRING, maps_to STRING, owner STRING,
  CONSTRAINT pk_glossary PRIMARY KEY (term)) COMMENT 'Business glossary for the VANGUARD-GPI program. Definitions are also column comments.'""")
spark.sql(f"COMMENT ON TABLE {S}.glossary IS 'Business glossary for the VANGUARD-GPI program. Definitions are also column comments.'")
spark.createDataFrame([g[:4] for g in GLOSSARY], "term STRING, definition STRING, maps_to STRING, owner STRING") \
    .createOrReplaceTempView("g")
spark.sql(f"INSERT OVERWRITE {S}.glossary SELECT * FROM g")
for term, definition, _, _, col in GLOSSARY:
    if col:
        t, c = col.split(".")
        spark.sql(f"COMMENT ON COLUMN {S}.{t}.{c} IS {q(f'{definition} (Glossary: {term})')}")
TYPES["glossary"] = "MANAGED"

# ---------------------------------------------------------------- 4. tags
TAGS = {
    "programs": {"certified": "true", "business_owner": "Program Controls", "system_of_record": "SAP S/4HANA"},
    "milestones": {"certified": "true", "business_owner": "Program Controls", "system_of_record": "Primavera P6"},
    "milestone_impact": {"certified": "true", "business_owner": "Program Controls", "system_of_record": "computed: B04 schedule engine"},
    "schedule_scenarios": {"business_owner": "Program Controls", "system_of_record": "computed: B04 scenarios"},
    "schedule_projection": {"business_owner": "Program Controls", "system_of_record": "computed: B04 schedule engine"},
    "work_orders": {"business_owner": "Manufacturing", "system_of_record": "MES"},
    "po_lines": {"certified": "true", "business_owner": "Procurement", "system_of_record": "SAP S/4HANA"},
    "suppliers": {"certified": "true", "business_owner": "Procurement", "system_of_record": "SAP S/4HANA"},
    "parts_master": {"certified": "true", "business_owner": "Engineering", "system_of_record": "Teamcenter + SAP S/4HANA", "export_control": "controlled", "export_regime": "ITAR"},
    "documents": {"business_owner": "Engineering", "system_of_record": "Teamcenter", "export_control": "controlled", "export_regime": "ITAR"},
    "part_spec_extract": {"business_owner": "Engineering", "ai_generated": "true", "system_of_record": "computed: ai_parse_document + ai_query"},
    "part_equivalence": {"business_owner": "Engineering", "system_of_record": "computed: B06 match"},
    "part_equivalence_evidence": {"certified": "true", "business_owner": "Engineering", "system_of_record": "computed: B06 match"},
    "inventory_index": {"business_owner": "Enterprise Materials", "system_of_record": "SAP S/4HANA"},
    "quality_escapes": {"business_owner": "Quality", "system_of_record": "QMS"},
    "supplier_emails": {"business_owner": "Procurement", "system_of_record": "Supplier portal"},
    "meridian_supplier_financial_risk": {"business_owner": "Meridian Risk (Open Sharing)", "external": "true", "open_sharing": "simulated", "provider": "Meridian Risk Intelligence"},
    "meridian_firmographics": {"business_owner": "Meridian Risk (Open Sharing)", "external": "true", "open_sharing": "simulated", "provider": "Meridian Risk Intelligence"},
    "bronze_meridian_financial_risk": {"business_owner": "Meridian Risk (Open Sharing)", "external": "true", "open_sharing": "simulated", "provider": "Meridian Risk Intelligence"},
    "bronze_meridian_firmographics": {"business_owner": "Meridian Risk (Open Sharing)", "external": "true", "open_sharing": "simulated", "provider": "Meridian Risk Intelligence"},
    "silver_meridian_financial_risk": {"business_owner": "Meridian Risk (Open Sharing)", "external": "true", "open_sharing": "simulated", "provider": "Meridian Risk Intelligence"},
    "silver_meridian_firmographics": {"business_owner": "Meridian Risk (Open Sharing)", "external": "true", "open_sharing": "simulated", "provider": "Meridian Risk Intelligence"},
    "glossary": {"certified": "true", "business_owner": "Program Controls"},
    **{n: {"certified": "true", "business_owner": o} for n, (o, _) in MV.items()},
}
COL_TAGS = {
    "supplier_emails": (["category", "priority", "x_part_number", "x_po_number", "x_original_date", "x_revised_date",
                         "x_root_cause", "x_expedite_possible", "x_confidence"], {"ai_generated": "true"}),
    "part_spec_extract": (["value"], {"ai_generated": "true"}),
    "part_equivalence": (["explanation"], {"ai_generated": "true"}),
    "documents": (["text"], {"export_control": "controlled", "export_regime": "ITAR"}),
}
kv = lambda d: ", ".join(f"{q(k)} = {q(v)}" for k, v in d.items())
for t, tags in TAGS.items():
    if t in TYPES:
        spark.sql(f"ALTER {kind(t)} {S}.{t} SET TAGS ({kv(tags)})")
for t, (cols, tags) in COL_TAGS.items():
    for col in cols:
        spark.sql(f"ALTER {kind(t)} {S}.{t} ALTER COLUMN {col} SET TAGS ({kv(tags)})")

# ---------------------------------------------------------------- 5. ontology (from information_schema)
ENT = """CASE WHEN t.table_name LIKE '%ies' THEN concat(substr(t.table_name, 1, length(t.table_name) - 3), 'y')
              WHEN t.table_name LIKE '%ss' OR t.table_name LIKE '%_impact' OR t.table_name LIKE '%_evidence'
                   OR t.table_name LIKE '%_extract' OR t.table_name LIKE '%_index' OR t.table_name LIKE '%_master'
                   OR t.table_name LIKE '%_projection' OR t.table_name LIKE '%_risk' THEN t.table_name
              WHEN t.table_name LIKE '%s' THEN substr(t.table_name, 1, length(t.table_name) - 1)
              ELSE t.table_name END"""
spark.sql(f"""CREATE OR REPLACE TEMP VIEW rel AS
SELECT DISTINCT tc.table_name AS from_table, ccu.table_name AS to_table, kcu.column_name AS join_key, tc.constraint_name
FROM `{CAT}`.information_schema.table_constraints tc
JOIN `{CAT}`.information_schema.key_column_usage kcu
  ON kcu.constraint_catalog = tc.constraint_catalog AND kcu.constraint_schema = tc.constraint_schema AND kcu.constraint_name = tc.constraint_name
JOIN `{CAT}`.information_schema.constraint_column_usage ccu
  ON ccu.constraint_catalog = tc.constraint_catalog AND ccu.constraint_schema = tc.constraint_schema AND ccu.constraint_name = tc.constraint_name
WHERE tc.table_schema = '{SCH}' AND tc.constraint_type = 'FOREIGN KEY'""")
# Foreign keys declared in the pipeline SQL. A pipeline refresh can drop an MV-to-MV key from information_schema
# (seen for inventory_index and wo_materials -> parts_master), so declared keys missing there are added with
# source = 'declared in pipeline'.
import re  # noqa: E402
from pathlib import Path  # noqa: E402
declared = []
if args.pipeline_dir:
    for f in sorted(Path(args.pipeline_dir).glob("*.sql")):
        for blk in re.split(r"CREATE OR REFRESH (?:MATERIALIZED VIEW|STREAMING TABLE) ", f.read_text())[1:]:
            tbl = blk.split()[0]
            head = blk.split("\nAS", 1)[0]
            for name, cols, ref in re.findall(r"CONSTRAINT (fk_\w+) FOREIGN KEY \(([^)]*)\) REFERENCES \$\{catalog\}\.\$\{schema\}\.(\w+)", head):
                for col in [c.strip() for c in cols.split(",")]:
                    declared.append((tbl, ref, col, name))
spark.createDataFrame(declared or [("", "", "", "")], "from_table STRING, to_table STRING, join_key STRING, constraint_name STRING") \
    .where("from_table <> ''").createOrReplaceTempView("declared_fk")
spark.sql("""CREATE OR REPLACE TEMP VIEW rel_all AS
SELECT from_table, to_table, join_key, constraint_name, 'unity_catalog' AS source FROM rel
UNION ALL
SELECT d.from_table, d.to_table, d.join_key, d.constraint_name, 'declared in pipeline' FROM declared_fk d
WHERE NOT EXISTS (SELECT 1 FROM rel r WHERE r.constraint_name = d.constraint_name)""")

spark.sql(f"""CREATE OR REPLACE TEMP VIEW ent AS
SELECT regexp_replace(regexp_replace(regexp_replace(initcap(replace({ENT}, '_', ' ')), '^Po ', 'PO '), '^Wo ', 'WO '), '^Mv ', 'Metric View: ') AS entity, t.table_name, t.comment AS description,
       (SELECT max(tag_value) FROM `{CAT}`.information_schema.table_tags g
         WHERE g.schema_name = '{SCH}' AND g.table_name = t.table_name AND g.tag_name = 'business_owner') AS business_owner,
       (SELECT concat_ws(', ', collect_list(concat(g.tag_name, CASE WHEN g.tag_value IN ('', 'true') THEN '' ELSE concat('=', g.tag_value) END)))
          FROM `{CAT}`.information_schema.table_tags g
         WHERE g.schema_name = '{SCH}' AND g.table_name = t.table_name AND g.tag_name <> 'business_owner') AS tags,
       t.table_type
FROM `{CAT}`.information_schema.tables t
WHERE t.table_schema = '{SCH}' AND (t.table_name IN (SELECT from_table FROM rel_all) OR t.table_name IN (SELECT to_table FROM rel_all)
                                    OR t.table_type = 'METRIC_VIEW')""")
for name, cols, comment, select in (
    ("ontology_entities", "entity STRING, table_name STRING NOT NULL, description STRING, business_owner STRING, tags STRING, table_type STRING, "
     "CONSTRAINT pk_ontology_entities PRIMARY KEY (table_name)",
     "Ontology entities, generated from Unity Catalog keys after every run: one per table with keys, plus metric views.",
     "SELECT * FROM ent"),
    ("ontology_relationships", "from_entity STRING, to_entity STRING, join_key STRING, from_table STRING, to_table STRING, constraint_name STRING, source STRING",
     "Ontology relationships from the foreign keys in Unity Catalog, plus keys declared in the pipeline that a refresh dropped (source column).",
     "SELECT f.entity, t.entity, r.join_key, r.from_table, r.to_table, r.constraint_name, r.source FROM rel_all r "
     "JOIN ent f ON f.table_name = r.from_table JOIN ent t ON t.table_name = r.to_table")):
    if name in TYPES and [f.name for f in spark.table(f"{S}.{name}").schema.fields] != [c.strip().split()[0] for c in cols.split(", ") if not c.startswith("CONSTRAINT")]:
        spark.sql(f"DROP TABLE {S}.{name}")
    spark.sql(f"CREATE TABLE IF NOT EXISTS {S}.{name} ({cols}) COMMENT {q(comment)}")
    spark.sql(f"COMMENT ON TABLE {S}.{name} IS {q(comment)}")
    spark.sql(f"INSERT OVERWRITE {S}.{name} {select}")

# ---------------------------------------------------------------- 6. AI Gateway usage (B10 badge)
# Usage tracking is on for the Foundation Model endpoints the backend calls; publish this workspace's usage by the
# backend identity (the job runs as it) so the app can show it without system-table grants.
spark.sql(f"""CREATE OR REPLACE TABLE {S}.ai_gateway_usage
COMMENT 'AI Gateway usage tracking (system.serving.endpoint_usage) for the model endpoints the backend calls, last 30 days, this workspace, backend identity only.'
AS SELECT e.endpoint_name, count(*) AS requests, sum(u.input_token_count) AS input_tokens, sum(u.output_token_count) AS output_tokens,
          max(u.request_time) AS last_request, 30 AS window_days
FROM system.serving.endpoint_usage u JOIN system.serving.served_entities e ON e.served_entity_id = u.served_entity_id
WHERE u.workspace_id = '{args.workspace_id}' AND u.requester = current_user()
  AND e.endpoint_name IN ('{args.llm_endpoint}', '{args.embedding_endpoint}')
  AND u.request_time >= current_timestamp() - INTERVAL 30 DAYS
GROUP BY e.endpoint_name""")
TYPES["ai_gateway_usage"] = "MANAGED"

c = lambda sql: spark.sql(sql).collect()[0][0]
print(json.dumps({"task": "semantics", "demo_today": cal, "keys_added": added,
                  "metric_views": sorted(MV), "glossary_terms": len(GLOSSARY),
                  "tagged_tables": sum(t in TYPES for t in TAGS),
                  "ontology_entities": c(f"SELECT count(*) FROM {S}.ontology_entities"),
                  "ontology_relationships": c(f"SELECT count(*) FROM {S}.ontology_relationships")}))
