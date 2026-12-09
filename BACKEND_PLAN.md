## 1. Mock inventory

Line numbers refer to the files as they are on `dev` at the time of this analysis. "Replaced in" uses the bucket labels from BACKEND_CONTEXT and the B-plan.

### 1a. Client lib (`app/halcyon-mission-control/client/src/lib/`)

| Item | File:line | What it pretends to be | Replaced in |
|---|---|---|---|
| PERSONA (name, initials, email, groups, program) | governance.ts:5-12 | The signed-in user and their UC group memberships | B08 governance |
| POLICIES text (row filter program_boundary, column mask, ITAR ABAC tag) | governance.ts:14-44 | Live UC policies. No ROW FILTER, COLUMN MASK or tag DDL exists anywhere in the repo | B08 governance |
| MASKED_COLUMNS set | governance.ts:46 | Which columns UC masks (unit_cost_usd, allocated_wo, need_date, unit_cost, unit_price_usd) | B08 governance |
| isMasked() client-side mask decision | governance.ts:49-52 | Column mask. Compares owning program to persona in the browser; the raw value still arrives in the query payload | B08 governance |
| GLOSSARY definitions and mapsTo | knowledge.ts:12-25 | UC business glossary terms. Definitions are hand-written (e.g. "due 29 Jan 2027"); terms are matched by regex | B07 semantic layer/ontology |
| METRIC_VIEWS: mv_milestone_readiness | knowledge.ts:27-35 | A certified UC metric view. It does not exist in the repo | B07 semantic layer/ontology |
| METRIC_VIEWS: mv_inventory_availability | knowledge.ts:36-43 | A certified UC metric view. It does not exist in the repo | B07 semantic layer/ontology |
| METRIC_VIEWS: mv_supplier_performance measures | knowledge.ts:44-52 | Measures otd_pct, avg_days_late, escapes_24m. The real view (sql/02_semantics.sql:66-99) names them on_time_delivery_pct, avg_days_late and has no escapes measure | B07 semantic layer/ontology |
| TABLES comments, owners, tags ("certified", "source: SAP", "export_control = ITAR", "row filter: program_boundary") | knowledge.ts:55-70 | UC table comments, owners and tags. Typed in by hand, not read from information_schema or UC tags | B07 semantic layer/ontology |
| DEFAULT_TABLES fallback per intent | knowledge.ts:72-77 | Tables Genie "used" when it ran no SQL | B07 semantic layer/ontology |
| knowledgeFor() term and view selection | knowledge.ts:82-92 | Terms and metric views chosen by regex and intent. Table list is real (parsed from Genie SQL) only when Genie ran SQL | B07 semantic layer/ontology |
| SCHEMA constant | knowledge.ts:10 | Hard-coded schema string `rahul_rokkam.halcyon_scm` (needs v2 at cutover) | B10 app wiring |
| sessionSince / actionsUrl | session.ts:3-20 | Per-page-load session window using DB clock. Real behaviour, not a mock | keep (presentation) |
| scenario state (default 'baseline') | store.tsx:34 | Scenario is client state set by UI events, not derived from milestone_impact | B10 app wiring |
| scenario set to 'recovered' on transfer | Drawers.tsx:55 | Recovery state hard-wired to a successful write | B10 app wiring |
| scenario set to 'delayed' on Genie impact | GeniePanel.tsx:341-343 | Scenario flips when a regex matches the Genie answer | B04 schedule impact engine |
| transfer / sourcing records held in memory | store.tsx:35-36 | Session state from API responses only | keep (presentation) |
| detectIntent() regex router | demo.ts:4-12 | Picks the scripted narration for a question | keep (presentation) |
| NODES and EDGES ontology graph (labels, edge keys) | demo.ts:14-41 | The ontology. Hand-drawn, not from information_schema or PK/FK | B07 semantic layer/ontology |
| NODES x/y coordinates | demo.ts:14-24 | Layout of the graph | keep (presentation) |
| ENTITIES string "10 entities · 12 relationships" | demo.ts:60 | Ontology size. ontology_entities has 9 rows (generate.py:571-580); NODES has 10 (adds Meridian Risk); 12 relationships is correct (generate.py:582-589) | B07 semantic layer/ontology |
| Scripted ontology path per intent | demo.ts:66, 80, 94, 108 | Which nodes light up | B07 semantic layer/ontology |
| Resolved-entity string | demo.ts:68, 82, 96 | "Corvane · IMU-T7 · PO 4501-22817 · Lot 1 milestone", "NSN 6605-01-734-2218 · drawing 7731-IMU-04", "Corvane Navigation · Brightwater Inertial" | B07 semantic layer/ontology |
| Planned sub-query titles and planned row counts | demo.ts:70-72, 84-86, 98-101 | Row counts shown before the result exists (1, 7, 4, 48, 2, 2) | B07 semantic layer/ontology |
| Narration number "23 days of float" and "6-week slip" | demo.ts:74 | Schedule margin in words | B04 schedule impact engine |
| Narration "fell 35 points this year" | demo.ts:102 | OTD delta in words, not computed | B07 semantic layer/ontology |
| Narration "NAV UNIT" keyword-miss note | demo.ts:88 | Story claim about the match, shown as Genie's note | keep (presentation) |
| SAMPLE_QUESTIONS | demo.ts:117-121 | Pre-filled questions. Must match build_space.py SAMPLES | keep (presentation) |
| DEMO_TODAY 2026-12-03 09:00 | demo.ts:123 | Demo clock. Drives day counts and the Genie instructions. Real date is 2026-12-07 | B10 app wiring |
| AWARD_DATE 2027-01-18 | demo.ts:124 | Source selection date. Not in any table | B04 schedule impact engine |
| LOT1_DUE 2027-01-29 | demo.ts:126 | Milestone due date. Duplicates milestones.due_date (generate.py:323) | B04 schedule impact engine |
| LOT1_PROJECTED baseline / delayed / recovered | demo.ts:128 | Projected completion. Duplicates milestone_impact rows (generate.py:387-400) | B04 schedule impact engine |

### 1b. Components (`client/src/components/`)

