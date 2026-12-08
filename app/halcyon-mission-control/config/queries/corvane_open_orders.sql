-- GENERATED from config/queries.src/corvane_open_orders.sql for rahul_rokkam.halcyon_scm_v2. Edit the source.
-- VANGUARD-GPI open Corvane IMU-T7 orders not yet in production (candidates to move; NU-30B is the approved alternate)
SELECT l.po_number, p.part_number, p.nomenclature, l.quantity, CAST(l.promise_date AS STRING) AS promise_date,
  l.status, ROUND(l.quantity * l.unit_price_usd / 1e6, 2) AS value_musd
FROM rahul_rokkam.halcyon_scm_v2.po_lines l JOIN rahul_rokkam.halcyon_scm_v2.parts_master p ON p.part_id = l.part_id
WHERE l.supplier_id = 'SUP-0117' AND l.program_id = 'VANGUARD-GPI' AND l.receipt_date IS NULL AND l.po_number <> '4501-22817' AND p.part_number = 'VGP-IMU-T7'
ORDER BY l.promise_date
