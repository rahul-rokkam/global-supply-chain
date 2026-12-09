"""B06 equivalence matching (job task, after publish).

1. part_search_text: one row per part (nomenclature, part numbers, supplier, PO line text, datasheet text), CDF on.
2. Vector Search Delta Sync index with managed embeddings over it (created if missing, then synced).
3. For every long-lead single-source part, retrieve the top-k most similar parts across ALL programs.
4. Score each candidate with named signals in deterministic SQL (DECISIONS.md #22-23); the LLM never sets the score:
     NSN match 16, SCD cited in the candidate's PO text 12, approving ECN 20, qualification record to the same QTP 16,
     spec agreement 36 x (share of the target's 12 specs that match exactly). Vector similarity: shown, 0 points.
   Propose to engineering when score >= 70 and no spec is outside tolerance. A human always approves.
5. ai_query writes a one-paragraph explanation for each proposed rank-1 candidate only, grounded in its evidence rows
   (cached by evidence hash, so the LLM reruns only when the evidence changes).

Writes part_search_text, eq_candidates, part_equivalence_evidence, part_equivalence, eq_explanations.
Usage: match.py --catalog C --schema S --vs_endpoint V --embedding_endpoint E --llm_endpoint L [--k 10]
"""
import argparse
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor

from databricks.sdk import WorkspaceClient
from databricks.sdk.errors import NotFound
from databricks.sdk.service.vectorsearch import (DeltaSyncVectorIndexSpecRequest, EmbeddingSourceColumn,
                                                 PipelineType, VectorIndexType)
from pyspark.sql import SparkSession

p = argparse.ArgumentParser()
for a in ("catalog", "schema", "vs_endpoint", "embedding_endpoint", "llm_endpoint"):
    p.add_argument(f"--{a}", required=True)
p.add_argument("--k", type=int, default=10)
args = p.parse_args()
S = f"`{args.catalog}`.`{args.schema}`"
FQ = f"{args.catalog}.{args.schema}"
INDEX = f"{FQ}.part_search_idx"
spark = SparkSession.builder.getOrCreate()
w = WorkspaceClient()
c = lambda q: spark.sql(q).collect()[0][0]


def publish_table(name, cols, comment, select):
    """Create with keys once (RTAS cannot declare constraints), recreate only if the columns changed, then overwrite."""
    want = [x.strip().split()[0] for x in re.split(r",\s*(?![^()]*\))", cols) if not x.strip().startswith("CONSTRAINT")]
    if spark.sql(f"SHOW TABLES IN {S} LIKE '{name}'").collect():
        if [f.name for f in spark.table(f"{S}.{name}").schema.fields] != want:
            spark.sql(f"DROP TABLE {S}.{name}")
    spark.sql(f"CREATE TABLE IF NOT EXISTS {S}.{name} ({cols}) COMMENT '{comment}'")
    spark.sql(f"COMMENT ON TABLE {S}.{name} IS '{comment}'")  # refresh the comment on existing tables
    spark.sql(f"INSERT OVERWRITE {S}.{name} {select}")


# ---------------------------------------------------------------- 1. search text
spark.sql(f"""CREATE TABLE IF NOT EXISTS {S}.part_search_text (
  part_id STRING NOT NULL, program_id STRING, text STRING, CONSTRAINT pk_part_search_text PRIMARY KEY (part_id))
  COMMENT 'Text per part for Vector Search: nomenclature, part numbers, supplier, PO line text, datasheet text.'
  TBLPROPERTIES (delta.enableChangeDataFeed = true)""")
