# Micro symbols (source line ranges; G01 IDs where available)

## .github/workflows/bce-21b1-reference-build-once.yml


## .github/workflows/bce-ar02d-product-once.yml


## .github/workflows/bce-arena-package-crlf-once.yml


## .github/workflows/bce-c21-internal-f32-once.yml


## .github/workflows/bce-mb2-c8-once.yml


## .github/workflows/bce-mb2-c9-once.yml


## .github/workflows/bce-mb2-mcc006-once.yml


## .github/workflows/bce-mcc-006-once.yml


## .github/workflows/bce-o2-windows-once.yml


## .github/workflows/bce-wq02-wq04-once.yml


## .github/workflows/genesis-g11-tests.yml


## .github/workflows/genesis-g12-tests.yml


## .github/workflows/genesis-g13-protected-identity.yml


## .github/workflows/genesis-g16-5-stories.yml


## .github/workflows/genesis-g21-1r-real.yml


## app/alpha/tests/test_ar09c2_ux.py

- L11–79:0 `UXTests` (ClassDef)
- L12–19:4 `UXTests.setUp` (FunctionDef)
- L21–26:4 `UXTests.test_hash_progress_and_external_match` (FunctionDef)
- L28–30:4 `UXTests.test_external_mismatch` (FunctionDef)
- L32–38:4 `UXTests.test_changed_during_hash` (FunctionDef)
- L33–36:8 `UXTests.test_changed_during_hash.mutate` (FunctionDef)
- L40–43:4 `UXTests.test_non_gguf` (FunctionDef)
- L45–49:4 `UXTests.test_collision_safe_target` (FunctionDef)
- L51–53:4 `UXTests.test_profile_suggestion_no_create` (FunctionDef)
- L55–65:4 `UXTests.test_owned_profile_suggestion_and_refusal` (FunctionDef)
- L67–73:4 `UXTests.test_diagnostics_no_untrusted_strings` (FunctionDef)
- L75–79:4 `UXTests.test_no_brain_self_trust` (FunctionDef)
- L1 G01 `app_alpha_tests_test_ar09c2_ux`
- L11 G01 `app_alpha_tests_test_ar09c2_ux_uxtests`
- L12 G01 `app_alpha_tests_test_ar09c2_ux_uxtests_setup`
- L32 G01 `app_alpha_tests_test_ar09c2_ux_uxtests_test_changed_during_hash`
- L33 G01 `app_alpha_tests_test_ar09c2_ux_uxtests_test_changed_during_hash_mutate`
- L45 G01 `app_alpha_tests_test_ar09c2_ux_uxtests_test_collision_safe_target`
- L67 G01 `app_alpha_tests_test_ar09c2_ux_uxtests_test_diagnostics_no_untrusted_strings`
- L28 G01 `app_alpha_tests_test_ar09c2_ux_uxtests_test_external_mismatch`
- L21 G01 `app_alpha_tests_test_ar09c2_ux_uxtests_test_hash_progress_and_external_match`
- L75 G01 `app_alpha_tests_test_ar09c2_ux_uxtests_test_no_brain_self_trust`
- L40 G01 `app_alpha_tests_test_ar09c2_ux_uxtests_test_non_gguf`
- L55 G01 `app_alpha_tests_test_ar09c2_ux_uxtests_test_owned_profile_suggestion_and_refusal`
- L51 G01 `app_alpha_tests_test_ar09c2_ux_uxtests_test_profile_suggestion_no_create`

## app/alpha/tests/test_ar09d4_product.py

- L12–86:0 `ProductTests` (ClassDef)
- L13–17:4 `ProductTests.setUp` (FunctionDef)
- L19–23:4 `ProductTests.write_model` (FunctionDef)
- L25–33:4 `ProductTests.test_header_only_no_digest_or_admission` (FunctionDef)
- L35–42:4 `ProductTests.test_eligible_header_still_hashes_and_checks_external_identity` (FunctionDef)
- L44–53:4 `ProductTests.test_gemma_and_unknown_never_hash` (FunctionDef)
- L55–60:4 `ProductTests.test_sharded_never_hashes` (FunctionDef)
- L62–67:4 `ProductTests.test_malformed_header_never_hashes` (FunctionDef)
- L69–73:4 `ProductTests.test_child_timeout_is_hold` (FunctionDef)
- L75–86:4 `ProductTests.test_updated_manifest_matches_ux_payload` (FunctionDef)
- L1 G01 `app_alpha_tests_test_ar09d4_product`
- L12 G01 `app_alpha_tests_test_ar09d4_product_producttests`
- L13 G01 `app_alpha_tests_test_ar09d4_product_producttests_setup`
- L69 G01 `app_alpha_tests_test_ar09d4_product_producttests_test_child_timeout_is_hold`
- L35 G01 `app_alpha_tests_test_ar09d4_product_producttests_test_eligible_header_still_hashes_and_checks_external_identity`
- L44 G01 `app_alpha_tests_test_ar09d4_product_producttests_test_gemma_and_unknown_never_hash`
- L25 G01 `app_alpha_tests_test_ar09d4_product_producttests_test_header_only_no_digest_or_admission`
- L62 G01 `app_alpha_tests_test_ar09d4_product_producttests_test_malformed_header_never_hashes`
- L55 G01 `app_alpha_tests_test_ar09d4_product_producttests_test_sharded_never_hashes`
- L75 G01 `app_alpha_tests_test_ar09d4_product_producttests_test_updated_manifest_matches_ux_payload`
- L19 G01 `app_alpha_tests_test_ar09d4_product_producttests_write_model`
- L1 G01 `app_alpha_tests_test_ar09d4_product_rationale_1`

## app/alpha/tests/test_automation.py

- L19–117:0 `Automation` (ClassDef)
- L20–37:4 `Automation.test_canonical_handoff_checks_preserve_negative_controls` (FunctionDef)
- L25–26:12 `Automation.test_canonical_handoff_checks_preserve_negative_controls.values` (FunctionDef)
- L39–46:4 `Automation.test_exact_pins_and_private_commands` (FunctionDef)
- L48–60:4 `Automation.test_native_pipe_branch_and_reuse_contract` (FunctionDef)
- L52–54:8 `Automation.test_native_pipe_branch_and_reuse_contract.read_file` (FunctionDef)
- L62–70:4 `Automation.test_exact_runtime_publication_and_recovery_contract` (FunctionDef)
- L72–93:4 `Automation.test_pinned_wheel_extraction_and_refusal` (FunctionDef)
- L79–82:12 `Automation.test_pinned_wheel_extraction_and_refusal.make` (FunctionDef)
- L95–103:4 `Automation.test_sampler_measured_or_explicitly_unavailable` (FunctionDef)
- L105–117:4 `Automation.test_failure_report_readback_and_no_overwrite` (FunctionDef)
- L1 G01 `app_alpha_tests_test_automation`
- L19 G01 `app_alpha_tests_test_automation_automation`
- L20 G01 `app_alpha_tests_test_automation_automation_test_canonical_handoff_checks_preserve_negative_controls`
- L25 G01 `app_alpha_tests_test_automation_automation_test_canonical_handoff_checks_preserve_negative_controls_values`
- L39 G01 `app_alpha_tests_test_automation_automation_test_exact_pins_and_private_commands`
- L62 G01 `app_alpha_tests_test_automation_automation_test_exact_runtime_publication_and_recovery_contract`
- L105 G01 `app_alpha_tests_test_automation_automation_test_failure_report_readback_and_no_overwrite`
- L48 G01 `app_alpha_tests_test_automation_automation_test_native_pipe_branch_and_reuse_contract`
- L52 G01 `app_alpha_tests_test_automation_automation_test_native_pipe_branch_and_reuse_contract_read_file`
- L72 G01 `app_alpha_tests_test_automation_automation_test_pinned_wheel_extraction_and_refusal`
- L79 G01 `app_alpha_tests_test_automation_automation_test_pinned_wheel_extraction_and_refusal_make`
- L95 G01 `app_alpha_tests_test_automation_automation_test_sampler_measured_or_explicitly_unavailable`

## app/fcr.css


## app/native-product.json


## app/native_qualification.py

- L21–23:0 `require` (FunctionDef)
- L26–45:0 `trusted_exe` (FunctionDef)
- L48–50:0 `rows` (FunctionDef)
- L53–59:0 `answer` (FunctionDef)
- L62–111:0 `fixture` (FunctionDef)
- L114–183:0 `windows_sample` (FunctionDef)
- L123–127:4 `windows_sample.Entry` (ClassDef)
- L129–133:4 `windows_sample.Counters` (ClassDef)
- L135–137:4 `windows_sample.api` (FunctionDef)
- L186–231:0 `arm` (FunctionDef)
- L234–263:0 `main` (FunctionDef)
- L1 G01 `app_native_qualification`
- L53 G01 `app_native_qualification_answer`
- L186 G01 `app_native_qualification_arm`
- L62 G01 `app_native_qualification_fixture`
- L234 G01 `app_native_qualification_main`
- L1 G01 `app_native_qualification_rationale_1`
- L115 G01 `app_native_qualification_rationale_115`
- L187 G01 `app_native_qualification_rationale_187`
- L63 G01 `app_native_qualification_rationale_63`
- L21 G01 `app_native_qualification_require`
- L48 G01 `app_native_qualification_rows`
- L26 G01 `app_native_qualification_trusted_exe`
- L114 G01 `app_native_qualification_windows_sample`
- L135 G01 `app_native_qualification_windows_sample_api`

## app/test_ar01_capabilities.py

- L13–104:0 `AR01` (ClassDef)
- L14–22:4 `AR01.setUp` (FunctionDef)
- L24–30:4 `AR01.test_selectable_modes` (FunctionDef)
- L32–39:4 `AR01.test_unknown_and_native_denied` (FunctionDef)
- L41–45:4 `AR01.test_native_direct_run_before_source_or_workspace` (FunctionDef)
- L47–61:4 `AR01.test_native_cli_refusal_even_with_file_and_restored_selection` (FunctionDef)
- L63–67:4 `AR01.test_reference_command_unchanged` (FunctionDef)
- L69–75:4 `AR01.test_service_rejects_mismatch_and_native_before_bind` (FunctionDef)
- L77–97:4 `AR01.test_converter_backend_readiness` (FunctionDef)
- L99–104:4 `AR01.test_converter_direct_wrong_mode_before_import` (FunctionDef)
- L1 G01 `app_test_ar01_capabilities`
- L13 G01 `app_test_ar01_capabilities_ar01`
- L14 G01 `app_test_ar01_capabilities_ar01_setup`
- L77 G01 `app_test_ar01_capabilities_ar01_test_converter_backend_readiness`
- L99 G01 `app_test_ar01_capabilities_ar01_test_converter_direct_wrong_mode_before_import`
- L47 G01 `app_test_ar01_capabilities_ar01_test_native_cli_refusal_even_with_file_and_restored_selection`
- L41 G01 `app_test_ar01_capabilities_ar01_test_native_direct_run_before_source_or_workspace`
- L63 G01 `app_test_ar01_capabilities_ar01_test_reference_command_unchanged`
- L24 G01 `app_test_ar01_capabilities_ar01_test_selectable_modes`
- L69 G01 `app_test_ar01_capabilities_ar01_test_service_rejects_mismatch_and_native_before_bind`
- L32 G01 `app_test_ar01_capabilities_ar01_test_unknown_and_native_denied`
- L1 G01 `app_test_ar01_capabilities_rationale_1`

## app/tests/test_arena_integration.py

- L23–86:0 `Server` (ClassDef)
- L24–50:4 `Server.__init__` (FunctionDef)
- L29–32:8 `Server.__init__.drain` (FunctionDef)
- L52–66:4 `Server.stop` (FunctionDef)
- L68–81:4 `Server.call` (FunctionDef)
- L83–86:4 `Server.page` (FunctionDef)
- L89–247:0 `ArenaIntegration` (ClassDef)
- L90–95:4 `ArenaIntegration.setUp` (FunctionDef)
- L98–103:4 `ArenaIntegration.serving` (FunctionDef)
- L105–108:4 `ArenaIntegration.json_call` (FunctionDef)
- L110–116:4 `ArenaIntegration.populate` (FunctionDef)
- L118–149:4 `ArenaIntegration.test_ui_routes_real_engine_storage_and_restart` (FunctionDef)
- L151–165:4 `ArenaIntegration.test_hypothetical_isolation_real_service` (FunctionDef)
- L167–175:4 `ArenaIntegration.test_scope_and_session_denials` (FunctionDef)
- L177–190:4 `ArenaIntegration.test_abrupt_exit_recovery_and_exclusive_writer` (FunctionDef)
- L192–200:4 `ArenaIntegration.test_unowned_workspace_refusal` (FunctionDef)
- L202–224:4 `ArenaIntegration.test_installed_source_layout_and_pin_tamper` (FunctionDef)
- L226–237:4 `ArenaIntegration.test_selftest_cannot_target_owner_workspace` (FunctionDef)
- L241–247:4 `ArenaIntegration.test_native_missing_no_fallback_or_workspace_mutation` (FunctionDef)
- L1 G01 `app_tests_test_arena_integration`
- L89 G01 `app_tests_test_arena_integration_arenaintegration`
- L105 G01 `app_tests_test_arena_integration_arenaintegration_json_call`
- L110 G01 `app_tests_test_arena_integration_arenaintegration_populate`
- L98 G01 `app_tests_test_arena_integration_arenaintegration_serving`
- L90 G01 `app_tests_test_arena_integration_arenaintegration_setup`
- L177 G01 `app_tests_test_arena_integration_arenaintegration_test_abrupt_exit_recovery_and_exclusive_writer`
- L151 G01 `app_tests_test_arena_integration_arenaintegration_test_hypothetical_isolation_real_service`
- L202 G01 `app_tests_test_arena_integration_arenaintegration_test_installed_source_layout_and_pin_tamper`
- L241 G01 `app_tests_test_arena_integration_arenaintegration_test_native_missing_no_fallback_or_workspace_mutation`
- L167 G01 `app_tests_test_arena_integration_arenaintegration_test_scope_and_session_denials`
- L226 G01 `app_tests_test_arena_integration_arenaintegration_test_selftest_cannot_target_owner_workspace`
- L118 G01 `app_tests_test_arena_integration_arenaintegration_test_ui_routes_real_engine_storage_and_restart`
- L192 G01 `app_tests_test_arena_integration_arenaintegration_test_unowned_workspace_refusal`
- L1 G01 `app_tests_test_arena_integration_rationale_1`
- L23 G01 `app_tests_test_arena_integration_server`
- L68 G01 `app_tests_test_arena_integration_server_call`
- L24 G01 `app_tests_test_arena_integration_server_init`
- L29 G01 `app_tests_test_arena_integration_server_init_drain`
- L83 G01 `app_tests_test_arena_integration_server_page`
- L52 G01 `app_tests_test_arena_integration_server_stop`

## docs/ann/ann_ui.js

- L2–2:8 `$` (arrow_function)
- L12–17:0 `api` (function_declaration)
- L18–18:0 `notice` (function_declaration)
- L19–26:0 `bubble` (function_declaration)
- L27–30:0 `metric` (function_declaration)
- L31–148:0 `display` (function_declaration)
- L42–42:46 `display.<callback@42:46>` (arrow_function)
- L54–54:55 `display.<callback@54:55>` (arrow_function)
- L59–59:15 `display.size` (arrow_function)
- L75–75:12 `display.sec` (arrow_function)
- L82–82:14 `display.bytes` (arrow_function)
- L88–88:59 `display.<callback@88:59>` (arrow_function)
- L92–92:12 `display.mib` (arrow_function)
- L149–149:0 `refresh` (function_declaration)
- L150–154:38 `<callback@150:38>` (arrow_function)
- L155–155:44 `<callback@155:44>` (arrow_function)
- L156–156:36 `<callback@156:36>` (arrow_function)
- L157–165:39 `<callback@157:39>` (arrow_function)
- L166–177:39 `<callback@166:39>` (arrow_function)
- L175–175:88 `<callback@166:39>.<callback@175:88>` (arrow_function)
- L178–178:18 `<callback@178:18>` (arrow_function)
- L179–179:19 `<callback@179:19>` (arrow_function)
- L180–180:22 `<callback@180:22>` (arrow_function)
- L182–185:0 `openView` (function_declaration)
- L186–198:0 `loadConfig` (function_declaration)
- L200–200:21 `<callback@200:21>` (arrow_function)
- L205–221:41 `<callback@205:41>` (arrow_function)
- L211–211:35 `<callback@205:41>.<callback@211:35>` (arrow_function)
- L222–228:18 `<callback@222:18>` (arrow_function)
- L229–236:18 `<callback@229:18>` (arrow_function)
- L232–232:14 `<callback@229:18>.mib` (arrow_function)
- L234–234:158 `<callback@229:18>.<callback@234:158>` (arrow_function)
- L238–240:76 `<callback@238:76>` (arrow_function)
- L241–245:25 `<callback@241:25>` (arrow_function)
- L246–250:29 `<callback@246:29>` (arrow_function)
- L1 G01 `docs_ann_ann_ui`
- L12 G01 `docs_ann_ann_ui_api`
- L19 G01 `docs_ann_ann_ui_bubble`
- L204 G01 `docs_ann_ann_ui_candidates`
- L31 G01 `docs_ann_ann_ui_display`
- L11 G01 `docs_ann_ann_ui_historymessages`
- L186 G01 `docs_ann_ann_ui_loadconfig`
- L27 G01 `docs_ann_ann_ui_metric`
- L18 G01 `docs_ann_ann_ui_notice`
- L182 G01 `docs_ann_ann_ui_openview`
- L149 G01 `docs_ann_ann_ui_refresh`
- L3 G01 `docs_ann_ann_ui_token`

## docs/ann/benchmark_retrieval.py

- L25–28:0 `measure` (FunctionDef)
- L31–81:0 `run` (FunctionDef)
- L1 G01 `docs_ann_benchmark_retrieval`
- L25 G01 `docs_ann_benchmark_retrieval_measure`
- L1 G01 `docs_ann_benchmark_retrieval_rationale_1`
- L31 G01 `docs_ann_benchmark_retrieval_run`

## docs/ann/brain.py

- L24–64:0 `validate` (FunctionDef)
- L66–71:0 `search` (FunctionDef)
- L73–87:0 `traverse` (FunctionDef)
- L89–99:0 `set_status` (FunctionDef)
- L101–105:0 `find_record` (FunctionDef)
- L107–110:0 `add_record` (FunctionDef)
- L112–124:0 `change_link` (FunctionDef)
- L126–143:0 `queue` (FunctionDef)
- L145–180:0 `render` (FunctionDef)
- L146–148:4 `render.esc` (FunctionDef)
- L149–153:4 `render.source_link` (FunctionDef)
- L154–166:4 `render.table` (FunctionDef)
- L182–193:0 `verify_source` (FunctionDef)
- L186–188:4 `verify_source.run` (FunctionDef)
- L195–208:0 `locator` (FunctionDef)
- L210–217:0 `atomic_write` (FunctionDef)
- L219–224:0 `branch_guard` (FunctionDef)
- L226–293:0 `main` (FunctionDef)
- L1 G01 `docs_ann_brain`
- L107 G01 `docs_ann_brain_add_record`
- L210 G01 `docs_ann_brain_atomic_write`
- L219 G01 `docs_ann_brain_branch_guard`
- L112 G01 `docs_ann_brain_change_link`
- L101 G01 `docs_ann_brain_find_record`
- L195 G01 `docs_ann_brain_locator`
- L226 G01 `docs_ann_brain_main`
- L126 G01 `docs_ann_brain_queue`
- L1 G01 `docs_ann_brain_rationale_1`
- L183 G01 `docs_ann_brain_rationale_183`
- L196 G01 `docs_ann_brain_rationale_196`
- L145 G01 `docs_ann_brain_render`
- L146 G01 `docs_ann_brain_render_esc`
- L149 G01 `docs_ann_brain_render_source_link`
- L154 G01 `docs_ann_brain_render_table`
- L66 G01 `docs_ann_brain_search`
- L89 G01 `docs_ann_brain_set_status`
- L73 G01 `docs_ann_brain_traverse`
- L24 G01 `docs_ann_brain_validate`
- L182 G01 `docs_ann_brain_verify_source`
- L186 G01 `docs_ann_brain_verify_source_run`

## docs/ann/local_preflight.py

- L23–28:0 `_pairs` (FunctionDef)
- L31–33:0 `_fields` (FunctionDef)
- L36–39:0 `_path` (FunctionDef)
- L42–45:0 `_route` (FunctionDef)
- L48–89:0 `load_config` (FunctionDef)
- L92–104:0 `preflight` (FunctionDef)
- L107–123:0 `export_report` (FunctionDef)
- L126–140:0 `main` (FunctionDef)
- L1 G01 `docs_ann_local_preflight`
- L107 G01 `docs_ann_local_preflight_export_report`
- L31 G01 `docs_ann_local_preflight_fields`
- L48 G01 `docs_ann_local_preflight_load_config`
- L126 G01 `docs_ann_local_preflight_main`
- L23 G01 `docs_ann_local_preflight_pairs`
- L36 G01 `docs_ann_local_preflight_path`
- L92 G01 `docs_ann_local_preflight_preflight`
- L1 G01 `docs_ann_local_preflight_rationale_1`
- L108 G01 `docs_ann_local_preflight_rationale_108`
- L49 G01 `docs_ann_local_preflight_rationale_49`
- L42 G01 `docs_ann_local_preflight_route`

## docs/ann/pilot_qualification.py

- L30–77:0 `native_header` (FunctionDef)
- L32–37:4 `native_header.take` (FunctionDef)
- L80–82:0 `native_match` (FunctionDef)
- L85–94:0 `linux_birth` (FunctionDef)
- L97–119:0 `windows_birth` (FunctionDef)
- L122–133:0 `process_witness` (FunctionDef)
- L136–151:0 `artifact_probe` (FunctionDef)
- L154–163:0 `route_strategy_sha256` (FunctionDef)
- L166–218:0 `assess_engine_observation` (FunctionDef)
- L221–257:0 `qualify` (FunctionDef)
- L260–282:0 `main` (FunctionDef)
- L1 G01 `docs_ann_pilot_qualification`
- L136 G01 `docs_ann_pilot_qualification_artifact_probe`
- L166 G01 `docs_ann_pilot_qualification_assess_engine_observation`
- L85 G01 `docs_ann_pilot_qualification_linux_birth`
- L260 G01 `docs_ann_pilot_qualification_main`
- L30 G01 `docs_ann_pilot_qualification_native_header`
- L32 G01 `docs_ann_pilot_qualification_native_header_take`
- L80 G01 `docs_ann_pilot_qualification_native_match`
- L122 G01 `docs_ann_pilot_qualification_process_witness`
- L221 G01 `docs_ann_pilot_qualification_qualify`
- L1 G01 `docs_ann_pilot_qualification_rationale_1`
- L123 G01 `docs_ann_pilot_qualification_rationale_123`
- L155 G01 `docs_ann_pilot_qualification_rationale_155`
- L167 G01 `docs_ann_pilot_qualification_rationale_167`
- L31 G01 `docs_ann_pilot_qualification_rationale_31`
- L86 G01 `docs_ann_pilot_qualification_rationale_86`
- L98 G01 `docs_ann_pilot_qualification_rationale_98`
- L154 G01 `docs_ann_pilot_qualification_route_strategy_sha256`
- L97 G01 `docs_ann_pilot_qualification_windows_birth`

