-- GENERATED from config/queries.src/supplier_otd_trend.sql for rahul_rokkam.halcyon_scm_v2. Edit the source.
-- Quarterly on-time delivery for Corvane and Brightwater
SELECT CONCAT(YEAR(receipt_date), ' Q', QUARTER(receipt_date)) AS quarter, supplier_id,
  ROUND(100 * AVG(CAST(on_time AS INT)), 0) AS otd_pct, COUNT(*) AS lines
FROM rahul_rokkam.halcyon_scm_v2.po_lines
WHERE supplier_id IN ('SUP-0117', 'SUP-0042') AND on_time IS NOT NULL AND receipt_date >= DATE'2025-01-01'
GROUP BY 1, 2 ORDER BY 1
