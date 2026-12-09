-- B03 data quality: nothing disappears silently. Every row a DROP rule or the dedup removes lands here with a
-- reason, and every SAP file is reconciled against the control totals the source sent with it (R14).

CREATE OR REFRESH MATERIALIZED VIEW quarantine
COMMENT 'Rows kept out of silver, with the rule that removed them. One row per rejected source record.'
AS
SELECT 'sap_po' AS source, concat(ebeln, '-', ebelp) AS record_key, 'duplicate_resent_line' AS reason,
       concat('copy ', copy_no, ' of the line; first delivered earlier') AS detail, _source_file
FROM po_lines_landed WHERE copy_no > 1
UNION ALL
SELECT 'sap_po', concat(ebeln, '-', ebelp), 'missing_promise_date', 'EINDT empty', _source_file
FROM po_lines_landed WHERE copy_no = 1 AND nullif(trim(EINDT), '') IS NULL
UNION ALL
SELECT 'sap_po', concat(ebeln, '-', ebelp), 'non_positive_quantity', concat('MENGE = ', MENGE), _source_file
FROM po_lines_landed WHERE copy_no = 1 AND nullif(trim(EINDT), '') IS NOT NULL AND CAST(MENGE AS INT) <= 0
UNION ALL
SELECT 'sap_gr', trim(g.MBLNR), 'receipt_without_po_line', concat('PO ', trim(g.EBELN), ' line ', trim(g.EBELP), ' not in any PO file'),
       g._source_file
FROM bronze_sap_gr g
LEFT ANTI JOIN po_lines_landed l ON l.ebeln = trim(g.EBELN) AND CAST(l.ebelp AS INT) = CAST(trim(g.EBELP) AS INT)
UNION ALL
SELECT 'sap_stock', concat(trim(WERKS), '/', upper(trim(MATNR)), '/', trim(LGORT)), 'negative_quantity_on_hand',
       concat('LABST = ', LABST), _source_file
FROM bronze_sap_stock WHERE CAST(LABST AS INT) < 0
UNION ALL
SELECT 'portal', message_id, 'missing_body_or_time', 'body_text or received_at empty', _source_file
FROM bronze_portal_messages WHERE body_text IS NULL OR received_at IS NULL;

CREATE OR REFRESH MATERIALIZED VIEW recon_sap_files (
  CONSTRAINT reconciled EXPECT (status = 'RECONCILED')                                          -- R14 warn
)
COMMENT 'SAP PO and goods-receipt files vs the control totals sent with them, per month. BREAK = rows or quantity missing.'
AS
WITH landed AS (
  SELECT 'EKPO' AS feed, regexp_extract(_source_file, '/sap/po/(\\d{6})/', 1) AS period, count(*) AS landed_records,
         sum(CAST(MENGE AS DOUBLE)) AS landed_qty
  FROM bronze_sap_po GROUP BY 1, 2
  UNION ALL
  SELECT 'MSEG', regexp_extract(_source_file, '/sap/gr/(\\d{6})/', 1), count(*), sum(CAST(MENGE AS DOUBLE))
  FROM bronze_sap_gr GROUP BY 1, 2
),
ctl AS (
  SELECT 'EKPO' AS feed, regexp_extract(_source_file, '/sap/po/(\\d{6})/', 1) AS period, file AS files,
         CAST(record_count AS BIGINT) AS control_records, CAST(control_total_qty AS DOUBLE) AS control_qty
  FROM bronze_sap_po_manifest
  UNION ALL
  SELECT 'MSEG', regexp_extract(_source_file, '/sap/gr/(\\d{6})/', 1), file, CAST(record_count AS BIGINT),
         CAST(control_total_qty AS DOUBLE)
  FROM bronze_sap_gr_manifest
)
SELECT c.feed, c.period, c.files, c.control_records, coalesce(l.landed_records, 0) AS landed_records,
       c.control_qty, coalesce(l.landed_qty, 0) AS landed_qty,
       c.control_records - coalesce(l.landed_records, 0) AS missing_records,
       CASE WHEN c.control_records = coalesce(l.landed_records, 0) AND c.control_qty = coalesce(l.landed_qty, 0)
            THEN 'RECONCILED' ELSE 'BREAK' END AS status
FROM ctl c LEFT JOIN landed l ON l.feed = c.feed AND l.period = c.period;