## docs/ann/product_diagnostic.py

- L12–19:0 `snapshot` (FunctionDef)
- L22–77:0 `compare` (FunctionDef)
- L31–33:8 `compare.emit` (FunctionDef)
- L34–35:8 `compare.phase` (FunctionDef)
- L80–105:0 `execute` (FunctionDef)
- L84–85:4 `execute.notify` (FunctionDef)
- L1 G01 `docs_ann_product_diagnostic`
- L22 G01 `docs_ann_product_diagnostic_compare`
- L31 G01 `docs_ann_product_diagnostic_compare_emit`
- L34 G01 `docs_ann_product_diagnostic_compare_phase`
- L80 G01 `docs_ann_product_diagnostic_execute`
- L84 G01 `docs_ann_product_diagnostic_execute_notify`
- L1 G01 `docs_ann_product_diagnostic_rationale_1`
- L12 G01 `docs_ann_product_diagnostic_snapshot`

## docs/ann/test_alpha23_ui.js

- L7–19:31 `<callback@7:31>` (arrow_function)
- L8–8:14 `<callback@7:31>.reply` (arrow_function)
- L20–46:1 `<callback@20:1>` (arrow_function)
- L21–21:20 `<callback@20:1>.<callback@21:20>` (arrow_function)
- L26–26:24 `<callback@20:1>.<callback@26:24>` (arrow_function)
- L29–29:31 `<callback@20:1>.<callback@29:31>` (arrow_function)
- L31–31:31 `<callback@20:1>.<callback@31:31>` (arrow_function)
- L32–32:63 `<callback@20:1>.<callback@32:63>` (arrow_function)
- L36–36:31 `<callback@20:1>.<callback@36:31>` (arrow_function)
- L39–39:31 `<callback@20:1>.<callback@39:31>` (arrow_function)
- L40–40:60 `<callback@20:1>.<callback@40:60>` (arrow_function)
- L46–46:11 `<callback@46:11>` (arrow_function)
- L1 G01 `docs_ann_test_alpha23_ui`
- L3 G01 `docs_ann_test_alpha23_ui_assert`
- L4 G01 `docs_ann_test_alpha23_ui_chromium`
- L3 G01 `docs_ann_test_alpha23_ui_fs`
- L3 G01 `docs_ann_test_alpha23_ui_http`
- L3 G01 `docs_ann_test_alpha23_ui_path`
- L6 G01 `docs_ann_test_alpha23_ui_roles`
- L7 G01 `docs_ann_test_alpha23_ui_server`

## docs/ann/test_ggml_native_probe.py

- L13–66:0 `ProbeTests` (ClassDef)
- L14–20:4 `ProbeTests.setUp` (FunctionDef)
- L22–26:4 `ProbeTests.archive_with` (FunctionDef)
- L28–32:4 `ProbeTests.test_digest_mismatch_refused_before_extract` (FunctionDef)
- L34–37:4 `ProbeTests.test_verified_layout_fixture_only` (FunctionDef)
- L39–41:4 `ProbeTests.test_missing_export_named` (FunctionDef)
- L43–47:4 `ProbeTests.test_escape_refused` (FunctionDef)
- L49–52:4 `ProbeTests.test_models_refused` (FunctionDef)
- L54–58:4 `ProbeTests.test_zero_unknown_not_zero_capacity` (FunctionDef)
- L55–57:8 `ProbeTests.test_zero_unknown_not_zero_capacity.memory` (FunctionDef)
- L60–66:4 `ProbeTests.test_valid_engine_device_report_not_model_budget` (FunctionDef)
- L61–63:8 `ProbeTests.test_valid_engine_device_report_not_model_budget.memory` (FunctionDef)
- L1 G01 `docs_ann_test_ggml_native_probe`
- L13 G01 `docs_ann_test_ggml_native_probe_probetests`
- L22 G01 `docs_ann_test_ggml_native_probe_probetests_archive_with`
- L14 G01 `docs_ann_test_ggml_native_probe_probetests_setup`
- L28 G01 `docs_ann_test_ggml_native_probe_probetests_test_digest_mismatch_refused_before_extract`
- L43 G01 `docs_ann_test_ggml_native_probe_probetests_test_escape_refused`
- L39 G01 `docs_ann_test_ggml_native_probe_probetests_test_missing_export_named`
- L49 G01 `docs_ann_test_ggml_native_probe_probetests_test_models_refused`
- L60 G01 `docs_ann_test_ggml_native_probe_probetests_test_valid_engine_device_report_not_model_budget`
- L61 G01 `docs_ann_test_ggml_native_probe_probetests_test_valid_engine_device_report_not_model_budget_memory`
- L34 G01 `docs_ann_test_ggml_native_probe_probetests_test_verified_layout_fixture_only`
- L54 G01 `docs_ann_test_ggml_native_probe_probetests_test_zero_unknown_not_zero_capacity`
- L55 G01 `docs_ann_test_ggml_native_probe_probetests_test_zero_unknown_not_zero_capacity_memory`
- L1 G01 `docs_ann_test_ggml_native_probe_rationale_1`

## docs/ann/test_product_discovery.py

- L7–58:0 `DiscoveryTests` (ClassDef)
- L8–16:4 `DiscoveryTests.test_candidates_no_execution` (FunctionDef)
- L17–24:4 `DiscoveryTests.test_bounds_and_empty` (FunctionDef)
- L25–27:4 `DiscoveryTests.test_bad_path` (FunctionDef)
- L28–35:4 `DiscoveryTests.test_link_skip` (FunctionDef)
- L37–58:4 `DiscoveryTests.test_http_authenticated_discovery` (FunctionDef)
- L45–52:16 `DiscoveryTests.test_http_authenticated_discovery.post` (FunctionDef)
- L1 G01 `docs_ann_test_product_discovery`
- L7 G01 `docs_ann_test_product_discovery_discoverytests`
- L25 G01 `docs_ann_test_product_discovery_discoverytests_test_bad_path`
- L17 G01 `docs_ann_test_product_discovery_discoverytests_test_bounds_and_empty`
- L8 G01 `docs_ann_test_product_discovery_discoverytests_test_candidates_no_execution`
- L37 G01 `docs_ann_test_product_discovery_discoverytests_test_http_authenticated_discovery`
- L45 G01 `docs_ann_test_product_discovery_discoverytests_test_http_authenticated_discovery_post`
- L28 G01 `docs_ann_test_product_discovery_discoverytests_test_link_skip`

## docs/nexus-x10/endosymbiosis.js

- L1–11:0 `run` (function_declaration)
- L2–2:35 `run.<callback@2:35>` (arrow_function)
- L3–3:15 `run.separate` (arrow_function)
- L3–3:24 `run.separate.<callback@3:24>` (arrow_function)
- L3–3:41 `run.separate.<callback@3:41>` (arrow_function)
- L3–3:60 `run.separate.<callback@3:60>` (arrow_function)
- L4–4:12 `run.fused` (arrow_function)
- L5–5:16 `run.check` (function_declaration)
- L6–6:50 `run.<callback@6:50>` (arrow_function)
- L6–6:66 `run.<callback@6:66>` (arrow_function)
- L6–6:83 `run.<callback@6:83>` (arrow_function)
- L7–7:23 `run.<callback@7:23>` (arrow_function)
- L7–7:63 `run.<callback@7:63>` (arrow_function)
- L7–7:231 `run.guard` (arrow_function)
- L8–8:48 `run.<callback@8:48>` (arrow_function)
- L8–8:78 `run.<callback@8:78>` (arrow_function)
- L8–8:156 `run.<callback@8:156>` (arrow_function)
- L8–8:186 `run.<callback@8:186>` (arrow_function)
- L11–11:84 `run.<callback@11:84>` (arrow_function)
- L1 G01 `docs_nexus_x10_endosymbiosis`
- L1 G01 `docs_nexus_x10_endosymbiosis_run`
- L5 G01 `docs_nexus_x10_endosymbiosis_run_check`

## docs/nexus-x10/genesis/atlas_diagnostic.py

- L15–16:0 `digest` (FunctionDef)
- L18–33:0 `cpu_predicates` (FunctionDef)
- L35–41:0 `job_predicates` (FunctionDef)
- L43–83:0 `Observer` (ClassDef)
- L44–53:4 `Observer.__init__` (FunctionDef)
- L55–59:4 `Observer.add` (FunctionDef)
- L61–83:4 `Observer.__call__` (FunctionDef)
- L85–101:0 `main` (FunctionDef)
- L1 G01 `docs_nexus_x10_genesis_atlas_diagnostic`
- L18 G01 `docs_nexus_x10_genesis_atlas_diagnostic_cpu_predicates`
- L15 G01 `docs_nexus_x10_genesis_atlas_diagnostic_digest`
- L35 G01 `docs_nexus_x10_genesis_atlas_diagnostic_job_predicates`
- L85 G01 `docs_nexus_x10_genesis_atlas_diagnostic_main`
- L43 G01 `docs_nexus_x10_genesis_atlas_diagnostic_observer`
- L55 G01 `docs_nexus_x10_genesis_atlas_diagnostic_observer_add`
- L61 G01 `docs_nexus_x10_genesis_atlas_diagnostic_observer_call`
- L44 G01 `docs_nexus_x10_genesis_atlas_diagnostic_observer_init`
- L1 G01 `docs_nexus_x10_genesis_atlas_diagnostic_rationale_1`

## docs/nexus-x10/genesis/benchmark_carrier_demand.py

- L20–21:0 `digest` (FunctionDef)
- L23–43:0 `run_arm` (FunctionDef)
- L45–69:0 `main` (FunctionDef)
- L1 G01 `docs_nexus_x10_genesis_benchmark_carrier_demand`
- L20 G01 `docs_nexus_x10_genesis_benchmark_carrier_demand_digest`
- L45 G01 `docs_nexus_x10_genesis_benchmark_carrier_demand_main`
- L1 G01 `docs_nexus_x10_genesis_benchmark_carrier_demand_rationale_1`
- L23 G01 `docs_nexus_x10_genesis_benchmark_carrier_demand_run_arm`

## docs/nexus-x10/genesis/bounded_registry.py

- L39–40:0 `RegistryError` (ClassDef)
- L42–44:0 `require` (FunctionDef)
- L46–48:0 `sha` (FunctionDef)
- L50–51:0 `digest` (FunctionDef)
- L53–55:0 `kind` (FunctionDef)
- L57–58:0 `wire` (FunctionDef)
- L60–61:0 `decode` (FunctionDef)
- L63–67:0 `file_info` (FunctionDef)
- L69–70:0 `snapshot_id` (FunctionDef)
- L72–74:0 `revision_id` (FunctionDef)
- L76–496:0 `Registry` (ClassDef)
- L82–135:4 `Registry.__init__` (FunctionDef)
- L137–154:4 `Registry._files` (FunctionDef)
- L156–178:4 `Registry._take_lock` (FunctionDef)
- L180–199:4 `Registry._configure` (FunctionDef)
- L201–209:4 `Registry.close` (FunctionDef)
- L211–212:4 `Registry.__enter__` (FunctionDef)
- L214–215:4 `Registry.__exit__` (FunctionDef)
- L217–220:4 `Registry._ready` (FunctionDef)
- L223–242:4 `Registry._txn` (FunctionDef)
- L244–256:4 `Registry._budget` (FunctionDef)
- L258–260:4 `Registry.storage_state` (FunctionDef)
- L262–269:4 `Registry._meta` (FunctionDef)
- L271–273:4 `Registry.snapshot` (FunctionDef)
- L275–280:4 `Registry._tick` (FunctionDef)
- L282–291:4 `Registry._fact` (FunctionDef)
- L293–300:4 `Registry._write_fact` (FunctionDef)
- L302–306:4 `Registry.dependency` (FunctionDef)
- L308–312:4 `Registry._bounded` (FunctionDef)
- L314–328:4 `Registry._closure` (FunctionDef)
- L330–336:4 `Registry._drop` (FunctionDef)
- L338–342:4 `Registry._invalidate` (FunctionDef)
- L344–371:4 `Registry.set_source` (FunctionDef)
- L373–386:4 `Registry.rotate_snapshot` (FunctionDef)
- L388–397:4 `Registry.register_definition` (FunctionDef)
- L399–404:4 `Registry._definition` (FunctionDef)
- L406–412:4 `Registry.revoke_definition` (FunctionDef)
- L414–419:4 `Registry.revoke_cell` (FunctionDef)
- L421–429:4 `Registry._context` (FunctionDef)
- L431–455:4 `Registry.publish` (FunctionDef)
- L457–470:4 `Registry._read` (FunctionDef)
- L472–474:4 `Registry.read` (FunctionDef)
- L476–496:4 `Registry._audit` (FunctionDef)
- L1 G01 `docs_nexus_x10_genesis_bounded_registry`
- L60 G01 `docs_nexus_x10_genesis_bounded_registry_decode`
- L50 G01 `docs_nexus_x10_genesis_bounded_registry_digest`
- L63 G01 `docs_nexus_x10_genesis_bounded_registry_file_info`
- L53 G01 `docs_nexus_x10_genesis_bounded_registry_kind`
- L1 G01 `docs_nexus_x10_genesis_bounded_registry_rationale_1`
- L345 G01 `docs_nexus_x10_genesis_bounded_registry_rationale_345`
- L40 G01 `docs_nexus_x10_genesis_bounded_registry_rationale_40`
- L432 G01 `docs_nexus_x10_genesis_bounded_registry_rationale_432`
- L77 G01 `docs_nexus_x10_genesis_bounded_registry_rationale_77`
- L76 G01 `docs_nexus_x10_genesis_bounded_registry_registry`
- L476 G01 `docs_nexus_x10_genesis_bounded_registry_registry_audit`
- L308 G01 `docs_nexus_x10_genesis_bounded_registry_registry_bounded`
- L244 G01 `docs_nexus_x10_genesis_bounded_registry_registry_budget`
- L201 G01 `docs_nexus_x10_genesis_bounded_registry_registry_close`
- L314 G01 `docs_nexus_x10_genesis_bounded_registry_registry_closure`
- L180 G01 `docs_nexus_x10_genesis_bounded_registry_registry_configure`
- L421 G01 `docs_nexus_x10_genesis_bounded_registry_registry_context`
- L399 G01 `docs_nexus_x10_genesis_bounded_registry_registry_definition`
- L302 G01 `docs_nexus_x10_genesis_bounded_registry_registry_dependency`
- L330 G01 `docs_nexus_x10_genesis_bounded_registry_registry_drop`
- L211 G01 `docs_nexus_x10_genesis_bounded_registry_registry_enter`
- L214 G01 `docs_nexus_x10_genesis_bounded_registry_registry_exit`
- L282 G01 `docs_nexus_x10_genesis_bounded_registry_registry_fact`
- L137 G01 `docs_nexus_x10_genesis_bounded_registry_registry_files`
- L82 G01 `docs_nexus_x10_genesis_bounded_registry_registry_init`
- L338 G01 `docs_nexus_x10_genesis_bounded_registry_registry_invalidate`
- L262 G01 `docs_nexus_x10_genesis_bounded_registry_registry_meta`
- L431 G01 `docs_nexus_x10_genesis_bounded_registry_registry_publish`
- L472 G01 `docs_nexus_x10_genesis_bounded_registry_registry_read`
- L457 G01 `docs_nexus_x10_genesis_bounded_registry_registry_read_be4100`
- L217 G01 `docs_nexus_x10_genesis_bounded_registry_registry_ready`
- L388 G01 `docs_nexus_x10_genesis_bounded_registry_registry_register_definition`
- L414 G01 `docs_nexus_x10_genesis_bounded_registry_registry_revoke_cell`
- L406 G01 `docs_nexus_x10_genesis_bounded_registry_registry_revoke_definition`
- L373 G01 `docs_nexus_x10_genesis_bounded_registry_registry_rotate_snapshot`
- L344 G01 `docs_nexus_x10_genesis_bounded_registry_registry_set_source`
- L271 G01 `docs_nexus_x10_genesis_bounded_registry_registry_snapshot`
- L258 G01 `docs_nexus_x10_genesis_bounded_registry_registry_storage_state`
- L156 G01 `docs_nexus_x10_genesis_bounded_registry_registry_take_lock`
- L275 G01 `docs_nexus_x10_genesis_bounded_registry_registry_tick`
- L223 G01 `docs_nexus_x10_genesis_bounded_registry_registry_txn`
- L293 G01 `docs_nexus_x10_genesis_bounded_registry_registry_write_fact`
- L39 G01 `docs_nexus_x10_genesis_bounded_registry_registryerror`
- L42 G01 `docs_nexus_x10_genesis_bounded_registry_require`
- L72 G01 `docs_nexus_x10_genesis_bounded_registry_revision_id`
- L46 G01 `docs_nexus_x10_genesis_bounded_registry_sha`
- L69 G01 `docs_nexus_x10_genesis_bounded_registry_snapshot_id`
- L57 G01 `docs_nexus_x10_genesis_bounded_registry_wire`

## docs/nexus-x10/genesis/build_portable_harness.py

- L70–78:0 `copy_inputs` (FunctionDef)
- L80–84:0 `pe_x64` (FunctionDef)
- L86–106:0 `copy_python` (FunctionDef)
- L108–114:0 `launchers` (FunctionDef)
- L116–143:0 `build` (FunctionDef)
- L145–147:0 `main` (FunctionDef)
- L1 G01 `docs_nexus_x10_genesis_build_portable_harness`
- L116 G01 `docs_nexus_x10_genesis_build_portable_harness_build`
- L70 G01 `docs_nexus_x10_genesis_build_portable_harness_copy_inputs`
- L86 G01 `docs_nexus_x10_genesis_build_portable_harness_copy_python`
- L108 G01 `docs_nexus_x10_genesis_build_portable_harness_launchers`
- L145 G01 `docs_nexus_x10_genesis_build_portable_harness_main`
- L80 G01 `docs_nexus_x10_genesis_build_portable_harness_pe_x64`
- L1 G01 `docs_nexus_x10_genesis_build_portable_harness_rationale_1`

## docs/nexus-x10/genesis/test_atlas_c17.py

- L23–27:0 `snapshot` (FunctionDef)
- L30–33:0 `contract` (FunctionDef)
- L36–37:0 `output_sha` (FunctionDef)
- L40–213:0 `C17Tests` (ClassDef)
- L41–46:4 `C17Tests.test_profile_separate_fp32` (FunctionDef)
- L48–54:4 `C17Tests.test_low_resource_cap_adaptation` (FunctionDef)
- L56–59:4 `C17Tests.test_floor_holds` (FunctionDef)
- L61–64:4 `C17Tests.test_stale_unknown_or_fixture_as_live_hold` (FunctionDef)
- L66–68:4 `C17Tests.test_invalid_budget_values` (FunctionDef)
- L70–74:4 `C17Tests.test_public_no_authorization_or_unknown_model` (FunctionDef)
- L76–79:4 `C17Tests.test_public_binding_mismatch` (FunctionDef)
- L81–85:4 `C17Tests.test_public_options_and_missing_no_dispatch` (FunctionDef)
- L87–94:4 `C17Tests.test_exact_held_map` (FunctionDef)
- L96–102:4 `C17Tests.test_wrong_map_source_and_rows_hold` (FunctionDef)
- L104–114:4 `C17Tests.test_unprojected_general_type_contract_hold` (FunctionDef)
- L107–110:8 `C17Tests.test_unprojected_general_type_contract_hold.declared` (FunctionDef)
- L116–129:4 `C17Tests.test_actual_original_parity_and_release` (FunctionDef)
- L131–138:4 `C17Tests.test_cap_1_vs_4_and_cache` (FunctionDef)
- L140–144:4 `C17Tests.test_host_revision_and_pressure_before_kv` (FunctionDef)
- L146–149:4 `C17Tests.test_no_midturn_budget_shrink` (FunctionDef)
- L151–155:4 `C17Tests.test_cancellation_and_context` (FunctionDef)
- L157–164:4 `C17Tests.test_file_tampering_and_held_size` (FunctionDef)
- L166–173:4 `C17Tests.test_corrupted_event_fails_closed` (FunctionDef)
- L168–169:8 `C17Tests.test_corrupted_event_fails_closed.wrong` (FunctionDef)
- L175–181:4 `C17Tests.test_unknown_event_fails_closed` (FunctionDef)
- L177–178:8 `C17Tests.test_unknown_event_fails_closed.wrong` (FunctionDef)
- L183–188:4 `C17Tests.test_provider_revision_fails_closed` (FunctionDef)
- L190–196:4 `C17Tests.test_sessions_distinct_and_opaque` (FunctionDef)
- L198–213:4 `C17Tests.test_original_scale_fixture_exact` (FunctionDef)
- L1 G01 `docs_nexus_x10_genesis_test_atlas_c17`
- L40 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests`
- L116 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_actual_original_parity_and_release`
- L151 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_cancellation_and_context`
- L131 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_cap_1_vs_4_and_cache`
- L166 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_corrupted_event_fails_closed`
- L168 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_corrupted_event_fails_closed_wrong`
- L87 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_exact_held_map`
- L157 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_file_tampering_and_held_size`
- L56 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_floor_holds`
- L140 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_host_revision_and_pressure_before_kv`
- L66 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_invalid_budget_values`
- L48 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_low_resource_cap_adaptation`
- L146 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_no_midturn_budget_shrink`
- L198 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_original_scale_fixture_exact`
- L41 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_profile_separate_fp32`
- L183 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_provider_revision_fails_closed`
- L76 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_public_binding_mismatch`
- L70 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_public_no_authorization_or_unknown_model`
- L81 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_public_options_and_missing_no_dispatch`
- L190 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_sessions_distinct_and_opaque`
- L61 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_stale_unknown_or_fixture_as_live_hold`
- L175 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_unknown_event_fails_closed`
- L177 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_unknown_event_fails_closed_wrong`
- L104 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_unprojected_general_type_contract_hold`
- L107 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_unprojected_general_type_contract_hold_declared`
- L96 G01 `docs_nexus_x10_genesis_test_atlas_c17_c17tests_test_wrong_map_source_and_rows_hold`
- L30 G01 `docs_nexus_x10_genesis_test_atlas_c17_contract`
- L36 G01 `docs_nexus_x10_genesis_test_atlas_c17_output_sha`
- L1 G01 `docs_nexus_x10_genesis_test_atlas_c17_rationale_1`
- L23 G01 `docs_nexus_x10_genesis_test_atlas_c17_snapshot`

## docs/nexus-x10/seed_bank.js

- L1–8:0 `run` (function_declaration)
- L2–2:43 `run.generate` (function_declaration)
- L4–4:16 `run.reject` (function_declaration)
- L7–7:66 `run.<callback@7:66>` (arrow_function)
- L1 G01 `docs_nexus_x10_seed_bank`
- L1 G01 `docs_nexus_x10_seed_bank_run`
- L2 G01 `docs_nexus_x10_seed_bank_run_generate`
- L4 G01 `docs_nexus_x10_seed_bank_run_reject`

## research/bce-executable-memory/BCE-008-B/test_core.py

- L9–16:0 `fixture` (FunctionDef)
- L18–109:0 `main` (FunctionDef)
- L20–20:4 `main.check` (FunctionDef)
- L21–24:4 `main.reject` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_008_b_test_core`
- L9 G01 `research_bce_executable_memory_bce_008_b_test_core_fixture`
- L18 G01 `research_bce_executable_memory_bce_008_b_test_core_main`
- L20 G01 `research_bce_executable_memory_bce_008_b_test_core_main_check`
- L21 G01 `research_bce_executable_memory_bce_008_b_test_core_main_reject`
- L1 G01 `research_bce_executable_memory_bce_008_b_test_core_rationale_1`

