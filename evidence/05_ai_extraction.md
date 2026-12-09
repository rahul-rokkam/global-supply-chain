# B05 document and email AI

Generated 2026-12-08 16:24 UTC by tools/ai_evidence.py from `rahul_rokkam.halcyon_scm_v2` in the live workspace.

Job `halcyon-backend-job`, task `ai_extract` (src/ai/extract.py): `ai_query` with a strict JSON schema at temperature 0
on new supplier messages, `ai_parse_document` on new PDFs, then `ai_query` on new datasheets. Task `publish` builds
supplier_emails, documents, part_spec_extract and schedule_scenarios; delay days, the HDS part number and the expedite
text are derived from the extracted fields, not produced by the model. Task `evaluate` scores every prompt version
against the generator's ground truth (eval volume). Prompts: src/ai/*_prompt.txt; schemas: src/ai/*_schema.json.

## Runs

| kind | prompt_version | model | rows_ | errors | first_run |
|---|---|---|---|---|---|
| email | email-950105bd | databricks-claude-sonnet-4-6 | 36 | 0 | 2026-12-08 16:15:02.726076 |
| spec | spec-2491c08e | databricks-claude-sonnet-4-6 | 6 | 0 | 2026-12-08 16:15:32.728514 |
| pdf parse | ai_parse_document v2.0 |  | 10 | 0 | 2026-12-08 16:15:17.150942 |

## Hero delay notice EM-1001: raw model output (verbatim)

| email_id | prompt_version | response |
|---|---|---|
| EM-1001 | email-950105bd | {"root_cause":"Precision winding spindle failure on fiber-optic gyro coil winding line","priority":"Critical","revised_ship_date":"2027-01-29","supplier_part_number":"CNV-T7-100","expedite_recovery_days":4,"confidence":0.97,"po_number":"4501-22817","expedite_possible":"No","original_ship_date":"2026-12-18","category":"Supplier delay notice"} |

## Hero delay notice EM-1001: published row (what inbox.sql reads)

| category | priority | x_part_number | x_po_number | x_original_date | x_revised_date | x_delay_days | x_root_cause | x_expedite_possible | x_confidence |
|---|---|---|---|---|---|---|---|---|---|
| Supplier delay notice | Critical | CNV-T7-100 (HDS VGP-IMU-T7) | 4501-22817 | 2026-12-18 | 2027-01-29 | 42.0 | Precision winding spindle failure on fiber-optic gyro coil winding line | No - max 4 days recovery | 0.97 |

## The no-date notice (pitfall check: the model must not invent a revised date)

| email_id | field | truth | predicted | correct |
|---|---|---|---|---|
| EM-2032 | category | Schedule risk notice | Schedule risk notice | true |
| EM-2032 | original_ship_date |  |  | true |
| EM-2032 | priority | High | High | true |
| EM-2032 | revised_ship_date |  |  | true |

## spec_compare.sql: IMU-T7 vs NU-30B (12 attributes)

| attribute | imu_t7 | nu_30b | exact_match | imu_page | nu30b_page | nu30b_source_text |
|---|---|---|---|---|---|---|
| Accelerometer bias | 50 ug | 50 ug | true | 1 | 1 | Bias: ≤ 50 μg |
| Angle random walk | 0.012 deg/rt-hr | 0.012 deg/rt-hr | true | 1 | 1 | Angle random walk: ≤ 0.012 °/√hr |
| Connector | MIL-DTL-38999 Ser III 37-pin | MIL-DTL-38999 Ser III 37-pin | true | 1 | 1 | Connector: MIL-DTL-38999 Series III, 37-pin |
| Data interface | RS-422 @ 2 kHz | RS-422 @ 2 kHz | true | 1 | 1 | Data interface: RS-422, 2 kHz output |
| Envelope | 102 x 102 x 95 mm | 102 x 102 x 95 mm | true | 1 | 1 | Envelope: 102 × 102 × 95 mm |
| Gyro bias stability | 0.05 deg/hr | 0.05 deg/hr | true | 1 | 1 | Bias stability (Allan, 1σ): ≤ 0.05 °/hr |
| Input voltage | 28 VDC | 28 VDC | true | 1 | 1 | Input voltage: 28 VDC (18-36 VDC) |
| Mass | 0.75 kg | 0.74 kg | false | 1 | 1 | Mass: 0.74 kg |
| Operating temperature | -54 to +85 C | -54 to +85 C | true | 1 | 1 | Operating temperature: -54 °C to +85 °C |
| Power | 12 W | 12 W | true | 1 | 1 | Power: 12 W typical |
| Sensing axes | 3 gyro + 3 accel | 3 gyro + 3 accel | true | 1 | 1 | combining three closed-loop fiber-optic gyros and three navigation-grade accelerometers |
| Shock | 100 g, 6 ms | 100 g, 6 ms | true | 1 | 1 | Shock: 100 g, 6 ms half-sine |

