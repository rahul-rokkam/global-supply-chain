# B07 semantic layer and ontology

Generated 2026-12-08 18:27 UTC by tools/semantics_evidence.py from `rahul_rokkam.halcyon_scm_v2` and the v2 Genie space `<genie-space-id-v2>` (genie/build_space_v2.py).
Task `semantics` (src/semantics/semantics.py) runs last in `halcyon-backend-job`, so the metric views, glossary
comments, tags, keys and ontology regenerate after every pipeline run. The live Genie space is unchanged until cutover.

## Metric views (one query each)

| scenario | days_late | schedule_margin_days |
|---|---|---|
| Transfer 8x NU-30B from TALON-SR | 0 | 32 |
| Baseline (supplier promise) | 0 | 23 |
| Expedite from Corvane | 15 | -15 |
| Corvane revised date (+6 weeks) | 19 | -19 |
| New order from Brightwater | 218 | -218 |

| part | supplier_part_number | program | site | qty_on_hand | transferable_qty |
|---|---|---|---|---|---|
| KCM-FOG-0790 | TQ-120 | KESTREL-CM | Orlando, FL | 3 | 3 |
| ORN-NAV-1190 | HX-3300 | ORION-TRK | Denver, CO | 4 | 4 |
| TSR-NAV-3021 | NU-30B | TALON-SR | Tucson, AZ | 8 | 8 |

| supplier | otd_prior_12m | otd_12m | escapes_24m |
|---|---|---|---|
| Brightwater Inertial | 95.2 | 100.0 | 1 |
| Corvane Navigation | 87.5 | 52.9 | 7 |

## Glossary

| term | definition | maps_to | owner |
|---|---|---|---|
| Financial stress | Meridian Risk class from 1 (low) to 5 (high), received through Open Sharing (simulated). | meridian_supplier_financial_risk.financial_stress_class | Meridian Risk (Open Sharing) |
| Float | Schedule margin: days an item can slip before the milestone moves. Negative = days late. | mv_milestone_readiness.schedule_margin_days | Program Controls |
| Form-fit-function equivalent | A part that fits, connects and performs the same, and is approved as an alternate on the source control drawing. Proposed by the match score; engineering approves. | part_equivalence | Engineering |
| HDS programs | Halcyon Defense Systems programs that buy from a supplier. | mv_supplier_performance.programs_supported | Program Controls |
| IMU | Inertial measurement unit, the navigation sensor. Halcyon part VGP-IMU-T7, single-source from Corvane. | parts_master.part_number | Engineering |
| Lot 1 | First production lot: 6 interceptors for flight qualification. Milestone MS-VGP-L1, due 2027-02-02. | milestones.milestone_id | Program Controls |
| Match score | B06 equivalence score: NSN 16 + SCD 12 + ECN 20 + qualification 16 + 36 x share of the 12 specs that match exactly, divided by 100. Deterministic; not set by AI. | part_equivalence.match_score | Engineering |
| Milestone | A contract event with a fixed due date that counts in source selection. Met only if every assembly is complete. | milestones | Program Controls |
| NSN | National Stock Number: the government ID that links the same item across part numbers. | parts_master.nsn | Engineering |
| On-time delivery (OTD) | Share of PO lines received on or before the promise date. | mv_supplier_performance.otd_pct | Supply Chain Analytics |
| Qualification record | Evidence that a part passed the environmental and performance tests the program requires (for example a First Article Inspection to the QTP). | documents (doc_type First Article Inspection) | Quality |
| Quality escape | A defect found after the part was accepted. | mv_supplier_performance.escapes | Quality |
| Slip / delay | Days between the supplier's revised ship date and the committed promise date. | supplier_emails.x_delay_days | Procurement |

## Tags (plain UC tags, DECISIONS.md #25-27)

