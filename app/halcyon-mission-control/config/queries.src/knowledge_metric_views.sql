-- Metric view measures and dimensions with their definitions and owners (B07, published by the semantics task).
SELECT metric_view AS name, concat('{{catalog}}.{{schema}}.', metric_view) AS fqn, owner, view_comment, kind, name AS field, expr, comment
FROM {{catalog}}.{{schema}}.metric_view_fields ORDER BY metric_view, kind DESC, field
