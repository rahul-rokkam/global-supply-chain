# B02 raw inventory

Generated 2026-12-08 00:08 UTC by tools/raw_inventory.py from the live workspace (volume listing) and the local build it was uploaded from.

This proves the raw source-system exports landed, shows what each looks like, and lists the planted mess with counts. The last section recomputes every fixed story number from these raw files alone.

`demo_today` = **2026-12-07** (story authored at 2026-12-03, shifted 4 days; seed 20261203).

## Volume `landing`

| Folder | Files | KB |
|---|---:|---:|
| `_registry.json` | 1 | 2 |
| `docs` | 10 | 29 |
| `meridian/_DELIVERY.json` | 1 | 0 |
| `meridian/financial_risk` | 1 | 14 |
| `meridian/firmographics` | 1 | 20 |
| `mes/materials` | 1 | 2 |
| `mes/work_orders` | 1 | 5 |
| `p6` | 1 | 21 |
| `plm/bom` | 1 | 1 |
| `plm/cage_supersession.jsonl` | 1 | 0 |
| `plm/documents` | 1 | 3 |
| `plm/ecn` | 1 | 6 |
| `plm/external_suppliers.jsonl` | 1 | 0 |
| `plm/items` | 1 | 1,059 |
| `portal/inbox` | 36 | 18 |
| `qms` | 31 | 68 |
| `sap/gr` | 60 | 807 |
| `sap/material` | 1 | 64 |
| `sap/po` | 60 | 1,996 |
| `sap/programs` | 1 | 1 |
| `sap/stock` | 2 | 118 |
| `sap/vendors` | 2 | 35 |
| **total** | **216** | |

## Volume `holdback`

| Folder | Files | KB |
|---|---:|---:|
| `portal/inbox` | 1 | 1 |
| `sap/gr` | 1 | 18 |
| **total** | **2** | |

## Samples

### SAP purchasing (EKPO)
```
EBELN,EBELP,MATNR,LIFNR,PS_PSP_PNR,MENGE,NETPR,BEDAT,EINDT,ZZ_REV_EINDT,ZZ_STATUS,TXZ01
4501-22012,00010,VGP-IMU-T7,0000100117,VANGUARD-GPI.01,3,192500.0,20240630,20250406,,,"IMU, TACTICAL, FOG, IMU-T7 P/N CNV-T7-100"
4501-22062,00010,VGP-SRM-0101,0000100028,VANGUARD-GPI.01,7,176000.0,20240621,20250314,,,"MOTOR CASE, COMPOSITE, STAGE 2 P/N AR-8068"
4501-22068,00010,VGP-FPG-0330,0000100314,VANGUARD-GPI.01,4,64000.0,20240624,20250526,,,"FPGA, RAD-HARD, FLIGHT COMPUTER P/N EE-328"
```

### SAP PO manifest
```
{
 "file": "EKPO_202406.csv",
 "record_count": 526,
 "control_total_qty": 12858.0,
 "generated_at": "2026-12-07T23:30:00"
}
```

### SAP goods receipts (MSEG)
```
MBLNR,MJAHR,BWART,EBELN,EBELP,MATNR,BUDAT,MENGE
5000003143,2024,101,4501-26037,00010,TSR-INT-0235,20240718,11
5000005566,2024,101,4501-29116,00010,ORN-INT-0259,20240716,45
5000009185,2024,101,4501-33744,00010,KCM-INT-0505,20240718,26
```

### SAP vendors (LFA1, `;`)
```
LIFNR;NAME1;ORT01;REGIO;LAND1;ZZCAGE;ZZDUNS;SPERR;ZZAS9100;ZZITAR;ZZSMALLBUS;ZZCOMMODITY
0000100001;Frontier Foundry;Wallingford;CT;US;6GRNJ;580376939;;X;X;X;Machined & Castings
0000100002;Crescent Pyrotechnics;Chantilly;VA;US;4Y9TQ;346811222;;X;X;X;Energetics
0000100003;Riverside Aerostructures;Lancaster;PA;US;1BTYT;177443711;;X;X;;Structures & Composites
```

### SAP stock (MARD)
```
MATNR;WERKS;LGORT;LABST
VGP-IMU-T7;HU01;VAN-STORES-5;0
TSR-NAV-3021;TU01;TSR-BONDED-STORES-2;8
VGP-SKR-0410;HU01;VAN-STORES-3;4
```

