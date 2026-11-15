-- Semantic layer for rahul_rokkam.halcyon_scm: keys (ontology backbone), column docs, metric views.
-- Run with:  .venv/bin/python sql/run_sql.py sql/02_semantics.sql

-- ---------- Primary keys ----------
ALTER TABLE rahul_rokkam.halcyon_scm.programs ALTER COLUMN program_id SET NOT NULL;
ALTER TABLE rahul_rokkam.halcyon_scm.programs ADD CONSTRAINT pk_programs PRIMARY KEY (program_id);
ALTER TABLE rahul_rokkam.halcyon_scm.suppliers ALTER COLUMN supplier_id SET NOT NULL;
ALTER TABLE rahul_rokkam.halcyon_scm.suppliers ADD CONSTRAINT pk_suppliers PRIMARY KEY (supplier_id);
ALTER TABLE rahul_rokkam.halcyon_scm.parts_master ALTER COLUMN part_id SET NOT NULL;
ALTER TABLE rahul_rokkam.halcyon_scm.parts_master ADD CONSTRAINT pk_parts PRIMARY KEY (part_id);
ALTER TABLE rahul_rokkam.halcyon_scm.po_lines ALTER COLUMN po_line_id SET NOT NULL;
ALTER TABLE rahul_rokkam.halcyon_scm.po_lines ADD CONSTRAINT pk_po_lines PRIMARY KEY (po_line_id);
ALTER TABLE rahul_rokkam.halcyon_scm.inventory_index ALTER COLUMN inventory_id SET NOT NULL;
ALTER TABLE rahul_rokkam.halcyon_scm.inventory_index ADD CONSTRAINT pk_inventory PRIMARY KEY (inventory_id);
ALTER TABLE rahul_rokkam.halcyon_scm.milestones ALTER COLUMN milestone_id SET NOT NULL;
ALTER TABLE rahul_rokkam.halcyon_scm.milestones ADD CONSTRAINT pk_milestones PRIMARY KEY (milestone_id);
ALTER TABLE rahul_rokkam.halcyon_scm.assemblies ALTER COLUMN assembly_id SET NOT NULL;
ALTER TABLE rahul_rokkam.halcyon_scm.assemblies ADD CONSTRAINT pk_assemblies PRIMARY KEY (assembly_id);
ALTER TABLE rahul_rokkam.halcyon_scm.work_orders ALTER COLUMN wo_id SET NOT NULL;
ALTER TABLE rahul_rokkam.halcyon_scm.work_orders ADD CONSTRAINT pk_work_orders PRIMARY KEY (wo_id);
ALTER TABLE rahul_rokkam.halcyon_scm.documents ALTER COLUMN doc_id SET NOT NULL;
ALTER TABLE rahul_rokkam.halcyon_scm.documents ADD CONSTRAINT pk_documents PRIMARY KEY (doc_id);
ALTER TABLE rahul_rokkam.halcyon_scm.meridian_firmographics ALTER COLUMN duns SET NOT NULL;
ALTER TABLE rahul_rokkam.halcyon_scm.meridian_firmographics ADD CONSTRAINT pk_mer_firmo PRIMARY KEY (duns);
ALTER TABLE rahul_rokkam.halcyon_scm.meridian_supplier_financial_risk ALTER COLUMN duns SET NOT NULL;
ALTER TABLE rahul_rokkam.halcyon_scm.meridian_supplier_financial_risk ADD CONSTRAINT pk_mer_fin PRIMARY KEY (duns);