## research/bce-executable-memory/BCE-008-B/test_reader.py

- L8–8:0 `check` (FunctionDef)
- L11–15:4 `request` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_008_b_test_reader`
- L8 G01 `research_bce_executable_memory_bce_008_b_test_reader_check`
- L1 G01 `research_bce_executable_memory_bce_008_b_test_reader_rationale_1`
- L11 G01 `research_bce_executable_memory_bce_008_b_test_reader_request`

## research/bce-executable-memory/BCE-009/limits.py

- L8–12:0 `apply` (FunctionDef)
- L14–32:0 `launch` (FunctionDef)
- L34–38:0 `bounded_query` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_009_limits`
- L8 G01 `research_bce_executable_memory_bce_009_limits_apply`
- L34 G01 `research_bce_executable_memory_bce_009_limits_bounded_query`
- L14 G01 `research_bce_executable_memory_bce_009_limits_launch`
- L1 G01 `research_bce_executable_memory_bce_009_limits_rationale_1`
- L15 G01 `research_bce_executable_memory_bce_009_limits_rationale_15`
- L35 G01 `research_bce_executable_memory_bce_009_limits_rationale_35`

## research/bce-executable-memory/BCE-009/serve.py

- L9–50:0 `serve` (FunctionDef)
- L15–15:8 `serve.packet` (FunctionDef)
- L16–47:8 `serve.Handler` (ClassDef)
- L17–19:12 `serve.Handler.allowed` (FunctionDef)
- L20–22:12 `serve.Handler.send` (FunctionDef)
- L23–27:12 `serve.Handler.do_GET` (FunctionDef)
- L28–46:12 `serve.Handler.do_POST` (FunctionDef)
- L47–47:12 `serve.Handler.log_message` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_009_serve`
- L1 G01 `research_bce_executable_memory_bce_009_serve_rationale_1`
- L9 G01 `research_bce_executable_memory_bce_009_serve_serve`
- L17 G01 `research_bce_executable_memory_bce_009_serve_serve_allowed`
- L23 G01 `research_bce_executable_memory_bce_009_serve_serve_do_get`
- L28 G01 `research_bce_executable_memory_bce_009_serve_serve_do_post`
- L47 G01 `research_bce_executable_memory_bce_009_serve_serve_log_message`
- L15 G01 `research_bce_executable_memory_bce_009_serve_serve_packet`
- L20 G01 `research_bce_executable_memory_bce_009_serve_serve_send`

## research/bce-executable-memory/BCE-009/workloads.py

- L8–45:0 `fixtures` (FunctionDef)
- L47–74:0 `Direct` (ClassDef)
- L49–51:4 `Direct.__init__` (FunctionDef)
- L52–52:4 `Direct.add` (FunctionDef)
- L53–53:4 `Direct.revoke` (FunctionDef)
- L54–74:4 `Direct.query` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_009_workloads`
- L47 G01 `research_bce_executable_memory_bce_009_workloads_direct`
- L52 G01 `research_bce_executable_memory_bce_009_workloads_direct_add`
- L49 G01 `research_bce_executable_memory_bce_009_workloads_direct_init`
- L54 G01 `research_bce_executable_memory_bce_009_workloads_direct_query`
- L53 G01 `research_bce_executable_memory_bce_009_workloads_direct_revoke`
- L8 G01 `research_bce_executable_memory_bce_009_workloads_fixtures`
- L1 G01 `research_bce_executable_memory_bce_009_workloads_rationale_1`
- L48 G01 `research_bce_executable_memory_bce_009_workloads_rationale_48`

## research/bce-executable-memory/BCE-011-B/ci_build.py

- L7–8:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_011_b_ci_build`
- L1 G01 `research_bce_executable_memory_bce_011_b_ci_build_rationale_1`
- L7 G01 `research_bce_executable_memory_bce_011_b_ci_build_run`

## research/bce-executable-memory/BCE-011-B/src/lib.rs

- L1 G01 `research_bce_executable_memory_bce_011_b_src_lib`
- L15 G01 `research_bce_executable_memory_bce_011_b_src_lib_arr`
- L16 G01 `research_bce_executable_memory_bce_011_b_src_lib_canon`
- L45 G01 `research_bce_executable_memory_bce_011_b_src_lib_cell`
- L70 G01 `research_bce_executable_memory_bce_011_b_src_lib_ddl`
- L42 G01 `research_bce_executable_memory_bce_011_b_src_lib_deps`
- L13 G01 `research_bce_executable_memory_bce_011_b_src_lib_err`
- L95 G01 `research_bce_executable_memory_bce_011_b_src_lib_exact_id_encoding`
- L25 G01 `research_bce_executable_memory_bce_011_b_src_lib_head`
- L18 G01 `research_bce_executable_memory_bce_011_b_src_lib_hex_id`
- L11 G01 `research_bce_executable_memory_bce_011_b_src_lib_id`
- L17 G01 `research_bce_executable_memory_bce_011_b_src_lib_id_87ea5d`
- L24 G01 `research_bce_executable_memory_bce_011_b_src_lib_is_var`
- L73 G01 `research_bce_executable_memory_bce_011_b_src_lib_load`
- L97 G01 `research_bce_executable_memory_bce_011_b_src_lib_macro_hygiene`
- L9 G01 `research_bce_executable_memory_bce_011_b_src_lib_max_body`
- L8 G01 `research_bce_executable_memory_bce_011_b_src_lib_max_bytes`
- L23 G01 `research_bce_executable_memory_bce_011_b_src_lib_parse_id`
- L29 G01 `research_bce_executable_memory_bce_011_b_src_lib_path_to_key`
- L12 G01 `research_bce_executable_memory_bce_011_b_src_lib_posting`
- L96 G01 `research_bce_executable_memory_bce_011_b_src_lib_prefix_address_unique`
- L28 G01 `research_bce_executable_memory_bce_011_b_src_lib_prefix_keys`
- L7 G01 `research_bce_executable_memory_bce_011_b_src_lib_r`
- L14 G01 `research_bce_executable_memory_bce_011_b_src_lib_s`
- L72 G01 `research_bce_executable_memory_bce_011_b_src_lib_sequence`
- L10 G01 `research_bce_executable_memory_bce_011_b_src_lib_slot`
- L47 G01 `research_bce_executable_memory_bce_011_b_src_lib_state`
- L54 G01 `research_bce_executable_memory_bce_011_b_src_lib_state_active`
- L53 G01 `research_bce_executable_memory_bce_011_b_src_lib_state_cell`
- L55 G01 `research_bce_executable_memory_bce_011_b_src_lib_state_check_cell`
- L68 G01 `research_bce_executable_memory_bce_011_b_src_lib_state_closure`
- L63 G01 `research_bce_executable_memory_bce_011_b_src_lib_state_descend`
- L61 G01 `research_bce_executable_memory_bce_011_b_src_lib_state_disable`
- L64 G01 `research_bce_executable_memory_bce_011_b_src_lib_state_find`
- L59 G01 `research_bce_executable_memory_bce_011_b_src_lib_state_index`
- L60 G01 `research_bce_executable_memory_bce_011_b_src_lib_state_insert`
- L66 G01 `research_bce_executable_memory_bce_011_b_src_lib_state_inspect`
- L65 G01 `research_bce_executable_memory_bce_011_b_src_lib_state_lookup`
- L67 G01 `research_bce_executable_memory_bce_011_b_src_lib_state_snapshot`
- L62 G01 `research_bce_executable_memory_bce_011_b_src_lib_state_sorted_ids`
- L76 G01 `research_bce_executable_memory_bce_011_b_src_lib_store`
- L82 G01 `research_bce_executable_memory_bce_011_b_src_lib_store_add`
- L89 G01 `research_bce_executable_memory_bce_011_b_src_lib_store_benchmark`
- L83 G01 `research_bce_executable_memory_bce_011_b_src_lib_store_compose`
- L88 G01 `research_bce_executable_memory_bce_011_b_src_lib_store_find`
- L81 G01 `research_bce_executable_memory_bce_011_b_src_lib_store_fresh`
- L85 G01 `research_bce_executable_memory_bce_011_b_src_lib_store_import`
- L86 G01 `research_bce_executable_memory_bce_011_b_src_lib_store_inspect`
- L78 G01 `research_bce_executable_memory_bce_011_b_src_lib_store_open`
- L84 G01 `research_bce_executable_memory_bce_011_b_src_lib_store_revoke`
- L87 G01 `research_bce_executable_memory_bce_011_b_src_lib_store_snapshot`
- L27 G01 `research_bce_executable_memory_bce_011_b_src_lib_tags`
- L26 G01 `research_bce_executable_memory_bce_011_b_src_lib_text`
- L31 G01 `research_bce_executable_memory_bce_011_b_src_lib_unfold`
- L43 G01 `research_bce_executable_memory_bce_011_b_src_lib_validate`
- L71 G01 `research_bce_executable_memory_bce_011_b_src_lib_version`

## research/bce-executable-memory/BCE-011-C/Cargo.toml


## research/bce-executable-memory/BCE-011-C/src/lib.rs

- L1 G01 `research_bce_executable_memory_bce_011_c_src_lib`
- L19 G01 `research_bce_executable_memory_bce_011_c_src_lib_aj`
- L11 G01 `research_bce_executable_memory_bce_011_c_src_lib_atom`
- L18 G01 `research_bce_executable_memory_bce_011_c_src_lib_atom_c6f571`
- L24 G01 `research_bce_executable_memory_bce_011_c_src_lib_base`
- L27 G01 `research_bce_executable_memory_bce_011_c_src_lib_bind`
- L13 G01 `research_bce_executable_memory_bce_011_c_src_lib_demand`
- L67 G01 `research_bce_executable_memory_bce_011_c_src_lib_engine`
- L76 G01 `research_bce_executable_memory_bce_011_c_src_lib_engine_add`
- L80 G01 `research_bce_executable_memory_bce_011_c_src_lib_engine_cache_put`
- L79 G01 `research_bce_executable_memory_bce_011_c_src_lib_engine_compose`
- L70 G01 `research_bce_executable_memory_bce_011_c_src_lib_engine_fresh`
- L78 G01 `research_bce_executable_memory_bce_011_c_src_lib_engine_import`
- L72 G01 `research_bce_executable_memory_bce_011_c_src_lib_engine_inspect`
- L73 G01 `research_bce_executable_memory_bce_011_c_src_lib_engine_metrics`
- L69 G01 `research_bce_executable_memory_bce_011_c_src_lib_engine_open`
- L82 G01 `research_bce_executable_memory_bce_011_c_src_lib_engine_query`
- L83 G01 `research_bce_executable_memory_bce_011_c_src_lib_engine_query_inner`
- L75 G01 `research_bce_executable_memory_bce_011_c_src_lib_engine_refresh`
- L81 G01 `research_bce_executable_memory_bce_011_c_src_lib_engine_reuse`
- L77 G01 `research_bce_executable_memory_bce_011_c_src_lib_engine_revoke`
- L74 G01 `research_bce_executable_memory_bce_011_c_src_lib_engine_set_cache`
- L71 G01 `research_bce_executable_memory_bce_011_c_src_lib_engine_snapshot`
- L66 G01 `research_bce_executable_memory_bce_011_c_src_lib_entry`
- L12 G01 `research_bce_executable_memory_bce_011_c_src_lib_env`
- L25 G01 `research_bce_executable_memory_bce_011_c_src_lib_err`
- L50 G01 `research_bce_executable_memory_bce_011_c_src_lib_eval`
- L61 G01 `research_bce_executable_memory_bce_011_c_src_lib_eval_bfs`
- L62 G01 `research_bce_executable_memory_bce_011_c_src_lib_eval_conflicts`
- L54 G01 `research_bce_executable_memory_bce_011_c_src_lib_eval_emit`
- L63 G01 `research_bce_executable_memory_bce_011_c_src_lib_eval_finish`
- L60 G01 `research_bce_executable_memory_bce_011_c_src_lib_eval_horn`
- L56 G01 `research_bce_executable_memory_bce_011_c_src_lib_eval_join`
- L52 G01 `research_bce_executable_memory_bce_011_c_src_lib_eval_new`
- L55 G01 `research_bce_executable_memory_bce_011_c_src_lib_eval_put`
- L64 G01 `research_bce_executable_memory_bce_011_c_src_lib_eval_result`
- L53 G01 `research_bce_executable_memory_bce_011_c_src_lib_eval_tick`
- L30 G01 `research_bce_executable_memory_bce_011_c_src_lib_guard_type`
- L29 G01 `research_bce_executable_memory_bce_011_c_src_lib_head`
- L38 G01 `research_bce_executable_memory_bce_011_c_src_lib_index`
- L45 G01 `research_bce_executable_memory_bce_011_c_src_lib_index_demand`
- L44 G01 `research_bce_executable_memory_bce_011_c_src_lib_index_deps`
- L42 G01 `research_bce_executable_memory_bce_011_c_src_lib_index_facts`
- L46 G01 `research_bce_executable_memory_bce_011_c_src_lib_index_graph`
- L43 G01 `research_bce_executable_memory_bce_011_c_src_lib_index_has`
- L40 G01 `research_bce_executable_memory_bce_011_c_src_lib_index_new`
- L41 G01 `research_bce_executable_memory_bce_011_c_src_lib_index_rules`
- L28 G01 `research_bce_executable_memory_bce_011_c_src_lib_inst`
- L85 G01 `research_bce_executable_memory_bce_011_c_src_lib_int_order`
- L22 G01 `research_bce_executable_memory_bce_011_c_src_lib_opp`
- L23 G01 `research_bce_executable_memory_bce_011_c_src_lib_other`
- L20 G01 `research_bce_executable_memory_bce_011_c_src_lib_p`
- L48 G01 `research_bce_executable_memory_bce_011_c_src_lib_p_of`
- L49 G01 `research_bce_executable_memory_bce_011_c_src_lib_proof`
- L85 G01 `research_bce_executable_memory_bce_011_c_src_lib_repeated_var`
- L32 G01 `research_bce_executable_memory_bce_011_c_src_lib_rule`
- L36 G01 `research_bce_executable_memory_bce_011_c_src_lib_rule_apply`
- L35 G01 `research_bce_executable_memory_bce_011_c_src_lib_rule_new`
- L14 G01 `research_bce_executable_memory_bce_011_c_src_lib_schema`
- L33 G01 `research_bce_executable_memory_bce_011_c_src_lib_schemavars`
- L85 G01 `research_bce_executable_memory_bce_011_c_src_lib_signed`
- L10 G01 `research_bce_executable_memory_bce_011_c_src_lib_term`
- L16 G01 `research_bce_executable_memory_bce_011_c_src_lib_term_2a4c3b`
- L10 G01 `research_bce_executable_memory_bce_011_c_src_lib_term_int`
- L10 G01 `research_bce_executable_memory_bce_011_c_src_lib_term_text`
- L17 G01 `research_bce_executable_memory_bce_011_c_src_lib_tjson`
- L15 G01 `research_bce_executable_memory_bce_011_c_src_lib_txt`
- L26 G01 `research_bce_executable_memory_bce_011_c_src_lib_val`
- L21 G01 `research_bce_executable_memory_bce_011_c_src_lib_var`

## research/bce-executable-memory/BCE-011-C/test_reasoning.py

- L12–14:0 `ck` (FunctionDef)
- L15–15:0 `fact` (FunctionDef)
- L16–16:0 `rule` (FunctionDef)
- L17–17:0 `sig` (FunctionDef)
- L18–20:0 `snapshot` (FunctionDef)
- L21–37:0 `Child` (ClassDef)
- L22–22:4 `Child.__init__` (FunctionDef)
- L23–23:4 `Child.__enter__` (FunctionDef)
- L24–30:4 `Child.__exit__` (FunctionDef)
- L31–34:4 `Child.req` (FunctionDef)
- L35–36:4 `Child.ok` (FunctionDef)
- L37–37:4 `Child.query` (FunctionDef)
- L38–77:0 `proof_check` (FunctionDef)
- L42–76:4 `proof_check.visit` (FunctionDef)
- L50–56:12 `proof_check.visit.bind` (FunctionDef)
- L57–68:12 `proof_check.visit.guards` (FunctionDef)
- L58–58:16 `proof_check.visit.guards.val` (FunctionDef)
- L69–74:12 `proof_check.visit.search` (FunctionDef)
- L78–79:0 `both_add` (FunctionDef)
- L80–80:0 `both_revoke` (FunctionDef)
- L81–82:0 `compare` (FunctionDef)
- L85–105:0 `graph_tests` (FunctionDef)
- L106–117:0 `learning_tests` (FunctionDef)
- L118–135:0 `access_mutations` (FunctionDef)
- L136–152:0 `heldout_tests` (FunctionDef)
- L154–168:0 `peak` (FunctionDef)
- L162–162:8 `peak.Counters` (ClassDef)
- L169–198:0 `benchmark` (FunctionDef)
- L178–190:12 `benchmark.phase` (FunctionDef)
- L199–213:0 `python_worker` (FunctionDef)
- L215–235:0 `matched_process` (FunctionDef)
- L237–246:0 `oracle` (FunctionDef)
- L247–250:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_011_c_test_reasoning`
- L118 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_access_mutations`
- L169 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_benchmark`
- L178 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_benchmark_phase`
- L78 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_both_add`
- L80 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_both_revoke`
- L21 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_child`
- L23 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_child_enter`
- L24 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_child_exit`
- L22 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_child_init`
- L35 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_child_ok`
- L37 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_child_query`
- L31 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_child_req`
- L12 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_ck`
- L81 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_compare`
- L15 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_fact`
- L85 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_graph_tests`
- L136 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_heldout_tests`
- L106 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_learning_tests`
- L247 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_main`
- L215 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_matched_process`
- L237 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_oracle`
- L154 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_peak`
- L38 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_proof_check`
- L42 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_proof_check_visit`
- L50 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_proof_check_visit_bind`
- L57 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_proof_check_visit_guards`
- L58 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_proof_check_visit_guards_val`
- L69 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_proof_check_visit_search`
- L199 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_python_worker`
- L1 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_rationale_1`
- L155 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_rationale_155`
- L216 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_rationale_216`
- L16 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_rule`
- L17 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_sig`
- L18 G01 `research_bce_executable_memory_bce_011_c_test_reasoning_snapshot`

## research/bce-executable-memory/BCE-011-D/Cargo.toml


## research/bce-executable-memory/BCE-013/compiler.py

- L24–26:0 `record` (FunctionDef)
- L28–28:0 `fact` (FunctionDef)
- L29–29:0 `rule` (FunctionDef)
- L30–41:0 `compile_proposal` (FunctionDef)
- L43–51:0 `quarantine` (FunctionDef)
- L53–61:0 `verify_packet` (FunctionDef)
- L63–67:0 `direct_first` (FunctionDef)
- L69–96:0 `Backend` (ClassDef)
- L71–71:4 `Backend.__init__` (FunctionDef)
- L72–81:4 `Backend.add` (FunctionDef)
- L82–96:4 `Backend.native` (FunctionDef)
- L85–95:8 `Backend.native.Oracle` (ClassDef)
- L87–87:12 `Backend.native.Oracle.__init__` (FunctionDef)
- L88–95:12 `Backend.native.Oracle.query` (FunctionDef)
- L98–101:0 `exact_rows` (FunctionDef)
- L103–117:0 `exercise` (FunctionDef)
- L119–149:0 `OwnerSession` (ClassDef)
- L123–123:4 `OwnerSession.__init__` (FunctionDef)
- L124–128:4 `OwnerSession.prepare` (FunctionDef)
- L129–131:4 `OwnerSession.authorize` (FunctionDef)
- L132–149:4 `OwnerSession.admit` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_013_compiler`
- L69 G01 `research_bce_executable_memory_bce_013_compiler_backend`
- L72 G01 `research_bce_executable_memory_bce_013_compiler_backend_add`
- L71 G01 `research_bce_executable_memory_bce_013_compiler_backend_init`
- L82 G01 `research_bce_executable_memory_bce_013_compiler_backend_native`
- L87 G01 `research_bce_executable_memory_bce_013_compiler_backend_native_init`
- L88 G01 `research_bce_executable_memory_bce_013_compiler_backend_native_query`
- L30 G01 `research_bce_executable_memory_bce_013_compiler_compile_proposal`
- L63 G01 `research_bce_executable_memory_bce_013_compiler_direct_first`
- L98 G01 `research_bce_executable_memory_bce_013_compiler_exact_rows`
- L103 G01 `research_bce_executable_memory_bce_013_compiler_exercise`
- L28 G01 `research_bce_executable_memory_bce_013_compiler_fact`
- L119 G01 `research_bce_executable_memory_bce_013_compiler_ownersession`
- L132 G01 `research_bce_executable_memory_bce_013_compiler_ownersession_admit`
- L129 G01 `research_bce_executable_memory_bce_013_compiler_ownersession_authorize`
- L123 G01 `research_bce_executable_memory_bce_013_compiler_ownersession_init`
- L124 G01 `research_bce_executable_memory_bce_013_compiler_ownersession_prepare`
- L43 G01 `research_bce_executable_memory_bce_013_compiler_quarantine`
- L1 G01 `research_bce_executable_memory_bce_013_compiler_rationale_1`
- L104 G01 `research_bce_executable_memory_bce_013_compiler_rationale_104`
- L120 G01 `research_bce_executable_memory_bce_013_compiler_rationale_120`
- L44 G01 `research_bce_executable_memory_bce_013_compiler_rationale_44`
- L64 G01 `research_bce_executable_memory_bce_013_compiler_rationale_64`
- L70 G01 `research_bce_executable_memory_bce_013_compiler_rationale_70`
- L24 G01 `research_bce_executable_memory_bce_013_compiler_record`
- L29 G01 `research_bce_executable_memory_bce_013_compiler_rule`
- L53 G01 `research_bce_executable_memory_bce_013_compiler_verify_packet`

## research/bce-executable-memory/BCE-014/windows_handle_probe.py

- L7–49:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_014_windows_handle_probe`
- L7 G01 `research_bce_executable_memory_bce_014_windows_handle_probe_main`
- L1 G01 `research_bce_executable_memory_bce_014_windows_handle_probe_rationale_1`

