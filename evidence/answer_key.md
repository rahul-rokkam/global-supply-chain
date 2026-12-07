# Answer key

Generated 2026-12-07 23:36 UTC by tools/answer_key.py from `rahul_rokkam.halcyon_scm` in the live workspace.

Every number the demo states, recomputed from Unity Catalog. Later stages must reproduce the FIXED ones exactly (`--check` fails otherwise); the others may drift. The SQL for each is in tools/answer_key.py.

| Key | Claim in the demo | Where stated | Value | Fixed |
|---|---|---|---|---|
| `lot1_due` | Lot 1 due 29 Jan 2027 | DEMO_SCRIPT.md | 2027-01-29 |  |
| `margin_baseline` | 23 days of margin today | DEMO_SCRIPT.md, demo.ts note | 23 |  |
| `delay_days` | Corvane six weeks late (42 days) | DEMO_SCRIPT.md, inbox card | 42 |  |
| `revised_ship_date` | Revised ship date | inbox card | 2027-01-25 |  |
| `days_late_revised` | Miss Lot 1 by 19 days | DEMO_SCRIPT.md, Genie answer | 19 |  |
| `days_late_expedite` | Expediting Corvane still misses | DEMO_SCRIPT.md | 15 |  |
| `days_late_new_order` | New Brightwater order is far too late | Supplier analysis | 218 |  |
| `margin_after_transfer` | Back on track with 32 days of margin | DEMO_SCRIPT.md | 32 |  |
| `critical_path_wos` | Work orders on the critical path | Genie trace ('Critical path to Lot 1', 7 rows) | 6 |  |
| `keyword_hits` | Search 'Corvane IMU-T7' finds zero | DEMO_SCRIPT.md, Inventory page | 0 |  |
| `programs` | Searched across 6 programs | DEMO_SCRIPT.md, demo.ts routing | 6 |  |
| `top_equivalent` | Top equivalent is NU-30B at TALON-SR | DEMO_SCRIPT.md, Genie answer | NU-30B / TALON-SR |  |
| `spec_similarity_pct` | 97% match | ActionCards.tsx (hard-coded), DEMO_SCRIPT.md | 97 |  |
| `match_score` | Overall match score (not shown; 97% comes from spec similarity) | part_equivalence | 0.979 |  |
| `specs_compared` | Compared twelve specs | DEMO_SCRIPT.md, spec drawer | 12 |  |
| `donor_qty` | Eight of them in bonded stores | DEMO_SCRIPT.md | 8 |  |
| `donor_need_date` | Not needed until next August | DEMO_SCRIPT.md | 2027-08-16 |  |
| `corvane_otd_prior_12m` | Corvane OTD 'high 80s' last year | DEMO_SCRIPT.md | 88 |  |
| `corvane_otd_12m` | Corvane OTD fell to 53% this year | DEMO_SCRIPT.md, Supplier analysis | 53 |  |
| `brightwater_otd_12m` | Brightwater OTD last 12 months | Supplier analysis | 100 |  |
| `corvane_escapes_24m` | Seven quality escapes | DEMO_SCRIPT.md, Supplier analysis | 7 |  |
| `brightwater_escapes_24m` | Brightwater quality escapes | Supplier analysis | 1 |  |
| `corvane_stress_class` | Meridian rates Corvane financially stressed | DEMO_SCRIPT.md | 4 (Deteriorating) |  |
| `brightwater_stress_class` | Brightwater financial stress | Supplier analysis | 1 (Stable) |  |
| `corvane_open_orders` | Lot 2/3 IMU orders to move | Supplier analysis | 2 |  |
| `kpi_active_suppliers` | KPI: active suppliers | kpis.sql | 412 |  |
| `kpi_single_source_long_lead_pct` | KPI: single-source long-lead parts % | kpis.sql | 62 |  |
| `kpi_open_po_lines` | KPI: open PO lines | kpis.sql | 3156 |  |
| `kpi_parts` | KPI: parts | kpis.sql | 2416 |  |
| `kpi_po_lines` | KPI: PO lines | kpis.sql | 16547 |  |

## Stated in the demo but not in the data

| Claim | Value | Hard-coded in | Shown in |
|---|---|---|---|
| Days to source selection | 46 | client/src/lib/demo.ts AWARD_DATE - DEMO_TODAY | DEMO_SCRIPT.md: 'In 46 days' |
| Corvane OTD drop | 35 points | client/src/lib/demo.ts SCRIPTS.compare.note | Genie trace note |
| Ontology size | 10 entities, 12 relationships | client/src/lib/demo.ts ENTITIES | Genie trace |
