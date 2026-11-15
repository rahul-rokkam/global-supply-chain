-- Evidence trail for the top IMU-T7 equivalent
SELECT e.signal, e.matched, e.detail, e.source_doc_id, d.doc_type, d.title, d.source_system, d.text, d.file_path
FROM rahul_rokkam.halcyon_scm.part_equivalence_evidence e
LEFT JOIN rahul_rokkam.halcyon_scm.documents d ON d.doc_id = e.source_doc_id
WHERE e.target_part_id = 'PRT-VGP-0007' AND e.candidate_part_id = 'PRT-TSR-0030'
