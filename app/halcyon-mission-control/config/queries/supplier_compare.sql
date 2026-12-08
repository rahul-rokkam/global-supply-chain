-- GENERATED from config/queries.src/supplier_compare.sql for rahul_rokkam.halcyon_scm_v2. Edit the source.
-- Corvane (current) vs Brightwater (proposed): delivery, quality, footprint, lead time, Meridian financials
WITH otd AS (
  SELECT supplier_id,
    ROUND(100 * AVG(CASE WHEN receipt_date >= DATE'2025-12-03' THEN CAST(on_time AS INT) END), 0) AS otd_12m,
    ROUND(AVG(CASE WHEN receipt_date >= DATE'2025-12-03' THEN days_late END), 1) AS avg_days_late_12m,
    COUNT(DISTINCT program_id) AS hds_programs,
    ROUND(SUM(CASE WHEN order_date >= DATE'2024-12-03' THEN quantity * unit_price_usd END) / 1e6, 1) AS spend_24m_musd
  FROM rahul_rokkam.halcyon_scm_v2.po_lines WHERE supplier_id IN ('SUP-0117', 'SUP-0042') GROUP BY supplier_id),
qe AS (
  SELECT supplier_id, COUNT(*) AS escapes_24m FROM rahul_rokkam.halcyon_scm_v2.quality_escapes
  WHERE detected_date >= DATE'2024-12-03' AND supplier_id IN ('SUP-0117', 'SUP-0042') GROUP BY supplier_id)
SELECT s.supplier_id, s.supplier_name, s.hq_city, s.hq_state,
  o.otd_12m, o.avg_days_late_12m, COALESCE(q.escapes_24m, 0) AS escapes_24m, o.hds_programs, o.spend_24m_musd,
  CASE s.supplier_id WHEN 'SUP-0117' THEN 40 ELSE 36 END AS imu_lead_time_weeks,
  f.employees, ROUND(f.annual_revenue_usd / 1e6, 0) AS revenue_musd, f.years_in_business,
  r.financial_stress_class, r.failure_score_percentile, r.paydex, r.risk_trend
FROM rahul_rokkam.halcyon_scm_v2.suppliers s
JOIN otd o ON o.supplier_id = s.supplier_id
LEFT JOIN qe q ON q.supplier_id = s.supplier_id
LEFT JOIN rahul_rokkam.halcyon_scm_v2.meridian_firmographics f ON f.duns = s.duns
LEFT JOIN rahul_rokkam.halcyon_scm_v2.meridian_supplier_financial_risk r ON r.duns = s.duns
ORDER BY s.supplier_id DESC