| table_name | tags |
|---|---|
| documents | business_owner=Engineering, system_of_record=Teamcenter, export_control=controlled, export_regime=ITAR |
| glossary | business_owner=Program Controls, certified=true |
| inventory_index | system_of_record=SAP S/4HANA, business_owner=Enterprise Materials |
| meridian_firmographics | open_sharing=simulated, external=true, business_owner=Meridian Risk (Open Sharing) |
| meridian_supplier_financial_risk | business_owner=Meridian Risk (Open Sharing), open_sharing=simulated, external=true |
| milestone_impact | business_owner=Program Controls, certified=true, system_of_record=computed: B04 schedule engine |
| milestones | business_owner=Program Controls, certified=true, system_of_record=Primavera P6 |
| mv_inventory_availability | business_owner=Enterprise Materials, certified=true |
| mv_milestone_readiness | business_owner=Program Controls, certified=true |
| mv_supplier_performance | business_owner=Supply Chain Analytics, certified=true |
| part_equivalence | system_of_record=computed: B06 match, business_owner=Engineering |
| part_equivalence_evidence | certified=true, business_owner=Engineering, system_of_record=computed: B06 match |
| part_spec_extract | ai_generated=true, system_of_record=computed: ai_parse_document + ai_query, business_owner=Engineering |
| parts_master | business_owner=Engineering, certified=true, export_regime=ITAR, system_of_record=Teamcenter + SAP S/4HANA, export_control=controlled |
| po_lines | business_owner=Procurement, system_of_record=SAP S/4HANA, certified=true |
| programs | certified=true, business_owner=Program Controls, system_of_record=SAP S/4HANA |
| quality_escapes | system_of_record=QMS, business_owner=Quality |
| schedule_projection | system_of_record=computed: B04 schedule engine, business_owner=Program Controls |
| schedule_scenarios | business_owner=Program Controls, system_of_record=computed: B04 scenarios |
| supplier_emails | system_of_record=Supplier portal, business_owner=Procurement |
| suppliers | system_of_record=SAP S/4HANA, business_owner=Procurement, certified=true |
| work_orders | business_owner=Manufacturing, system_of_record=MES |

## Ontology (generated from information_schema foreign keys)

| entity | table_name | business_owner | table_type |
|---|---|---|---|
| Assembly | assemblies |  | MATERIALIZED_VIEW |
| Document | documents | Engineering | MANAGED |
| Inventory Index | inventory_index | Enterprise Materials | MATERIALIZED_VIEW |
| Metric View: Inventory Availability | mv_inventory_availability | Enterprise Materials | METRIC_VIEW |
| Metric View: Milestone Readiness | mv_milestone_readiness | Program Controls | METRIC_VIEW |
| Metric View: Supplier Performance | mv_supplier_performance | Supply Chain Analytics | METRIC_VIEW |
| Milestone | milestones | Program Controls | MATERIALIZED_VIEW |
| Milestone Impact | milestone_impact | Program Controls | MANAGED |
| PO Line | po_lines | Procurement | MATERIALIZED_VIEW |
| Part Equivalence | part_equivalence | Engineering | MANAGED |
| Part Equivalence Evidence | part_equivalence_evidence | Engineering | MANAGED |
| Part Spec Extract | part_spec_extract | Engineering | MANAGED |
| Parts Master | parts_master | Engineering | MATERIALIZED_VIEW |
| Program | programs | Program Controls | MATERIALIZED_VIEW |
| Quality Escape | quality_escapes | Quality | MATERIALIZED_VIEW |
| Schedule Projection | schedule_projection | Program Controls | MANAGED |
| Schedule Scenario | schedule_scenarios | Program Controls | MANAGED |
| Supplier | suppliers | Procurement | MATERIALIZED_VIEW |
| Supplier Email | supplier_emails | Procurement | MANAGED |
| WO Material | wo_materials |  | MATERIALIZED_VIEW |
| Work Order | work_orders | Manufacturing | MATERIALIZED_VIEW |

| from_entity | to_entity | join_key | constraint_name |
|---|---|---|---|
| Inventory Index | Parts Master | part_id | fk_inv_part |
| Inventory Index | Program | program_id | fk_inv_program |
| Milestone | Program | program_id | fk_ms_program |
| Milestone Impact | Milestone | milestone_id | fk_mi_milestone |
| PO Line | Parts Master | part_id | fk_po_part |
| PO Line | Program | program_id | fk_po_program |
| PO Line | Supplier | supplier_id | fk_po_supplier |
| Part Equivalence | Parts Master | target_part_id | fk_pe_target |
| Part Equivalence | Parts Master | candidate_part_id | fk_pe_candidate |
| Part Equivalence Evidence | Part Equivalence | target_part_id | fk_pee_equivalence |
| Part Equivalence Evidence | Part Equivalence | candidate_part_id | fk_pee_equivalence |
| Part Spec Extract | Document | source_doc_id | fk_pse_doc |
| Part Spec Extract | Parts Master | part_id | fk_pse_part |
| Parts Master | Program | program_id | fk_parts_program |
| Parts Master | Supplier | primary_supplier_id | fk_parts_supplier |
| Quality Escape | Supplier | supplier_id | fk_qe_supplier |
| Schedule Projection | Milestone Impact | milestone_id | fk_sp_impact |
| Schedule Projection | Milestone Impact | scenario_id | fk_sp_impact |
| Schedule Scenario | Milestone | milestone_id | fk_ss_milestone |
| Supplier Email | Supplier | supplier_id | fk_em_supplier |
| WO Material | Parts Master | part_id | fk_wom_part |
| WO Material | Work Order | wo_id | fk_wom_wo |
| Work Order | Assembly | assembly_id | fk_wo_assembly |
| Work Order | Program | program_id | fk_wo_program |

