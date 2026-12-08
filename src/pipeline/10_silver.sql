-- B03 silver: cast, trim, conform and deduplicate. Quality rules R1-R13 (BACKEND_PLAN.md section 4.1).
-- Conform rules:
--   supplier_id = 'SUP-' || lpad(int(LIFNR) - 100000, 4, '0')   (SAP vendor number -> enterprise supplier ID)
--   PLM and QMS reference suppliers by CAGE; superseded CAGEs resolve through bronze_plm_cage_supersession.
--   program_id comes from the SAP WBS element (PS_PSP_PNR = '<program>.01') or the plant (WERKS).

CREATE OR REFRESH MATERIALIZED VIEW demo_calendar (
  demo_today DATE NOT NULL COMMENT 'The demo''s today. Every story date is an offset from it.',
  base_today DATE COMMENT 'The date the story was authored against.',
  shift_days INT COMMENT 'demo_today minus base_today, in days.',
  CONSTRAINT pk_demo_calendar PRIMARY KEY (demo_today)
)
COMMENT 'One row: the demo''s today. Use it instead of current_date() so numbers stay stable for a given landing.'
AS SELECT to_date(demo_today) AS demo_today, to_date(base_today) AS base_today, CAST(shift_days AS INT) AS shift_days
FROM bronze_registry;

-- Suppliers: latest vendor-master file wins per LIFNR; PLM-only suppliers added with an EXT- id.
CREATE OR REFRESH MATERIALIZED VIEW silver_suppliers (
  CONSTRAINT cage_and_duns_present EXPECT (cage_code IS NOT NULL AND duns IS NOT NULL)        -- R7 warn
)
COMMENT 'Conformed suppliers: SAP vendor master (latest file per vendor) plus suppliers approved only in PLM.'
AS
WITH v AS (
  SELECT *, to_date(regexp_extract(_source_file, '(\\d{8})\\.csv$', 1), 'yyyyMMdd') AS file_date
  FROM bronze_sap_vendors
  QUALIFY row_number() OVER (PARTITION BY trim(LIFNR) ORDER BY file_date DESC, _source_file DESC) = 1
)
SELECT concat('SUP-', lpad(CAST(CAST(trim(LIFNR) AS INT) - 100000 AS STRING), 4, '0')) AS supplier_id,
       trim(LIFNR) AS lifnr, trim(NAME1) AS supplier_name, trim(ZZCOMMODITY) AS commodity_focus,
       upper(trim(ZZCAGE)) AS cage_code, trim(ZZDUNS) AS duns, trim(ORT01) AS hq_city, trim(REGIO) AS hq_state,
       'USA' AS country, coalesce(ZZSMALLBUS, '') = 'X' AS small_business, coalesce(ZZAS9100, '') = 'X' AS as9100_certified,
       coalesce(ZZITAR, '') = 'X' AS itar_registered,
       CASE WHEN coalesce(SPERR, '') = 'X' THEN 'Blocked' ELSE 'Active' END AS status, 'SAP' AS source_system
FROM v
UNION ALL
SELECT concat('EXT-', upper(cage)), NULL, name, 'Inertial & GNC', upper(cage), NULL, NULL, NULL, 'USA',
       NULL, NULL, NULL, 'Approved (PLM only)', 'PLM'
FROM bronze_plm_external_suppliers;

CREATE OR REFRESH MATERIALIZED VIEW silver_cage_map
COMMENT 'CAGE code -> supplier_id, including superseded CAGEs still referenced in PLM.'
AS
SELECT cage_code AS cage, supplier_id, 'current' AS match_type FROM silver_suppliers
UNION ALL
SELECT upper(trim(s.old_cage)), sup.supplier_id, 'superseded'
FROM bronze_plm_cage_supersession s JOIN silver_suppliers sup ON sup.cage_code = upper(trim(s.new_cage));

CREATE OR REFRESH MATERIALIZED VIEW silver_programs
COMMENT 'Programs from SAP project definitions, with their plant.'
AS SELECT trim(PSPID) AS program_id, trim(POST1) AS description, trim(KUNNR_NAME) AS customer,
          trim(ZZCONTRACT_TYPE) AS contract_type, CAST(ZZCONTRACT_VALUE AS DOUBLE) AS contract_value_usd,
          trim(ZZPHASE) AS phase, trim(ZZSITE) AS site, trim(ZZPM_NAME) AS program_manager, trim(WERKS) AS plant
FROM bronze_sap_programs;

