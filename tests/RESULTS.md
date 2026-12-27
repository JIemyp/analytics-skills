# Test results

Run on 2026-12-26 20:08 EST with the system interpreter, which is the runtime Python.

```
$ /usr/bin/python3 --version
Python 3.9.6
```

## 1. Unit and script tests

Command (run from the repository root). \`PYTHONWARNINGS=ignore::FutureWarning\` only hides a notice printed by a google-auth package that happens to be installed in the user site of this machine; it does not change any result. The suite also passes when google-auth is not importable (the signing test covers the openssl route directly).

```
$ PYTHONDONTWRITEBYTECODE=1 PYTHONWARNINGS=ignore::FutureWarning /usr/bin/python3 -m unittest discover -s tests -v
test_repeated_rows_in_one_arm (test_ab_readout.Contamination) ... ok
test_user_in_both_arms (test_ab_readout.Contamination) ... ok
test_proportion_runs (test_ab_readout.Sizing) ... ok
test_sample_size_matches_the_reference_table (test_ab_readout.Sizing) ... ok
test_clean_export_has_no_findings (test_ab_readout.Srm) ... ok
test_srm_alarm_on_known_split_from_counts (test_ab_readout.Srm) ... ok
test_srm_input_errors_exit_2 (test_ab_readout.Srm) ... ok
test_srm_on_a_per_user_export (test_ab_readout.Srm) ... ok
test_srm_respects_a_planned_unequal_split (test_ab_readout.Srm) ... ok
test_ten_percent_imbalance_on_tiny_counts_is_noise (test_ab_readout.Srm) ... ok
test_all_contract_runs (test_bg_contracts.Contracts) ... ok
test_dry_run_masks_the_url_and_sets_read_only_first (test_connection_scripts.PgReadExport) ... ok
test_env_name_is_required_and_the_agency_database_is_never_a_default (test_connection_scripts.PgReadExport) ... ok
test_missing_secret_and_missing_psql (test_connection_scripts.PgReadExport) ... ok
test_real_run_uses_psql_with_read_only_session_and_never_leaks_the_url (test_connection_scripts.PgReadExport) ... ok
test_the_named_variable_is_the_one_used_and_masked (test_connection_scripts.PgReadExport) ... ok
test_write_statements_are_refused (test_connection_scripts.PgReadExport) ... ok
test_get_is_confined_to_the_configured_project (test_connection_scripts.PostHogApi) ... ok
test_key_env_names_the_variable_that_must_be_set (test_connection_scripts.PostHogApi) ... ok
test_missing_secret_names_are_a_config_error (test_connection_scripts.PostHogApi) ... ok
test_select_is_allowed_and_targets_the_project (test_connection_scripts.PostHogApi) ... ok
test_word_inside_a_string_literal_is_not_a_write (test_connection_scripts.PostHogApi) ... ok
test_write_sql_is_refused (test_connection_scripts.PostHogApi) ... ok
test_exit_0_on_sound_export (test_data_analyst.Profiler) ... ok
test_exit_1_on_flawed_export_and_names_the_problems (test_data_analyst.Profiler) ... ok
test_exit_2_on_missing_and_empty_file (test_data_analyst.Profiler) ... ok
test_equals_null_is_caught (test_data_analyst.SqlLinter) ... ok
test_old_cohort_expression_is_gone (test_data_analyst.SqlLinter) ... ok
test_skill_sql_examples_pass_the_linter_that_the_skill_demands (test_data_analyst.SqlLinter)
SKILL.md says its SQL must pass query_optimizer.py (exit 0). The upstream growth SQL did not. ... ok
test_unguarded_division_is_caught_and_nullif_passes (test_data_analyst.SqlLinter) ... ok
test_topic_title_and_causal_verbs (test_data_storytelling.FindingChecker) ... ok
test_percent_vs_percentage_points_is_caught (test_data_storytelling.NumberChecker) ... ok
test_the_correct_wording_passes_and_gives_a_ledger (test_data_storytelling.NumberChecker) ... ok
test_unusable_inputs_exit_2_with_one_line (test_data_storytelling.NumberChecker) ... ok
test_cli_exit_codes (test_google_api.Allowlist) ... ok
test_other_hosts_and_tricks_are_refused (test_google_api.Allowlist) ... ok
test_property_placeholder_is_filled_from_the_environment (test_google_api.Allowlist) ... ok
test_reports_and_reads_are_allowed (test_google_api.Allowlist) ... ok
test_scopes_are_read_only (test_google_api.Allowlist) ... ok
test_writes_are_refused (test_google_api.Allowlist) ... ok
test_check_command_never_prints_the_key (test_google_api.Signing) ... ok
test_missing_or_bad_secret_is_a_config_error (test_google_api.Signing) ... ok
test_openssl_route_signs_correctly_and_cleans_up (test_google_api.Signing)
sign_jwt prefers google-auth when it is importable; the runtime may not have it, so test the openssl route itself. ... ok
test_token_signature_verifies_and_key_is_not_left_on_disk (test_google_api.Signing) ... ok
test_allowed_settings_and_hog_function (test_posthog_apply.Apply) ... ok
test_dry_run_needs_no_key_and_no_network (test_posthog_apply.Apply) ... ok
test_execute_stops_at_first_failure (test_posthog_apply.Apply) ... ok
test_execute_with_right_hash_applies_in_order_and_reads_back (test_posthog_apply.Apply) ... ok
test_execute_with_wrong_hash_is_refused_and_writes_nothing (test_posthog_apply.Apply) ... ok
test_key_env_selects_the_key_and_the_default_stays (test_posthog_apply.Apply) ... ok
test_key_never_appears_in_output (test_posthog_apply.Apply) ... ok
test_non_allowlisted_paths_are_refused_with_exit_3 (test_posthog_apply.Apply) ... ok
test_preview_writes_nothing_and_hash_is_stable (test_posthog_apply.Apply) ... ok
test_debug_added_by_this_run_is_not_a_production_finding (test_posthog_debugger.InspectScript) ... ok
test_debug_left_on_by_the_site_is_a_finding (test_posthog_debugger.InspectScript) ... ok
test_token_is_masked_and_internal_fields_are_unknown_not_failures (test_posthog_debugger.InspectScript) ... ok
test_browser_part_is_unknown_when_not_requested_or_not_installed (test_posthog_debugger.StaticCheck) ... ok
test_finds_posthog_gtm_and_tags_and_masks_the_token (test_posthog_debugger.StaticCheck) ... ok
test_statuses_are_plain_words_without_emojis (test_posthog_debugger.StaticCheck) ... ok
test_unreachable_page_exits_2 (test_posthog_debugger.StaticCheck) ... ok
test_without_an_expected_host_it_is_unknown_not_pass (test_posthog_debugger.StaticCheck) ... ok
test_wrong_proxy_host_is_a_fail (test_posthog_debugger.StaticCheck) ... ok
test_closed_and_open_differ_only_by_how_the_open_cohort_is_exported (test_product_analytics.Retention) ... ok
test_closed_cohorts_only_is_clean (test_product_analytics.Retention) ... ok
test_open_cohort_with_unobserved_offsets_left_off_is_not_judged (test_product_analytics.Retention) ... ok
test_the_same_open_cohort_zero_filled_looks_like_a_collapse (test_product_analytics.Retention) ... ok
test_email_property_and_pascal_case_are_flagged (test_product_analytics.Taxonomy) ... ok
test_first_party_names_pass (test_product_analytics.Taxonomy) ... ok
test_every_python_file_parses (test_python39.Python39) ... ok
test_interpreter_is_the_documented_runtime (test_python39.Python39) ... ok
test_no_third_party_imports (test_python39.Python39) ... ok
test_the_two_upstream_f_string_files_now_run (test_python39.Python39) ... ok
test_checklist_ends_with_the_client_match_line (test_skill_content.DepartmentSkills) ... ok
test_checklist_has_the_required_guardrails (test_skill_content.DepartmentSkills) ... ok
test_connection_has_the_stack_facts_and_secret_names (test_skill_content.DepartmentSkills) ... ok
test_examples_export_every_account_id_they_name (test_skill_content.DepartmentSkills)
An id comes from the client card: a bash block that names one in handoff-with must export it first. ... ok
test_lead_generation_is_covered (test_skill_content.DepartmentSkills) ... ok
test_no_script_or_skill_pins_a_secret_value_or_personal_data (test_skill_content.DepartmentSkills) ... ok
test_write_skill_rules (test_skill_content.DepartmentSkills) ... ok
test_debugger_fixes (test_skill_content.Fixes) ... ok
test_ecommerce_dedup_key_is_created_once (test_skill_content.Fixes) ... ok
test_outdated_ga4_gtm_items_are_fixed (test_skill_content.Fixes) ... ok
test_srm_rule_is_chi_square_not_five_percent (test_skill_content.Fixes) ... ok
test_bg_derived_folders_carry_the_license_and_it_is_the_same_text (test_skill_content.Layout) ... ok
test_exactly_the_twenty_named_skills (test_skill_content.Layout) ... ok
test_notices_hold_full_license_texts_and_every_modification (test_skill_content.Layout) ... ok
test_data_and_product_analyst_examples (test_skill_content.ReportExamples) ... ok
test_senior_analytics_examples (test_skill_content.ReportExamples) ... ok
test_tracking_specialist_examples (test_skill_content.ReportExamples) ... ok
test_interval_and_verdict_agree (test_statistical_analyst.AdjustedInterval) ... ok
test_interval_widens_with_comparisons (test_statistical_analyst.AdjustedInterval) ... ok
test_printed_label_names_the_real_level (test_statistical_analyst.AdjustedInterval) ... ok
test_distribution_selftest (test_statistical_analyst.SelfTests) ... ok
test_test_impl_selftest (test_statistical_analyst.SelfTests) ... ok
test_no_negligible_so_ignore_it_verdict (test_statistical_analyst.VerdictText) ... ok
test_a_no_mcp_statement_is_allowed (test_validate_skills.Validator) ... ok
test_cloud_cli_and_edit_scope (test_validate_skills.Validator) ... ok
test_masked_examples_are_not_secrets (test_validate_skills.Validator) ... ok
test_mcp_instruction_without_tool_name (test_validate_skills.Validator) ... ok
test_mcp_tool_names_and_mcp_instructions (test_validate_skills.Validator) ... ok
test_missing_commons_clause_license (test_validate_skills.Validator) ... ok
test_missing_name_or_description_or_when_to_use (test_validate_skills.Validator) ... ok
test_non_public_identifiers (test_validate_skills.Validator) ... ok
test_python_that_does_not_parse (test_validate_skills.Validator) ... ok
test_repo_passes (test_validate_skills.Validator) ... ok
test_secret_looking_strings (test_validate_skills.Validator) ... ok
test_store_platform_linkedin_and_wordpress_setup (test_validate_skills.Validator) ... ok

