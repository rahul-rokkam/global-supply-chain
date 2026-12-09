# Answer key

Generated 2026-12-09 16:49 UTC by tools/answer_key.py from `rahul_rokkam.halcyon_scm_v2` in the live workspace (demo_today 2026-12-07).

Every number the demo states, recomputed from Unity Catalog. Later stages must reproduce the FIXED ones exactly (`--check` fails otherwise); the others may drift. The SQL for each is in tools/answer_key.py.

| Key | Claim in the demo | Where stated | Value | Fixed |
|---|---|---|---|---|
| `lot1_due` | Lot 1 due 29 Jan 2027 | DEMO_SCRIPT.md | 2027-02-02 |  |
| `lot1_due_offset` | Lot 1 due (days after demo_today) | derived | 57 | yes |
| `revised_ship_offset` | Revised ship date (days after demo_today) | derived | 53 | yes |
| `donor_need_offset` | NU-30B need date (days after demo_today) | derived | 256 | yes |
| `margin_baseline` | 23 days of margin today | DEMO_SCRIPT.md, demo.ts note | 23 | yes |
| `delay_days` | Corvane six weeks late (42 days) | DEMO_SCRIPT.md, inbox card | 42 | yes |
| `revised_ship_date` | Revised ship date | inbox card | 2027-01-29 |  |
| `days_late_revised` | Miss Lot 1 by 19 days | DEMO_SCRIPT.md, Genie answer | 19 | yes |
| `days_late_expedite` | Expediting Corvane still misses | DEMO_SCRIPT.md | 15 | yes |
| `days_late_new_order` | New Brightwater order is far too late | Supplier analysis | 218 |  |
| `margin_after_transfer` | Back on track with 32 days of margin | DEMO_SCRIPT.md | 32 | yes |
| `critical_path_wos` | Work orders on the critical path | Genie trace ('Critical path to Lot 1', 7 rows) | 6 |  |
| `keyword_hits` | Search 'Corvane IMU-T7' finds zero | DEMO_SCRIPT.md, Inventory page | 0 | yes |
| `programs` | Searched across 6 programs | DEMO_SCRIPT.md, demo.ts routing | 6 | yes |
| `top_equivalent` | Top equivalent is NU-30B at TALON-SR | DEMO_SCRIPT.md, Genie answer | NU-30B / TALON-SR | yes |
| `spec_similarity_pct` | 97% match (the overall B06 match score, DECISIONS.md #4 and #22) | match card (demo_facts), DEMO_SCRIPT.md | 97 | yes |
| `match_score` | Overall match score (not shown; 97% comes from spec similarity) | part_equivalence | 0.97 |  |
| `specs_compared` | Compared twelve specs | DEMO_SCRIPT.md, spec drawer | 12 | yes |
| `donor_qty` | Eight of them in bonded stores | DEMO_SCRIPT.md | 8 | yes |
| `donor_need_date` | Real need date (masked for the VANGUARD persona; spoken as 'not needed for at least 120 days') | DEMO_SCRIPT.md | 2027-08-20 |  |
| `corvane_otd_prior_12m` | Corvane OTD 'high 80s' last year | DEMO_SCRIPT.md | 88 | yes |
| `corvane_otd_12m` | Corvane OTD fell to 53% this year | DEMO_SCRIPT.md, Supplier analysis | 53 | yes |
| `brightwater_otd_12m` | Brightwater OTD last 12 months | Supplier analysis | 100 |  |
| `corvane_escapes_24m` | Seven quality escapes | DEMO_SCRIPT.md, Supplier analysis | 7 | yes |
| `brightwater_escapes_24m` | Brightwater quality escapes | Supplier analysis | 1 |  |
| `corvane_stress_class` | Meridian rates Corvane financially stressed | DEMO_SCRIPT.md | 4 (Deteriorating) | yes |
| `brightwater_stress_class` | Brightwater financial stress | Supplier analysis | 1 (Stable) | yes |
| `corvane_open_orders` | Lot 2/3 IMU orders to move | Supplier analysis | 2 | yes |
| `kpi_active_suppliers` | KPI: active suppliers | kpis.sql | 412 |  |
| `kpi_single_source_long_lead_pct` | KPI: single-source long-lead parts % | kpis.sql | 62 |  |
| `kpi_open_po_lines` | KPI: open PO lines | kpis.sql | 3446 |  |
| `kpi_parts` | KPI: parts | kpis.sql | 2418 |  |
| `kpi_po_lines` | KPI: PO lines | kpis.sql | 16547 |  |

## Stated in the demo but not in the data

| Claim | Value | Hard-coded in | Shown in |
|---|---|---|---|
| Days to source selection | 46 | client/src/lib/demo.ts AWARD_DATE - DEMO_TODAY | DEMO_SCRIPT.md: 'In 46 days' |
| Corvane OTD drop | 35 points | client/src/lib/demo.ts SCRIPTS.compare.note | Genie trace note |
| Ontology size | 10 entities, 12 relationships | client/src/lib/demo.ts ENTITIES | Genie trace |
