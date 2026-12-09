"""B07: build (or update) a separate Genie space on the rebuilt backend (halcyon_scm_v2), next to the live one.

The live space (genie/space_id.txt, built by build_space.py on halcyon_scm) is untouched until cutover (B12).
Differences from the live space:
  - metric views instead of the base tables they replace (one fact source): mv_milestone_readiness instead of
    milestone_impact, mv_inventory_availability instead of inventory_index, mv_supplier_performance instead of
    quality_escapes and the OTD math on po_lines;
  - the glossary table's definitions become instructions;
  - "today", the Lot 1 due date and the time windows are read from the data (demo_calendar, milestones), not typed in.

Usage:  .venv/bin/python genie/build_space_v2.py [--schema halcyon_scm_v2]   (writes genie/space_id_v2.txt on create)
"""
import argparse
import json
import sys
from pathlib import Path

_ARG_ROOT = next((sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == "--root"), None)  # job task: no __file__
_ROOT = Path(_ARG_ROOT) if _ARG_ROOT else Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "data_gen"))
sys.path.insert(0, str(_ROOT / "genie"))
import config as C  # noqa: E402
from build_space import EM, cols, hid  # noqa: E402
from databricks.sdk import WorkspaceClient  # noqa: E402
from databricks.sdk.service.sql import StatementState  # noqa: E402

HERE = _ROOT / "genie"
ap = argparse.ArgumentParser()
ap.add_argument("--schema", default="halcyon_scm_v2")
ap.add_argument("--root", help="repo root (job task)")
ap.add_argument("--space-id", help="update this space (job task); default: genie/space_id_v2.txt, created if missing")
args = ap.parse_args()
S = f"{C.CATALOG}.{args.schema}"
SID_FILE = HERE / "space_id_v2.txt"
TITLE = "VANGUARD-GPI Supply Chain Agent (v2 backend)"
DESC = ("Rebuilt backend for the VANGUARD-GPI demo: computed schedule impact, AI-extracted supplier notices and specs, "
        "evidence-based part equivalence, governed metric views. Synthetic data.")

w = WorkspaceClient() if "DATABRICKS_RUNTIME_VERSION" in __import__("os").environ else WorkspaceClient(profile=C.PROFILE)


def sql(q: str) -> list[list]:
    r = w.statement_execution.execute_statement(statement=q, warehouse_id=C.WAREHOUSE_ID, wait_timeout="50s")
    while r.status.state in (StatementState.PENDING, StatementState.RUNNING):
        r = w.statement_execution.get_statement(r.statement_id)
    if r.status.state != StatementState.SUCCEEDED:
        raise RuntimeError(r.status.error.message)
    return r.result.data_array or []


TODAY = sql(f"SELECT CAST(demo_today AS STRING) FROM {S}.demo_calendar")[0][0]
DUE, MS_NAME = sql(f"SELECT CAST(due_date AS STRING), milestone_name FROM {S}.milestones WHERE milestone_id = 'MS-VGP-L1'")[0]
GLOSSARY = sql(f"SELECT term, definition, maps_to FROM {S}.glossary ORDER BY term")
T = f"DATE'{TODAY}'"

TABLES = {
    "programs": cols(("program_id", {**EM, "synonyms": ["program", "contract"]})),
    "suppliers": cols(("supplier_name", {**EM, "synonyms": ["vendor", "supplier"]}), "cage_code"),
    "parts_master": cols(("nomenclature", {"synonyms": ["part name", "description"]}),
                         ("part_number", {"synonyms": ["P/N", "part"]}), ("nsn", {"synonyms": ["national stock number"]})),
    "po_lines": cols(("po_number", {"synonyms": ["purchase order", "PO"]}), ("status", EM)),
    "milestones": cols(("milestone_name", {"synonyms": ["Lot 1", "delivery milestone"]})),
    "work_orders": cols(("wo_id", {"synonyms": ["work order", "WO"]})),
    "wo_materials": [],
    "schedule_dependencies": [],
    "schedule_projection": [],
    "supplier_emails": cols(("category", EM)),
    "documents": cols(("doc_type", EM)),
    "part_spec_extract": [],
    "part_equivalence": cols(("match_score", {"synonyms": ["similarity", "equivalence score"]})),
    "part_equivalence_evidence": [],
    "meridian_supplier_financial_risk": cols(("financial_stress_class", {"synonyms": ["financial stress", "financial health", "financial stability"]})),
    "meridian_firmographics": cols(("employees", {"synonyms": ["company size", "headcount"]})),
    "glossary": [],
}
METRIC_VIEWS = ["mv_milestone_readiness", "mv_inventory_availability", "mv_supplier_performance"]

