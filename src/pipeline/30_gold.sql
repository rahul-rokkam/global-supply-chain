-- B03 gold: the data contract (BACKEND_PLAN.md section 2). Same table names, columns and types as halcyon_scm,
-- so the app queries and Genie keep working. Keys are declared here, so every refresh keeps them (they are
-- informational: not enforced). Derived columns that used to be generated are now computed:
--   po_lines.on_time / days_late / status from goods receipts; inventory_index.transferable from the 120-day rule;
--   parts_master.single_source from the approved vendor list; long_lead from lead time.
-- Not built here: milestone_impact (B04), part_spec_extract (B05), part_equivalence* (B06), ontology_* and the
-- metric view (B07). supplier_emails extraction fields are NULL until B05.

CREATE OR REFRESH MATERIALIZED VIEW programs (
  program_id STRING NOT NULL, program_name STRING, customer STRING, contract_type STRING, contract_value_usd BIGINT,
  phase STRING, site STRING, program_manager STRING, description STRING,
  CONSTRAINT pk_programs PRIMARY KEY (program_id)
)
COMMENT 'HDS programs and contracts (synthetic). Source: SAP PS project definitions.'
AS SELECT program_id, program_id AS program_name, customer, contract_type, CAST(contract_value_usd AS BIGINT) AS contract_value_usd,
          phase, site, program_manager, description
FROM silver_programs;

CREATE OR REFRESH MATERIALIZED VIEW suppliers (
  supplier_id STRING NOT NULL, supplier_name STRING, commodity_focus STRING, cage_code STRING, duns STRING,
  hq_city STRING, hq_state STRING, country STRING, small_business BOOLEAN, as9100_certified BOOLEAN,
  itar_registered BOOLEAN, status STRING,
  CONSTRAINT pk_suppliers PRIMARY KEY (supplier_id)
)
COMMENT 'Approved suppliers with CAGE and DUNS identifiers. Source: SAP vendor master, plus PLM-only suppliers (EXT-).'
AS SELECT supplier_id, supplier_name, commodity_focus, cage_code, duns, hq_city, hq_state, country, small_business,
          as9100_certified, itar_registered, status
FROM silver_suppliers;

CREATE OR REFRESH MATERIALIZED VIEW parts_master (
  part_id STRING NOT NULL, program_id STRING, part_number STRING, nomenclature STRING, commodity STRING,
  primary_supplier_id STRING, supplier_part_number STRING, lead_time_weeks BIGINT, single_source BOOLEAN,
  long_lead BOOLEAN, unit_cost_usd DOUBLE, nsn STRING, scd_number STRING, export_control STRING,
  CONSTRAINT pk_parts PRIMARY KEY (part_id),
  CONSTRAINT fk_parts_program FOREIGN KEY (program_id) REFERENCES ${catalog}.${schema}.programs,
  CONSTRAINT fk_parts_supplier FOREIGN KEY (primary_supplier_id) REFERENCES ${catalog}.${schema}.suppliers
)
COMMENT 'PLM part master: part numbers, nomenclature, NSN, SCD, lead time, sourcing flags. Source: Teamcenter + SAP valuation.'
AS SELECT part_id, program_id, part_number, nomenclature, commodity, primary_supplier_id, supplier_part_number,
          CAST(lead_time_weeks AS BIGINT) AS lead_time_weeks, single_source, long_lead, unit_cost_usd, nsn, scd_number, export_control
FROM silver_parts;

CREATE OR REFRESH MATERIALIZED VIEW po_lines (
  po_number STRING, po_line BIGINT, program_id STRING, part_id STRING, supplier_id STRING, quantity BIGINT,
  unit_price_usd DOUBLE, order_date DATE, promise_date DATE, revised_promise_date DATE, receipt_date DATE,
  days_late DOUBLE, on_time BOOLEAN, status STRING, line_text STRING, po_line_id STRING NOT NULL,
  CONSTRAINT pk_po_lines PRIMARY KEY (po_line_id),
  CONSTRAINT fk_po_part FOREIGN KEY (part_id) REFERENCES ${catalog}.${schema}.parts_master,
  CONSTRAINT fk_po_supplier FOREIGN KEY (supplier_id) REFERENCES ${catalog}.${schema}.suppliers,
  CONSTRAINT fk_po_program FOREIGN KEY (program_id) REFERENCES ${catalog}.${schema}.programs
)
COMMENT 'ERP purchase order lines with promise, revised and receipt dates. Source: SAP EKPO + MSEG; on_time and days_late computed from receipts.'
AS
WITH r AS (SELECT po_line_id, min(receipt_date) AS receipt_date FROM silver_receipts GROUP BY po_line_id)
SELECT l.po_number, CAST(l.po_line AS BIGINT) AS po_line, l.program_id, l.part_id, l.supplier_id,
       CAST(l.quantity AS BIGINT) AS quantity, l.unit_price_usd, l.order_date, l.promise_date, l.revised_promise_date,
       r.receipt_date,
       CAST(CASE WHEN r.receipt_date IS NOT NULL THEN greatest(datediff(r.receipt_date, l.promise_date), 0) END AS DOUBLE) AS days_late,
       CASE WHEN r.receipt_date IS NOT NULL THEN r.receipt_date <= l.promise_date END AS on_time,
       coalesce(l.status_text, CASE WHEN r.receipt_date IS NULL THEN 'Open' ELSE 'Received' END) AS status,
       l.line_text, l.po_line_id