-- ---------- Foreign keys (the ontology relationships) ----------
ALTER TABLE rahul_rokkam.halcyon_scm.parts_master ADD CONSTRAINT fk_parts_program FOREIGN KEY (program_id) REFERENCES rahul_rokkam.halcyon_scm.programs;
ALTER TABLE rahul_rokkam.halcyon_scm.parts_master ADD CONSTRAINT fk_parts_supplier FOREIGN KEY (primary_supplier_id) REFERENCES rahul_rokkam.halcyon_scm.suppliers;
ALTER TABLE rahul_rokkam.halcyon_scm.po_lines ADD CONSTRAINT fk_po_part FOREIGN KEY (part_id) REFERENCES rahul_rokkam.halcyon_scm.parts_master;
ALTER TABLE rahul_rokkam.halcyon_scm.po_lines ADD CONSTRAINT fk_po_supplier FOREIGN KEY (supplier_id) REFERENCES rahul_rokkam.halcyon_scm.suppliers;
ALTER TABLE rahul_rokkam.halcyon_scm.po_lines ADD CONSTRAINT fk_po_program FOREIGN KEY (program_id) REFERENCES rahul_rokkam.halcyon_scm.programs;
ALTER TABLE rahul_rokkam.halcyon_scm.inventory_index ADD CONSTRAINT fk_inv_part FOREIGN KEY (part_id) REFERENCES rahul_rokkam.halcyon_scm.parts_master;
ALTER TABLE rahul_rokkam.halcyon_scm.inventory_index ADD CONSTRAINT fk_inv_program FOREIGN KEY (program_id) REFERENCES rahul_rokkam.halcyon_scm.programs;
ALTER TABLE rahul_rokkam.halcyon_scm.work_orders ADD CONSTRAINT fk_wo_assembly FOREIGN KEY (assembly_id) REFERENCES rahul_rokkam.halcyon_scm.assemblies;
ALTER TABLE rahul_rokkam.halcyon_scm.work_orders ADD CONSTRAINT fk_wo_program FOREIGN KEY (program_id) REFERENCES rahul_rokkam.halcyon_scm.programs;
ALTER TABLE rahul_rokkam.halcyon_scm.wo_materials ADD CONSTRAINT fk_wom_wo FOREIGN KEY (wo_id) REFERENCES rahul_rokkam.halcyon_scm.work_orders;
ALTER TABLE rahul_rokkam.halcyon_scm.wo_materials ADD CONSTRAINT fk_wom_part FOREIGN KEY (part_id) REFERENCES rahul_rokkam.halcyon_scm.parts_master;
ALTER TABLE rahul_rokkam.halcyon_scm.milestones ADD CONSTRAINT fk_ms_program FOREIGN KEY (program_id) REFERENCES rahul_rokkam.halcyon_scm.programs;
ALTER TABLE rahul_rokkam.halcyon_scm.milestone_impact ADD CONSTRAINT fk_mi_ms FOREIGN KEY (milestone_id) REFERENCES rahul_rokkam.halcyon_scm.milestones;
ALTER TABLE rahul_rokkam.halcyon_scm.quality_escapes ADD CONSTRAINT fk_qe_supplier FOREIGN KEY (supplier_id) REFERENCES rahul_rokkam.halcyon_scm.suppliers;
ALTER TABLE rahul_rokkam.halcyon_scm.part_equivalence ADD CONSTRAINT fk_eq_target FOREIGN KEY (target_part_id) REFERENCES rahul_rokkam.halcyon_scm.parts_master;
ALTER TABLE rahul_rokkam.halcyon_scm.part_equivalence ADD CONSTRAINT fk_eq_cand FOREIGN KEY (candidate_part_id) REFERENCES rahul_rokkam.halcyon_scm.parts_master;
ALTER TABLE rahul_rokkam.halcyon_scm.part_spec_extract ADD CONSTRAINT fk_spec_part FOREIGN KEY (part_id) REFERENCES rahul_rokkam.halcyon_scm.parts_master;
ALTER TABLE rahul_rokkam.halcyon_scm.supplier_emails ADD CONSTRAINT fk_em_supplier FOREIGN KEY (supplier_id) REFERENCES rahul_rokkam.halcyon_scm.suppliers;