## research/bce-executable-memory/BCE-016/qualify.py

- L10–30:0 `equivalent` (FunctionDef)
- L17–27:8 `equivalent.visit` (FunctionDef)
- L32–40:0 `tokens` (FunctionDef)
- L42–52:0 `report` (FunctionDef)
- L54–103:0 `run` (FunctionDef)
- L59–59:4 `run.event` (FunctionDef)
- L105–110:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_016_qualify`
- L10 G01 `research_bce_executable_memory_bce_016_qualify_equivalent`
- L17 G01 `research_bce_executable_memory_bce_016_qualify_equivalent_visit`
- L105 G01 `research_bce_executable_memory_bce_016_qualify_main`
- L1 G01 `research_bce_executable_memory_bce_016_qualify_rationale_1`
- L42 G01 `research_bce_executable_memory_bce_016_qualify_report`
- L54 G01 `research_bce_executable_memory_bce_016_qualify_run`
- L59 G01 `research_bce_executable_memory_bce_016_qualify_run_event`
- L32 G01 `research_bce_executable_memory_bce_016_qualify_tokens`

## research/bce-executable-memory/BCE-017/studio.py

- L23–24:0 `need` (FunctionDef)
- L26–26:0 `encode` (FunctionDef)
- L27–27:0 `digest` (FunctionDef)
- L28–29:0 `write` (FunctionDef)
- L31–39:0 `clean_fact` (FunctionDef)
- L41–132:0 `Store` (ClassDef)
- L42–53:4 `Store.__init__` (FunctionDef)
- L54–54:4 `Store.__enter__` (FunctionDef)
- L55–55:4 `Store.__exit__` (FunctionDef)
- L56–56:4 `Store.close` (FunctionDef)
- L57–74:4 `Store.call` (FunctionDef)
- L75–80:4 `Store.open` (FunctionDef)
- L81–90:4 `Store.publish` (FunctionDef)
- L91–98:4 `Store.state` (FunctionDef)
- L99–106:4 `Store.package` (FunctionDef)
- L107–111:4 `Store.preview` (FunctionDef)
- L112–120:4 `Store.commit` (FunctionDef)
- L121–124:4 `Store.revoke` (FunctionDef)
- L125–132:4 `Store.query` (FunctionDef)
- L134–162:0 `server` (FunctionDef)
- L136–161:4 `server.Handler` (ClassDef)
- L137–137:8 `server.Handler.setup` (FunctionDef)
- L138–139:8 `server.Handler.allowed` (FunctionDef)
- L140–141:8 `server.Handler.send` (FunctionDef)
- L142–149:8 `server.Handler.do_GET` (FunctionDef)
- L150–160:8 `server.Handler.do_POST` (FunctionDef)
- L161–161:8 `server.Handler.log_message` (FunctionDef)
- L164–171:0 `main` (FunctionDef)
- L31 G01 `research_bce_executable_memory_bce_017_studio_clean_fact`
- L27 G01 `research_bce_executable_memory_bce_017_studio_digest`
- L26 G01 `research_bce_executable_memory_bce_017_studio_encode`
- L164 G01 `research_bce_executable_memory_bce_017_studio_main`
- L23 G01 `research_bce_executable_memory_bce_017_studio_need`
- L1 G01 `research_bce_executable_memory_bce_017_studio_py_research_bce_executable_memory_bce_017_studio`
- L1 G01 `research_bce_executable_memory_bce_017_studio_rationale_1`
- L134 G01 `research_bce_executable_memory_bce_017_studio_server`
- L138 G01 `research_bce_executable_memory_bce_017_studio_server_allowed`
- L142 G01 `research_bce_executable_memory_bce_017_studio_server_do_get`
- L150 G01 `research_bce_executable_memory_bce_017_studio_server_do_post`
- L161 G01 `research_bce_executable_memory_bce_017_studio_server_log_message`
- L140 G01 `research_bce_executable_memory_bce_017_studio_server_send`
- L137 G01 `research_bce_executable_memory_bce_017_studio_server_setup`
- L41 G01 `research_bce_executable_memory_bce_017_studio_store`
- L57 G01 `research_bce_executable_memory_bce_017_studio_store_call`
- L56 G01 `research_bce_executable_memory_bce_017_studio_store_close`
- L112 G01 `research_bce_executable_memory_bce_017_studio_store_commit`
- L54 G01 `research_bce_executable_memory_bce_017_studio_store_enter`
- L55 G01 `research_bce_executable_memory_bce_017_studio_store_exit`
- L42 G01 `research_bce_executable_memory_bce_017_studio_store_init`
- L75 G01 `research_bce_executable_memory_bce_017_studio_store_open`
- L99 G01 `research_bce_executable_memory_bce_017_studio_store_package`
- L107 G01 `research_bce_executable_memory_bce_017_studio_store_preview`
- L81 G01 `research_bce_executable_memory_bce_017_studio_store_publish`
- L125 G01 `research_bce_executable_memory_bce_017_studio_store_query`
- L121 G01 `research_bce_executable_memory_bce_017_studio_store_revoke`
- L91 G01 `research_bce_executable_memory_bce_017_studio_store_state`
- L28 G01 `research_bce_executable_memory_bce_017_studio_write`

## research/bce-executable-memory/BCE-017/test_render.py

- L6–28:0 `main` (FunctionDef)
- L14–17:4 `main.ck` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_017_test_render`
- L6 G01 `research_bce_executable_memory_bce_017_test_render_main`
- L14 G01 `research_bce_executable_memory_bce_017_test_render_main_ck`
- L1 G01 `research_bce_executable_memory_bce_017_test_render_rationale_1`

## research/bce-executable-memory/BCE-018/evolution.html


## research/bce-executable-memory/BCE-018/evolution.js

- L2–2:8 `$` (arrow_function)
- L4–4:13 `pretty` (arrow_function)
- L5–5:0 `note` (function_declaration)
- L6–6:0 `el` (function_declaration)
- L7–7:0 `button` (function_declaration)
- L7–7:78 `button.<callback@7:78>` (arrow_function)
- L8–8:0 `api` (function_declaration)
- L9–9:0 `panel` (function_declaration)
- L9–9:65 `panel.<callback@9:65>` (arrow_function)
- L9–9:140 `panel.<callback@9:140>` (arrow_function)
- L10–10:0 `clear` (function_declaration)
- L11–11:0 `navigate` (function_declaration)
- L11–11:397 `navigate.<callback@11:397>` (arrow_function)
- L11–11:462 `navigate.<callback@11:397>.<callback@11:462>` (arrow_function)
- L11–11:617 `navigate.<callback@11:617>` (arrow_function)
- L11–11:743 `navigate.<callback@11:617>.<callback@11:743>` (arrow_function)
- L12–12:0 `inspect` (function_declaration)
- L12–12:174 `inspect.<callback@12:174>` (arrow_function)
- L12–12:186 `inspect.<callback@12:174>.<callback@12:186>` (arrow_function)
- L12–12:223 `inspect.<callback@12:174>.<callback@12:186>.<callback@12:223>` (arrow_function)
- L13–13:0 `history` (function_declaration)
- L13–13:99 `history.<callback@13:99>` (arrow_function)
- L13–13:279 `history.<callback@13:99>.<callback@13:279>` (arrow_function)
- L14–14:0 `guard` (function_declaration)
- L15–15:50 `<callback@15:50>` (arrow_function)
- L15–15:80 `<callback@15:50>.<callback@15:80>` (arrow_function)
- L15–15:90 `<callback@15:50>.<callback@15:80>.<callback@15:90>` (arrow_function)
- L16–16:37 `<callback@16:37>` (arrow_function)
- L16–16:47 `<callback@16:37>.<callback@16:47>` (arrow_function)
- L16–16:94 `<callback@16:37>.<callback@16:47>.<callback@16:94>` (arrow_function)
- L16–16:184 `<callback@16:184>` (arrow_function)
- L16–16:194 `<callback@16:184>.<callback@16:194>` (arrow_function)
- L16–16:284 `<callback@16:284>` (arrow_function)
- L16–16:294 `<callback@16:284>.<callback@16:294>` (arrow_function)
- L16–16:378 `<callback@16:378>` (arrow_function)
- L16–16:388 `<callback@16:378>.<callback@16:388>` (arrow_function)
- L16–16:711 `<callback@16:711>` (arrow_function)
- L16–16:721 `<callback@16:711>.<callback@16:721>` (arrow_function)
- L16–16:1003 `<callback@16:1003>` (arrow_function)
- L8 G01 `research_bce_executable_memory_bce_018_evolution_api`
- L7 G01 `research_bce_executable_memory_bce_018_evolution_button`
- L10 G01 `research_bce_executable_memory_bce_018_evolution_clear`
- L3 G01 `research_bce_executable_memory_bce_018_evolution_clues`
- L6 G01 `research_bce_executable_memory_bce_018_evolution_el`
- L14 G01 `research_bce_executable_memory_bce_018_evolution_guard`
- L13 G01 `research_bce_executable_memory_bce_018_evolution_history`
- L12 G01 `research_bce_executable_memory_bce_018_evolution_inspect`
- L1 G01 `research_bce_executable_memory_bce_018_evolution_js_research_bce_executable_memory_bce_018_evolution`
- L11 G01 `research_bce_executable_memory_bce_018_evolution_navigate`
- L5 G01 `research_bce_executable_memory_bce_018_evolution_note`
- L9 G01 `research_bce_executable_memory_bce_018_evolution_panel`
- L3 G01 `research_bce_executable_memory_bce_018_evolution_path`
- L4 G01 `research_bce_executable_memory_bce_018_evolution_pretty`

## research/bce-executable-memory/BCE-019/test_render.py

- L8–28:0 `main` (FunctionDef)
- L10–13:1 `main.ck` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_019_test_render`
- L8 G01 `research_bce_executable_memory_bce_019_test_render_main`
- L10 G01 `research_bce_executable_memory_bce_019_test_render_main_ck`
- L1 G01 `research_bce_executable_memory_bce_019_test_render_rationale_1`

## research/bce-executable-memory/BCE-020/test_imagination.py

- L5–5:0 `atom` (FunctionDef)
- L6–6:0 `change` (FunctionDef)
- L7–7:0 `branch` (FunctionDef)
- L8–72:0 `Test` (ClassDef)
- L9–12:1 `Test.setUp` (FunctionDef)
- L13–13:1 `Test.run_scenarios` (FunctionDef)
- L14–25:1 `Test.test_arithmetic` (FunctionDef)
- L26–33:1 `Test.test_graph_and_negatives` (FunctionDef)
- L34–38:1 `Test.test_contract` (FunctionDef)
- L39–45:1 `Test.test_capacity` (FunctionDef)
- L46–59:1 `Test.test_exact_oracle_and_tamper` (FunctionDef)
- L60–72:1 `Test.test_http` (FunctionDef)
- L65–68:4 `Test.test_http.req` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_020_test_imagination`
- L5 G01 `research_bce_executable_memory_bce_020_test_imagination_atom`
- L7 G01 `research_bce_executable_memory_bce_020_test_imagination_branch`
- L6 G01 `research_bce_executable_memory_bce_020_test_imagination_change`
- L8 G01 `research_bce_executable_memory_bce_020_test_imagination_test`
- L13 G01 `research_bce_executable_memory_bce_020_test_imagination_test_run_scenarios`
- L9 G01 `research_bce_executable_memory_bce_020_test_imagination_test_setup`
- L14 G01 `research_bce_executable_memory_bce_020_test_imagination_test_test_arithmetic`
- L39 G01 `research_bce_executable_memory_bce_020_test_imagination_test_test_capacity`
- L34 G01 `research_bce_executable_memory_bce_020_test_imagination_test_test_contract`
- L46 G01 `research_bce_executable_memory_bce_020_test_imagination_test_test_exact_oracle_and_tamper`
- L26 G01 `research_bce_executable_memory_bce_020_test_imagination_test_test_graph_and_negatives`
- L60 G01 `research_bce_executable_memory_bce_020_test_imagination_test_test_http`
- L65 G01 `research_bce_executable_memory_bce_020_test_imagination_test_test_http_req`

## research/bce-executable-memory/BCE-021/plasticity.html


## research/bce-executable-memory/BCE-021/plasticity.py

- L13–18:0 `validate_snapshot` (FunctionDef)
- L20–22:0 `manifest_capacity` (FunctionDef)
- L24–28:0 `macro_check` (FunctionDef)
- L30–134:0 `Store` (ClassDef)
- L31–33:4 `Store.__init__` (FunctionDef)
- L35–36:4 `Store.macro_state` (FunctionDef)
- L38–47:4 `Store.consolidate_preview` (FunctionDef)
- L49–58:4 `Store.consolidate` (FunctionDef)
- L60–68:4 `Store.reuse` (FunctionDef)
- L70–75:4 `Store.cascade_preview` (FunctionDef)
- L77–78:4 `Store.revoke` (FunctionDef)
- L80–87:4 `Store.cascade` (FunctionDef)
- L89–91:4 `Store.restore` (FunctionDef)
- L93–98:4 `Store.export_bundle` (FunctionDef)
- L100–103:4 `Store.export_data` (FunctionDef)
- L105–122:4 `Store._build_bundle` (FunctionDef)
- L124–129:4 `Store.bundle_preview` (FunctionDef)
- L131–134:4 `Store.bundle_import` (FunctionDef)
- L137–174:0 `server` (FunctionDef)
- L139–173:4 `server.Handler` (ClassDef)
- L140–150:8 `server.Handler.do_GET` (FunctionDef)
- L151–158:8 `server.Handler.send` (FunctionDef)
- L159–173:8 `server.Handler.do_POST` (FunctionDef)
- L176–182:0 `main` (FunctionDef)
- L24 G01 `research_bce_executable_memory_bce_021_plasticity_macro_check`
- L176 G01 `research_bce_executable_memory_bce_021_plasticity_main`
- L20 G01 `research_bce_executable_memory_bce_021_plasticity_manifest_capacity`
- L1 G01 `research_bce_executable_memory_bce_021_plasticity_py_research_bce_executable_memory_bce_021_plasticity`
- L1 G01 `research_bce_executable_memory_bce_021_plasticity_rationale_1`
- L137 G01 `research_bce_executable_memory_bce_021_plasticity_server`
- L140 G01 `research_bce_executable_memory_bce_021_plasticity_server_do_get`
- L159 G01 `research_bce_executable_memory_bce_021_plasticity_server_do_post`
- L151 G01 `research_bce_executable_memory_bce_021_plasticity_server_send`
- L30 G01 `research_bce_executable_memory_bce_021_plasticity_store`
- L105 G01 `research_bce_executable_memory_bce_021_plasticity_store_build_bundle`
- L131 G01 `research_bce_executable_memory_bce_021_plasticity_store_bundle_import`
- L124 G01 `research_bce_executable_memory_bce_021_plasticity_store_bundle_preview`
- L80 G01 `research_bce_executable_memory_bce_021_plasticity_store_cascade`
- L70 G01 `research_bce_executable_memory_bce_021_plasticity_store_cascade_preview`
- L49 G01 `research_bce_executable_memory_bce_021_plasticity_store_consolidate`
- L38 G01 `research_bce_executable_memory_bce_021_plasticity_store_consolidate_preview`
- L93 G01 `research_bce_executable_memory_bce_021_plasticity_store_export_bundle`
- L100 G01 `research_bce_executable_memory_bce_021_plasticity_store_export_data`
- L31 G01 `research_bce_executable_memory_bce_021_plasticity_store_init`
- L35 G01 `research_bce_executable_memory_bce_021_plasticity_store_macro_state`
- L89 G01 `research_bce_executable_memory_bce_021_plasticity_store_restore`
- L60 G01 `research_bce_executable_memory_bce_021_plasticity_store_reuse`
- L77 G01 `research_bce_executable_memory_bce_021_plasticity_store_revoke`
- L13 G01 `research_bce_executable_memory_bce_021_plasticity_validate_snapshot`

## research/bce-executable-memory/BCE-022-R1/ci_qualify_r1.py

- L9–10:0 `emit` (FunctionDef)
- L12–18:0 `evidence` (FunctionDef)
- L20–26:0 `summary` (FunctionDef)
- L28–62:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_022_r1_ci_qualify_r1`
- L9 G01 `research_bce_executable_memory_bce_022_r1_ci_qualify_r1_emit`
- L12 G01 `research_bce_executable_memory_bce_022_r1_ci_qualify_r1_evidence`
- L28 G01 `research_bce_executable_memory_bce_022_r1_ci_qualify_r1_main`
- L1 G01 `research_bce_executable_memory_bce_022_r1_ci_qualify_r1_rationale_1`
- L20 G01 `research_bce_executable_memory_bce_022_r1_ci_qualify_r1_summary`

## research/bce-executable-memory/BCE-022-R1/test_session.py

- L19–37:0 `SessionTests` (ClassDef)
- L20–20:1 `SessionTests.call` (FunctionDef)
- L21–22:1 `SessionTests.test_valid` (FunctionDef)
- L23–26:1 `SessionTests.test_no_partial_results` (FunctionDef)
- L27–28:1 `SessionTests.test_timeout` (FunctionDef)
- L29–31:1 `SessionTests.test_caps` (FunctionDef)
- L32–36:1 `SessionTests.test_settle` (FunctionDef)
- L37–37:1 `SessionTests.test_pack` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_022_r1_test_session`
- L19 G01 `research_bce_executable_memory_bce_022_r1_test_session_sessiontests`
- L20 G01 `research_bce_executable_memory_bce_022_r1_test_session_sessiontests_call`
- L29 G01 `research_bce_executable_memory_bce_022_r1_test_session_sessiontests_test_caps`
- L23 G01 `research_bce_executable_memory_bce_022_r1_test_session_sessiontests_test_no_partial_results`
- L37 G01 `research_bce_executable_memory_bce_022_r1_test_session_sessiontests_test_pack`
- L32 G01 `research_bce_executable_memory_bce_022_r1_test_session_sessiontests_test_settle`
- L27 G01 `research_bce_executable_memory_bce_022_r1_test_session_sessiontests_test_timeout`
- L21 G01 `research_bce_executable_memory_bce_022_r1_test_session_sessiontests_test_valid`

## research/bce-executable-memory/BCE-022-R2/hosted_runner.py

- L7–7:0 `emit` (FunctionDef)
- L8–11:0 `evidence` (FunctionDef)
- L12–12:0 `summary` (FunctionDef)
- L13–27:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_022_r2_hosted_runner`
- L7 G01 `research_bce_executable_memory_bce_022_r2_hosted_runner_emit`
- L8 G01 `research_bce_executable_memory_bce_022_r2_hosted_runner_evidence`
- L13 G01 `research_bce_executable_memory_bce_022_r2_hosted_runner_main`
- L1 G01 `research_bce_executable_memory_bce_022_r2_hosted_runner_rationale_1`
- L12 G01 `research_bce_executable_memory_bce_022_r2_hosted_runner_summary`

## research/bce-executable-memory/BCE-022-R2/sqlite_micro.py

- L6–17:0 `trial` (FunctionDef)
- L19–24:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_022_r2_sqlite_micro`
- L19 G01 `research_bce_executable_memory_bce_022_r2_sqlite_micro_main`
- L1 G01 `research_bce_executable_memory_bce_022_r2_sqlite_micro_rationale_1`
- L6 G01 `research_bce_executable_memory_bce_022_r2_sqlite_micro_trial`

## research/bce-executable-memory/BCE-022/native_adapter.py

