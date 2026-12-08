-- GENERATED from config/queries.src/lot1_schedule.sql for rahul_rokkam.halcyon_scm_v2. Edit the source.
-- Lot 1 work orders (baseline plan)
SELECT wo_id, wo_type, description, duration_days, CAST(planned_start AS STRING) AS planned_start, CAST(planned_finish AS STRING) AS planned_finish, status
FROM rahul_rokkam.halcyon_scm_v2.work_orders WHERE program_id = 'VANGUARD-GPI' ORDER BY planned_start
