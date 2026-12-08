# B06 equivalence matching

Generated 2026-12-08 17:33 UTC by tools/match_evidence.py from `rahul_rokkam.halcyon_scm_v2` in the live workspace.

Job `halcyon-backend-job`, task `match` (src/match/match.py). Candidates come from a Vector Search Delta Sync index
(`rahul_rokkam.halcyon_scm_v2.part_search_idx` on endpoint `halcyon-vs`, managed embeddings, 2418 parts) queried for
every long-lead single-source part across all programs. The score is deterministic SQL over named signals
(DECISIONS.md #22): NSN 16, SCD in PO text 12, approving ECN 20, qualification to the same QTP 16, spec agreement
36 x exact share. Vector similarity: retrieval only, 0 points. Propose to engineering at >= 70 with no spec outside
tolerance (#23). The AI proposes; a human approves.

## Coverage

| targets | candidates | proposed |
|---|---|---|
| 1003 | 10030 | 1 |

## IMU-T7 (PRT-VGP-0007): ranked candidates

| match_rank | candidate | program | points | spec_similarity | specs_outside_tolerance | vector_score | propose_to_engineering | verdict |
|---|---|---|---|---|---|---|---|---|
| 1 | NU-30B | TALON-SR | 97.0 | 0.9167 | 0 | 0.7048 | true | Proposed alternate - route to engineering review |
| 2 | TQ-120 | KESTREL-CM | 33.0 | 0.9167 | 0 | 0.7127 | false | Not proposed - below threshold (needs NSN, SCD, ECN or qualification evidence) |
| 3 | HX-3300 | ORION-TRK | 33.0 | 0.9167 | 1 | 0.7055 | false | Not proposed - outside tolerance: Operating temperature -40 to +70 C vs -54 to +85 C |
| 4 | AC-5014 | KESTREL-CM | 6.0 | 0.1667 | 9 | 0.6403 | false | Not proposed - outside tolerance: Shock 50 g, 11 ms vs 100 g, 6 ms; Operating temperature -40 to +85 C vs -54 to +85 C; Mass 0.31 kg vs 0.75 kg; Gyro bias stability 1.0 deg/hr vs 0.05 deg/hr; Envelope 64 x 64 x 48 mm vs 102 x 102 x 95 mm; Data interface RS-422 @ 400 Hz vs RS-422 @ 2 kHz; Connector Micro-D 25-pin vs MIL-DTL-38999 Ser III 37-pin; Angle random walk 0.15 deg/rt-hr vs 0.012 deg/rt-hr; Accelerometer bias 500 ug vs 50 ug |
| 5 | ZE-7311 | RAMPART-AD | 3.0 | 0.0833 | 10 | 0.634 | false | Not proposed - outside tolerance: Shock 30 g, 11 ms vs 100 g, 6 ms; Operating temperature -40 to +70 C vs -54 to +85 C; Mass 0.18 kg vs 0.75 kg; Input voltage 5-36 VDC vs 28 VDC; Gyro bias stability 10 deg/hr vs 0.05 deg/hr; Envelope 50 x 50 x 32 mm vs 102 x 102 x 95 mm; Data interface CAN 2.0B vs RS-422 @ 2 kHz; Connector M12 8-pin vs MIL-DTL-38999 Ser III 37-pin; Angle random walk 0.3 deg/rt-hr vs 0.012 deg/rt-hr; Accelerometer bias 2 mg vs 50 ug |
| 6 | NU-40C | KESTREL-CM | 0.0 | 0.0 | 12 | 0.6739 | false | Not proposed - no datasheet specs |
| 7 | CNV-RG-12 | VANGUARD-GPI | 0.0 | 0.0 | 12 | 0.6332 | false | Not proposed - no datasheet specs |
| 8 | AF-8119 | VANGUARD-GPI | 0.0 | 0.0 | 12 | 0.6158 | false | Not proposed - no datasheet specs |
| 9 | PL-9106 | VANGUARD-GPI | 0.0 | 0.0 | 12 | 0.614 | false | Not proposed - no datasheet specs |
| 10 | CNV-AX3 | KESTREL-CM | 0.0 | 0.0 | 12 | 0.6127 | false | Not proposed - no datasheet specs |

Vector similarity alone ranks the two decoys above NU-30B; the evidence signals separate them.

## NU-30B evidence trail (equivalence_evidence.sql)

| signal | matched | points | max_points | detail | source_doc_id |
|---|---|---|---|---|---|
| Datasheet specs (12 attributes) | true | 33.0 | 36.0 | 11 of 12 exact, 12 within tolerance. Mass 0.74 kg vs 0.75 kg (within tolerance) | DOC-DS-NU30B |
| Engineering approval | true | 20.0 | 20.0 | DOC-ECN-0319 lists NU-30B and CNV-T7-100 as approved sources | DOC-ECN-0319 |
| NSN cross-reference | true | 16.0 | 16.0 | Both part numbers map to NSN 6605-01-734-2218 |  |
| Qualification record | true | 16.0 | 16.0 | DOC-FAI-NU30B accepted to QTP-IMU-118 | DOC-FAI-NU30B |
| Source control drawing | true | 12.0 | 12.0 | NU-30B built to HDS SCD 7731-IMU-04 (found in PO line text DOC-PO-19734, not in the part master) | DOC-PO-19734 |
| Semantic similarity (Vector Search) | true | 0.0 | 0.0 | Rank 3 of 10 nearest parts across all programs (score 0.705), retrieval only, no points |  |

## Temperature-fail decoy HX-3300 (below threshold, failing signal visible)

| signal | matched | points | detail |
|---|---|---|---|
| Datasheet specs (12 attributes) | false | 33.0 | 11 of 12 exact, 11 within tolerance. Outside tolerance: Operating temperature -40 to +70 C vs -54 to +85 C |
| Engineering approval | false | 0.0 | No ECN approves this candidate as a source |
| NSN cross-reference | false | 0.0 | Candidate has no NSN (target NSN 6605-01-734-2218) |
| Qualification record | false | 0.0 | No accepted qualification record to QTP-IMU-118 |
| Source control drawing | false | 0.0 | No PO text for the candidate cites SCD 7731-IMU-04 |
| Semantic similarity (Vector Search) | true | 0.0 | Rank 2 of 10 nearest parts across all programs (score 0.706), retrieval only, no points |

## Explanation for the proposed candidate (ai_query, grounded in the rows above; cached by evidence hash)

| model | created_at | explanation |
|---|---|---|
| databricks-claude-sonnet-4-6 | 2026-12-08 17:23:54.072137 | The TSR-NAV-3021 (NU-30B, TALON-SR) is proposed as a form, fit, and function equivalent to the VGP-IMU-T7 (CNV-T7-100, VANGUARD-GPI) based on the following evidence: datasheet comparison across 12 attributes shows 11 exact matches and all 12 within tolerance, including mass of 0.74 kg versus 0.75 kg; both part numbers map to NSN 6605-01-734-2218; DOC-ECN-0319 lists NU-30B and CNV-T7-100 as approved sources; DOC-FAI-NU30B documents acceptance to QTP-IMU-118; and NU-30B is built to HDS SCD 7731-IMU-04 per DOC-PO-19734. This substitution requires engineering review and approval. |