spark.sql(f"COMMENT ON TABLE {S}.part_search_text IS 'Text per part for Vector Search: nomenclature, part numbers, supplier, PO line text, datasheet text.'")
spark.sql(f"""MERGE INTO {S}.part_search_text t USING (
  SELECT p.part_id, p.program_id,
         concat_ws('. ', p.nomenclature, concat('P/N ', p.part_number), concat('Supplier P/N ', p.supplier_part_number),
                   s.supplier_name, p.commodity,
                   (SELECT concat_ws(' | ', collect_set(d.text)) FROM {S}.documents d
                     WHERE d.part_id = p.part_id AND d.doc_type = 'Purchase order line text'),
                   (SELECT substr(concat_ws(' ', collect_list(d.text)), 1, 3000) FROM {S}.documents d
                     WHERE d.part_id = p.part_id AND d.doc_type = 'Supplier datasheet (PDF)')) AS text
  FROM {S}.parts_master p LEFT JOIN {S}.suppliers s ON s.supplier_id = p.primary_supplier_id
) src ON t.part_id = src.part_id
WHEN MATCHED AND (t.text IS DISTINCT FROM src.text OR t.program_id IS DISTINCT FROM src.program_id) THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *
WHEN NOT MATCHED BY SOURCE THEN DELETE""")
n_text = c(f"SELECT count(*) FROM {S}.part_search_text")

# ---------------------------------------------------------------- 2. index
try:
    w.vector_search_indexes.get_index(INDEX)
    created = False
except NotFound:
    w.vector_search_indexes.create_index(
        name=INDEX, endpoint_name=args.vs_endpoint, primary_key="part_id", index_type=VectorIndexType.DELTA_SYNC,
        delta_sync_index_spec=DeltaSyncVectorIndexSpecRequest(
            source_table=f"{FQ}.part_search_text", pipeline_type=PipelineType.TRIGGERED,
            columns_to_sync=["part_id", "program_id", "text"],
            embedding_source_columns=[EmbeddingSourceColumn(name="text", embedding_model_endpoint_name=args.embedding_endpoint)]))
    created = True


def index_status():
    st = w.vector_search_indexes.get_index(INDEX).status
    return bool(st.ready), int(st.indexed_row_count or 0), st.message or ""


deadline = time.time() + 2400
while not index_status()[0]:  # initial build after create
    if time.time() > deadline:
        raise TimeoutError("index not ready: " + index_status()[2])
    time.sleep(20)
if not created:
    for attempt in range(30):  # a sync can be refused while one is already running
        try:
            w.vector_search_indexes.sync_index(INDEX)
            break
        except Exception as e:  # noqa: BLE001
            if attempt == 29:
                raise
            time.sleep(20)
    time.sleep(30)
while True:
    ready, rows, msg = index_status()
    if ready and rows == n_text:
        break
    if time.time() > deadline:
        raise TimeoutError(f"index has {rows} of {n_text} rows: {msg}")
    time.sleep(20)

# ---------------------------------------------------------------- 3. candidates
targets = [r.asDict() for r in spark.sql(f"""SELECT p.part_id, t.text FROM {S}.parts_master p JOIN {S}.part_search_text t USING (part_id)
  WHERE p.long_lead AND p.single_source ORDER BY p.part_id""").collect()]


def retrieve(t):
    for attempt in range(5):
        try:
            res = w.vector_search_indexes.query_index(index_name=INDEX, columns=["part_id"], query_text=t["text"],
                                                      num_results=args.k + 1)
            break
        except Exception:  # noqa: BLE001
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)
    hits = [(row[0], float(row[-1])) for row in (res.result.data_array or []) if row[0] != t["part_id"]][: args.k]
    return [(t["part_id"], cid, score, i + 1) for i, (cid, score) in enumerate(hits)]


with ThreadPoolExecutor(max_workers=8) as ex:
    cand = [row for rows in ex.map(retrieve, targets) for row in rows]
spark.createDataFrame(cand, "target_part_id STRING, candidate_part_id STRING, vs_score DOUBLE, vs_rank INT") \
    .write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{S}.eq_candidates")