- L11–42:0 `NativeRuntime` (ClassDef)
- L12–14:4 `NativeRuntime.__init__` (FunctionDef)
- L15–24:4 `NativeRuntime.request` (FunctionDef)
- L25–33:4 `NativeRuntime.add` (FunctionDef)
- L34–38:4 `NativeRuntime.revoke` (FunctionDef)
- L39–41:4 `NativeRuntime.query` (FunctionDef)
- L42–42:4 `NativeRuntime.close` (FunctionDef)
- L45–60:0 `check_snapshot` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_022_native_adapter`
- L45 G01 `research_bce_executable_memory_bce_022_native_adapter_check_snapshot`
- L11 G01 `research_bce_executable_memory_bce_022_native_adapter_nativeruntime`
- L25 G01 `research_bce_executable_memory_bce_022_native_adapter_nativeruntime_add`
- L42 G01 `research_bce_executable_memory_bce_022_native_adapter_nativeruntime_close`
- L12 G01 `research_bce_executable_memory_bce_022_native_adapter_nativeruntime_init`
- L39 G01 `research_bce_executable_memory_bce_022_native_adapter_nativeruntime_query`
- L15 G01 `research_bce_executable_memory_bce_022_native_adapter_nativeruntime_request`
- L34 G01 `research_bce_executable_memory_bce_022_native_adapter_nativeruntime_revoke`
- L1 G01 `research_bce_executable_memory_bce_022_native_adapter_rationale_1`
- L46 G01 `research_bce_executable_memory_bce_022_native_adapter_rationale_46`

## research/bce-executable-memory/BCE-022/qualify.py

- L13–14:0 `require` (FunctionDef)
- L16–18:0 `add` (FunctionDef)
- L20–21:0 `answer` (FunctionDef)
- L23–24:0 `rows` (FunctionDef)
- L26–29:0 `reject` (FunctionDef)
- L31–67:0 `lifecycle` (FunctionDef)
- L69–79:0 `adapter_negative` (FunctionDef)
- L81–89:0 `native_crash` (FunctionDef)
- L91–107:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_022_qualify`
- L69 G01 `research_bce_executable_memory_bce_022_qualify_adapter_negative`
- L16 G01 `research_bce_executable_memory_bce_022_qualify_add`
- L20 G01 `research_bce_executable_memory_bce_022_qualify_answer`
- L31 G01 `research_bce_executable_memory_bce_022_qualify_lifecycle`
- L91 G01 `research_bce_executable_memory_bce_022_qualify_main`
- L81 G01 `research_bce_executable_memory_bce_022_qualify_native_crash`
- L1 G01 `research_bce_executable_memory_bce_022_qualify_rationale_1`
- L26 G01 `research_bce_executable_memory_bce_022_qualify_reject`
- L13 G01 `research_bce_executable_memory_bce_022_qualify_require`
- L23 G01 `research_bce_executable_memory_bce_022_qualify_rows`

## research/bce-executable-memory/BCE-022/test_port22.py

- L5–93:0 `Test` (ClassDef)
- L6–10:1 `Test.setUp` (FunctionDef)
- L11–12:1 `Test.preview` (FunctionDef)
- L13–14:1 `Test.admit` (FunctionDef)
- L15–35:1 `Test.test_lifecycle` (FunctionDef)
- L36–51:1 `Test.test_export_import` (FunctionDef)
- L52–57:1 `Test.test_negative_and_isolation` (FunctionDef)
- L58–67:1 `Test.test_transfer_and_fact_revision` (FunctionDef)
- L68–79:1 `Test.test_capacity` (FunctionDef)
- L80–93:1 `Test.test_http` (FunctionDef)
- L85–88:4 `Test.test_http.req` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_022_test_port22`
- L5 G01 `research_bce_executable_memory_bce_022_test_port22_test`
- L13 G01 `research_bce_executable_memory_bce_022_test_port22_test_admit`
- L11 G01 `research_bce_executable_memory_bce_022_test_port22_test_preview`
- L6 G01 `research_bce_executable_memory_bce_022_test_port22_test_setup`
- L68 G01 `research_bce_executable_memory_bce_022_test_port22_test_test_capacity`
- L36 G01 `research_bce_executable_memory_bce_022_test_port22_test_test_export_import`
- L80 G01 `research_bce_executable_memory_bce_022_test_port22_test_test_http`
- L85 G01 `research_bce_executable_memory_bce_022_test_port22_test_test_http_req`
- L15 G01 `research_bce_executable_memory_bce_022_test_port22_test_test_lifecycle`
- L52 G01 `research_bce_executable_memory_bce_022_test_port22_test_test_negative_and_isolation`
- L58 G01 `research_bce_executable_memory_bce_022_test_port22_test_test_transfer_and_fact_revision`

## research/bce-executable-memory/BCE-023-B/release_gate.py

- L11–12:0 `need` (FunctionDef)
- L14–14:0 `sha` (FunctionDef)
- L15–15:0 `gitsha` (FunctionDef)
- L16–18:0 `read` (FunctionDef)
- L20–40:0 `policy` (FunctionDef)
- L28–34:4 `policy.term` (FunctionDef)
- L35–39:4 `policy.parse` (FunctionDef)
- L42–66:0 `crate` (FunctionDef)
- L49–51:8 `crate.extract` (FunctionDef)
- L68–74:0 `python_input` (FunctionDef)
- L95–96:0 `unlinked` (FunctionDef)
- L98–122:0 `rust_identity` (FunctionDef)
- L102–104:4 `rust_identity.run` (FunctionDef)
- L124–145:0 `rust_notices` (FunctionDef)
- L147–163:0 `collect` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_023_b_release_gate`
- L147 G01 `research_bce_executable_memory_bce_023_b_release_gate_collect`
- L42 G01 `research_bce_executable_memory_bce_023_b_release_gate_crate`
- L49 G01 `research_bce_executable_memory_bce_023_b_release_gate_crate_extract`
- L15 G01 `research_bce_executable_memory_bce_023_b_release_gate_gitsha`
- L11 G01 `research_bce_executable_memory_bce_023_b_release_gate_need`
- L20 G01 `research_bce_executable_memory_bce_023_b_release_gate_policy`
- L35 G01 `research_bce_executable_memory_bce_023_b_release_gate_policy_parse`
- L28 G01 `research_bce_executable_memory_bce_023_b_release_gate_policy_term`
- L68 G01 `research_bce_executable_memory_bce_023_b_release_gate_python_input`
- L1 G01 `research_bce_executable_memory_bce_023_b_release_gate_rationale_1`
- L16 G01 `research_bce_executable_memory_bce_023_b_release_gate_read`
- L98 G01 `research_bce_executable_memory_bce_023_b_release_gate_rust_identity`
- L102 G01 `research_bce_executable_memory_bce_023_b_release_gate_rust_identity_run`
- L124 G01 `research_bce_executable_memory_bce_023_b_release_gate_rust_notices`
- L14 G01 `research_bce_executable_memory_bce_023_b_release_gate_sha`
- L95 G01 `research_bce_executable_memory_bce_023_b_release_gate_unlinked`

## research/bce-executable-memory/BCE-023-B/windows-build-r1.yml.in


## research/bce-executable-memory/BCE-023/theme.js

- L1–8:2 `<callback@1:2>` (arrow_function)
- L6–6:1 `<callback@1:2>.paint` (function_declaration)
- L7–7:33 `<callback@1:2>.<callback@7:33>` (arrow_function)
- L1 G01 `research_bce_executable_memory_bce_023_theme`
- L6 G01 `research_bce_executable_memory_bce_023_theme_paint`

## research/bce-executable-memory/BCE-FCR004/batch.py

- L13–25:0 `child` (FunctionDef)
- L28–41:0 `publish` (FunctionDef)
- L44–50:0 `prefix` (FunctionDef)
- L53–108:0 `evaluate` (FunctionDef)
- L81–85:4 `evaluate.direct` (FunctionDef)
- L111–152:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr004_batch`
- L13 G01 `research_bce_executable_memory_bce_fcr004_batch_child`
- L53 G01 `research_bce_executable_memory_bce_fcr004_batch_evaluate`
- L81 G01 `research_bce_executable_memory_bce_fcr004_batch_evaluate_direct`
- L111 G01 `research_bce_executable_memory_bce_fcr004_batch_main`
- L44 G01 `research_bce_executable_memory_bce_fcr004_batch_prefix`
- L28 G01 `research_bce_executable_memory_bce_fcr004_batch_publish`
- L1 G01 `research_bce_executable_memory_bce_fcr004_batch_rationale_1`

## research/bce-executable-memory/BCE-FCR004/lift.py

- L9–31:0 `contract` (FunctionDef)
- L21–23:4 `contract.mul` (FunctionDef)
- L34–65:0 `propose` (FunctionDef)
- L68–78:0 `extract` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr004_lift`
- L9 G01 `research_bce_executable_memory_bce_fcr004_lift_contract`
- L21 G01 `research_bce_executable_memory_bce_fcr004_lift_contract_mul`
- L68 G01 `research_bce_executable_memory_bce_fcr004_lift_extract`
- L34 G01 `research_bce_executable_memory_bce_fcr004_lift_propose`
- L1 G01 `research_bce_executable_memory_bce_fcr004_lift_rationale_1`

## research/bce-executable-memory/BCE-FCR004/test_fcr004.py

- L7–94:0 `Controls` (ClassDef)
- L8–13:4 `Controls.setUp` (FunctionDef)
- L15–24:4 `Controls.test_salt_and_opening` (FunctionDef)
- L26–29:4 `Controls.test_repair_after_freeze` (FunctionDef)
- L31–33:4 `Controls.test_wrong_source` (FunctionDef)
- L35–39:4 `Controls.test_invalid_graph` (FunctionDef)
- L41–44:4 `Controls.test_metadata` (FunctionDef)
- L46–50:4 `Controls.test_wrong_truth` (FunctionDef)
- L52–55:4 `Controls.test_rehashed_false_program` (FunctionDef)
- L57–62:4 `Controls.test_cache_corrupt` (FunctionDef)
- L64–68:4 `Controls.test_revision` (FunctionDef)
- L70–77:4 `Controls.test_program_guards` (FunctionDef)
- L79–83:4 `Controls.test_non_permutation_fallback` (FunctionDef)
- L85–90:4 `Controls.test_near_cycle` (FunctionDef)
- L92–94:4 `Controls.test_rank` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr004_test_fcr004`
- L7 G01 `research_bce_executable_memory_bce_fcr004_test_fcr004_controls`
- L8 G01 `research_bce_executable_memory_bce_fcr004_test_fcr004_controls_setup`
- L57 G01 `research_bce_executable_memory_bce_fcr004_test_fcr004_controls_test_cache_corrupt`
- L35 G01 `research_bce_executable_memory_bce_fcr004_test_fcr004_controls_test_invalid_graph`
- L41 G01 `research_bce_executable_memory_bce_fcr004_test_fcr004_controls_test_metadata`
- L85 G01 `research_bce_executable_memory_bce_fcr004_test_fcr004_controls_test_near_cycle`
- L79 G01 `research_bce_executable_memory_bce_fcr004_test_fcr004_controls_test_non_permutation_fallback`
- L70 G01 `research_bce_executable_memory_bce_fcr004_test_fcr004_controls_test_program_guards`
- L92 G01 `research_bce_executable_memory_bce_fcr004_test_fcr004_controls_test_rank`
- L52 G01 `research_bce_executable_memory_bce_fcr004_test_fcr004_controls_test_rehashed_false_program`
- L26 G01 `research_bce_executable_memory_bce_fcr004_test_fcr004_controls_test_repair_after_freeze`
- L64 G01 `research_bce_executable_memory_bce_fcr004_test_fcr004_controls_test_revision`
- L15 G01 `research_bce_executable_memory_bce_fcr004_test_fcr004_controls_test_salt_and_opening`
- L31 G01 `research_bce_executable_memory_bce_fcr004_test_fcr004_controls_test_wrong_source`
- L46 G01 `research_bce_executable_memory_bce_fcr004_test_fcr004_controls_test_wrong_truth`

## research/bce-executable-memory/BCE-FCR005/verify_result.py

- L8–9:0 `read` (FunctionDef)
- L12–94:0 `verify` (FunctionDef)
- L41–50:8 `verify.refine` (FunctionDef)
- L70–79:12 `verify.evaluate` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr005_verify_result`
- L1 G01 `research_bce_executable_memory_bce_fcr005_verify_result_rationale_1`
- L8 G01 `research_bce_executable_memory_bce_fcr005_verify_result_read`
- L12 G01 `research_bce_executable_memory_bce_fcr005_verify_result_verify`
- L70 G01 `research_bce_executable_memory_bce_fcr005_verify_result_verify_evaluate`
- L41 G01 `research_bce_executable_memory_bce_fcr005_verify_result_verify_refine`

## research/bce-executable-memory/BCE-FCR006/learn6.py

- L6–58:0 `train` (FunctionDef)
- L27–28:4 `train.rank` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr006_learn6`
- L6 G01 `research_bce_executable_memory_bce_fcr006_learn6_train`
- L27 G01 `research_bce_executable_memory_bce_fcr006_learn6_train_rank`

## research/bce-executable-memory/BCE-FCR006/source6.py

- L6–56:0 `draw` (FunctionDef)
- L8–9:4 `draw.perm` (FunctionDef)
- L10–12:4 `draw.cycle` (FunctionDef)
- L14–16:4 `draw.shift` (FunctionDef)
- L17–19:4 `draw.product` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr006_source6`
- L6 G01 `research_bce_executable_memory_bce_fcr006_source6_draw`
- L10 G01 `research_bce_executable_memory_bce_fcr006_source6_draw_cycle`
- L8 G01 `research_bce_executable_memory_bce_fcr006_source6_draw_perm`
- L17 G01 `research_bce_executable_memory_bce_fcr006_source6_draw_product`
- L14 G01 `research_bce_executable_memory_bce_fcr006_source6_draw_shift`

## research/bce-executable-memory/BCE-FCR007/FCR007C3DE/experiment.py

- L8–11:0 `check` (FunctionDef)
- L13–17:0 `transition` (FunctionDef)
- L19–52:0 `Packed` (ClassDef)
- L20–28:4 `Packed.__init__` (FunctionDef)
- L29–30:4 `Packed.sync` (FunctionDef)
- L31–32:4 `Packed.write` (FunctionDef)
- L33–35:4 `Packed.read` (FunctionDef)
- L36–36:4 `Packed.cursor` (FunctionDef)
- L37–37:4 `Packed.get` (FunctionDef)
- L38–40:4 `Packed.apply` (FunctionDef)
- L41–42:4 `Packed.clear` (FunctionDef)
- L43–49:4 `Packed.put` (FunctionDef)
- L50–50:4 `Packed.close` (FunctionDef)
- L51–52:4 `Packed.state` (FunctionDef)
- L54–77:0 `SQL` (ClassDef)
- L55–63:4 `SQL.__init__` (FunctionDef)
- L64–64:4 `SQL.cursor` (FunctionDef)
- L65–68:4 `SQL.get` (FunctionDef)
- L69–75:4 `SQL.put` (FunctionDef)
- L76–76:4 `SQL.close` (FunctionDef)
- L77–77:4 `SQL.state` (FunctionDef)
- L79–105:0 `Cache` (ClassDef)
- L81–82:4 `Cache.__init__` (FunctionDef)
- L83–87:4 `Cache.find` (FunctionDef)
- L88–94:4 `Cache.get` (FunctionDef)
- L95–105:4 `Cache.set` (FunctionDef)
- L106–108:0 `sizes` (FunctionDef)
- L110–116:0 `stream` (FunctionDef)
- L118–124:0 `oracle` (FunctionDef)
- L129–142:0 `macro_encode` (FunctionDef)
- L143–152:0 `macro_decode` (FunctionDef)
- L153–167:0 `consolidate` (FunctionDef)
- L169–200:0 `trial` (FunctionDef)
- L202–215:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment`
- L79 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_cache`
- L83 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_cache_find`
- L88 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_cache_get`
- L81 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_cache_init`
- L95 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_cache_set`
- L8 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_check`
- L153 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_consolidate`
- L143 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_macro_decode`
- L129 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_macro_encode`
- L118 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_oracle`
- L19 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_packed`
- L38 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_packed_apply`
- L41 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_packed_clear`
- L50 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_packed_close`
- L36 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_packed_cursor`
- L37 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_packed_get`
- L20 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_packed_init`
- L43 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_packed_put`
- L33 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_packed_read`
- L51 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_packed_state`
- L29 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_packed_sync`
- L31 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_packed_write`
- L1 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_rationale_1`
- L202 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_run`
- L106 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_sizes`
- L54 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_sql`
- L76 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_sql_close`
- L64 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_sql_cursor`
- L65 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_sql_get`
- L55 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_sql_init`
- L69 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_sql_put`
- L77 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_sql_state`
- L110 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_stream`
- L13 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_transition`
- L169 G01 `research_bce_executable_memory_bce_fcr007_fcr007c3de_experiment_trial`

## research/bce-executable-memory/BCE-FCR011/startup_probe.py

- L5–16:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr011_startup_probe`
- L1 G01 `research_bce_executable_memory_bce_fcr011_startup_probe_rationale_1`
- L5 G01 `research_bce_executable_memory_bce_fcr011_startup_probe_run`

## research/bce-executable-memory/BCE-FCR015/adaptive_contextual.py

- L16–35:0 `Governor` (ClassDef)
- L20–23:4 `Governor.__init__` (FunctionDef)
- L24–25:4 `Governor.activation` (FunctionDef)
- L26–33:4 `Governor.tile` (FunctionDef)
- L34–35:4 `Governor.admits` (FunctionDef)
- L37–106:0 `DiskBank` (ClassDef)
- L41–53:4 `DiskBank.__init__` (FunctionDef)
- L54–65:4 `DiskBank.mapped` (FunctionDef)
- L66–72:4 `DiskBank.vector` (FunctionDef)
- L73–79:4 `DiskBank.scales` (FunctionDef)
- L80–89:4 `DiskBank.embedding` (FunctionDef)
- L90–106:4 `DiskBank.linear` (FunctionDef)
- L108–135:0 `forward` (FunctionDef)
- L114–114:4 `forward.linear` (FunctionDef)
- L115–117:4 `forward.norm` (FunctionDef)
- L123–123:8 `forward.split` (FunctionDef)
- L137–176:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual`
- L37 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_diskbank`
- L80 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_diskbank_embedding`
- L41 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_diskbank_init`
- L90 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_diskbank_linear`
- L54 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_diskbank_mapped`
- L73 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_diskbank_scales`
- L66 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_diskbank_vector`
- L108 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_forward`
- L114 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_forward_linear`
- L115 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_forward_norm`
- L123 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_forward_split`
- L16 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_governor`
- L24 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_governor_activation`
- L34 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_governor_admits`
- L20 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_governor_init`
- L26 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_governor_tile`
- L1 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_rationale_1`
- L138 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_rationale_138`
- L17 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_rationale_17`
- L38 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_rationale_38`
- L137 G01 `research_bce_executable_memory_bce_fcr015_adaptive_contextual_run`

## research/bce-executable-memory/BCE-FCR015/contrast_compiler.py

- L6–6:0 `require` (FunctionDef)
- L7–8:0 `member` (FunctionDef)
- L9–14:0 `npy` (FunctionDef)
- L15–46:0 `load_archive` (FunctionDef)
- L47–51:0 `metrics` (FunctionDef)
- L52–56:0 `tune` (FunctionDef)
- L57–81:0 `train` (FunctionDef)
- L82–83:0 `packet` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_contrast_compiler`
- L15 G01 `research_bce_executable_memory_bce_fcr015_contrast_compiler_load_archive`
- L7 G01 `research_bce_executable_memory_bce_fcr015_contrast_compiler_member`
- L47 G01 `research_bce_executable_memory_bce_fcr015_contrast_compiler_metrics`
- L9 G01 `research_bce_executable_memory_bce_fcr015_contrast_compiler_npy`
- L82 G01 `research_bce_executable_memory_bce_fcr015_contrast_compiler_packet`
- L1 G01 `research_bce_executable_memory_bce_fcr015_contrast_compiler_rationale_1`
- L6 G01 `research_bce_executable_memory_bce_fcr015_contrast_compiler_require`
- L57 G01 `research_bce_executable_memory_bce_fcr015_contrast_compiler_train`
- L52 G01 `research_bce_executable_memory_bce_fcr015_contrast_compiler_tune`

## research/bce-executable-memory/BCE-FCR015/model_plan.py

- L8–54:0 `evaluate` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_model_plan`
- L8 G01 `research_bce_executable_memory_bce_fcr015_model_plan_evaluate`
- L1 G01 `research_bce_executable_memory_bce_fcr015_model_plan_rationale_1`

## research/bce-executable-memory/BCE-RACA/ADAPTIVE/adaptive_profile.py

- L11–12:0 `need` (FunctionDef)
- L14–68:0 `metadata` (FunctionDef)
- L18–19:8 `metadata.read` (FunctionDef)
- L20–21:8 `metadata.skip` (FunctionDef)
- L22–22:8 `metadata.num` (FunctionDef)
- L23–26:8 `metadata.string` (FunctionDef)
- L27–39:8 `metadata.val` (FunctionDef)
- L70–96:0 `shape` (FunctionDef)
- L73–73:4 `shape.integer` (FunctionDef)
- L75–77:4 `shape.arr` (FunctionDef)
- L98–105:0 `budget` (FunctionDef)
- L107–125:0 `candidates` (FunctionDef)
- L127–140:0 `plan` (FunctionDef)
- L142–146:0 `guard` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_adaptive_adaptive_profile`
- L98 G01 `research_bce_executable_memory_bce_raca_adaptive_adaptive_profile_budget`
- L107 G01 `research_bce_executable_memory_bce_raca_adaptive_adaptive_profile_candidates`
- L142 G01 `research_bce_executable_memory_bce_raca_adaptive_adaptive_profile_guard`
- L14 G01 `research_bce_executable_memory_bce_raca_adaptive_adaptive_profile_metadata`
- L22 G01 `research_bce_executable_memory_bce_raca_adaptive_adaptive_profile_metadata_num`
- L18 G01 `research_bce_executable_memory_bce_raca_adaptive_adaptive_profile_metadata_read`
- L20 G01 `research_bce_executable_memory_bce_raca_adaptive_adaptive_profile_metadata_skip`
- L23 G01 `research_bce_executable_memory_bce_raca_adaptive_adaptive_profile_metadata_string`
- L27 G01 `research_bce_executable_memory_bce_raca_adaptive_adaptive_profile_metadata_val`
- L11 G01 `research_bce_executable_memory_bce_raca_adaptive_adaptive_profile_need`
- L127 G01 `research_bce_executable_memory_bce_raca_adaptive_adaptive_profile_plan`
- L1 G01 `research_bce_executable_memory_bce_raca_adaptive_adaptive_profile_rationale_1`
- L15 G01 `research_bce_executable_memory_bce_raca_adaptive_adaptive_profile_rationale_15`
- L70 G01 `research_bce_executable_memory_bce_raca_adaptive_adaptive_profile_shape`
- L75 G01 `research_bce_executable_memory_bce_raca_adaptive_adaptive_profile_shape_arr`
- L73 G01 `research_bce_executable_memory_bce_raca_adaptive_adaptive_profile_shape_integer`

## research/bce-executable-memory/BCE-RACA/ADAPTIVE/test_adaptive.py

