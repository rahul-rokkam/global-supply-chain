"""B05 AI extraction (job task, incremental).

1. Emails: ai_query (strict JSON schema, temperature 0) on every supplier message not yet extracted with the
   current email prompt version -> ai_email_extraction.
2. PDFs: ai_parse_document on every PDF not yet parsed -> ai_document_parse (text tagged with [pN] page markers).
3. Datasheets: ai_query (strict JSON schema) on every parsed datasheet not yet extracted with the current spec
   prompt version -> ai_spec_extraction.

A prompt version is the file stem plus a hash of the prompt and schema, so editing a prompt reprocesses rows under
a new version and keeps the old results for before/after evaluation. Rows that errored are retried on the next run.
Old rows are never sent to the model again.

Usage: extract.py --catalog C --schema S --llm_endpoint E     Prints a one-line JSON summary.
"""
import argparse
import hashlib
import json
from pathlib import Path

from pyspark.sql import SparkSession

p = argparse.ArgumentParser()
p.add_argument("--catalog", required=True)
p.add_argument("--schema", required=True)
p.add_argument("--src_dir", required=True, help="folder holding the prompt, schema and SQL files (serverless tasks have no __file__)")
p.add_argument("--llm_endpoint", required=True)
args = p.parse_args()
S = f"`{args.catalog}`.`{args.schema}`"
HERE = Path(args.src_dir)
spark = SparkSession.builder.getOrCreate()


def lit(s: str) -> str:
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


def prompt(name: str):
    text = (HERE / f"{name}_prompt.txt").read_text()
    schema = json.dumps(json.loads((HERE / f"{name}_schema.json").read_text()))
    version = f"{name}-" + hashlib.sha256((text + schema).encode()).hexdigest()[:8]
    return text, schema, version


def n(sql: str) -> int:
    return spark.sql(sql).collect()[0][0]


MODEL = args.llm_endpoint
PARAMS = "named_struct('temperature', CAST(0.0 AS DOUBLE), 'max_tokens', {})"

# ---------------------------------------------------------------- 1. emails
e_text, e_schema, e_ver = prompt("email")
spark.sql(f"""CREATE TABLE IF NOT EXISTS {S}.ai_email_extraction (
  email_id STRING, prompt_version STRING, model STRING, extracted_at TIMESTAMP, response STRING, error STRING)
  COMMENT 'B05 raw LLM output per supplier message and prompt version (ai_query, strict JSON schema).'""")
spark.sql(f"DELETE FROM {S}.ai_email_extraction WHERE error IS NOT NULL AND prompt_version = '{e_ver}'")
todo_e = n(f"""SELECT count(*) FROM {S}.silver_messages m WHERE NOT EXISTS (SELECT 1 FROM {S}.ai_email_extraction x
  WHERE x.email_id = m.email_id AND x.prompt_version = '{e_ver}')""")
if todo_e:
    spark.sql(f"""INSERT INTO {S}.ai_email_extraction
SELECT email_id, '{e_ver}', '{MODEL}', current_timestamp(), r.result, r.errorMessage FROM (
  SELECT m.email_id, ai_query('{MODEL}',
    concat({lit(e_text)}, '\\n\\nReceived: ', CAST(m.received_at AS STRING), '\\nFrom: ', coalesce(m.from_name, ''),
           ' <', coalesce(m.from_address, ''), '>\\nSubject: ', coalesce(m.subject, ''), '\\n\\n', coalesce(m.body, '')),
    responseFormat => {lit(e_schema)}, failOnError => false, modelParameters => {PARAMS.format(600)}) AS r
  FROM {S}.silver_messages m WHERE NOT EXISTS (SELECT 1 FROM {S}.ai_email_extraction x
    WHERE x.email_id = m.email_id AND x.prompt_version = '{e_ver}'))""")

# ---------------------------------------------------------------- 2. PDFs
spark.sql(f"""CREATE TABLE IF NOT EXISTS {S}.ai_document_parse (
  file_path STRING, parser STRING, parsed_at TIMESTAMP, pages INT, text STRING, error STRING)
  COMMENT 'B05 ai_parse_document output per PDF: text with [pN] page markers.'""")
