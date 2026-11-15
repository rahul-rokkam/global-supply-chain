"""Build (or update) the VANGUARD-GPI Supply Chain Genie space as code.

Usage:  .venv/bin/python genie/build_space.py      (writes genie/space_id.txt on create)
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data_gen"))
import config as C  # noqa: E402
from databricks.sdk import WorkspaceClient  # noqa: E402

HERE = Path(__file__).parent
S = C.FQ
TITLE = "VANGUARD-GPI Supply Chain Agent"
DESC = ("Halcyon Defense Systems program supply chain: suppliers, POs, parts, inventory across programs, "
        "Lot 1 schedule, unstructured supplier documents, and Meridian third-party risk data. Synthetic data.")


def hid(*parts: str) -> str:
    return hashlib.md5("|".join(parts).encode()).hexdigest()


def cols(*specs):
    out = []
    for s in specs:
        name, extra = s if isinstance(s, tuple) else (s, {})
        out.append({"column_name": name, **extra})
    return sorted(out, key=lambda c: c["column_name"])


EM = {"enable_entity_matching": True, "enable_format_assistance": True}
TABLES = {
    "programs": cols(("program_id", {**EM, "synonyms": ["program", "contract"]})),
    "suppliers": cols(("supplier_name", {**EM, "synonyms": ["vendor", "supplier"]}), "cage_code"),
    "parts_master": cols(("nomenclature", {"synonyms": ["part name", "description"]}),
                         ("part_number", {"synonyms": ["P/N", "part"]}), ("nsn", {"synonyms": ["national stock number"]})),
    "po_lines": cols(("po_number", {"synonyms": ["purchase order", "PO"]}), ("status", EM)),
    "quality_escapes": cols(("severity", EM)),
    "inventory_index": cols(("program_id", EM), ("qty_on_hand", {"synonyms": ["stock", "on hand"]})),
    "milestones": cols(("milestone_name", {"synonyms": ["Lot 1", "delivery milestone"]})),
    "work_orders": cols(("wo_id", {"synonyms": ["work order", "WO"]})),
    "wo_materials": [],
    "schedule_dependencies": [],
    "milestone_impact": cols(("scenario", EM)),
    "supplier_emails": cols(("category", EM)),
    "documents": cols(("doc_type", EM)),
    "part_spec_extract": [],
    "part_equivalence": cols(("match_score", {"synonyms": ["similarity", "equivalence score"]})),
    "part_equivalence_evidence": [],
    "meridian_supplier_financial_risk": cols(("financial_stress_class", {"synonyms": ["financial stress", "financial health", "financial stability"]})),
    "meridian_firmographics": cols(("employees", {"synonyms": ["company size", "headcount"]})),
}

INSTRUCTIONS = [
    "You are the supply chain analyst for the VANGUARD-GPI program at Halcyon Defense Systems (HDS). The user is the VANGUARD-GPI program manager. Today is 2026-12-03.",
    "IMU-T7 (part_id PRT-VGP-0007, part_number VGP-IMU-T7) is the tactical fiber-optic-gyro IMU from Corvane Navigation (SUP-0117) on PO 4501-22817. Users may call it 'the IMU', 'the Corvane IMU' or 'IMU-T7'.",
    "The key delivery milestone is MS-VGP-L1 'Lot 1 Production Readiness', due 2027-01-29. For questions about how a part delay affects the milestone, use milestone_impact (one row per supply scenario) and report projected_lot1_completion, days_late and schedule_margin_days, plus the critical_path. Also cite the revised_promise_date from po_lines.",
    "On-time delivery (OTD) = percentage of received PO lines (on_time IS NOT NULL) with on_time = TRUE. Use receipt_date for time windows. 'Last 24 months' = receipt_date >= 2024-12-03; 'last 12 months' = receipt_date >= 2025-12-03.",
    "To find equivalent or interchangeable parts across programs, use part_equivalence (ranked by match_rank) joined to part_equivalence_evidence for the signals (NSN, SCD, datasheet specs, qualification, ECN, PO text). Mention the candidate's program, part number, supplier part number, match_score and quantity on hand from inventory_index.",
    "'How many HDS programs a supplier supports' = COUNT(DISTINCT program_id) in po_lines for that supplier. Company size = meridian_firmographics.employees and annual_revenue_usd, joined to suppliers on duns. Financial stability = meridian_supplier_financial_risk (financial_stress_class 1 = lowest risk, 5 = highest), joined on duns. Meridian data arrives via Open Sharing from Databricks Marketplace.",
    "When comparing suppliers, return one row per supplier with: supplier_name, OTD last 24 months, OTD last 12 months, quality escapes in last 24 months, employees, annual revenue, programs supported, financial_stress_class, failure_score_percentile and risk_trend.",
    "Answer in at most two short sentences for an executive audience: lead with the decision-relevant number, avoid listing every column. Round percentages to whole numbers.",
    "Do not end answers with a follow-up question or offer further analysis. State the conclusion and stop.",
]

EXAMPLES = [
    ("How does the Corvane IMU delay affect our Lot 1 milestone?",
     f"""SELECT mi.scenario, mi.imu_receipt_date, mi.projected_lot1_completion, mi.milestone_due_date, mi.days_late, mi.schedule_margin_days, mi.meets_milestone, mi.critical_path
