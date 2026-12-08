-- B04 inputs for the schedule impact engine (src/schedule/schedule_engine.py), built by src/ai/publish.py after the
-- B05 extraction. One row per supply scenario for the Lot 1 milestone. Each scenario sets the receipt date of one P6
-- MaterialReceipt activity (the IMU purchase order). No literal dates or parts: everything comes from source data,
-- the extracted supplier notice, the B06 match, or demo_today.
--   baseline         supplier promise date (SAP PO line)
--   corvane_revised  revised ship date extracted from the supplier's latest delay notice on the PO (B05);
--                    falls back to the SAP revised promise date if there is no notice
--   corvane_expedite revised date minus the expedite recovery the notice states (B05); 0 days if none stated
--   new_order        demo_today + the alternate part's quoted lead time (parts master)
--   transfer_nu30b   demo_today + inter-site transit days, only if the donor stock covers the order quantity
-- The alternate part is the B06 rank-1 candidate proposed to engineering for the IMU part (part_equivalence).
CREATE OR REPLACE TABLE ${S}.schedule_scenarios (
  milestone_id STRING NOT NULL, scenario_id STRING NOT NULL, scenario STRING, sort_order INT,
  driver_activity_id STRING, po_line_id STRING, imu_receipt_date DATE, receipt_basis STRING, notes STRING,
  CONSTRAINT pk_schedule_scenarios PRIMARY KEY (milestone_id, scenario_id),
  CONSTRAINT fk_ss_milestone FOREIGN KEY (milestone_id) REFERENCES ${S}.milestones
)
COMMENT 'Supply scenarios for the Lot 1 milestone: which IMU receipt date each scenario assumes, and why. Input to the B04 schedule engine.'
AS
WITH params AS (
  SELECT 'MS-VGP-L1' AS milestone_id,
         2 AS transit_days               -- Tucson to Huntsville bonded transfer
),
imu AS (   -- the MaterialReceipt activity in the Lot 1 network and its PO line
  SELECT a.activity_id AS driver_activity_id, l.po_number, l.po_line_id, l.part_id, l.quantity, l.promise_date, l.revised_promise_date
  FROM ${S}.silver_p6_activities a
  JOIN ${S}.po_lines l ON a.activity_id = concat('PO ', l.po_number)
  WHERE a.activity_type = 'MaterialReceipt' AND l.program_id = 'VANGUARD-GPI'
),
imu_part AS (SELECT part_id FROM imu),
notice AS (   -- latest extracted delay notice on that PO
  SELECT e.email_id, e.x_revised_date, e.x_expedite_recovery_days
  FROM ${S}.supplier_emails e JOIN imu ON e.x_po_number = imu.po_number
  WHERE e.category = 'Supplier delay notice' AND e.x_revised_date IS NOT NULL
  QUALIFY row_number() OVER (ORDER BY e.received_at DESC) = 1
),
rev AS (
  SELECT coalesce(n.x_revised_date, imu.revised_promise_date) AS revised_date,
         CASE WHEN n.email_id IS NOT NULL THEN concat('supplier_emails ', n.email_id, ' x_revised_date')
              ELSE 'po_lines.revised_promise_date (no delay notice)' END AS revised_basis,
         coalesce(n.x_expedite_recovery_days, 0) AS recovery_days, n.email_id
  FROM imu LEFT JOIN notice n ON true
),
alt AS (   -- B06 top proposed equivalent of the IMU part
  SELECT p.part_id, p.lead_time_weeks, p.supplier_part_number, p.program_id, split(s.supplier_name, ' ')[0] AS supplier_short,
         (SELECT sum(i.qty_on_hand) FROM ${S}.inventory_index i WHERE i.part_id = p.part_id AND i.transferable) AS transferable_qty
  FROM ${S}.part_equivalence e JOIN imu_part ON e.target_part_id = imu_part.part_id
  JOIN ${S}.parts_master p ON p.part_id = e.candidate_part_id
  LEFT JOIN ${S}.suppliers s ON s.supplier_id = p.primary_supplier_id
  WHERE e.match_rank = 1 AND e.propose_to_engineering
),
s AS (
  SELECT 'baseline' AS scenario_id, 'Baseline (supplier promise)' AS scenario, 1 AS sort_order,
         imu.promise_date AS imu_receipt_date, 'po_lines.promise_date' AS receipt_basis, 'Corvane original promise date' AS notes
  FROM imu
  UNION ALL
  SELECT 'corvane_revised', 'Corvane revised date (+6 weeks)', 2, rev.revised_date, rev.revised_basis, 'Per Corvane delay notice'
  FROM rev
  UNION ALL
  SELECT 'corvane_expedite', 'Expedite from Corvane', 3,
         date_sub(rev.revised_date, rev.recovery_days),
         concat(rev.revised_basis, ' - ', rev.recovery_days, ' days (x_expedite_recovery_days)'),
         concat('Corvane says expedite recovers at most ', rev.recovery_days, ' days (line down)')
  FROM rev
  UNION ALL
  SELECT 'new_order', concat('New order from ', alt.supplier_short), 4,
         date_add(c.demo_today, CAST(alt.lead_time_weeks * 7 AS INT)),
         concat('demo_today + parts_master.lead_time_weeks (', alt.lead_time_weeks, ')'),
         concat(alt.lead_time_weeks, '-week lead time on a new order')
  FROM alt CROSS JOIN ${S}.demo_calendar c
  UNION ALL
  SELECT 'transfer_nu30b', concat('Transfer ', imu.quantity, 'x ', alt.supplier_part_number, ' from ', alt.program_id), 5,
         CASE WHEN alt.transferable_qty >= imu.quantity THEN date_add(c.demo_today, params.transit_days) END,
         concat('demo_today + ', params.transit_days, ' transit days; transferable stock ', alt.transferable_qty, ' >= ', imu.quantity),
         'Inter-program transfer, Tucson to Huntsville'
  FROM imu CROSS JOIN alt CROSS JOIN params CROSS JOIN ${S}.demo_calendar c
)
SELECT params.milestone_id, s.scenario_id, s.scenario, s.sort_order, imu.driver_activity_id, imu.po_line_id,
       s.imu_receipt_date, s.receipt_basis, s.notes
FROM s CROSS JOIN imu CROSS JOIN params
