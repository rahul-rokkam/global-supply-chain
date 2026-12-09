# B11 rebuild job runs

Generated 2026-12-09 15:27 UTC by tools/job_evidence.py.

Job `halcyon-backend-job`: governance_setup -> pipeline -> ai_extract -> publish -> evaluate / match -> publish_scenarios -> schedule_engine -> semantics -> genie_refresh -> smoke_test (tools/answer_key.py --check). max_concurrent_runs 1 with queueing; file-arrival trigger on landing/portal/inbox/ plus manual runs; email on failure (DECISIONS.md #41-42). Deploy with tools/deploy_backend.sh (development mode pauses triggers on each deploy).

- Row counts of 10 key tables identical across runs 2, 3 and 4 (bronze, po_lines, supplier_emails, ai_email_extraction, part_spec_extract, part_equivalence, milestone_impact, ontology_relationships = 29, eq_explanations).
- Live arrival: tools/land_holdback.py email landed EM-3001; after the rebuild it is the newest inbox row (Supplier delay notice, High, PO 4501-25106, KR-3911, +9 days); EM-1001 stays the only Critical row; smoke_test passed.
- File-arrival trigger: configured and UNPAUSED on landing/portal/inbox/, but it did not fire for a new file in this workspace's managed volume (also tested with a throwaway job on a probe folder: no run in 6 minutes). The live-arrival run was started manually.
- demo_reset job (halcyon-demo-reset): removed the landed EM-3001 file and its bronze/extraction rows, then ran the rebuild via run_job_task (run <run-id>).

## Run 1 (from clean; smoke_test exit-code bug, fixed): run <run-id>

Trigger: ONE_TIME · state: FAILED · duration: 14.2 min

| task | state | minutes | summary |
|---|---|---|---|
| governance_setup | SUCCESS | 0.6 | {"task": "governance_setup", "entitlements": [{"is_me": true, "persona": "Alex Morgan (Program Manager) via Genie", "program": "VANGUARD-GPI", "can_see_cross_program_commercials": false, "itar_us_person": true}, {"is_me": false, "persona": "Alex Morgan (Program Manager) via the app", "program": "VANGUARD-GPI", "can_see_cross_program_commercials": false, "itar_us_person": true}], "app_sp_select_tab |
| pipeline | SUCCESS | 1.9 | (pipeline update) |
| ai_extract | SUCCESS | 0.4 | {"task": "ai_extract", "model": "databricks-claude-sonnet-4-6", "emails": {"prompt_version": "email-950105bd", "new": 0, "errors": 0}, "pdfs": {"new": 0, "errors": 0}, "datasheets": {"prompt_version": "spec-2491c08e", "new": 0, "errors": 0}} |
| publish | SUCCESS | 0.4 | {"task": "publish", "supplier_emails": 36, "emails_not_extracted": 0, "documents_with_text": 14, "part_spec_rows": 72, "hero_specs_compared": 12} |
| evaluate | SUCCESS | 0.4 | {"task": "evaluate", "email": {"prompt_version": "email-950105bd", "hero": "9/9", "other_accuracy": 1.0, "pass": true}, "spec": {"prompt_version": "spec-2491c08e", "hero": "24/24", "other_accuracy": 1.0, "pass": true}, "pass": true} |
| match | SUCCESS | 7.4 | {"task": "match", "index_created": false, "search_rows": 2418, "targets": 1003, "candidates": 10030, "proposed": 1, "imu_t7_top": {"candidate_supplier_part_number": "NU-30B", "candidate_program_id": "TALON-SR", "match_points": 97.0, "propose_to_engineering": true}} |
| publish_scenarios | SUCCESS | 0.2 | {"task": "publish_scenarios", "scenarios": {"baseline": "2026-12-18", "corvane_revised": "2027-01-29", "corvane_expedite": "2027-01-25", "new_order": "2027-08-16", "transfer_nu30b": "2026-12-09"}} |
| schedule_engine | SUCCESS | 0.4 | {"task": "schedule_engine", "scenarios": 5, "projection_rows": 40, "margin_by_scenario": {"baseline": 23, "corvane_revised": -19, "corvane_expedite": -15, "new_order": -218, "transfer_nu30b": 32}} |
| semantics | SUCCESS | 1.3 | {"task": "semantics", "demo_today": "2026-12-07", "keys_added": ["fk_mi_milestone", "fk_ss_milestone", "fk_pse_part", "fk_pe_target", "fk_pe_candidate", "fk_em_supplier", "fk_md_milestone", "fk_wop_wo", "fk_wop_part"], "metric_views": ["mv_inventory_availability", "mv_milestone_readiness", "mv_supplier_performance"], "glossary_terms": 13, "tagged_tables": 26, "ontology_entities": 24, "ontology_rel |
| genie_refresh | SUCCESS | 0.4 | {"task": "genie_refresh", "space_id": "<genie-space-id-v2>", "examples_checked": 4, "instructions": 10} |
| smoke_test | FAILED | 0.6 | {"schema": "rahul_rokkam.halcyon_scm_v2", "demo_today": "2026-12-07", "checked": 33, "fixed_failed": []} |
| smoke_test | FAILED | 0.5 | {"schema": "rahul_rokkam.halcyon_scm_v2", "demo_today": "2026-12-07", "checked": 33, "fixed_failed": []} |

## Run 2 (rerun: no duplicates): run <run-id>

Trigger: ONE_TIME · state: SUCCESS · duration: 7.5 min

| task | state | minutes | summary |
|---|---|---|---|
| governance_setup | SUCCESS | 0.4 | {"task": "governance_setup", "entitlements": [{"is_me": true, "persona": "Alex Morgan (Program Manager) via Genie", "program": "VANGUARD-GPI", "can_see_cross_program_commercials": false, "itar_us_person": true}, {"is_me": false, "persona": "Alex Morgan (Program Manager) via the app", "program": "VANGUARD-GPI", "can_see_cross_program_commercials": false, "itar_us_person": true}], "app_sp_select_tab |
| pipeline | SUCCESS | 2.0 | (pipeline update) |
| ai_extract | SUCCESS | 0.3 | {"task": "ai_extract", "model": "databricks-claude-sonnet-4-6", "emails": {"prompt_version": "email-950105bd", "new": 0, "errors": 0}, "pdfs": {"new": 0, "errors": 0}, "datasheets": {"prompt_version": "spec-2491c08e", "new": 0, "errors": 0}} |
| publish | SUCCESS | 0.3 | {"task": "publish", "supplier_emails": 36, "emails_not_extracted": 0, "documents_with_text": 14, "part_spec_rows": 72, "hero_specs_compared": 12} |
| evaluate | SUCCESS | 0.3 | {"task": "evaluate", "email": {"prompt_version": "email-950105bd", "hero": "9/9", "other_accuracy": 1.0, "pass": true}, "spec": {"prompt_version": "spec-2491c08e", "hero": "24/24", "other_accuracy": 1.0, "pass": true}, "pass": true} |
| match | SUCCESS | 1.7 | {"task": "match", "index_created": false, "search_rows": 2418, "targets": 1003, "candidates": 10030, "proposed": 1, "imu_t7_top": {"candidate_supplier_part_number": "NU-30B", "candidate_program_id": "TALON-SR", "match_points": 97.0, "propose_to_engineering": true}} |
| publish_scenarios | SUCCESS | 0.2 | {"task": "publish_scenarios", "scenarios": {"baseline": "2026-12-18", "corvane_revised": "2027-01-29", "corvane_expedite": "2027-01-25", "new_order": "2027-08-16", "transfer_nu30b": "2026-12-09"}} |
| schedule_engine | SUCCESS | 0.3 | {"task": "schedule_engine", "scenarios": 5, "projection_rows": 40, "margin_by_scenario": {"baseline": 23, "corvane_revised": -19, "corvane_expedite": -15, "new_order": -218, "transfer_nu30b": 32}} |
| semantics | SUCCESS | 1.2 | {"task": "semantics", "demo_today": "2026-12-07", "keys_added": ["fk_mi_milestone", "fk_ss_milestone", "fk_pse_part", "fk_pe_target", "fk_pe_candidate", "fk_em_supplier", "fk_md_milestone", "fk_wop_wo", "fk_wop_part"], "metric_views": ["mv_inventory_availability", "mv_milestone_readiness", "mv_supplier_performance"], "glossary_terms": 13, "tagged_tables": 26, "ontology_entities": 24, "ontology_rel |
| genie_refresh | SUCCESS | 0.3 | {"task": "genie_refresh", "space_id": "<genie-space-id-v2>", "examples_checked": 4, "instructions": 10} |
| smoke_test | SUCCESS | 0.6 | {"schema": "rahul_rokkam.halcyon_scm_v2", "demo_today": "2026-12-07", "checked": 33, "fixed_failed": []} |

## Run 4 (rerun: identical row counts to run 2): run <run-id>

Trigger: ONE_TIME · state: SUCCESS · duration: 9.8 min

| task | state | minutes | summary |
|---|---|---|---|
| governance_setup | SUCCESS | 0.7 | {"task": "governance_setup", "entitlements": [{"is_me": true, "persona": "Alex Morgan (Program Manager) via Genie", "program": "VANGUARD-GPI", "can_see_cross_program_commercials": false, "itar_us_person": true}, {"is_me": false, "persona": "Alex Morgan (Program Manager) via the app", "program": "VANGUARD-GPI", "can_see_cross_program_commercials": false, "itar_us_person": true}], "app_sp_select_tab |
| pipeline | SUCCESS | 2.1 | (pipeline update) |
| ai_extract | SUCCESS | 0.4 | {"task": "ai_extract", "model": "databricks-claude-sonnet-4-6", "emails": {"prompt_version": "email-950105bd", "new": 0, "errors": 0}, "pdfs": {"new": 0, "errors": 0}, "datasheets": {"prompt_version": "spec-2491c08e", "new": 0, "errors": 0}} |
| publish | SUCCESS | 0.5 | {"task": "publish", "supplier_emails": 36, "emails_not_extracted": 0, "documents_with_text": 14, "part_spec_rows": 72, "hero_specs_compared": 12} |
| evaluate | SUCCESS | 0.4 | {"task": "evaluate", "email": {"prompt_version": "email-950105bd", "hero": "9/9", "other_accuracy": 1.0, "pass": true}, "spec": {"prompt_version": "spec-2491c08e", "hero": "24/24", "other_accuracy": 1.0, "pass": true}, "pass": true} |
| match | SUCCESS | 2.1 | {"task": "match", "index_created": false, "search_rows": 2418, "targets": 1003, "candidates": 10030, "proposed": 1, "imu_t7_top": {"candidate_supplier_part_number": "NU-30B", "candidate_program_id": "TALON-SR", "match_points": 97.0, "propose_to_engineering": true}} |
| publish_scenarios | SUCCESS | 0.3 | {"task": "publish_scenarios", "scenarios": {"baseline": "2026-12-18", "corvane_revised": "2027-01-29", "corvane_expedite": "2027-01-25", "new_order": "2027-08-16", "transfer_nu30b": "2026-12-09"}} |
| schedule_engine | SUCCESS | 0.4 | {"task": "schedule_engine", "scenarios": 5, "projection_rows": 40, "margin_by_scenario": {"baseline": 23, "corvane_revised": -19, "corvane_expedite": -15, "new_order": -218, "transfer_nu30b": 32}} |
| semantics | SUCCESS | 2.3 | {"task": "semantics", "demo_today": "2026-12-07", "keys_added": ["fk_mi_milestone", "fk_ss_milestone", "fk_pse_part", "fk_pe_target", "fk_pe_candidate", "fk_em_supplier", "fk_md_milestone", "fk_wop_wo", "fk_wop_part"], "metric_views": ["mv_inventory_availability", "mv_milestone_readiness", "mv_supplier_performance"], "glossary_terms": 13, "tagged_tables": 26, "ontology_entities": 24, "ontology_rel |
| genie_refresh | SUCCESS | 0.4 | {"task": "genie_refresh", "space_id": "<genie-space-id-v2>", "examples_checked": 4, "instructions": 10} |
| smoke_test | SUCCESS | 0.6 | {"schema": "rahul_rokkam.halcyon_scm_v2", "demo_today": "2026-12-07", "checked": 33, "fixed_failed": []} |

## Run 5 (after landing the held-back email EM-3001): run <run-id>

Trigger: ONE_TIME · state: SUCCESS · duration: 8.9 min

| task | state | minutes | summary |
|---|---|---|---|
| governance_setup | SUCCESS | 0.7 | {"task": "governance_setup", "entitlements": [{"is_me": true, "persona": "Alex Morgan (Program Manager) via Genie", "program": "VANGUARD-GPI", "can_see_cross_program_commercials": false, "itar_us_person": true}, {"is_me": false, "persona": "Alex Morgan (Program Manager) via the app", "program": "VANGUARD-GPI", "can_see_cross_program_commercials": false, "itar_us_person": true}], "app_sp_select_tab |
| pipeline | SUCCESS | 2.1 | (pipeline update) |
| ai_extract | SUCCESS | 0.5 | {"task": "ai_extract", "model": "databricks-claude-sonnet-4-6", "emails": {"prompt_version": "email-950105bd", "new": 1, "errors": 0}, "pdfs": {"new": 0, "errors": 0}, "datasheets": {"prompt_version": "spec-2491c08e", "new": 0, "errors": 0}} |
| publish | SUCCESS | 0.4 | {"task": "publish", "supplier_emails": 37, "emails_not_extracted": 0, "documents_with_text": 14, "part_spec_rows": 72, "hero_specs_compared": 12} |
| evaluate | SUCCESS | 0.4 | {"task": "evaluate", "email": {"prompt_version": "email-950105bd", "hero": "9/9", "other_accuracy": 1.0, "pass": true}, "spec": {"prompt_version": "spec-2491c08e", "hero": "24/24", "other_accuracy": 1.0, "pass": true}, "pass": true} |
| match | SUCCESS | 1.8 | {"task": "match", "index_created": false, "search_rows": 2418, "targets": 1003, "candidates": 10030, "proposed": 1, "imu_t7_top": {"candidate_supplier_part_number": "NU-30B", "candidate_program_id": "TALON-SR", "match_points": 97.0, "propose_to_engineering": true}} |
| publish_scenarios | SUCCESS | 0.2 | {"task": "publish_scenarios", "scenarios": {"baseline": "2026-12-18", "corvane_revised": "2027-01-29", "corvane_expedite": "2027-01-25", "new_order": "2027-08-16", "transfer_nu30b": "2026-12-09"}} |
| schedule_engine | SUCCESS | 0.3 | {"task": "schedule_engine", "scenarios": 5, "projection_rows": 40, "margin_by_scenario": {"baseline": 23, "corvane_revised": -19, "corvane_expedite": -15, "new_order": -218, "transfer_nu30b": 32}} |
| semantics | SUCCESS | 1.7 | {"task": "semantics", "demo_today": "2026-12-07", "keys_added": ["fk_mi_milestone", "fk_ss_milestone", "fk_pse_part", "fk_pe_target", "fk_pe_candidate", "fk_em_supplier", "fk_md_milestone", "fk_wop_wo", "fk_wop_part"], "metric_views": ["mv_inventory_availability", "mv_milestone_readiness", "mv_supplier_performance"], "glossary_terms": 13, "tagged_tables": 26, "ontology_entities": 24, "ontology_rel |
| genie_refresh | SUCCESS | 0.5 | {"task": "genie_refresh", "space_id": "<genie-space-id-v2>", "examples_checked": 4, "instructions": 10} |
| smoke_test | SUCCESS | 0.6 | {"schema": "rahul_rokkam.halcyon_scm_v2", "demo_today": "2026-12-07", "checked": 33, "fixed_failed": []} |

