-- Table comments, business owner and tags from Unity Catalog (B07), for the "Knowledge used" popup.
SELECT t.table_name, t.comment,
  (SELECT max(g.tag_value) FROM {{catalog}}.information_schema.table_tags g
    WHERE g.schema_name = '{{schema}}' AND g.table_name = t.table_name AND g.tag_name = 'business_owner') AS owner,
  (SELECT concat_ws(' · ', sort_array(collect_list(CASE WHEN g.tag_value = 'true' THEN g.tag_name ELSE concat(g.tag_name, ' = ', g.tag_value) END)))
     FROM {{catalog}}.information_schema.table_tags g
    WHERE g.schema_name = '{{schema}}' AND g.table_name = t.table_name
      AND g.tag_name IN ('certified', 'ai_generated', 'export_control', 'export_regime', 'system_of_record', 'external', 'open_sharing')) AS tags
FROM {{catalog}}.information_schema.tables t
WHERE t.table_schema = '{{schema}}' AND t.table_name NOT LIKE 'bronze_%' AND t.table_name NOT LIKE 'silver_%'
  AND t.table_name NOT LIKE 'ai_%' AND t.table_name NOT LIKE 'eq_%' AND t.table_name NOT LIKE 'eval_%' AND t.table_name NOT LIKE '\\_\\_%'
ORDER BY t.table_name
