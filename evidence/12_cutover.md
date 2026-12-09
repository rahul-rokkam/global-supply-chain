# B12 regression and cutover

Recorded 2026-12-09. Cutover approved by you after reviewing the README and DEMO_SCRIPT diffs (DECISIONS.md #45).

## Regression on halcyon_scm_v2 (before cutover)
- tools/answer_key.py --check: 33 claims, fixed_failed [] on halcyon_scm_v2 and on the legacy halcyon_scm.
- genie/ask.py on the v2 space: impact +19 days (23 days margin, 2027-02-21); equivalents NU-30B at TALON-SR, 0.97, 8 transferable; compare 98% vs 70% OTD 24 mo, 1 vs 7 escapes, 4 vs 2 programs, class 1 vs 4.
- Local click-through (B10) and all analytics/actions routes 200.

## What switched
| Item | Before | After |
|---|---|---|
| App queries | rahul_rokkam.halcyon_scm | rahul_rokkam.halcyon_scm_v2 (config/target-schema.json) |
| App files volume | halcyon_scm.raw, WRITE_VOLUME | halcyon_scm_v2.landing, READ_VOLUME |
| App Genie space | <genie-space-id> | <genie-space-id-v2> (v2) |
| App SP grants | USE SCHEMA, SELECT on halcyon_scm | plus USE SCHEMA, per-table SELECT on v2 gold, EXECUTE on the 5 policy functions, READ VOLUME on v2 landing |
| Kept for rollback | | halcyon_scm, its raw volume, the old Genie space. Rollback: redeploy the app from main. |

## Deployed-app click-through (after cutover, app reading v2 as its service principal)
- Mission Control: 46 / 57 days, 23 days margin, due 2 Feb, 6 weeks, 18 Dec -> 29 Jan, expedite max 4 days, single source.
- Genie impact: +19 days; brief flips to "A late IMU puts Lot 1 at risk".
- Inventory search "Corvane IMU-T7": 0 records. Genie equivalents: NU-30B · TALON-SR, 97% match, 8 units, all five evidence signals; unit cost and need date masked by Unity Catalog.
- Datasheet from the v2 volume (HTTP 200, application/pdf), 11 of 12 specs match exactly.
- Transfer submitted -> "Back on track · 32 days margin"; brief "Lot 1 is back on track".
- Governance lens: row filter and mask rules shown (read from information_schema.routines).
- Genie compare: 100% vs 53% OTD 12 mo, 1 vs 7 escapes, 4 vs 2 programs, stress 1 vs 4. Supplier analysis: same values, recommendation computed.
- Shift+Alt+X: Lakebase transfers, sourcing, log, moves and shares all 0. Analytics routes 200.
- Genie backups recorded in the browser used for the check (gsc:rec:impact, equivalents, compare): re-record on the browser you present from.
- Rebuild job after cutover: SUCCESS; table comments refreshed (0 build-stage labels); answer key fixed_failed [].