## Genie hero questions (v2 space)

### How does the Corvane IMU delay affect our Lot 1 milestone?

Status: COMPLETED

Genie's SQL:

```sql
SELECT `scenario`, MEASURE(`imu_receipt_date`) AS `imu_receipt_date`, MEASURE(`projected_completion`) AS `projected_completion`, `due_date`, MEASURE(`days_late`) AS `days_late`, MEASURE(`schedule_margin_days`) AS `schedule_margin_days`, `critical_path`
FROM `rahul_rokkam`.`halcyon_scm_v2`.`mv_milestone_readiness`
WHERE `milestone_id` = 'MS-VGP-L1' AND `scenario_id` IN ('baseline', 'corvane_revised', 'corvane_expedite')
GROUP BY ALL
ORDER BY `projected_completion` ASC
```

| scenario | imu_receipt_date | projected_completion | due_date | days_late | schedule_margin_days | critical_path |
|---|---|---|---|---|---|---|
| Baseline (supplier promise) | 2026-12-18 | 2027-01-10 | 2027-02-02 | 0 | 23 | PO 4501-22817 > WO-VGP-RI-0412 > WO-VGP-GS-0412 > WO-VGP-AUR-0107 > WO-VGP-ACC-0 |
| Expedite from Corvane | 2027-01-25 | 2027-02-17 | 2027-02-02 | 15 | -15 | PO 4501-22817 > WO-VGP-RI-0412 > WO-VGP-GS-0412 > WO-VGP-AUR-0107 > WO-VGP-ACC-0 |
| Corvane revised date (+6 weeks) | 2027-01-29 | 2027-02-21 | 2027-02-02 | 19 | -19 | PO 4501-22817 > WO-VGP-RI-0412 > WO-VGP-GS-0412 > WO-VGP-AUR-0107 > WO-VGP-ACC-0 |

Answer: The Corvane IMU is on the **critical path** for Lot 1: under the baseline plan, the milestone completes on **2027-01-10**, giving **23 days** of schedule margin before the **2027-02-02** due date. With Corvane’s revised date, Lot 1 slips to **2027-02-21** (**19 days late**), while the expedite scenario still completes on **2027-02-17** (**15 days late**); across all 3 scenarios, later IMU receipt dates directly reduce margin and push the milestone past due.

### Find form-fit-function equivalents of IMU-T7 anywhere in the company using datasheets, NSN, and qualification records.

Status: COMPLETED

Genie's SQL:

```sql
SELECT `e`.`match_rank`, `e`.`candidate_program_id`, `e`.`candidate_part_number`, `e`.`candidate_nomenclature`, `e`.`candidate_supplier_part_number`, `s`.`supplier_name` AS `candidate_supplier`, `e`.`match_score`, `e`.`spec_similarity`, `e`.`nsn_match`, `e`.`scd_match`, `e`.`qualification_match`, `e`.`ecn_approved_alternate`, `inv`.`site`, `inv`.`qty_on_hand`, `inv`.`transferable_qty`, `e`.`propose_to_engineering`, `e`.`verdict`
FROM `rahul_rokkam`.`halcyon_scm_v2`.`part_equivalence` `e`
JOIN `rahul_rokkam`.`halcyon_scm_v2`.`suppliers` `s`
  ON `s`.`supplier_id` = `e`.`candidate_supplier_id`
LEFT JOIN (
  SELECT `part_id`, `site`, MEASURE(`qty_on_hand`) AS `qty_on_hand`, MEASURE(`transferable_qty`) AS `transferable_qty`
  FROM `rahul_rokkam`.`halcyon_scm_v2`.`mv_inventory_availability`
  GROUP BY ALL
) `inv`
  ON `inv`.`part_id` = `e`.`candidate_part_id`
WHERE `e`.`target_part_id` = 'PRT-VGP-0007' AND `e`.`match_rank` <= 5
ORDER BY `e`.`match_rank` ASC
```