spark.sql(f"DELETE FROM {S}.ai_document_parse WHERE error IS NOT NULL")
# A parse is keyed on path + modificationTime, so a corrected file under the same name is parsed again (B08).
if "source_modified" not in [f.name for f in spark.table(f"{S}.ai_document_parse").schema.fields]:
    spark.sql(f"ALTER TABLE {S}.ai_document_parse ADD COLUMN source_modified TIMESTAMP")
    spark.sql(f"""UPDATE {S}.ai_document_parse d SET source_modified = (SELECT min(f.modificationTime)
      FROM {S}.bronze_document_files f WHERE regexp_replace(f.path, '^dbfs:', '') = d.file_path)""")
LATEST = f"""(SELECT path, content, modificationTime FROM {S}.bronze_document_files
            QUALIFY row_number() OVER (PARTITION BY path ORDER BY modificationTime DESC, _ingested_at DESC) = 1)"""
NEW_FILE = f"""NOT EXISTS (SELECT 1 FROM {S}.ai_document_parse d WHERE d.file_path = regexp_replace(f.path, '^dbfs:', '')
                 AND d.source_modified = f.modificationTime)"""
todo_d = n(f"SELECT count(*) FROM {LATEST} f WHERE {NEW_FILE}")
if todo_d:
    spark.sql(f"""INSERT INTO {S}.ai_document_parse (file_path, parser, parsed_at, pages, text, error, source_modified)
SELECT file_path, 'ai_parse_document v2.0', current_timestamp(),
       size(CAST(p:document:pages AS ARRAY<VARIANT>)),
       concat_ws('\\n', transform(CAST(p:document:elements AS ARRAY<VARIANT>),
         e -> concat('[p', CAST(e:bbox[0]:page_id::INT + 1 AS STRING), '] ', e:content::STRING))),
       p:error_status::STRING, modificationTime
FROM (SELECT regexp_replace(f.path, '^dbfs:', '') AS file_path, f.modificationTime,
             ai_parse_document(f.content, map('version', '2.0')) AS p
      FROM {LATEST} f WHERE {NEW_FILE})""")

# ---------------------------------------------------------------- 3. datasheet specs
s_text, s_schema, s_ver = prompt("spec")
spark.sql(f"""CREATE TABLE IF NOT EXISTS {S}.ai_spec_extraction (
  doc_id STRING, part_id STRING, prompt_version STRING, model STRING, extracted_at TIMESTAMP, response STRING, error STRING)
  COMMENT 'B05 raw LLM spec extraction per datasheet and prompt version (ai_query, strict JSON schema).'""")
spark.sql(f"DELETE FROM {S}.ai_spec_extraction WHERE error IS NOT NULL AND prompt_version = '{s_ver}'")
DS = f"""SELECT i.doc_id, i.part_id, d.text FROM {S}.silver_document_index i JOIN {S}.ai_document_parse d ON d.file_path = i.file_path
  WHERE i.doc_type = 'Supplier datasheet (PDF)' AND d.error IS NULL AND NOT EXISTS (SELECT 1 FROM {S}.ai_spec_extraction x
    WHERE x.doc_id = i.doc_id AND x.prompt_version = '{s_ver}')"""
todo_s = n(f"SELECT count(*) FROM ({DS})")
if todo_s:
    spark.sql(f"""INSERT INTO {S}.ai_spec_extraction
SELECT doc_id, part_id, '{s_ver}', '{MODEL}', current_timestamp(), r.result, r.errorMessage FROM (
  SELECT doc_id, part_id, ai_query('{MODEL}', concat({lit(s_text)}, '\\n\\nDATASHEET\\n', text),
    responseFormat => {lit(s_schema)}, failOnError => false, modelParameters => {PARAMS.format(2000)}) AS r
  FROM ({DS}))""")

err = lambda t, v: n(f"SELECT count(*) FROM {S}.{t} WHERE error IS NOT NULL" + (f" AND prompt_version = '{v}'" if v else ""))
print(json.dumps({"task": "ai_extract", "model": MODEL,
                  "emails": {"prompt_version": e_ver, "new": todo_e, "errors": err("ai_email_extraction", e_ver)},
                  "pdfs": {"new": todo_d, "errors": err("ai_document_parse", None)},
                  "datasheets": {"prompt_version": s_ver, "new": todo_s, "errors": err("ai_spec_extraction", s_ver)}}))