| Item | File:line | What it pretends to be | Replaced in |
|---|---|---|---|
| OntologyGraph rendering | OntologyGraph.tsx:7-44 | Renders demo.ts NODES/EDGES with a lit-path animation | keep (presentation) |
| GeniePanel badge "Supply chain" and subtitle "Governed by Unity Catalog · via Unity AI Gateway" | GeniePanel.tsx:49-50 | Claim that Genie runs through AI Gateway. DEMO_SCRIPT.md:98 says the gateway is not wired up | B08 governance |
| "Answers as Alex Morgan" bar | GeniePanel.tsx:55 | Identity from PERSONA, not OBO | B08 governance |
| Rehearsal replay (localStorage answer after 5.2 s) | GeniePanel.tsx:101-106; genie.ts:113-128 | Serves a saved Genie answer instead of a live call. Numbers can go stale after data changes | keep (presentation) |
| Trace timing constants T_INTERPRET, T_NODE, T_RESOLVE, T_SUBQ, T_SYNTH | GeniePanel.tsx:80-84 | Animation pacing | keep (presentation) |
| "{n} queries · {n+3} tables" | GeniePanel.tsx:170 | The "+3" is invented. Table count is not counted | B07 semantic layer/ontology |
| Narration routing and notes | GeniePanel.tsx:178-202 | Shown from demo.ts scripts | keep (presentation) |
| PROGRAM_COLS list and client-side mask | GeniePanel.tsx:293, 307-308 | Masks Genie result cells in the browser, title "Column mask: cross-program commercials" | B08 governance |
| fmt(): scientific notation shown as "$xM" | GeniePanel.tsx:319-325 | Client-side currency guess on Genie output | keep (presentation) |
| Impact detection by regex on scenario text (/revised\|\+6/) and "+N days" card | GeniePanel.tsx:333-355 | Hero number taken from a Genie row matched by label text | B04 schedule impact engine |
| "Expediting Corvane still misses." | GeniePanel.tsx:352 | Story claim shown with the impact card | keep (presentation) |
| MatchCard "97% match · approved alternate" | ActionCards.tsx:21 | Match score. The 97 is spec_similarity (generate.py:498). Computed match_score is 0.979 (generate.py:506), which displays as 98% | B06 equivalence matching |
| MatchCard "NU-30B · TALON-SR" and "In stock in Tucson · not needed until Aug 2027" | ActionCards.tsx:22-23 | Candidate identity and location, typed in | B07 semantic layer/ontology |
| MatchCard hero "8" | ActionCards.tsx:25 | Quantity typed in. Should be qty_on_hand from inventory_index | B07 semantic layer/ontology |
| MatchCard SIGNALS chips (NSN, Drawing, Specs, Qualification, Engineering approval), all shown as passed | ActionCards.tsx:8, 28 | Evidence signals drawn as ✓ regardless of evidence rows | B06 equivalence matching |
| MatchCard masked unit cost and need date | ActionCards.tsx:14-16, 31-32 | Mask computed in browser from donor_inventory | B08 governance |
| CompareCard metric labels, regex column matching, "On-time, last 12 mo" label | ActionCards.tsx:53-58, 70-78 | Scorecard built from Genie column names by regex | B07 semantic layer/ontology |
| CompareCard footer "Meridian data via Open Sharing" | ActionCards.tsx:84 | Simulated share label | B09 simulated Open Sharing |
| TransferAction approver fallback "Dana Whitfield" | Drawers.tsx:40 | Approver name typed in | B10 app wiring |
| TransferAction qty = 8 | Drawers.tsx:41 | Quantity typed in | B10 app wiring |
| TransferAction justification text ("+42 days", "Q3 2027", "replenishment PO raised to Brightwater") | Drawers.tsx:42 | Narrative. The replenishment PO is never created (replenish_po is never written, actions.ts:26) | B10 app wiring |
| TransferAction POST body (partNumber TSR-NAV-3021, supplierPart, needBy 2026-12-07, chargeNumber VGP-L1-4410-07) | Drawers.tsx:50 | Transfer data typed in, not from the match | B10 app wiring |
| TransferAction receipt text ("Waiting for TALON-SR approval", "Lot 1 Back on track") | Drawers.tsx:66-67 | Status text typed in. No approval path exists | B10 app wiring |
| SourcingAction rationale ("OTD fell from 88% to 53%", "7 quality escapes", "stress class 4", Brightwater "98% OTD, 1 escape, class 1, 4 HDS programs") | Drawers.tsx:81 | Numbers typed in. Conflicts with other values in the app (see section 1f) | B07 semantic layer/ontology |
| SourcingAction evidence object (otd_24m 69.7/97.8, escapes 7/1, stress 4/1), supplier IDs, reviewer Priya Natarajan, reviewDue 2026-12-10 | Drawers.tsx:89 | Evidence sent as literal numbers from the client, stored as JSON | B06 equivalence matching |
| SourcingAction summary "IMU-T7 (Lot 2 onward)", "Corvane → Brightwater" | Drawers.tsx:109 | Scope text typed in | B10 app wiring |
| KEY_SPECS list (6 of 12 attributes) | Drawers.tsx:118 | Which spec rows to show | B05 document/email AI |
| Datasheet viewer path "docs/Brightwater_NU-30B_Datasheet.pdf" | Drawers.tsx:124 | Volume path typed in | B05 document/email AI |
| "Parsed from PDF" eyebrow | Drawers.tsx:133 | Claim. Values come from part_spec_extract, which was hand-written (generate.py:478-494) | B05 document/email AI |
| "11 of 12 specs match exactly" | Drawers.tsx:151 | Count typed in | B05 document/email AI |
| Notice viewer "Read by AI · ai_extract" eyebrow and path | Drawers.tsx:159, 165, 182 | Claim. x_* fields were authored (generate.py:406-425) | B05 document/email AI |
| Notice "Confidence N%" and source path "/Volumes/rahul_rokkam/halcyon_scm/raw/..." | Drawers.tsx:194 | Confidence from authored x_confidence; path typed in | B05 document/email AI |
| Notice hero selected by priority === 'Critical' | Drawers.tsx:164; MissionControl.tsx:83 | Selects the authored critical email | B05 document/email AI |
| Timeline START/END (2026-12-01 to 2027-03-01) | MissionControl.tsx:10-11 | Chart range | keep (presentation) |
| BRIEF titles and ledes ("Corvane slipped 6 weeks. Lot 1 now misses by 19 days.", "8 approved-alternate IMUs transferred") | MissionControl.tsx:14-27 | Narrative numbers typed in | B04 schedule impact engine |
| Countdown "46 days to source selection" and "57 days to Lot 1 milestone" | MissionControl.tsx:39-41 | Computed from DEMO_TODAY, not the real clock | B10 app wiring |
| Tracker: late = PROJ minus DUE, "+19 days late" / "23 days margin" | MissionControl.tsx:58-69 | Schedule math done in the browser from constants | B04 schedule impact engine |
| Tracker label "Due 29 Jan" | MissionControl.tsx:74 | Milestone date typed in | B04 schedule impact engine |
| Inbox hero text: "IMU-T7 ship date moves 6 weeks", "14 Dec → 25 Jan", "Expedite not possible", "Source single" | MissionControl.tsx:93-97 | Only the existence of the Critical row is data-driven; the text is typed in | B05 document/email AI |
| ThreadStrip "One digital thread · Unity Catalog" and product names | MissionControl.tsx:115-118 | Source system list (hand-written, generate.py:562-570) | B07 semantic layer/ontology |
| Inventory table column list and masked column list | InventoryPage.tsx:44, 50 | Which columns are masked, typed in | B08 governance |
| SupplierAnalysis IDs CORVANE 'SUP-0117' and BRIGHTWATER 'SUP-0042' | SupplierAnalysisPage.tsx:6-7 | Candidate and current supplier typed in | B10 app wiring |
| SupplierAnalysis "better" side always 'b' and "Recommended: Brightwater" badge | SupplierAnalysisPage.tsx:16-22, 32 | Recommendation typed in | B06 equivalence matching |
| SupplierAnalysis "IMU lead time" | SupplierAnalysisPage.tsx:19 | Lead time from a CASE in supplier_compare.sql:14 (40 / 36) | B07 semantic layer/ontology |
| SupplierAnalysis footnote "Internal ERP + QMS history · financials from Meridian Risk via Open Sharing" | SupplierAnalysisPage.tsx:50 | Source claim | B09 simulated Open Sharing |
| Total "$X.XM" summed in browser | SupplierAnalysisPage.tsx:105, 134 | Aggregate computed client-side from value_musd | B07 semantic layer/ontology |
| Move payload fields (fromSupplier, toSupplier, toPart, reviewer, reviewDue) and rationale ("53% (12 mo)", "Brightwater 100% on time") | SupplierAnalysisPage.tsx:112-118 | Typed in; numbers conflict with other values | B10 app wiring |
| Title "Move Lot 2 and Lot 3 to Brightwater NU-30B" | SupplierAnalysisPage.tsx:131 | Typed in; Lot labels parsed from status by regex (line 144) | B10 app wiring |
| TrendCard quarter labels and series colours | SupplierAnalysisPage.tsx:60-97 | Renders query rows | keep (presentation) |
| RECIPIENT org / dept / contact ("Missile Defense Agency · Program Office", "Department of War", "Col. R. Hayes") | SharePage.tsx:11-15 | Simulated recipient. Uses real agency names (see section 1f) | B09 simulated Open Sharing |
| SHARE_NAME "halcyon_lot1_delivery_progress" | SharePage.tsx:16, 110 | Share name shown. No UC share is created | B09 simulated Open Sharing |
| ITEMS (labels, detail text, object names incl. "metric view mv_supplier_performance") | SharePage.tsx:19-24 | Simulated share contents | B09 simulated Open Sharing |
| NEVER list ("Column mask", "Row filter program_boundary") | SharePage.tsx:25-28 | Claims policies that are not enforced | B08 governance |
| Share late / status text ("At risk · +19 days") | SharePage.tsx:54-55 | Computed from LOT1 constants | B04 schedule impact engine |
| Recovery text "Transfer … of 8 approved-alternate IMUs" | SharePage.tsx:57-58 | Typed in | B10 app wiring |
| Supplier preview "Corvane 53% on time · Brightwater 100%" | SharePage.tsx:63 | Typed in | B07 semantic layer/ontology |
| "every read is logged in Unity Catalog" | SharePage.tsx:117 | Claim. No audit or share exists | B09 simulated Open Sharing |
| "Read-only, through Open Sharing. You can revoke it any time." | SharePage.tsx:182 | Claim. Revoke only flips a Lakebase flag (actions.ts:273-289) | B09 simulated Open Sharing |
| Share expiry from browser clock (Date.now) | SharePage.tsx:66, 172 | Expiry computed client-side | B09 simulated Open Sharing |
| Recipient and "Missile Defense Agency" header line | App.tsx:58 | Real agency name in the header. Story rule says names are invented (see section 1f) | keep (presentation) |
| Program switcher VANGUARD-GPI | App.tsx:57 | Program from PERSONA | B08 governance |
| Governance lens card "Unity Catalog policies in effect for you" and footer "governed and logged by Unity AI Gateway" | App.tsx:70-80 | Claims that are not implemented | B08 governance |
| Shift+Alt+X calls /api/actions/reset | App.tsx:27 | Demo reset. Deletes all Lakebase rows including the audit log, with no auth | B10 app wiring |
| ActionsPage optimistic row and synthetic log line (detail '') | ActionsPage.tsx:35-46 | UI shows the row before the confirmed read | keep (presentation) |
| ActionsPage section label "Open Sharing · program office" | ActionsPage.tsx:63 | Simulated label | B09 simulated Open Sharing |

