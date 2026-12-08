-- GENERATED from config/queries.src/spec_compare.sql for rahul_rokkam.halcyon_scm_v2. Edit the source.
-- IMU-T7 vs NU-30B extracted specs
SELECT a.attribute, a.value AS imu_t7, b.value AS nu_30b, a.value = b.value AS exact_match
FROM rahul_rokkam.halcyon_scm_v2.part_spec_extract a JOIN rahul_rokkam.halcyon_scm_v2.part_spec_extract b ON a.attribute = b.attribute
WHERE a.part_id = 'PRT-VGP-0007' AND b.part_id = 'PRT-TSR-0030'
