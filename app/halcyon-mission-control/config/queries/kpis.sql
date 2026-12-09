-- GENERATED from config/queries.src/kpis.sql for rahul_rokkam.halcyon_scm_v2. Edit the source.
-- Mission Control headline KPIs (one row)
SELECT
  (SELECT COUNT(*) FROM rahul_rokkam.halcyon_scm_v2.suppliers WHERE status = 'Active') AS active_suppliers,
  (SELECT ROUND(100 * AVG(CAST(single_source AS INT)), 0) FROM rahul_rokkam.halcyon_scm_v2.parts_master WHERE long_lead) AS single_source_long_lead_pct,
  (SELECT COUNT(*) FROM rahul_rokkam.halcyon_scm_v2.po_lines WHERE receipt_date IS NULL) AS open_po_lines,
  (SELECT COUNT(*) FROM rahul_rokkam.halcyon_scm_v2.programs) AS programs,
  (SELECT COUNT(*) FROM rahul_rokkam.halcyon_scm_v2.parts_master) AS parts,
  (SELECT COUNT(*) FROM rahul_rokkam.halcyon_scm_v2.po_lines) AS po_lines