----------------------------------------------------------------------
Ran 107 tests in 80.314s

OK
```

## 2. Skill validator

```
$ PYTHON=/usr/bin/python3 ./scripts/validate-skills.sh
Analytics skill validation: 20 SKILL.md files

== 1. frontmatter: name + description that says when to use

== 2. no MCP tool instructions

== 3. no cloud-CLI commands

== 4. no GA4 edit scope

== 5. no store-platform / LinkedIn / WordPress setup content

== 6. no secret-looking strings

== 7. Python files parse with /usr/bin/python3 (Python 3.9.6)

== 8. Commons Clause LICENSE in every BG-derived folder

== 9. no non-public identifiers in the repo (they come from the client card)
skipped: set FORBIDDEN_IDS_FILE to a local file listing the values that must not appear

RESULT: PASS (20 skills, 9 checks)
exit code: 0
```

## 3. What the suite proves, mapped to the build request

| Required | Test |
|---|---|
| Every kept script runs on 3.9 | `test_python39` (all files parse; no third-party imports; the two f-string files run), `test_bg_contracts` (58 shipped sound, flawed and malformed runs with their exit codes) |
| Profiler exit codes | `test_data_analyst.Profiler` (0 sound, 1 flawed with the named findings, 2 missing or empty) |
| SQL linter catches `= NULL` | `test_data_analyst.SqlLinter.test_equals_null_is_caught`; also the unguarded division and the fixed SQL in SKILL.md |
| SRM alarm at p < 0.001 on a known split | `test_ab_readout.Srm` (50,600 vs 49,400 alarms with p = 0.00015; 105 vs 95 does not, p = 0.48; a 60/40 per-user export alarms) |
| A cross-arm user | `test_ab_readout.Contamination` (5 users in both arms give `CROSS_ARM_UNITS` and no SRM) |
| Number checker, percentage points vs percent | `test_data_storytelling.NumberChecker` (`pct-vs-pp` finding on "rose 0.9%"; correct wording passes) |
| Retention analyzer, closed vs open cohort | `test_product_analytics.Retention` (open cohort with unobserved offsets left off: no finding; the same cohort zero-filled: deteriorating trend) |
| PostHog write path (`apply`) | `test_posthog_apply` (preview writes nothing and prints a stable hash, wrong or missing hash refused with no call, right hash applies in order and reads back, stop at first failure, non-allowlisted paths and fields exit 3, key never in output, dry-run needs no network) |
| Read-only guards | `test_google_api`, `test_connection_scripts` (writes refused, secrets never printed, read-only session first, temp key deleted) |
| PostHog debugger fixes | `test_posthog_debugger` (token masked, proxy host compared, debug false positive gone, browser step unknown when absent) |
| Identifiers are not stored in the repository | `test_google_api.test_property_placeholder_is_filled_from_the_environment` (`{GA4_PROPERTY_ID}` filled, missing or non-numeric is exit 1, allowlist judges the expanded URL), `test_connection_scripts` (PostHog `@project` from `POSTHOG_PROJECT_ID`, fake ids), `test_validate_skills.test_non_public_identifiers` (check 9) |
| One company, many clients | `test_connection_scripts` (`--env` required with no default, `--key-env` names the variable), `test_posthog_apply` (the named key is the one sent), `test_skill_content` (every bash example exports the ids it names, lead-generation parts present, checklist line 28) |
| Validator catches violations | `test_validate_skills` (mcp, cloud CLI, edit scope, store-platform/LinkedIn/WordPress content, seven kinds of secret-looking string, bad frontmatter, parse error, missing LICENSE) |
| Report examples and fixes survive | `test_skill_content` |
