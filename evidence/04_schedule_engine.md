# B04 schedule impact engine

Generated 2026-12-08 15:05 UTC by tools/schedule_evidence.py from `rahul_rokkam.halcyon_scm_v2` in the live workspace.

The job `halcyon-backend-job` refreshes the pipeline, then runs `src/schedule/schedule_engine.py`: a forward (early-date)
pass over the Primavera P6 network (`silver_p6_activities`, `silver_p6_relationships`) for each supply scenario in
`schedule_scenarios`, followed by a walk back along the driving predecessors to find the critical path.
Nothing in `milestone_impact` is typed in.

## Scenario inputs (`schedule_scenarios`)

| scenario_id | scenario | imu_receipt_date | receipt_basis |
|---|---|---|---|
| baseline | Baseline (supplier promise) | 2026-12-18 | po_lines.promise_date |
| corvane_revised | Corvane revised date (+6 weeks) | 2027-01-29 | po_lines.revised_promise_date |
| corvane_expedite | Expedite from Corvane | 2027-01-25 | po_lines.revised_promise_date - 4 days |
| new_order | New order from Brightwater | 2027-08-16 | demo_today + parts_master.lead_time_weeks (36) |
| transfer_nu30b | Transfer 8x NU-30B from TALON-SR | 2026-12-09 | demo_today + 2 transit days; transferable stock 8 >= 8 |

## Result (`milestone_impact`)

| scenario_id | imu_receipt_date | projected_lot1_completion | milestone_due_date | days_late | schedule_margin_days | meets_milestone |
|---|---|---|---|---|---|---|
| baseline | 2026-12-18 | 2027-01-10 | 2027-02-02 | 0 | 23 | true |
| corvane_revised | 2027-01-29 | 2027-02-21 | 2027-02-02 | 19 | -19 | false |
| corvane_expedite | 2027-01-25 | 2027-02-17 | 2027-02-02 | 15 | -15 | false |
| new_order | 2027-08-16 | 2027-09-08 | 2027-02-02 | 218 | -218 | false |
| transfer_nu30b | 2026-12-09 | 2027-01-01 | 2027-02-02 | 0 | 32 | true |

## Critical path, Corvane revised scenario (`schedule_projection`)

| path_seq | activity_id | activity_name | duration_days | early_start | early_finish | driving_predecessor |
|---|---|---|---|---|---|---|
| 1 | PO 4501-22817 | IMU-T7 receipt, PO 4501-22817 |  | 2027-01-29 | 2027-01-29 |  |
| 2 | WO-VGP-RI-0412 | Receiving inspection and acceptance test of IMU-T7 (8 units) | 3 | 2027-01-29 | 2027-02-01 | PO 4501-22817 |
| 3 | WO-VGP-GS-0412 | Guidance Section build: seeker, IMU-T7, flight computer integration (6 sets) | 9 | 2027-02-01 | 2027-02-10 | WO-VGP-RI-0412 |
| 4 | WO-VGP-AUR-0107 | AUR integration, functional test and environmental screening (6 rounds) | 9 | 2027-02-10 | 2027-02-19 | WO-VGP-GS-0412 |
| 5 | WO-VGP-ACC-0107 | Government source inspection, DD250 and ship | 2 | 2027-02-19 | 2027-02-21 | WO-VGP-AUR-0107 |
| 6 | MS-VGP-L1 | Lot 1 Production Readiness - 6 AURs delivered for flight qualification |  | 2027-02-21 | 2027-02-21 | WO-VGP-ACC-0107 |

## Near-critical work: the Stage 2 work orders feeding integration, per scenario

Float to the driving predecessor of WO-VGP-AUR-0107 (days). Decision 11 (motor WO planned 5 days earlier) is what keeps
the transfer margin at 32: with 1 day of float the motor WO does not drive.

| scenario_id | activity_id | early_finish | float_days | on_critical_path |
|---|---|---|---|---|
| baseline | WO-VGP-GS-0412 | 2026-12-30 | 0 | true |
| baseline | WO-VGP-MS-0391 | 2026-12-20 | 10 | false |
| baseline | WO-VGP-PS-0388 | 2026-12-17 | 13 | false |
| corvane_revised | WO-VGP-GS-0412 | 2027-02-10 | 0 | true |
| corvane_revised | WO-VGP-MS-0391 | 2026-12-20 | 52 | false |
| corvane_revised | WO-VGP-PS-0388 | 2026-12-17 | 55 | false |
| corvane_expedite | WO-VGP-GS-0412 | 2027-02-06 | 0 | true |
| corvane_expedite | WO-VGP-MS-0391 | 2026-12-20 | 48 | false |
| corvane_expedite | WO-VGP-PS-0388 | 2026-12-17 | 51 | false |
| new_order | WO-VGP-GS-0412 | 2027-08-28 | 0 | true |
| new_order | WO-VGP-MS-0391 | 2026-12-20 | 251 | false |
| new_order | WO-VGP-PS-0388 | 2026-12-17 | 254 | false |
| transfer_nu30b | WO-VGP-GS-0412 | 2026-12-21 | 0 | true |
| transfer_nu30b | WO-VGP-MS-0391 | 2026-12-20 | 1 | false |
| transfer_nu30b | WO-VGP-PS-0388 | 2026-12-17 | 4 | false |
