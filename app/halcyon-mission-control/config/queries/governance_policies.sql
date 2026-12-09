-- GENERATED from config/queries.src/governance_policies.sql for rahul_rokkam.halcyon_scm_v2. Edit the source.
-- Unity Catalog policies in effect on the app's tables (B10, from B08): column masks and row filters with their rules.
SELECT 'Column mask' AS kind, m.table_name, m.column_name AS target, m.mask_name AS policy, r.comment AS rule
FROM rahul_rokkam.information_schema.column_masks m
LEFT JOIN rahul_rokkam.information_schema.routines r
  ON concat(r.routine_catalog, '.', r.routine_schema, '.', r.routine_name) = m.mask_name
WHERE m.table_schema = 'halcyon_scm_v2'
UNION ALL
SELECT 'Row filter', f.table_name, f.target_columns, f.filter_name, r.comment
FROM rahul_rokkam.information_schema.row_filters f
LEFT JOIN rahul_rokkam.information_schema.routines r
  ON concat(r.routine_catalog, '.', r.routine_schema, '.', r.routine_name) = f.filter_name
WHERE f.table_schema = 'halcyon_scm_v2'
UNION ALL
SELECT 'Tag', table_name, column_name, concat(tag_name, ' = ', tag_value), 'Export-controlled (ITAR) data; text is masked for identities that are not ITAR US persons.'
FROM rahul_rokkam.information_schema.column_tags WHERE schema_name = 'halcyon_scm_v2' AND tag_name = 'export_regime'
ORDER BY 1, 2, 3