## Accuracy per field (latest prompt versions)

Pass bar (DECISIONS.md #18): hero rows 100% exact, all other rows >= 95%.

| kind | field | rows_ | n | correct | accuracy |
|---|---|---|---|---|---|
| email | category | hero | 1 | 1 | 1.0 |
| email | category | other | 35 | 35 | 1.0 |
| email | expedite_possible | hero | 1 | 1 | 1.0 |
| email | expedite_possible | other | 35 | 35 | 1.0 |
| email | expedite_recovery_days | hero | 1 | 1 | 1.0 |
| email | expedite_recovery_days | other | 35 | 35 | 1.0 |
| email | original_ship_date | hero | 1 | 1 | 1.0 |
| email | original_ship_date | other | 35 | 35 | 1.0 |
| email | po_number | hero | 1 | 1 | 1.0 |
| email | po_number | other | 35 | 35 | 1.0 |
| email | priority | hero | 1 | 1 | 1.0 |
| email | priority | other | 35 | 35 | 1.0 |
| email | revised_ship_date | hero | 1 | 1 | 1.0 |
| email | revised_ship_date | other | 35 | 35 | 1.0 |
| email | root_cause_stated | hero | 1 | 1 | 1.0 |
| email | root_cause_stated | other | 35 | 35 | 1.0 |
| email | supplier_part_number | hero | 1 | 1 | 1.0 |
| email | supplier_part_number | other | 35 | 35 | 1.0 |
| spec | Accelerometer bias | hero | 2 | 2 | 1.0 |
| spec | Accelerometer bias | other | 4 | 4 | 1.0 |
| spec | Angle random walk | hero | 2 | 2 | 1.0 |
| spec | Angle random walk | other | 4 | 4 | 1.0 |
| spec | Connector | hero | 2 | 2 | 1.0 |
| spec | Connector | other | 4 | 4 | 1.0 |
| spec | Data interface | hero | 2 | 2 | 1.0 |
| spec | Data interface | other | 4 | 4 | 1.0 |
| spec | Envelope | hero | 2 | 2 | 1.0 |
| spec | Envelope | other | 4 | 4 | 1.0 |
| spec | Gyro bias stability | hero | 2 | 2 | 1.0 |
| spec | Gyro bias stability | other | 4 | 4 | 1.0 |
| spec | Input voltage | hero | 2 | 2 | 1.0 |
| spec | Input voltage | other | 4 | 4 | 1.0 |
| spec | Mass | hero | 2 | 2 | 1.0 |
| spec | Mass | other | 4 | 4 | 1.0 |
| spec | Operating temperature | hero | 2 | 2 | 1.0 |
| spec | Operating temperature | other | 4 | 4 | 1.0 |
| spec | Power | hero | 2 | 2 | 1.0 |
| spec | Power | other | 4 | 4 | 1.0 |
| spec | Sensing axes | hero | 2 | 2 | 1.0 |
| spec | Sensing axes | other | 4 | 4 | 1.0 |
| spec | Shock | hero | 2 | 2 | 1.0 |
| spec | Shock | other | 4 | 4 | 1.0 |

## Failures (latest prompt versions)

| kind | id | field | truth | predicted |
|---|---|---|---|---|