-- Parts: latest PLM item revision; primary source = preferred AVL entry; cost from SAP valuation.
CREATE OR REFRESH MATERIALIZED VIEW silver_parts (
  CONSTRAINT primary_cage_resolves EXPECT (primary_supplier_id IS NOT NULL),                  -- R8 warn
  CONSTRAINT avl_not_empty EXPECT (avl_count > 0) ON VIOLATION FAIL UPDATE                    -- R9 fail
)
COMMENT 'Conformed part master: PLM items with the primary approved source resolved to a supplier_id.'
AS
WITH i AS (
  SELECT *, try_element_at(filter(avl, a -> a.preferred), 1) AS primary_avl
  FROM bronze_plm_items
  QUALIFY row_number() OVER (PARTITION BY item_id ORDER BY last_modified DESC, _ingested_at DESC) = 1
),
cost AS (SELECT upper(trim(MATNR)) AS matnr, max(CAST(STPRS AS DOUBLE)) AS unit_cost FROM bronze_sap_material GROUP BY 1)
SELECT i.item_id AS part_id, i.owning_program AS program_id, upper(trim(i.part_number)) AS part_number,
       i.object_name AS nomenclature, i.commodity, m.supplier_id AS primary_supplier_id,
       upper(trim(i.primary_avl.mfr_part_number)) AS supplier_part_number, i.lead_time_wk AS lead_time_weeks,
       size(i.avl) = 1 AS single_source, i.lead_time_wk >= 26 AS long_lead, c.unit_cost AS unit_cost_usd,
       i.nsn, i.scd_ref AS scd_number, i.export_control, size(i.avl) AS avl_count,
       upper(trim(i.primary_avl.cage)) AS primary_cage, m.match_type AS cage_match_type
FROM i
LEFT JOIN silver_cage_map m ON m.cage = upper(trim(i.primary_avl.cage))
LEFT JOIN cost c ON c.matnr = upper(trim(i.part_number));

-- PO lines: trim and dedup on (EBELN, EBELP), keeping the first file that delivered the line.
CREATE TEMPORARY VIEW po_lines_landed AS
SELECT trim(EBELN) AS ebeln, trim(EBELP) AS ebelp, upper(trim(MATNR)) AS matnr, trim(LIFNR) AS lifnr,
       trim(PS_PSP_PNR) AS wbs, MENGE, NETPR, BEDAT, EINDT, ZZ_REV_EINDT, ZZ_STATUS, TXZ01, _source_file, _ingested_at,
       row_number() OVER (PARTITION BY trim(EBELN), trim(EBELP) ORDER BY _source_file, _ingested_at) AS copy_no
FROM bronze_sap_po;

CREATE OR REFRESH MATERIALIZED VIEW silver_po_lines (
  CONSTRAINT promise_date_present EXPECT (promise_date IS NOT NULL) ON VIOLATION DROP ROW,    -- R1
  CONSTRAINT quantity_positive EXPECT (quantity > 0) ON VIOLATION DROP ROW,                   -- R2
  CONSTRAINT supplier_known EXPECT (supplier_known),                                          -- R4 warn
  CONSTRAINT part_known EXPECT (part_known)                                                   -- R5 warn
)
COMMENT 'Cleaned SAP PO lines: one row per PO line, typed and conformed. Bad lines are in quarantine.'
AS
SELECT l.ebeln AS po_number, CAST(l.ebelp AS INT) AS po_line,
       concat(l.ebeln, '-', CAST(CAST(l.ebelp AS INT) AS STRING)) AS po_line_id,
       split(l.wbs, '\\.')[0] AS program_id, p.part_id, l.matnr AS part_number,
       concat('SUP-', lpad(CAST(CAST(l.lifnr AS INT) - 100000 AS STRING), 4, '0')) AS supplier_id,
       CAST(l.MENGE AS INT) AS quantity, CAST(l.NETPR AS DOUBLE) AS unit_price_usd,
       to_date(l.BEDAT, 'yyyyMMdd') AS order_date, to_date(nullif(trim(l.EINDT), ''), 'yyyyMMdd') AS promise_date,
       to_date(nullif(trim(l.ZZ_REV_EINDT), ''), 'yyyyMMdd') AS revised_promise_date,
       nullif(trim(l.ZZ_STATUS), '') AS status_text, trim(l.TXZ01) AS line_text, l._source_file,
       s.supplier_id IS NOT NULL AS supplier_known, p.part_id IS NOT NULL AS part_known