INSTRUCTIONS = [
    f"You are the supply chain analyst for the VANGUARD-GPI program at Halcyon Defense Systems (HDS). The user is the VANGUARD-GPI program manager. Today is {TODAY}.",
    "IMU-T7 (part_id PRT-VGP-0007, part_number VGP-IMU-T7) is the tactical fiber-optic-gyro IMU from Corvane Navigation (SUP-0117) on PO 4501-22817. Users may call it 'the IMU', 'the Corvane IMU' or 'IMU-T7'.",
    f"The key delivery milestone is MS-VGP-L1 '{MS_NAME}', due {DUE}. For how a part delay affects it, use the metric view mv_milestone_readiness (one row per supply scenario): MEASURE(days_late), MEASURE(schedule_margin_days), MEASURE(projected_completion) and the critical_path dimension. The supplier's revised ship date and delay days are in supplier_emails (x_revised_date, x_delay_days), extracted from the delay notice.",
    f"On-time delivery, quality escapes and programs supported come only from the metric view mv_supplier_performance (MEASURE(otd_pct), MEASURE(escapes), MEASURE(programs_supported)); do not recompute them from po_lines. Time windows filter event_date: 'last 12 months' = event_date >= add_months({T}, -12); 'last 24 months' = event_date >= add_months({T}, -24); 'the prior 12 months' = event_date >= add_months({T}, -24) AND event_date < add_months({T}, -12).",
    "To find equivalent or interchangeable parts across programs, use part_equivalence (ranked by match_rank; match_score is deterministic evidence points / 100; propose_to_engineering and verdict say whether it goes to engineering review) joined to part_equivalence_evidence for the named signals. Stock and transferable quantity come from the metric view mv_inventory_availability. The AI only proposes; engineering approves. Name candidate parts by their supplier part number first (for example 'NU-30B at TALON-SR'), then the HDS part number.",
    "Company size = meridian_firmographics.employees and annual_revenue_usd, joined to suppliers on duns. Financial stability = meridian_supplier_financial_risk (financial_stress_class 1 = lowest risk, 5 = highest), joined on duns. Meridian data arrives via Open Sharing (simulated in this demo).",
    "When comparing suppliers, return one row per supplier with: supplier, OTD last 24 months, OTD last 12 months, quality escapes in the last 24 months, employees, annual revenue, programs supported, financial_stress_class, failure_score_percentile and risk_trend.",
    "Answer in at most two short sentences for an executive audience: lead with the decision-relevant number, avoid listing every column. Round percentages to whole numbers.",
    "Do not end answers with a follow-up question or offer further analysis. State the conclusion and stop.",
    "Business glossary (also in the glossary table): " + " ".join(f"{t}: {d} [{m}]" for t, d, m in GLOSSARY),
]