FROM silver_po_lines l LEFT JOIN r ON r.po_line_id = l.po_line_id;

CREATE OR REFRESH MATERIALIZED VIEW quality_escapes (
  escape_id STRING NOT NULL, supplier_id STRING, part_id STRING, program_id STRING, detected_date DATE,
  severity STRING, description STRING, disposition STRING,
  CONSTRAINT pk_quality_escapes PRIMARY KEY (escape_id),
  CONSTRAINT fk_qe_supplier FOREIGN KEY (supplier_id) REFERENCES ${catalog}.${schema}.suppliers
)
COMMENT 'QMS supplier quality escapes. Source: QMS NCRs; supplier resolved from CAGE.'
AS SELECT trim(q.NCR_NO) AS escape_id, m.supplier_id, p.part_id, trim(q.PROGRAM) AS program_id,
          to_date(trim(q.DETECTED_ON)) AS detected_date, trim(q.SEVERITY) AS severity, trim(q.DESCRIPTION) AS description,
          trim(q.DISPOSITION) AS disposition
FROM bronze_qms_ncr q
LEFT JOIN silver_cage_map m ON m.cage = upper(trim(q.SUPPLIER_CAGE))
LEFT JOIN silver_parts p ON p.part_number = upper(trim(q.PART))
QUALIFY row_number() OVER (PARTITION BY trim(q.NCR_NO) ORDER BY q._ingested_at DESC) = 1;

CREATE OR REFRESH MATERIALIZED VIEW inventory_index (
  inventory_id STRING NOT NULL, program_id STRING, site STRING, part_id STRING, part_number STRING, nomenclature STRING,
  supplier_id STRING, qty_on_hand BIGINT, qty_allocated BIGINT, unit_cost_usd DOUBLE, allocated_wo STRING,
  need_date DATE, transferable BOOLEAN, storage_location STRING,
  CONSTRAINT pk_inventory PRIMARY KEY (inventory_id),
  CONSTRAINT fk_inv_part FOREIGN KEY (part_id) REFERENCES ${catalog}.${schema}.parts_master,
  CONSTRAINT fk_inv_program FOREIGN KEY (program_id) REFERENCES ${catalog}.${schema}.programs
)
COMMENT 'Enterprise inventory by program and site. transferable = stock on hand that no reservation needs within 120 days of demo_today. Cross-program fields are governed by program-boundary policy.'
AS SELECT concat('INV-', i.werks, '-', i.matnr, '-', i.lgort) AS inventory_id, pr.program_id, pr.site, p.part_id,
          p.part_number, p.nomenclature, p.primary_supplier_id AS supplier_id, CAST(i.qty_on_hand AS BIGINT) AS qty_on_hand,
          CAST(i.qty_allocated AS BIGINT) AS qty_allocated, p.unit_cost_usd, i.allocated_wo, i.need_date,
          i.qty_on_hand > 0 AND (i.need_date IS NULL OR i.need_date > date_add(c.demo_today, 120)) AS transferable,
          i.lgort AS storage_location
FROM silver_inventory i
JOIN silver_programs pr ON pr.plant = i.werks
LEFT JOIN silver_parts p ON p.part_number = i.matnr
CROSS JOIN demo_calendar c;

CREATE OR REFRESH MATERIALIZED VIEW milestones (
  milestone_id STRING NOT NULL, program_id STRING, milestone_name STRING, due_date DATE,
  source_selection_factor STRING, description STRING,
  CONSTRAINT pk_milestones PRIMARY KEY (milestone_id),
  CONSTRAINT fk_ms_program FOREIGN KEY (program_id) REFERENCES ${catalog}.${schema}.programs
)
COMMENT 'Integrated master schedule milestones. Source: Primavera P6 (finish milestones).'
AS SELECT activity_id AS milestone_id, program_id, activity_name AS milestone_name, target_finish AS due_date,
          source_selection_factor, description