- L11–11:0 `st` (FunctionDef)
- L12–15:0 `kv` (FunctionDef)
- L16–16:0 `sample` (FunctionDef)
- L17–18:0 `margins` (FunctionDef)
- L20–22:0 `meta` (FunctionDef)
- L23–85:0 `Adaptive` (ClassDef)
- L24–24:4 `Adaptive.setUp` (FunctionDef)
- L25–25:4 `Adaptive.tearDown` (FunctionDef)
- L26–28:4 `Adaptive.write` (FunctionDef)
- L29–30:4 `Adaptive.test_metadata_keeps_dimensions_skips_token_text` (FunctionDef)
- L31–32:4 `Adaptive.test_truncation` (FunctionDef)
- L33–34:4 `Adaptive.test_bad_shape` (FunctionDef)
- L35–36:4 `Adaptive.test_unknown_arch` (FunctionDef)
- L37–38:4 `Adaptive.test_no_shared_discount` (FunctionDef)
- L39–44:4 `Adaptive.test_reported_case_legacy_hold_adaptive_fit` (FunctionDef)
- L45–48:4 `Adaptive.test_low_ram_commit_unknown_hold` (FunctionDef)
- L49–50:4 `Adaptive.test_reserve_guard` (FunctionDef)
- L51–52:4 `Adaptive.test_flags` (FunctionDef)
- L53–54:4 `Adaptive.test_no_auto_gpu_even_if_fit` (FunctionDef)
- L55–63:4 `Adaptive.test_diagnostic_preserved_on_preflight_failure_and_chat` (FunctionDef)
- L64–70:4 `Adaptive.test_runtime_detection_no_registration` (FunctionDef)
- L72–78:4 `Adaptive.test_tensor_spans_and_hybrid_screen` (FunctionDef)
- L79–85:4 `Adaptive.test_new_planner_path_integrated_and_sampled` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive`
- L23 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive`
- L24 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive_setup`
- L25 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive_teardown`
- L33 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive_test_bad_shape`
- L55 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive_test_diagnostic_preserved_on_preflight_failure_and_chat`
- L51 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive_test_flags`
- L45 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive_test_low_ram_commit_unknown_hold`
- L29 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive_test_metadata_keeps_dimensions_skips_token_text`
- L79 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive_test_new_planner_path_integrated_and_sampled`
- L53 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive_test_no_auto_gpu_even_if_fit`
- L37 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive_test_no_shared_discount`
- L39 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive_test_reported_case_legacy_hold_adaptive_fit`
- L49 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive_test_reserve_guard`
- L64 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive_test_runtime_detection_no_registration`
- L72 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive_test_tensor_spans_and_hybrid_screen`
- L31 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive_test_truncation`
- L35 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive_test_unknown_arch`
- L26 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_adaptive_write`
- L12 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_kv`
- L17 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_margins`
- L20 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_meta`
- L1 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_rationale_1`
- L16 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_sample`
- L11 G01 `research_bce_executable_memory_bce_raca_adaptive_test_adaptive_st`

## research/bce-executable-memory/BCE-RACA/CAPTURE/gguf_manager.py

- L17–18:0 `need` (FunctionDef)
- L20–26:0 `local` (FunctionDef)
- L28–29:0 `fingerprint` (FunctionDef)
- L31–37:0 `gguf` (FunctionDef)
- L39–43:0 `pe` (FunctionDef)
- L45–52:0 `runtime_pins` (FunctionDef)
- L54–62:0 `plan` (FunctionDef)
- L64–68:0 `pick` (FunctionDef)
- L70–75:0 `environment` (FunctionDef)
- L77–80:0 `command` (FunctionDef)
- L82–128:0 `Owned` (ClassDef)
- L86–112:4 `Owned.__init__` (FunctionDef)
- L91–92:8 `Owned.__init__.SI` (ClassDef)
- L93–93:8 `Owned.__init__.PI` (ClassDef)
- L95–95:8 `Owned.__init__.api` (FunctionDef)
- L113–113:4 `Owned.alive` (FunctionDef)
- L114–115:4 `Owned.exit_status` (FunctionDef)
- L116–122:4 `Owned.stop` (FunctionDef)
- L123–128:4 `Owned.metrics` (FunctionDef)
- L125–125:8 `Owned.metrics.Counters` (ClassDef)
- L130–143:0 `http_json` (FunctionDef)
- L145–358:0 `ManagedBrain` (ClassDef)
- L146–147:4 `ManagedBrain.__init__` (FunctionDef)
- L148–149:4 `ManagedBrain.config_path` (FunctionDef)
- L150–160:4 `ManagedBrain.save` (FunctionDef)
- L161–173:4 `ManagedBrain.restore` (FunctionDef)
- L174–176:4 `ManagedBrain.add` (FunctionDef)
- L177–187:4 `ManagedBrain.scan` (FunctionDef)
- L188–189:4 `ManagedBrain.set_runtime` (FunctionDef)
- L190–205:4 `ManagedBrain.runtime_candidates` (FunctionDef)
- L206–212:4 `ManagedBrain.discover` (FunctionDef)
- L213–214:4 `ManagedBrain.select` (FunctionDef)
- L215–216:4 `ManagedBrain.cancel` (FunctionDef)
- L217–218:4 `ManagedBrain.cancelled` (FunctionDef)
- L219–224:4 `ManagedBrain.hash_model` (FunctionDef)
- L225–229:4 `ManagedBrain.record_attempt` (FunctionDef)
- L230–240:4 `ManagedBrain.check_reserves` (FunctionDef)
- L241–296:4 `ManagedBrain.start` (FunctionDef)
- L255–259:12 `ManagedBrain.start.choose` (FunctionDef)
- L297–299:4 `ManagedBrain.receipt` (FunctionDef)
- L300–310:4 `ManagedBrain.stop` (FunctionDef)
- L311–314:4 `ManagedBrain.check_managed` (FunctionDef)
- L315–323:4 `ManagedBrain.chat_failure` (FunctionDef)
- L324–350:4 `ManagedBrain.complete` (FunctionDef)
- L351–358:4 `ManagedBrain.public` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager`
- L77 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_command`
- L70 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_environment`
- L28 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_fingerprint`
- L31 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_gguf`
- L130 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_http_json`
- L20 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_local`
- L145 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain`
- L174 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_add`
- L215 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_cancel`
- L217 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_cancelled`
- L315 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_chat_failure`
- L311 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_check_managed`
- L230 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_check_reserves`
- L324 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_complete`
- L148 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_config_path`
- L206 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_discover`
- L219 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_hash_model`
- L146 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_init`
- L351 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_public`
- L297 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_receipt`
- L225 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_record_attempt`
- L161 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_restore`
- L190 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_runtime_candidates`
- L150 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_save`
- L177 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_scan`
- L213 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_select`
- L188 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_set_runtime`
- L241 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_start`
- L255 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_start_choose`
- L300 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_managedbrain_stop`
- L17 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_need`
- L82 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_owned`
- L113 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_owned_alive`
- L114 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_owned_exit_status`
- L86 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_owned_init`
- L95 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_owned_init_api`
- L123 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_owned_metrics`
- L116 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_owned_stop`
- L39 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_pe`
- L64 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_pick`
- L54 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_plan`
- L1 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_rationale_1`
- L55 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_rationale_55`
- L83 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_rationale_83`
- L45 G01 `research_bce_executable_memory_bce_raca_capture_gguf_manager_runtime_pins`

## research/bce-executable-memory/BCE-RACA/CAPTURE/test_capture_ui.js

- L4–4:9 `click` (method_definition)
- L4–4:56 `remove` (method_definition)
- L5–5:9 `textContent` (method_definition)
- L6–6:38 `<callback@6:38>` (arrow_function)
- L6–6:60 `<callback@6:60>` (arrow_function)
- L6–6:66 `<callback@6:60>.addEventListener` (method_definition)
- L6–6:103 `<callback@6:103>` (arrow_function)
- L6–6:115 `appendChild` (method_definition)
- L6–6:138 `createObjectURL` (method_definition)
- L6–6:186 `revokeObjectURL` (method_definition)
- L6–6:230 `constructor` (method_definition)
- L6–6:271 `<callback@6:271>` (arrow_function)
- L1 G01 `research_bce_executable_memory_bce_raca_capture_test_capture_ui`
- L4 G01 `research_bce_executable_memory_bce_raca_capture_test_capture_ui_a`
- L2 G01 `research_bce_executable_memory_bce_raca_capture_test_capture_ui_assert`
- L6 G01 `research_bce_executable_memory_bce_raca_capture_test_capture_ui_ctx`
- L2 G01 `research_bce_executable_memory_bce_raca_capture_test_capture_ui_fs`
- L5 G01 `research_bce_executable_memory_bce_raca_capture_test_capture_ui_n`
- L2 G01 `research_bce_executable_memory_bce_raca_capture_test_capture_ui_vm`

## research/bce-executable-memory/BCE-RACA/MB1/mb1_dashboard.py

- L25–27:0 `need` (FunctionDef)
- L30–32:0 `write` (FunctionDef)
- L35–96:0 `probe` (FunctionDef)
- L99–195:0 `Job` (ClassDef)
- L100–104:4 `Job.__init__` (FunctionDef)
- L106–110:4 `Job.state` (FunctionDef)
- L112–130:4 `Job.start` (FunctionDef)
- L132–138:4 `Job.refresh` (FunctionDef)
- L140–142:4 `Job.send` (FunctionDef)
- L144–150:4 `Job.respond` (FunctionDef)
- L152–195:4 `Job.read` (FunctionDef)
- L203–243:0 `handler` (FunctionDef)
- L204–242:4 `handler.Handler` (ClassDef)
- L205–206:8 `handler.Handler.setup` (FunctionDef)
- L207–207:8 `handler.Handler.log_message` (FunctionDef)
- L208–214:8 `handler.Handler.reply` (FunctionDef)
- L215–215:8 `handler.Handler.host` (FunctionDef)
- L216–218:8 `handler.Handler.authorized` (FunctionDef)
- L219–227:8 `handler.Handler.do_GET` (FunctionDef)
- L228–242:8 `handler.Handler.do_POST` (FunctionDef)
- L246–262:0 `serve` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard`
- L203 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_handler`
- L216 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_handler_authorized`
- L219 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_handler_do_get`
- L228 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_handler_do_post`
- L215 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_handler_host`
- L207 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_handler_log_message`
- L208 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_handler_reply`
- L205 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_handler_setup`
- L99 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_job`
- L100 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_job_init`
- L152 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_job_read`
- L132 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_job_refresh`
- L144 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_job_respond`
- L140 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_job_send`
- L112 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_job_start`
- L106 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_job_state`
- L25 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_need`
- L35 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_probe`
- L1 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_rationale_1`
- L36 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_rationale_36`
- L246 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_serve`
- L30 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_dashboard_write`

## research/bce-executable-memory/BCE-RACA/UX/ux.css


## research/bce-executable-memory/BCE-RACA/cognitive_frames.py

- L11–13:0 `require` (FunctionDef)
- L16–18:0 `canonical` (FunctionDef)
- L21–22:0 `identity` (FunctionDef)
- L25–35:0 `strict_json` (FunctionDef)
- L27–32:4 `strict_json.pairs` (FunctionDef)
- L33–34:4 `strict_json.invalid` (FunctionDef)
- L38–43:0 `request` (FunctionDef)
- L46–56:0 `model_request` (FunctionDef)
- L59–84:0 `interpret` (FunctionDef)
- L87–99:0 `batch` (FunctionDef)
- L102–120:0 `compact` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_cognitive_frames`
- L87 G01 `research_bce_executable_memory_bce_raca_cognitive_frames_batch`
- L16 G01 `research_bce_executable_memory_bce_raca_cognitive_frames_canonical`
- L102 G01 `research_bce_executable_memory_bce_raca_cognitive_frames_compact`
- L21 G01 `research_bce_executable_memory_bce_raca_cognitive_frames_identity`
- L59 G01 `research_bce_executable_memory_bce_raca_cognitive_frames_interpret`
- L46 G01 `research_bce_executable_memory_bce_raca_cognitive_frames_model_request`
- L1 G01 `research_bce_executable_memory_bce_raca_cognitive_frames_rationale_1`
- L103 G01 `research_bce_executable_memory_bce_raca_cognitive_frames_rationale_103`
- L47 G01 `research_bce_executable_memory_bce_raca_cognitive_frames_rationale_47`
- L60 G01 `research_bce_executable_memory_bce_raca_cognitive_frames_rationale_60`
- L38 G01 `research_bce_executable_memory_bce_raca_cognitive_frames_request`
- L11 G01 `research_bce_executable_memory_bce_raca_cognitive_frames_require`
- L25 G01 `research_bce_executable_memory_bce_raca_cognitive_frames_strict_json`
- L33 G01 `research_bce_executable_memory_bce_raca_cognitive_frames_strict_json_invalid`
- L27 G01 `research_bce_executable_memory_bce_raca_cognitive_frames_strict_json_pairs`

## research/bce-executable-memory/BCE-RACA/cognitive_port.py

- L25–27:0 `read_json` (FunctionDef)
- L30–41:0 `local_folder` (FunctionDef)
- L44–134:0 `execute` (FunctionDef)
- L52–54:4 `execute.parse` (FunctionDef)
- L137–169:0 `demo` (FunctionDef)
- L172–203:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_cognitive_port`
- L137 G01 `research_bce_executable_memory_bce_raca_cognitive_port_demo`
- L44 G01 `research_bce_executable_memory_bce_raca_cognitive_port_execute`
- L52 G01 `research_bce_executable_memory_bce_raca_cognitive_port_execute_parse`
- L30 G01 `research_bce_executable_memory_bce_raca_cognitive_port_local_folder`
- L172 G01 `research_bce_executable_memory_bce_raca_cognitive_port_main`
- L1 G01 `research_bce_executable_memory_bce_raca_cognitive_port_rationale_1`
- L25 G01 `research_bce_executable_memory_bce_raca_cognitive_port_read_json`

## research/bce-executable-memory/BCE-RACA/dev010_generate.js

- L2–27:0 `generate` (function_declaration)
- L3–3:48 `generate.gcd` (arrow_function)
- L4–4:12 `generate.frac` (arrow_function)
- L5–5:11 `generate.txt` (arrow_function)
- L6–6:13 `generate.parse` (arrow_function)
- L7–7:12 `generate.calc` (arrow_function)
- L14–14:55 `generate.rand` (arrow_function)
- L15–21:1 `generate.add` (function_declaration)
- L16–16:13 `generate.add.value` (arrow_function)
- L16–16:56 `generate.add.value.<callback@16:56>` (arrow_function)
- L17–17:42 `generate.add.<callback@17:42>` (arrow_function)
- L1 G01 `research_bce_executable_memory_bce_raca_dev010_generate`
- L2 G01 `research_bce_executable_memory_bce_raca_dev010_generate_generate`
- L15 G01 `research_bce_executable_memory_bce_raca_dev010_generate_generate_add`
- L1 G01 `research_bce_executable_memory_bce_raca_dev010_generate_schema`

## research/bce-executable-memory/BCE-RACA/evidence/COG003-smoke-executed.py

- L9–17:0 `Fixture` (ClassDef)
- L10–10:4 `Fixture.log_message` (FunctionDef)
- L11–17:4 `Fixture.do_POST` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_evidence_cog003_smoke_executed`
- L9 G01 `research_bce_executable_memory_bce_raca_evidence_cog003_smoke_executed_fixture`
- L11 G01 `research_bce_executable_memory_bce_raca_evidence_cog003_smoke_executed_fixture_do_post`
- L10 G01 `research_bce_executable_memory_bce_raca_evidence_cog003_smoke_executed_fixture_log_message`
- L1 G01 `research_bce_executable_memory_bce_raca_evidence_cog003_smoke_executed_rationale_1`

## research/bce-executable-memory/BCE-RACA/evidence/convergence/incremental.js

- L2–89:0 `incremental` (function_declaration)
- L4–4:1 `incremental.rng` (function_declaration)
- L4–4:42 `incremental.rng.<callback@4:42>` (arrow_function)
- L5–5:1 `incremental.shuffle` (function_declaration)
- L6–6:11 `incremental.bit` (arrow_function)
- L6–6:31 `incremental.mod` (arrow_function)
- L7–7:40 `incremental.<callback@7:40>` (arrow_function)
- L8–8:13 `incremental.apply` (arrow_function)
- L9–9:1 `incremental.raw` (function_declaration)
- L10–10:1 `incremental.require` (function_declaration)
- L12–25:1 `incremental.fit` (function_declaration)
- L20–20:24 `incremental.fit.<callback@20:24>` (arrow_function)
- L20–20:59 `incremental.fit.<callback@20:24>.<callback@20:59>` (arrow_function)
- L23–23:62 `incremental.fit.<callback@23:62>` (arrow_function)
- L23–23:88 `incremental.fit.<callback@23:62>.<callback@23:88>` (arrow_function)
- L26–32:1 `incremental.insert` (function_declaration)
- L33–33:1 `incremental.route` (function_declaration)
- L34–34:1 `incremental.treeDepth` (function_declaration)
- L35–35:1 `incremental.trainCost` (function_declaration)
- L36–36:1 `incremental.compile` (function_declaration)
- L37–37:1 `incremental.work` (function_declaration)
- L38–38:1 `incremental.total` (function_declaration)
- L38–38:50 `incremental.total.<callback@38:50>` (arrow_function)
- L42–42:81 `incremental.<callback@42:81>` (arrow_function)
- L43–43:39 `incremental.<callback@43:39>` (arrow_function)
- L43–43:94 `incremental.<callback@43:39>.<callback@43:94>` (arrow_function)
- L44–44:34 `incremental.<callback@44:34>` (arrow_function)
- L45–45:35 `incremental.<callback@45:35>` (arrow_function)
- L45–45:80 `incremental.<callback@45:80>` (arrow_function)
- L46–46:87 `incremental.<callback@46:87>` (arrow_function)
- L79–79:65 `incremental.<callback@79:65>` (arrow_function)
- L80–80:193 `incremental.<callback@80:193>` (arrow_function)
- L81–81:36 `incremental.<callback@81:36>` (arrow_function)
- L83–83:52 `incremental.read` (arrow_function)
- L86–86:11 `incremental.avg` (arrow_function)
- L86–86:27 `incremental.avg.<callback@86:27>` (arrow_function)
- L86–86:59 `incremental.round` (arrow_function)
- L87–87:151 `incremental.<callback@87:151>` (arrow_function)
- L87–87:230 `incremental.<callback@87:230>` (arrow_function)
- L87–87:274 `incremental.<callback@87:274>` (arrow_function)
- L87–87:307 `incremental.<callback@87:307>` (arrow_function)
- L87–87:340 `incremental.<callback@87:340>` (arrow_function)
- L87–87:374 `incremental.<callback@87:374>` (arrow_function)
- L87–87:412 `incremental.<callback@87:412>` (arrow_function)
- L87–87:451 `incremental.<callback@87:451>` (arrow_function)
- L87–87:489 `incremental.<callback@87:489>` (arrow_function)
- L87–87:537 `incremental.<callback@87:537>` (arrow_function)
- L87–87:578 `incremental.<callback@87:578>` (arrow_function)
- L87–87:614 `incremental.<callback@87:614>` (arrow_function)
- L87–87:660 `incremental.<callback@87:660>` (arrow_function)
- L87–87:701 `incremental.<callback@87:701>` (arrow_function)
- L1 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_incremental`
- L2 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_incremental_incremental`
- L36 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_incremental_incremental_compile`
- L12 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_incremental_incremental_fit`
- L26 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_incremental_incremental_insert`
- L9 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_incremental_incremental_raw`
- L10 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_incremental_incremental_require`
- L4 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_incremental_incremental_rng`
- L33 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_incremental_incremental_route`
- L5 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_incremental_incremental_shuffle`
- L38 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_incremental_incremental_total`
- L35 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_incremental_incremental_traincost`
- L34 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_incremental_incremental_treedepth`
- L37 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_incremental_incremental_work`

## research/bce-executable-memory/BCE-RACA/evidence/convergence/plasticity.js

- L2–52:0 `plasticity` (function_declaration)
- L4–4:11 `plasticity.mod` (arrow_function)
- L4–4:32 `plasticity.apply` (arrow_function)
- L5–5:35 `plasticity.<callback@5:35>` (arrow_function)
- L6–6:1 `plasticity.rng` (function_declaration)
- L6–6:42 `plasticity.rng.<callback@6:42>` (arrow_function)
- L7–7:1 `plasticity.raw` (function_declaration)
- L8–8:1 `plasticity.require` (function_declaration)
- L9–9:1 `plasticity.compile` (function_declaration)
- L12–12:65 `plasticity.<callback@12:65>` (arrow_function)
- L12–12:91 `plasticity.<callback@12:65>.<callback@12:91>` (arrow_function)
- L13–13:27 `plasticity.<callback@13:27>` (arrow_function)
- L14–20:34 `plasticity.<callback@14:34>` (arrow_function)
- L44–44:56 `plasticity.<callback@44:56>` (arrow_function)
- L47–47:120 `plasticity.<callback@47:120>` (arrow_function)
- L50–50:13 `plasticity.round` (arrow_function)
- L50–50:139 `plasticity.<callback@50:139>` (arrow_function)
- L50–50:186 `plasticity.avg` (arrow_function)
- L50–50:204 `plasticity.avg.<callback@50:204>` (arrow_function)
- L50–50:410 `plasticity.<callback@50:410>` (arrow_function)
- L50–50:453 `plasticity.<callback@50:453>` (arrow_function)
- L50–50:475 `plasticity.<callback@50:453>.<callback@50:475>` (arrow_function)
- L1 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_plasticity`
- L2 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_plasticity_plasticity`
- L9 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_plasticity_plasticity_compile`
- L7 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_plasticity_plasticity_raw`
- L8 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_plasticity_plasticity_require`
- L6 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_plasticity_plasticity_rng`

## research/bce-executable-memory/BCE-RACA/qualify_induction.py

- L27–28:0 `need` (FunctionDef)
- L29–29:0 `empty` (FunctionDef)
- L30–30:0 `key` (FunctionDef)
- L31–33:0 `expr` (FunctionDef)
- L34–38:0 `shape` (FunctionDef)
- L39–45:0 `add_prior` (FunctionDef)
- L40–40:4 `add_prior.inc` (FunctionDef)
- L42–44:4 `add_prior.walk` (FunctionDef)
- L46–55:0 `validate_expr` (FunctionDef)
- L56–61:0 `calc` (FunctionDef)
- L62–64:0 `predict` (FunctionDef)
- L65–66:0 `label` (FunctionDef)
- L67–83:0 `verify_fixture` (FunctionDef)
- L84–105:0 `worker_call` (FunctionDef)
- L106–129:0 `discover` (FunctionDef)
- L130–135:0 `score` (FunctionDef)
- L136–143:0 `graph_expr` (FunctionDef)
- L137–142:4 `graph_expr.walk` (FunctionDef)
- L144–179:0 `native_validate` (FunctionDef)
- L180–188:0 `rebuild` (FunctionDef)
- L189–193:0 `reload_state` (FunctionDef)
- L194–216:0 `controls` (FunctionDef)
- L217–301:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_qualify_induction`
- L39 G01 `research_bce_executable_memory_bce_raca_qualify_induction_add_prior`
- L40 G01 `research_bce_executable_memory_bce_raca_qualify_induction_add_prior_inc`
- L42 G01 `research_bce_executable_memory_bce_raca_qualify_induction_add_prior_walk`
- L56 G01 `research_bce_executable_memory_bce_raca_qualify_induction_calc`
- L194 G01 `research_bce_executable_memory_bce_raca_qualify_induction_controls`
- L106 G01 `research_bce_executable_memory_bce_raca_qualify_induction_discover`
- L29 G01 `research_bce_executable_memory_bce_raca_qualify_induction_empty`
- L31 G01 `research_bce_executable_memory_bce_raca_qualify_induction_expr`
- L136 G01 `research_bce_executable_memory_bce_raca_qualify_induction_graph_expr`
- L137 G01 `research_bce_executable_memory_bce_raca_qualify_induction_graph_expr_walk`
- L30 G01 `research_bce_executable_memory_bce_raca_qualify_induction_key`
- L65 G01 `research_bce_executable_memory_bce_raca_qualify_induction_label`
- L144 G01 `research_bce_executable_memory_bce_raca_qualify_induction_native_validate`
- L27 G01 `research_bce_executable_memory_bce_raca_qualify_induction_need`
- L62 G01 `research_bce_executable_memory_bce_raca_qualify_induction_predict`
- L1 G01 `research_bce_executable_memory_bce_raca_qualify_induction_rationale_1`
- L180 G01 `research_bce_executable_memory_bce_raca_qualify_induction_rebuild`
- L189 G01 `research_bce_executable_memory_bce_raca_qualify_induction_reload_state`
- L217 G01 `research_bce_executable_memory_bce_raca_qualify_induction_run`
- L130 G01 `research_bce_executable_memory_bce_raca_qualify_induction_score`
- L34 G01 `research_bce_executable_memory_bce_raca_qualify_induction_shape`
- L46 G01 `research_bce_executable_memory_bce_raca_qualify_induction_validate_expr`
- L67 G01 `research_bce_executable_memory_bce_raca_qualify_induction_verify_fixture`
- L84 G01 `research_bce_executable_memory_bce_raca_qualify_induction_worker_call`

