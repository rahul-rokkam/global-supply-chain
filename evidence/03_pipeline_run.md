# B03 pipeline run

Generated 2026-12-08 02:04 UTC by tools/pipeline_evidence.py from the live workspace.

This proves the Lakeflow pipeline `halcyon-backend-pipeline` (serverless, SQL) ran from the raw landing files to the gold contract tables in `rahul_rokkam.halcyon_scm_v2`, applied the approved quality rules, quarantined the planted bad rows with reasons and reconciled every SAP file against its control totals. A second incremental update added no rows.

Pipeline ID: `<pipeline-id>`. Expectation metrics are from update `<pipeline-update-id>`.

## Recent updates

| update | state | started (UTC) | type |
|---|---|---|---|
| 4ebc8979 | COMPLETED | 2026-12-08 02:01:36 | incremental |
| d1a0b386 | COMPLETED | 2026-12-08 01:02:30 | incremental |
| a84e0514 | FAILED | 2026-12-08 00:59:40 | incremental |
| 22715cc5 | FAILED | 2026-12-08 00:58:29 | incremental |
| ad7e5728 | FAILED | 2026-12-08 00:56:43 | incremental |

## Rows per table

| table_name | row_count |
|---|---|
| bronze_document_files | 10 |
| bronze_meridian_financial_risk | 412 |
| bronze_meridian_firmographics | 412 |
| bronze_mes_materials | 58 |
| bronze_mes_work_orders | 57 |
| bronze_p6_export | 1 |
| bronze_plm_bom | 5 |
| bronze_plm_cage_supersession | 3 |
| bronze_plm_documents | 10 |
| bronze_plm_ecn | 40 |
| bronze_plm_external_suppliers | 2 |
| bronze_plm_items | 2418 |
| bronze_portal_messages | 36 |
| bronze_qms_ncr | 670 |
| bronze_registry | 1 |
| bronze_sap_gr | 13121 |
| bronze_sap_gr_manifest | 30 |
| bronze_sap_material | 2418 |
| bronze_sap_po | 16799 |
| bronze_sap_po_manifest | 30 |
| bronze_sap_programs | 6 |
| bronze_sap_reservations | 1074 |
| bronze_sap_stock | 1349 |
| bronze_sap_vendors | 427 |
| silver_cage_map | 417 |
| silver_inventory | 1349 |
| silver_meridian_financial_risk | 412 |
| silver_meridian_firmographics | 412 |
| silver_messages | 36 |
| silver_p6_activities | 66 |
| silver_p6_relationships | 57 |
| silver_parts | 2418 |
| silver_po_lines | 16547 |
| silver_programs | 6 |
| silver_receipts | 13101 |
| silver_suppliers | 414 |
| assemblies | 5 |
| demo_calendar | 1 |
| documents | 14 |
| inventory_index | 1349 |
| meridian_firmographics | 412 |
| meridian_supplier_financial_risk | 412 |
| milestones | 8 |
| parts_master | 2418 |
| po_lines | 16547 |
| programs | 6 |
| quality_escapes | 670 |
| quarantine | 272 |
| recon_sap_files | 60 |
| schedule_dependencies | 57 |
| source_systems | 7 |
| supplier_emails | 36 |
| suppliers | 414 |
| wo_materials | 58 |
| work_orders | 57 |

## Expectations (passed / failed records, latest completed update)

R1, R2, R6, R10 and R12 drop rows into quarantine. R9, R11 and R13 fail the update. The rest warn.

| dataset | expectation | passed | failed |
|---|---|---|---|
| recon_sap_files | reconciled | 59 | 1 |
| silver_inventory | qty_on_hand_non_negative | 1349 | 0 |
| silver_meridian_financial_risk | one_row_per_duns_as_of | 412 | 0 |
| silver_meridian_firmographics | one_row_per_duns_delivery | 412 | 0 |
| silver_messages | body_and_time_present | 36 | 0 |
| silver_p6_relationships | both_activities_exist | 57 | 0 |
| silver_parts | avl_not_empty | 2418 | 0 |
| silver_parts | primary_cage_resolves | 2418 | 0 |
| silver_po_lines | part_known | 16639 | 0 |
| silver_po_lines | promise_date_present | 16559 | 80 |
| silver_po_lines | quantity_positive | 16627 | 12 |
| silver_po_lines | supplier_known | 16639 | 0 |
| silver_receipts | receipt_matches_po | 13101 | 20 |
| silver_suppliers | cage_and_duns_present | 412 | 2 |

## Quarantine

| source | reason | rows |
|---|---|---|
| sap_gr | receipt_without_po_line | 20 |
| sap_po | duplicate_resent_line | 160 |
| sap_po | missing_promise_date | 80 |
| sap_po | non_positive_quantity | 12 |

## Reconciliation against control totals

One BREAK is expected: a late batch of goods receipts is held back in the `holdback` volume for the live-arrival run.

| feed | period | files | control_records | landed_records | missing_records | status |
|---|---|---|---|---|---|---|
| MSEG | 202609 | MSEG_202609.csv + MSEG_202609_2.csv | 573 | 283 | 290 | BREAK |
| MSEG | all other periods | 29 | 12838 | 12838 | 0 | RECONCILED |
| EKPO | all other periods | 30 | 16799 | 16799 | 0 | RECONCILED |
