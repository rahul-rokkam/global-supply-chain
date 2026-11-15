-- Donor stock record (governed fields masked in app for non-owning programs)
SELECT i.inventory_id, i.program_id, i.site, i.part_number, i.nomenclature, i.qty_on_hand, i.qty_allocated, i.unit_cost_usd,
  i.allocated_wo, CAST(i.need_date AS STRING) AS need_date, i.storage_location, i.transferable, pr.program_manager
FROM rahul_rokkam.halcyon_scm.inventory_index i JOIN rahul_rokkam.halcyon_scm.programs pr ON pr.program_id = i.program_id
WHERE i.part_id = 'PRT-TSR-0030'