## research/bce-executable-memory/BCE-RACA/qualify_induction_ci.py

- L18–20:0 `check` (FunctionDef)
- L22–24:0 `gitsha` (FunctionDef)
- L26–27:0 `sha` (FunctionDef)
- L29–30:0 `emit` (FunctionDef)
- L32–111:0 `main` (FunctionDef)
- L41–51:4 `main.run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_qualify_induction_ci`
- L18 G01 `research_bce_executable_memory_bce_raca_qualify_induction_ci_check`
- L29 G01 `research_bce_executable_memory_bce_raca_qualify_induction_ci_emit`
- L22 G01 `research_bce_executable_memory_bce_raca_qualify_induction_ci_gitsha`
- L32 G01 `research_bce_executable_memory_bce_raca_qualify_induction_ci_main`
- L41 G01 `research_bce_executable_memory_bce_raca_qualify_induction_ci_main_run`
- L1 G01 `research_bce_executable_memory_bce_raca_qualify_induction_ci_rationale_1`
- L26 G01 `research_bce_executable_memory_bce_raca_qualify_induction_ci_sha`

## research/bce-executable-memory/BCE-SDM-002/qualify_sdm.py

- L4–5:0 `need` (FunctionDef)
- L6–7:0 `sha` (FunctionDef)
- L8–15:0 `run` (FunctionDef)
- L16–35:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_sdm_002_qualify_sdm`
- L16 G01 `research_bce_executable_memory_bce_sdm_002_qualify_sdm_main`
- L4 G01 `research_bce_executable_memory_bce_sdm_002_qualify_sdm_need`
- L1 G01 `research_bce_executable_memory_bce_sdm_002_qualify_sdm_rationale_1`
- L8 G01 `research_bce_executable_memory_bce_sdm_002_qualify_sdm_run`
- L6 G01 `research_bce_executable_memory_bce_sdm_002_qualify_sdm_sha`

## research/bce-executable-memory/BCE-SDM-002/test_sdm_entry.py

- L5–34:0 `Builder` (ClassDef)
- L6–12:4 `Builder.test_derivation` (FunctionDef)
- L13–20:4 `Builder.test_probe_and_qualifier` (FunctionDef)
- L21–34:4 `Builder.test_attach_and_launcher` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_sdm_002_test_sdm_entry`
- L5 G01 `research_bce_executable_memory_bce_sdm_002_test_sdm_entry_builder`
- L21 G01 `research_bce_executable_memory_bce_sdm_002_test_sdm_entry_builder_test_attach_and_launcher`
- L6 G01 `research_bce_executable_memory_bce_sdm_002_test_sdm_entry_builder_test_derivation`
- L13 G01 `research_bce_executable_memory_bce_sdm_002_test_sdm_entry_builder_test_probe_and_qualifier`
- L1 G01 `research_bce_executable_memory_bce_sdm_002_test_sdm_entry_rationale_1`

## research/bce-executable-memory/BCE-UCA-002F/qualify.py

- L8–43:0 `lower` (FunctionDef)
- L15–37:1 `lower.emit` (FunctionDef)
- L44–46:0 `inputs` (FunctionDef)
- L47–47:0 `oracle` (FunctionDef)
- L48–60:0 `query` (FunctionDef)
- L61–107:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_uca_002f_qualify`
- L44 G01 `research_bce_executable_memory_bce_uca_002f_qualify_inputs`
- L8 G01 `research_bce_executable_memory_bce_uca_002f_qualify_lower`
- L15 G01 `research_bce_executable_memory_bce_uca_002f_qualify_lower_emit`
- L61 G01 `research_bce_executable_memory_bce_uca_002f_qualify_main`
- L47 G01 `research_bce_executable_memory_bce_uca_002f_qualify_oracle`
- L48 G01 `research_bce_executable_memory_bce_uca_002f_qualify_query`
- L1 G01 `research_bce_executable_memory_bce_uca_002f_qualify_rationale_1`

## research/bce-executable-memory/BCE-UCA-MCC-002/experiment.py

- L13–13:0 `token` (FunctionDef)
- L14–30:0 `fit` (FunctionDef)
- L32–45:0 `make` (FunctionDef)
- L47–49:0 `observe` (FunctionDef)
- L51–54:0 `winner` (FunctionDef)
- L56–100:0 `solve` (FunctionDef)
- L66–69:12 `solve.rank` (FunctionDef)
- L102–111:0 `run` (FunctionDef)
- L113–127:0 `redteam` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_uca_mcc_002_experiment`
- L14 G01 `research_bce_executable_memory_bce_uca_mcc_002_experiment_fit`
- L32 G01 `research_bce_executable_memory_bce_uca_mcc_002_experiment_make`
- L47 G01 `research_bce_executable_memory_bce_uca_mcc_002_experiment_observe`
- L113 G01 `research_bce_executable_memory_bce_uca_mcc_002_experiment_redteam`
- L102 G01 `research_bce_executable_memory_bce_uca_mcc_002_experiment_run`
- L56 G01 `research_bce_executable_memory_bce_uca_mcc_002_experiment_solve`
- L66 G01 `research_bce_executable_memory_bce_uca_mcc_002_experiment_solve_rank`
- L13 G01 `research_bce_executable_memory_bce_uca_mcc_002_experiment_token`
- L51 G01 `research_bce_executable_memory_bce_uca_mcc_002_experiment_winner`

## research/bce-executable-memory/BCL-MB4/score.py

- L32–33:0 `duration` (FunctionDef)
- L36–37:0 `count` (FunctionDef)
- L40–43:0 `tokens` (FunctionDef)
- L46–67:0 `result_row` (FunctionDef)
- L70–76:0 `comparable_matches` (FunctionDef)
- L79–93:0 `identity` (FunctionDef)
- L96–122:0 `check_proof` (FunctionDef)
- L125–128:0 `label_id` (FunctionDef)
- L131–210:0 `audit_mutations` (FunctionDef)
- L213–218:0 `percentile` (FunctionDef)
- L221–224:0 `add_tokens` (FunctionDef)
- L227–234:0 `break_even` (FunctionDef)
- L237–279:0 `summarize` (FunctionDef)
- L282–295:0 `quality_targets` (FunctionDef)
- L298–377:0 `score` (FunctionDef)
- L380–391:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bcl_mb4_score`
- L221 G01 `research_bce_executable_memory_bcl_mb4_score_add_tokens`
- L131 G01 `research_bce_executable_memory_bcl_mb4_score_audit_mutations`
- L227 G01 `research_bce_executable_memory_bcl_mb4_score_break_even`
- L96 G01 `research_bce_executable_memory_bcl_mb4_score_check_proof`
- L70 G01 `research_bce_executable_memory_bcl_mb4_score_comparable_matches`
- L36 G01 `research_bce_executable_memory_bcl_mb4_score_count`
- L32 G01 `research_bce_executable_memory_bcl_mb4_score_duration`
- L79 G01 `research_bce_executable_memory_bcl_mb4_score_identity`
- L125 G01 `research_bce_executable_memory_bcl_mb4_score_label_id`
- L380 G01 `research_bce_executable_memory_bcl_mb4_score_main`
- L213 G01 `research_bce_executable_memory_bcl_mb4_score_percentile`
- L282 G01 `research_bce_executable_memory_bcl_mb4_score_quality_targets`
- L1 G01 `research_bce_executable_memory_bcl_mb4_score_rationale_1`
- L132 G01 `research_bce_executable_memory_bcl_mb4_score_rationale_132`
- L46 G01 `research_bce_executable_memory_bcl_mb4_score_result_row`
- L298 G01 `research_bce_executable_memory_bcl_mb4_score_score`
- L237 G01 `research_bce_executable_memory_bcl_mb4_score_summarize`
- L40 G01 `research_bce_executable_memory_bcl_mb4_score_tokens`

## research/bce-executable-memory/BCL-MB5/batch.py

- L15–85:0 `main` (FunctionDef)
- L26–40:4 `main.phase` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bcl_mb5_batch`
- L15 G01 `research_bce_executable_memory_bcl_mb5_batch_main`
- L26 G01 `research_bce_executable_memory_bcl_mb5_batch_main_phase`
- L1 G01 `research_bce_executable_memory_bcl_mb5_batch_rationale_1`

## research/bce-executable-memory/BCL-MB6/mb6_batch.py

- L15–62:0 `main` (FunctionDef)
- L23–38:4 `main.run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bcl_mb6_mb6_batch`
- L15 G01 `research_bce_executable_memory_bcl_mb6_mb6_batch_main`
- L23 G01 `research_bce_executable_memory_bcl_mb6_mb6_batch_main_run`
- L1 G01 `research_bce_executable_memory_bcl_mb6_mb6_batch_rationale_1`

## research/mb2-neural/c14/qualify.py

- L6–33:0 `run` (FunctionDef)
- L1 G01 `research_mb2_neural_c14_qualify`
- L1 G01 `research_mb2_neural_c14_qualify_rationale_1`
- L6 G01 `research_mb2_neural_c14_qualify_run`

## research/mb2-neural/c17/scale_fixture.py

- L8–38:0 `build` (FunctionDef)
- L1 G01 `research_mb2_neural_c17_scale_fixture`
- L8 G01 `research_mb2_neural_c17_scale_fixture_build`
- L1 G01 `research_mb2_neural_c17_scale_fixture_rationale_1`

## research/mb2-neural/c20/test_product.py

- L12–144:0 `Tests` (ClassDef)
- L13–18:4 `Tests.setUp` (FunctionDef)
- L19–19:4 `Tests.tearDown` (FunctionDef)
- L20–35:4 `Tests.test_end_to_end_and_hybrid` (FunctionDef)
- L36–48:4 `Tests.test_pause_resume_and_disk_refusal` (FunctionDef)
- L49–56:4 `Tests.test_source_pinning_and_no_overwrite` (FunctionDef)
- L57–69:4 `Tests.test_tamper_and_unsupported` (FunctionDef)
- L70–86:4 `Tests.test_profile_isolation_and_backup` (FunctionDef)
- L87–92:4 `Tests.test_backup_attack` (FunctionDef)
- L93–99:4 `Tests.test_pressure_cancel_and_no_frozen_hybrid` (FunctionDef)
- L100–111:4 `Tests.test_c19_cancelled_audit_not_conflict` (FunctionDef)
- L105–107:8 `Tests.test_c19_cancelled_audit_not_conflict.stop_after_token` (FunctionDef)
- L112–121:4 `Tests.test_corrupt_registry_schema_and_link_profile` (FunctionDef)
- L122–133:4 `Tests.test_frozen_recipe_static` (FunctionDef)
- L134–139:4 `Tests.test_create_only_report` (FunctionDef)
- L140–144:4 `Tests.test_studio_dispatch` (FunctionDef)
- L1 G01 `research_mb2_neural_c20_test_product`
- L12 G01 `research_mb2_neural_c20_test_product_tests`
- L13 G01 `research_mb2_neural_c20_test_product_tests_setup`
- L19 G01 `research_mb2_neural_c20_test_product_tests_teardown`
- L87 G01 `research_mb2_neural_c20_test_product_tests_test_backup_attack`
- L100 G01 `research_mb2_neural_c20_test_product_tests_test_c19_cancelled_audit_not_conflict`
- L105 G01 `research_mb2_neural_c20_test_product_tests_test_c19_cancelled_audit_not_conflict_stop_after_token`
- L112 G01 `research_mb2_neural_c20_test_product_tests_test_corrupt_registry_schema_and_link_profile`
- L134 G01 `research_mb2_neural_c20_test_product_tests_test_create_only_report`
- L20 G01 `research_mb2_neural_c20_test_product_tests_test_end_to_end_and_hybrid`
- L122 G01 `research_mb2_neural_c20_test_product_tests_test_frozen_recipe_static`
- L36 G01 `research_mb2_neural_c20_test_product_tests_test_pause_resume_and_disk_refusal`
- L93 G01 `research_mb2_neural_c20_test_product_tests_test_pressure_cancel_and_no_frozen_hybrid`
- L70 G01 `research_mb2_neural_c20_test_product_tests_test_profile_isolation_and_backup`
- L49 G01 `research_mb2_neural_c20_test_product_tests_test_source_pinning_and_no_overwrite`
- L140 G01 `research_mb2_neural_c20_test_product_tests_test_studio_dispatch`
- L57 G01 `research_mb2_neural_c20_test_product_tests_test_tamper_and_unsupported`

## research/mb2-neural/c21/internal-f32/numerical-execution/b8_real_lifecycle.py

- L11–12:0 `require` (FunctionDef)
- L13–14:0 `digest` (FunctionDef)
- L15–69:0 `main` (FunctionDef)
- L25–29:8 `main.observed` (FunctionDef)
- L30–36:8 `main.refused` (FunctionDef)
- L45–47:16 `main.event` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_b8_real_lifecycle`
- L13 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_b8_real_lifecycle_digest`
- L15 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_b8_real_lifecycle_main`
- L45 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_b8_real_lifecycle_main_event`
- L25 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_b8_real_lifecycle_main_observed`
- L30 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_b8_real_lifecycle_main_refused`
- L1 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_b8_real_lifecycle_rationale_1`
- L11 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_b8_real_lifecycle_require`

## research/mb2-neural/c21/operator-kit/operational/qualify_windows.py

- L11–12:0 `need` (FunctionDef)
- L13–21:0 `module_rows` (FunctionDef)
- L23–39:0 `QualificationLedger` (ClassDef)
- L25–26:4 `QualificationLedger.__init__` (FunctionDef)
- L27–36:4 `QualificationLedger.attempt` (FunctionDef)
- L37–39:4 `QualificationLedger.require_all` (FunctionDef)
- L41–49:0 `positive_evidence` (FunctionDef)
- L50–54:0 `run` (FunctionDef)
- L55–57:0 `private_acl` (FunctionDef)
- L58–58:0 `write` (FunctionDef)
- L59–166:0 `qualify` (FunctionDef)
- L85–90:4 `qualify.setup` (FunctionDef)
- L91–97:4 `qualify.baseline` (FunctionDef)
- L99–118:4 `qualify.probe` (FunctionDef)
- L119–122:4 `qualify.bad_acl` (FunctionDef)
- L123–126:4 `qualify.bad_pin` (FunctionDef)
- L141–155:4 `qualify.watchdog_probe` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows`
- L13 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_module_rows`
- L11 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_need`
- L41 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_positive_evidence`
- L55 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_private_acl`
- L23 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_qualificationledger`
- L27 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_qualificationledger_attempt`
- L25 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_qualificationledger_init`
- L37 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_qualificationledger_require_all`
- L59 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_qualify`
- L119 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_qualify_bad_acl`
- L123 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_qualify_bad_pin`
- L91 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_qualify_baseline`
- L99 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_qualify_probe`
- L85 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_qualify_setup`
- L141 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_qualify_watchdog_probe`
- L1 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_rationale_1`
- L24 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_rationale_24`
- L50 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_run`
- L58 G01 `research_mb2_neural_c21_operator_kit_operational_qualify_windows_write`

## research/mb2-neural/c21/operator-kit/synthetic/llama.h

- L1 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama`
- L12 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_backend_free`
- L11 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_backend_init`
- L6 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_model`
- L10 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_model_default_params`
- L18 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_model_free`
- L19 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_model_get_vocab`
- L15 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_model_load_from_file`
- L9 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_model_params`
- L9 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_model_params_check_tensors`
- L9 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_model_params_kv_overrides`
- L9 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_model_params_load_mtp`
- L9 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_model_params_n_gpu_layers`
- L9 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_model_params_no_alloc`
- L9 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_model_params_tensor_buft_overrides`
- L9 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_model_params_use_extra_bufts`
- L9 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_model_params_vocab_only`
- L6 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_model_vocab`
- L13 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_supports_gpu_offload`
- L14 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_supports_rpc`
- L7 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_token`
- L8 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_token_attr`
- L8 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_token_attr_llama_token_attr_byte`
- L8 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_token_attr_llama_token_attr_normal`
- L27 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_token_to_piece`
- L32 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_tokenize`
- L5 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_vocab`
- L21 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_vocab_bos`
- L22 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_vocab_eos`
- L23 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_vocab_get_add_bos`
- L24 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_vocab_get_add_eos`
- L26 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_vocab_get_attr`
- L25 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_vocab_is_eog`
- L20 G01 `research_mb2_neural_c21_operator_kit_synthetic_llama_llama_vocab_n_tokens`

## research/mb2-neural/c21/operator-kit/windows-native/test_prepare.py

- L5–32:0 `Controls` (ClassDef)
- L6–11:1 `Controls.test_capture` (FunctionDef)
- L12–16:1 `Controls.test_probe_injection` (FunctionDef)
- L17–18:1 `Controls.test_ambiguous_main` (FunctionDef)
- L19–21:1 `Controls.test_windows_cmake_paths` (FunctionDef)
- L22–23:1 `Controls.test_changed_anchor` (FunctionDef)
- L24–28:1 `Controls.test_pe` (FunctionDef)
- L29–32:1 `Controls.test_invalid_pe` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_operator_kit_windows_native_test_prepare`
- L5 G01 `research_mb2_neural_c21_operator_kit_windows_native_test_prepare_controls`
- L17 G01 `research_mb2_neural_c21_operator_kit_windows_native_test_prepare_controls_test_ambiguous_main`
- L6 G01 `research_mb2_neural_c21_operator_kit_windows_native_test_prepare_controls_test_capture`
- L22 G01 `research_mb2_neural_c21_operator_kit_windows_native_test_prepare_controls_test_changed_anchor`
- L29 G01 `research_mb2_neural_c21_operator_kit_windows_native_test_prepare_controls_test_invalid_pe`
- L24 G01 `research_mb2_neural_c21_operator_kit_windows_native_test_prepare_controls_test_pe`
- L12 G01 `research_mb2_neural_c21_operator_kit_windows_native_test_prepare_controls_test_probe_injection`
- L19 G01 `research_mb2_neural_c21_operator_kit_windows_native_test_prepare_controls_test_windows_cmake_paths`

## research/mb2-neural/c21/reference-capture/capture_core.hpp

- L1 G01 `research_mb2_neural_c21_reference_capture_capture_core`
- L21 G01 `research_mb2_neural_c21_reference_capture_capture_core_ascii_prompt`
- L23 G01 `research_mb2_neural_c21_reference_capture_capture_core_bytestate`
- L24 G01 `research_mb2_neural_c21_reference_capture_capture_core_bytestate_bytes`
- L24 G01 `research_mb2_neural_c21_reference_capture_capture_core_bytestate_emitted`
- L34 G01 `research_mb2_neural_c21_reference_capture_capture_core_bytestate_finish`
- L24 G01 `research_mb2_neural_c21_reference_capture_capture_core_bytestate_fragment`
- L24 G01 `research_mb2_neural_c21_reference_capture_capture_core_bytestate_needed`
- L24 G01 `research_mb2_neural_c21_reference_capture_capture_core_bytestate_pending`
- L24 G01 `research_mb2_neural_c21_reference_capture_capture_core_bytestate_reason`
- L25 G01 `research_mb2_neural_c21_reference_capture_capture_core_bytestate_select`
- L24 G01 `research_mb2_neural_c21_reference_capture_capture_core_bytestate_selected`
- L24 G01 `research_mb2_neural_c21_reference_capture_capture_core_bytestate_terminal`
- L16 G01 `research_mb2_neural_c21_reference_capture_capture_core_hex`
- L19 G01 `research_mb2_neural_c21_reference_capture_capture_core_numbers`
- L18 G01 `research_mb2_neural_c21_reference_capture_capture_core_quote`
- L15 G01 `research_mb2_neural_c21_reference_capture_capture_core_require`
- L56 G01 `research_mb2_neural_c21_reference_capture_capture_core_shape`
- L37 G01 `research_mb2_neural_c21_reference_capture_capture_core_stage`
- L38 G01 `research_mb2_neural_c21_reference_capture_capture_core_stage_ac5d84bfae72`
- L37 G01 `research_mb2_neural_c21_reference_capture_capture_core_stage_layer`
- L37 G01 `research_mb2_neural_c21_reference_capture_capture_core_stage_name`
- L57 G01 `research_mb2_neural_c21_reference_capture_capture_core_tensor_roles`
- L20 G01 `research_mb2_neural_c21_reference_capture_capture_core_top3`
- L17 G01 `research_mb2_neural_c21_reference_capture_capture_core_unhex`

## research/mb2-neural/c21/test_b4_group_contract.py

- L25–47:0 `bank` (FunctionDef)
- L50–62:0 `metadata` (FunctionDef)
- L65–90:0 `MemoryReader` (ClassDef)
- L66–72:4 `MemoryReader.__init__` (FunctionDef)
- L74–76:4 `MemoryReader.__enter__` (FunctionDef)
- L78–79:4 `MemoryReader.__exit__` (FunctionDef)
- L81–83:4 `MemoryReader.check` (FunctionDef)
- L85–90:4 `MemoryReader.read` (FunctionDef)
- L93–128:0 `expected` (FunctionDef)
- L95–96:4 `expected.dot` (FunctionDef)
- L98–100:4 `expected.norm` (FunctionDef)
- L102–103:4 `expected.project` (FunctionDef)
- L105–107:4 `expected.rotate` (FunctionDef)
- L131–174:0 `GroupContract` (ClassDef)
- L132–168:4 `GroupContract.witness` (FunctionDef)
- L152–156:28 `GroupContract.witness.sink` (FunctionDef)
- L170–171:4 `GroupContract.test_grouped_four_queries_two_groups` (FunctionDef)
- L173–174:4 `GroupContract.test_ungrouped_four_queries_four_groups` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_test_b4_group_contract`
- L25 G01 `research_mb2_neural_c21_test_b4_group_contract_bank`
- L93 G01 `research_mb2_neural_c21_test_b4_group_contract_expected`
- L95 G01 `research_mb2_neural_c21_test_b4_group_contract_expected_dot`
- L98 G01 `research_mb2_neural_c21_test_b4_group_contract_expected_norm`
- L102 G01 `research_mb2_neural_c21_test_b4_group_contract_expected_project`
- L105 G01 `research_mb2_neural_c21_test_b4_group_contract_expected_rotate`
- L131 G01 `research_mb2_neural_c21_test_b4_group_contract_groupcontract`
- L170 G01 `research_mb2_neural_c21_test_b4_group_contract_groupcontract_test_grouped_four_queries_two_groups`
- L173 G01 `research_mb2_neural_c21_test_b4_group_contract_groupcontract_test_ungrouped_four_queries_four_groups`
- L132 G01 `research_mb2_neural_c21_test_b4_group_contract_groupcontract_witness`
- L152 G01 `research_mb2_neural_c21_test_b4_group_contract_groupcontract_witness_sink`
- L65 G01 `research_mb2_neural_c21_test_b4_group_contract_memoryreader`
- L81 G01 `research_mb2_neural_c21_test_b4_group_contract_memoryreader_check`
- L74 G01 `research_mb2_neural_c21_test_b4_group_contract_memoryreader_enter`
- L78 G01 `research_mb2_neural_c21_test_b4_group_contract_memoryreader_exit`
- L66 G01 `research_mb2_neural_c21_test_b4_group_contract_memoryreader_init`
- L85 G01 `research_mb2_neural_c21_test_b4_group_contract_memoryreader_read`
- L50 G01 `research_mb2_neural_c21_test_b4_group_contract_metadata`
- L1 G01 `research_mb2_neural_c21_test_b4_group_contract_rationale_1`
- L94 G01 `research_mb2_neural_c21_test_b4_group_contract_rationale_94`