# ---------------------------------------------------------------- 4. signals and score
SIGNALS = f"""
WITH c AS (SELECT * FROM {S}.eq_candidates),
tp AS (SELECT p.*, (SELECT max(regexp_extract(d.text, '(QTP-[A-Z]+-[0-9]+)', 1)) FROM {S}.documents d
                    WHERE d.part_id = p.part_id AND d.doc_type = 'Purchase order line text') AS qtp
       FROM {S}.parts_master p),
pair AS (
  SELECT c.*, tp.nsn AS t_nsn, tp.scd_number AS t_scd, tp.qtp AS t_qtp, tp.supplier_part_number AS t_spn,
         cp.nsn AS c_nsn, cp.supplier_part_number AS c_spn
  FROM c JOIN tp ON tp.part_id = c.target_part_id JOIN {S}.parts_master cp ON cp.part_id = c.candidate_part_id
),
scd AS (SELECT pair.target_part_id, pair.candidate_part_id, min(d.doc_id) AS doc_id FROM pair JOIN {S}.documents d
          ON d.part_id = pair.candidate_part_id AND d.doc_type = 'Purchase order line text' AND pair.t_scd IS NOT NULL
         AND d.text LIKE concat('%SCD ', pair.t_scd, '%') GROUP BY ALL),
ecn AS (SELECT pair.target_part_id, pair.candidate_part_id, min(d.doc_id) AS doc_id FROM pair JOIN {S}.documents d
          ON d.doc_type = 'Engineering change notice' AND d.text ILIKE '%approved source%'
         AND d.text LIKE concat('%', pair.t_spn, '%') AND d.text LIKE concat('%', pair.c_spn, '%') GROUP BY ALL),
qual AS (SELECT pair.target_part_id, pair.candidate_part_id, min(d.doc_id) AS doc_id FROM pair JOIN {S}.documents d
          ON d.part_id = pair.candidate_part_id AND d.doc_type LIKE 'First Article%' AND length(pair.t_qtp) > 0
         AND d.text LIKE concat('%', pair.t_qtp, '%') AND d.text LIKE '%ACCEPT%' GROUP BY ALL),
sv AS (  -- spec values with numbers parsed for the tolerance rules
  SELECT part_id, attribute, value, source_doc_id,
         try_cast(regexp_extract(value, '^\\\\s*(-?[0-9.]+)', 1) AS DOUBLE) AS num,
         try_cast(regexp_extract(value, '^(-?[0-9.]+) to', 1) AS DOUBLE) AS lo,
         try_cast(regexp_extract(value, 'to \\\\+?(-?[0-9.]+)', 1) AS DOUBLE) AS hi
  FROM {S}.part_spec_extract),
spec_rows AS (
  SELECT pair.target_part_id, pair.candidate_part_id, a.attribute, a.value AS t_value, b.value AS c_value, b.source_doc_id,
         coalesce(a.value = b.value, false) AS exact,
         coalesce(CASE
           WHEN a.attribute IN ('Gyro bias stability', 'Angle random walk', 'Power') THEN b.num <= a.num
           WHEN a.attribute = 'Accelerometer bias' THEN
             b.num * CASE WHEN b.value LIKE '% mg' THEN 1000 ELSE 1 END <= a.num * CASE WHEN a.value LIKE '% mg' THEN 1000 ELSE 1 END
           WHEN a.attribute = 'Mass' THEN abs(b.num - a.num) <= 0.05 * a.num
           WHEN a.attribute = 'Operating temperature' THEN b.lo <= a.lo AND b.hi >= a.hi
           WHEN a.attribute = 'Shock' THEN b.num >= a.num
           ELSE a.value = b.value END, false) AS within_tolerance
  FROM pair JOIN sv a ON a.part_id = pair.target_part_id LEFT JOIN sv b ON b.part_id = pair.candidate_part_id AND b.attribute = a.attribute),
spec AS (
  SELECT target_part_id, candidate_part_id, count(*) AS n_specs, count_if(exact) AS n_exact, count_if(within_tolerance) AS n_tol,
         count_if(c_value IS NOT NULL) AS n_found, max(source_doc_id) AS doc_id,
         concat_ws('; ', collect_list(CASE WHEN NOT within_tolerance THEN
           concat(attribute, ' ', coalesce(c_value, 'not stated'), ' vs ', t_value) END)) AS failing,
         concat_ws('; ', collect_list(CASE WHEN within_tolerance AND NOT exact THEN
           concat(attribute, ' ', c_value, ' vs ', t_value, ' (within tolerance)') END)) AS near
  FROM spec_rows GROUP BY ALL)
SELECT pair.target_part_id, pair.candidate_part_id, pair.vs_score, pair.vs_rank,
       coalesce(pair.t_nsn = pair.c_nsn, false) AS nsn_match, pair.t_nsn, pair.c_nsn,
       scd.doc_id AS scd_doc, pair.t_scd, ecn.doc_id AS ecn_doc, qual.doc_id AS qual_doc, pair.t_qtp,
       spec.n_specs, spec.n_exact, spec.n_tol, spec.n_found, spec.doc_id AS spec_doc, spec.failing, spec.near,
       pair.c_spn, pair.t_spn
FROM pair
LEFT JOIN scd USING (target_part_id, candidate_part_id) LEFT JOIN ecn USING (target_part_id, candidate_part_id)
LEFT JOIN qual USING (target_part_id, candidate_part_id) LEFT JOIN spec USING (target_part_id, candidate_part_id)"""
spark.sql(SIGNALS).createOrReplaceTempView("sig")

