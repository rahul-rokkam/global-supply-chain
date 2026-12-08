-- GENERATED from config/queries.src/milestone.sql for rahul_rokkam.halcyon_scm_v2. Edit the source.
-- Lot 1 milestone and scenario projections
SELECT m.milestone_id, m.milestone_name, CAST(m.due_date AS STRING) AS due_date, m.source_selection_factor,
  i.scenario, CAST(i.imu_receipt_date AS STRING) AS imu_receipt_date, CAST(i.projected_lot1_completion AS STRING) AS projected_completion,
  i.days_late, i.schedule_margin_days, i.meets_milestone
FROM rahul_rokkam.halcyon_scm_v2.milestones m JOIN rahul_rokkam.halcyon_scm_v2.milestone_impact i ON i.milestone_id = m.milestone_id
WHERE m.milestone_id = 'MS-VGP-L1'
