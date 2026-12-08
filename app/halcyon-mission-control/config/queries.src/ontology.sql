-- Ontology generated from Unity Catalog keys (B07): entities and relationships in one result (kind = entity | relationship).
SELECT 'entity' AS kind, entity AS from_entity, CAST(NULL AS STRING) AS to_entity, table_name, CAST(NULL AS STRING) AS join_key, table_type
FROM {{catalog}}.{{schema}}.ontology_entities
UNION ALL
SELECT 'relationship', from_entity, to_entity, from_table, join_key, to_table
FROM {{catalog}}.{{schema}}.ontology_relationships
ORDER BY 1, 2, 3
