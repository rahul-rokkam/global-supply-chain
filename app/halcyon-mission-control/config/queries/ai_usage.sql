-- GENERATED from config/queries.src/ai_usage.sql for rahul_rokkam.halcyon_scm_v2. Edit the source.
-- AI Gateway usage tracking for the models the backend calls (B10): published by the semantics task from
-- system.serving.endpoint_usage for this workspace and the backend identity.
SELECT endpoint_name, requests, input_tokens, output_tokens, CAST(last_request AS STRING) AS last_request, window_days
FROM rahul_rokkam.halcyon_scm_v2.ai_gateway_usage ORDER BY endpoint_name