### 1c. Server (`app/halcyon-mission-control/server/`)

| Item | File:line | What it pretends to be | Replaced in |
|---|---|---|---|
| Lakebase DDL with pending_* status defaults and no transition code | routes/actions.ts:10-78 | Approval workflow. No route changes status, so human review never completes (decision_at and decision_notes are never written) | B10 app wiring |
| actor() fallback 'alex.morgan@halcyon-defense.example' | routes/actions.ts:129-131 | Signed-in user when header is missing | B08 governance |
| stamp() IDs "ITO/SCR/OSH-261203-NNNN" | routes/actions.ts:133-136 | IDs carry the demo date, random 4-digit suffix | B10 app wiring |
| POST /transfer: approver, quantity, from/to program, charge number, justification accepted from client, no UC check | routes/actions.ts:176-196 | Transfer PO. Nothing is validated against UC or created in ERP | B10 app wiring |
| POST /sourcing: evidence JSON accepted from client | routes/actions.ts:198-218 | Evidence stored as typed in by the client | B06 equivalence matching |
| POST /move-orders: PO rows accepted from client payload | routes/actions.ts:221-248 | Order moves built from corvane_open_orders in the browser; nothing reaches SAP | B10 app wiring |
| POST /share: grant row only, recipient free text | routes/actions.ts:251-271 | Open Sharing grant. No share object is created | B09 simulated Open Sharing |
| POST /share/:id/revoke: status flag only | routes/actions.ts:273-289 | Revoke. No UC revoke | B09 simulated Open Sharing |
| POST /reset: DELETE on all five tables incl. action_log, no auth | routes/actions.ts:291-298 | Demo reset control | B10 app wiring |
| GET /api/actions/now (DB clock) | routes/actions.ts:148-155 | Session start time | keep (presentation) |
| Plugin list (analytics, files, genie, lakebase, server), no OBO | server/server.ts:5 | Queries run as the app service principal | B08 governance |

### 1d. Data generator (`data_gen/`)

| Item | File:line | What it pretends to be | Replaced in |
|---|---|---|---|
| config constants: TODAY 2026-12-03, SEED, hero IDs, DELAY_DAYS 42, NSN, SCD, QTP | config.py:13-28 | Generator parameters. Story anchors | B02 raw exports |
| Programs table (customers, contract values, PM names, sites) | generate.py:32-53 | Invented program master | B02 raw exports |
| Suppliers: 412 random, Corvane and Brightwater names/CAGE/small_business planted | generate.py:87-115 | Supplier master. Hero attributes typed in | B02 raw exports |
| PLANTED parts: lead times, single_source, unit cost, NSN, SCD for hero parts | generate.py:132-155 | PLM part master. Hero values typed in | B02 raw exports |
| long_lead = lead_time_weeks >= 26 | generate.py:163, 180 | Derived flag stored as data | B07 semantic layer/ontology |
| single_source drawn at random (0.605 long-lead / 0.22) | generate.py:181 | PLM approved-source flag. Should come from the approved source list | B02 raw exports |
| Unit cost and NSN drawn at random | generate.py:189-190 | Random ERP / PLM values | B02 raw exports |
| OTD model: Corvane 0.94 before 2025-12-01 then 0.45; Brightwater 0.965; others beta draw | generate.py:197-204, 220-221 | Delivery history. The 88% to 53% story is planted here | B02 raw exports |
| Hero PO 4501-22817 (promise 2026-12-14, revised = +42 days, status text, line text) | generate.py:235-240 | SAP PO line typed in | B02 raw exports |
| Donor PO 4501-19734 (received 2026-07-24, line text cites SCD) | generate.py:241-246 | SAP PO line typed in. Text cites SCD to make the keyword match work | B02 raw exports |
| Removal of Corvane open Lot 1 POs "to keep the story clean" | generate.py:247-248 | Planted data cleanup | B02 raw exports |
| Planned Lot 2 and Lot 3 POs (qty 12/18/24/36, dates, status text) | generate.py:249-261 | SAP open orders typed in | B02 raw exports |
| Corvane quality escapes: 7 hand-written descriptions, count fixed at 7; Brightwater fixed at 1 | generate.py:273-286 | QMS escape history. Counts planted | B02 raw exports |
| Inventory: VANGUARD IMU zero on hand | generate.py:308-309 | Stock typed in | B02 raw exports |
| Inventory: NU-30B 8 units, need 2027-08-16, transferable TRUE; two decoys transferable TRUE | generate.py:310-314 | Stock typed in. transferable is a policy flag set by hand, not derived from need date (the 120-day rule in sql/02_semantics.sql:56) | B08 governance |
| Milestones (names, due dates, factor text) | generate.py:320-330 | P6 export typed in | B02 raw exports |
| Assemblies | generate.py:331-337 | MES/PLM structure typed in | B02 raw exports |
| Work order planned dates built from IMU_PROMISE (+3, +12, +21, +23) and status strings | generate.py:339-362 | Schedule dates computed in the generator, not by a schedule engine | B04 schedule impact engine |
| wo_materials material_status ("Short - PO open", "Kitted", "Allocated") | generate.py:363-372 | Material shortage status typed in | B04 schedule impact engine |
| IMS dependency chain (schedule_dependencies) | generate.py:373-381 | Critical path links typed in | B04 schedule impact engine |
| milestone_impact: CHAIN = 23, five scenarios with fixed dates; expedite = DELAY_DAYS - 4 (line 390, "4 days" claim); new order = TODAY + 36 weeks; transfer = TODAY + 2 days | generate.py:383-401 | Schedule impact rows computed from constants | B04 schedule impact engine |
| supplier_emails: subjects, bodies, received_at, supplier_id (NULL for three), category, priority ("Critical" / "Normal" / "Low") | generate.py:406-444 | Supplier notices written by hand | B05 document/email AI |
| supplier_emails x_* fields (x_original/revised/delay, root cause, expedite text) | generate.py:421-425 | Fields that ai_extract should produce, typed in | B05 document/email AI |
| supplier_emails x_confidence (0.97, 0.93, 0.90, 0.88) | generate.py:425, 431, 437, 443 | Model confidence typed in | B05 document/email AI |
| documents.text: datasheet values, ECN CAGE and P/N, FAIR result, inspector name, receiving record text | generate.py:446-476 | Parsed text of documents, authored instead of extracted (only the datasheet has a PDF) | B05 document/email AI |
| Datasheet text values (for DOC-DS-NU30B) | generate.py:451-453 | Should be parsed from assets/Brightwater_NU-30B_Datasheet.pdf. Not checked against the PDF in this pass | B05 document/email AI |
| part_spec_extract: hand-written spec values for four parts; extracted_by claims ai_parse_document + ai_extract; the IMU-T7 source doc is "DOC-PO-22817 / Corvane CNV-T7 datasheet", which is not in documents | generate.py:478-494 | Spec extraction, precomputed | B05 document/email AI |
| part_equivalence candidates: spec_sim, nsn, scd, qtp, ecn, text similarity typed in | generate.py:497-501 | Match features, precomputed | B06 equivalence matching |
| part_equivalence match_score: fixed weighted formula (0.4, 0.15, 0.15, 0.1, 0.1, 0.1) | generate.py:506 | Explainable score, precomputed | B06 equivalence matching |
| part_equivalence_evidence: all six hero signals matched=TRUE with hand-written detail | generate.py:513-523 | Evidence trail, typed in | B06 equivalence matching |
| Decoy evidence rows (detail text) | generate.py:524-527 | Evidence typed in | B06 equivalence matching |
| Meridian hero values: Corvane class 4 / failure 88 / paydex 61 / 240 employees / $58M; Brightwater class 1 / failure 9 / paydex 80 / 1100 employees / $412M | generate.py:537-539 | Third-party risk data typed in | B09 simulated Open Sharing |
| Meridian other suppliers random; as_of_date 2026-11-30 | generate.py:541-552 | Third-party data generated | B09 simulated Open Sharing |
| source_systems: products, feeds, cadences ("15 min CDC", "Open Sharing (daily)") | generate.py:562-570 | Digital thread metadata typed in | B07 semantic layer/ontology |
| ontology_entities (9) and ontology_relationships (12) | generate.py:571-589 | Ontology typed in, not from PK/FK | B07 semantic layer/ontology |
| Table comments (e.g. "Cross-program fields are governed by program-boundary policy") | generate.py:592-615 | Table descriptions typed in | B07 semantic layer/ontology |

