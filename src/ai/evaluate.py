"""B05 evaluation against the generator's ground truth (eval volume), for every prompt version extracted so far.

  eval_email_fields  one row per message x field x prompt version: truth, predicted, correct
  eval_spec_values   one row per datasheet part x attribute x prompt version
  eval_summary       accuracy per prompt version and field, hero exactness, pass/fail

Pass bar (DECISIONS.md #18): hero rows (delay notice EM-1001, IMU-T7 and NU-30B datasheets) 100% exact, and at least
95% field accuracy on all other rows. The task fails if the latest prompt version misses the bar.

Usage: evaluate.py --catalog C --schema S     Prints a one-line JSON summary.
"""
import argparse
import json

from pyspark.sql import SparkSession

p = argparse.ArgumentParser()
p.add_argument("--catalog", required=True)
p.add_argument("--schema", required=True)
args = p.parse_args()
S = f"`{args.catalog}`.`{args.schema}`"
VOL = f"/Volumes/{args.catalog}/{args.schema}/eval"
spark = SparkSession.builder.getOrCreate()

spark.read.option("multiLine", True).json(f"{VOL}/inbox_truth.json").createOrReplaceTempView("email_truth")
spark.read.option("multiLine", True).json(f"{VOL}/spec_truth.json").createOrReplaceTempView("spec_truth")

EMAIL_STRUCT = ("STRUCT<category: STRING, priority: STRING, po_number: STRING, supplier_part_number: STRING, "
                "original_ship_date: STRING, revised_ship_date: STRING, expedite_possible: STRING, "
                "expedite_recovery_days: INT, root_cause: STRING, confidence: DOUBLE>")
FIELDS = ["category", "priority", "po_number", "supplier_part_number", "original_ship_date", "revised_ship_date",
          "expedite_possible", "expedite_recovery_days", "root_cause_stated"]

stack = ", ".join(f"'{f}', CAST(t.{f} AS STRING), CAST(x.{f} AS STRING)" for f in FIELDS)
spark.sql(f"""CREATE OR REPLACE TABLE {S}.eval_email_fields
COMMENT 'B05 eval: extracted email fields vs generator truth, per prompt version.' AS
WITH x AS (
  SELECT e.email_id, e.prompt_version, e.model, e.j.*, e.j.root_cause IS NOT NULL AS root_cause_stated
  FROM (SELECT *, from_json(response, '{EMAIL_STRUCT}') AS j FROM {S}.ai_email_extraction WHERE error IS NULL) e
)
SELECT x.email_id, x.prompt_version, x.model, t.hero, field, truth, predicted,
       (truth IS NULL AND predicted IS NULL) OR truth = predicted AS correct
FROM x JOIN email_truth t ON t.message_id = x.email_id
LATERAL VIEW stack({len(FIELDS)}, {stack}) s AS field, truth, predicted""")

spark.sql(f"""CREATE OR REPLACE TABLE {S}.eval_spec_values
COMMENT 'B05 eval: extracted datasheet specs vs generator truth, per prompt version.' AS
WITH x AS (
  SELECT e.part_id, e.doc_id, e.prompt_version, s.attribute, s.value, s.page
  FROM {S}.ai_spec_extraction e
  LATERAL VIEW explode(from_json(e.response, 'STRUCT<specs: ARRAY<STRUCT<attribute: STRING, value: STRING, page: INT>>>').specs) t AS s
  WHERE e.error IS NULL
),
v AS (SELECT DISTINCT part_id, doc_id, prompt_version FROM x)
SELECT v.part_id, v.doc_id, v.prompt_version, t.hero, t.attribute, t.value AS truth, x.value AS predicted, x.page,
       coalesce(t.value = x.value, false) AS correct
FROM v JOIN spec_truth t ON t.part_id = v.part_id
LEFT JOIN x ON x.part_id = v.part_id AND x.prompt_version = v.prompt_version AND x.attribute = t.attribute""")

spark.sql(f"""CREATE OR REPLACE TABLE {S}.eval_summary
COMMENT 'B05 eval: accuracy per prompt version, field and hero flag.' AS
SELECT 'email' AS kind, prompt_version, field, hero, count(*) AS n, count_if(correct) AS correct,
       round(count_if(correct) / count(*), 4) AS accuracy
FROM {S}.eval_email_fields GROUP BY ALL
UNION ALL
SELECT 'spec', prompt_version, attribute, hero, count(*), count_if(correct), round(count_if(correct) / count(*), 4)
FROM {S}.eval_spec_values GROUP BY ALL""")

res = {}
for kind, t in (("email", "ai_email_extraction"), ("spec", "ai_spec_extraction")):
    latest = spark.sql(f"SELECT prompt_version FROM {S}.{t} ORDER BY extracted_at DESC LIMIT 1").collect()[0][0]
    r = spark.sql(f"""SELECT sum(CASE WHEN hero THEN n END) hn, sum(CASE WHEN hero THEN correct END) hc,
                             sum(CASE WHEN NOT hero THEN n END) on_, sum(CASE WHEN NOT hero THEN correct END) oc
                      FROM {S}.eval_summary WHERE kind = '{kind}' AND prompt_version = '{latest}'""").collect()[0]
    other = (r.oc / r.on_) if r.on_ else 1.0
    res[kind] = {"prompt_version": latest, "hero": f"{r.hc}/{r.hn}", "other_accuracy": round(other, 4),
                 "pass": r.hc == r.hn and other >= 0.95}

ok = all(v["pass"] for v in res.values())
print(json.dumps({"task": "evaluate", **res, "pass": ok}))
if not ok:
    raise SystemExit("B05 eval below the pass bar (hero 100%, others >= 95%); see eval_email_fields / eval_spec_values")