## research/mb2-neural/c21/test_compatibility.py

- L17–19:0 `metadata` (FunctionDef)
- L21–31:0 `build` (FunctionDef)
- L22–29:4 `build.altered` (FunctionDef)
- L33–43:0 `Fake` (ClassDef)
- L34–35:4 `Fake.__init__` (FunctionDef)
- L36–36:4 `Fake.__enter__` (FunctionDef)
- L37–37:4 `Fake.__exit__` (FunctionDef)
- L38–42:4 `Fake.step` (FunctionDef)
- L43–43:4 `Fake.metrics` (FunctionDef)
- L45–126:0 `Compatibility` (ClassDef)
- L46–52:4 `Compatibility.setUp` (FunctionDef)
- L53–68:4 `Compatibility.test_exact_policy_and_plan_source_brain` (FunctionDef)
- L69–72:4 `Compatibility.test_explicit_values_win` (FunctionDef)
- L73–79:4 `Compatibility.test_required_and_optional_negative` (FunctionDef)
- L80–89:4 `Compatibility.test_invalid_byte_maps` (FunctionDef)
- L90–96:4 `Compatibility.test_input_scope_and_missing_prefix_fallback` (FunctionDef)
- L97–103:4 `Compatibility.generate` (FunctionDef)
- L104–105:4 `Compatibility.test_ascii_byte_then_normal_eos` (FunctionDef)
- L106–111:4 `Compatibility.test_invalid_incomplete_and_out_of_scope_bytes` (FunctionDef)
- L112–120:4 `Compatibility.test_cancel_pending_and_receipt` (FunctionDef)
- L117–117:8 `Compatibility.test_cancel_pending_and_receipt.run` (FunctionDef)
- L121–126:4 `Compatibility.test_c19_projection` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_test_compatibility`
- L21 G01 `research_mb2_neural_c21_test_compatibility_build`
- L22 G01 `research_mb2_neural_c21_test_compatibility_build_altered`
- L45 G01 `research_mb2_neural_c21_test_compatibility_compatibility`
- L97 G01 `research_mb2_neural_c21_test_compatibility_compatibility_generate`
- L46 G01 `research_mb2_neural_c21_test_compatibility_compatibility_setup`
- L104 G01 `research_mb2_neural_c21_test_compatibility_compatibility_test_ascii_byte_then_normal_eos`
- L121 G01 `research_mb2_neural_c21_test_compatibility_compatibility_test_c19_projection`
- L112 G01 `research_mb2_neural_c21_test_compatibility_compatibility_test_cancel_pending_and_receipt`
- L117 G01 `research_mb2_neural_c21_test_compatibility_compatibility_test_cancel_pending_and_receipt_run`
- L53 G01 `research_mb2_neural_c21_test_compatibility_compatibility_test_exact_policy_and_plan_source_brain`
- L69 G01 `research_mb2_neural_c21_test_compatibility_compatibility_test_explicit_values_win`
- L90 G01 `research_mb2_neural_c21_test_compatibility_compatibility_test_input_scope_and_missing_prefix_fallback`
- L80 G01 `research_mb2_neural_c21_test_compatibility_compatibility_test_invalid_byte_maps`
- L106 G01 `research_mb2_neural_c21_test_compatibility_compatibility_test_invalid_incomplete_and_out_of_scope_bytes`
- L73 G01 `research_mb2_neural_c21_test_compatibility_compatibility_test_required_and_optional_negative`
- L33 G01 `research_mb2_neural_c21_test_compatibility_fake`
- L36 G01 `research_mb2_neural_c21_test_compatibility_fake_enter`
- L37 G01 `research_mb2_neural_c21_test_compatibility_fake_exit`
- L34 G01 `research_mb2_neural_c21_test_compatibility_fake_init`
- L43 G01 `research_mb2_neural_c21_test_compatibility_fake_metrics`
- L38 G01 `research_mb2_neural_c21_test_compatibility_fake_step`
- L17 G01 `research_mb2_neural_c21_test_compatibility_metadata`
- L1 G01 `research_mb2_neural_c21_test_compatibility_rationale_1`

## research/mb2-neural/c21/test_help.py

- L7–18:0 `Clock` (ClassDef)
- L8–8:4 `Clock.__init__` (FunctionDef)
- L9–10:4 `Clock.after` (FunctionDef)
- L11–11:4 `Clock.cancel` (FunctionDef)
- L12–18:4 `Clock.advance` (FunctionDef)
- L19–46:0 `Help` (ClassDef)
- L20–22:4 `Help.setUp` (FunctionDef)
- L23–26:4 `Help.test_300ms_and_800ms` (FunctionDef)
- L27–31:4 `Help.test_rapid_crossing_and_hover_popup_keep` (FunctionDef)
- L32–35:4 `Help.test_disabled_hover_but_persistent_works` (FunctionDef)
- L36–37:4 `Help.test_close_cancels_even_stale_timer_callback` (FunctionDef)
- L38–46:4 `Help.test_help_catalog_and_bindings` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_test_help`
- L7 G01 `research_mb2_neural_c21_test_help_clock`
- L12 G01 `research_mb2_neural_c21_test_help_clock_advance`
- L9 G01 `research_mb2_neural_c21_test_help_clock_after`
- L11 G01 `research_mb2_neural_c21_test_help_clock_cancel`
- L8 G01 `research_mb2_neural_c21_test_help_clock_init`
- L19 G01 `research_mb2_neural_c21_test_help_help`
- L20 G01 `research_mb2_neural_c21_test_help_help_setup`
- L23 G01 `research_mb2_neural_c21_test_help_help_test_300ms_and_800ms`
- L36 G01 `research_mb2_neural_c21_test_help_help_test_close_cancels_even_stale_timer_callback`
- L32 G01 `research_mb2_neural_c21_test_help_help_test_disabled_hover_but_persistent_works`
- L38 G01 `research_mb2_neural_c21_test_help_help_test_help_catalog_and_bindings`
- L27 G01 `research_mb2_neural_c21_test_help_help_test_rapid_crossing_and_hover_popup_keep`
- L1 G01 `research_mb2_neural_c21_test_help_rationale_1`

## research/mb2-neural/c21/test_preflight.py

- L10–67:0 `Tests` (ClassDef)
- L11–16:4 `Tests.setUp` (FunctionDef)
- L17–25:4 `Tests.test_inventory_and_legacy_bytes` (FunctionDef)
- L26–39:4 `Tests.test_unsupported_before_writer` (FunctionDef)
- L40–45:4 `Tests.test_pin_no_write` (FunctionDef)
- L46–56:4 `Tests.test_resource_boundaries` (FunctionDef)
- L57–60:4 `Tests.test_truncated` (FunctionDef)
- L61–67:4 `Tests.test_report_redaction` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_test_preflight`
- L10 G01 `research_mb2_neural_c21_test_preflight_tests`
- L11 G01 `research_mb2_neural_c21_test_preflight_tests_setup`
- L17 G01 `research_mb2_neural_c21_test_preflight_tests_test_inventory_and_legacy_bytes`
- L40 G01 `research_mb2_neural_c21_test_preflight_tests_test_pin_no_write`
- L61 G01 `research_mb2_neural_c21_test_preflight_tests_test_report_redaction`
- L46 G01 `research_mb2_neural_c21_test_preflight_tests_test_resource_boundaries`
- L57 G01 `research_mb2_neural_c21_test_preflight_tests_test_truncated`
- L26 G01 `research_mb2_neural_c21_test_preflight_tests_test_unsupported_before_writer`

## research/mb2-neural/c25/installer_ui.py

- L15–39:0 `command_for` (FunctionDef)
- L42–235:0 `run` (FunctionDef)
- L72–79:4 `run.choose` (FunctionDef)
- L113–115:4 `run.change_controls` (FunctionDef)
- L117–155:4 `run.launch` (FunctionDef)
- L146–154:8 `run.launch.work` (FunctionDef)
- L157–161:4 `run.request_stop` (FunctionDef)
- L163–173:4 `run.close` (FunctionDef)
- L175–208:4 `run.poll` (FunctionDef)
- L238–434:0 `run_guided` (FunctionDef)
- L283–292:4 `run_guided.journal` (FunctionDef)
- L299–302:4 `run_guided.controls` (FunctionDef)
- L304–329:4 `run_guided.start` (FunctionDef)
- L321–328:8 `run_guided.start.work` (FunctionDef)
- L331–336:4 `run_guided.cancel_request` (FunctionDef)
- L338–348:4 `run_guided.export_log` (FunctionDef)
- L350–356:4 `run_guided.close` (FunctionDef)
- L358–415:4 `run_guided.poll` (FunctionDef)
- L1 G01 `research_mb2_neural_c25_installer_ui`
- L15 G01 `research_mb2_neural_c25_installer_ui_command_for`
- L1 G01 `research_mb2_neural_c25_installer_ui_rationale_1`
- L16 G01 `research_mb2_neural_c25_installer_ui_rationale_16`
- L239 G01 `research_mb2_neural_c25_installer_ui_rationale_239`
- L42 G01 `research_mb2_neural_c25_installer_ui_run`
- L113 G01 `research_mb2_neural_c25_installer_ui_run_change_controls`
- L72 G01 `research_mb2_neural_c25_installer_ui_run_choose`
- L163 G01 `research_mb2_neural_c25_installer_ui_run_close`
- L238 G01 `research_mb2_neural_c25_installer_ui_run_guided`
- L331 G01 `research_mb2_neural_c25_installer_ui_run_guided_cancel_request`
- L350 G01 `research_mb2_neural_c25_installer_ui_run_guided_close`
- L299 G01 `research_mb2_neural_c25_installer_ui_run_guided_controls`
- L338 G01 `research_mb2_neural_c25_installer_ui_run_guided_export_log`
- L283 G01 `research_mb2_neural_c25_installer_ui_run_guided_journal`
- L358 G01 `research_mb2_neural_c25_installer_ui_run_guided_poll`
- L304 G01 `research_mb2_neural_c25_installer_ui_run_guided_start`
- L321 G01 `research_mb2_neural_c25_installer_ui_run_guided_start_work`
- L117 G01 `research_mb2_neural_c25_installer_ui_run_launch`
- L146 G01 `research_mb2_neural_c25_installer_ui_run_launch_work`
- L175 G01 `research_mb2_neural_c25_installer_ui_run_poll`
- L157 G01 `research_mb2_neural_c25_installer_ui_run_request_stop`

## research/mb2-neural/c25/native_admission.py

- L28–35:0 `read` (FunctionDef)
- L38–42:0 `canonical_record` (FunctionDef)
- L45–70:0 `check_qualification` (FunctionDef)
- L73–87:0 `check_pe` (FunctionDef)
- L90–138:0 `reviewed_entries` (FunctionDef)
- L141–159:0 `check_manifest` (FunctionDef)
- L1 G01 `research_mb2_neural_c25_native_admission`
- L38 G01 `research_mb2_neural_c25_native_admission_canonical_record`
- L141 G01 `research_mb2_neural_c25_native_admission_check_manifest`
- L73 G01 `research_mb2_neural_c25_native_admission_check_pe`
- L45 G01 `research_mb2_neural_c25_native_admission_check_qualification`
- L1 G01 `research_mb2_neural_c25_native_admission_rationale_1`
- L142 G01 `research_mb2_neural_c25_native_admission_rationale_142`
- L46 G01 `research_mb2_neural_c25_native_admission_rationale_46`
- L91 G01 `research_mb2_neural_c25_native_admission_rationale_91`
- L28 G01 `research_mb2_neural_c25_native_admission_read`
- L90 G01 `research_mb2_neural_c25_native_admission_reviewed_entries`

## research/mb2-neural/c25/test_windows_integration.py

- L14–178:0 `Integration` (ClassDef)
- L15–28:4 `Integration.setUp` (FunctionDef)
- L30–61:4 `Integration.package` (FunctionDef)
- L63–64:4 `Integration.fake_link` (FunctionDef)
- L66–71:4 `Integration.install` (FunctionDef)
- L73–85:4 `Integration.test_inventory_and_inner_manifest_exact` (FunctionDef)
- L87–102:4 `Integration.test_missing_dependency_license_pin_and_changed_file` (FunctionDef)
- L104–121:4 `Integration.test_wrapper_stable_shortcut_upgrade_rollback_and_launch` (FunctionDef)
- L112–113:8 `Integration.test_wrapper_stable_shortcut_upgrade_rollback_and_launch.popen` (FunctionDef)
- L123–130:4 `Integration.test_failed_upgrade_keeps_active_and_shortcut` (FunctionDef)
- L132–137:4 `Integration.test_failed_first_install_no_visible_shortcut` (FunctionDef)
- L139–150:4 `Integration.test_unowned_or_changed_shortcut_refused` (FunctionDef)
- L152–166:4 `Integration.test_startup_receipt_and_isolated_profile` (FunctionDef)
- L154–160:8 `Integration.test_startup_receipt_and_isolated_profile.run` (FunctionDef)
- L168–178:4 `Integration.test_startup_hook_source_contract` (FunctionDef)
- L1 G01 `research_mb2_neural_c25_test_windows_integration`
- L14 G01 `research_mb2_neural_c25_test_windows_integration_integration`
- L63 G01 `research_mb2_neural_c25_test_windows_integration_integration_fake_link`
- L66 G01 `research_mb2_neural_c25_test_windows_integration_integration_install`
- L30 G01 `research_mb2_neural_c25_test_windows_integration_integration_package`
- L15 G01 `research_mb2_neural_c25_test_windows_integration_integration_setup`
- L132 G01 `research_mb2_neural_c25_test_windows_integration_integration_test_failed_first_install_no_visible_shortcut`
- L123 G01 `research_mb2_neural_c25_test_windows_integration_integration_test_failed_upgrade_keeps_active_and_shortcut`
- L73 G01 `research_mb2_neural_c25_test_windows_integration_integration_test_inventory_and_inner_manifest_exact`
- L87 G01 `research_mb2_neural_c25_test_windows_integration_integration_test_missing_dependency_license_pin_and_changed_file`
- L168 G01 `research_mb2_neural_c25_test_windows_integration_integration_test_startup_hook_source_contract`
- L152 G01 `research_mb2_neural_c25_test_windows_integration_integration_test_startup_receipt_and_isolated_profile`
- L154 G01 `research_mb2_neural_c25_test_windows_integration_integration_test_startup_receipt_and_isolated_profile_run`
- L139 G01 `research_mb2_neural_c25_test_windows_integration_integration_test_unowned_or_changed_shortcut_refused`
- L104 G01 `research_mb2_neural_c25_test_windows_integration_integration_test_wrapper_stable_shortcut_upgrade_rollback_and_launch`
- L112 G01 `research_mb2_neural_c25_test_windows_integration_integration_test_wrapper_stable_shortcut_upgrade_rollback_and_launch_popen`
- L1 G01 `research_mb2_neural_c25_test_windows_integration_rationale_1`

## research/mb2-neural/c25/windows_installer.py

- L25–27:0 `native` (FunctionDef)
- L30–50:0 `known_folder` (FunctionDef)
- L33–35:4 `known_folder.GUID` (ClassDef)
- L53–63:0 `paths` (FunctionDef)
- L66–74:0 `clean_env` (FunctionDef)
- L77–90:0 `startup_check` (FunctionDef)
- L93–116:0 `ensure_wrapper` (FunctionDef)
- L119–129:0 `shortcut_record` (FunctionDef)
- L132–139:0 `check_shortcut` (FunctionDef)
- L142–162:0 `ensure_shortcut` (FunctionDef)
- L165–172:0 `remove_shortcut` (FunctionDef)
- L175–200:0 `native_link` (FunctionDef)
- L203–223:0 `run_shortcut_process` (FunctionDef)
- L226–258:0 `install` (FunctionDef)
- L261–268:0 `launch` (FunctionDef)
- L271–302:0 `uninstall` (FunctionDef)
- L305–330:0 `cleanup` (FunctionDef)
- L333–405:0 `main` (FunctionDef)
- L1 G01 `research_mb2_neural_c25_windows_installer`
- L132 G01 `research_mb2_neural_c25_windows_installer_check_shortcut`
- L66 G01 `research_mb2_neural_c25_windows_installer_clean_env`
- L305 G01 `research_mb2_neural_c25_windows_installer_cleanup`
- L142 G01 `research_mb2_neural_c25_windows_installer_ensure_shortcut`
- L93 G01 `research_mb2_neural_c25_windows_installer_ensure_wrapper`
- L226 G01 `research_mb2_neural_c25_windows_installer_install`
- L30 G01 `research_mb2_neural_c25_windows_installer_known_folder`
- L261 G01 `research_mb2_neural_c25_windows_installer_launch`
- L333 G01 `research_mb2_neural_c25_windows_installer_main`
- L25 G01 `research_mb2_neural_c25_windows_installer_native`
- L175 G01 `research_mb2_neural_c25_windows_installer_native_link`
- L53 G01 `research_mb2_neural_c25_windows_installer_paths`
- L1 G01 `research_mb2_neural_c25_windows_installer_rationale_1`
- L306 G01 `research_mb2_neural_c25_windows_installer_rationale_306`
- L78 G01 `research_mb2_neural_c25_windows_installer_rationale_78`
- L165 G01 `research_mb2_neural_c25_windows_installer_remove_shortcut`
- L203 G01 `research_mb2_neural_c25_windows_installer_run_shortcut_process`
- L119 G01 `research_mb2_neural_c25_windows_installer_shortcut_record`
- L77 G01 `research_mb2_neural_c25_windows_installer_startup_check`
- L271 G01 `research_mb2_neural_c25_windows_installer_uninstall`

## tools/local-bridge/prepare_bce_final.py

- L25–75:0 `launcher` (FunctionDef)
- L78–104:0 `prepare` (FunctionDef)
- L1 G01 `tools_local_bridge_prepare_bce_final`
- L25 G01 `tools_local_bridge_prepare_bce_final_launcher`
- L78 G01 `tools_local_bridge_prepare_bce_final_prepare`
- L1 G01 `tools_local_bridge_prepare_bce_final_rationale_1`

## tools/local-bridge/verify_bce_restart.py

- L41–43:0 `require` (FunctionDef)
- L46–56:0 `snapshot` (FunctionDef)
- L60–100:0 `launch` (FunctionDef)
- L66–70:4 `launch.capture_output` (FunctionDef)
- L103–112:0 `request` (FunctionDef)
- L115–130:0 `observe` (FunctionDef)
- L133–164:0 `main` (FunctionDef)
- L1 G01 `tools_local_bridge_verify_bce_restart`
- L60 G01 `tools_local_bridge_verify_bce_restart_launch`
- L66 G01 `tools_local_bridge_verify_bce_restart_launch_capture_output`
- L133 G01 `tools_local_bridge_verify_bce_restart_main`
- L115 G01 `tools_local_bridge_verify_bce_restart_observe`
- L1 G01 `tools_local_bridge_verify_bce_restart_rationale_1`
- L103 G01 `tools_local_bridge_verify_bce_restart_request`
- L41 G01 `tools_local_bridge_verify_bce_restart_require`
- L46 G01 `tools_local_bridge_verify_bce_restart_snapshot`