publish_table("part_equivalence_evidence", """target_part_id STRING NOT NULL, candidate_part_id STRING NOT NULL,
  signal STRING NOT NULL, matched BOOLEAN, points DOUBLE, max_points DOUBLE, detail STRING, source_doc_id STRING,
  CONSTRAINT pk_part_equivalence_evidence PRIMARY KEY (target_part_id, candidate_part_id, signal)""",
  "Named match signals per target and candidate part: points, detail and the source document behind each.", f"""
SELECT target_part_id, candidate_part_id, signal, matched, points, max_points, detail, source_doc_id FROM sig
LATERAL VIEW stack(6,
  'NSN cross-reference', nsn_match, CASE WHEN nsn_match THEN 16D ELSE 0D END, 16D,
    CASE WHEN nsn_match THEN concat('Both part numbers map to NSN ', t_nsn) WHEN t_nsn IS NULL THEN 'Target part has no NSN'
         WHEN c_nsn IS NULL THEN concat('Candidate has no NSN (target NSN ', t_nsn, ')')
         ELSE concat('Candidate NSN ', c_nsn, ' differs from target NSN ', t_nsn) END, CAST(NULL AS STRING),
  'Source control drawing', scd_doc IS NOT NULL, CASE WHEN scd_doc IS NOT NULL THEN 12D ELSE 0D END, 12D,
    CASE WHEN scd_doc IS NOT NULL THEN concat(c_spn, ' built to HDS SCD ', t_scd, ' (found in PO line text ', scd_doc, ', not in the part master)')
         WHEN t_scd IS NULL THEN 'Target part has no SCD' ELSE concat('No PO text for the candidate cites SCD ', t_scd) END, scd_doc,
  'Engineering approval', ecn_doc IS NOT NULL, CASE WHEN ecn_doc IS NOT NULL THEN 20D ELSE 0D END, 20D,
    CASE WHEN ecn_doc IS NOT NULL THEN concat(ecn_doc, ' lists ', c_spn, ' and ', t_spn, ' as approved sources')
         ELSE 'No ECN approves this candidate as a source' END, ecn_doc,
  'Qualification record', qual_doc IS NOT NULL, CASE WHEN qual_doc IS NOT NULL THEN 16D ELSE 0D END, 16D,
    CASE WHEN qual_doc IS NOT NULL THEN concat(qual_doc, ' accepted to ', t_qtp)
         WHEN coalesce(length(t_qtp), 0) = 0 THEN 'Target part cites no QTP' ELSE concat('No accepted qualification record to ', t_qtp) END, qual_doc,
  'Datasheet specs (12 attributes)', n_found > 0 AND n_tol = n_specs, CAST(round(36.0 * coalesce(n_exact, 0) / greatest(coalesce(n_specs, 12), 1), 2) AS DOUBLE), 36D,
    CASE WHEN coalesce(n_found, 0) = 0 THEN 'No datasheet specs extracted for the candidate'
         ELSE concat_ws('. ', concat(n_exact, ' of ', n_specs, ' exact, ', n_tol, ' within tolerance'),
                     CASE WHEN length(failing) > 0 THEN concat('Outside tolerance: ', failing) END,
                     CASE WHEN length(near) > 0 THEN near END) END, spec_doc,
  'Semantic similarity (Vector Search)', true, 0D, 0D,
    concat('Rank ', vs_rank, ' of ', {args.k}, ' nearest parts across all programs (score ', format_number(vs_score, 3), '), retrieval only, no points'),
    CAST(NULL AS STRING)
) s AS signal, matched, points, max_points, detail, source_doc_id""")