FROM po_lines_landed l
LEFT JOIN silver_suppliers s ON s.lifnr = l.lifnr
LEFT JOIN silver_parts p ON p.part_number = l.matnr
WHERE l.copy_no = 1;

-- Goods receipts: dedup on material document; must match a landed PO line.
CREATE OR REFRESH MATERIALIZED VIEW silver_receipts (
  CONSTRAINT receipt_matches_po EXPECT (matches_po) ON VIOLATION DROP ROW                     -- R6
)
COMMENT 'Cleaned SAP goods receipts (movement 101), one row per material document, matched to a PO line.'
AS
WITH g AS (
  SELECT trim(MBLNR) AS mblnr, trim(EBELN) AS ebeln, CAST(trim(EBELP) AS INT) AS po_line,
         to_date(trim(BUDAT), 'yyyyMMdd') AS receipt_date, CAST(MENGE AS INT) AS quantity, _source_file
  FROM bronze_sap_gr
  QUALIFY row_number() OVER (PARTITION BY trim(MBLNR) ORDER BY _ingested_at, _source_file) = 1
)
SELECT g.*, concat(g.ebeln, '-', CAST(g.po_line AS STRING)) AS po_line_id, k.po_line_id IS NOT NULL AS matches_po
FROM g
LEFT JOIN (SELECT DISTINCT concat(ebeln, '-', CAST(CAST(ebelp AS INT) AS STRING)) AS po_line_id FROM po_lines_landed) k
  ON k.po_line_id = concat(g.ebeln, '-', CAST(g.po_line AS STRING));

-- Inventory: latest stock snapshot, reservations rolled up per stock location.
CREATE OR REFRESH MATERIALIZED VIEW silver_inventory (
  CONSTRAINT qty_on_hand_non_negative EXPECT (qty_on_hand >= 0) ON VIOLATION DROP ROW          -- R10
)
COMMENT 'Stock on hand per material, plant and storage location, with reserved quantity, work order and need date.'
AS
WITH s AS (
  SELECT upper(trim(MATNR)) AS matnr, trim(WERKS) AS werks, trim(LGORT) AS lgort, CAST(LABST AS INT) AS qty_on_hand,
         to_date(regexp_extract(_source_file, '(\\d{8})\\.csv$', 1), 'yyyyMMdd') AS snapshot_date
  FROM bronze_sap_stock
  QUALIFY dense_rank() OVER (ORDER BY to_date(regexp_extract(_source_file, '(\\d{8})\\.csv$', 1), 'yyyyMMdd') DESC) = 1
),
r AS (
  SELECT upper(trim(MATNR)) AS matnr, trim(WERKS) AS werks, trim(LGORT) AS lgort, sum(CAST(BDMNG AS INT)) AS qty_allocated,
         max(trim(AUFNR)) AS allocated_wo, min(to_date(trim(BDTER), 'yyyyMMdd')) AS need_date
  FROM bronze_sap_reservations
  WHERE to_date(regexp_extract(_source_file, '(\\d{8})\\.csv$', 1), 'yyyyMMdd') =
        (SELECT max(to_date(regexp_extract(_source_file, '(\\d{8})\\.csv$', 1), 'yyyyMMdd')) FROM bronze_sap_reservations)
  GROUP BY 1, 2, 3
)
SELECT s.*, coalesce(r.qty_allocated, 0) AS qty_allocated, r.allocated_wo, r.need_date
FROM s LEFT JOIN r ON r.matnr = s.matnr AND r.werks = s.werks AND r.lgort = s.lgort;

-- Schedule (P6): latest export only.
CREATE OR REFRESH MATERIALIZED VIEW silver_p6_activities
COMMENT 'P6 activities from the latest schedule export: milestones, work orders and material receipts.'
AS
WITH e AS (
  SELECT *, to_date(regexp_extract(_source_file, '(\\d{8})\\.xml$', 1), 'yyyyMMdd') AS export_date FROM bronze_p6_export
  QUALIFY row_number() OVER (PARTITION BY _source_file ORDER BY _ingested_at DESC) = 1  -- a re-delivered export replaces the earlier copy
),
a AS (SELECT export_date, explode(Activities.Activity) AS x FROM e WHERE export_date = (SELECT max(export_date) FROM e))
SELECT x._Id AS activity_id, x._Type AS activity_type, x._WBS AS program_id, x.Name AS activity_name,
       CAST(regexp_replace(x.Duration, 'd$', '') AS INT) AS duration_days,
       to_date(substr(x.PlannedStart, 1, 10)) AS planned_start, to_date(substr(x.PlannedFinish, 1, 10)) AS planned_finish,
       to_date(substr(x.TargetFinish, 1, 10)) AS target_finish,
       try_element_at(filter(x.UDF, u -> u._Name = 'SourceSelectionFactor'), 1)._VALUE AS source_selection_factor,
       try_element_at(filter(x.UDF, u -> u._Name = 'Description'), 1)._VALUE AS description, export_date