| match_rank | candidate_program_id | candidate_part_number | candidate_nomenclature | candidate_supplier_part_number | candidate_supplier | match_score | spec_similarity | nsn_match | scd_match | qualification_match | ecn_approved_alternate | site | qty_on_hand | transferable_qty | propose_to_engineering | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | TALON-SR | TSR-NAV-3021 | NAV UNIT, FOG, 3-AXIS | NU-30B | Brightwater Inertial | 0.97 | 0.9167 | true | true | true | true | Tucson, AZ | 8 | 8 | true | Proposed alternate - route to engineering review |
| 2 | KESTREL-CM | KCM-FOG-0790 | INERTIAL UNIT, FOG, 3-AXIS | TQ-120 | Tarquin Sensors | 0.33 | 0.9167 | false | false | false | false | Orlando, FL | 3 | 3 | false | Not proposed - below threshold (needs NSN, SCD, ECN or qualification evidence) |
| 3 | ORION-TRK | ORN-NAV-1190 | NAVIGATION UNIT, FOG, TACTICAL | HX-3300 | Halvorsen Inertial | 0.33 | 0.9167 | false | false | false | false | Denver, CO | 4 | 4 | false | Not proposed - outside tolerance: Operating temperature -40 to +70 C vs -54 to + |
| 4 | KESTREL-CM | KCM-IMU-0705 | IMU, MEMS, NAV-GRADE | AC-5014 | Silverline Navigation | 0.06 | 0.1667 | false | false | false | false | Orlando, FL | 6 | 6 | false | Not proposed - outside tolerance: Shock 50 g, 11 ms vs 100 g, 6 ms; Operating te |
| 5 | RAMPART-AD | RAD-IMU-2210 | IMU, MEMS, INDUSTRIAL | ZE-7311 | Falcon Navigation | 0.03 | 0.0833 | false | false | false | false | Andover, MA | 6 | 6 | false | Not proposed - outside tolerance: Shock 30 g, 11 ms vs 100 g, 6 ms; Operating te |

Answer: Only **1** candidate is supported as a form-fit-function equivalent for IMU-T7 and should go to engineering review: **NU-30B at TALON-SR** (HDS part **TSR-NAV-3021**) from **Brightwater Inertial**, with **NSN, source-control drawing, qualification, and approved alternate evidence all present**, plus **8 transferable units** at **Tucson, AZ**. The other **4** candidates are **not proposed** based on the visible results, so the strongest company-wide option in this sample is the Brightwater unit.

### Compare Corvane and Brightwater: on-time delivery last 24 months, quality escapes, company size, how many HDS programs they support, and financial stress.

Status: COMPLETED

Genie's SQL:

```sql
WITH `perf` AS ( SELECT `supplier_id`, `supplier`, MEASURE(`otd_pct`) AS `otd_24m_pct`, MEASURE(`escapes`) AS `quality_escapes_24m`, MEASURE(`programs_supported`) AS `hds_programs_supported` FROM `rahul_rokkam`.`halcyon_scm_v2`.`mv_supplier_performance` WHERE `supplier` IN ('Corvane Navigation', 'Brightwater Inertial') AND `event_date` >= add_months(DATE'2026-12-07', -24) GROUP BY ALL ) SELECT `perf`.`supplier`, `perf`.`otd_24m_pct`, `perf`.`quality_escapes_24m`, `f`.`employees`, `f`.`annual_revenue_usd`, `perf`.`hds_programs_supported`, `r`.`financial_stress_class`, `r`.`failure_score_percentile`, `r`.`risk_trend` FROM `perf` JOIN `rahul_rokkam`.`halcyon_scm_v2`.`suppliers` `s` ON `s`.`supplier_id` = `perf`.`supplier_id` LEFT JOIN `rahul_rokkam`.`halcyon_scm_v2`.`meridian_firmographics` `f` ON `f`.`duns` = `s`.`duns` LEFT JOIN `rahul_rokkam`.`halcyon_scm_v2`.`meridian_supplier_financial_risk` `r` ON `r`.`duns` = `s`.`duns`
```

| supplier | otd_24m_pct | quality_escapes_24m | employees | annual_revenue_usd | hds_programs_supported | financial_stress_class | failure_score_percentile | risk_trend |
|---|---|---|---|---|---|---|---|---|
| Brightwater Inertial | 97.8 | 1 | 1100 | 4.12E8 | 4 | 1 | 9 | Stable |
| Corvane Navigation | 69.7 | 7 | 240 | 5.8E7 | 2 | 4 | 88 | Deteriorating |

Answer: **Brightwater Inertial** is stronger on the requested measures: **98%** on-time delivery over the last 24 months vs **70%** for **Corvane Navigation**, with **1** quality escape vs **7**, support for **4** HDS programs vs **2**, and lower financial stress at **class 1** vs **class 4**. Brightwater is also the larger company at **1,100 employees** and **$412M** in annual revenue, compared with Corvane at **240 employees** and **$58M**; across these two suppliers, higher scale aligns with better delivery and lower risk.