publish_table("part_equivalence", f"""target_part_id STRING NOT NULL, candidate_part_id STRING NOT NULL,
  candidate_part_number STRING, candidate_nomenclature STRING, candidate_supplier_part_number STRING,
  candidate_program_id STRING, candidate_supplier_id STRING, spec_similarity DOUBLE, specs_within_tolerance BIGINT,
  specs_outside_tolerance BIGINT, nsn_match BOOLEAN, scd_match BOOLEAN, qualification_match BOOLEAN,
  ecn_approved_alternate BOOLEAN, text_similarity DOUBLE, match_points DOUBLE, match_score DOUBLE, match_rank BIGINT,
  propose_to_engineering BOOLEAN, verdict STRING, explanation STRING,
  CONSTRAINT pk_part_equivalence PRIMARY KEY (target_part_id, candidate_part_id),
  CONSTRAINT fk_pe_target FOREIGN KEY (target_part_id) REFERENCES {S}.parts_master,
  CONSTRAINT fk_pe_candidate FOREIGN KEY (candidate_part_id) REFERENCES {S}.parts_master""",
  "Ranked equivalent candidates per long-lead single-source part. match_score = points / 100 from part_equivalence_evidence (deterministic SQL). AI proposes; engineering approves.", f"""
WITH s AS (
  SELECT e.target_part_id, e.candidate_part_id, sum(e.points) AS pts,
         max(CASE WHEN e.signal = 'NSN cross-reference' THEN e.matched END) AS nsn_match,
         max(CASE WHEN e.signal = 'Source control drawing' THEN e.matched END) AS scd_match,
         max(CASE WHEN e.signal = 'Qualification record' THEN e.matched END) AS qualification_match,
         max(CASE WHEN e.signal = 'Engineering approval' THEN e.matched END) AS ecn_approved_alternate
  FROM {S}.part_equivalence_evidence e GROUP BY ALL),
r AS (
  SELECT s.*, g.vs_score, g.n_specs, g.n_exact, g.n_tol, g.n_found, g.failing,
         s.pts >= 70 AND coalesce(g.n_found, 0) > 0 AND g.n_tol = g.n_specs AS propose,
         row_number() OVER (PARTITION BY s.target_part_id ORDER BY s.pts DESC, g.vs_score DESC, s.candidate_part_id) AS rnk
  FROM s JOIN sig g USING (target_part_id, candidate_part_id))
SELECT r.target_part_id, r.candidate_part_id, p.part_number, p.nomenclature, p.supplier_part_number, p.program_id,
       p.primary_supplier_id, round(coalesce(r.n_exact, 0) / greatest(coalesce(r.n_specs, 12), 1), 4),
       coalesce(r.n_tol, 0), coalesce(r.n_specs - r.n_tol, 0),
       r.nsn_match, r.scd_match, r.qualification_match, r.ecn_approved_alternate, round(r.vs_score, 4),
       r.pts, round(r.pts / 100, 4), r.rnk, r.propose,
       CASE WHEN r.propose THEN 'Proposed alternate - route to engineering review'
            WHEN coalesce(r.n_found, 0) = 0 THEN 'Not proposed - no datasheet specs'
            WHEN r.n_tol < r.n_specs THEN concat('Not proposed - outside tolerance: ', r.failing)
            ELSE 'Not proposed - below threshold (needs NSN, SCD, ECN or qualification evidence)' END,
       CAST(NULL AS STRING)
FROM r JOIN {S}.parts_master p ON p.part_id = r.candidate_part_id""")

