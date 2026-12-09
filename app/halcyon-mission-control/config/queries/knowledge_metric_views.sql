-- GENERATED from config/queries.src/knowledge_metric_views.sql for rahul_rokkam.halcyon_scm_v2. Edit the source.
-- Metric view measures and dimensions with their definitions and owners (B07, published by the semantics task).
SELECT metric_view AS name, concat('rahul_rokkam.halcyon_scm_v2.', metric_view) AS fqn, owner, view_comment, kind, name AS field, expr, comment
FROM rahul_rokkam.halcyon_scm_v2.metric_view_fields ORDER BY metric_view, kind DESC, field
