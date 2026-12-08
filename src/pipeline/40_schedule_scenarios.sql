-- B04 inputs for the schedule impact engine (src/schedule/schedule_engine.py).
-- One row per supply scenario for the Lot 1 milestone. Each scenario sets the receipt date of one P6
-- MaterialReceipt activity (the IMU purchase order). The engine runs the P6 network forward from that date.
-- Every date is computed from source data or from demo_today; nothing is a literal date.
--   baseline         supplier promise date (SAP PO line)
--   corvane_revised  supplier revised promise date (SAP PO line; B05 switches this to the email extraction)
--   corvane_expedite revised date minus the expedite recovery Corvane offers (4 days, from the delay notice; B05 extracts it)
--   new_order        demo_today + the alternate part's quoted lead time (parts master)
--   transfer_nu30b   demo_today + inter-site transit days, only if the donor stock covers the order quantity
-- The alternate part is PRT-TSR-0030 (Brightwater NU-30B at TALON-SR). B06 replaces this literal with the top match.

CREATE OR REFRESH MATERIALIZED VIEW schedule_scenarios (
  milestone_id STRING NOT NULL, scenario_id STRING NOT NULL, scenario STRING, sort_order INT,
  driver_activity_id STRING, po_line_id STRING, imu_receipt_date DATE, receipt_basis STRING, notes STRING,
  CONSTRAINT pk_schedule_scenarios PRIMARY KEY (milestone_id, scenario_id),
  CONSTRAINT fk_ss_milestone FOREIGN KEY (milestone_id) REFERENCES ${catalog}.${schema}.milestones
)
COMMENT 'Supply scenarios for the Lot 1 milestone: which IMU receipt date each scenario assumes, and why. Input to the B04 schedule engine.'
AS
WITH params AS (
  SELECT 'MS-VGP-L1' AS milestone_id,
         4  AS expedite_recovery_days,   -- Corvane delay notice: "expedite recovers at most 4 days" (B05 extracts this)
         2  AS transit_days,             -- Tucson to Huntsville bonded transfer
         'PRT-TSR-0030' AS alt_part_id    -- B06 replaces with the top equivalence match
),
imu AS (   -- the MaterialReceipt activity in the Lot 1 network and its PO line
  SELECT a.activity_id AS driver_activity_id, l.po_line_id, l.quantity, l.promise_date, l.revised_promise_date
  FROM silver_p6_activities a
  JOIN po_lines l ON a.activity_id = concat('PO ', l.po_number)
  WHERE a.activity_type = 'MaterialReceipt' AND l.program_id = 'VANGUARD-GPI'
),
alt AS (
  SELECT p.part_id, p.lead_time_weeks,
         (SELECT sum(i.qty_on_hand) FROM inventory_index i WHERE i.part_id = p.part_id AND i.transferable) AS transferable_qty
  FROM parts_master p JOIN params ON p.part_id = params.alt_part_id
),
s AS (
  SELECT 'baseline' AS scenario_id, 'Baseline (supplier promise)' AS scenario, 1 AS sort_order,
         imu.promise_date AS imu_receipt_date, 'po_lines.promise_date' AS receipt_basis, 'Corvane original promise date' AS notes
  FROM imu
  UNION ALL
  SELECT 'corvane_revised', 'Corvane revised date (+6 weeks)', 2,
         imu.revised_promise_date, 'po_lines.revised_promise_date', 'Per Corvane delay notice'
  FROM imu
  UNION ALL
  SELECT 'corvane_expedite', 'Expedite from Corvane', 3,
         date_sub(imu.revised_promise_date, params.expedite_recovery_days),
         concat('po_lines.revised_promise_date - ', params.expedite_recovery_days, ' days'),
         concat('Corvane says expedite recovers at most ', params.expedite_recovery_days, ' days (line down)')
  FROM imu CROSS JOIN params
  UNION ALL
  SELECT 'new_order', 'New order from Brightwater', 4,
         date_add(c.demo_today, CAST(alt.lead_time_weeks * 7 AS INT)),
         concat('demo_today + parts_master.lead_time_weeks (', alt.lead_time_weeks, ')'),
         concat(alt.lead_time_weeks, '-week lead time on a new order')
  FROM alt CROSS JOIN demo_calendar c
  UNION ALL
  SELECT 'transfer_nu30b', concat('Transfer ', imu.quantity, 'x NU-30B from TALON-SR'), 5,
         CASE WHEN alt.transferable_qty >= imu.quantity THEN date_add(c.demo_today, params.transit_days) END,
         concat('demo_today + ', params.transit_days, ' transit days; transferable stock ', alt.transferable_qty, ' >= ', imu.quantity),
         'Inter-program transfer, Tucson to Huntsville'
  FROM imu CROSS JOIN alt CROSS JOIN params CROSS JOIN demo_calendar c
)
SELECT params.milestone_id, s.scenario_id, s.scenario, s.sort_order, imu.driver_activity_id, imu.po_line_id,
       s.imu_receipt_date, s.receipt_basis, s.notes
FROM s CROSS JOIN imu CROSS JOIN params;