# ---------------------------------------------------------------- 5. explanation (proposed rank-1 only, cached)
spark.sql(f"""CREATE TABLE IF NOT EXISTS {S}.eq_explanations (target_part_id STRING, candidate_part_id STRING,
  evidence_hash STRING, model STRING, created_at TIMESTAMP, explanation STRING, error STRING)
  COMMENT 'LLM explanation of the top proposed equivalent, grounded in its evidence rows; cached by evidence hash.'""")
EV = f"""SELECT e.target_part_id, e.candidate_part_id,
  concat_ws('\\n', sort_array(collect_list(concat('- ', e.signal, ' (', CAST(e.points AS INT), '/', CAST(e.max_points AS INT), ' pts): ', e.detail)))) AS ev
  FROM {S}.part_equivalence_evidence e JOIN {S}.part_equivalence q USING (target_part_id, candidate_part_id)
  WHERE q.match_rank = 1 AND q.propose_to_engineering GROUP BY ALL"""
prompt = ("Write one paragraph (at most 90 words) for a program manager explaining why the candidate part is a proposed "
          "form, fit and function equivalent of the target part. Use only the evidence below and cite the document IDs it "
          "names. Do not add facts. End by saying the substitution needs engineering review and approval.\\n\\n")
spark.sql(f"""INSERT INTO {S}.eq_explanations
SELECT target_part_id, candidate_part_id, h, '{args.llm_endpoint}', current_timestamp(), r.result, r.errorMessage FROM (
  SELECT x.*, sha2(ev, 256) AS h, ai_query('{args.llm_endpoint}',
    concat('{prompt}', 'Target: ', tp.part_number, ' (', tp.supplier_part_number, ', ', tp.program_id, '). Candidate: ',
           cp.part_number, ' (', cp.supplier_part_number, ', ', cp.program_id, ').\\nEvidence:\\n', ev),
    failOnError => false, modelParameters => named_struct('temperature', CAST(0.0 AS DOUBLE), 'max_tokens', 300)) AS r
  FROM ({EV}) x JOIN {S}.parts_master tp ON tp.part_id = x.target_part_id JOIN {S}.parts_master cp ON cp.part_id = x.candidate_part_id
  WHERE NOT EXISTS (SELECT 1 FROM {S}.eq_explanations z WHERE z.target_part_id = x.target_part_id
                     AND z.candidate_part_id = x.candidate_part_id AND z.evidence_hash = sha2(x.ev, 256) AND z.error IS NULL))""")
spark.sql(f"""MERGE INTO {S}.part_equivalence q USING (
  SELECT x.target_part_id, x.candidate_part_id, z.explanation FROM ({EV}) x JOIN {S}.eq_explanations z
    ON z.target_part_id = x.target_part_id AND z.candidate_part_id = x.candidate_part_id AND z.evidence_hash = sha2(x.ev, 256)
   AND z.error IS NULL
  QUALIFY row_number() OVER (PARTITION BY x.target_part_id, x.candidate_part_id ORDER BY z.created_at DESC) = 1) e
ON q.target_part_id = e.target_part_id AND q.candidate_part_id = e.candidate_part_id
WHEN MATCHED THEN UPDATE SET q.explanation = e.explanation""")

top = spark.sql(f"""SELECT candidate_supplier_part_number, candidate_program_id, match_points, propose_to_engineering
  FROM {S}.part_equivalence WHERE target_part_id = 'PRT-VGP-0007' ORDER BY match_rank LIMIT 1""").collect()
print(json.dumps({"task": "match", "index_created": created, "search_rows": n_text, "targets": len(targets),
                  "candidates": len(cand),
                  "proposed": c(f"SELECT count(*) FROM {S}.part_equivalence WHERE propose_to_engineering"),
                  "imu_t7_top": top[0].asDict() if top else None}))
