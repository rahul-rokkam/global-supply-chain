-- B03 bronze: every source file type as landed, read incrementally with Auto Loader.
-- CSVs are read as strings (no type inference) so codes like LIFNR keep their leading zeros; silver casts.
-- Every row carries the file it came from and when it was ingested.

-- SAP S/4HANA ------------------------------------------------------------------------------------
CREATE OR REFRESH STREAMING TABLE bronze_sap_programs
COMMENT 'SAP PS project definitions (PROJ), as landed.'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/sap/programs/', format => 'csv', header => true, inferColumnTypes => false);

CREATE OR REFRESH STREAMING TABLE bronze_sap_vendors
COMMENT 'SAP vendor master (LFA1) full and delta files, semicolon-delimited, as landed.'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/sap/vendors/', format => 'csv', header => true, sep => ';', inferColumnTypes => false);

CREATE OR REFRESH STREAMING TABLE bronze_sap_material
COMMENT 'SAP material valuation (MBEW): standard price per material and plant, as landed.'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/sap/material/', format => 'csv', header => true, sep => ';', inferColumnTypes => false);

CREATE OR REFRESH STREAMING TABLE bronze_sap_po
COMMENT 'SAP purchase order lines (EKPO/EKET), one file per order month, as landed (includes re-sent and bad lines).'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/sap/po/*/EKPO_*.csv', format => 'csv', header => true, inferColumnTypes => false);

CREATE OR REFRESH STREAMING TABLE bronze_sap_po_manifest
COMMENT 'Control totals sent with each SAP PO file (record count, quantity total).'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/sap/po/*/MANIFEST_EKPO_*.json', format => 'json', multiLine => true);

CREATE OR REFRESH STREAMING TABLE bronze_sap_gr
COMMENT 'SAP goods receipts (MSEG, movement type 101), one or more files per posting month, as landed.'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/sap/gr/*/MSEG_*.csv', format => 'csv', header => true, inferColumnTypes => false);

CREATE OR REFRESH STREAMING TABLE bronze_sap_gr_manifest
COMMENT 'Control totals for each goods-receipt posting month.'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/sap/gr/*/MANIFEST_MSEG_*.json', format => 'json', multiLine => true);

CREATE OR REFRESH STREAMING TABLE bronze_sap_stock
COMMENT 'SAP stock on hand (MARD) snapshots, as landed.'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/sap/stock/MARD_*.csv', format => 'csv', header => true, sep => ';', inferColumnTypes => false);

CREATE OR REFRESH STREAMING TABLE bronze_sap_reservations
COMMENT 'SAP reservations (RESB): stock allocated to work orders with need dates, as landed.'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/sap/stock/RESB_*.csv', format => 'csv', header => true, sep => ';', inferColumnTypes => false);

-- Teamcenter PLM ---------------------------------------------------------------------------------
CREATE OR REFRESH STREAMING TABLE bronze_plm_items
COMMENT 'Teamcenter item export (JSON lines) with approved vendor lists keyed by CAGE, as landed.'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/plm/items/', format => 'json',
  schemaHints => 'avl ARRAY<STRUCT<cage: STRING, mfr_part_number: STRING, status: STRING, preferred: BOOLEAN>>, lead_time_wk INT');

CREATE OR REFRESH STREAMING TABLE bronze_plm_cage_supersession
COMMENT 'CAGE code supersessions (old CAGE still referenced in PLM -> current CAGE).'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/plm/cage_supersession/', format => 'json');

CREATE OR REFRESH STREAMING TABLE bronze_plm_external_suppliers
COMMENT 'Suppliers approved in PLM that have no SAP vendor record.'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/plm/external_suppliers/', format => 'json');

CREATE OR REFRESH STREAMING TABLE bronze_plm_bom
COMMENT 'Teamcenter assembly structure (EBOM).'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/plm/bom/', format => 'json');

CREATE OR REFRESH STREAMING TABLE bronze_plm_ecn
COMMENT 'Engineering change notices (events).'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/plm/ecn/', format => 'json');

CREATE OR REFRESH STREAMING TABLE bronze_plm_documents
COMMENT 'PLM document registry: one row per controlled document (datasheets, ECNs, FAIRs, notices) with its file path.'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/plm/documents/', format => 'json');

CREATE OR REFRESH STREAMING TABLE bronze_document_files
COMMENT 'The PDF files themselves (binary), for document parsing in B05.'
AS SELECT path, length, modificationTime, content, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
-- allowOverwrites: a corrected document (same name) is ingested again; B05 parsing keys on path + modificationTime.
FROM STREAM read_files('${landing_path}/docs/', format => 'binaryFile', pathGlobFilter => '*.pdf', allowOverwrites => true);

-- MES, P6, QMS -----------------------------------------------------------------------------------
CREATE OR REFRESH STREAMING TABLE bronze_mes_work_orders
COMMENT 'MES work orders, as landed.'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/mes/work_orders/', format => 'csv', header => true, inferColumnTypes => false);

CREATE OR REFRESH STREAMING TABLE bronze_mes_materials
COMMENT 'MES material requirements per work order, as landed.'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/mes/materials/', format => 'csv', header => true, inferColumnTypes => false);

CREATE OR REFRESH STREAMING TABLE bronze_p6_export
COMMENT 'Primavera P6 schedule exports (XML), one row per export: activities (milestones, work orders, material receipts) and logic links.'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/p6/', format => 'xml', rowTag => 'P6Export', inferColumnTypes => false, allowOverwrites => true,
  schemaHints => 'Activities STRUCT<Activity: ARRAY<STRUCT<_Id: STRING, _Type: STRING, _WBS: STRING, Name: STRING, Duration: STRING, PlannedStart: STRING, PlannedFinish: STRING, TargetFinish: STRING, UDF: ARRAY<STRUCT<_Name: STRING, _VALUE: STRING>>>>>, Relationships STRUCT<Relationship: ARRAY<STRUCT<_Predecessor: STRING, _Successor: STRING, _Type: STRING, _Lag: STRING>>>');

CREATE OR REFRESH STREAMING TABLE bronze_qms_ncr
COMMENT 'QMS nonconformance reports (supplier quality escapes), keyed by supplier CAGE, as landed.'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/qms/', format => 'csv', header => true, inferColumnTypes => false);

-- Supplier portal / inbox, Meridian, registry -----------------------------------------------------
CREATE OR REFRESH STREAMING TABLE bronze_portal_messages
COMMENT 'Supplier portal and inbox messages (one JSON per message), raw text only: no extracted fields.'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/portal/inbox/', format => 'json', multiLine => true);

CREATE OR REFRESH STREAMING TABLE bronze_meridian_financial_risk
COMMENT 'Meridian Risk Intelligence financial stress scores. Simulated Open Sharing feed (provider-style delivery).'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/meridian/financial_risk/', format => 'parquet');

CREATE OR REFRESH STREAMING TABLE bronze_meridian_firmographics
COMMENT 'Meridian Risk Intelligence firmographics. Simulated Open Sharing feed (provider-style delivery).'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing_path}/meridian/firmographics/', format => 'parquet');

CREATE OR REFRESH MATERIALIZED VIEW bronze_registry
COMMENT 'Landing registry: demo_today, the generation seed and the source-system list.'
AS SELECT demo_today, base_today, shift_days, seed, generated_at, supplier_id_rule, systems, _metadata.file_path AS _source_file
FROM read_files('${landing_path}/registry.json', format => 'json', multiLine => true,
  schemaHints => 'systems ARRAY<STRUCT<system: STRING, product: STRING, domain: STRING, feeds: STRING, cadence: STRING>>');
