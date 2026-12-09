"""B05 publish: build the AI-dependent gold tables from the latest successful extraction (no LLM calls here).

  supplier_emails     contract columns for inbox.sql + lineage (model, prompt version, error)
  documents           the document register with PDF text from ai_parse_document
  part_spec_extract   12 canonical spec attributes per datasheet (spec_compare.sql)
  schedule_scenarios  B04 engine inputs; revised date and expedite recovery now come from the extracted notice

Deterministic rules, not the model: delay days = revised - original date; the HDS part number is looked up from the
PO line or the parts master; the expedite text is composed from the extracted fields.

Usage: publish.py --catalog C --schema S     Prints a one-line JSON summary.
"""
import argparse
import json
import re
from pathlib import Path

from pyspark.sql import SparkSession

p = argparse.ArgumentParser()
p.add_argument("--catalog", required=True)
p.add_argument("--schema", required=True)
p.add_argument("--src_dir", required=True, help="folder holding the prompt, schema and SQL files (serverless tasks have no __file__)")
p.add_argument("--tables", choices=["core", "scenarios"], default="core",
               help="core: supplier_emails, documents, part_spec_extract; scenarios: schedule_scenarios (after B06 match)")
args = p.parse_args()
S = f"`{args.catalog}`.`{args.schema}`"
HERE = Path(args.src_dir)
spark = SparkSession.builder.getOrCreate()

EMAIL_STRUCT = ("STRUCT<category: STRING, priority: STRING, po_number: STRING, supplier_part_number: STRING, "
                "original_ship_date: STRING, revised_ship_date: STRING, expedite_possible: STRING, "
                "expedite_recovery_days: INT, root_cause: STRING, confidence: DOUBLE>")
SPEC_STRUCT = "STRUCT<specs: ARRAY<STRUCT<attribute: STRING, value: STRING, page: INT, source_text: STRING>>>"


def publish_table(ddl: str):
    """Run a 'CREATE OR REPLACE TABLE t (cols, constraints) COMMENT ... AS select' as: drop a leftover pipeline MV
    (these tables used to be pipeline MVs), create the table with its keys if missing (or if its columns changed),
    then INSERT OVERWRITE. RTAS cannot declare constraints, and overwriting keeps keys, grants and tags."""
    m = re.match(r"\s*(?:--[^\n]*\n\s*)*CREATE OR REPLACE TABLE (\S+) \((.*?)\n\s*\)\s*(COMMENT '[^']*')\s*AS\s+(.*)\Z", ddl, re.S)
    if not m:
        raise ValueError("unexpected DDL shape: " + ddl[:120])
    name, cols, comment, select = m.groups()
    rows = spark.sql(f"SHOW TABLES IN {S} LIKE '{name.split('.')[-1]}'").collect()
    if rows:
        kind = spark.sql(f"DESCRIBE EXTENDED {name}").where("col_name = 'Type'").collect()[0].data_type
        if kind == "MATERIALIZED_VIEW":
            spark.sql(f"DROP MATERIALIZED VIEW {name}")
            rows = []
    want = [c.strip().split()[0] for c in re.split(r",\s*(?![^()]*\))", cols) if not c.strip().startswith("CONSTRAINT")]
    if rows and [f.name for f in spark.table(name).schema.fields] != want:
        spark.sql(f"DROP TABLE {name}")
    spark.sql(f"CREATE TABLE IF NOT EXISTS {name} ({cols}\n) {comment}")
    spark.sql(f"COMMENT ON TABLE {name} IS {comment[len('COMMENT '):]}")  # an existing table keeps its old comment otherwise
    spark.sql(f"INSERT OVERWRITE {name} {select}")

c = lambda q: spark.sql(q).collect()[0][0]

if args.tables == "scenarios":
    publish_table((HERE / "schedule_scenarios.sql").read_text().replace("${S}", S))
    rows = spark.sql(f"SELECT scenario_id, CAST(imu_receipt_date AS STRING) d FROM {S}.schedule_scenarios ORDER BY sort_order").collect()
    print(json.dumps({"task": "publish_scenarios", "scenarios": {r.scenario_id: r.d for r in rows}}))