EXAMPLES = [
    ("How does the Corvane IMU delay affect our Lot 1 milestone?",
     f"""SELECT scenario, MEASURE(imu_receipt_date) AS imu_receipt_date, MEASURE(projected_completion) AS projected_completion, due_date,
  MEASURE(days_late) AS days_late, MEASURE(schedule_margin_days) AS schedule_margin_days, critical_path
FROM {S}.mv_milestone_readiness
WHERE milestone_id = 'MS-VGP-L1' AND scenario_id IN ('baseline', 'corvane_revised', 'corvane_expedite')
GROUP BY scenario, due_date, critical_path
ORDER BY projected_completion"""),
    ("Find form-fit-function equivalents of IMU-T7 anywhere in the company",
     f"""SELECT e.match_rank, e.candidate_program_id, e.candidate_part_number, e.candidate_nomenclature, e.candidate_supplier_part_number,
  s.supplier_name AS candidate_supplier, e.match_score, e.spec_similarity, e.nsn_match, e.scd_match, e.qualification_match,
  e.ecn_approved_alternate, inv.site, inv.qty_on_hand, inv.transferable_qty, e.propose_to_engineering, e.verdict
FROM {S}.part_equivalence e
JOIN {S}.suppliers s ON s.supplier_id = e.candidate_supplier_id
LEFT JOIN (SELECT part_id, site, MEASURE(qty_on_hand) AS qty_on_hand, MEASURE(transferable_qty) AS transferable_qty
           FROM {S}.mv_inventory_availability GROUP BY part_id, site) inv ON inv.part_id = e.candidate_part_id
WHERE e.target_part_id = 'PRT-VGP-0007' AND e.match_rank <= 5
ORDER BY e.match_rank"""),
    ("Compare Corvane and Brightwater on delivery, quality, size, programs and financial stress",
     f"""WITH perf AS (
  SELECT supplier_id, supplier,
    MEASURE(otd_pct) FILTER (WHERE event_date >= add_months({T}, -24)) AS otd_24m_pct,
    MEASURE(otd_pct) FILTER (WHERE event_date >= add_months({T}, -12)) AS otd_12m_pct,
    MEASURE(escapes) FILTER (WHERE event_date >= add_months({T}, -24)) AS quality_escapes_24m,
    MEASURE(programs_supported) AS hds_programs_supported
  FROM {S}.mv_supplier_performance GROUP BY supplier_id, supplier)
SELECT p.supplier, p.otd_24m_pct, p.otd_12m_pct, p.quality_escapes_24m, f.employees, f.annual_revenue_usd,
  p.hds_programs_supported, r.financial_stress_class, r.failure_score_percentile, r.risk_trend
FROM perf p
JOIN {S}.suppliers s ON s.supplier_id = p.supplier_id
LEFT JOIN {S}.meridian_firmographics f ON f.duns = s.duns
LEFT JOIN {S}.meridian_supplier_financial_risk r ON r.duns = s.duns
WHERE p.supplier IN ('Corvane Navigation', 'Brightwater Inertial')"""),
    ("What is Corvane's on-time delivery trend by quarter?",
     f"""SELECT quarter, MEASURE(otd_pct) AS otd_pct, MEASURE(received_lines) AS received_lines
FROM {S}.mv_supplier_performance
WHERE supplier = 'Corvane Navigation' AND event_date >= add_months({T}, -24)
GROUP BY quarter ORDER BY quarter"""),
]

SAMPLES = [
    "How does the Corvane IMU delay affect our Lot 1 milestone?",
    "Find form-fit-function equivalents of IMU-T7 anywhere in the company using datasheets, NSN, and qualification records.",
    "Compare Corvane and Brightwater: on-time delivery last 24 months, quality escapes, company size, how many HDS programs they support, and financial stress.",
    "Which single-source long-lead parts on VANGUARD-GPI have suppliers with on-time delivery below 80%?",
]


def build() -> dict:
    tables = [{"identifier": f"{S}.{t}", **({"column_configs": cc} if cc else {})}
              for t, cc in sorted(TABLES.items(), key=lambda kv: f"{S}.{kv[0]}")]
    return {
        "version": 2,
        "config": {"sample_questions": sorted([{"id": hid("sq2", q), "question": [q]} for q in SAMPLES], key=lambda x: x["id"])},
        "data_sources": {"tables": tables,
                         "metric_views": [{"identifier": f"{S}.{m}"} for m in sorted(METRIC_VIEWS)]},
        "instructions": {
            "text_instructions": [{"id": hid("ti2"), "content": [line + "\n" for line in INSTRUCTIONS]}],
            "example_question_sqls": sorted(
                [{"id": hid("ex2", q), "question": [q], "sql": [s]} for q, s in EXAMPLES], key=lambda x: x["id"]),
        },
    }


if __name__ == "__main__":
    for q, s in EXAMPLES:  # every example must run before it is published
        sql(s)
    payload = json.dumps(build())
    body = {"serialized_space": payload, "title": TITLE, "description": DESC, "warehouse_id": C.WAREHOUSE_ID}
    if args.space_id or SID_FILE.exists():
        sid = args.space_id or SID_FILE.read_text().strip()
        w.api_client.do("PATCH", f"/api/2.0/genie/spaces/{sid}", body=body)
        print(json.dumps({"task": "genie_refresh", "space_id": sid, "examples_checked": len(EXAMPLES), "instructions": len(INSTRUCTIONS)}))
    else:
        sid = w.api_client.do("POST", "/api/2.0/genie/spaces", body=body)["space_id"]
        SID_FILE.write_text(sid)
        print("created", sid)
