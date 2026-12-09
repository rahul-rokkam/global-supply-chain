# global-supply-chain: VANGUARD-GPI Mission Control demo

A 5-minute defense industrial base demo. A program manager at the fictional **Halcyon Defense Systems** handles a late single-source IMU on an interceptor program ahead of a source selection. The demo uses Genie, an ontology trace, unstructured part matching, (mocked) Unity Catalog governance, Lakebase writeback and Open Sharing vendor data.

The talk track is in [`DEMO_SCRIPT.md`](DEMO_SCRIPT.md).

## Where things live
| Asset | Location |
|---|---|
| Workspace / CLI profile | `https://<workspace-host>` · `fevm-global-supply-chain` |
| UC schema | `rahul_rokkam.halcyon_scm` (22 tables, 1 metric view, PK/FK constraints, volume `raw`) |
| Datasheet PDF | `/Volumes/rahul_rokkam/halcyon_scm/raw/docs/Brightwater_NU-30B_Datasheet.pdf` (source in `assets/`) |
| SQL warehouse | `<warehouse-id>` (Serverless Starter Warehouse) |
| Genie space | `<genie-space-id>` · "VANGUARD-GPI Supply Chain Agent" (`genie/space_id.txt`) |
| Lakebase | project `halcyon-ops`, branch `production`, db `databricks_postgres`, schema `app` (created by the app SP) |
| Databricks App | `halcyon-mission-control` · https://halcyon-mission-control-<workspace-id>.aws.databricksapps.com |

## Rebuild from scratch
```bash
uv venv .venv && uv pip install --python .venv/bin/python numpy pandas pyarrow reportlab databricks-sdk
cd data_gen && ../.venv/bin/python generate.py && ../.venv/bin/python make_datasheet.py && ../.venv/bin/python load.py && cd ..
.venv/bin/python sql/run_sql.py sql/02_semantics.sql     # keys, column docs, metric view (run once per table rebuild)
.venv/bin/python genie/build_space.py                      # creates or updates the Genie space
.venv/bin/python genie/ask.py                              # smoke-test the 3 hero questions
```
`load.py` uses `CREATE OR REPLACE`, which drops the constraints and column comments. Re-run `02_semantics.sql` after each reload.

## App: local dev loop
```bash
cd app/halcyon-mission-control
npm install
npm run dev            # http://localhost:8000, uses .env (profile fevm-global-supply-chain)
```
- Deploy: `databricks bundle deploy --profile fevm-global-supply-chain && databricks bundle run app --profile fevm-global-supply-chain`
- The app SP (`00f0d344-…`) has `USE CATALOG` on `rahul_rokkam` and `USE SCHEMA, SELECT, EXECUTE` on `halcyon_scm`. Re-grant if the app is recreated.
- The Lakebase `app` schema is owned by the app SP. The SP created it on first deploy, so deploy before running locally against a fresh project.

## Code map
- `data_gen/`: seeded synthetic data generator (`config.py` holds the hero constants), PDF generator, UC loader.
- `sql/`: semantic layer (PK/FK → ontology backbone, column docs, `mv_supplier_performance`).
- `genie/`: Genie space as code, plus a Conversation API smoke test.
- `app/halcyon-mission-control/`: AppKit app.
  - `client/src/components/GeniePanel.tsx`: stepped Genie trace (interpret → ontology → resolve → governed queries → synthesize) over the AppKit genie SSE endpoint.
  - `client/src/lib/demo.ts`: per-question narration, ontology path and planned sub-queries.
  - `client/src/lib/governance.ts`: **mock** UC policies and masks (persona, row filter, column masks, ITAR tag).
  - `server/routes/actions.ts`: Lakebase writeback (transfer orders, sourcing change requests with human review, audit log).

## What's real vs mocked
Everything below is true of the rebuilt backend (`halcyon_scm_v2`), which the app reads after cutover.
- **Real, computed by the platform from raw source-system files** (`landing/`, one rebuild job `halcyon-backend-job`):
  - Lakeflow pipeline from raw SAP, PLM, MES, P6, QMS, portal and Meridian files, with quality rules, quarantine and reconciliation.
  - Schedule impact: a forward pass over the P6 network per supply scenario (23 days margin, +19, +15, 32), with the critical path.
  - Supplier emails and datasheets read by AI on arrival (`ai_query` on Claude Sonnet 4.6 with a strict schema, `ai_parse_document`), scored against known answers on every run.
  - Equivalence matching: Vector Search finds candidates across all programs; a deterministic evidence score (NSN, drawing, ECN, qualification, specs) ranks them; AI writes the explanation and never sets the score. A human approves.
  - Metric views, business glossary, tags and an ontology generated from Unity Catalog keys; the app's glossary popup, ontology graph and policy lens read them.
  - Governance: Unity Catalog row filter and column masks driven by an entitlements table. App queries run as the app with the persona's entitlements; Genie runs as the signed-in user. The app does no masking of its own.
  - Unity AI Gateway usage tracking for the model endpoints the backend calls (the badge shows it).
  - Genie answers and SQL, Lakebase writes (transfers, sourcing changes, shares, audit log), PDFs in a UC volume.
- **Simulated:**
  - Open Sharing, both directions (labelled "Simulated Open Sharing feed"): Meridian data is delivered as provider-style files into `landing/meridian/` and ingested through one bronze source per dataset; the program-office share writes `app.data_shares` plus an `app.share_outbox` in Lakebase, and `app.share_outbox_active` hides revoked or expired shares. Swap-to-real steps: BACKEND_PLAN.md §5.
  - The data itself: a fictional company, programs, suppliers and people, generated with fixed seeds; dates roll with the run date.
- **Presentation only:** the Genie trace's step narration and pacing, and the persona's name.
- **Not done:** no AI Gateway guardrails are configured (usage tracking only). The file-arrival trigger is configured but does not fire on this workspace's managed volume; `tools/land_holdback.py` lands a file and starts the rebuild.
