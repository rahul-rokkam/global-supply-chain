"""B05 evidence: writes evidence/05_ai_extraction.md from the live v2 tables (verbatim hero outputs, accuracy per field).

Usage:  .venv/bin/python tools/ai_evidence.py [--schema halcyon_scm_v2]
"""
import argparse
from datetime import datetime, timezone
from pathlib import Path

from databricks.sdk import WorkspaceClient

from schedule_evidence import CATALOG, PROFILE, table

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--schema", default="halcyon_scm_v2")
    S = f"{CATALOG}.{ap.parse_args().schema}"
    w = WorkspaceClient(profile=PROFILE)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    doc = f"""# B05 document and email AI

Generated {now} by tools/ai_evidence.py from `{S}` in the live workspace.

Job `halcyon-backend-job`, task `ai_extract` (src/ai/extract.py): `ai_query` with a strict JSON schema at temperature 0
on new supplier messages, `ai_parse_document` on new PDFs, then `ai_query` on new datasheets. Task `publish` builds
supplier_emails, documents, part_spec_extract and schedule_scenarios; delay days, the HDS part number and the expedite
text are derived from the extracted fields, not produced by the model. Task `evaluate` scores every prompt version
against the generator's ground truth (eval volume). Prompts: src/ai/*_prompt.txt; schemas: src/ai/*_schema.json.

## Runs

{table(w, f"SELECT 'email' AS kind, prompt_version, model, count(*) AS rows_, count_if(error IS NOT NULL) AS errors, CAST(min(extracted_at) AS STRING) AS first_run FROM {S}.ai_email_extraction GROUP BY ALL UNION ALL SELECT 'spec', prompt_version, model, count(*), count_if(error IS NOT NULL), CAST(min(extracted_at) AS STRING) FROM {S}.ai_spec_extraction GROUP BY ALL UNION ALL SELECT 'pdf parse', parser, '', count(*), count_if(error IS NOT NULL), CAST(min(parsed_at) AS STRING) FROM {S}.ai_document_parse GROUP BY ALL")}

## Hero delay notice EM-1001: raw model output (verbatim)

{table(w, f"SELECT email_id, prompt_version, response FROM {S}.ai_email_extraction WHERE email_id = 'EM-1001' ORDER BY extracted_at")}

## Hero delay notice EM-1001: published row (what inbox.sql reads)

{table(w, f"SELECT category, priority, x_part_number, x_po_number, CAST(x_original_date AS STRING) AS x_original_date, CAST(x_revised_date AS STRING) AS x_revised_date, x_delay_days, x_root_cause, x_expedite_possible, x_confidence FROM {S}.supplier_emails WHERE email_id = 'EM-1001'")}

## The no-date notice (pitfall check: the model must not invent a revised date)

{table(w, f"SELECT email_id, field, truth, predicted, correct FROM {S}.eval_email_fields WHERE (field IN ('original_ship_date', 'revised_ship_date', 'category', 'priority') AND email_id IN (SELECT email_id FROM {S}.eval_email_fields WHERE field = 'category' AND truth = 'Schedule risk notice')) ORDER BY field")}

## spec_compare.sql: IMU-T7 vs NU-30B (12 attributes)

{table(w, f"SELECT a.attribute, a.value AS imu_t7, b.value AS nu_30b, a.value = b.value AS exact_match, a.page AS imu_page, b.page AS nu30b_page, b.source_text AS nu30b_source_text FROM {S}.part_spec_extract a JOIN {S}.part_spec_extract b ON a.attribute = b.attribute WHERE a.part_id = 'PRT-VGP-0007' AND b.part_id = 'PRT-TSR-0030' ORDER BY a.attribute")}

## Accuracy per field (latest prompt versions)

Pass bar (DECISIONS.md #18): hero rows 100% exact, all other rows >= 95%.

{table(w, f"SELECT kind, field, CASE WHEN hero THEN 'hero' ELSE 'other' END AS rows_, n, correct, accuracy FROM {S}.eval_summary WHERE prompt_version IN ((SELECT max_by(prompt_version, extracted_at) FROM {S}.ai_email_extraction), (SELECT max_by(prompt_version, extracted_at) FROM {S}.ai_spec_extraction)) ORDER BY kind, field, rows_")}

## Failures (latest prompt versions)

{table(w, f"SELECT 'email' AS kind, email_id AS id, field, truth, predicted FROM {S}.eval_email_fields WHERE NOT correct UNION ALL SELECT 'spec', part_id, attribute, truth, predicted FROM {S}.eval_spec_values WHERE NOT correct")}
"""
    (ROOT / "evidence" / "05_ai_extraction.md").write_text(doc)
    print("wrote evidence/05_ai_extraction.md")


if __name__ == "__main__":
    main()
