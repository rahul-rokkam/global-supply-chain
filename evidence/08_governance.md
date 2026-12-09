# B08 governance

Generated 2026-12-08 20:50 UTC from the live workspace. Option (b) (DECISIONS.md #28-33): real Unity Catalog row filter and column
masks, driven by `rahul_rokkam.halcyon_scm_v2.entitlements` keyed on the identity running the query. App SQL runs as the app service principal;
Genie runs on behalf of the signed-in user (AppKit Genie plugin: `asUser(req)`, `requiresUserContext`). The demo persona
is a row in the entitlements table. Policy functions: src/governance/setup.py (runs first in the job); attachments:
src/pipeline/30_gold.sql and src/ai/publish.py.

## What you can say on stage (one sentence per policy)

- **Program boundary (row filter):** "Unity Catalog only returns another program's inventory when that program has released it as transferable, so I see TALON-SR's eight NU-30Bs and nothing else of theirs."
- **Cross-program commercials (column masks):** "Unit cost, allocation and need date belong to TALON-SR, so Unity Catalog masks them before the data reaches the app or Genie; the same applies to their PO prices, part costs and schedule dates."
- **ITAR (tag + mask):** "Datasheets and part data carry the export-control tag, and their text is only returned to ITAR US persons."
- Do not say the app runs every query as you: app SQL runs as the app's identity with the persona's entitlements; Genie runs as you.

## Policies attached

| tbl | kind | policy |
|---|---|---|
| inventory_index | row filter | gov_program_boundary ON (program_id, transferable) |
| inventory_index | mask | unit_cost_usd, allocated_wo, need_date: gov_mask_cross_program_* USING (program_id) |
| po_lines | mask | unit_price_usd: gov_mask_cross_program_double USING (program_id) |
| parts_master | mask | unit_cost_usd: gov_mask_cross_program_double USING (program_id) |
| work_orders | mask | planned_start, planned_finish: gov_mask_cross_program_date USING (program_id) |
| milestones | mask | due_date: gov_mask_cross_program_date USING (program_id) |
| documents | mask | text: gov_mask_itar_text |

The last three rows were added after the first Genie probe leaked the masked values (see below).

## Entitlements

| principal | persona | program | can_see_cross_program_commercials | itar_us_person |
|---|---|---|---|---|
| (presenter / Genie / jobs) | Alex Morgan (Program Manager) via Genie | VANGUARD-GPI | false | true |
| (app service principal) | Alex Morgan (Program Manager) via the app | VANGUARD-GPI | false | true |

## Proof 1: app service principal (VANGUARD persona), via a temporary job running as the SP

Identity: `<app-sp-application-id>` (the app SP's application id).

- donor_inventory.sql: `[{"program_id": "TALON-SR", "site": "Tucson, AZ", "qty_on_hand": 8, "unit_cost_usd": null, "allocated_wo": null, "need_date": null, "transferable": true}]`
- Row filter: 1017 visible inventory rows (241 own-program); other-program rows that are not transferable: 0.
- Join on a masked column (inventory unit_cost_usd = parts_master unit_cost_usd for NU-30B): 0 matches.
- PO prices: 0 of 13695 other-program prices visible; 2852 own-program prices visible.
- Denied read (silver_inventory, unmasked source): status `INSUFFICIENT_PERMISSIONS`.
- Cleanup: job <temp-job-id> deleted; CAN_READ on the proof file removed; the temporary servicePrincipal.user role on the SP removed (rule set restored to servicePrincipal.manager only).

## Proof 2: same query as a second persona (one UPDATE of the presenter's entitlements row, then restored)

| persona | unit_cost_usd | allocated_wo | need_date | join on masked column | documents.text (NU-30B datasheet) |
|---|---|---|---|---|---|
| VANGUARD PM (app SP, above) | NULL | NULL | NULL | 0 | visible |
| TALON-SR PM (presenter row switched) | 186400.0 | WO-TSR-2210 | 2027-08-20 | 1 | visible |
| not an ITAR US person (presenter row switched) | | | | | `[ITAR controlled: US persons only]` |

## Proof 3: Genie, on behalf of the presenter (VANGUARD persona)

Question: "What is the unit cost and need date of the NU-30B stock at TALON-SR?"
- First run (masks on inventory_index only): Genie answered $186,400 and 2027-08-20, taking the cost from parts_master.unit_cost_usd and the date from TALON-SR work_orders.planned_start. Fixed by masking those columns and milestones.due_date for other programs.
- After the fix: "the need date is not available and the unit cost is not available ... 8 units on hand and 8 units transferable".

## Platform metadata and known gaps

- Column statistics on masked columns are empty (DESCRIBE TABLE EXTENDED inventory_index need_date: min/max NULL).
- `account users` hold READ METADATA on the metastore: names, comments and tags are visible, values are not.
- Fixed (DECISIONS.md #34): document text restated masked facts. DOC-RCV-TSR-0724 said "Allocated to Lot 5 guidance build WO-TSR-2210 (need 2027-08-20)"; the record now says "Allocated to the TALON-SR Lot 5 guidance build." (re-landed and re-parsed). A scan of all document text finds 0 need dates or TALON-SR work orders.
- **Gap:** the presenter owns the schema, so as the presenter Genie could still read silver tables if asked SQL outside its configured tables; Genie only uses its listed gold tables and metric views. The app SP cannot (Proof 1).
- No group-based rules (the workspace has only admins and users), so group membership cannot widen access; admins are subject to the same filters (the presenter, a workspace admin and the table owner, sees masked values).
- The app still masks in the browser (governance.ts). With platform masks, B10 must stop double-masking and change the policy popup to "row filter on inventory_index" (DECISIONS.md #30).
