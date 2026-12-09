"""B06 evidence: writes evidence/06_equivalence.md from the live v2 tables.

Usage:  .venv/bin/python tools/match_evidence.py [--schema halcyon_scm_v2]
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
    idx = w.vector_search_indexes.get_index(f"{S}.part_search_idx")
    doc = f"""# B06 equivalence matching

Generated {now} by tools/match_evidence.py from `{S}` in the live workspace.

Job `halcyon-backend-job`, task `match` (src/match/match.py). Candidates come from a Vector Search Delta Sync index
(`{idx.name}` on endpoint `{idx.endpoint_name}`, managed embeddings, {idx.status.indexed_row_count} parts) queried for
every long-lead single-source part across all programs. The score is deterministic SQL over named signals
(DECISIONS.md #22): NSN 16, SCD in PO text 12, approving ECN 20, qualification to the same QTP 16, spec agreement
36 x exact share. Vector similarity: retrieval only, 0 points. Propose to engineering at >= 70 with no spec outside
tolerance (#23). The AI proposes; a human approves.

## Coverage

{table(w, f"SELECT count(DISTINCT target_part_id) AS targets, count(*) AS candidates, count_if(propose_to_engineering) AS proposed FROM {S}.part_equivalence")}

## IMU-T7 (PRT-VGP-0007): ranked candidates

{table(w, f"SELECT match_rank, candidate_supplier_part_number AS candidate, candidate_program_id AS program, match_points AS points, spec_similarity, specs_outside_tolerance, text_similarity AS vector_score, propose_to_engineering, verdict FROM {S}.part_equivalence WHERE target_part_id = 'PRT-VGP-0007' ORDER BY match_rank")}

Vector similarity alone ranks the two decoys above NU-30B; the evidence signals separate them.

## NU-30B evidence trail (equivalence_evidence.sql)

{table(w, f"SELECT signal, matched, points, max_points, detail, source_doc_id FROM {S}.part_equivalence_evidence WHERE target_part_id = 'PRT-VGP-0007' AND candidate_part_id = 'PRT-TSR-0030' ORDER BY max_points DESC, signal")}

## Temperature-fail decoy HX-3300 (below threshold, failing signal visible)

{table(w, f"SELECT signal, matched, points, detail FROM {S}.part_equivalence_evidence WHERE target_part_id = 'PRT-VGP-0007' AND candidate_part_id = 'PRT-ORN-0090' ORDER BY max_points DESC, signal")}

## Explanation for the proposed candidate (ai_query, grounded in the rows above; cached by evidence hash)

{table(w, f"SELECT model, CAST(created_at AS STRING) AS created_at, explanation FROM {S}.eq_explanations")}
"""
    (ROOT / "evidence" / "06_equivalence.md").write_text(doc)
    print("wrote evidence/06_equivalence.md")


if __name__ == "__main__":
    main()