FROM silver_p6_activities WHERE activity_type = 'FinishMilestone';

CREATE OR REFRESH MATERIALIZED VIEW assemblies (
  assembly_id STRING NOT NULL, program_id STRING, assembly_name STRING, parent_assembly_id STRING,
  CONSTRAINT pk_assemblies PRIMARY KEY (assembly_id)
)
COMMENT 'Deliverable assembly structure. Source: Teamcenter EBOM.'
AS SELECT assembly_id, owning_program AS program_id, assembly_name, parent_assembly_id
FROM bronze_plm_bom QUALIFY row_number() OVER (PARTITION BY assembly_id ORDER BY _ingested_at DESC) = 1;

CREATE OR REFRESH MATERIALIZED VIEW work_orders (
  wo_id STRING NOT NULL, program_id STRING, assembly_id STRING, wo_type STRING, description STRING,
  duration_days BIGINT, planned_start DATE, planned_finish DATE, status STRING,
  CONSTRAINT pk_work_orders PRIMARY KEY (wo_id),
  CONSTRAINT fk_wo_assembly FOREIGN KEY (assembly_id) REFERENCES ${catalog}.${schema}.assemblies,
  CONSTRAINT fk_wo_program FOREIGN KEY (program_id) REFERENCES ${catalog}.${schema}.programs
)
COMMENT 'MES work orders: the Lot 1 build and other programs. Source: MES (latest file).'
AS
WITH w AS (SELECT *, to_date(regexp_extract(_source_file, '(\\d{8})\\.csv$', 1), 'yyyyMMdd') AS file_date FROM bronze_mes_work_orders)
SELECT trim(WO_NO) AS wo_id, trim(PROGRAM) AS program_id, nullif(trim(ASSY), '') AS assembly_id, trim(WO_TYPE) AS wo_type,
       trim(`DESC`) AS description, CAST(DUR_D AS BIGINT) AS duration_days, to_date(PLAN_START) AS planned_start,
       to_date(PLAN_END) AS planned_finish, trim(STATUS) AS status
FROM w WHERE file_date = (SELECT max(file_date) FROM w);

CREATE OR REFRESH MATERIALIZED VIEW wo_materials (
  wo_id STRING, part_id STRING, qty_required BIGINT, material_status STRING,
  CONSTRAINT fk_wom_wo FOREIGN KEY (wo_id) REFERENCES ${catalog}.${schema}.work_orders,
  CONSTRAINT fk_wom_part FOREIGN KEY (part_id) REFERENCES ${catalog}.${schema}.parts_master
)
COMMENT 'Material requirements by work order. Source: MES (latest file); part resolved from part number.'
AS
WITH m AS (SELECT *, to_date(regexp_extract(_source_file, '(\\d{8})\\.csv$', 1), 'yyyyMMdd') AS file_date FROM bronze_mes_materials)
SELECT trim(m.WO_NO) AS wo_id, p.part_id, CAST(m.QTY_REQ AS BIGINT) AS qty_required, trim(m.MAT_STATUS) AS material_status
FROM m LEFT JOIN silver_parts p ON p.part_number = upper(trim(m.PART))
WHERE m.file_date = (SELECT max(file_date) FROM m);

CREATE OR REFRESH MATERIALIZED VIEW schedule_dependencies
COMMENT 'IMS logic links from PO receipts through work orders to milestones. Source: Primavera P6 relationships.'
AS SELECT predecessor, successor,
          CASE WHEN pred_type = 'MaterialReceipt' THEN 'Material receipt'
               WHEN succ_type = 'FinishMilestone' THEN 'Milestone'
               WHEN link_type = 'FS' THEN 'Finish-to-start'
               WHEN link_type = 'SS' THEN 'Start-to-start' ELSE link_type END AS dep_type,
          CAST(lag_days AS BIGINT) AS lag_days
FROM silver_p6_relationships;