### SAP reservations (RESB)
```
RSNUM;RSPOS;MATNR;WERKS;LGORT;BDMNG;AUFNR;BDTER
9000000;0001;TSR-NAV-3021;TU01;TSR-BONDED-STORES-2;8;WO-TSR-2210;20270820
9000001;0001;VGP-SKR-0410;HU01;VAN-STORES-3;1;WO-VAN-4001;20270511
9000002;0001;VGP-DAC-0220;HU01;VAN-STORES-3;1;WO-VAN-4002;20271224
```

### PLM items (JSON lines)
```
{"item_id": "PRT-VGP-0007", "item_revision": "B", "part_number": "VGP-IMU-T7", "object_name": "IMU, TACTICAL, FOG, IMU-T7", "commodity": "Inertial & GNC", "owning_program": "VANGUARD-GPI", "lead_time_wk": 40, "nsn": "6605-01-734-2218", "scd_ref": "7731-IMU-04", "export_control": "ITAR", "avl": [{"cage": "3KV71", "mfr_part_number": "CNV-T7-100", "status": "Approved", "preferred": true}], "last_modified": "2026-12-04T18:00:00Z"}
{"item_id": "PRT-TSR-0030", "item_revision": "B", "part_number": "TSR-NAV-3021", "object_name": "NAV UNIT, FOG, 3-AXIS", "commodity": "Inertial & GNC", "owning_program": "TALON-SR", "lead_time_wk": 36, "nsn": "6605-01-734-2218", "scd_ref": null, "export_control": "ITAR", "avl": [{"cage": "6BW42", "mfr_part_number": "NU-30B", "status": "Approved", "preferred": true}], "last_modified": "2026-12-04T18:00:00Z"}
{"item_id": "PRT-VGP-0003", "item_revision": "B", "part_nu
```

### PLM document registry
```
{"doc_id": "DOC-DS-NU30B", "doc_type": "Supplier datasheet (PDF)", "program_id": "TALON-SR", "part_id": "PRT-TSR-0030", "title": "Brightwater Inertial NU-30B Navigation Unit Datasheet, Rev D", "file_path": "/Volumes/rahul_rokkam/halcyon_scm_v2/landing/docs/Brightwater_NU-30B_Datasheet.pdf", "source_system": "PLM (Teamcenter) - document registry"}
{"doc_id": "DOC-DS-CNVT7", "doc_type": "Supplier datasheet (PDF)", "program_id": "VANGUARD-GPI", "part_id": "PRT-VGP-0007", "title": "Corvane Navigation CNV-T7-100 (IMU-T7) Datasheet, Rev B", "file_path": "/Volumes/rahul_rokkam/halcyon_scm_v2/landing/docs/Corvane_CNV-T7-100_Datasheet.pdf", "source_system": "PLM (Teamcenter) - document registry"}
{"doc_id": "DOC-DS-AC-5014", "doc_type": "Supplier datasheet (PDF)", "program_id": "KESTREL-CM", "part_id": "PRT-KCM-0047", "title": "Silverline Navigation AC-5014 Datasheet", "file_path": "/Volumes/rahu
```

### MES work orders
```
WO_NO,WO_TYPE,ASSY,DESC,DUR_D,PLAN_START,PLAN_END,STATUS,PROGRAM
WO-VGP-RI-0412,Receiving inspection & ATP,ASM-VGP-GS,Receiving inspection and acceptance test of IMU-T7 (8 units),3,2026-12-18,2026-12-21,Awaiting material,VANGUARD-GPI
WO-VGP-GS-0412,Assembly,ASM-VGP-GS,"Guidance Section build: seeker, IMU-T7, flight computer integration (6 sets)",9,2026-12-21,2026-12-30,Planned,VANGUARD-GPI
WO-VGP-PS-0388,Assembly,ASM-VGP-PS,DACS propulsion section build (6 sets),12,2026-12-05,2026-12-17,In work,VANGUARD-GPI
```

### P6 schedule (XML)
```
<?xml version="1.0" encoding="UTF-8"?>
<P6Export Project="HDS-IMS" DataDate="2026-12-07T06:00:00" ExportedBy="p6-integration">
<Activities>
  <Activity Id="MS-VGP-L1" Type="FinishMilestone" WBS="VANGUARD-GPI"><Name>Lot 1 Production Readiness - 6 AURs delivered for flight qualification</Name><TargetFinish>2027-02-02T17:00:00</TargetFinish><UDF Name="SourceSelectionFactor">Factor 2: Production Readiness (evaluated)</UDF><UDF Name="Description">Contractual deliverable. Evaluated in the GPI production downselect as evidence of manufacturing maturity.</UDF></Activity>
```

