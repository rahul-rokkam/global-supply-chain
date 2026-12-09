-- GENERATED from config/queries.src/demo_facts.sql for rahul_rokkam.halcyon_scm_v2. Edit the source.
-- Every number the demo states, in one row (B10). Read from the computed backend: the B04 schedule engine, B05
-- extraction, B06 match, metric views, P6 milestones and demo_calendar. Components read these instead of constants.
WITH t AS (SELECT demo_today FROM rahul_rokkam.halcyon_scm_v2.demo_calendar),
ms AS (SELECT max(CASE WHEN milestone_id = 'MS-VGP-L1' THEN due_date END) AS lot1_due,
              max(CASE WHEN milestone_id = 'MS-VGP-SSD' THEN due_date END) AS award_date
       FROM rahul_rokkam.halcyon_scm_v2.milestones WHERE program_id = 'VANGUARD-GPI'),
sc AS (SELECT max(CASE WHEN scenario_id = 'baseline' THEN projected_lot1_completion END) AS baseline_completion,
              max(CASE WHEN scenario_id = 'baseline' THEN schedule_margin_days END) AS baseline_margin,
              max(CASE WHEN scenario_id = 'corvane_revised' THEN projected_lot1_completion END) AS revised_completion,
              max(CASE WHEN scenario_id = 'corvane_revised' THEN days_late END) AS revised_days_late,
              max(CASE WHEN scenario_id = 'corvane_expedite' THEN days_late END) AS expedite_days_late,
              max(CASE WHEN scenario_id = 'transfer_nu30b' THEN projected_lot1_completion END) AS transfer_completion,
              max(CASE WHEN scenario_id = 'transfer_nu30b' THEN schedule_margin_days END) AS transfer_margin,
              max(CASE WHEN scenario_id = 'corvane_revised' THEN size(split(critical_path, ' > ')) END) AS critical_path_steps
       FROM rahul_rokkam.halcyon_scm_v2.milestone_impact WHERE milestone_id = 'MS-VGP-L1'),
em AS (SELECT email_id AS notice_email_id, x_original_date AS original_ship, x_revised_date AS revised_ship,
              CAST(x_delay_days AS INT) AS delay_days, x_expedite_recovery_days AS expedite_recovery_days,
              x_supplier_part_number AS hero_supplier_pn, x_expedite_possible, x_confidence
       FROM rahul_rokkam.halcyon_scm_v2.supplier_emails
       WHERE x_po_number = '4501-22817' AND category = 'Supplier delay notice'
       QUALIFY row_number() OVER (ORDER BY received_at DESC) = 1),
pe AS (SELECT e.candidate_supplier_part_number AS donor_spn, e.candidate_part_number AS donor_hds_pn,
              e.candidate_program_id AS donor_program, e.candidate_part_id AS donor_part_id,
              CAST(round(100 * e.match_score) AS INT) AS match_pct, e.propose_to_engineering AS donor_proposed
       FROM rahul_rokkam.halcyon_scm_v2.part_equivalence e
       WHERE e.target_part_id = 'PRT-VGP-0007' AND e.match_rank = 1),
inv AS (SELECT max(site) AS donor_site, MEASURE(transferable_qty) AS donor_qty
        FROM rahul_rokkam.halcyon_scm_v2.mv_inventory_availability
        WHERE part_id = (SELECT donor_part_id FROM pe) GROUP BY ALL),
spec AS (SELECT count(*) AS specs_compared, count_if(a.value = b.value) AS specs_exact
         FROM rahul_rokkam.halcyon_scm_v2.part_spec_extract a JOIN rahul_rokkam.halcyon_scm_v2.part_spec_extract b ON a.attribute = b.attribute
         WHERE a.part_id = 'PRT-VGP-0007' AND b.part_id = (SELECT donor_part_id FROM pe)),
part AS (SELECT nsn, scd_number, single_source FROM rahul_rokkam.halcyon_scm_v2.parts_master WHERE part_id = 'PRT-VGP-0007'),
perf AS (SELECT supplier_id,
           MEASURE(otd_pct) FILTER (WHERE event_date >= add_months((SELECT demo_today FROM t), -24) AND event_date < add_months((SELECT demo_today FROM t), -12)) AS otd_prior_12m,
           MEASURE(otd_pct) FILTER (WHERE event_date >= add_months((SELECT demo_today FROM t), -12)) AS otd_12m,
           MEASURE(otd_pct) FILTER (WHERE event_date >= add_months((SELECT demo_today FROM t), -24)) AS otd_24m,
           MEASURE(escapes) FILTER (WHERE event_date >= add_months((SELECT demo_today FROM t), -24)) AS escapes_24m,
           MEASURE(programs_supported) AS programs_supported
         FROM rahul_rokkam.halcyon_scm_v2.mv_supplier_performance WHERE supplier_id IN ('SUP-0117', 'SUP-0042') GROUP BY supplier_id),
