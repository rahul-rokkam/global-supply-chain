"""B07 evidence: writes evidence/07_semantics.md (metric views, glossary, tags, ontology, Genie hero answers).

Usage:  .venv/bin/python tools/semantics_evidence.py [--schema halcyon_scm_v2]
"""
import argparse
import time
from datetime import datetime, timezone
from pathlib import Path

from databricks.sdk import WorkspaceClient

from schedule_evidence import CATALOG, PROFILE, table

ROOT = Path(__file__).resolve().parents[1]
HERO = [
    "How does the Corvane IMU delay affect our Lot 1 milestone?",
    "Find form-fit-function equivalents of IMU-T7 anywhere in the company using datasheets, NSN, and qualification records.",
    "Compare Corvane and Brightwater: on-time delivery last 24 months, quality escapes, company size, how many HDS programs they support, and financial stress.",
]


def genie(w, sid, q):
    r = w.api_client.do("POST", f"/api/2.0/genie/spaces/{sid}/start-conversation", body={"content": q})
    cid, mid = r["conversation_id"], r["message_id"]
    while True:
        m = w.api_client.do("GET", f"/api/2.0/genie/spaces/{sid}/conversations/{cid}/messages/{mid}")
        if m["status"] in ("COMPLETED", "FAILED", "CANCELLED"):
            break
        time.sleep(3)
    out = [f"### {q}", "", f"Status: {m['status']}", ""]
    for a in m.get("attachments", []):
        if "query" in a:
            out += ["Genie's SQL:", "", "```sql", a["query"]["query"].strip(), "```", ""]
            res = w.api_client.do("GET", f"/api/2.0/genie/spaces/{sid}/conversations/{cid}/messages/{mid}/query-result/{a['attachment_id']}")
            sr = res.get("statement_response", {})
            cols = [c["name"] for c in sr.get("manifest", {}).get("schema", {}).get("columns", [])]
            rows = sr.get("result", {}).get("data_array", []) or []
            out += ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
            out += ["| " + " | ".join("" if v is None else str(v)[:80] for v in r_) + " |" for r_ in rows[:6]] + [""]
        if "text" in a:
            out += ["Answer: " + a["text"]["content"].strip(), ""]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--schema", default="halcyon_scm_v2")
    S = f"{CATALOG}.{ap.parse_args().schema}"
    w = WorkspaceClient(profile=PROFILE)
    sid = (ROOT / "genie" / "space_id_v2.txt").read_text().strip()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    T = "(SELECT demo_today FROM " + S + ".demo_calendar)"
    doc = f"""# B07 semantic layer and ontology

Generated {now} by tools/semantics_evidence.py from `{S}` and the v2 Genie space `{sid}` (genie/build_space_v2.py).
Task `semantics` (src/semantics/semantics.py) runs last in `halcyon-backend-job`, so the metric views, glossary
comments, tags, keys and ontology regenerate after every pipeline run. The live Genie space is unchanged until cutover.

## Metric views (one query each)

{table(w, f"SELECT scenario, MEASURE(days_late) AS days_late, MEASURE(schedule_margin_days) AS schedule_margin_days FROM {S}.mv_milestone_readiness WHERE milestone_id = 'MS-VGP-L1' GROUP BY scenario ORDER BY schedule_margin_days DESC")}

{table(w, f"SELECT part, supplier_part_number, program, site, MEASURE(qty_on_hand) AS qty_on_hand, MEASURE(transferable_qty) AS transferable_qty FROM {S}.mv_inventory_availability WHERE supplier_part_number IN ('NU-30B', 'TQ-120', 'HX-3300') GROUP BY ALL ORDER BY part")}

{table(w, f"SELECT supplier, MEASURE(otd_pct) FILTER (WHERE event_date >= add_months({T}, -24) AND event_date < add_months({T}, -12)) AS otd_prior_12m, MEASURE(otd_pct) FILTER (WHERE event_date >= add_months({T}, -12)) AS otd_12m, MEASURE(escapes) FILTER (WHERE event_date >= add_months({T}, -24)) AS escapes_24m FROM {S}.mv_supplier_performance WHERE supplier_id IN ('SUP-0117', 'SUP-0042') GROUP BY supplier")}

## Glossary

{table(w, f"SELECT term, definition, maps_to, owner FROM {S}.glossary ORDER BY term")}

## Tags (plain UC tags, DECISIONS.md #25-27)

{table(w, f"SELECT table_name, concat_ws(', ', collect_list(concat(tag_name, '=', tag_value))) AS tags FROM {CATALOG}.information_schema.table_tags WHERE schema_name = '{S.split('.')[1]}' GROUP BY table_name ORDER BY table_name")}

## Ontology (generated from information_schema foreign keys)

{table(w, f"SELECT entity, table_name, business_owner, table_type FROM {S}.ontology_entities ORDER BY entity")}

{table(w, f"SELECT from_entity, to_entity, join_key, constraint_name FROM {S}.ontology_relationships ORDER BY from_entity, to_entity")}

## Genie hero questions (v2 space)

""" + "\n".join(genie(w, sid, q) for q in HERO)
    (ROOT / "evidence" / "07_semantics.md").write_text(doc)
    print("wrote evidence/07_semantics.md")


if __name__ == "__main__":
    main()
