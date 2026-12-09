-- GENERATED from config/queries.src/inventory_search.sql for rahul_rokkam.halcyon_scm_v2. Edit the source.
-- @param q STRING
-- Enterprise keyword search: every token must appear in part number, nomenclature, supplier name or supplier P/N. Only stock on hand.
SELECT i.inventory_id, i.program_id, i.site, i.part_number, i.nomenclature, p.supplier_part_number, s.supplier_name,
  i.qty_on_hand, i.qty_allocated, i.unit_cost_usd, i.allocated_wo, CAST(i.need_date AS STRING) AS need_date, i.transferable
FROM rahul_rokkam.halcyon_scm_v2.inventory_index i
JOIN rahul_rokkam.halcyon_scm_v2.parts_master p ON p.part_id = i.part_id
JOIN rahul_rokkam.halcyon_scm_v2.suppliers s ON s.supplier_id = i.supplier_id
WHERE length(trim(:q)) > 0 AND i.qty_on_hand > 0
  AND forall(split(lower(trim(:q)), '\\s+'), t -> lower(concat_ws(' ', i.part_number, i.nomenclature, s.supplier_name, p.supplier_part_number)) LIKE concat('%', t, '%'))
ORDER BY i.program_id, i.part_number
LIMIT 50