risk AS (SELECT s.supplier_id, r.financial_stress_class FROM rahul_rokkam.halcyon_scm_v2.suppliers s
         JOIN rahul_rokkam.halcyon_scm_v2.meridian_supplier_financial_risk r ON r.duns = s.duns WHERE s.supplier_id IN ('SUP-0117', 'SUP-0042')),
progs AS (SELECT count(*) AS programs_searched FROM rahul_rokkam.halcyon_scm_v2.programs),
docs AS (SELECT max(CASE WHEN doc_id = 'DOC-DN-22817' THEN file_path END) AS notice_path FROM rahul_rokkam.halcyon_scm_v2.documents),
ecn AS (SELECT max(d.title) AS ecn_ref FROM rahul_rokkam.halcyon_scm_v2.part_equivalence_evidence e
        JOIN rahul_rokkam.halcyon_scm_v2.documents d ON d.doc_id = e.source_doc_id
        WHERE e.target_part_id = 'PRT-VGP-0007' AND e.candidate_part_id = (SELECT donor_part_id FROM pe) AND e.signal = 'Engineering approval')
SELECT CAST(t.demo_today AS STRING) AS demo_today,
  CAST(ms.award_date AS STRING) AS award_date, datediff(ms.award_date, t.demo_today) AS days_to_award,
  CAST(ms.lot1_due AS STRING) AS lot1_due, datediff(ms.lot1_due, t.demo_today) AS days_to_lot1,
  CAST(sc.baseline_completion AS STRING) AS baseline_completion, sc.baseline_margin,
  CAST(sc.revised_completion AS STRING) AS revised_completion, sc.revised_days_late, sc.expedite_days_late,
  CAST(sc.transfer_completion AS STRING) AS transfer_completion, sc.transfer_margin, sc.critical_path_steps,
  em.notice_email_id, CAST(em.original_ship AS STRING) AS original_ship, CAST(em.revised_ship AS STRING) AS revised_ship,
  em.delay_days, CAST(round(em.delay_days / 7) AS INT) AS delay_weeks, em.expedite_recovery_days, em.hero_supplier_pn,
  em.x_expedite_possible AS expedite_text, em.x_confidence AS notice_confidence,
  part.nsn, part.scd_number, part.single_source,
  pe.donor_spn, pe.donor_hds_pn, pe.donor_program, pe.match_pct, pe.donor_proposed, inv.donor_site, CAST(inv.donor_qty AS INT) AS donor_qty,
  spec.specs_compared, spec.specs_exact, progs.programs_searched, docs.notice_path, regexp_extract(ecn.ecn_ref, '(ECN-[0-9-]+)', 1) AS ecn_ref,
  CAST(round(c.otd_prior_12m) AS INT) AS corvane_otd_prior_12m, CAST(round(c.otd_12m) AS INT) AS corvane_otd_12m,
  CAST(round(c.otd_24m) AS INT) AS corvane_otd_24m, CAST(round(c.otd_prior_12m) - round(c.otd_12m) AS INT) AS corvane_otd_drop,
  CAST(c.escapes_24m AS INT) AS corvane_escapes_24m, CAST(c.programs_supported AS INT) AS corvane_programs,
  CAST(round(b.otd_12m) AS INT) AS brightwater_otd_12m, CAST(round(b.otd_24m) AS INT) AS brightwater_otd_24m,
  CAST(b.escapes_24m AS INT) AS brightwater_escapes_24m, CAST(b.programs_supported AS INT) AS brightwater_programs,
  cr.financial_stress_class AS corvane_stress, br.financial_stress_class AS brightwater_stress
FROM t CROSS JOIN ms CROSS JOIN sc CROSS JOIN em CROSS JOIN pe CROSS JOIN inv CROSS JOIN spec CROSS JOIN part CROSS JOIN progs
  CROSS JOIN docs CROSS JOIN ecn
LEFT JOIN perf c ON c.supplier_id = 'SUP-0117' LEFT JOIN perf b ON b.supplier_id = 'SUP-0042'
LEFT JOIN risk cr ON cr.supplier_id = 'SUP-0117' LEFT JOIN risk br ON br.supplier_id = 'SUP-0042'