### 1e. Loader and semantics (`data_gen/load.py`, `sql/`)

| Item | File:line | What it pretends to be | Replaced in |
|---|---|---|---|
| Upload of generated parquet to volume stage and PDFs to docs/ | load.py:37-44 | Raw landing zone filled from local generator output. Stage should come from real source extracts | B02 raw exports |
| CREATE OR REPLACE TABLE ... AS SELECT from parquet | load.py:47-49 | Table load. Each run drops PK/FK constraints, column comments, tags and any ABAC policy set by sql/02_semantics.sql. Load order and re-run are not safe | B03 Lakeflow pipeline |
| PK and FK constraints (ontology backbone) | sql/02_semantics.sql:5-46 | Hand-declared keys. Should be informational PK/FK on pipeline materialized views | B07 semantic layer/ontology |
| Column comments carrying business rules (OTD definition; 120-day transfer rule at line 56; stress class at line 59; narrative at line 51 "Often cites SCD numbers and qualification procedures not present in the part master") | sql/02_semantics.sql:49-63 | Genie-visible definitions. The narrative text is story wording in schema metadata | B07 semantic layer/ontology |
| mv_supplier_performance metric view | sql/02_semantics.sql:66-99 | Real CREATE VIEW WITH METRICS (not a plain view). Measures: received_lines, on_time_delivery_pct, avg_days_late, spend_usd, programs_supported. No escapes or 12-month measures | B07 semantic layer/ontology |

### 1f. App queries, Genie build, metric view files