### QMS NCRs
```
NCR_NO,DETECTED_ON,PART,SUPPLIER_CAGE,PROGRAM,SEVERITY,DISPOSITION,DESCRIPTION
QE-00007,2024-06-08,VGP-MIC-0396,7RJBW,VANGUARD-GPI,Major,Use-as-is (MRB),Seal leak at proof test
QE-00037,2024-06-13,ORN-MAC-0198,3SE5D,ORION-TRK,Minor,Use-as-is (MRB),Bias stability out of tolerance at ATP
QE-00047,2024-06-25,KCM-MAC-0342,6H2JY,KESTREL-CM,Minor,Use-as-is (MRB),Solder joint voids found in X-ray
```

### Portal message (hero)
```
{
 "message_id": "EM-1001",
 "channel": "portal",
 "received_at": "2026-12-07T07:42",
 "to": [
  "vanguard-pm@halcyon-defense.example"
 ],
 "subject": "URGENT: IMU-T7 revised ship date - HDS PO 4501-22817",
 "body_text": "Alex,\n\nI'm writing to let you know about a production issue affecting your order. On Monday our fiber-optic gyro coil winding line in Nashua went down after a failure in the precision winding spindle. The replacement spindle comes from a single overseas source, and we don't expect the line to be requalified for about five weeks.\n\nAs a result, the 8 IMU-T7 units (CNV-T7-100) on PO 4501-22817 will not ship on 18 December. Our revised ship date is 29 January 2027. We looke
```

## Planted mess

| Item | Value |
|---|---|
| `vendor_delta_rows` | 15 |
| `fixed_legacy_po_number_collisions` | 4 |
| `po_whitespace_case_rows` | 316 |
| `po_missing_promise_date` | 80 |
| `po_bad_quantity` | 12 |
| `po_duplicate_lines` | {"count": 160, "first_sent": "202605", "resent_in": "202606"} |
| `po_files` | 30 |
| `gr_orphan_receipts` | 20 |
| `gr_late_file` | {"month": "202609", "rows": 290, "held_back": "holdback/sap/gr/202609/MSEG_202609_2.csv"} |
| `gr_files` | 30 |
| `plm_superseded_cage_suppliers` | 3 |
| `plm_mfr_pn_format_noise` | 118 |
| `plm_ecns` | 40 |
| `pdf_documents` | 10 |
| `mes_noise_work_orders` | 50 |
| `p6_activities` | 66 |
| `p6_relationships` | 57 |
| `inbox_noise_messages` | 32 |
| `inbox_no_date_notice` | 1 |
| `inbox_no_change_confirmations` | 2 |
| `holdback_message` | {"message_id": "EM-3001", "po": "4501-25106", "delay_days": 9} |
| `inbox_messages_landed` | 36 |

## Fixed numbers recomputed from raw files only (tools/check_raw.py)

```
OK  margin_baseline              raw=23                 answer_key=23
OK  delay_days                   raw=42                 answer_key=42
OK  days_late_revised            raw=19                 answer_key=19
OK  days_late_expedite           raw=15                 answer_key=15
OK  margin_after_transfer        raw=32                 answer_key=32
OK  keyword_hits                 raw=0                  answer_key=0
OK  programs                     raw=6                  answer_key=6
OK  donor_qty                    raw=8                  answer_key=8
OK  corvane_otd_prior_12m        raw=88                 answer_key=88
OK  corvane_otd_12m              raw=53                 answer_key=53
OK  corvane_escapes_24m          raw=7                  answer_key=7
OK  corvane_stress_class         raw=4 (Deteriorating)  answer_key=4 (Deteriorating)
OK  brightwater_stress_class     raw=1 (Stable)         answer_key=1 (Stable)
OK  corvane_open_orders          raw=2                  answer_key=2
OK  lot1_due_offset              raw=57                 expected=57 (days after demo_today)
OK  donor_need_offset            raw=256                expected=256 (days after demo_today)
{"demo_today": "2026-12-07", "landed_po_rows": 16799, "clean_po_rows": 16547, "mismatches": 0}
```