FROM {S}.milestone_impact mi WHERE mi.milestone_id = 'MS-VGP-L1'
AND mi.scenario IN ('Baseline (supplier promise)', 'Corvane revised date (+6 weeks)', 'Expedite from Corvane')
ORDER BY mi.projected_lot1_completion"""),
    ("Find form-fit-function equivalents of IMU-T7 anywhere in the company",
     f"""SELECT e.match_rank, e.candidate_program_id, e.candidate_part_number, e.candidate_nomenclature, e.candidate_supplier_part_number,
s.supplier_name AS candidate_supplier, e.match_score, e.spec_similarity, e.nsn_match, e.scd_match, e.qualification_match, e.ecn_approved_alternate,
i.qty_on_hand, i.site, i.transferable, e.verdict
FROM {S}.part_equivalence e
JOIN {S}.suppliers s ON s.supplier_id = e.candidate_supplier_id
LEFT JOIN {S}.inventory_index i ON i.part_id = e.candidate_part_id
WHERE e.target_part_id = 'PRT-VGP-0007' ORDER BY e.match_rank"""),
    ("Compare Corvane and Brightwater on delivery, quality, size, programs and financial stress",
     f"""WITH otd AS (
  SELECT supplier_id,
    ROUND(100 * AVG(CASE WHEN receipt_date >= DATE'2024-12-03' THEN CAST(on_time AS INT) END), 1) AS otd_24m_pct,
    ROUND(100 * AVG(CASE WHEN receipt_date >= DATE'2025-12-03' THEN CAST(on_time AS INT) END), 1) AS otd_12m_pct,
    COUNT(DISTINCT program_id) AS hds_programs_supported
  FROM {S}.po_lines GROUP BY supplier_id),
qe AS (SELECT supplier_id, COUNT(*) AS quality_escapes_24m FROM {S}.quality_escapes WHERE detected_date >= DATE'2024-12-03' GROUP BY supplier_id)
SELECT s.supplier_name, o.otd_24m_pct, o.otd_12m_pct, COALESCE(q.quality_escapes_24m, 0) AS quality_escapes_24m,
  f.employees, f.annual_revenue_usd, o.hds_programs_supported, r.financial_stress_class, r.failure_score_percentile, r.risk_trend
FROM {S}.suppliers s
JOIN otd o ON o.supplier_id = s.supplier_id
LEFT JOIN qe q ON q.supplier_id = s.supplier_id
LEFT JOIN {S}.meridian_firmographics f ON f.duns = s.duns
LEFT JOIN {S}.meridian_supplier_financial_risk r ON r.duns = s.duns
WHERE s.supplier_name IN ('Corvane Navigation', 'Brightwater Inertial')"""),
    ("What is Corvane's on-time delivery trend by quarter?",
     f"""SELECT DATE_TRUNC('QUARTER', receipt_date) AS quarter, ROUND(100 * AVG(CAST(on_time AS INT)), 1) AS otd_pct, COUNT(*) AS received_lines
FROM {S}.po_lines WHERE supplier_id = 'SUP-0117' AND on_time IS NOT NULL GROUP BY 1 ORDER BY 1"""),
]

SAMPLES = [
    "How does the Corvane IMU delay affect our Lot 1 milestone?",
    "Find form-fit-function equivalents of IMU-T7 anywhere in the company using datasheets, NSN, and qualification records.",
    "Compare Corvane and Brightwater: on-time delivery last 24 months, quality escapes, company size, how many HDS programs they support, and financial stress.",
    "Which single-source long-lead parts on VANGUARD-GPI have suppliers with on-time delivery below 80%?",
]


def build() -> dict:
    tables = []
    for t, cc in sorted(TABLES.items(), key=lambda kv: f"{S}.{kv[0]}"):
        entry = {"identifier": f"{S}.{t}"}
        if cc:
            entry["column_configs"] = cc
        tables.append(entry)
    return {
        "version": 2,
        "config": {"sample_questions": sorted([{"id": hid("sq", q), "question": [q]} for q in SAMPLES], key=lambda x: x["id"])},
        "data_sources": {"tables": tables, "metric_views": [{"identifier": f"{S}.mv_supplier_performance"}]},
        "instructions": {
            "text_instructions": [{"id": hid("ti"), "content": [line + "\n" for line in INSTRUCTIONS]}],
            "example_question_sqls": sorted(
                [{"id": hid("ex", q), "question": [q], "sql": [sql]} for q, sql in EXAMPLES], key=lambda x: x["id"]),
        },
    }


if __name__ == "__main__":
    w = WorkspaceClient(profile=C.PROFILE)
    payload = json.dumps(build())
    sid_file = HERE / "space_id.txt"
    if sid_file.exists():
        sid = sid_file.read_text().strip()
        w.api_client.do("PATCH", f"/api/2.0/genie/spaces/{sid}",
                        body={"serialized_space": payload, "title": TITLE, "description": DESC, "warehouse_id": C.WAREHOUSE_ID})
        print("updated", sid)
    else:
        r = w.api_client.do("POST", "/api/2.0/genie/spaces",
                            body={"serialized_space": payload, "title": TITLE, "description": DESC, "warehouse_id": C.WAREHOUSE_ID})
        sid = r["space_id"]
        sid_file.write_text(sid)
        print("created", sid)