CREATE OR REFRESH MATERIALIZED VIEW supplier_emails (
  email_id STRING NOT NULL, received_at TIMESTAMP, from_name STRING, from_address STRING, supplier_id STRING,
  subject STRING, body STRING, category STRING, priority STRING, x_part_number STRING, x_po_number STRING,
  x_original_date DATE, x_revised_date DATE, x_delay_days DOUBLE, x_root_cause STRING, x_expedite_possible STRING,
  x_confidence DOUBLE,
  CONSTRAINT pk_supplier_emails PRIMARY KEY (email_id),
  CONSTRAINT fk_em_supplier FOREIGN KEY (supplier_id) REFERENCES ${catalog}.${schema}.suppliers
)
COMMENT 'Supplier notices from the portal and inbox. Extraction fields (category, priority, x_*) are filled by AI in B05; NULL until then.'
AS SELECT email_id, received_at, from_name, from_address, supplier_id, subject, body,
          CAST(NULL AS STRING) AS category, CAST(NULL AS STRING) AS priority, CAST(NULL AS STRING) AS x_part_number,
          CAST(NULL AS STRING) AS x_po_number, CAST(NULL AS DATE) AS x_original_date, CAST(NULL AS DATE) AS x_revised_date,
          CAST(NULL AS DOUBLE) AS x_delay_days, CAST(NULL AS STRING) AS x_root_cause, CAST(NULL AS STRING) AS x_expedite_possible,
          CAST(NULL AS DOUBLE) AS x_confidence
FROM silver_messages;

CREATE OR REFRESH MATERIALIZED VIEW documents (
  doc_id STRING NOT NULL, doc_type STRING, program_id STRING, part_id STRING, source_system STRING, title STRING,
  file_path STRING, text STRING,
  CONSTRAINT pk_documents PRIMARY KEY (doc_id)
)
COMMENT 'Unstructured documents: datasheets, ECNs, FAIRs, receiving records, delay notices (PDFs in the landing volume) and PO line text that cites a source control drawing. PDF text is filled by document parsing in B05.'
AS
SELECT doc_id, doc_type, program_id, part_id, source_system, title, file_path, CAST(NULL AS STRING) AS text
FROM bronze_plm_documents QUALIFY row_number() OVER (PARTITION BY doc_id ORDER BY _ingested_at DESC) = 1
UNION ALL
SELECT concat('DOC-PO-', substr(po_number, 6)) AS doc_id, 'Purchase order line text' AS doc_type, program_id, part_id,
       'ERP (SAP S/4HANA MM)' AS source_system, concat('PO ', po_number, ' line ', CAST(po_line AS STRING)) AS title,
       CAST(NULL AS STRING) AS file_path, line_text AS text
FROM silver_po_lines WHERE line_text LIKE '%SCD %' AND po_line = 10;

CREATE OR REFRESH MATERIALIZED VIEW meridian_supplier_financial_risk (
  duns STRING NOT NULL, legal_name STRING, financial_stress_class BIGINT, failure_score_percentile BIGINT,
  paydex BIGINT, risk_trend STRING, as_of_date DATE,
  CONSTRAINT pk_mer_fin PRIMARY KEY (duns)
)
COMMENT 'Meridian Risk Intelligence financial stress scores, latest delivery per DUNS. Simulated Open Sharing feed. Class 1 = lowest risk, 5 = highest.'
AS SELECT duns, legal_name, CAST(financial_stress_class AS BIGINT) AS financial_stress_class,
          CAST(failure_score_percentile AS BIGINT) AS failure_score_percentile, CAST(paydex AS BIGINT) AS paydex, risk_trend,
          as_of_date
FROM silver_meridian_financial_risk QUALIFY row_number() OVER (PARTITION BY duns ORDER BY as_of_date DESC) = 1;

CREATE OR REFRESH MATERIALIZED VIEW meridian_firmographics (
  duns STRING NOT NULL, legal_name STRING, employees BIGINT, annual_revenue_usd DOUBLE, years_in_business BIGINT,
  ownership STRING, defense_revenue_pct DOUBLE, hq_state STRING,
  CONSTRAINT pk_mer_firmo PRIMARY KEY (duns)
)
COMMENT 'Meridian Risk Intelligence firmographics, latest delivery per DUNS. Simulated Open Sharing feed.'
AS SELECT duns, legal_name, CAST(employees AS BIGINT) AS employees, annual_revenue_usd,
          CAST(years_in_business AS BIGINT) AS years_in_business, ownership, defense_revenue_pct, hq_state
FROM silver_meridian_firmographics QUALIFY row_number() OVER (PARTITION BY duns ORDER BY _source_file DESC) = 1;

CREATE OR REFRESH MATERIALIZED VIEW source_systems
COMMENT 'Digital thread source systems feeding the lakehouse. Source: the landing registry.'
AS SELECT s.system, s.product, s.domain, s.feeds, s.cadence
FROM bronze_registry LATERAL VIEW explode(systems) t AS s;
