-- GENERATED from config/queries.src/inbox.sql for rahul_rokkam.halcyon_scm_v2. Edit the source.
-- Supplier notices with ai_extract fields
SELECT email_id, CAST(received_at AS STRING) AS received_at, from_name, from_address, subject, body, category, priority,
  x_part_number, x_po_number, CAST(x_original_date AS STRING) AS x_original_date, CAST(x_revised_date AS STRING) AS x_revised_date,
  x_delay_days, x_root_cause, x_expedite_possible, x_confidence
FROM rahul_rokkam.halcyon_scm_v2.supplier_emails ORDER BY received_at DESC
