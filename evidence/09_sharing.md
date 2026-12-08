# B09 simulated Open Sharing

Generated 2026-12-08 21:21 UTC. Sharing stays simulated (DECISIONS.md #2, #35): no shares, recipients or metastore grants were created.
On screen and in comments it is labelled "Simulated Open Sharing feed". Stage answer (DEMO_SCRIPT.md): "In this demo the
Meridian feed and the program-office share are simulated with the same tables and approval flow; in production they
are Open Sharing shares, and only the source line changes."

## Meridian inbound

Delivered by the (fictional) provider as parquet plus a manifest under `landing/meridian/`, ingested by the pipeline
through one bronze source per dataset.

| tbl | rows_ |
|---|---|
| bronze_meridian_financial_risk | 412 |
| silver_meridian_financial_risk | 412 |
| meridian_supplier_financial_risk | 412 |
| bronze_meridian_firmographics | 412 |
| silver_meridian_firmographics | 412 |
| meridian_firmographics | 412 |

| table_name | comment |
|---|---|
| bronze_meridian_financial_risk | Meridian Risk Intelligence financial stress scores. Simulated Open Sharing feed (provider-style delivery). |
| meridian_firmographics | Meridian Risk Intelligence firmographics, latest delivery per DUNS. Simulated Open Sharing feed. |
| meridian_supplier_financial_risk | Meridian Risk Intelligence financial stress scores, latest delivery per DUNS. Simulated Open Sharing feed. Class 1 = lowest risk, 5 = highest. |

| table_name | tags |
|---|---|
| bronze_meridian_financial_risk | provider=Meridian Risk Intelligence, business_owner=Meridian Risk (Open Sharing), open_sharing=simulated, external=true |
| bronze_meridian_firmographics | external=true, provider=Meridian Risk Intelligence, open_sharing=simulated, business_owner=Meridian Risk (Open Sharing) |
| meridian_firmographics | external=true, business_owner=Meridian Risk (Open Sharing), open_sharing=simulated, provider=Meridian Risk Intelligence |
| meridian_supplier_financial_risk | business_owner=Meridian Risk (Open Sharing), provider=Meridian Risk Intelligence, open_sharing=simulated, external=true |
| silver_meridian_financial_risk | provider=Meridian Risk Intelligence, open_sharing=simulated, external=true, business_owner=Meridian Risk (Open Sharing) |
| silver_meridian_firmographics | business_owner=Meridian Risk (Open Sharing), provider=Meridian Risk Intelligence, external=true, open_sharing=simulated |

## Program-office outbound (deployed app, Lakebase `app` schema)

The PM's Share click is the human approval. It writes `app.data_shares` (the request) and one `app.share_outbox` row
per item; `app.share_outbox_active` shows only active, unexpired shares. Verified on the deployed app
(halcyon-mission-control) with a test share, via the same routes the Share page calls:

| step | share status | items in share_outbox_active | outbox rows kept (audit) |
|---|---|---|---|
| after Share (OSH-261203-7471, 3 items, live, expires 2027-03-31) | active | 3: Lot 1 milestone status (mv_milestone_readiness), Delivery schedule (work_orders, Lot 1), Recovery actions (Lakebase status snapshot: 11 transfers, sourcing changes; no costs) | 3 |
| after Revoke | revoked | 0 | 3 (status revoked) |

action_log for the share: "Delivery progress shared (Open Sharing, simulated)": "3 items to Missile Defense Agency (GPI
Program Office) via share outbox; live; expires 2027-03-31", then "Share revoked": "Recipient access removed; items
hidden from the share outbox".

## Swap to real

BACKEND_PLAN.md §5.2. Inbound: mount the provider's share as a catalog and change the two bronze `read_files` sources to
the shared tables; nothing downstream changes. Outbound: replace the outbox write with `ALTER SHARE ... ADD TABLE`
for the items' source objects and `GRANT SELECT ON SHARE ... TO RECIPIENT <program office>`; revoke becomes
`REVOKE ... FROM RECIPIENT`. Both need CREATE_SHARE / CREATE_RECIPIENT, which this metastore does not grant us.