FROM a;

CREATE OR REFRESH MATERIALIZED VIEW silver_p6_relationships (
  CONSTRAINT both_activities_exist EXPECT (pred_type IS NOT NULL AND succ_type IS NOT NULL) ON VIOLATION FAIL UPDATE  -- R11
)
COMMENT 'P6 logic links from the latest schedule export, with the activity type at each end.'
AS
WITH e AS (
  SELECT *, to_date(regexp_extract(_source_file, '(\\d{8})\\.xml$', 1), 'yyyyMMdd') AS export_date FROM bronze_p6_export
  QUALIFY row_number() OVER (PARTITION BY _source_file ORDER BY _ingested_at DESC) = 1  -- a re-delivered export replaces the earlier copy
),
r AS (SELECT explode(Relationships.Relationship) AS x FROM e WHERE export_date = (SELECT max(export_date) FROM e))
SELECT r.x._Predecessor AS predecessor, r.x._Successor AS successor, r.x._Type AS link_type,
       CAST(regexp_replace(r.x._Lag, 'd$', '') AS INT) AS lag_days, p.activity_type AS pred_type, s.activity_type AS succ_type
FROM r
LEFT JOIN silver_p6_activities p ON p.activity_id = r.x._Predecessor
LEFT JOIN silver_p6_activities s ON s.activity_id = r.x._Successor;

-- Supplier messages: raw text plus the portal vendor; extraction fields are added in B05.
CREATE OR REFRESH MATERIALIZED VIEW silver_messages (
  CONSTRAINT body_and_time_present EXPECT (body IS NOT NULL AND received_at IS NOT NULL) ON VIOLATION DROP ROW  -- R12
)
COMMENT 'Supplier portal and inbox messages, one row per message.'
AS SELECT message_id AS email_id, to_timestamp(received_at) AS received_at, `from`.name AS from_name,
          `from`.address AS from_address,
          CASE WHEN portal_vendor_lifnr IS NOT NULL
               THEN concat('SUP-', lpad(CAST(CAST(portal_vendor_lifnr AS INT) - 100000 AS STRING), 4, '0')) END AS supplier_id,
          channel, subject, body_text AS body, attachments, _source_file
FROM bronze_portal_messages
QUALIFY row_number() OVER (PARTITION BY message_id ORDER BY _ingested_at DESC) = 1;

-- Meridian (simulated Open Sharing): one row per DUNS per as_of, latest as_of kept.
CREATE OR REFRESH MATERIALIZED VIEW silver_meridian_financial_risk (
  CONSTRAINT one_row_per_duns_as_of EXPECT (rows_for_key = 1) ON VIOLATION FAIL UPDATE                       -- R13
)
COMMENT 'Meridian financial stress scores (simulated Open Sharing feed), all deliveries.'
AS SELECT duns, legal_name, CAST(financial_stress_class AS INT) AS financial_stress_class,
          CAST(failure_score_percentile AS INT) AS failure_score_percentile, CAST(paydex AS INT) AS paydex, risk_trend,
          CAST(as_of_date AS DATE) AS as_of_date, count(*) OVER (PARTITION BY duns, as_of_date) AS rows_for_key
FROM bronze_meridian_financial_risk;

CREATE OR REFRESH MATERIALIZED VIEW silver_meridian_firmographics (
  CONSTRAINT one_row_per_duns_delivery EXPECT (rows_for_key = 1) ON VIOLATION FAIL UPDATE                    -- R13
)
COMMENT 'Meridian firmographics (simulated Open Sharing feed), all deliveries.'
AS SELECT duns, legal_name, CAST(employees AS INT) AS employees, CAST(annual_revenue_usd AS DOUBLE) AS annual_revenue_usd,
          CAST(years_in_business AS INT) AS years_in_business, ownership, CAST(defense_revenue_pct AS DOUBLE) AS defense_revenue_pct,
          hq_state, _source_file, count(*) OVER (PARTITION BY duns, _source_file) AS rows_for_key
FROM bronze_meridian_firmographics;
