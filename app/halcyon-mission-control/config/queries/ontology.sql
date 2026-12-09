-- GENERATED from config/queries.src/ontology.sql for rahul_rokkam.halcyon_scm_v2. Edit the source.
-- Ontology generated from Unity Catalog keys (B07): entities and relationships in one result (kind = entity | relationship).
SELECT 'entity' AS kind, entity AS from_entity, CAST(NULL AS STRING) AS to_entity, table_name, CAST(NULL AS STRING) AS join_key, table_type
FROM rahul_rokkam.halcyon_scm_v2.ontology_entities
UNION ALL
SELECT 'relationship', from_entity, to_entity, from_table, join_key, to_table
FROM rahul_rokkam.halcyon_scm_v2.ontology_relationships
ORDER BY 1, 2, 3