else:
    publish_table(f"""CREATE OR REPLACE TABLE {S}.supplier_emails (
      email_id STRING NOT NULL, received_at TIMESTAMP, from_name STRING, from_address STRING, supplier_id STRING,
      subject STRING, body STRING, category STRING, priority STRING, x_part_number STRING, x_po_number STRING,
      x_original_date DATE, x_revised_date DATE, x_delay_days DOUBLE, x_root_cause STRING, x_expedite_possible STRING,
      x_confidence DOUBLE, x_supplier_part_number STRING, x_expedite_recovery_days INT,
      ai_model STRING, ai_prompt_version STRING, ai_extracted_at TIMESTAMP, ai_error STRING,
      CONSTRAINT pk_supplier_emails PRIMARY KEY (email_id),
      CONSTRAINT fk_em_supplier FOREIGN KEY (supplier_id) REFERENCES {S}.suppliers
    )
    COMMENT 'Supplier notices from the portal and inbox. category, priority and x_* are extracted by AI on arrival (ai_query on the endpoint in ai_model, strict JSON schema); delay days and the HDS part number are derived from the extracted fields.'
    AS
    WITH x AS (
      SELECT email_id, model, prompt_version, extracted_at, error, from_json(response, '{EMAIL_STRUCT}') AS j
      FROM {S}.ai_email_extraction
      QUALIFY row_number() OVER (PARTITION BY email_id ORDER BY (error IS NULL) DESC, extracted_at DESC) = 1
    ),
    f AS (
      SELECT m.*, x.model, x.prompt_version, x.extracted_at, x.error, x.j.*,
             try_to_date(x.j.original_ship_date) AS od, try_to_date(x.j.revised_ship_date) AS rd
      FROM {S}.silver_messages m LEFT JOIN x USING (email_id)
    ),
    hds AS (   -- HDS part number: from the PO line if the PO is known, else a unique supplier P/N match
      SELECT f.email_id,
             coalesce(
               (SELECT max(pm.part_number) FROM {S}.po_lines l JOIN {S}.parts_master pm ON pm.part_id = l.part_id
                 WHERE l.po_number = f.po_number AND (f.supplier_part_number IS NULL OR pm.supplier_part_number = f.supplier_part_number)),
               (SELECT CASE WHEN count(*) = 1 THEN max(pm.part_number) END FROM {S}.parts_master pm
                 WHERE pm.supplier_part_number = f.supplier_part_number)) AS hds_part
      FROM f
    )
    SELECT f.email_id, f.received_at, f.from_name, f.from_address, f.supplier_id, f.subject, f.body,
           f.category, f.priority,
           CASE WHEN f.supplier_part_number IS NOT NULL AND h.hds_part IS NOT NULL THEN concat(f.supplier_part_number, ' (HDS ', h.hds_part, ')')
                ELSE f.supplier_part_number END AS x_part_number,
           f.po_number AS x_po_number, f.od AS x_original_date, f.rd AS x_revised_date,
           CAST(CASE WHEN f.od IS NOT NULL AND f.rd IS NOT NULL THEN datediff(f.rd, f.od) END AS DOUBLE) AS x_delay_days,
           f.root_cause AS x_root_cause,
           CASE f.expedite_possible
                WHEN 'No'  THEN CASE WHEN f.expedite_recovery_days IS NOT NULL THEN concat('No - max ', f.expedite_recovery_days, ' days recovery') ELSE 'No' END
                WHEN 'Yes' THEN CASE WHEN f.expedite_recovery_days IS NOT NULL THEN concat('Yes - up to ', f.expedite_recovery_days, ' days recovery') ELSE 'Yes' END
           END AS x_expedite_possible,
           f.confidence AS x_confidence, f.supplier_part_number AS x_supplier_part_number,
           f.expedite_recovery_days AS x_expedite_recovery_days,
           f.model AS ai_model, f.prompt_version AS ai_prompt_version, f.extracted_at AS ai_extracted_at, f.error AS ai_error
    FROM f JOIN hds h USING (email_id)""")

    publish_table(f"""CREATE OR REPLACE TABLE {S}.documents (
      doc_id STRING NOT NULL, doc_type STRING, program_id STRING, part_id STRING, source_system STRING, title STRING,
      file_path STRING, text STRING, pages INT, parser STRING,
      CONSTRAINT pk_documents PRIMARY KEY (doc_id)
    )
    COMMENT 'Unstructured documents: datasheets, ECNs, FAIRs, receiving records, delay notices (PDFs, text from ai_parse_document) and PO line text that cites a source control drawing.'
    AS SELECT i.doc_id, i.doc_type, i.program_id, i.part_id, i.source_system, i.title, i.file_path,
              coalesce(i.text, regexp_replace(d.text, '(^|\\n)\\\\[p[0-9]+\\\\] ', '$1')) AS text, d.pages, d.parser
    FROM {S}.silver_document_index i LEFT JOIN (SELECT * FROM {S}.ai_document_parse WHERE error IS NULL
      QUALIFY row_number() OVER (PARTITION BY file_path ORDER BY source_modified DESC, parsed_at DESC) = 1) d
      ON d.file_path = i.file_path""")
    # B08: ITAR documents text masked for identities that are not ITAR US persons (entitlements table)
    spark.sql(f"ALTER TABLE {S}.documents ALTER COLUMN text SET MASK {S}.gov_mask_itar_text")

    publish_table(f"""CREATE OR REPLACE TABLE {S}.part_spec_extract (
      part_id STRING NOT NULL, attribute STRING NOT NULL, value STRING, unit STRING, source_doc STRING, source_doc_id STRING,
      page INT, source_text STRING, ai_model STRING, ai_prompt_version STRING,
      CONSTRAINT pk_part_spec_extract PRIMARY KEY (part_id, attribute),
      CONSTRAINT fk_pse_part FOREIGN KEY (part_id) REFERENCES {S}.parts_master,
      CONSTRAINT fk_pse_doc FOREIGN KEY (source_doc_id) REFERENCES {S}.documents
    )
    COMMENT 'Spec attributes extracted by AI from supplier datasheet PDFs, in canonical units so equal specs compare equal.'
    AS
    WITH x AS (
      SELECT doc_id, part_id, model, prompt_version, from_json(response, '{SPEC_STRUCT}') AS j
      FROM {S}.ai_spec_extraction WHERE error IS NULL
      QUALIFY row_number() OVER (PARTITION BY doc_id ORDER BY extracted_at DESC) = 1
    )
    SELECT x.part_id, s.attribute, s.value,
           CASE WHEN s.attribute IN ('Sensing axes', 'Connector', 'Data interface', 'Envelope', 'Operating temperature', 'Shock')
                THEN CASE s.attribute WHEN 'Envelope' THEN 'mm' WHEN 'Operating temperature' THEN 'C' WHEN 'Shock' THEN 'g, ms' END
                ELSE regexp_extract(s.value, '([A-Za-z/-]+)$', 1) END AS unit,
           x.doc_id AS source_doc, x.doc_id AS source_doc_id, s.page, s.source_text, x.model, x.prompt_version
    FROM x LATERAL VIEW explode(x.j.specs) t AS s
    WHERE s.value IS NOT NULL
    QUALIFY row_number() OVER (PARTITION BY x.part_id, s.attribute ORDER BY x.doc_id) = 1""")
    print(json.dumps({"task": "publish",
                      "supplier_emails": c(f"SELECT count(*) FROM {S}.supplier_emails"),
                      "emails_not_extracted": c(f"SELECT count(*) FROM {S}.supplier_emails WHERE ai_prompt_version IS NULL OR ai_error IS NOT NULL"),
                      "documents_with_text": c(f"SELECT count(*) FROM {S}.documents WHERE text IS NOT NULL"),
                      "part_spec_rows": c(f"SELECT count(*) FROM {S}.part_spec_extract"),
                      "hero_specs_compared": c(f"""SELECT count(*) FROM {S}.part_spec_extract a JOIN {S}.part_spec_extract b
                          ON a.attribute = b.attribute WHERE a.part_id = 'PRT-VGP-0007' AND b.part_id = 'PRT-TSR-0030'"""),
                      }))