| Item | File:line | What it pretends to be | Replaced in |
|---|---|---|---|
| corvane_open_orders hard-coded IDs ('SUP-0117', 'VANGUARD-GPI', '4501-22817', 'VGP-IMU-T7') | config/queries/corvane_open_orders.sql:5 | Which open orders to move. Business logic typed in | B10 app wiring |
| donor_inventory hard-coded part 'PRT-TSR-0030' | config/queries/donor_inventory.sql:5 | Donor part typed in (should come from the equivalence result) | B06 equivalence matching |
| donor_inventory returns unit_cost_usd, need_date unmasked | config/queries/donor_inventory.sql:2-3 | Masking claimed in the comment, done in the browser (ActionCards.tsx:14-16) | B08 governance |
| equivalence_evidence hard-coded 'PRT-VGP-0007' and 'PRT-TSR-0030' | config/queries/equivalence_evidence.sql:5 | Typed in. Not called by the client | B06 equivalence matching |
| inbox returns all supplier_emails incl. body and ai_extract fields | config/queries/inbox.sql:1-5 | Fields labelled ai_extract, authored upstream | B05 document/email AI |
| inventory_search: qty_on_hand > 0, no program_boundary row filter, all programs returned to the browser | config/queries/inventory_search.sql:8 | Cross-program search with no UC row filter | B08 governance |
| inventory_search keyword token match | config/queries/inventory_search.sql:9 | Keyword search (this is the story's "keyword search missed it" behaviour) | keep (presentation) |
| kpis (six counts) | config/queries/kpis.sql:1-8 | Not called by any client component (dead query) | B07 semantic layer/ontology |
| lot1_schedule hard-coded 'VANGUARD-GPI' | config/queries/lot1_schedule.sql:3 | Not called by any client component | B04 schedule impact engine |
| milestone hard-coded 'MS-VGP-L1' | config/queries/milestone.sql:6 | Not called by any client component. The UI uses LOT1 constants instead, so this query is the real source to wire up | B04 schedule impact engine |
| source_systems (reads hand-written table) | config/queries/source_systems.sql:2 | Digital thread metadata | B07 semantic layer/ontology |
| spec_compare hard-coded parts; exact match by string equality | config/queries/spec_compare.sql:2-4 | Spec comparison on hand-written spec text | B05 document/email AI |
| supplier_compare: hard-coded 12-month and 24-month windows (DATE'2025-12-03', DATE'2024-12-03') | config/queries/supplier_compare.sql:4-5, 7, 11 | Relative windows fixed to the demo date | B07 semantic layer/ontology |
| supplier_compare: hard-coded IDs 'SUP-0117' and 'SUP-0042' | config/queries/supplier_compare.sql:8, 11 | Candidate and current supplier typed in | B10 app wiring |
| supplier_compare lead time CASE 40 / 36 | config/queries/supplier_compare.sql:14 | Lead time typed in. parts_master.lead_time_weeks is never read | B07 semantic layer/ontology |
| supplier_otd_trend hard-coded IDs and DATE'2025-01-01' | config/queries/supplier_otd_trend.sql:5 | Window and IDs typed in | B07 semantic layer/ontology |
| Genie instruction "Today is 2026-12-03" | genie/build_space.py:57 | Demo date typed into the Genie instructions | B07 semantic layer/ontology |
| Genie instructions with IMU-T7 IDs, PO 4501-22817 and SUP-0117 | genie/build_space.py:58 | Glossary typed into instructions | B07 semantic layer/ontology |
| Genie instruction with milestone due date 2027-01-29 | genie/build_space.py:59 | Due date typed in | B04 schedule impact engine |
| Genie instruction with OTD windows 2024-12-03 and 2025-12-03 | genie/build_space.py:60 | Metric definitions typed in | B07 semantic layer/ontology |
| Genie instructions with join recipes and the ontology in prose | genie/build_space.py:61-63 | Ontology described in prose | B07 semantic layer/ontology |
| Genie instruction "Meridian data arrives via Open Sharing from Databricks Marketplace" | genie/build_space.py:62 | Simulated share claim | B09 simulated Open Sharing |
| Genie EXAMPLE SQL with literal IDs, dates and scenario strings including "(+6 weeks)" | genie/build_space.py:69-101 | Hand-written examples baked into the space | B07 semantic layer/ontology |
| column_configs and synonyms | genie/build_space.py:33-54 | Glossary typed in as Genie synonyms | B07 semantic layer/ontology |
| metric_views list (mv_supplier_performance only) | genie/build_space.py:121 | Only the real metric view is attached | B07 semantic layer/ontology |
| SAMPLES questions | genie/build_space.py:103-108 | Pre-filled questions | keep (presentation) |
| config/metric-views/definitions.json: empty metricViews map | config/metric-views/definitions.json:1-4 | Not real. Registers no metric views | B10 app wiring |
| config/metric-views/metadata.generated.json: empty metricViews map | config/metric-views/metadata.generated.json:1-4 | Not real. Generated file is empty | B10 app wiring |
| App bundle variables: warehouse <warehouse-id>, Volume raw, Genie space ID, Lakebase branch | app/halcyon-mission-control/databricks.yml:62-69 | Target values typed in | B10 app wiring |
| user_api_scopes (dashboards.genie, files.files); no sql scope; query files are .sql (service principal), not .obo.sql | app/halcyon-mission-control/databricks.yml:30-33; config/queries/*.sql | Queries run as the app SP, so no per-user governance | B08 governance |

### 1g. Bucket counts

Counts are the number of rows in each table above (sections 1a to 1f).

| Replaced in | Rows |
|---|---|
| B02 raw exports | 16 |
| B03 Lakeflow pipeline | 1 |
| B04 schedule impact engine | 17 |
| B05 document/email AI | 16 |
| B06 equivalence matching | 11 |
| B07 semantic layer/ontology | 41 |
| B08 governance | 18 |
| B09 simulated Open Sharing | 14 |
| B10 app wiring | 26 |
| keep (presentation) | 19 |

### 1h. Mismatches found while reading (for the answer key)

- 97% match on the NU-30B card (ActionCards.tsx:21) is the spec_similarity (generate.py:498). The computed match_score is 0.979 (generate.py:506), which is 98%.
- Brightwater on-time delivery is quoted four ways: 98% (Drawers.tsx:81, DEMO_SCRIPT.md:74), 100% (SupplierAnalysisPage.tsx:116, SharePage.tsx:63), 97.8 (Drawers.tsx:89), and the generator's 0.965 target (generate.py:198).
- Corvane on-time delivery: "88% to 53%" (Drawers.tsx:81), 69.7 over 24 months (Drawers.tsx:89), 53% over 12 months (SupplierAnalysisPage.tsx:116, SharePage.tsx:63), and "high 80s to 53%" (DEMO_SCRIPT.md:74). None of these is computed in the app; they must be checked against supplier_compare output.
- Ontology size: "10 entities" (demo.ts:60) vs 9 rows in ontology_entities (generate.py:571-580).
- Unity AI Gateway: shown as enforced (GeniePanel.tsx:50, App.tsx:80) and said to cover every conversation (DEMO_SCRIPT.md:82), but DEMO_SCRIPT.md:98 says it "isn't wired up in this demo".
- Replenishment PO "raised to Brightwater" (Drawers.tsx:42) is never created. replenish_po is never written (routes/actions.ts:26).
- "Every read is logged in Unity Catalog" (SharePage.tsx:117) and "Read-only, through Open Sharing" (SharePage.tsx:182): no share and no UC audit exist.
- Real agency names: "Missile Defense Agency" (App.tsx:58, SharePage.tsx:12), "Department of War" (SharePage.tsx:13). The story rules say all names are invented. DEMO_SCRIPT.md:97 calls GPI "a real MDA program name". This needs a decision.
- DEMO_TODAY is 2026-12-03 (demo.ts:123, config.py:13, genie/build_space.py:57). The current date in this environment is 2026-12-07. Kept as the story anchor; flag for decision.
- Metric view names: knowledge.ts uses mv_milestone_readiness and mv_inventory_availability, which do not exist. The measure names it uses for mv_supplier_performance (otd_pct, escapes_24m) also differ from the real view.
- "Expedite" note in the Corvane email says "about four days" (generate.py:417); the scenario uses DELAY_DAYS - 4 (generate.py:390). Consistent.
- DEMO_SCRIPT.md:20 says "46 days" to award; demo.ts computes 46 from DEMO_TODAY to AWARD_DATE. Consistent.
- DEMO_SCRIPT.md:62 and the Genie answer both say 32 days of margin after recovery (recovered projection 2026-12-28, demo.ts:128). Consistent.
- The "+19 days" late figure matches milestone_impact (42 + 23 days after 2026-12-14, minus 2027-01-29 = 19). It is planted arithmetic (generate.py:384-401), not computed from po_lines or the dependency graph.

## 2. Data contract

Conventions. "Read by" entries are:
- `Q:name` = config/queries/name.sql
- `UI:Component` = client component or page that renders a field from that query
- `G` = genie/build_space.py (column_configs, EXAMPLE SQL, or instructions)
- `MV` = sql/02_semantics.sql metric view mv_supplier_performance
- `none` = read by no consumer

Query-to-UI map: donor_inventory (ActionCards MatchCard, Drawers TransferAction); spec_compare (Drawers DocViewer); inbox (MissionControl Inbox, Drawers NoticeViewer); source_systems (MissionControl ThreadStrip); inventory_search (InventoryPage); supplier_compare (SupplierAnalysisPage); supplier_otd_trend (SupplierAnalysisPage TrendCard); corvane_open_orders (SupplierAnalysisPage MoveOrders). Not called by any client component: kpis, lot1_schedule, milestone, equivalence_evidence.

### programs
| Column | Read by | Notes |
|---|---|---|
| program_id | Q:donor_inventory (join); G column_config | FK target |
| program_name | none | Generator copies program_id into it (generate.py:52-53) |
| customer, contract_type, contract_value_usd, phase, site, description | none | |
| program_manager | Q:donor_inventory → UI:TransferAction (approver fallback) | Name typed in by generator (generate.py:34-44) |

### suppliers
| Column | Read by | Notes |
|---|---|---|
| supplier_id | Q:inventory_search (join); Q:supplier_compare (filter, join); MV (join); UI:SupplierAnalysisPage (via supplier_compare) | |
| supplier_name | Q:inventory_search (search text); Q:supplier_compare (Genie only); MV (dimension); G column_config; UI:CompareCard (Genie column match) | |
| cage_code | G column_config | Hero CAGE codes typed in (generate.py:112-113) |
| duns | Q:supplier_compare (join to meridian tables) | Join key for Meridian data |
| hq_city, hq_state | Q:supplier_compare (not rendered) | |
| status | Q:kpis (filter, unused) | |
| commodity_focus, country, small_business, as9100_certified, itar_registered | none | |

### parts_master
| Column | Read by | Notes |
|---|---|---|
| part_id | Q:corvane_open_orders (join) | |
| part_number | Q:corvane_open_orders (filter and output → UI:MoveOrders); G column_config | |
| nomenclature | Q:corvane_open_orders (output, not rendered); G (Genie reads) | |
| supplier_part_number | Q:inventory_search (output and search text → UI:InventoryPage) | |
| nsn | G column_config | Hero NSN typed in |
| single_source | Q:kpis (unused) | Random for non-hero parts (generate.py:181) |
| long_lead | Q:kpis (unused) | Derived: lead_time_weeks >= 26 (generate.py:163) |
| lead_time_weeks | none | Supplier lead time in query is hard-coded instead (supplier_compare.sql:14) |
| primary_supplier_id, commodity, program_id, scd_number, unit_cost_usd, export_control | none | scd_number and export_control are documented in semantic comments only |

### po_lines
| Column | Read by | Notes |
|---|---|---|
| po_number | Q:corvane_open_orders → UI:MoveOrders (PO column); G column_config | |
| po_line_id | none | PK |
| po_line | none | |
| program_id | Q:corvane_open_orders (filter); Q:supplier_compare (COUNT DISTINCT → hds_programs); MV (dimension); G (Genie) | |
| part_id | Q:corvane_open_orders (join) | |
| supplier_id | Q:corvane_open_orders (filter); Q:supplier_compare; Q:supplier_otd_trend; MV (dimension); G examples | |
| quantity | Q:corvane_open_orders (output → UI:MoveOrders Qty and total); Q:supplier_compare (spend); MV (spend_usd) | |
| unit_price_usd | Q:corvane_open_orders (value_musd); Q:supplier_compare (spend); MV | |
| order_date | Q:supplier_compare (24-month spend window) | |
| promise_date | Q:corvane_open_orders (output → UI:MoveOrders Due; ORDER BY) | |
| revised_promise_date | none in app; G instructions (Genie cites it) | Populated only on the hero line (generate.py:238) |
| receipt_date | Q:supplier_compare; Q:supplier_otd_trend; Q:kpis (unused); Q:corvane_open_orders (IS NULL filter); MV (dimension); G examples | NULL means open line |
| days_late | Q:supplier_compare (12-month average); MV (avg_days_late) | 0 for early or on-time receipts |
| on_time | Q:supplier_compare; Q:supplier_otd_trend; MV (filter and measure); G instructions | NULL for open lines. Derived as slip <= 0 (generate.py:231) |
| status | Q:corvane_open_orders (output); UI:MoveOrders parses "Lot N" from it by regex (SupplierAnalysisPage.tsx:144); G column_config | Free text, e.g. "Open - Lot 2, not yet in production" (generate.py:260) |
| line_text | none in app; semantic comment (sql/02_semantics.sql:51) | Free text that cites SCD and QTP (planted, generate.py:240, 246) |

### quality_escapes
| Column | Read by | Notes |
|---|---|---|
| escape_id | none | Query uses COUNT(*) only |
| supplier_id | Q:supplier_compare (escapes_24m); G example 2 | |
| detected_date | Q:supplier_compare (24-month filter); G example 2 | |
| severity | G column_config | |
| part_id, program_id, description, disposition | none | Corvane descriptions are hand-written (generate.py:282-284) |

### inventory_index
| Column | Read by | Notes |
|---|---|---|
| inventory_id | Q:donor_inventory; Q:inventory_search → UI:InventoryPage (row key) | |
| program_id | Q:donor_inventory; Q:inventory_search → UI:InventoryPage (Program column and masking owner); G column_config | |
| site | Q:donor_inventory; Q:inventory_search → UI:InventoryPage (Site column) | MatchCard "Tucson" text is typed in, not read |
| part_id | Q:donor_inventory (filter); Q:inventory_search (join); G example 2 (join) | |
| part_number | Q:donor_inventory; Q:inventory_search → UI:InventoryPage | |
| nomenclature | Q:donor_inventory; Q:inventory_search → UI:InventoryPage | |
| supplier_id | Q:inventory_search (join to suppliers) | |
| qty_on_hand | Q:donor_inventory (not rendered); Q:inventory_search (filter, UI:InventoryPage "On hand"); G column_config and example 2 | MatchCard hero "8" is typed in (ActionCards.tsx:25) |
| qty_allocated | Q:donor_inventory; Q:inventory_search (both not rendered) | |
| unit_cost_usd | Q:donor_inventory → UI:MatchCard (masked); Q:inventory_search → UI:InventoryPage (masked) | Masked in browser only (B08) |
| allocated_wo | Q:donor_inventory (not rendered); Q:inventory_search → UI:InventoryPage (masked) | |
| need_date | Q:donor_inventory → UI:MatchCard (masked); Q:inventory_search → UI:InventoryPage (masked) | CAST to STRING in query. Hero value set by hand (generate.py:312) |
| storage_location | Q:donor_inventory (not rendered) | |
| transferable | Q:donor_inventory; Q:inventory_search (not rendered); G example 2 | Documented as "not needed within 120 days" (sql/02_semantics.sql:56). Set by hand (generate.py:312, 314), not derived |

### milestones
| Column | Read by | Notes |
|---|---|---|
| milestone_id | Q:milestone (join and filter) | |
| milestone_name | Q:milestone; G column_config | |
| due_date | Q:milestone (CAST to STRING) | UI uses constant LOT1_DUE instead (demo.ts:126) |
| source_selection_factor | Q:milestone | |
| program_id, description | none | |

### milestone_impact
| Column | Read by | Notes |
|---|---|---|
| milestone_id | Q:milestone (join); G example 1 | |
| scenario | Q:milestone; G column_config and example 1 (literal names); UI:GeniePanel Answer (regex on Genie row text) | Scenario names are literal strings used as keys in the app and in Genie examples |
| imu_receipt_date | Q:milestone; G instructions | |
| projected_lot1_completion | Q:milestone (as projected_completion); G | UI uses constant LOT1_PROJECTED instead (demo.ts:128) |
| milestone_due_date | G example 1 only | |
| days_late | Q:milestone; G; UI:GeniePanel (impact card, matched on "revised" or "+6") | Planted arithmetic (generate.py:384-400) |
| schedule_margin_days | Q:milestone; G | Positive = margin, negative = late (sql/02_semantics.sql:58) |
| meets_milestone | Q:milestone; G | |
| critical_path | G example 1 and instructions | Text string |
| notes | none | |

### work_orders
| Column | Read by | Notes |
|---|---|---|
| wo_id | Q:lot1_schedule (output); G column_config | |
| program_id | Q:lot1_schedule (filter) | |
| wo_type, description, duration_days | Q:lot1_schedule | |
| planned_start, planned_finish | Q:lot1_schedule (CAST to STRING) | Dates derived from IMU_PROMISE in the generator (generate.py:339-358) |
| status | Q:lot1_schedule | "Awaiting material" is typed in (generate.py:343) |
| assembly_id | none | |

Note: Q:lot1_schedule is not called by any client component.

### assemblies
| Column | Read by | Notes |
|---|---|---|
| all columns | none | Not listed in genie/build_space.py. No consumer |

### wo_materials
| Column | Read by | Notes |
|---|---|---|
| all columns | G (table listed, no column_config) | Genie reads all columns. material_status is typed in (generate.py:363-372) |

### schedule_dependencies
| Column | Read by | Notes |
|---|---|---|
| all columns | G (table listed, no column_config) | Chain typed in (generate.py:373-381) |

### supplier_emails
| Column | Read by | Notes |
|---|---|---|
| email_id | Q:inbox (output only) | |
| received_at | Q:inbox (CAST and ORDER BY) | |
| from_name, from_address, subject, body | Q:inbox (output only, not rendered by UI) | Email content authored (generate.py:406-444) |
| supplier_id | none | NULL for three of four emails |
| category | Q:inbox; G column_config | Typed in (generate.py:421, 427, 433, 439) |
| priority | Q:inbox → UI:MissionControl Inbox (selects 'Critical'); UI:NoticeViewer | Typed in |
| x_part_number | Q:inbox → UI:NoticeViewer ("Part") | Authored, not extracted (generate.py:422) |
| x_po_number | Q:inbox → UI:NoticeViewer ("PO") | |
| x_original_date | Q:inbox → UI:NoticeViewer ("Ship date") | CAST to STRING |
| x_revised_date | Q:inbox → UI:NoticeViewer ("Ship date") | Derived in generator from DELAY_DAYS (generate.py:406) |
| x_delay_days | Q:inbox → UI:NoticeViewer ("Delay") | |
| x_root_cause | Q:inbox → UI:NoticeViewer | Authored text |
| x_expedite_possible | Q:inbox → UI:NoticeViewer ("Expedite") | Authored text |
| x_confidence | Q:inbox → UI:NoticeViewer ("Confidence N%") | Hand-set (generate.py:425) |

Note: UI:MissionControl Inbox card does not read any x_* field; its text is typed in (MissionControl.tsx:93-97).

### documents
| Column | Read by | Notes |
|---|---|---|
| doc_id | Q:equivalence_evidence (join). Query not called by UI | |
| doc_type | Q:equivalence_evidence; G column_config | |
| title, source_system, file_path | Q:equivalence_evidence (not rendered) | file_path is NULL for all but the datasheet. DocViewer uses its own hard-coded path (Drawers.tsx:124) |
| text | Q:equivalence_evidence (not rendered); G (Genie reads all columns) | Authored text (generate.py:446-476), not parsed |
| program_id, part_id | none | |

### part_spec_extract
| Column | Read by | Notes |
|---|---|---|
| part_id | Q:spec_compare (filter) | |
| attribute | Q:spec_compare (join key) → UI:DocViewer (KEY_SPECS filter) | |
| value | Q:spec_compare (imu_t7, nu_30b) → UI:DocViewer | Hand-written (generate.py:478-489). Exact match is string equality |
| source_doc | none | |
| extracted_by | none | Claims ai_parse_document + ai_extract (generate.py:492) |

Note: G lists this table with no column_config.

### part_equivalence
| Column | Read by | Notes |
|---|---|---|
| target_part_id | G example 2 (filter) | |
| candidate_part_id | G example 2 (join to inventory_index) | |
| candidate_part_number, candidate_nomenclature, candidate_supplier_part_number, candidate_program_id, candidate_supplier_id | G example 2 | |
| spec_similarity, nsn_match, scd_match, qualification_match, ecn_approved_alternate | G example 2 | spec_similarity 0.97 is the number shown as "97% match" (ActionCards.tsx:21) |
| match_score | G column_config (synonym); G example 2 | Weighted formula, computed as 0.979 for the hero (generate.py:506) |
| match_rank | G example 2 (ORDER BY) | |
| verdict | G example 2 | |
| text_similarity | none | |

No app query reads this table. The UI shows typed-in values.

### part_equivalence_evidence
| Column | Read by | Notes |
|---|---|---|
| target_part_id, candidate_part_id | Q:equivalence_evidence (filter) | Query not called by UI |
| signal, matched, detail, source_doc_id | Q:equivalence_evidence (not rendered) | matched is hand-set (generate.py:513-527) |

Note: G lists this table with no column_config.

### meridian_supplier_financial_risk
| Column | Read by | Notes |
|---|---|---|
| duns | Q:supplier_compare (join) | |
| financial_stress_class | Q:supplier_compare → UI:SupplierAnalysisPage ("Financial stress"); G column_config and example 2 | 1 = lowest, 5 = highest (sql/02_semantics.sql:59). Hero values typed in (generate.py:537-539) |
| risk_trend | Q:supplier_compare → UI:SupplierAnalysisPage; G example 2 | |
| failure_score_percentile | Q:supplier_compare (not rendered); G example 2 | |
| paydex | Q:supplier_compare (not rendered) | |
| legal_name, as_of_date | none | |

### meridian_firmographics
| Column | Read by | Notes |
|---|---|---|
| duns | Q:supplier_compare (join) | |
| employees | Q:supplier_compare → UI:SupplierAnalysisPage ("Employees"); G column_config (synonym) | Hero values typed in (generate.py:537-539) |
| annual_revenue_usd | Q:supplier_compare (as revenue_musd, not rendered); G example 2 | |
| years_in_business | Q:supplier_compare (not rendered) | |
| legal_name, ownership, defense_revenue_pct, hq_state | none | |

### source_systems
| Column | Read by | Notes |
|---|---|---|
| system | Q:source_systems → UI:MissionControl ThreadStrip | |
| product | Q:source_systems → UI:MissionControl ThreadStrip | |
| domain, feeds, cadence | Q:source_systems (not rendered) | Cadence values are typed in (generate.py:562-570) |

### ontology_entities
| Column | Read by | Notes |
|---|---|---|
| entity, table_name, description | none | UI ontology is hard-coded in demo.ts (NODES/EDGES) |

### ontology_relationships
| Column | Read by | Notes |
|---|---|---|
| from_entity, to_entity, join_key | none | Same as above |

### mv_supplier_performance (metric view, sql/02_semantics.sql:66-99)
Source: po_lines. Join: suppliers.

| Column read | Read by | Notes |
|---|---|---|
| po_lines.on_time | MV (filter and on_time_delivery_pct) | |
| po_lines.receipt_date | MV (receipt_month, receipt_quarter dimensions) | |
| po_lines.days_late | MV (avg_days_late) | |
| po_lines.quantity, unit_price_usd | MV (spend_usd) | |
| po_lines.program_id | MV (program_id dimension, programs_supported) | |
| po_lines.supplier_id | MV (supplier_id dimension, join) | |
| suppliers.supplier_id, supplier_name | MV (join, supplier_name dimension) | |

Consumers: G (metric_views list) only. No app query or component reads it. knowledge.ts names different measures (see 1a).

### Other UC reads (not tables)
| Object | Read by | Notes |
|---|---|---|
| Volume raw, path docs/Brightwater_NU-30B_Datasheet.pdf | UI:DocViewer (via /api/files) | Path typed in (Drawers.tsx:124). Pages render it in an iframe |
| Volume raw, path docs/Corvane_Delay_Notice_4501-22817.pdf | UI:NoticeViewer (via /api/files) | Path typed in (Drawers.tsx:159) |
| Genie space (ID in databricks.yml:66) | GeniePanel via genie.ts (/api/genie/default) | Reads the 18 tables and one metric view listed in genie/build_space.py:34-54, 121 |

### Lakebase (schema `app`, project halcyon-ops, branch production)

| Table | Columns | Written by | Read by | Notes |
|---|---|---|---|---|
| app.transfer_orders | transfer_id, created_at, requested_by, from_program, to_program, part_number, supplier_part, quantity, need_by, charge_number, justification, approver, status, replenish_po | POST /api/actions/transfer (actions.ts:176-196) | GET /api/actions (actions.ts:157-174) → UI:ActionsPage (transfer_id, created_at, from_program, to_program, part_number, quantity, approver, status); UI:TransferAction receipt (transfer_id, approver, status) | status defaults to pending_donor_approval and is never changed (no route). replenish_po defaults TRUE and is never written or shown. approver, quantity and justification come from the client |
| app.sourcing_change_requests | request_id, created_at, requested_by, program_id, part_number, from_supplier, to_supplier, rationale, evidence, reviewer, review_board, review_due, status, decision_at, decision_notes | POST /api/actions/sourcing (actions.ts:198-218); POST /api/actions/move-orders (actions.ts:221-248) | GET /api/actions → UI:ActionsPage (request_id, created_at, part_number, from_supplier, to_supplier, reviewer, review_due, status); UI:TransferAction-style receipt in Drawers SourcingAction (request_id, reviewer, review_due) | status defaults to pending_review. decision_at and decision_notes are never written (no decision route). evidence is client JSON. For move-orders, part_number is a comma-joined list |
| app.po_moves | move_id, created_at, request_id, po_number, part_number, quantity, from_supplier, to_supplier, to_part, status | POST /api/actions/move-orders (actions.ts:234-239) | GET /api/actions → UI:ActionsPage (request_id, po_number, part_number, quantity, from_supplier, to_supplier, status) | status defaults to pending_review. move_id and to_part are not shown |
| app.data_shares | share_id, created_at, shared_by, program_id, recipient, items, mode, expires_on, note, status, revoked_at | POST /api/actions/share (actions.ts:251-271); POST /api/actions/share/:id/revoke sets status = revoked (actions.ts:273-289) | GET /api/actions → UI:ActionsPage (share_id, created_at, recipient, items, mode, expires_on, status); UI:SharePage (share_id, items, mode, expires_on, status) | No UC share is created. items is a '; '-joined string. status 'active' is the only state the UI checks |
| app.action_log | log_id, created_at, actor, action, reference_id, detail | Every write route (actions.ts:188, 210, 240, 263, 281) | GET /api/actions (last 100) → UI:ActionsPage audit log (created_at, actor, action, reference_id, detail) | actor falls back to a hard-coded persona email (actions.ts:130). UI adds a synthetic row with detail '' before the read (ActionsPage.tsx:43) |

Other routes: GET /api/actions/now reads NOW(); POST /api/actions/reset deletes all five tables (actions.ts:291-298).

## 3. B02 design: raw source-system exports (approved 2026-12-07)

Everything lands under `/Volumes/rahul_rokkam/halcyon_scm_v2/landing/<system>/`. All dates are offsets from `demo_today` (default: the run date). The seed stays 20261203.

### 3.1 Systems and files

| System | Folder | Format | Files and cadence | Columns (in that system's style) | Rows | Feeds gold |
|---|---|---|---|---|---|---|
| SAP S/4HANA: PS project master | `sap/programs/` | CSV | one file | `PSPID, POST1, KUNNR_NAME, CONTRACT_TYPE, PHASE, WERKS, PM_NAME, CONTRACT_VALUE` | 6 | programs |
| SAP: vendor master (LFA1) | `sap/vendors/` | CSV, `;`-delimited | one full file, plus a delta | `LIFNR, NAME1, ORT01, REGIO, LAND1, ZZCAGE, ZZDUNS, SPERR (blocked flag), ZZAS9100, ZZITAR, ZZSMALLBUS, ZZCOMMODITY` | 412 + ~15 delta | suppliers |
| SAP: purchasing (EKKO/EKPO/EKET) | `sap/po/YYYYMM/` | CSV | one file per month, 24 months, plus a manifest | `EBELN, EBELP, MATNR, LIFNR, PS_PSP_PNR (program WBS), MENGE, NETPR, BEDAT (order), EINDT (promise), ZZ_REV_EINDT (revised), TXZ01 (line text)` | ~16.5k | po_lines |
| SAP: goods receipts (MSEG, movement type 101) | `sap/gr/YYYYMM/` | CSV | one file per month | `MBLNR, EBELN, EBELP, BUDAT (receipt), MENGE` | ~13.4k | po_lines.receipt_date. `on_time` and `days_late` are now derived in silver. |
| SAP: stock (MARD) + reservations (RESB) | `sap/stock/` | CSV | a daily snapshot | MARD `MATNR, WERKS, LGORT, LABST`; RESB `RSNUM, MATNR, WERKS, BDMNG, AUFNR (WO), BDTER (need date)` | ~1.35k + ~900 | inventory_index. `transferable` is now derived from the 120-day rule. |
| Teamcenter PLM | `plm/items/`, `plm/bom/`, `plm/ecn/` | JSON lines | one full export, plus ECN events | items: `item_id, revision, object_name (nomenclature), nsn, scd_ref, commodity, owning_program, export_control, lead_time_wk, avl[] (approved vendors keyed by CAGE, not SAP LIFNR)`. BOM: `parent, child, qty`. ECN: `ecn_id, approved_on, affected_scd, text` | 2.4k items, BOM, ~40 ECNs | parts_master, assemblies, documents (ECN). `single_source` is now derived from the AVL. |
| MES | `mes/` | CSV | one file per day | work orders: `WO_NO, WO_TYPE, ASSY, DESC, DUR_D, PLAN_START, PLAN_END, STATUS, PROGRAM`; materials: `WO_NO, PART, QTY_REQ, MAT_STATUS` | 7 hero + ~60 other | work_orders, wo_materials |
| Primavera P6 | `p6/` | XML (an activities-and-relationships export) | one per schedule update | `Activity(id, name, type=Milestone/Task, duration, target_finish, wbs)`, `Relationship(pred, succ, type FS/SS, lag)` | ~70 activities, ~90 links | milestones, schedule_dependencies. These are the B04 inputs. |
| QMS | `qms/` | CSV | monthly | `NCR_NO, DETECTED_ON, PART, SUPPLIER_CAGE, PROGRAM, SEVERITY, DISPOSITION, DESCRIPTION` | ~670 | quality_escapes |
| Supplier portal / inbox | `portal/inbox/YYYYMMDD/` | one JSON per message: `message_id, received_at, from, to, subject, body_text, attachments[]` | as messages arrive | **no** `x_*`, category or priority fields (B05 extracts them) | ~40 (4 hero + noise) | supplier_emails |
| Documents | `docs/` | PDF | as received | datasheets, ECNs, FAIR, receiving records | ~12 (see 3.3) | documents, part_spec_extract (B05) |
| Meridian (simulated Open Sharing) | `meridian/` | Parquet, provider-style delivery | weekly | `duns, legal_name, financial_stress_class, failure_score_pctl, paydex, risk_trend, as_of_date`, plus firmographics | 412 + 412 | meridian_* |

**No longer generated** (B03 to B07 compute them):
- `milestone_impact`, `part_spec_extract`, `part_equivalence`, `part_equivalence_evidence`;
- the `x_*`, category and priority fields on supplier_emails;
- `documents.text`, `ontology_*`, `mv_supplier_performance`;
- `po_lines.on_time` / `days_late`, `inventory.transferable`, `parts.single_source`.

`source_systems` becomes a small registry file (`landing/_registry.json`) that the pipeline reads.

### 3.2 Planted mess (fixed seed; the counts go into the answer key)

| Mess | Where | Count | What must handle it |
|---|---|---|---|
| Re-sent month: one PO file overlaps the previous month | sap/po | ~160 exact duplicate lines | silver dedup on (EBELN, EBELP) |
| One supplier with two keys: ERP LIFNR vs PLM CAGE, plus 3 suppliers with an old CAGE in PLM | sap/vendors, plm | 3 | conformed supplier_id via a CAGE↔LIFNR crosswalk |
| Supplier part numbers formatted inconsistently (`NU30B`, `nu-30b `, `NU-30B`) | plm, sap | ~5% of parts | normalised key; the hero must still only be findable by NSN or SCD, not by keyword |
| Trailing spaces and mixed case in codes | all CSVs | ~2% of rows | trim and upper in silver |
| Two date formats: SAP `YYYYMMDD`, ISO elsewhere | sap vs plm/mes | all rows | casts in silver |
| Missing promise date | sap/po | ~80 | quarantine (drop row) |
| Negative or zero quantity | sap/po | ~12 | quarantine |
| Receipt with no matching PO line | sap/gr | ~20 | quarantine |
| A late file: one month of receipts lands a month late | sap/gr | 1 file | Auto Loader picks it up; reconciliation shows a BREAK until it arrives |
| Control totals: a manifest per PO month (row count, sum of quantities), written last | sap/po | 24 | reconciliation view |
| Noise emails: pricing notices, a no-delay notice (the revised date equals the promise date) and one notice with no date at all | portal | ~36 | B05 classification; the extraction must return null, not invent a date |

### 3.3 Documents (PDFs)

| Doc | Purpose |
|---|---|
| Brightwater NU-30B datasheet (exists) | hero match |
| Corvane CNV-T7 / IMU-T7 datasheet (new) | today the IMU-T7 specs come from PO text; a real datasheet gives the 12-spec comparison two real sources |
| 4 decoys: KESTREL-CM MEMS IMU, RAMPART-AD industrial MEMS, a FOG unit that fails only on operating temperature (-40 to +70 C), and a FOG unit that is a spec match but has no ECN or qualification | B06 must rank them correctly and show the failing signal |
| ECN-24-0319, FAIR 25-0412, receiving record (now PDFs, not text rows) | equivalence evidence |
| Corvane delay notice (exists) | inbox attachment |

### 3.4 Live arrival
Hold back one portal day for a live "new notice arrives" run (B11 file-arrival trigger). Recommendation: hold back a **non-hero** notice, so the hero delay notice is already in place when the demo starts and a failed live trigger can't break the story.

## 4. B03 pipeline design (approved 2026-12-07)

**Shape.** One serverless SQL pipeline in `halcyon_scm_v2`, with three layers:
- **bronze:** one streaming table per source file type, read with Auto Loader. Every row carries `_source_file` and `_ingested_at`.
- **silver:** materialized views that cast, trim, conform and deduplicate, plus quarantine views. The data is small, and "latest file wins" and dedup need the full set, so MVs are simpler than streaming CDC here.
- **gold:** materialized views with the exact names and columns of the data contract, and PK/FK declared in the definitions.

### 4.1 Quality rules (planted count → proposed action)

| # | Table | Rule | Planted | Proposed | Why |
|---|---|---|---:|---|---|
| R1 | silver_po_lines | promise date present (`EINDT`) | 80 | **DROP → quarantine** | A line with no promise date can't be measured on time |
| R2 | silver_po_lines | quantity > 0 | 12 | **DROP → quarantine** | Bad entries; would distort spend and OTD |
| R3 | silver_po_lines | duplicate (EBELN, EBELP) from a re-sent file | 160 | **dedup (keep first landed)**, counted | Re-sent month; not an error in the data itself |
| R4 | silver_po_lines | supplier exists in vendor master | 0 | **WARN** | Should never fire; visible if it does |
| R5 | silver_po_lines | part exists in PLM | 0 | **WARN** | Same |
| R6 | silver_receipts | receipt matches a PO line | 20 | **DROP → quarantine** | Orphans can't be attributed to a supplier |
| R7 | silver_suppliers | CAGE and DUNS present | 0 | **WARN** | DUNS is the Meridian join key |
| R8 | silver_parts | PLM CAGE resolves to a vendor (directly or via supersession) | 3 via supersession, 2 PLM-only | **WARN** | Shows conforming at work; unresolved parts stay visible |
| R9 | silver_parts | approved vendor list not empty | 0 | **FAIL** | Every part must have a source, or sourcing logic breaks |
| R10 | silver_inventory | quantity on hand >= 0 | 0 | **DROP → quarantine** | |
| R11 | silver_schedule | every P6 relationship has both activities | 0 | **FAIL** | The B04 critical-path engine must not run on a broken network |
| R12 | silver_emails | body and received_at present | 0 | **DROP → quarantine** | |
| R13 | silver_meridian | one row per DUNS per as_of | 0 | **FAIL** | A duplicate would double-count supplier risk |
| R14 | recon_po / recon_gr | manifest record count and quantity total = landed | 1 BREAK (held-back GR batch) | **WARN, status RECONCILED / BREAK** | The late file must be visible, not block the update |

### 4.2 Gold
These are the gold tables in the contract (§2). `inventory_index.transferable` is derived from the 120-day rule: no reservation needed within 120 days of `demo_today`. A `demo_calendar` table (one row: `demo_today`) makes the date available to SQL, the app and the answer key.

## 5. B09 Open Sharing (simulated, DECISIONS.md #2 and #35)

### 5.1 Meridian inbound: today
Meridian Risk Intelligence (fictional) "delivers" parquet files plus a `DELIVERY.json` manifest under
`landing/meridian/{financial_risk,firmographics}/`. Each dataset has exactly one bronze source
(`bronze_meridian_financial_risk`, `bronze_meridian_firmographics`: `read_files(... format => 'parquet')`). Silver and
gold (`meridian_supplier_financial_risk`, `meridian_firmographics`) read only from bronze. Every Meridian table is
commented "Simulated Open Sharing feed" and tagged `external`, `open_sharing = simulated`,
`provider = Meridian Risk Intelligence`.

### 5.2 Swap to a real Open Sharing share
1. The provider creates a share with the two tables and a recipient for this metastore (needs CREATE_SHARE /
   CREATE_RECIPIENT on their side; nothing on ours).
2. A metastore admin (or anyone with CREATE CATALOG) mounts it: `CREATE CATALOG meridian_share USING SHARE <provider>.<share>`.
3. Change only the two bronze sources in src/pipeline/00_bronze.sql:
   `FROM STREAM read_files('${landing_path}/meridian/financial_risk/', format => 'parquet')` becomes
   `FROM STREAM meridian_share.risk.financial_risk` (and the same for firmographics; a shared table with change data
   feed can be read as a stream). Keep the column list: silver selects named columns, so a schema change fails loudly.
4. Change the tag `open_sharing = simulated` to `open_sharing = live` (src/semantics/semantics.py) and drop
   "Simulated" from the comments. Nothing downstream changes: silver, gold, the metric views, Genie and the app read
   the same tables.
5. Remove `landing/meridian/` from the generator (data_gen/export_raw.py `export_meridian`).
