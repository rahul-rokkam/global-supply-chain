"""Answer key: every number the demo states, recomputed from Unity Catalog.

Usage:
  .venv/bin/python tools/answer_key.py                         # write evidence/answer_key.md from halcyon_scm
  .venv/bin/python tools/answer_key.py --schema halcyon_scm_v2 --check
      # compare a schema against the committed baseline; exit 1 if a fixed number moved

The baseline lives in evidence/answer_key.json. FIXED marks numbers later stages must reproduce exactly
(decided in DECISIONS.md); the rest may drift.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

PROFILE = "fevm-global-supply-chain"
WAREHOUSE_ID = "<warehouse-id>"
CATALOG = "rahul_rokkam"
# --root: repo root when run as a job task (serverless tasks have no __file__).
_ARG_ROOT = next((sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == "--root"), None)
ROOT = Path(_ARG_ROOT) if _ARG_ROOT else Path(__file__).resolve().parents[1]
IN_JOB = "DATABRICKS_RUNTIME_VERSION" in __import__("os").environ
BASELINE = ROOT / "evidence" / "answer_key.json"
REPORT = ROOT / "evidence" / "answer_key.md"

# Numbers the demo states that are NOT in the data (hard-coded in the app). Listed so they are not forgotten.
NOT_IN_DATA = [
    ("Days to source selection", "46", "client/src/lib/demo.ts AWARD_DATE - DEMO_TODAY", "DEMO_SCRIPT.md: 'In 46 days'"),
    ("Corvane OTD drop", "35 points", "client/src/lib/demo.ts SCRIPTS.compare.note", "Genie trace note"),
    ("Ontology size", "10 entities, 12 relationships", "client/src/lib/demo.ts ENTITIES", "Genie trace"),
]

# (key, claim as stated in the demo, where it is stated, SQL returning one value).
# {S} = catalog.schema, {T} = DATE literal of demo_today (dates roll, decision 6; windows and offsets use it).
CLAIMS = [
    ("lot1_due", "Lot 1 due 29 Jan 2027", "DEMO_SCRIPT.md",
     "SELECT CAST(due_date AS STRING) FROM {S}.milestones WHERE milestone_id = 'MS-VGP-L1'"),
    ("lot1_due_offset", "Lot 1 due (days after demo_today)", "derived",
     "SELECT datediff(due_date, {T}) FROM {S}.milestones WHERE milestone_id = 'MS-VGP-L1'"),
    ("revised_ship_offset", "Revised ship date (days after demo_today)", "derived",
     "SELECT datediff(x_revised_date, {T}) FROM {S}.supplier_emails WHERE x_po_number = '4501-22817' AND x_delay_days > 0"),
    ("donor_need_offset", "NU-30B need date (days after demo_today)", "derived",
     "SELECT datediff(MIN(need_date), {T}) FROM {S}.inventory_index WHERE part_id = 'PRT-TSR-0030' AND program_id = 'TALON-SR'"),
    ("margin_baseline", "23 days of margin today", "DEMO_SCRIPT.md, demo.ts note",
     "SELECT schedule_margin_days FROM {S}.milestone_impact WHERE scenario LIKE 'Baseline%'"),
    ("delay_days", "Corvane six weeks late (42 days)", "DEMO_SCRIPT.md, inbox card",
     "SELECT CAST(x_delay_days AS INT) FROM {S}.supplier_emails WHERE x_po_number = '4501-22817' AND x_delay_days > 0"),
    ("revised_ship_date", "Revised ship date", "inbox card",
     "SELECT CAST(x_revised_date AS STRING) FROM {S}.supplier_emails WHERE x_po_number = '4501-22817' AND x_delay_days > 0"),
    ("days_late_revised", "Miss Lot 1 by 19 days", "DEMO_SCRIPT.md, Genie answer",
     "SELECT days_late FROM {S}.milestone_impact WHERE scenario LIKE 'Corvane revised%'"),
    ("days_late_expedite", "Expediting Corvane still misses", "DEMO_SCRIPT.md",
     "SELECT days_late FROM {S}.milestone_impact WHERE scenario LIKE 'Expedite%'"),
    ("days_late_new_order", "New Brightwater order is far too late", "Supplier analysis",
     "SELECT days_late FROM {S}.milestone_impact WHERE scenario LIKE 'New order%'"),
    ("margin_after_transfer", "Back on track with 32 days of margin", "DEMO_SCRIPT.md",
     "SELECT schedule_margin_days FROM {S}.milestone_impact WHERE scenario LIKE 'Transfer%'"),
    ("critical_path_wos", "Work orders on the critical path", "Genie trace ('Critical path to Lot 1', 7 rows)",
     "SELECT size(split(critical_path, ' > ')) FROM {S}.milestone_impact WHERE scenario LIKE 'Corvane revised%'"),
    ("keyword_hits", "Search 'Corvane IMU-T7' finds zero", "DEMO_SCRIPT.md, Inventory page",
     "SELECT COUNT(*) FROM {S}.inventory_index i JOIN {S}.parts_master p ON p.part_id = i.part_id "
     "JOIN {S}.suppliers s ON s.supplier_id = i.supplier_id WHERE i.qty_on_hand > 0 AND "
     "lower(concat_ws(' ', i.part_number, i.nomenclature, s.supplier_name, p.supplier_part_number)) LIKE '%corvane%' AND "
     "lower(concat_ws(' ', i.part_number, i.nomenclature, s.supplier_name, p.supplier_part_number)) LIKE '%imu-t7%'"),
    ("programs", "Searched across 6 programs", "DEMO_SCRIPT.md, demo.ts routing",
     "SELECT COUNT(*) FROM {S}.programs"),
    ("top_equivalent", "Top equivalent is NU-30B at TALON-SR", "DEMO_SCRIPT.md, Genie answer",
     "SELECT concat(candidate_supplier_part_number, ' / ', candidate_program_id) FROM {S}.part_equivalence "
     "WHERE target_part_id = 'PRT-VGP-0007' AND match_rank = 1"),
    ("spec_similarity_pct", "97% match (the overall B06 match score, DECISIONS.md #4 and #22)", "ActionCards.tsx (hard-coded), DEMO_SCRIPT.md",
     "SELECT CAST(ROUND(100 * match_score) AS INT) FROM {S}.part_equivalence WHERE target_part_id = 'PRT-VGP-0007' AND match_rank = 1"),
    ("match_score", "Overall match score (not shown; 97% comes from spec similarity)", "part_equivalence",
     "SELECT match_score FROM {S}.part_equivalence WHERE target_part_id = 'PRT-VGP-0007' AND match_rank = 1"),
    ("specs_compared", "Compared twelve specs", "DEMO_SCRIPT.md, spec drawer",
     "SELECT COUNT(*) FROM {S}.part_spec_extract a JOIN {S}.part_spec_extract b ON a.attribute = b.attribute "
     "WHERE a.part_id = 'PRT-VGP-0007' AND b.part_id = 'PRT-TSR-0030'"),
    ("donor_qty", "Eight of them in bonded stores", "DEMO_SCRIPT.md",
     "SELECT SUM(qty_on_hand) FROM {S}.inventory_index WHERE part_id = 'PRT-TSR-0030' AND program_id = 'TALON-SR'"),
    ("donor_need_date", "Real need date (masked for the VANGUARD persona; spoken as 'not needed for at least 120 days')", "DEMO_SCRIPT.md",
     "SELECT CAST(MIN(need_date) AS STRING) FROM {S}.inventory_index WHERE part_id = 'PRT-TSR-0030' AND program_id = 'TALON-SR'"),
    ("corvane_otd_prior_12m", "Corvane OTD 'high 80s' last year", "DEMO_SCRIPT.md",
     "SELECT CAST(ROUND(100 * AVG(CAST(on_time AS INT))) AS INT) FROM {S}.po_lines WHERE supplier_id = 'SUP-0117' "
     "AND receipt_date >= add_months({T}, -24) AND receipt_date < add_months({T}, -12)"),
    ("corvane_otd_12m", "Corvane OTD fell to 53% this year", "DEMO_SCRIPT.md, Supplier analysis",
     "SELECT CAST(ROUND(100 * AVG(CAST(on_time AS INT))) AS INT) FROM {S}.po_lines WHERE supplier_id = 'SUP-0117' AND receipt_date >= add_months({T}, -12)"),
    ("brightwater_otd_12m", "Brightwater OTD last 12 months", "Supplier analysis",
     "SELECT CAST(ROUND(100 * AVG(CAST(on_time AS INT))) AS INT) FROM {S}.po_lines WHERE supplier_id = 'SUP-0042' AND receipt_date >= add_months({T}, -12)"),
    ("corvane_escapes_24m", "Seven quality escapes", "DEMO_SCRIPT.md, Supplier analysis",
     "SELECT COUNT(*) FROM {S}.quality_escapes WHERE supplier_id = 'SUP-0117' AND detected_date >= add_months({T}, -24)"),
    ("brightwater_escapes_24m", "Brightwater quality escapes", "Supplier analysis",
     "SELECT COUNT(*) FROM {S}.quality_escapes WHERE supplier_id = 'SUP-0042' AND detected_date >= add_months({T}, -24)"),
    ("corvane_stress_class", "Meridian rates Corvane financially stressed", "DEMO_SCRIPT.md",
     "SELECT concat(r.financial_stress_class, ' (', r.risk_trend, ')') FROM {S}.suppliers s "
     "JOIN {S}.meridian_supplier_financial_risk r ON r.duns = s.duns WHERE s.supplier_id = 'SUP-0117'"),
    ("brightwater_stress_class", "Brightwater financial stress", "Supplier analysis",
     "SELECT concat(r.financial_stress_class, ' (', r.risk_trend, ')') FROM {S}.suppliers s "
     "JOIN {S}.meridian_supplier_financial_risk r ON r.duns = s.duns WHERE s.supplier_id = 'SUP-0042'"),
    ("corvane_open_orders", "Lot 2/3 IMU orders to move", "Supplier analysis",
     "SELECT COUNT(*) FROM {S}.po_lines l JOIN {S}.parts_master p ON p.part_id = l.part_id WHERE l.supplier_id = 'SUP-0117' "
     "AND l.program_id = 'VANGUARD-GPI' AND l.receipt_date IS NULL AND l.po_number <> '4501-22817' AND p.part_number = 'VGP-IMU-T7'"),
    ("kpi_active_suppliers", "KPI: active suppliers", "kpis.sql",
     "SELECT COUNT(*) FROM {S}.suppliers WHERE status = 'Active'"),
    ("kpi_single_source_long_lead_pct", "KPI: single-source long-lead parts %", "kpis.sql",
     "SELECT CAST(ROUND(100 * AVG(CAST(single_source AS INT))) AS INT) FROM {S}.parts_master WHERE long_lead"),
    ("kpi_open_po_lines", "KPI: open PO lines", "kpis.sql",
     "SELECT COUNT(*) FROM {S}.po_lines WHERE receipt_date IS NULL"),
    ("kpi_parts", "KPI: parts", "kpis.sql", "SELECT COUNT(*) FROM {S}.parts_master"),
    ("kpi_po_lines", "KPI: PO lines", "kpis.sql", "SELECT COUNT(*) FROM {S}.po_lines"),
]

# The legacy schema stored the headline 97 as spec_similarity (0.97; match_score 0.979). v2 states it as the overall
# B06 match score (DECISIONS.md #4, #22), so the legacy baseline keeps its original query.
# v2 masks other programs' need_date for the VANGUARD persona (DECISIONS.md #31); the answer key states the real value,
# so on v2 it reads the unmasked silver table (policies apply to gold consumption tables only).
V2_SQL = {
    "donor_need_offset": "SELECT datediff(MIN(s.need_date), {T}) FROM {S}.silver_inventory s JOIN {S}.parts_master p "
                         "ON p.part_number = s.matnr WHERE p.part_id = 'PRT-TSR-0030'",
    "donor_need_date": "SELECT CAST(MIN(s.need_date) AS STRING) FROM {S}.silver_inventory s JOIN {S}.parts_master p "
                       "ON p.part_number = s.matnr WHERE p.part_id = 'PRT-TSR-0030'",
}

LEGACY_SQL = {
    "spec_similarity_pct": "SELECT CAST(ROUND(100 * spec_similarity) AS INT) FROM {S}.part_equivalence "
                           "WHERE target_part_id = 'PRT-VGP-0007' AND match_rank = 1",
}


def run(w: WorkspaceClient, sql: str) -> str:
    r = w.statement_execution.execute_statement(statement=sql, warehouse_id=WAREHOUSE_ID, wait_timeout="50s")
    while r.status.state in (StatementState.PENDING, StatementState.RUNNING):
        r = w.statement_execution.get_statement(r.statement_id)
    if r.status.state != StatementState.SUCCEEDED:
        return f"ERROR: {r.status.error.message.splitlines()[0][:120]}"
    rows = r.result.data_array or []
    return "(no rows)" if not rows else str(rows[0][0])


def demo_today(w: WorkspaceClient, schema: str) -> str:
    if schema == "halcyon_scm":  # legacy schema, authored at the fixed story date
        return "2026-12-03"
    reg = w.files.download(f"/Volumes/{CATALOG}/{schema}/landing/registry.json").contents.read()
    return json.loads(reg)["demo_today"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--schema", default="halcyon_scm")
    ap.add_argument("--demo-today", help="override; default: the schema's landing/registry.json, or 2026-12-03 for halcyon_scm")
    ap.add_argument("--check", action="store_true", help="compare with evidence/answer_key.json instead of rewriting it")
    a = (ap.add_argument('--root', help='repo root (job task)') and None) or ap.parse_args()
    S = f"{CATALOG}.{a.schema}"
    w = WorkspaceClient() if IN_JOB else WorkspaceClient(profile=PROFILE)
    today = a.demo_today or demo_today(w, a.schema)
    claims = [(k, LEGACY_SQL.get(k, sql) if a.schema == "halcyon_scm" else V2_SQL.get(k, sql)) for k, _, _, sql in CLAIMS]
    values = {k: run(w, sql.format(S=S, T=f"DATE'{today}'")) for k, sql in claims}

    if a.check:
        base = json.loads(BASELINE.read_text())
        bad = []
        for k, claim, _, _ in CLAIMS:
            b = base["values"].get(k)
            flag = "FIXED" if k in base.get("fixed", []) else "drift ok"
            same = values[k] == b
            if not same and flag == "FIXED":
                bad.append(k)
            print(f"{'OK ' if same else ('FAIL' if flag == 'FIXED' else 'diff')}  {k:34s} {b!s:>24} -> {values[k]!s:<24} [{flag}]")
        print(json.dumps({"schema": S, "demo_today": today, "checked": len(CLAIMS), "fixed_failed": bad}))
        return 1 if bad else 0

    fixed = json.loads(BASELINE.read_text()).get("fixed", []) if BASELINE.exists() else []
    BASELINE.parent.mkdir(exist_ok=True)
    prev = json.loads(BASELINE.read_text()) if BASELINE.exists() else {}
    BASELINE.write_text(json.dumps({**prev, "schema": S, "demo_today": today, "fixed": fixed, "values": values}, indent=2) + "\n")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    out = [
        "# Answer key", "",
        f"Generated {now} by tools/answer_key.py from `{S}` in the live workspace (demo_today {today}).", "",
        "Every number the demo states, recomputed from Unity Catalog. Later stages must reproduce the FIXED "
        "ones exactly (`--check` fails otherwise); the others may drift. The SQL for each is in tools/answer_key.py.", "",
        "| Key | Claim in the demo | Where stated | Value | Fixed |", "|---|---|---|---|---|",
    ]
    out += [f"| `{k}` | {c} | {where} | {values[k]} | {'yes' if k in fixed else ''} |" for k, c, where, _ in CLAIMS]
    out += ["", "## Stated in the demo but not in the data", "", "| Claim | Value | Hard-coded in | Shown in |", "|---|---|---|---|"]
    out += [f"| {c} | {v} | {f} | {s} |" for c, v, f, s in NOT_IN_DATA]
    REPORT.write_text("\n".join(out) + "\n")
    print(json.dumps({"schema": S, "claims": len(CLAIMS), "errors": [k for k, v in values.items() if v.startswith("ERROR")]}))
    return 0


if __name__ == "__main__":
    rc = main()
    if rc:  # a job runner treats any SystemExit, even 0, as a failure, so exit only on failure
        sys.exit(rc)