-- ---------- Key column docs (Genie reads these) ----------
ALTER TABLE rahul_rokkam.halcyon_scm.po_lines ALTER COLUMN on_time COMMENT 'TRUE if received on or before promise_date. NULL for open lines. On-time delivery (OTD) = share of received lines with on_time = TRUE.';
ALTER TABLE rahul_rokkam.halcyon_scm.po_lines ALTER COLUMN revised_promise_date COMMENT 'Supplier-revised ship date after a delay notice. NULL if no revision.';
ALTER TABLE rahul_rokkam.halcyon_scm.po_lines ALTER COLUMN line_text COMMENT 'Free-text PO line description from ERP. Often cites SCD numbers and qualification procedures not present in the part master.';
ALTER TABLE rahul_rokkam.halcyon_scm.parts_master ALTER COLUMN nsn COMMENT 'National Stock Number. Different part numbers with the same NSN are the same item of supply.';
ALTER TABLE rahul_rokkam.halcyon_scm.parts_master ALTER COLUMN scd_number COMMENT 'HDS source control drawing that defines the item. Not always captured in the master.';
ALTER TABLE rahul_rokkam.halcyon_scm.parts_master ALTER COLUMN single_source COMMENT 'TRUE if only one qualified supplier is used for this part on this program.';
ALTER TABLE rahul_rokkam.halcyon_scm.parts_master ALTER COLUMN long_lead COMMENT 'TRUE if lead_time_weeks >= 26.';
ALTER TABLE rahul_rokkam.halcyon_scm.inventory_index ALTER COLUMN transferable COMMENT 'TRUE if stock is not needed by the owning program within 120 days and can be offered for inter-program transfer (requires owning PM approval).';
ALTER TABLE rahul_rokkam.halcyon_scm.milestone_impact ALTER COLUMN days_late COMMENT 'Days the projected Lot 1 completion falls after the milestone due date (0 if on time).';
ALTER TABLE rahul_rokkam.halcyon_scm.milestone_impact ALTER COLUMN schedule_margin_days COMMENT 'Positive = days of margin before the milestone; negative = days late.';
ALTER TABLE rahul_rokkam.halcyon_scm.meridian_supplier_financial_risk ALTER COLUMN financial_stress_class COMMENT 'Meridian financial stress class: 1 = lowest risk of financial distress in next 12 months, 5 = highest.';
ALTER TABLE rahul_rokkam.halcyon_scm.meridian_supplier_financial_risk ALTER COLUMN failure_score_percentile COMMENT 'Percentile likelihood of business failure (higher = riskier).';
ALTER TABLE rahul_rokkam.halcyon_scm.meridian_supplier_financial_risk ALTER COLUMN paydex COMMENT 'Payment performance index 1-100 (80 = pays on terms).';
ALTER TABLE rahul_rokkam.halcyon_scm.suppliers ALTER COLUMN duns COMMENT 'DUNS number. Join key to meridian_* third-party tables.';
ALTER TABLE rahul_rokkam.halcyon_scm.part_equivalence ALTER COLUMN match_score COMMENT 'Weighted form-fit-function equivalence score (0-1) from spec similarity, NSN, SCD, qualification, ECN approval and PO text similarity.';

-- ---------- Metric views ----------
CREATE OR REPLACE VIEW rahul_rokkam.halcyon_scm.mv_supplier_performance
WITH METRICS LANGUAGE YAML
COMMENT 'Governed supplier delivery performance metrics (received PO lines).'
AS $$
version: 1.1
source: rahul_rokkam.halcyon_scm.po_lines
filter: on_time IS NOT NULL
joins:
  - name: supplier
    source: rahul_rokkam.halcyon_scm.suppliers
    on: source.supplier_id = supplier.supplier_id
dimensions:
  - name: supplier_name
    expr: supplier.supplier_name
  - name: supplier_id
    expr: source.supplier_id
  - name: program_id
    expr: source.program_id
  - name: receipt_month
    expr: DATE_TRUNC('MONTH', source.receipt_date)
  - name: receipt_quarter
    expr: DATE_TRUNC('QUARTER', source.receipt_date)
measures:
  - name: received_lines
    expr: COUNT(1)
  - name: on_time_delivery_pct
    expr: ROUND(100.0 * AVG(CASE WHEN source.on_time THEN 1 ELSE 0 END), 1)
  - name: avg_days_late
    expr: ROUND(AVG(source.days_late), 1)
  - name: spend_usd
    expr: SUM(source.quantity * source.unit_price_usd)
  - name: programs_supported
    expr: COUNT(DISTINCT source.program_id)
$$;
