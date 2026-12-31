# Micro symbols (source line ranges; G01 IDs where available)

## .github/workflows/bce-21b1-capture-build-once.yml


## .github/workflows/bce-ann-alpha22-build-once.yml


## .github/workflows/bce-ann-alpha23-build-once.yml


## .github/workflows/bce-ann07b-options-once.yml


## .github/workflows/bce-ar02b-native-once.yml


## .github/workflows/bce-mb1-custody-once.yml


## .github/workflows/bce-mb1b-recovery-once.yml


## .github/workflows/bce-mb1c-once.yml


## .github/workflows/bce-mb2-c10-once.yml


## .github/workflows/bce-mcc-008-once.yml


## .github/workflows/bce-uca-002d.yml


## .github/workflows/genesis-g03-tests.yml


## .github/workflows/genesis-g14-2-prefix-kv-native.yml


## .github/workflows/genesis-g21-1r-independent.yml


## .github/workflows/raca-dev006-r1.yml


## app/alpha/telemetry.py

- L17–47:0 `windows_process` (FunctionDef)
- L20–23:4 `windows_process.Memory` (ClassDef)
- L24–25:4 `windows_process.Io` (ClassDef)
- L49–71:0 `linux_process` (FunctionDef)
- L73–78:0 `process_sample` (FunctionDef)
- L80–94:0 `memory` (FunctionDef)
- L82–84:8 `memory.Status` (ClassDef)
- L96–118:0 `gpu` (FunctionDef)
- L120–134:0 `system_cpu` (FunctionDef)
- L136–140:0 `hardware` (FunctionDef)
- L142–203:0 `Sampler` (ClassDef)
- L144–149:4 `Sampler.__init__` (FunctionDef)
- L150–153:4 `Sampler._sample` (FunctionDef)
- L154–157:4 `Sampler._run` (FunctionDef)
- L158–162:4 `Sampler._gpu_run` (FunctionDef)
- L163–166:4 `Sampler.start` (FunctionDef)
- L167–170:4 `Sampler.stop` (FunctionDef)
- L171–203:4 `Sampler.summary` (FunctionDef)
- L220–221:0 `number` (FunctionDef)
- L224–226:0 `metric` (FunctionDef)
- L229–231:0 `delta` (FunctionDef)
- L234–316:0 `OperationMonitor` (ClassDef)
- L236–250:4 `OperationMonitor.__init__` (FunctionDef)
- L252–257:4 `OperationMonitor.phase` (FunctionDef)
- L259–316:4 `OperationMonitor.finish` (FunctionDef)
- L319–337:0 `OperationHistory` (ClassDef)
- L321–323:4 `OperationHistory.__init__` (FunctionDef)
- L325–327:4 `OperationHistory.append` (FunctionDef)
- L329–337:4 `OperationHistory.archive` (FunctionDef)
- L1 G01 `app_alpha_telemetry`
- L229 G01 `app_alpha_telemetry_delta`
- L96 G01 `app_alpha_telemetry_gpu`
- L136 G01 `app_alpha_telemetry_hardware`
- L49 G01 `app_alpha_telemetry_linux_process`
- L80 G01 `app_alpha_telemetry_memory`
- L224 G01 `app_alpha_telemetry_metric`
- L220 G01 `app_alpha_telemetry_number`
- L319 G01 `app_alpha_telemetry_operationhistory`
- L325 G01 `app_alpha_telemetry_operationhistory_append`
- L329 G01 `app_alpha_telemetry_operationhistory_archive`
- L321 G01 `app_alpha_telemetry_operationhistory_init`
- L234 G01 `app_alpha_telemetry_operationmonitor`
- L259 G01 `app_alpha_telemetry_operationmonitor_finish`
- L236 G01 `app_alpha_telemetry_operationmonitor_init`
- L252 G01 `app_alpha_telemetry_operationmonitor_phase`
- L73 G01 `app_alpha_telemetry_process_sample`
- L1 G01 `app_alpha_telemetry_rationale_1`
- L143 G01 `app_alpha_telemetry_rationale_143`
- L235 G01 `app_alpha_telemetry_rationale_235`
- L320 G01 `app_alpha_telemetry_rationale_320`
- L142 G01 `app_alpha_telemetry_sampler`
- L158 G01 `app_alpha_telemetry_sampler_gpu_run`
- L144 G01 `app_alpha_telemetry_sampler_init`
- L154 G01 `app_alpha_telemetry_sampler_run`
- L150 G01 `app_alpha_telemetry_sampler_sample`
- L163 G01 `app_alpha_telemetry_sampler_start`
- L167 G01 `app_alpha_telemetry_sampler_stop`
- L171 G01 `app_alpha_telemetry_sampler_summary`
- L120 G01 `app_alpha_telemetry_system_cpu`
- L17 G01 `app_alpha_telemetry_windows_process`

## app/alpha/tests/test_ar09b_lifecycle_boundary.py

- L11–31:0 `LifecycleAdmission` (ClassDef)
- L12–18:4 `LifecycleAdmission.test_refuses_missing_technical_status` (FunctionDef)
- L20–31:4 `LifecycleAdmission.test_refuses_wrong_draft_digest_before_install_access` (FunctionDef)
- L1 G01 `app_alpha_tests_test_ar09b_lifecycle_boundary`
- L11 G01 `app_alpha_tests_test_ar09b_lifecycle_boundary_lifecycleadmission`
- L12 G01 `app_alpha_tests_test_ar09b_lifecycle_boundary_lifecycleadmission_test_refuses_missing_technical_status`
- L20 G01 `app_alpha_tests_test_ar09b_lifecycle_boundary_lifecycleadmission_test_refuses_wrong_draft_digest_before_install_access`
- L1 G01 `app_alpha_tests_test_ar09b_lifecycle_boundary_rationale_1`

## app/alpha/tests/test_ar09c3_diagnostics.py

- L15–27:0 `Adapter` (ClassDef)
- L18–26:4 `Adapter.call` (FunctionDef)
- L27–27:4 `Adapter.redact` (FunctionDef)
- L29–38:0 `upstream` (FunctionDef)
- L30–37:4 `upstream.Base` (ClassDef)
- L31–31:8 `upstream.Base.allowed` (FunctionDef)
- L32–32:8 `upstream.Base.authorized` (FunctionDef)
- L33–36:8 `upstream.Base.send` (FunctionDef)
- L37–37:8 `upstream.Base.log_message` (FunctionDef)
- L40–86:0 `DiagnosticsTests` (ClassDef)
- L41–46:4 `DiagnosticsTests.test_metric_semantics` (FunctionDef)
- L48–57:4 `DiagnosticsTests.test_actual_process_observation` (FunctionDef)
- L59–65:4 `DiagnosticsTests.test_no_sampler_available` (FunctionDef)
- L60–60:8 `DiagnosticsTests.test_no_sampler_available.unavailable` (FunctionDef)
- L67–75:4 `DiagnosticsTests.test_bounded_history` (FunctionDef)
- L77–86:4 `DiagnosticsTests.test_estimates_and_redaction` (FunctionDef)
- L88–131:0 `HTTPTests` (ClassDef)
- L89–92:4 `HTTPTests.setUp` (FunctionDef)
- L93–94:4 `HTTPTests.close` (FunctionDef)
- L95–101:4 `HTTPTests.request` (FunctionDef)
- L102–113:4 `HTTPTests.test_inspection_success_held_and_export_auth` (FunctionDef)
- L114–121:4 `HTTPTests.test_refused_and_malformed_requests_observed` (FunctionDef)
- L122–126:4 `HTTPTests.test_unauthorized_not_recorded` (FunctionDef)
- L127–131:4 `HTTPTests.test_run_output_not_in_diagnostics` (FunctionDef)
- L1 G01 `app_alpha_tests_test_ar09c3_diagnostics`
- L15 G01 `app_alpha_tests_test_ar09c3_diagnostics_adapter`
- L18 G01 `app_alpha_tests_test_ar09c3_diagnostics_adapter_call`
- L27 G01 `app_alpha_tests_test_ar09c3_diagnostics_adapter_redact`
- L40 G01 `app_alpha_tests_test_ar09c3_diagnostics_diagnosticstests`
- L48 G01 `app_alpha_tests_test_ar09c3_diagnostics_diagnosticstests_test_actual_process_observation`
- L67 G01 `app_alpha_tests_test_ar09c3_diagnostics_diagnosticstests_test_bounded_history`
- L77 G01 `app_alpha_tests_test_ar09c3_diagnostics_diagnosticstests_test_estimates_and_redaction`
- L41 G01 `app_alpha_tests_test_ar09c3_diagnostics_diagnosticstests_test_metric_semantics`
- L59 G01 `app_alpha_tests_test_ar09c3_diagnostics_diagnosticstests_test_no_sampler_available`
- L60 G01 `app_alpha_tests_test_ar09c3_diagnostics_diagnosticstests_test_no_sampler_available_unavailable`
- L88 G01 `app_alpha_tests_test_ar09c3_diagnostics_httptests`
- L93 G01 `app_alpha_tests_test_ar09c3_diagnostics_httptests_close`
- L95 G01 `app_alpha_tests_test_ar09c3_diagnostics_httptests_request`
- L89 G01 `app_alpha_tests_test_ar09c3_diagnostics_httptests_setup`
- L102 G01 `app_alpha_tests_test_ar09c3_diagnostics_httptests_test_inspection_success_held_and_export_auth`
- L114 G01 `app_alpha_tests_test_ar09c3_diagnostics_httptests_test_refused_and_malformed_requests_observed`
- L127 G01 `app_alpha_tests_test_ar09c3_diagnostics_httptests_test_run_output_not_in_diagnostics`
- L122 G01 `app_alpha_tests_test_ar09c3_diagnostics_httptests_test_unauthorized_not_recorded`
- L29 G01 `app_alpha_tests_test_ar09c3_diagnostics_upstream`
- L31 G01 `app_alpha_tests_test_ar09c3_diagnostics_upstream_allowed`
- L32 G01 `app_alpha_tests_test_ar09c3_diagnostics_upstream_authorized`
- L37 G01 `app_alpha_tests_test_ar09c3_diagnostics_upstream_log_message`
- L33 G01 `app_alpha_tests_test_ar09c3_diagnostics_upstream_send`

## app/alpha/windows_qualification.py

- L16–17:0 `git` (FunctionDef)
- L19–20:0 `digest` (FunctionDef)
- L22–31:0 `validate_context` (FunctionDef)
- L33–119:0 `main` (FunctionDef)
- L46–47:4 `main.save` (FunctionDef)
- L49–62:4 `main.run` (FunctionDef)
- L64–85:4 `main.extract` (FunctionDef)
- L87–93:4 `main.reports` (FunctionDef)
- L109–111:8 `main.boot` (FunctionDef)
- L1 G01 `app_alpha_windows_qualification`
- L19 G01 `app_alpha_windows_qualification_digest`
- L16 G01 `app_alpha_windows_qualification_git`
- L33 G01 `app_alpha_windows_qualification_main`
- L109 G01 `app_alpha_windows_qualification_main_boot`
- L64 G01 `app_alpha_windows_qualification_main_extract`
- L87 G01 `app_alpha_windows_qualification_main_reports`
- L49 G01 `app_alpha_windows_qualification_main_run`
- L46 G01 `app_alpha_windows_qualification_main_save`
- L1 G01 `app_alpha_windows_qualification_rationale_1`
- L22 G01 `app_alpha_windows_qualification_validate_context`

## app/converter.js

- L2–2:10 `$` (arrow_function)
- L5–17:0 `selectView` (function_declaration)
- L7–12:52 `selectView.<callback@7:52>` (arrow_function)
- L13–16:51 `selectView.<callback@13:51>` (arrow_function)
- L18–23:0 `navAvailability` (function_declaration)
- L19–22:51 `navAvailability.<callback@19:51>` (arrow_function)
- L24–24:49 `<callback@24:49>` (arrow_function)
- L24–24:66 `<callback@24:49>.<callback@24:66>` (arrow_function)
- L25–25:28 `<callback@25:28>` (arrow_function)
- L37–41:0 `appendTurn` (function_declaration)
- L42–53:0 `buttons` (function_declaration)
- L43–43:46 `buttons.<callback@43:46>` (arrow_function)
- L54–71:0 `showInspection` (function_declaration)
- L59–59:49 `showInspection.<callback@59:49>` (arrow_function)
- L73–115:0 `renderResources` (function_declaration)
- L75–75:14 `renderResources.mib` (arrow_function)
- L76–76:18 `renderResources.seconds` (arrow_function)
- L80–81:17 `renderResources.read` (arrow_function)
- L117–132:0 `request` (function_declaration)
- L133–166:0 `call` (function_declaration)
- L167–182:34 `<callback@167:34>` (arrow_function)
- L179–179:15 `<callback@167:34>.<callback@179:15>` (arrow_function)
- L183–183:21 `<callback@183:21>` (arrow_function)
- L184–184:24 `<callback@184:24>` (arrow_function)
- L185–186:19 `<callback@185:19>` (arrow_function)
- L187–187:24 `<callback@187:24>` (arrow_function)
- L188–188:24 `<callback@188:24>` (arrow_function)
- L190–190:18 `<callback@190:18>` (arrow_function)
- L192–192:23 `<callback@192:23>` (arrow_function)
- L193–198:30 `<callback@193:30>` (arrow_function)
- L199–202:29 `<callback@199:29>` (arrow_function)
- L204–207:18 `<callback@204:18>` (arrow_function)
- L209–227:1 `<callback@209:1>` (arrow_function)
- L1 G01 `app_converter`
- L37 G01 `app_converter_appendturn`
- L42 G01 `app_converter_buttons`
- L133 G01 `app_converter_call`
- L18 G01 `app_converter_navavailability`
- L26 G01 `app_converter_reasonmessages`
- L73 G01 `app_converter_renderresources`
- L117 G01 `app_converter_request`
- L5 G01 `app_converter_selectview`
- L54 G01 `app_converter_showinspection`
- L36 G01 `app_converter_transcript`

## app/native-product-evidence.json


## app/native_runtime.py

- L13–50:0 `verify` (FunctionDef)
- L52–57:0 `available` (FunctionDef)
- L59–63:0 `require_exe` (FunctionDef)
- L1 G01 `app_native_runtime`
- L52 G01 `app_native_runtime_available`
- L1 G01 `app_native_runtime_rationale_1`
- L59 G01 `app_native_runtime_require_exe`
- L13 G01 `app_native_runtime_verify`

## app/second_brain.py

- L21–22:0 `key` (FunctionDef)
- L25–39:0 `external_directory` (FunctionDef)
- L42–51:0 `bounded_read` (FunctionDef)
- L54–57:0 `identity` (FunctionDef)
- L60–87:0 `Owner` (ClassDef)
- L62–67:4 `Owner.__init__` (FunctionDef)
- L69–78:4 `Owner.observe` (FunctionDef)
- L80–83:4 `Owner.check` (FunctionDef)
- L85–87:4 `Owner.ref` (FunctionDef)
- L90–94:0 `reference` (FunctionDef)
- L97–102:0 `require_current` (FunctionDef)
- L105–111:0 `profile_owner` (FunctionDef)
- L114–175:0 `OwnedArena` (ClassDef)
- L125–131:4 `OwnedArena.__init__` (FunctionDef)
- L133–137:4 `OwnedArena.state` (FunctionDef)
- L139–143:4 `OwnedArena.revoke` (FunctionDef)
- L145–154:4 `OwnedArena._preview` (FunctionDef)
- L156–165:4 `OwnedArena._mutate` (FunctionDef)
- L167–175:4 `OwnedArena.__getattr__` (FunctionDef)
- L171–173:12 `OwnedArena.__getattr__.read` (FunctionDef)
- L178–192:0 `brain_receipt` (FunctionDef)
- L195–248:0 `registry_view` (FunctionDef)
- L1 G01 `app_second_brain`
- L42 G01 `app_second_brain_bounded_read`
- L178 G01 `app_second_brain_brain_receipt`
- L25 G01 `app_second_brain_external_directory`
- L54 G01 `app_second_brain_identity`
- L21 G01 `app_second_brain_key`
- L114 G01 `app_second_brain_ownedarena`
- L167 G01 `app_second_brain_ownedarena_getattr`
- L171 G01 `app_second_brain_ownedarena_getattr_read`
- L125 G01 `app_second_brain_ownedarena_init`
- L156 G01 `app_second_brain_ownedarena_mutate`
- L145 G01 `app_second_brain_ownedarena_preview`
- L139 G01 `app_second_brain_ownedarena_revoke`
- L133 G01 `app_second_brain_ownedarena_state`
- L60 G01 `app_second_brain_owner`
- L80 G01 `app_second_brain_owner_check`
- L62 G01 `app_second_brain_owner_init`
- L69 G01 `app_second_brain_owner_observe`
- L85 G01 `app_second_brain_owner_ref`
- L105 G01 `app_second_brain_profile_owner`
- L1 G01 `app_second_brain_rationale_1`
- L115 G01 `app_second_brain_rationale_115`
- L179 G01 `app_second_brain_rationale_179`
- L196 G01 `app_second_brain_rationale_196`
- L26 G01 `app_second_brain_rationale_26`
- L61 G01 `app_second_brain_rationale_61`
- L98 G01 `app_second_brain_rationale_98`
- L90 G01 `app_second_brain_reference`
- L195 G01 `app_second_brain_registry_view`
- L97 G01 `app_second_brain_require_current`

## app/test_ar06_handoff.py

- L19–119:0 `AR06` (ClassDef)
- L20–27:4 `AR06.setUp` (FunctionDef)
- L30–38:4 `AR06.serving` (FunctionDef)
- L40–46:4 `AR06.request` (FunctionDef)
- L48–49:4 `AR06.token` (FunctionDef)
- L51–119:4 `AR06.test_actual_handoff_source_free_and_hybrid` (FunctionDef)
- L1 G01 `app_test_ar06_handoff`
- L19 G01 `app_test_ar06_handoff_ar06`
- L40 G01 `app_test_ar06_handoff_ar06_request`
- L30 G01 `app_test_ar06_handoff_ar06_serving`
- L20 G01 `app_test_ar06_handoff_ar06_setup`
- L51 G01 `app_test_ar06_handoff_ar06_test_actual_handoff_source_free_and_hybrid`
- L48 G01 `app_test_ar06_handoff_ar06_token`
- L1 G01 `app_test_ar06_handoff_rationale_1`

## app/tests/test_gguf_integration.py

- L33–187:0 `GGUFIntegration` (ClassDef)
- L34–42:4 `GGUFIntegration.setUp` (FunctionDef)
- L45–48:4 `GGUFIntegration.adapter` (FunctionDef)
- L50–54:4 `GGUFIntegration.grant` (FunctionDef)
- L56–57:4 `GGUFIntegration.payload` (FunctionDef)
- L59–61:4 `GGUFIntegration.result` (FunctionDef)
- L63–82:4 `GGUFIntegration.test_real_inspection_rights_restart_and_revocation` (FunctionDef)
- L84–115:4 `GGUFIntegration.test_bound_new_resume_recover_dispatch_no_build` (FunctionDef)
- L117–133:4 `GGUFIntegration.test_protected_paths_unknown_stage_and_unbound_source` (FunctionDef)
- L135–187:4 `GGUFIntegration.test_http_selected_source_admission` (FunctionDef)
- L141–143:8 `GGUFIntegration.test_http_selected_source_admission.drain` (FunctionDef)
- L154–161:12 `GGUFIntegration.test_http_selected_source_admission.request` (FunctionDef)
- L1 G01 `app_tests_test_gguf_integration`
- L33 G01 `app_tests_test_gguf_integration_ggufintegration`
- L45 G01 `app_tests_test_gguf_integration_ggufintegration_adapter`
- L50 G01 `app_tests_test_gguf_integration_ggufintegration_grant`
- L56 G01 `app_tests_test_gguf_integration_ggufintegration_payload`
- L59 G01 `app_tests_test_gguf_integration_ggufintegration_result`
- L34 G01 `app_tests_test_gguf_integration_ggufintegration_setup`
- L84 G01 `app_tests_test_gguf_integration_ggufintegration_test_bound_new_resume_recover_dispatch_no_build`
- L135 G01 `app_tests_test_gguf_integration_ggufintegration_test_http_selected_source_admission`
- L141 G01 `app_tests_test_gguf_integration_ggufintegration_test_http_selected_source_admission_drain`
- L154 G01 `app_tests_test_gguf_integration_ggufintegration_test_http_selected_source_admission_request`
- L117 G01 `app_tests_test_gguf_integration_ggufintegration_test_protected_paths_unknown_stage_and_unbound_source`
- L63 G01 `app_tests_test_gguf_integration_ggufintegration_test_real_inspection_rights_restart_and_revocation`
- L1 G01 `app_tests_test_gguf_integration_rationale_1`

## docs/ann/hardware_discovery.py

- L27–31:0 `read` (FunctionDef)
- L34–44:0 `command` (FunctionDef)
- L47–51:0 `parse_json` (FunctionDef)
- L54–58:0 `rows` (FunctionDef)
- L61–62:0 `positive` (FunctionDef)
- L65–66:0 `hashed` (FunctionDef)
- L69–87:0 `nvidia_metadata` (FunctionDef)
- L90–113:0 `linux_devices` (FunctionDef)
- L116–135:0 `linux_storage` (FunctionDef)
- L138–145:0 `LinuxProbe` (ClassDef)
- L139–145:4 `LinuxProbe.collect` (FunctionDef)
- L148–171:0 `windows_volume` (FunctionDef)
- L174–190:0 `windows_cpu_fallback` (FunctionDef)
- L193–239:0 `WindowsProbe` (ClassDef)
- L194–239:4 `WindowsProbe.collect` (FunctionDef)
- L196–198:8 `WindowsProbe.collect.ps` (FunctionDef)
- L242–266:0 `MacProbe` (ClassDef)
- L243–266:4 `MacProbe.collect` (FunctionDef)
- L244–246:8 `MacProbe.collect.sysctl` (FunctionDef)
- L272–329:0 `discover` (FunctionDef)
- L332–352:0 `preflight` (FunctionDef)
- L355–376:0 `main` (FunctionDef)
- L1 G01 `docs_ann_hardware_discovery`
- L34 G01 `docs_ann_hardware_discovery_command`
- L272 G01 `docs_ann_hardware_discovery_discover`
- L65 G01 `docs_ann_hardware_discovery_hashed`
- L90 G01 `docs_ann_hardware_discovery_linux_devices`
- L116 G01 `docs_ann_hardware_discovery_linux_storage`
- L138 G01 `docs_ann_hardware_discovery_linuxprobe`
- L139 G01 `docs_ann_hardware_discovery_linuxprobe_collect`
- L242 G01 `docs_ann_hardware_discovery_macprobe`
- L243 G01 `docs_ann_hardware_discovery_macprobe_collect`
- L244 G01 `docs_ann_hardware_discovery_macprobe_collect_sysctl`
- L355 G01 `docs_ann_hardware_discovery_main`
- L69 G01 `docs_ann_hardware_discovery_nvidia_metadata`
- L47 G01 `docs_ann_hardware_discovery_parse_json`
- L61 G01 `docs_ann_hardware_discovery_positive`
- L332 G01 `docs_ann_hardware_discovery_preflight`
- L1 G01 `docs_ann_hardware_discovery_rationale_1`
- L117 G01 `docs_ann_hardware_discovery_rationale_117`
- L149 G01 `docs_ann_hardware_discovery_rationale_149`
- L175 G01 `docs_ann_hardware_discovery_rationale_175`
- L273 G01 `docs_ann_hardware_discovery_rationale_273`
- L35 G01 `docs_ann_hardware_discovery_rationale_35`
- L91 G01 `docs_ann_hardware_discovery_rationale_91`
- L27 G01 `docs_ann_hardware_discovery_read`
- L54 G01 `docs_ann_hardware_discovery_rows`
- L174 G01 `docs_ann_hardware_discovery_windows_cpu_fallback`
- L148 G01 `docs_ann_hardware_discovery_windows_volume`
- L193 G01 `docs_ann_hardware_discovery_windowsprobe`
- L194 G01 `docs_ann_hardware_discovery_windowsprobe_collect`
- L196 G01 `docs_ann_hardware_discovery_windowsprobe_collect_ps`

## docs/ann/local_registration.py

- L19–21:0 `_path` (FunctionDef)
- L24–30:0 `_host` (FunctionDef)
- L33–146:0 `register` (FunctionDef)
- L149–177:0 `main` (FunctionDef)
- L1 G01 `docs_ann_local_registration`
- L24 G01 `docs_ann_local_registration_host`
- L149 G01 `docs_ann_local_registration_main`
- L19 G01 `docs_ann_local_registration_path`
- L1 G01 `docs_ann_local_registration_rationale_1`
- L35 G01 `docs_ann_local_registration_rationale_35`
- L33 G01 `docs_ann_local_registration_register`

## docs/ann/product_controller.py

- L26–27:0 `hold` (FunctionDef)
- L30–39:0 `local_path` (FunctionDef)
- L42–60:0 `choose` (FunctionDef)
- L63–502:0 `Controller` (ClassDef)
- L66–86:4 `Controller._release_session` (FunctionDef)
- L88–91:4 `Controller._expire` (FunctionDef)
- L93–109:4 `Controller._persistent_turn` (FunctionDef)
- L112–135:4 `Controller.__init__` (FunctionDef)
- L137–138:4 `Controller.busy` (FunctionDef)
- L140–148:4 `Controller._task_view` (FunctionDef)
- L150–162:4 `Controller.status` (FunctionDef)
- L164–179:4 `Controller.configuration` (FunctionDef)
- L181–227:4 `Controller.configure` (FunctionDef)
- L229–238:4 `Controller.hardware` (FunctionDef)
- L240–254:4 `Controller.inspect_model` (FunctionDef)
- L256–266:4 `Controller.provider` (FunctionDef)
- L268–288:4 `Controller.diagnose` (FunctionDef)
- L290–352:4 `Controller.generate` (FunctionDef)
- L354–439:4 `Controller._execute` (FunctionDef)
- L356–374:8 `Controller._execute.monitor` (FunctionDef)
- L378–383:12 `Controller._execute.emit` (FunctionDef)
- L384–389:12 `Controller._execute.phase` (FunctionDef)
- L390–397:12 `Controller._execute.activity` (FunctionDef)
- L442–461:4 `Controller._observe` (FunctionDef)
- L463–466:4 `Controller.snapshot` (FunctionDef)
- L468–471:4 `Controller.stop_task` (FunctionDef)
- L473–481:4 `Controller.stop` (FunctionDef)
- L483–491:4 `Controller.close` (FunctionDef)
- L493–502:4 `Controller.wait` (FunctionDef)
- L1 G01 `docs_ann_product_controller`
- L42 G01 `docs_ann_product_controller_choose`
- L63 G01 `docs_ann_product_controller_controller`
- L137 G01 `docs_ann_product_controller_controller_busy`
- L483 G01 `docs_ann_product_controller_controller_close`
- L164 G01 `docs_ann_product_controller_controller_configuration`
- L181 G01 `docs_ann_product_controller_controller_configure`
- L268 G01 `docs_ann_product_controller_controller_diagnose`
- L354 G01 `docs_ann_product_controller_controller_execute`
- L390 G01 `docs_ann_product_controller_controller_execute_activity`
- L378 G01 `docs_ann_product_controller_controller_execute_emit`
- L356 G01 `docs_ann_product_controller_controller_execute_monitor`
- L384 G01 `docs_ann_product_controller_controller_execute_phase`
- L88 G01 `docs_ann_product_controller_controller_expire`
- L290 G01 `docs_ann_product_controller_controller_generate`
- L229 G01 `docs_ann_product_controller_controller_hardware`
- L112 G01 `docs_ann_product_controller_controller_init`
- L240 G01 `docs_ann_product_controller_controller_inspect_model`
- L442 G01 `docs_ann_product_controller_controller_observe`
- L93 G01 `docs_ann_product_controller_controller_persistent_turn`
- L256 G01 `docs_ann_product_controller_controller_provider`
- L66 G01 `docs_ann_product_controller_controller_release_session`
- L463 G01 `docs_ann_product_controller_controller_snapshot`
- L150 G01 `docs_ann_product_controller_controller_status`
- L473 G01 `docs_ann_product_controller_controller_stop`
- L468 G01 `docs_ann_product_controller_controller_stop_task`
- L140 G01 `docs_ann_product_controller_controller_task_view`
- L493 G01 `docs_ann_product_controller_controller_wait`
- L26 G01 `docs_ann_product_controller_hold`
- L30 G01 `docs_ann_product_controller_local_path`
- L1 G01 `docs_ann_product_controller_rationale_1`
- L67 G01 `docs_ann_product_controller_rationale_67`

## docs/ann/product_observations.py

- L16–50:0 `baseline` (FunctionDef)
- L1 G01 `docs_ann_product_observations`
- L16 G01 `docs_ann_product_observations_baseline`
- L1 G01 `docs_ann_product_observations_rationale_1`

## docs/ann/product_runtime.py

- L12–13:0 `bundled_archive` (FunctionDef)
- L15–21:0 `verify_archive` (FunctionDef)
- L23–41:0 `stage_engine` (FunctionDef)
- L43–48:0 `runtime_status` (FunctionDef)
- L51–70:0 `assemble_custody` (FunctionDef)
- L75–88:0 `stage_vulkan` (FunctionDef)
- L1 G01 `docs_ann_product_runtime`
- L51 G01 `docs_ann_product_runtime_assemble_custody`
- L12 G01 `docs_ann_product_runtime_bundled_archive`
- L1 G01 `docs_ann_product_runtime_rationale_1`
- L24 G01 `docs_ann_product_runtime_rationale_24`
- L52 G01 `docs_ann_product_runtime_rationale_52`
- L43 G01 `docs_ann_product_runtime_runtime_status`
- L23 G01 `docs_ann_product_runtime_stage_engine`
- L75 G01 `docs_ann_product_runtime_stage_vulkan`
- L15 G01 `docs_ann_product_runtime_verify_archive`

## docs/ann/test_local_registration.py

- L15–141:0 `RegistrationTests` (ClassDef)
- L16–32:4 `RegistrationTests.setUp` (FunctionDef)
- L34–37:4 `RegistrationTests.call` (FunctionDef)
- L39–51:4 `RegistrationTests.test_explicit_modes_no_fallback_no_admission` (FunctionDef)
- L53–58:4 `RegistrationTests.test_invalid_requests` (FunctionDef)
- L60–65:4 `RegistrationTests.test_unknown_selected_architecture_does_not_fallback` (FunctionDef)
- L67–72:4 `RegistrationTests.test_expected_digest_mismatch_and_absent_file` (FunctionDef)
- L74–78:4 `RegistrationTests.test_runtime_mismatch` (FunctionDef)
- L80–96:4 `RegistrationTests.test_same_file_reused_and_no_registry_writes` (FunctionDef)
- L84–86:8 `RegistrationTests.test_same_file_reused_and_no_registry_writes.enter` (FunctionDef)
- L98–113:4 `RegistrationTests.test_policy_scope_stable_and_changes_with_exact_identity` (FunctionDef)
- L99–100:8 `RegistrationTests.test_policy_scope_stable_and_changes_with_exact_identity.scope` (FunctionDef)
- L115–121:4 `RegistrationTests.test_unknown_hardware_and_hdd_store` (FunctionDef)
- L123–132:4 `RegistrationTests.test_source_change_after_hash_detected` (FunctionDef)
- L124–127:8 `RegistrationTests.test_source_change_after_hash_detected.discover` (FunctionDef)
- L134–141:4 `RegistrationTests.test_policy_volume_mismatch` (FunctionDef)
- L137–138:8 `RegistrationTests.test_policy_volume_mismatch.discover` (FunctionDef)
- L1 G01 `docs_ann_test_local_registration`
- L1 G01 `docs_ann_test_local_registration_rationale_1`
- L15 G01 `docs_ann_test_local_registration_registrationtests`
- L34 G01 `docs_ann_test_local_registration_registrationtests_call`
- L16 G01 `docs_ann_test_local_registration_registrationtests_setup`
- L67 G01 `docs_ann_test_local_registration_registrationtests_test_expected_digest_mismatch_and_absent_file`
- L39 G01 `docs_ann_test_local_registration_registrationtests_test_explicit_modes_no_fallback_no_admission`
- L53 G01 `docs_ann_test_local_registration_registrationtests_test_invalid_requests`
- L98 G01 `docs_ann_test_local_registration_registrationtests_test_policy_scope_stable_and_changes_with_exact_identity`
- L99 G01 `docs_ann_test_local_registration_registrationtests_test_policy_scope_stable_and_changes_with_exact_identity_scope`
- L134 G01 `docs_ann_test_local_registration_registrationtests_test_policy_volume_mismatch`
- L137 G01 `docs_ann_test_local_registration_registrationtests_test_policy_volume_mismatch_discover`
- L74 G01 `docs_ann_test_local_registration_registrationtests_test_runtime_mismatch`
- L80 G01 `docs_ann_test_local_registration_registrationtests_test_same_file_reused_and_no_registry_writes`
- L84 G01 `docs_ann_test_local_registration_registrationtests_test_same_file_reused_and_no_registry_writes_enter`
- L123 G01 `docs_ann_test_local_registration_registrationtests_test_source_change_after_hash_detected`
- L124 G01 `docs_ann_test_local_registration_registrationtests_test_source_change_after_hash_detected_discover`
- L115 G01 `docs_ann_test_local_registration_registrationtests_test_unknown_hardware_and_hdd_store`
- L60 G01 `docs_ann_test_local_registration_registrationtests_test_unknown_selected_architecture_does_not_fallback`

## docs/ann/test_policy_memory.py

- L16–249:0 `PolicyTests` (ClassDef)
- L17–30:4 `PolicyTests.setUp` (FunctionDef)
- L32–37:4 `PolicyTests.plan` (FunctionDef)
- L39–43:4 `PolicyTests.receipt` (FunctionDef)
- L45–46:4 `PolicyTests.observe` (FunctionDef)
- L48–49:4 `PolicyTests.lookup` (FunctionDef)
- L51–63:4 `PolicyTests.test_empty_cold_warm_restart` (FunctionDef)
- L65–71:4 `PolicyTests.test_zero_cache` (FunctionDef)
- L73–85:4 `PolicyTests.test_recommend_requires_two_per_candidate` (FunctionDef)
- L87–102:4 `PolicyTests.test_identity_change_misses` (FunctionDef)
- L104–110:4 `PolicyTests.test_origin_isolated` (FunctionDef)
- L112–114:4 `PolicyTests.test_no_cross_scope_ranking` (FunctionDef)
- L116–125:4 `PolicyTests.test_incremental_invalidation` (FunctionDef)
- L127–135:4 `PolicyTests.test_duplicate_event_and_bounded_window` (FunctionDef)
- L137–145:4 `PolicyTests.test_eviction_count_and_disk_bound` (FunctionDef)
- L147–155:4 `PolicyTests.test_byte_budget_eviction` (FunctionDef)
- L157–171:4 `PolicyTests.test_atomic_interruption_restart` (FunctionDef)
- L173–178:4 `PolicyTests.test_first_write_interrupted` (FunctionDef)
- L180–194:4 `PolicyTests.test_corruption_fail_closed` (FunctionDef)
- L196–199:4 `PolicyTests.test_oversized_store` (FunctionDef)
- L201–210:4 `PolicyTests.test_lock_contention_and_multi_instance_freshness` (FunctionDef)
- L212–219:4 `PolicyTests.test_refuse_noncompletion_or_wrong_binding` (FunctionDef)
- L221–230:4 `PolicyTests.test_privacy_and_canonical_snapshot` (FunctionDef)
- L232–238:4 `PolicyTests.test_resource_holds` (FunctionDef)
- L240–249:4 `PolicyTests.test_symlink_stage_refused` (FunctionDef)
- L1 G01 `docs_ann_test_policy_memory`
- L16 G01 `docs_ann_test_policy_memory_policytests`
- L48 G01 `docs_ann_test_policy_memory_policytests_lookup`
- L45 G01 `docs_ann_test_policy_memory_policytests_observe`
- L32 G01 `docs_ann_test_policy_memory_policytests_plan`
- L39 G01 `docs_ann_test_policy_memory_policytests_receipt`
- L17 G01 `docs_ann_test_policy_memory_policytests_setup`
- L157 G01 `docs_ann_test_policy_memory_policytests_test_atomic_interruption_restart`
- L147 G01 `docs_ann_test_policy_memory_policytests_test_byte_budget_eviction`
- L180 G01 `docs_ann_test_policy_memory_policytests_test_corruption_fail_closed`
- L127 G01 `docs_ann_test_policy_memory_policytests_test_duplicate_event_and_bounded_window`
- L51 G01 `docs_ann_test_policy_memory_policytests_test_empty_cold_warm_restart`
- L137 G01 `docs_ann_test_policy_memory_policytests_test_eviction_count_and_disk_bound`
- L173 G01 `docs_ann_test_policy_memory_policytests_test_first_write_interrupted`
- L87 G01 `docs_ann_test_policy_memory_policytests_test_identity_change_misses`
- L116 G01 `docs_ann_test_policy_memory_policytests_test_incremental_invalidation`
- L201 G01 `docs_ann_test_policy_memory_policytests_test_lock_contention_and_multi_instance_freshness`
- L112 G01 `docs_ann_test_policy_memory_policytests_test_no_cross_scope_ranking`
- L104 G01 `docs_ann_test_policy_memory_policytests_test_origin_isolated`
- L196 G01 `docs_ann_test_policy_memory_policytests_test_oversized_store`
- L221 G01 `docs_ann_test_policy_memory_policytests_test_privacy_and_canonical_snapshot`
- L73 G01 `docs_ann_test_policy_memory_policytests_test_recommend_requires_two_per_candidate`
- L212 G01 `docs_ann_test_policy_memory_policytests_test_refuse_noncompletion_or_wrong_binding`
- L232 G01 `docs_ann_test_policy_memory_policytests_test_resource_holds`
- L240 G01 `docs_ann_test_policy_memory_policytests_test_symlink_stage_refused`
- L65 G01 `docs_ann_test_policy_memory_policytests_test_zero_cache`
- L1 G01 `docs_ann_test_policy_memory_rationale_1`

## docs/ann/test_product.py

- L18–125:0 `ProductTests` (ClassDef)
- L19–27:4 `ProductTests.setUp` (FunctionDef)
- L29–33:4 `ProductTests.test_request_bound` (FunctionDef)
- L35–40:4 `ProductTests.test_missing_role_no_fallback` (FunctionDef)
- L42–48:4 `ProductTests.test_selection` (FunctionDef)
- L50–62:4 `ProductTests.test_actual_controller_one_worker_and_stop` (FunctionDef)
- L53–55:8 `ProductTests.test_actual_controller_one_worker_and_stop.execute` (FunctionDef)
- L64–70:4 `ProductTests.test_unknown_release_quarantine` (FunctionDef)
- L72–83:4 `ProductTests.test_general_prompt_and_role_via_existing_pilot` (FunctionDef)
- L85–90:4 `ProductTests.test_cancel_before_load` (FunctionDef)
- L92–97:4 `ProductTests.test_partial_governor` (FunctionDef)
- L99–125:4 `ProductTests.test_http_actual_loopback_auth_assets_and_shutdown` (FunctionDef)
- L106–115:8 `ProductTests.test_http_actual_loopback_auth_assets_and_shutdown.request` (FunctionDef)
- L1 G01 `docs_ann_test_product`
- L18 G01 `docs_ann_test_product_producttests`
- L19 G01 `docs_ann_test_product_producttests_setup`
- L50 G01 `docs_ann_test_product_producttests_test_actual_controller_one_worker_and_stop`
- L53 G01 `docs_ann_test_product_producttests_test_actual_controller_one_worker_and_stop_execute`
- L85 G01 `docs_ann_test_product_producttests_test_cancel_before_load`
- L72 G01 `docs_ann_test_product_producttests_test_general_prompt_and_role_via_existing_pilot`
- L99 G01 `docs_ann_test_product_producttests_test_http_actual_loopback_auth_assets_and_shutdown`
- L106 G01 `docs_ann_test_product_producttests_test_http_actual_loopback_auth_assets_and_shutdown_request`
- L35 G01 `docs_ann_test_product_producttests_test_missing_role_no_fallback`
- L92 G01 `docs_ann_test_product_producttests_test_partial_governor`
- L29 G01 `docs_ann_test_product_producttests_test_request_bound`
- L42 G01 `docs_ann_test_product_producttests_test_selection`
- L64 G01 `docs_ann_test_product_producttests_test_unknown_release_quarantine`
- L1 G01 `docs_ann_test_product_rationale_1`

## docs/nexus-x10/archaeology.js

- L1–13:0 `run` (function_declaration)
- L2–2:10 `run.fit` (arrow_function)
- L2–2:120 `run.fit.<callback@2:120>` (arrow_function)
- L3–3:14 `run.predict` (arrow_function)
- L4–4:12 `run.learn` (arrow_function)
- L4–4:61 `run.learn.<callback@4:61>` (arrow_function)
- L5–5:35 `run.<callback@5:35>` (arrow_function)
- L5–5:99 `run.<callback@5:99>` (arrow_function)
- L6–6:16 `run.attack` (function_declaration)
- L8–8:22 `run.<callback@8:22>` (arrow_function)
- L9–9:33 `run.<callback@9:33>` (arrow_function)
- L11–11:37 `run.<callback@11:37>` (arrow_function)
- L1 G01 `docs_nexus_x10_archaeology`
- L1 G01 `docs_nexus_x10_archaeology_run`
- L6 G01 `docs_nexus_x10_archaeology_run_attack`

## docs/nexus-x10/bloodstream_fixture.js

- L1–6:0 `run` (function_declaration)
- L1–1:30 `run.attack` (function_declaration)
- L2–2:32 `run.get` (arrow_function)
- L3–3:11 `run.<callback@3:11>` (arrow_function)
- L3–3:58 `run.<callback@3:58>` (arrow_function)
- L3–3:79 `run.<callback@3:79>` (arrow_function)
- L4–4:10 `run.key` (arrow_function)
- L4–4:95 `run.<callback@4:95>` (arrow_function)
- L4–4:155 `run.<callback@4:155>` (arrow_function)
- L4–4:190 `run.<callback@4:190>` (arrow_function)
- L1 G01 `docs_nexus_x10_bloodstream_fixture`
- L1 G01 `docs_nexus_x10_bloodstream_fixture_run`
- L1 G01 `docs_nexus_x10_bloodstream_fixture_run_attack`

## docs/nexus-x10/constitution.js

- L1–5:0 `run` (function_declaration)
- L3–3:0 `run.verify` (function_declaration)
- L1 G01 `docs_nexus_x10_constitution`
- L1 G01 `docs_nexus_x10_constitution_run`
- L3 G01 `docs_nexus_x10_constitution_run_verify`

## docs/nexus-x10/genesis/exact_representation_probe.py

- L36–37:0 `Hold` (ClassDef)
- L39–41:0 `need` (FunctionDef)
- L43–44:0 `sha` (FunctionDef)
- L46–49:0 `valid` (FunctionDef)
- L51–54:0 `identity` (FunctionDef)
- L56–58:0 `records` (FunctionDef)
- L60–61:0 `machine` (FunctionDef)
- L63–66:0 `restore_machine` (FunctionDef)
- L68–73:0 `import_codec` (FunctionDef)
- L75–78:0 `import_lift` (FunctionDef)
- L80–115:0 `fixture` (FunctionDef)
- L117–159:0 `candidate` (FunctionDef)
- L161–205:0 `decode_payload` (FunctionDef)
- L207–217:0 `prepare` (FunctionDef)
- L219–230:0 `decode_bound` (FunctionDef)
- L232–236:0 `bounded_read` (FunctionDef)
- L238–241:0 `exclusive` (FunctionDef)
- L243–267:0 `counters` (FunctionDef)
- L246–248:8 `counters.IO` (ClassDef)
- L249–252:8 `counters.Mem` (ClassDef)
- L269–270:0 `io_delta` (FunctionDef)
- L272–285:0 `allocated` (FunctionDef)
- L277–279:4 `allocated.Info` (ClassDef)
- L287–293:0 `sample` (FunctionDef)
- L295–297:0 `dep_bytes` (FunctionDef)
- L299–336:0 `worker` (FunctionDef)
- L338–369:0 `main` (FunctionDef)
- L1 G01 `docs_nexus_x10_genesis_exact_representation_probe`
- L272 G01 `docs_nexus_x10_genesis_exact_representation_probe_allocated`
- L232 G01 `docs_nexus_x10_genesis_exact_representation_probe_bounded_read`
- L117 G01 `docs_nexus_x10_genesis_exact_representation_probe_candidate`
- L243 G01 `docs_nexus_x10_genesis_exact_representation_probe_counters`
- L219 G01 `docs_nexus_x10_genesis_exact_representation_probe_decode_bound`
- L161 G01 `docs_nexus_x10_genesis_exact_representation_probe_decode_payload`
- L295 G01 `docs_nexus_x10_genesis_exact_representation_probe_dep_bytes`
- L238 G01 `docs_nexus_x10_genesis_exact_representation_probe_exclusive`
- L80 G01 `docs_nexus_x10_genesis_exact_representation_probe_fixture`
- L36 G01 `docs_nexus_x10_genesis_exact_representation_probe_hold`
- L51 G01 `docs_nexus_x10_genesis_exact_representation_probe_identity`
- L68 G01 `docs_nexus_x10_genesis_exact_representation_probe_import_codec`
- L75 G01 `docs_nexus_x10_genesis_exact_representation_probe_import_lift`
- L269 G01 `docs_nexus_x10_genesis_exact_representation_probe_io_delta`
- L60 G01 `docs_nexus_x10_genesis_exact_representation_probe_machine`
- L338 G01 `docs_nexus_x10_genesis_exact_representation_probe_main`
- L39 G01 `docs_nexus_x10_genesis_exact_representation_probe_need`
- L207 G01 `docs_nexus_x10_genesis_exact_representation_probe_prepare`
- L1 G01 `docs_nexus_x10_genesis_exact_representation_probe_rationale_1`
- L56 G01 `docs_nexus_x10_genesis_exact_representation_probe_records`
- L63 G01 `docs_nexus_x10_genesis_exact_representation_probe_restore_machine`
- L287 G01 `docs_nexus_x10_genesis_exact_representation_probe_sample`
- L43 G01 `docs_nexus_x10_genesis_exact_representation_probe_sha`
- L46 G01 `docs_nexus_x10_genesis_exact_representation_probe_valid`
- L299 G01 `docs_nexus_x10_genesis_exact_representation_probe_worker`

## docs/nexus-x10/genesis/test_atlas_diagnostic.py

- L5–32:0 `PredicateTests` (ClassDef)
- L6–9:4 `PredicateTests.host` (FunctionDef)
- L11–16:4 `PredicateTests.test_equal_host` (FunctionDef)
- L18–22:4 `PredicateTests.test_missing_and_mismatch` (FunctionDef)
- L24–27:4 `PredicateTests.test_job_exact` (FunctionDef)
- L29–32:4 `PredicateTests.test_job_rejects_each_condition` (FunctionDef)
- L1 G01 `docs_nexus_x10_genesis_test_atlas_diagnostic`
- L5 G01 `docs_nexus_x10_genesis_test_atlas_diagnostic_predicatetests`
- L6 G01 `docs_nexus_x10_genesis_test_atlas_diagnostic_predicatetests_host`
- L11 G01 `docs_nexus_x10_genesis_test_atlas_diagnostic_predicatetests_test_equal_host`
- L24 G01 `docs_nexus_x10_genesis_test_atlas_diagnostic_predicatetests_test_job_exact`
- L29 G01 `docs_nexus_x10_genesis_test_atlas_diagnostic_predicatetests_test_job_rejects_each_condition`
- L18 G01 `docs_nexus_x10_genesis_test_atlas_diagnostic_predicatetests_test_missing_and_mismatch`

## docs/nexus-x10/genesis/test_bounded_registry.py

- L15–16:0 `h` (FunctionDef)
- L22–27:0 `definition` (FunctionDef)
- L29–38:0 `request` (FunctionDef)
- L40–43:0 `publish` (FunctionDef)
- L45–51:0 `offline_edit` (FunctionDef)
- L53–59:0 `CrashRegistry` (ClassDef)
- L55–59:4 `CrashRegistry._budget` (FunctionDef)
- L61–68:0 `FailRegistry` (ClassDef)
- L63–68:4 `FailRegistry._budget` (FunctionDef)
- L70–95:0 `Base` (ClassDef)
- L71–78:4 `Base.setUp` (FunctionDef)
- L80–81:4 `Base.close` (FunctionDef)
- L83–86:4 `Base.reopen` (FunctionDef)
- L88–91:4 `Base.source` (FunctionDef)
- L93–95:4 `Base.miss` (FunctionDef)
- L97–210:0 `Positive` (ClassDef)
- L98–106:4 `Positive.test_exact_atomic_publish_read_and_reopen` (FunctionDef)
- L108–116:4 `Positive.test_two_independent_definitions_and_sources` (FunctionDef)
- L118–130:4 `Positive.test_transitive_diamond_deduplicated_invalidation` (FunctionDef)
- L132–136:4 `Positive.test_source_same_observation_no_spurious_revision` (FunctionDef)
- L138–149:4 `Positive.test_absence_range_retired_on_new_value` (FunctionDef)
- L151–157:4 `Positive.test_range_change_only_invalidates_its_dependents` (FunctionDef)
- L159–166:4 `Positive.test_republish_invalidates_old_children` (FunctionDef)
- L168–176:4 `Positive.test_cell_revocation_and_explicit_republication` (FunctionDef)
- L178–188:4 `Positive.test_definition_revocation_cross_definition_descendants` (FunctionDef)
- L190–198:4 `Positive.test_source_retire_and_aba` (FunctionDef)
- L200–210:4 `Positive.test_snapshot_aba_retires_cells_and_authority_facts` (FunctionDef)
- L212–286:0 `Negative` (ClassDef)
- L213–217:4 `Negative.test_wrong_owner_and_snapshot_rejected` (FunctionDef)
- L219–224:4 `Negative.test_foreign_reopen_rejected_without_data_change` (FunctionDef)
- L226–230:4 `Negative.test_reopen_different_caps_or_reset_refused` (FunctionDef)
- L232–237:4 `Negative.test_missing_and_stale_dependency` (FunctionDef)
- L239–243:4 `Negative.test_unknown_definition_and_nonpure_forbidden` (FunctionDef)
- L245–253:4 `Negative.test_hold_and_forged_result_refused` (FunctionDef)
- L255–262:4 `Negative.test_identity_collision_and_invalid_keys` (FunctionDef)
- L264–272:4 `Negative.test_direct_and_indirect_cycles_preserve_prior_state` (FunctionDef)
- L274–276:4 `Negative.test_closed_registry_refuses` (FunctionDef)
- L278–281:4 `Negative.test_detached_result` (FunctionDef)
- L283–286:4 `Negative.test_record_shape_rejection` (FunctionDef)
- L288–383:0 `Adversarial` (ClassDef)
- L289–294:4 `Adversarial.test_lock_same_process_and_subprocess` (FunctionDef)
- L296–306:4 `Adversarial.test_foreign_file_wal_shm_and_oversized_journal` (FunctionDef)
- L308–316:4 `Adversarial.test_hardlink_custody_refused_if_supported` (FunctionDef)
- L318–324:4 `Adversarial.test_live_foreign_file_fail_closed` (FunctionDef)
- L326–331:4 `Adversarial.test_tampered_receipt_detected_before_open_success` (FunctionDef)
- L333–338:4 `Adversarial.test_missing_edge_detected` (FunctionDef)
- L340–347:4 `Adversarial.test_revision_and_schema_corruption_detected` (FunctionDef)
- L349–367:4 `Adversarial.test_rollback_after_mutation_before_commit` (FunctionDef)
- L369–383:4 `Adversarial.test_abrupt_exit_before_commit_and_after_commit` (FunctionDef)
- L385–453:0 `Bounds` (ClassDef)
- L386–398:4 `Bounds.test_record_cap_rolls_back_whole_publish` (FunctionDef)
- L400–412:4 `Bounds.test_logical_bytes_cap_no_partial_records` (FunctionDef)
- L414–432:4 `Bounds.test_actual_sqlite_page_limit_and_no_disk_temp_wal` (FunctionDef)
- L434–437:4 `Bounds.test_caps_type_and_ranges` (FunctionDef)
- L439–453:4 `Bounds.test_traversal_bound_chain_and_fanout` (FunctionDef)
- L1 G01 `docs_nexus_x10_genesis_test_bounded_registry`
- L288 G01 `docs_nexus_x10_genesis_test_bounded_registry_adversarial`
- L369 G01 `docs_nexus_x10_genesis_test_bounded_registry_adversarial_test_abrupt_exit_before_commit_and_after_commit`
- L296 G01 `docs_nexus_x10_genesis_test_bounded_registry_adversarial_test_foreign_file_wal_shm_and_oversized_journal`
- L308 G01 `docs_nexus_x10_genesis_test_bounded_registry_adversarial_test_hardlink_custody_refused_if_supported`
- L318 G01 `docs_nexus_x10_genesis_test_bounded_registry_adversarial_test_live_foreign_file_fail_closed`
- L289 G01 `docs_nexus_x10_genesis_test_bounded_registry_adversarial_test_lock_same_process_and_subprocess`
- L333 G01 `docs_nexus_x10_genesis_test_bounded_registry_adversarial_test_missing_edge_detected`
- L340 G01 `docs_nexus_x10_genesis_test_bounded_registry_adversarial_test_revision_and_schema_corruption_detected`
- L349 G01 `docs_nexus_x10_genesis_test_bounded_registry_adversarial_test_rollback_after_mutation_before_commit`
- L326 G01 `docs_nexus_x10_genesis_test_bounded_registry_adversarial_test_tampered_receipt_detected_before_open_success`
- L70 G01 `docs_nexus_x10_genesis_test_bounded_registry_base`
- L80 G01 `docs_nexus_x10_genesis_test_bounded_registry_base_close`
- L93 G01 `docs_nexus_x10_genesis_test_bounded_registry_base_miss`
- L83 G01 `docs_nexus_x10_genesis_test_bounded_registry_base_reopen`
- L71 G01 `docs_nexus_x10_genesis_test_bounded_registry_base_setup`
- L88 G01 `docs_nexus_x10_genesis_test_bounded_registry_base_source`
- L385 G01 `docs_nexus_x10_genesis_test_bounded_registry_bounds`
- L414 G01 `docs_nexus_x10_genesis_test_bounded_registry_bounds_test_actual_sqlite_page_limit_and_no_disk_temp_wal`
- L434 G01 `docs_nexus_x10_genesis_test_bounded_registry_bounds_test_caps_type_and_ranges`
- L400 G01 `docs_nexus_x10_genesis_test_bounded_registry_bounds_test_logical_bytes_cap_no_partial_records`
- L386 G01 `docs_nexus_x10_genesis_test_bounded_registry_bounds_test_record_cap_rolls_back_whole_publish`
- L439 G01 `docs_nexus_x10_genesis_test_bounded_registry_bounds_test_traversal_bound_chain_and_fanout`
- L53 G01 `docs_nexus_x10_genesis_test_bounded_registry_crashregistry`
- L55 G01 `docs_nexus_x10_genesis_test_bounded_registry_crashregistry_budget`
- L22 G01 `docs_nexus_x10_genesis_test_bounded_registry_definition`
- L61 G01 `docs_nexus_x10_genesis_test_bounded_registry_failregistry`
- L63 G01 `docs_nexus_x10_genesis_test_bounded_registry_failregistry_budget`
- L15 G01 `docs_nexus_x10_genesis_test_bounded_registry_h`
- L212 G01 `docs_nexus_x10_genesis_test_bounded_registry_negative`
- L274 G01 `docs_nexus_x10_genesis_test_bounded_registry_negative_test_closed_registry_refuses`
- L278 G01 `docs_nexus_x10_genesis_test_bounded_registry_negative_test_detached_result`
- L264 G01 `docs_nexus_x10_genesis_test_bounded_registry_negative_test_direct_and_indirect_cycles_preserve_prior_state`
- L219 G01 `docs_nexus_x10_genesis_test_bounded_registry_negative_test_foreign_reopen_rejected_without_data_change`
- L245 G01 `docs_nexus_x10_genesis_test_bounded_registry_negative_test_hold_and_forged_result_refused`
- L255 G01 `docs_nexus_x10_genesis_test_bounded_registry_negative_test_identity_collision_and_invalid_keys`
- L232 G01 `docs_nexus_x10_genesis_test_bounded_registry_negative_test_missing_and_stale_dependency`
- L283 G01 `docs_nexus_x10_genesis_test_bounded_registry_negative_test_record_shape_rejection`
- L226 G01 `docs_nexus_x10_genesis_test_bounded_registry_negative_test_reopen_different_caps_or_reset_refused`
- L239 G01 `docs_nexus_x10_genesis_test_bounded_registry_negative_test_unknown_definition_and_nonpure_forbidden`
- L213 G01 `docs_nexus_x10_genesis_test_bounded_registry_negative_test_wrong_owner_and_snapshot_rejected`
- L45 G01 `docs_nexus_x10_genesis_test_bounded_registry_offline_edit`
- L97 G01 `docs_nexus_x10_genesis_test_bounded_registry_positive`
- L138 G01 `docs_nexus_x10_genesis_test_bounded_registry_positive_test_absence_range_retired_on_new_value`
- L168 G01 `docs_nexus_x10_genesis_test_bounded_registry_positive_test_cell_revocation_and_explicit_republication`
- L178 G01 `docs_nexus_x10_genesis_test_bounded_registry_positive_test_definition_revocation_cross_definition_descendants`
- L98 G01 `docs_nexus_x10_genesis_test_bounded_registry_positive_test_exact_atomic_publish_read_and_reopen`
- L151 G01 `docs_nexus_x10_genesis_test_bounded_registry_positive_test_range_change_only_invalidates_its_dependents`
- L159 G01 `docs_nexus_x10_genesis_test_bounded_registry_positive_test_republish_invalidates_old_children`
- L200 G01 `docs_nexus_x10_genesis_test_bounded_registry_positive_test_snapshot_aba_retires_cells_and_authority_facts`
- L190 G01 `docs_nexus_x10_genesis_test_bounded_registry_positive_test_source_retire_and_aba`
- L132 G01 `docs_nexus_x10_genesis_test_bounded_registry_positive_test_source_same_observation_no_spurious_revision`
- L118 G01 `docs_nexus_x10_genesis_test_bounded_registry_positive_test_transitive_diamond_deduplicated_invalidation`
- L108 G01 `docs_nexus_x10_genesis_test_bounded_registry_positive_test_two_independent_definitions_and_sources`
- L40 G01 `docs_nexus_x10_genesis_test_bounded_registry_publish`
- L1 G01 `docs_nexus_x10_genesis_test_bounded_registry_rationale_1`
- L29 G01 `docs_nexus_x10_genesis_test_bounded_registry_request`

## docs/nexus-x10/hologram.js

- L1–12:0 `run` (function_declaration)
- L2–2:19 `run.rule` (arrow_function)
- L2–2:54 `run.<callback@2:54>` (arrow_function)
- L3–3:13 `run.encode` (arrow_function)
- L3–3:47 `run.encode.<callback@3:47>` (arrow_function)
- L4–4:10 `run.get` (arrow_function)
- L5–5:30 `run.attack` (function_declaration)
- L7–7:34 `run.<callback@7:34>` (arrow_function)
- L1 G01 `docs_nexus_x10_hologram`
- L1 G01 `docs_nexus_x10_hologram_run`
- L5 G01 `docs_nexus_x10_hologram_run_attack`

## docs/nexus-x10/immunity.js

- L1–10:0 `run` (function_declaration)
- L2–2:13 `run.oracle` (arrow_function)
- L2–2:25 `run.oracle.<callback@2:25>` (arrow_function)
- L3–3:15 `run.<callback@3:15>` (arrow_function)
- L3–3:34 `run.<callback@3:15>.<callback@3:34>` (arrow_function)
- L3–3:49 `run.<callback@3:49>` (arrow_function)
- L3–3:61 `run.<callback@3:49>.<callback@3:61>` (arrow_function)
- L3–3:94 `run.<callback@3:94>` (arrow_function)
- L3–3:115 `run.<callback@3:94>.<callback@3:115>` (arrow_function)
- L6–6:82 `run.<callback@6:82>` (arrow_function)
- L6–6:200 `run.<callback@6:200>` (arrow_function)
- L6–6:220 `run.<callback@6:200>.<callback@6:220>` (arrow_function)
- L7–7:12 `run.fixed` (arrow_function)
- L8–8:14 `run.vaccine` (arrow_function)
- L8–8:34 `run.vaccine.<callback@8:34>` (arrow_function)
- L1 G01 `docs_nexus_x10_immunity`
- L1 G01 `docs_nexus_x10_immunity_run`

## research/bce-executable-memory/BCE-008-C/test_reader_c.py

- L9–9:0 `check` (FunctionDef)
- L12–16:4 `request` (FunctionDef)
- L37–38:8 `load` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_008_c_test_reader_c`
- L9 G01 `research_bce_executable_memory_bce_008_c_test_reader_c_check`
- L37 G01 `research_bce_executable_memory_bce_008_c_test_reader_c_load`
- L1 G01 `research_bce_executable_memory_bce_008_c_test_reader_c_rationale_1`
- L12 G01 `research_bce_executable_memory_bce_008_c_test_reader_c_request`

## research/bce-executable-memory/BCE-009/core.py

- L7–7:0 `var` (FunctionDef)
- L8–8:0 `pred` (FunctionDef)
- L9–9:0 `opposite` (FunctionDef)
- L10–13:0 `address` (FunctionDef)
- L15–19:0 `quantity` (FunctionDef)
- L21–23:0 `tags` (FunctionDef)
- L25–58:0 `Index` (ClassDef)
- L26–27:4 `Index.__init__` (FunctionDef)
- L28–42:4 `Index.change` (FunctionDef)
- L43–58:4 `Index.find` (FunctionDef)
- L49–57:8 `Index.find.visit` (FunctionDef)
- L60–265:0 `Core` (ClassDef)
- L61–70:4 `Core.__init__` (FunctionDef)
- L71–71:4 `Core.close` (FunctionDef)
- L72–73:4 `Core.fresh` (FunctionDef)
- L74–88:4 `Core.reload` (FunctionDef)
- L89–97:4 `Core.atom` (FunctionDef)
- L98–121:4 `Core.validate` (FunctionDef)
- L114–117:12 `Core.validate.typeof` (FunctionDef)
- L122–135:4 `Core.add` (FunctionDef)
- L136–136:4 `Core.fact` (FunctionDef)
- L137–137:4 `Core.rule` (FunctionDef)
- L138–149:4 `Core.revoke` (FunctionDef)
- L150–152:4 `Core.inspect` (FunctionDef)
- L153–154:4 `Core.demand_plan` (FunctionDef)
- L155–156:4 `Core.head_candidates` (FunctionDef)
- L157–265:4 `Core.query` (FunctionDef)
- L159–160:8 `Core.query.emit` (FunctionDef)
- L161–164:8 `Core.query.tick` (FunctionDef)
- L165–167:8 `Core.query.result` (FunctionDef)
- L175–180:12 `Core.query.put` (FunctionDef)
- L194–202:12 `Core.query.bind` (FunctionDef)
- L203–203:12 `Core.query.val` (FunctionDef)
- L204–225:12 `Core.query.join` (FunctionDef)
- L267–279:0 `unfold` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_009_core`
- L10 G01 `research_bce_executable_memory_bce_009_core_address`
- L60 G01 `research_bce_executable_memory_bce_009_core_core`
- L122 G01 `research_bce_executable_memory_bce_009_core_core_add`
- L89 G01 `research_bce_executable_memory_bce_009_core_core_atom`
- L71 G01 `research_bce_executable_memory_bce_009_core_core_close`
- L153 G01 `research_bce_executable_memory_bce_009_core_core_demand_plan`
- L136 G01 `research_bce_executable_memory_bce_009_core_core_fact`
- L72 G01 `research_bce_executable_memory_bce_009_core_core_fresh`
- L155 G01 `research_bce_executable_memory_bce_009_core_core_head_candidates`
- L61 G01 `research_bce_executable_memory_bce_009_core_core_init`
- L150 G01 `research_bce_executable_memory_bce_009_core_core_inspect`
- L157 G01 `research_bce_executable_memory_bce_009_core_core_query`
- L194 G01 `research_bce_executable_memory_bce_009_core_core_query_bind`
- L159 G01 `research_bce_executable_memory_bce_009_core_core_query_emit`
- L204 G01 `research_bce_executable_memory_bce_009_core_core_query_join`
- L175 G01 `research_bce_executable_memory_bce_009_core_core_query_put`
- L165 G01 `research_bce_executable_memory_bce_009_core_core_query_result`
- L161 G01 `research_bce_executable_memory_bce_009_core_core_query_tick`
- L203 G01 `research_bce_executable_memory_bce_009_core_core_query_val`
- L74 G01 `research_bce_executable_memory_bce_009_core_core_reload`
- L138 G01 `research_bce_executable_memory_bce_009_core_core_revoke`
- L137 G01 `research_bce_executable_memory_bce_009_core_core_rule`
- L98 G01 `research_bce_executable_memory_bce_009_core_core_validate`
- L114 G01 `research_bce_executable_memory_bce_009_core_core_validate_typeof`
- L25 G01 `research_bce_executable_memory_bce_009_core_index`
- L28 G01 `research_bce_executable_memory_bce_009_core_index_change`
- L43 G01 `research_bce_executable_memory_bce_009_core_index_find`
- L49 G01 `research_bce_executable_memory_bce_009_core_index_find_visit`
- L26 G01 `research_bce_executable_memory_bce_009_core_index_init`
- L9 G01 `research_bce_executable_memory_bce_009_core_opposite`
- L8 G01 `research_bce_executable_memory_bce_009_core_pred`
- L15 G01 `research_bce_executable_memory_bce_009_core_quantity`
- L1 G01 `research_bce_executable_memory_bce_009_core_rationale_1`
- L268 G01 `research_bce_executable_memory_bce_009_core_rationale_268`
- L21 G01 `research_bce_executable_memory_bce_009_core_tags`
- L267 G01 `research_bce_executable_memory_bce_009_core_unfold`
- L7 G01 `research_bce_executable_memory_bce_009_core_var`

## research/bce-executable-memory/BCE-010-C/test_hardening.py

- L15–35:0 `child` (FunctionDef)
- L37–108:0 `main` (FunctionDef)
- L39–39:4 `main.proc` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_010_c_test_hardening`
- L15 G01 `research_bce_executable_memory_bce_010_c_test_hardening_child`
- L37 G01 `research_bce_executable_memory_bce_010_c_test_hardening_main`
- L39 G01 `research_bce_executable_memory_bce_010_c_test_hardening_main_proc`
- L1 G01 `research_bce_executable_memory_bce_010_c_test_hardening_rationale_1`

## research/bce-executable-memory/BCE-010/serve_hardened.py

- L12–56:0 `serve` (FunctionDef)
- L18–53:8 `serve.Handler` (ClassDef)
- L20–21:12 `serve.Handler.setup` (FunctionDef)
- L22–24:12 `serve.Handler.allowed` (FunctionDef)
- L25–27:12 `serve.Handler.send` (FunctionDef)
- L28–31:12 `serve.Handler.packet` (FunctionDef)
- L32–36:12 `serve.Handler.do_GET` (FunctionDef)
- L37–52:12 `serve.Handler.do_POST` (FunctionDef)
- L53–53:12 `serve.Handler.log_message` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_010_serve_hardened`
- L1 G01 `research_bce_executable_memory_bce_010_serve_hardened_rationale_1`
- L12 G01 `research_bce_executable_memory_bce_010_serve_hardened_serve`
- L22 G01 `research_bce_executable_memory_bce_010_serve_hardened_serve_allowed`
- L32 G01 `research_bce_executable_memory_bce_010_serve_hardened_serve_do_get`
- L37 G01 `research_bce_executable_memory_bce_010_serve_hardened_serve_do_post`
- L53 G01 `research_bce_executable_memory_bce_010_serve_hardened_serve_log_message`
- L28 G01 `research_bce_executable_memory_bce_010_serve_hardened_serve_packet`
- L25 G01 `research_bce_executable_memory_bce_010_serve_hardened_serve_send`
- L20 G01 `research_bce_executable_memory_bce_010_serve_hardened_serve_setup`

## research/bce-executable-memory/BCE-010/test_reader_live.py

- L8–9:0 `ck` (FunctionDef)
- L12–16:4 `request` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_010_test_reader_live`
- L8 G01 `research_bce_executable_memory_bce_010_test_reader_live_ck`
- L1 G01 `research_bce_executable_memory_bce_010_test_reader_live_rationale_1`
- L12 G01 `research_bce_executable_memory_bce_010_test_reader_live_request`

## research/bce-executable-memory/BCE-011-A/Cargo.toml


## research/bce-executable-memory/BCE-011-A/ci_build.py

- L9–10:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_011_a_ci_build`
- L1 G01 `research_bce_executable_memory_bce_011_a_ci_build_rationale_1`
- L9 G01 `research_bce_executable_memory_bce_011_a_ci_build_run`

## research/bce-executable-memory/BCE-011-B/src/main.rs

- L1 G01 `research_bce_executable_memory_bce_011_b_src_main`
- L7 G01 `research_bce_executable_memory_bce_011_b_src_main_handle`
- L9 G01 `research_bce_executable_memory_bce_011_b_src_main_main`
- L8 G01 `research_bce_executable_memory_bce_011_b_src_main_run`
- L5 G01 `research_bce_executable_memory_bce_011_b_src_main_s`
- L6 G01 `research_bce_executable_memory_bce_011_b_src_main_ts`

## research/bce-executable-memory/BCE-011-D/ci_build.py

- L7–8:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_011_d_ci_build`
- L1 G01 `research_bce_executable_memory_bce_011_d_ci_build_rationale_1`
- L7 G01 `research_bce_executable_memory_bce_011_d_ci_build_run`

## research/bce-executable-memory/BCE-013-R1/ci_build.py

- L5–6:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_013_r1_ci_build`
- L1 G01 `research_bce_executable_memory_bce_013_r1_ci_build_rationale_1`
- L5 G01 `research_bce_executable_memory_bce_013_r1_ci_build_run`

## research/bce-executable-memory/BCE-013/run_model_linux.py

- L9–10:0 `hashfile` (FunctionDef)
- L11–12:0 `get` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_013_run_model_linux`
- L11 G01 `research_bce_executable_memory_bce_013_run_model_linux_get`
- L9 G01 `research_bce_executable_memory_bce_013_run_model_linux_hashfile`
- L1 G01 `research_bce_executable_memory_bce_013_run_model_linux_rationale_1`

## research/bce-executable-memory/BCE-016/launch_linux.py

- L6–6:0 `emit` (FunctionDef)
- L7–10:0 `verify` (FunctionDef)
- L11–56:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_016_launch_linux`
- L6 G01 `research_bce_executable_memory_bce_016_launch_linux_emit`
- L11 G01 `research_bce_executable_memory_bce_016_launch_linux_main`
- L1 G01 `research_bce_executable_memory_bce_016_launch_linux_rationale_1`
- L7 G01 `research_bce_executable_memory_bce_016_launch_linux_verify`

## research/bce-executable-memory/BCE-017/studio.css


## research/bce-executable-memory/BCE-017/test_http.py

- L5–29:0 `main` (FunctionDef)
- L7–10:4 `main.ck` (FunctionDef)
- L15–19:12 `main.req` (FunctionDef)
- L21–22:12 `main.get` (FunctionDef)
- L23–24:12 `main.post` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_017_test_http`
- L5 G01 `research_bce_executable_memory_bce_017_test_http_main`
- L7 G01 `research_bce_executable_memory_bce_017_test_http_main_ck`
- L21 G01 `research_bce_executable_memory_bce_017_test_http_main_get`
- L23 G01 `research_bce_executable_memory_bce_017_test_http_main_post`
- L15 G01 `research_bce_executable_memory_bce_017_test_http_main_req`
- L1 G01 `research_bce_executable_memory_bce_017_test_http_rationale_1`

## research/bce-executable-memory/BCE-017/test_studio.py

- L5–49:0 `StudioTests` (ClassDef)
- L6–20:4 `StudioTests.test_import_query_revoke` (FunctionDef)
- L21–28:4 `StudioTests.test_validation` (FunctionDef)
- L29–44:4 `StudioTests.test_stage_failure_and_integrity` (FunctionDef)
- L33–35:16 `StudioTests.test_stage_failure_and_integrity.fail` (FunctionDef)
- L45–49:4 `StudioTests.test_missing_native` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_017_test_studio`
- L5 G01 `research_bce_executable_memory_bce_017_test_studio_studiotests`
- L6 G01 `research_bce_executable_memory_bce_017_test_studio_studiotests_test_import_query_revoke`
- L45 G01 `research_bce_executable_memory_bce_017_test_studio_studiotests_test_missing_native`
- L29 G01 `research_bce_executable_memory_bce_017_test_studio_studiotests_test_stage_failure_and_integrity`
- L33 G01 `research_bce_executable_memory_bce_017_test_studio_studiotests_test_stage_failure_and_integrity_fail`
- L21 G01 `research_bce_executable_memory_bce_017_test_studio_studiotests_test_validation`

## research/bce-executable-memory/BCE-020/imagination.html


## research/bce-executable-memory/BCE-021/START_REFERENCE.cmd


## research/bce-executable-memory/BCE-022-R2.1/recovery_fixture.py

- L8–9:0 `need` (FunctionDef)
- L11–14:0 `regular` (FunctionDef)
- L16–21:0 `sidecars` (FunctionDef)
- L23–50:0 `recover_copy` (FunctionDef)
- L32–32:4 `recover_copy.progress` (FunctionDef)
- L33–34:4 `recover_copy.backup_progress` (FunctionDef)
- L35–37:4 `recover_copy.configure` (FunctionDef)
- L38–40:4 `recover_copy.integrity` (FunctionDef)
- L52–59:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_022_r2_1_recovery_fixture`
- L52 G01 `research_bce_executable_memory_bce_022_r2_1_recovery_fixture_main`
- L8 G01 `research_bce_executable_memory_bce_022_r2_1_recovery_fixture_need`
- L1 G01 `research_bce_executable_memory_bce_022_r2_1_recovery_fixture_rationale_1`
- L23 G01 `research_bce_executable_memory_bce_022_r2_1_recovery_fixture_recover_copy`
- L33 G01 `research_bce_executable_memory_bce_022_r2_1_recovery_fixture_recover_copy_backup_progress`
- L35 G01 `research_bce_executable_memory_bce_022_r2_1_recovery_fixture_recover_copy_configure`
- L38 G01 `research_bce_executable_memory_bce_022_r2_1_recovery_fixture_recover_copy_integrity`
- L32 G01 `research_bce_executable_memory_bce_022_r2_1_recovery_fixture_recover_copy_progress`
- L11 G01 `research_bce_executable_memory_bce_022_r2_1_recovery_fixture_regular`
- L16 G01 `research_bce_executable_memory_bce_022_r2_1_recovery_fixture_sidecars`

## research/bce-executable-memory/BCE-022-R2/adapter_r2.py

- L11–15:0 `choose_limit` (FunctionDef)
- L17–62:0 `NativeRuntime` (ClassDef)
- L18–31:4 `NativeRuntime.request_many` (FunctionDef)
- L32–32:4 `NativeRuntime.request` (FunctionDef)
- L33–62:4 `NativeRuntime.add_many` (FunctionDef)
- L64–67:0 `add_checked` (FunctionDef)
- L69–79:0 `check_snapshot` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_022_r2_adapter_r2`
- L64 G01 `research_bce_executable_memory_bce_022_r2_adapter_r2_add_checked`
- L69 G01 `research_bce_executable_memory_bce_022_r2_adapter_r2_check_snapshot`
- L11 G01 `research_bce_executable_memory_bce_022_r2_adapter_r2_choose_limit`
- L17 G01 `research_bce_executable_memory_bce_022_r2_adapter_r2_nativeruntime`
- L33 G01 `research_bce_executable_memory_bce_022_r2_adapter_r2_nativeruntime_add_many`
- L32 G01 `research_bce_executable_memory_bce_022_r2_adapter_r2_nativeruntime_request`
- L18 G01 `research_bce_executable_memory_bce_022_r2_adapter_r2_nativeruntime_request_many`
- L1 G01 `research_bce_executable_memory_bce_022_r2_adapter_r2_rationale_1`

## research/bce-executable-memory/BCE-022-R2/prepare_r2.py

- L10–13:0 `read` (FunctionDef)
- L14–36:0 `build` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_022_r2_prepare_r2`
- L14 G01 `research_bce_executable_memory_bce_022_r2_prepare_r2_build`
- L1 G01 `research_bce_executable_memory_bce_022_r2_prepare_r2_rationale_1`
- L10 G01 `research_bce_executable_memory_bce_022_r2_prepare_r2_read`

## research/bce-executable-memory/BCE-022-R2/session_r2.py

- L11–15:0 `pack` (FunctionDef)
- L17–24:0 `settle` (FunctionDef)
- L26–27:0 `accounting_valid` (FunctionDef)
- L29–30:0 `accounting_ok` (FunctionDef)
- L32–32:0 `NativeReject` (ClassDef)
- L34–51:0 `decode` (FunctionDef)
- L35–40:4 `decode.pairs` (FunctionDef)
- L41–41:4 `decode.bad` (FunctionDef)
- L53–146:0 `run_session` (FunctionDef)
- L54–54:4 `run_session.hold` (FunctionDef)
- L60–75:4 `run_session.diagnostic` (FunctionDef)
- L76–84:4 `run_session.reader` (FunctionDef)
- L85–89:4 `run_session.writer` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_022_r2_session_r2`
- L29 G01 `research_bce_executable_memory_bce_022_r2_session_r2_accounting_ok`
- L26 G01 `research_bce_executable_memory_bce_022_r2_session_r2_accounting_valid`
- L34 G01 `research_bce_executable_memory_bce_022_r2_session_r2_decode`
- L41 G01 `research_bce_executable_memory_bce_022_r2_session_r2_decode_bad`
- L35 G01 `research_bce_executable_memory_bce_022_r2_session_r2_decode_pairs`
- L32 G01 `research_bce_executable_memory_bce_022_r2_session_r2_nativereject`
- L11 G01 `research_bce_executable_memory_bce_022_r2_session_r2_pack`
- L1 G01 `research_bce_executable_memory_bce_022_r2_session_r2_rationale_1`
- L53 G01 `research_bce_executable_memory_bce_022_r2_session_r2_run_session`
- L60 G01 `research_bce_executable_memory_bce_022_r2_session_r2_run_session_diagnostic`
- L54 G01 `research_bce_executable_memory_bce_022_r2_session_r2_run_session_hold`
- L76 G01 `research_bce_executable_memory_bce_022_r2_session_r2_run_session_reader`
- L85 G01 `research_bce_executable_memory_bce_022_r2_session_r2_run_session_writer`
- L17 G01 `research_bce_executable_memory_bce_022_r2_session_r2_settle`

## research/bce-executable-memory/BCE-022/QUALIFY_WINDOWS.cmd


## research/bce-executable-memory/BCE-022/plasticity22.py

- L13–18:0 `validate_snapshot` (FunctionDef)
- L20–22:0 `manifest_capacity` (FunctionDef)
- L24–28:0 `macro_check` (FunctionDef)
- L30–138:0 `Store` (ClassDef)
- L31–37:4 `Store.__init__` (FunctionDef)
- L39–40:4 `Store.macro_state` (FunctionDef)
- L42–51:4 `Store.consolidate_preview` (FunctionDef)
- L53–62:4 `Store.consolidate` (FunctionDef)
- L64–72:4 `Store.reuse` (FunctionDef)
- L74–79:4 `Store.cascade_preview` (FunctionDef)
- L81–82:4 `Store.revoke` (FunctionDef)
- L84–91:4 `Store.cascade` (FunctionDef)
- L93–95:4 `Store.restore` (FunctionDef)
- L97–102:4 `Store.export_bundle` (FunctionDef)
- L104–107:4 `Store.export_data` (FunctionDef)
- L109–126:4 `Store._build_bundle` (FunctionDef)
- L128–133:4 `Store.bundle_preview` (FunctionDef)
- L135–138:4 `Store.bundle_import` (FunctionDef)
- L141–178:0 `server` (FunctionDef)
- L143–177:4 `server.Handler` (ClassDef)
- L144–154:8 `server.Handler.do_GET` (FunctionDef)
- L155–162:8 `server.Handler.send` (FunctionDef)
- L163–177:8 `server.Handler.do_POST` (FunctionDef)
- L180–187:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_022_plasticity22`
- L24 G01 `research_bce_executable_memory_bce_022_plasticity22_macro_check`
- L180 G01 `research_bce_executable_memory_bce_022_plasticity22_main`
- L20 G01 `research_bce_executable_memory_bce_022_plasticity22_manifest_capacity`
- L1 G01 `research_bce_executable_memory_bce_022_plasticity22_rationale_1`
- L141 G01 `research_bce_executable_memory_bce_022_plasticity22_server`
- L144 G01 `research_bce_executable_memory_bce_022_plasticity22_server_do_get`
- L163 G01 `research_bce_executable_memory_bce_022_plasticity22_server_do_post`
- L155 G01 `research_bce_executable_memory_bce_022_plasticity22_server_send`
- L30 G01 `research_bce_executable_memory_bce_022_plasticity22_store`
- L109 G01 `research_bce_executable_memory_bce_022_plasticity22_store_build_bundle`
- L135 G01 `research_bce_executable_memory_bce_022_plasticity22_store_bundle_import`
- L128 G01 `research_bce_executable_memory_bce_022_plasticity22_store_bundle_preview`
- L84 G01 `research_bce_executable_memory_bce_022_plasticity22_store_cascade`
- L74 G01 `research_bce_executable_memory_bce_022_plasticity22_store_cascade_preview`
- L53 G01 `research_bce_executable_memory_bce_022_plasticity22_store_consolidate`
- L42 G01 `research_bce_executable_memory_bce_022_plasticity22_store_consolidate_preview`
- L97 G01 `research_bce_executable_memory_bce_022_plasticity22_store_export_bundle`
- L104 G01 `research_bce_executable_memory_bce_022_plasticity22_store_export_data`
- L31 G01 `research_bce_executable_memory_bce_022_plasticity22_store_init`
- L39 G01 `research_bce_executable_memory_bce_022_plasticity22_store_macro_state`
- L93 G01 `research_bce_executable_memory_bce_022_plasticity22_store_restore`
- L64 G01 `research_bce_executable_memory_bce_022_plasticity22_store_reuse`
- L81 G01 `research_bce_executable_memory_bce_022_plasticity22_store_revoke`
- L13 G01 `research_bce_executable_memory_bce_022_plasticity22_validate_snapshot`

## research/bce-executable-memory/BCE-023/smoke.py

- L6–7:0 `need` (FunctionDef)
- L10–14:0 `running` (FunctionDef)
- L16–23:0 `call` (FunctionDef)
- L25–25:0 `obj` (FunctionDef)
- L26–26:0 `token` (FunctionDef)
- L28–50:0 `smoke` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_023_smoke`
- L16 G01 `research_bce_executable_memory_bce_023_smoke_call`
- L6 G01 `research_bce_executable_memory_bce_023_smoke_need`
- L25 G01 `research_bce_executable_memory_bce_023_smoke_obj`
- L1 G01 `research_bce_executable_memory_bce_023_smoke_rationale_1`
- L10 G01 `research_bce_executable_memory_bce_023_smoke_running`
- L28 G01 `research_bce_executable_memory_bce_023_smoke_smoke`
- L26 G01 `research_bce_executable_memory_bce_023_smoke_token`

## research/bce-executable-memory/BCE-023/test_theme.js

- L2–2:102 `append` (method_definition)
- L2–2:168 `querySelector` (method_definition)
- L2–2:199 `createElement` (method_definition)
- L2–2:223 `createElement.setAttribute` (method_definition)
- L2–2:252 `createElement.addEventListener` (method_definition)
- L3–3:40 `getItem` (method_definition)
- L3–3:65 `setItem` (method_definition)
- L1 G01 `research_bce_executable_memory_bce_023_test_theme`
- L1 G01 `research_bce_executable_memory_bce_023_test_theme_assert`
- L3 G01 `research_bce_executable_memory_bce_023_test_theme_ctx`
- L2 G01 `research_bce_executable_memory_bce_023_test_theme_doc`
- L2 G01 `research_bce_executable_memory_bce_023_test_theme_events`
- L1 G01 `research_bce_executable_memory_bce_023_test_theme_fs`
- L2 G01 `research_bce_executable_memory_bce_023_test_theme_header`
- L2 G01 `research_bce_executable_memory_bce_023_test_theme_src`
- L1 G01 `research_bce_executable_memory_bce_023_test_theme_vm`

## research/bce-executable-memory/BCE-FCR005/generate.py

- L6–51:0 `generate` (FunctionDef)
- L8–9:4 `generate.perm` (FunctionDef)
- L10–12:4 `generate.cycle` (FunctionDef)
- L13–17:4 `generate.compose` (FunctionDef)
- L18–22:4 `generate.piece` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr005_generate`
- L6 G01 `research_bce_executable_memory_bce_fcr005_generate_generate`
- L13 G01 `research_bce_executable_memory_bce_fcr005_generate_generate_compose`
- L10 G01 `research_bce_executable_memory_bce_fcr005_generate_generate_cycle`
- L8 G01 `research_bce_executable_memory_bce_fcr005_generate_generate_perm`
- L18 G01 `research_bce_executable_memory_bce_fcr005_generate_generate_piece`
- L1 G01 `research_bce_executable_memory_bce_fcr005_generate_rationale_1`

## research/bce-executable-memory/BCE-FCR006/lift6.py

- L5–14:0 `extract` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr006_lift6`
- L5 G01 `research_bce_executable_memory_bce_fcr006_lift6_extract`

## research/bce-executable-memory/BCE-FCR006/replay6.py

- L6–24:0 `replay` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr006_replay6`
- L6 G01 `research_bce_executable_memory_bce_fcr006_replay6_replay`

## research/bce-executable-memory/BCE-FCR007/CRC004B/crc004b.js

- L1–1:0 `simulate` (function_declaration)
- L1–1:158 `simulate.<callback@1:158>` (arrow_function)
- L1–1:171 `simulate.<callback@1:171>` (arrow_function)
- L1–1:343 `simulate.sample` (function_declaration)
- L1–1:394 `simulate.sample.<callback@1:394>` (arrow_function)
- L1–1:479 `simulate.<callback@1:479>` (arrow_function)
- L1–1:801 `simulate.<callback@1:801>` (arrow_function)
- L1–1:1187 `simulate.<callback@1:1187>` (arrow_function)
- L1–1:1466 `simulate.<callback@1:1466>` (arrow_function)
- L3–3:0 `run` (function_declaration)
- L3–3:120 `run.ok` (function_declaration)
- L1 G01 `research_bce_executable_memory_bce_fcr007_crc004b_crc004b`
- L3 G01 `research_bce_executable_memory_bce_fcr007_crc004b_crc004b_run`
- L3 G01 `research_bce_executable_memory_bce_fcr007_crc004b_crc004b_run_ok`
- L1 G01 `research_bce_executable_memory_bce_fcr007_crc004b_crc004b_simulate`
- L1 G01 `research_bce_executable_memory_bce_fcr007_crc004b_crc004b_simulate_sample`

## research/bce-executable-memory/BCE-FCR007/CRC006B/crc006b.js

- L1–1:0 `blocks` (generator_function_declaration)
- L3–3:0 `split` (generator_function_declaration)
- L5–5:0 `read` (generator_function_declaration)
- L7–7:0 `plan` (function_declaration)
- L9–9:0 `write` (function_declaration)
- L11–11:0 `choose` (function_declaration)
- L13–13:0 `run` (function_declaration)
- L13–13:36 `run.ok` (function_declaration)
- L13–13:148 `run.<callback@13:148>` (arrow_function)
- L13–13:188 `run.<callback@13:188>` (arrow_function)
- L13–13:236 `run.<callback@13:236>` (arrow_function)
- L13–13:306 `run.<callback@13:306>` (arrow_function)
- L13–13:377 `run.f` (arrow_function)
- L13–13:569 `run.ff` (arrow_function)
- L13–13:780 `run.<callback@13:780>` (arrow_function)
- L13–13:1010 `run.<callback@13:1010>` (arrow_function)
- L13–13:1029 `run.<callback@13:1029>` (arrow_function)
- L1 G01 `research_bce_executable_memory_bce_fcr007_crc006b_crc006b`
- L1 G01 `research_bce_executable_memory_bce_fcr007_crc006b_crc006b_blocks`
- L11 G01 `research_bce_executable_memory_bce_fcr007_crc006b_crc006b_choose`
- L7 G01 `research_bce_executable_memory_bce_fcr007_crc006b_crc006b_plan`
- L5 G01 `research_bce_executable_memory_bce_fcr007_crc006b_crc006b_read`
- L13 G01 `research_bce_executable_memory_bce_fcr007_crc006b_crc006b_run`
- L13 G01 `research_bce_executable_memory_bce_fcr007_crc006b_crc006b_run_ok`
- L3 G01 `research_bce_executable_memory_bce_fcr007_crc006b_crc006b_split`
- L9 G01 `research_bce_executable_memory_bce_fcr007_crc006b_crc006b_write`

## research/bce-executable-memory/BCE-FCR008/cost_probe.py

- L4–5:0 `io` (FunctionDef)
- L6–10:0 `child` (FunctionDef)
- L11–21:0 `make_tasks` (FunctionDef)
- L22–37:0 `faults` (FunctionDef)
- L38–44:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr008_cost_probe`
- L6 G01 `research_bce_executable_memory_bce_fcr008_cost_probe_child`
- L22 G01 `research_bce_executable_memory_bce_fcr008_cost_probe_faults`
- L4 G01 `research_bce_executable_memory_bce_fcr008_cost_probe_io`
- L38 G01 `research_bce_executable_memory_bce_fcr008_cost_probe_main`
- L11 G01 `research_bce_executable_memory_bce_fcr008_cost_probe_make_tasks`
- L1 G01 `research_bce_executable_memory_bce_fcr008_cost_probe_rationale_1`

## research/bce-executable-memory/BCE-FCR012/demo.py

- L4–19:0 `events` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr012_demo`
- L4 G01 `research_bce_executable_memory_bce_fcr012_demo_events`
- L1 G01 `research_bce_executable_memory_bce_fcr012_demo_rationale_1`

## research/bce-executable-memory/BCE-FCR014/Start-BCE.cmd


## research/bce-executable-memory/BCE-FCR014/import_corpus.py

- L5–5:0 `source_id` (FunctionDef)
- L6–7:0 `fact` (FunctionDef)
- L8–12:0 `packet` (FunctionDef)
- L13–29:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr014_import_corpus`
- L6 G01 `research_bce_executable_memory_bce_fcr014_import_corpus_fact`
- L13 G01 `research_bce_executable_memory_bce_fcr014_import_corpus_main`
- L8 G01 `research_bce_executable_memory_bce_fcr014_import_corpus_packet`
- L1 G01 `research_bce_executable_memory_bce_fcr014_import_corpus_rationale_1`
- L5 G01 `research_bce_executable_memory_bce_fcr014_import_corpus_source_id`

## research/bce-executable-memory/BCE-FCR015/carrier_spark.py

- L17–19:0 `require` (FunctionDef)
- L21–23:0 `token` (FunctionDef)
- L25–33:0 `value` (FunctionDef)
- L35–39:0 `read_packet` (FunctionDef)
- L41–204:0 `solve` (FunctionDef)
- L62–66:4 `solve.tick` (FunctionDef)
- L67–70:4 `solve.result` (FunctionDef)
- L102–102:12 `solve.producers` (FunctionDef)
- L109–110:12 `solve.producers` (FunctionDef)
- L138–141:8 `solve.schedule` (FunctionDef)
- L142–152:8 `solve.offer` (FunctionDef)
- L206–207:0 `Conflict` (ClassDef)
- L209–219:0 `memory_requests` (FunctionDef)
- L221–241:0 `solve_memory` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_carrier_spark`
- L206 G01 `research_bce_executable_memory_bce_fcr015_carrier_spark_conflict`
- L209 G01 `research_bce_executable_memory_bce_fcr015_carrier_spark_memory_requests`
- L1 G01 `research_bce_executable_memory_bce_fcr015_carrier_spark_rationale_1`
- L210 G01 `research_bce_executable_memory_bce_fcr015_carrier_spark_rationale_210`
- L42 G01 `research_bce_executable_memory_bce_fcr015_carrier_spark_rationale_42`
- L35 G01 `research_bce_executable_memory_bce_fcr015_carrier_spark_read_packet`
- L17 G01 `research_bce_executable_memory_bce_fcr015_carrier_spark_require`
- L41 G01 `research_bce_executable_memory_bce_fcr015_carrier_spark_solve`
- L221 G01 `research_bce_executable_memory_bce_fcr015_carrier_spark_solve_memory`
- L142 G01 `research_bce_executable_memory_bce_fcr015_carrier_spark_solve_offer`
- L102 G01 `research_bce_executable_memory_bce_fcr015_carrier_spark_solve_producers`
- L67 G01 `research_bce_executable_memory_bce_fcr015_carrier_spark_solve_result`
- L138 G01 `research_bce_executable_memory_bce_fcr015_carrier_spark_solve_schedule`
- L62 G01 `research_bce_executable_memory_bce_fcr015_carrier_spark_solve_tick`
- L21 G01 `research_bce_executable_memory_bce_fcr015_carrier_spark_token`
- L25 G01 `research_bce_executable_memory_bce_fcr015_carrier_spark_value`

## research/bce-executable-memory/BCE-FCR015/legion.py

- L7–8:0 `require` (FunctionDef)
- L9–9:0 `sha` (FunctionDef)
- L10–19:0 `build` (FunctionDef)
- L20–23:0 `verify` (FunctionDef)
- L25–50:0 `metrics` (FunctionDef)
- L35–36:4 `metrics.Memory` (ClassDef)
- L37–38:4 `metrics.IO` (ClassDef)
- L39–40:4 `metrics.System` (ClassDef)
- L51–55:0 `write` (FunctionDef)
- L56–148:0 `run` (FunctionDef)
- L65–66:8 `run.flush` (FunctionDef)
- L78–86:8 `run.phase` (FunctionDef)
- L91–102:12 `run.inspect` (FunctionDef)
- L103–112:12 `run.restore` (FunctionDef)
- L121–123:16 `run.ingest` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_legion`
- L10 G01 `research_bce_executable_memory_bce_fcr015_legion_build`
- L25 G01 `research_bce_executable_memory_bce_fcr015_legion_metrics`
- L1 G01 `research_bce_executable_memory_bce_fcr015_legion_rationale_1`
- L7 G01 `research_bce_executable_memory_bce_fcr015_legion_require`
- L56 G01 `research_bce_executable_memory_bce_fcr015_legion_run`
- L65 G01 `research_bce_executable_memory_bce_fcr015_legion_run_flush`
- L121 G01 `research_bce_executable_memory_bce_fcr015_legion_run_ingest`
- L91 G01 `research_bce_executable_memory_bce_fcr015_legion_run_inspect`
- L78 G01 `research_bce_executable_memory_bce_fcr015_legion_run_phase`
- L103 G01 `research_bce_executable_memory_bce_fcr015_legion_run_restore`
- L9 G01 `research_bce_executable_memory_bce_fcr015_legion_sha`
- L20 G01 `research_bce_executable_memory_bce_fcr015_legion_verify`
- L51 G01 `research_bce_executable_memory_bce_fcr015_legion_write`

## research/bce-executable-memory/BCE-FCR015/model_inventory.py

- L9–17:0 `normalize` (FunctionDef)
- L19–21:0 `header_only` (FunctionDef)
- L23–38:0 `external` (FunctionDef)
- L40–48:0 `from_brain` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_model_inventory`
- L23 G01 `research_bce_executable_memory_bce_fcr015_model_inventory_external`
- L40 G01 `research_bce_executable_memory_bce_fcr015_model_inventory_from_brain`
- L19 G01 `research_bce_executable_memory_bce_fcr015_model_inventory_header_only`
- L9 G01 `research_bce_executable_memory_bce_fcr015_model_inventory_normalize`
- L1 G01 `research_bce_executable_memory_bce_fcr015_model_inventory_rationale_1`
- L20 G01 `research_bce_executable_memory_bce_fcr015_model_inventory_rationale_20`
- L24 G01 `research_bce_executable_memory_bce_fcr015_model_inventory_rationale_24`

## research/bce-executable-memory/BCE-FCR015/operation_report.py

- L18–30:0 `redact` (FunctionDef)
- L33–39:0 `runtime_digest` (FunctionDef)
- L41–44:0 `check_profile` (FunctionDef)
- L46–48:0 `update` (FunctionDef)
- L50–57:0 `code` (FunctionDef)
- L59–63:0 `finish` (FunctionDef)
- L65–141:0 `tracked` (FunctionDef)
- L68–140:4 `tracked.wrapped` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_operation_report`
- L41 G01 `research_bce_executable_memory_bce_fcr015_operation_report_check_profile`
- L50 G01 `research_bce_executable_memory_bce_fcr015_operation_report_code`
- L59 G01 `research_bce_executable_memory_bce_fcr015_operation_report_finish`
- L1 G01 `research_bce_executable_memory_bce_fcr015_operation_report_rationale_1`
- L18 G01 `research_bce_executable_memory_bce_fcr015_operation_report_redact`
- L33 G01 `research_bce_executable_memory_bce_fcr015_operation_report_runtime_digest`
- L65 G01 `research_bce_executable_memory_bce_fcr015_operation_report_tracked`
- L68 G01 `research_bce_executable_memory_bce_fcr015_operation_report_tracked_wrapped`
- L46 G01 `research_bce_executable_memory_bce_fcr015_operation_report_update`

## research/bce-executable-memory/BCE-FCR015/resource_plan.py

- L8–10:0 `kv_bytes` (FunctionDef)
- L13–44:0 `ResourcePlan` (ClassDef)
- L40–40:4 `ResourcePlan.ram_margin_bytes` (FunctionDef)
- L42–42:4 `ResourcePlan.disk_margin_bytes` (FunctionDef)
- L44–44:4 `ResourcePlan.eligible` (FunctionDef)
- L46–67:0 `estimate` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_resource_plan`
- L46 G01 `research_bce_executable_memory_bce_fcr015_resource_plan_estimate`
- L8 G01 `research_bce_executable_memory_bce_fcr015_resource_plan_kv_bytes`
- L1 G01 `research_bce_executable_memory_bce_fcr015_resource_plan_rationale_1`
- L13 G01 `research_bce_executable_memory_bce_fcr015_resource_plan_resourceplan`
- L42 G01 `research_bce_executable_memory_bce_fcr015_resource_plan_resourceplan_disk_margin_bytes`
- L44 G01 `research_bce_executable_memory_bce_fcr015_resource_plan_resourceplan_eligible`
- L40 G01 `research_bce_executable_memory_bce_fcr015_resource_plan_resourceplan_ram_margin_bytes`

## research/bce-executable-memory/BCE-FCR015/studio_product.py

- L18–19:0 `require` (FunctionDef)
- L20–20:0 `valid_sha` (FunctionDef)
- L21–21:0 `check_sha` (FunctionDef)
- L22–24:0 `digest` (FunctionDef)
- L25–26:0 `safe_dir` (FunctionDef)
- L27–28:0 `file_ok` (FunctionDef)
- L29–32:0 `bounded_json` (FunctionDef)
- L33–37:0 `config_check` (FunctionDef)
- L38–45:0 `available_ram` (FunctionDef)
- L46–49:0 `admit` (FunctionDef)
- L50–53:0 `metrics` (FunctionDef)
- L54–56:0 `measured` (FunctionDef)
- L57–63:0 `atomic_config` (FunctionDef)
- L64–74:0 `registry_check` (FunctionDef)
- L75–83:0 `registry_snapshot` (FunctionDef)
- L79–80:4 `registry_snapshot.bounded` (FunctionDef)
- L85–171:0 `Profile` (ClassDef)
- L86–88:4 `Profile.__init__` (FunctionDef)
- L89–91:4 `Profile.config` (FunctionDef)
- L92–96:4 `Profile.create` (FunctionDef)
- L97–104:4 `Profile.configure` (FunctionDef)
- L105–120:4 `Profile.export` (FunctionDef)
- L121–163:4 `Profile.restore` (FunctionDef)
- L165–171:4 `Profile.registry` (FunctionDef)
- L173–193:0 `_inspection` (FunctionDef)
- L195–215:0 `inspect` (FunctionDef)
- L217–225:0 `confirm_rights` (FunctionDef)
- L227–232:0 `revoke_rights` (FunctionDef)
- L233–251:0 `_target` (FunctionDef)
- L252–260:0 `_write` (FunctionDef)
- L254–257:4 `_write.tick` (FunctionDef)
- L261–289:0 `_convert_checked` (FunctionDef)
- L272–280:4 `_convert_checked.guard` (FunctionDef)
- L281–285:4 `_convert_checked.final` (FunctionDef)
- L291–296:0 `convert` (FunctionDef)
- L298–301:0 `archive` (FunctionDef)
- L302–323:0 `_validate_reader` (FunctionDef)
- L325–331:0 `validate` (FunctionDef)
- L333–335:0 `load` (FunctionDef)
- L336–348:0 `library` (FunctionDef)
- L350–363:0 `remember_brain` (FunctionDef)
- L365–371:0 `forget_brain` (FunctionDef)
- L374–388:0 `recover` (FunctionDef)
- L390–395:0 `prepare` (FunctionDef)
- L398–403:0 `activate` (FunctionDef)
- L405–408:0 `run_policy` (FunctionDef)
- L412–475:0 `run` (FunctionDef)
- L433–441:4 `run.plan_for` (FunctionDef)
- L457–462:12 `run.admission` (FunctionDef)
- L463–472:12 `run.call` (FunctionDef)
- L477–492:0 `save_report` (FunctionDef)
- L493–503:0 `dispatch` (FunctionDef)
- L506–513:0 `fixture_source` (FunctionDef)
- L515–543:0 `qualify` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_studio_product`
- L398 G01 `research_bce_executable_memory_bce_fcr015_studio_product_activate`
- L46 G01 `research_bce_executable_memory_bce_fcr015_studio_product_admit`
- L298 G01 `research_bce_executable_memory_bce_fcr015_studio_product_archive`
- L57 G01 `research_bce_executable_memory_bce_fcr015_studio_product_atomic_config`
- L38 G01 `research_bce_executable_memory_bce_fcr015_studio_product_available_ram`
- L29 G01 `research_bce_executable_memory_bce_fcr015_studio_product_bounded_json`
- L21 G01 `research_bce_executable_memory_bce_fcr015_studio_product_check_sha`
- L33 G01 `research_bce_executable_memory_bce_fcr015_studio_product_config_check`
- L217 G01 `research_bce_executable_memory_bce_fcr015_studio_product_confirm_rights`
- L291 G01 `research_bce_executable_memory_bce_fcr015_studio_product_convert`
- L261 G01 `research_bce_executable_memory_bce_fcr015_studio_product_convert_checked`
- L281 G01 `research_bce_executable_memory_bce_fcr015_studio_product_convert_checked_final`
- L272 G01 `research_bce_executable_memory_bce_fcr015_studio_product_convert_checked_guard`
- L22 G01 `research_bce_executable_memory_bce_fcr015_studio_product_digest`
- L493 G01 `research_bce_executable_memory_bce_fcr015_studio_product_dispatch`
- L27 G01 `research_bce_executable_memory_bce_fcr015_studio_product_file_ok`
- L506 G01 `research_bce_executable_memory_bce_fcr015_studio_product_fixture_source`
- L365 G01 `research_bce_executable_memory_bce_fcr015_studio_product_forget_brain`
- L195 G01 `research_bce_executable_memory_bce_fcr015_studio_product_inspect`
- L173 G01 `research_bce_executable_memory_bce_fcr015_studio_product_inspection`
- L336 G01 `research_bce_executable_memory_bce_fcr015_studio_product_library`
- L333 G01 `research_bce_executable_memory_bce_fcr015_studio_product_load`
- L54 G01 `research_bce_executable_memory_bce_fcr015_studio_product_measured`
- L50 G01 `research_bce_executable_memory_bce_fcr015_studio_product_metrics`
- L390 G01 `research_bce_executable_memory_bce_fcr015_studio_product_prepare`
- L85 G01 `research_bce_executable_memory_bce_fcr015_studio_product_profile`
- L89 G01 `research_bce_executable_memory_bce_fcr015_studio_product_profile_config`
- L97 G01 `research_bce_executable_memory_bce_fcr015_studio_product_profile_configure`
- L92 G01 `research_bce_executable_memory_bce_fcr015_studio_product_profile_create`
- L105 G01 `research_bce_executable_memory_bce_fcr015_studio_product_profile_export`
- L86 G01 `research_bce_executable_memory_bce_fcr015_studio_product_profile_init`
- L165 G01 `research_bce_executable_memory_bce_fcr015_studio_product_profile_registry`
- L121 G01 `research_bce_executable_memory_bce_fcr015_studio_product_profile_restore`
- L515 G01 `research_bce_executable_memory_bce_fcr015_studio_product_qualify`
- L1 G01 `research_bce_executable_memory_bce_fcr015_studio_product_rationale_1`
- L507 G01 `research_bce_executable_memory_bce_fcr015_studio_product_rationale_507`
- L516 G01 `research_bce_executable_memory_bce_fcr015_studio_product_rationale_516`
- L374 G01 `research_bce_executable_memory_bce_fcr015_studio_product_recover`
- L64 G01 `research_bce_executable_memory_bce_fcr015_studio_product_registry_check`
- L75 G01 `research_bce_executable_memory_bce_fcr015_studio_product_registry_snapshot`
- L79 G01 `research_bce_executable_memory_bce_fcr015_studio_product_registry_snapshot_bounded`
- L350 G01 `research_bce_executable_memory_bce_fcr015_studio_product_remember_brain`
- L18 G01 `research_bce_executable_memory_bce_fcr015_studio_product_require`
- L227 G01 `research_bce_executable_memory_bce_fcr015_studio_product_revoke_rights`
- L412 G01 `research_bce_executable_memory_bce_fcr015_studio_product_run`
- L457 G01 `research_bce_executable_memory_bce_fcr015_studio_product_run_admission`
- L463 G01 `research_bce_executable_memory_bce_fcr015_studio_product_run_call`
- L433 G01 `research_bce_executable_memory_bce_fcr015_studio_product_run_plan_for`
- L405 G01 `research_bce_executable_memory_bce_fcr015_studio_product_run_policy`
- L25 G01 `research_bce_executable_memory_bce_fcr015_studio_product_safe_dir`
- L477 G01 `research_bce_executable_memory_bce_fcr015_studio_product_save_report`
- L233 G01 `research_bce_executable_memory_bce_fcr015_studio_product_target`
- L20 G01 `research_bce_executable_memory_bce_fcr015_studio_product_valid_sha`
- L325 G01 `research_bce_executable_memory_bce_fcr015_studio_product_validate`
- L302 G01 `research_bce_executable_memory_bce_fcr015_studio_product_validate_reader`
- L252 G01 `research_bce_executable_memory_bce_fcr015_studio_product_write`
- L254 G01 `research_bce_executable_memory_bce_fcr015_studio_product_write_tick`

## research/bce-executable-memory/BCE-FCR015/studio_rights.py

- L20–21:0 `require` (FunctionDef)
- L22–30:0 `directory` (FunctionDef)
- L31–37:0 `read` (FunctionDef)
- L38–41:0 `secret` (FunctionDef)
- L42–46:0 `write_new` (FunctionDef)
- L47–47:0 `sign` (FunctionDef)
- L48–48:0 `sealed` (FunctionDef)
- L49–52:0 `unseal` (FunctionDef)
- L53–61:0 `binding` (FunctionDef)
- L62–79:0 `active` (FunctionDef)
- L80–89:0 `projection` (FunctionDef)
- L91–96:0 `locked` (FunctionDef)
- L97–116:0 `confirm` (FunctionDef)
- L117–121:0 `revoke` (FunctionDef)
- L122–124:0 `authorize` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_studio_rights`
- L62 G01 `research_bce_executable_memory_bce_fcr015_studio_rights_active`
- L122 G01 `research_bce_executable_memory_bce_fcr015_studio_rights_authorize`
- L53 G01 `research_bce_executable_memory_bce_fcr015_studio_rights_binding`
- L97 G01 `research_bce_executable_memory_bce_fcr015_studio_rights_confirm`
- L22 G01 `research_bce_executable_memory_bce_fcr015_studio_rights_directory`
- L91 G01 `research_bce_executable_memory_bce_fcr015_studio_rights_locked`
- L80 G01 `research_bce_executable_memory_bce_fcr015_studio_rights_projection`
- L1 G01 `research_bce_executable_memory_bce_fcr015_studio_rights_rationale_1`
- L31 G01 `research_bce_executable_memory_bce_fcr015_studio_rights_read`
- L20 G01 `research_bce_executable_memory_bce_fcr015_studio_rights_require`
- L117 G01 `research_bce_executable_memory_bce_fcr015_studio_rights_revoke`
- L48 G01 `research_bce_executable_memory_bce_fcr015_studio_rights_sealed`
- L38 G01 `research_bce_executable_memory_bce_fcr015_studio_rights_secret`
- L47 G01 `research_bce_executable_memory_bce_fcr015_studio_rights_sign`
- L49 G01 `research_bce_executable_memory_bce_fcr015_studio_rights_unseal`
- L42 G01 `research_bce_executable_memory_bce_fcr015_studio_rights_write_new`

## research/bce-executable-memory/BCE-FCR015/wordpiece_operator.py

- L8–20:0 `segment` (FunctionDef)
- L21–30:0 `validate` (FunctionDef)
- L31–47:0 `classify` (FunctionDef)
- L48–53:0 `execute` (FunctionDef)
- L54–56:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_wordpiece_operator`
- L31 G01 `research_bce_executable_memory_bce_fcr015_wordpiece_operator_classify`
- L48 G01 `research_bce_executable_memory_bce_fcr015_wordpiece_operator_execute`
- L1 G01 `research_bce_executable_memory_bce_fcr015_wordpiece_operator_rationale_1`
- L54 G01 `research_bce_executable_memory_bce_fcr015_wordpiece_operator_run`
- L8 G01 `research_bce_executable_memory_bce_fcr015_wordpiece_operator_segment`
- L21 G01 `research_bce_executable_memory_bce_fcr015_wordpiece_operator_validate`

## research/bce-executable-memory/BCE-RACA/ADAPTIVE/gguf.html


## research/bce-executable-memory/BCE-RACA/CAPTURE/gguf.html


## research/bce-executable-memory/BCE-RACA/GGUF/gguf.html


## research/bce-executable-memory/BCE-RACA/MB1/mb1_worker.py

- L10–18:0 `ask` (FunctionDef)
- L21–26:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_worker`
- L10 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_worker_ask`
- L21 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_worker_main`
- L1 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_worker_rationale_1`

## research/bce-executable-memory/BCE-RACA/MB1/test_mb1.py

- L15–61:0 `Stage` (ClassDef)
- L16–23:4 `Stage.setUp` (FunctionDef)
- L24–24:4 `Stage.tearDown` (FunctionDef)
- L25–28:4 `Stage.go` (FunctionDef)
- L29–38:4 `Stage.makezip` (FunctionDef)
- L39–40:4 `Stage.test_exact_tree_crlf` (FunctionDef)
- L41–42:4 `Stage.test_archive` (FunctionDef)
- L43–45:4 `Stage.test_wrong_bytes` (FunctionDef)
- L46–48:4 `Stage.test_wrong_manifest` (FunctionDef)
- L49–50:4 `Stage.test_duplicate_archive` (FunctionDef)
- L51–52:4 `Stage.test_link_member` (FunctionDef)
- L53–55:4 `Stage.test_reserved_paths` (FunctionDef)
- L56–58:4 `Stage.test_source_link` (FunctionDef)
- L59–61:4 `Stage.test_nonempty_dest` (FunctionDef)
- L78–83:0 `wait` (FunctionDef)
- L86–146:0 `UI` (ClassDef)
- L87–93:4 `UI.setUp` (FunctionDef)
- L94–98:4 `UI.tearDown` (FunctionDef)
- L99–108:4 `UI.call` (FunctionDef)
- L109–114:4 `UI.test_idle_without_execution_and_token` (FunctionDef)
- L115–117:4 `UI.test_cross_origin_denied` (FunctionDef)
- L118–120:4 `UI.test_unknown_action_denied` (FunctionDef)
- L121–124:4 `UI.test_preflight_holds` (FunctionDef)
- L125–128:4 `UI.test_deterministic_child_fixture` (FunctionDef)
- L129–142:4 `UI.test_approval_and_single_combined_attempt_fixture` (FunctionDef)
- L143–146:4 `UI.test_declined_approval_fixture` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1`
- L1 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_rationale_1`
- L15 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_stage`
- L25 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_stage_go`
- L29 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_stage_makezip`
- L16 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_stage_setup`
- L24 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_stage_teardown`
- L41 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_stage_test_archive`
- L49 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_stage_test_duplicate_archive`
- L39 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_stage_test_exact_tree_crlf`
- L51 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_stage_test_link_member`
- L59 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_stage_test_nonempty_dest`
- L53 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_stage_test_reserved_paths`
- L56 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_stage_test_source_link`
- L43 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_stage_test_wrong_bytes`
- L46 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_stage_test_wrong_manifest`
- L86 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_ui`
- L99 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_ui_call`
- L87 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_ui_setup`
- L94 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_ui_teardown`
- L129 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_ui_test_approval_and_single_combined_attempt_fixture`
- L115 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_ui_test_cross_origin_denied`
- L143 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_ui_test_declined_approval_fixture`
- L125 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_ui_test_deterministic_child_fixture`
- L109 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_ui_test_idle_without_execution_and_token`
- L121 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_ui_test_preflight_holds`
- L118 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_ui_test_unknown_action_denied`
- L78 G01 `research_bce_executable_memory_bce_raca_mb1_test_mb1_wait`

## research/bce-executable-memory/BCE-RACA/MB2/mb2_qualify.py

- L26–27:0 `need` (FunctionDef)
- L30–31:0 `sha` (FunctionDef)
- L34–35:0 `ordinary` (FunctionDef)
- L38–45:0 `load` (FunctionDef)
- L48–49:0 `nums` (FunctionDef)
- L52–66:0 `one_job` (FunctionDef)
- L53–65:4 `one_job.QualificationJob` (ClassDef)
- L54–55:8 `one_job.QualificationJob.__init__` (FunctionDef)
- L56–62:8 `one_job.QualificationJob.start` (FunctionDef)
- L63–65:8 `one_job.QualificationJob.state` (FunctionDef)
- L69–117:0 `collect` (FunctionDef)
- L120–152:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_mb2_mb2_qualify`
- L69 G01 `research_bce_executable_memory_bce_raca_mb2_mb2_qualify_collect`
- L38 G01 `research_bce_executable_memory_bce_raca_mb2_mb2_qualify_load`
- L120 G01 `research_bce_executable_memory_bce_raca_mb2_mb2_qualify_main`
- L26 G01 `research_bce_executable_memory_bce_raca_mb2_mb2_qualify_need`
- L48 G01 `research_bce_executable_memory_bce_raca_mb2_mb2_qualify_nums`
- L52 G01 `research_bce_executable_memory_bce_raca_mb2_mb2_qualify_one_job`
- L54 G01 `research_bce_executable_memory_bce_raca_mb2_mb2_qualify_one_job_init`
- L56 G01 `research_bce_executable_memory_bce_raca_mb2_mb2_qualify_one_job_start`
- L63 G01 `research_bce_executable_memory_bce_raca_mb2_mb2_qualify_one_job_state`
- L34 G01 `research_bce_executable_memory_bce_raca_mb2_mb2_qualify_ordinary`
- L1 G01 `research_bce_executable_memory_bce_raca_mb2_mb2_qualify_rationale_1`
- L30 G01 `research_bce_executable_memory_bce_raca_mb2_mb2_qualify_sha`

## research/bce-executable-memory/BCE-RACA/REPORTS/adaptive.css


## research/bce-executable-memory/BCE-RACA/REPORTS/test_reports.py

- L14–77:0 `Reports` (ClassDef)
- L15–27:4 `Reports.setUp` (FunctionDef)
- L28–28:4 `Reports.tearDown` (FunctionDef)
- L29–29:4 `Reports.a` (FunctionDef)
- L30–34:4 `Reports.test_exact_json_and_path` (FunctionDef)
- L35–38:4 `Reports.test_log_and_tail` (FunctionDef)
- L39–43:4 `Reports.test_refuse_arbitrary_scope_action_and_path` (FunctionDef)
- L44–48:4 `Reports.test_refuse_symlink_and_oversize` (FunctionDef)
- L49–55:4 `Reports.test_previous_no_relaunch` (FunctionDef)
- L56–59:4 `Reports.test_explorer_only_directory` (FunctionDef)
- L60–77:4 `Reports.test_http_origin_and_token` (FunctionDef)
- L65–69:8 `Reports.test_http_origin_and_token.req` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_reports_test_reports`
- L14 G01 `research_bce_executable_memory_bce_raca_reports_test_reports_reports`
- L29 G01 `research_bce_executable_memory_bce_raca_reports_test_reports_reports_a`
- L15 G01 `research_bce_executable_memory_bce_raca_reports_test_reports_reports_setup`
- L28 G01 `research_bce_executable_memory_bce_raca_reports_test_reports_reports_teardown`
- L30 G01 `research_bce_executable_memory_bce_raca_reports_test_reports_reports_test_exact_json_and_path`
- L56 G01 `research_bce_executable_memory_bce_raca_reports_test_reports_reports_test_explorer_only_directory`
- L60 G01 `research_bce_executable_memory_bce_raca_reports_test_reports_reports_test_http_origin_and_token`
- L65 G01 `research_bce_executable_memory_bce_raca_reports_test_reports_reports_test_http_origin_and_token_req`
- L35 G01 `research_bce_executable_memory_bce_raca_reports_test_reports_reports_test_log_and_tail`
- L49 G01 `research_bce_executable_memory_bce_raca_reports_test_reports_reports_test_previous_no_relaunch`
- L39 G01 `research_bce_executable_memory_bce_raca_reports_test_reports_reports_test_refuse_arbitrary_scope_action_and_path`
- L44 G01 `research_bce_executable_memory_bce_raca_reports_test_reports_reports_test_refuse_symlink_and_oversize`

## research/bce-executable-memory/BCE-RACA/dev010r2_generate.js

- L2–33:0 `corpus` (function_declaration)
- L5–5:48 `corpus.gcd` (arrow_function)
- L6–6:9 `corpus.f` (arrow_function)
- L7–7:13 `corpus.parse` (arrow_function)
- L7–7:71 `corpus.str` (arrow_function)
- L8–8:10 `corpus.op` (arrow_function)
- L9–9:9 `corpus.F` (arrow_function)
- L11–11:13 `corpus.shape` (arrow_function)
- L14–14:1 `corpus.contract` (function_declaration)
- L14–14:58 `corpus.contract.<callback@14:58>` (arrow_function)
- L15–15:1 `corpus.shapeKey` (function_declaration)
- L15–15:69 `corpus.shapeKey.<callback@15:69>` (arrow_function)
- L16–16:302 `corpus.<callback@16:302>` (arrow_function)
- L18–18:121 `corpus.rand` (arrow_function)
- L19–28:1 `corpus.add` (function_declaration)
- L21–21:192 `corpus.add.<callback@21:192>` (arrow_function)
- L23–23:13 `corpus.add.value` (arrow_function)
- L23–23:56 `corpus.add.value.<callback@23:56>` (arrow_function)
- L24–24:106 `corpus.add.<callback@24:106>` (arrow_function)
- L29–29:18 `corpus.<callback@29:18>` (arrow_function)
- L1 G01 `research_bce_executable_memory_bce_raca_dev010r2_generate`
- L2 G01 `research_bce_executable_memory_bce_raca_dev010r2_generate_corpus`
- L19 G01 `research_bce_executable_memory_bce_raca_dev010r2_generate_corpus_add`
- L14 G01 `research_bce_executable_memory_bce_raca_dev010r2_generate_corpus_contract`
- L15 G01 `research_bce_executable_memory_bce_raca_dev010r2_generate_corpus_shapekey`
- L1 G01 `research_bce_executable_memory_bce_raca_dev010r2_generate_schema`

## research/bce-executable-memory/BCE-RACA/executable_catalog.py

- L4–14:0 `capture` (FunctionDef)
- L16–20:0 `load` (FunctionDef)
- L22–32:0 `refine` (FunctionDef)
- L34–39:0 `route` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_executable_catalog`
- L4 G01 `research_bce_executable_memory_bce_raca_executable_catalog_capture`
- L16 G01 `research_bce_executable_memory_bce_raca_executable_catalog_load`
- L1 G01 `research_bce_executable_memory_bce_raca_executable_catalog_rationale_1`
- L23 G01 `research_bce_executable_memory_bce_raca_executable_catalog_rationale_23`
- L22 G01 `research_bce_executable_memory_bce_raca_executable_catalog_refine`
- L34 G01 `research_bce_executable_memory_bce_raca_executable_catalog_route`

## research/bce-executable-memory/BCE-RACA/qualify_dag_r1.py

- L15–16:0 `need` (FunctionDef)
- L17–18:0 `native_id` (FunctionDef)
- L19–20:0 `adapted` (FunctionDef)
- L21–37:0 `read` (FunctionDef)
- L26–26:4 `read.typed` (FunctionDef)
- L27–27:4 `read.vectors` (FunctionDef)
- L38–88:0 `worker_call` (FunctionDef)
- L48–50:4 `worker_call.pump` (FunctionDef)
- L89–97:0 `load_state` (FunctionDef)
- L98–126:0 `controls` (FunctionDef)
- L127–232:0 `run` (FunctionDef)
- L139–140:4 `run.campaign_limit` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_qualify_dag_r1`
- L19 G01 `research_bce_executable_memory_bce_raca_qualify_dag_r1_adapted`
- L98 G01 `research_bce_executable_memory_bce_raca_qualify_dag_r1_controls`
- L89 G01 `research_bce_executable_memory_bce_raca_qualify_dag_r1_load_state`
- L17 G01 `research_bce_executable_memory_bce_raca_qualify_dag_r1_native_id`
- L15 G01 `research_bce_executable_memory_bce_raca_qualify_dag_r1_need`
- L1 G01 `research_bce_executable_memory_bce_raca_qualify_dag_r1_rationale_1`
- L21 G01 `research_bce_executable_memory_bce_raca_qualify_dag_r1_read`
- L26 G01 `research_bce_executable_memory_bce_raca_qualify_dag_r1_read_typed`
- L27 G01 `research_bce_executable_memory_bce_raca_qualify_dag_r1_read_vectors`
- L127 G01 `research_bce_executable_memory_bce_raca_qualify_dag_r1_run`
- L139 G01 `research_bce_executable_memory_bce_raca_qualify_dag_r1_run_campaign_limit`
- L38 G01 `research_bce_executable_memory_bce_raca_qualify_dag_r1_worker_call`
- L48 G01 `research_bce_executable_memory_bce_raca_qualify_dag_r1_worker_call_pump`

## research/bce-executable-memory/BCE-RACA/qualify_executable_ci.py

- L18–20:0 `check` (FunctionDef)
- L22–24:0 `gitsha` (FunctionDef)
- L26–27:0 `sha` (FunctionDef)
- L29–30:0 `emit` (FunctionDef)
- L32–113:0 `main` (FunctionDef)
- L41–51:4 `main.run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_qualify_executable_ci`
- L18 G01 `research_bce_executable_memory_bce_raca_qualify_executable_ci_check`
- L29 G01 `research_bce_executable_memory_bce_raca_qualify_executable_ci_emit`
- L22 G01 `research_bce_executable_memory_bce_raca_qualify_executable_ci_gitsha`
- L32 G01 `research_bce_executable_memory_bce_raca_qualify_executable_ci_main`
- L41 G01 `research_bce_executable_memory_bce_raca_qualify_executable_ci_main_run`
- L1 G01 `research_bce_executable_memory_bce_raca_qualify_executable_ci_rationale_1`
- L26 G01 `research_bce_executable_memory_bce_raca_qualify_executable_ci_sha`

## research/bce-executable-memory/BCE-SDM-002/windows-build-private-delivery.yml.in


## research/bce-executable-memory/BCE-UCA-002C/verify.py

- L6–6:0 `oracle` (FunctionDef)
- L7–11:0 `read` (FunctionDef)
- L12–25:0 `proof` (FunctionDef)
- L14–14:1 `proof.out` (FunctionDef)
- L15–17:1 `proof.advance` (FunctionDef)
- L26–37:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_uca_002c_verify`
- L26 G01 `research_bce_executable_memory_bce_uca_002c_verify_main`
- L6 G01 `research_bce_executable_memory_bce_uca_002c_verify_oracle`
- L12 G01 `research_bce_executable_memory_bce_uca_002c_verify_proof`
- L15 G01 `research_bce_executable_memory_bce_uca_002c_verify_proof_advance`
- L14 G01 `research_bce_executable_memory_bce_uca_002c_verify_proof_out`
- L1 G01 `research_bce_executable_memory_bce_uca_002c_verify_rationale_1`
- L7 G01 `research_bce_executable_memory_bce_uca_002c_verify_read`

## research/bce-executable-memory/BCE-UCA-003A-R1/converter.py

- L12–12:0 `canonical` (FunctionDef)
- L13–13:0 `sha` (FunctionDef)
- L14–26:0 `calc` (FunctionDef)
- L29–36:0 `prompt` (FunctionDef)
- L38–57:0 `fixtures` (FunctionDef)
- L59–67:0 `parse` (FunctionDef)
- L69–69:0 `visible` (FunctionDef)
- L70–73:0 `valid_observations` (FunctionDef)
- L75–77:0 `passes` (FunctionDef)
- L79–92:0 `select` (FunctionDef)
- L94–103:0 `qualify` (FunctionDef)
- L105–116:0 `evaluate` (FunctionDef)
- L118–143:0 `run` (FunctionDef)
- L122–122:4 `run.save` (FunctionDef)
- L124–124:4 `run.collect` (FunctionDef)
- L145–182:0 `local_teacher` (FunctionDef)
- L157–175:4 `local_teacher.observe` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter`
- L14 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_calc`
- L12 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_canonical`
- L105 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_evaluate`
- L38 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_fixtures`
- L145 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_local_teacher`
- L157 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_local_teacher_observe`
- L59 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_parse`
- L75 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_passes`
- L29 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_prompt`
- L94 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_qualify`
- L1 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_rationale_1`
- L118 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_run`
- L124 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_run_collect`
- L122 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_run_save`
- L79 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_select`
- L13 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_sha`
- L70 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_valid_observations`
- L69 G01 `research_bce_executable_memory_bce_uca_003a_r1_converter_visible`

## research/bce-executable-memory/BCL-MB1/registry.py

- L19–25:0 `require_new_cell` (FunctionDef)
- L27–163:0 `Store` (ClassDef)
- L29–33:4 `Store.__init__` (FunctionDef)
- L35–48:4 `Store.revision` (FunctionDef)
- L50–53:4 `Store.open` (FunctionDef)
- L55–79:4 `Store.publish` (FunctionDef)
- L81–89:4 `Store.registry` (FunctionDef)
- L91–115:4 `Store.preview_proposal` (FunctionDef)
- L117–137:4 `Store.commit_proposal` (FunctionDef)
- L139–158:4 `Store.consolidate` (FunctionDef)
- L160–163:4 `Store.restore` (FunctionDef)
- L165–170:0 `initialize_lab` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bcl_mb1_registry`
- L165 G01 `research_bce_executable_memory_bcl_mb1_registry_initialize_lab`
- L1 G01 `research_bce_executable_memory_bcl_mb1_registry_rationale_1`
- L28 G01 `research_bce_executable_memory_bcl_mb1_registry_rationale_28`
- L19 G01 `research_bce_executable_memory_bcl_mb1_registry_require_new_cell`
- L27 G01 `research_bce_executable_memory_bcl_mb1_registry_store`
- L117 G01 `research_bce_executable_memory_bcl_mb1_registry_store_commit_proposal`
- L139 G01 `research_bce_executable_memory_bcl_mb1_registry_store_consolidate`
- L29 G01 `research_bce_executable_memory_bcl_mb1_registry_store_init`
- L50 G01 `research_bce_executable_memory_bcl_mb1_registry_store_open`
- L91 G01 `research_bce_executable_memory_bcl_mb1_registry_store_preview_proposal`
- L55 G01 `research_bce_executable_memory_bcl_mb1_registry_store_publish`
- L81 G01 `research_bce_executable_memory_bcl_mb1_registry_store_registry`
- L160 G01 `research_bce_executable_memory_bcl_mb1_registry_store_restore`
- L35 G01 `research_bce_executable_memory_bcl_mb1_registry_store_revision`

## research/bce-executable-memory/BCL-MB3/qualify.py

- L23–75:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bcl_mb3_qualify`
- L23 G01 `research_bce_executable_memory_bcl_mb3_qualify_main`
- L1 G01 `research_bce_executable_memory_bcl_mb3_qualify_rationale_1`

## research/bce-executable-memory/BCL-MB4/development.py

- L6–63:0 `fixture` (FunctionDef)
- L15–32:4 `fixture.case` (FunctionDef)
- L66–81:0 `write_fixture` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bcl_mb4_development`
- L6 G01 `research_bce_executable_memory_bcl_mb4_development_fixture`
- L15 G01 `research_bce_executable_memory_bcl_mb4_development_fixture_case`
- L1 G01 `research_bce_executable_memory_bcl_mb4_development_rationale_1`
- L66 G01 `research_bce_executable_memory_bcl_mb4_development_write_fixture`

## research/bce-executable-memory/BCL-MB4/protocol.py

- L29–31:0 `require` (FunctionDef)
- L34–35:0 `canonical` (FunctionDef)
- L38–39:0 `sha` (FunctionDef)
- L42–44:0 `file_sha` (FunctionDef)
- L47–48:0 `ordinary` (FunctionDef)
- L51–56:0 `raw_file` (FunctionDef)
- L59–60:0 `exact_fields` (FunctionDef)
- L63–65:0 `text` (FunctionDef)
- L68–69:0 `valid_sha` (FunctionDef)
- L72–99:0 `strict` (FunctionDef)
- L75–80:4 `strict.object_pairs` (FunctionDef)
- L82–83:4 `strict.nonfinite` (FunctionDef)
- L102–103:0 `json_file` (FunctionDef)
- L106–108:0 `write_json` (FunctionDef)
- L111–123:0 `read_lines` (FunctionDef)
- L126–128:0 `eligibility` (FunctionDef)
- L131–133:0 `atom` (FunctionDef)
- L136–170:0 `ops` (FunctionDef)
- L173–204:0 `statement` (FunctionDef)
- L207–218:0 `learning` (FunctionDef)
- L221–240:0 `gold` (FunctionDef)
- L243–247:0 `matches` (FunctionDef)
- L250–259:0 `validate_case_set` (FunctionDef)
- L262–282:0 `input_seal` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bcl_mb4_protocol`
- L131 G01 `research_bce_executable_memory_bcl_mb4_protocol_atom`
- L34 G01 `research_bce_executable_memory_bcl_mb4_protocol_canonical`
- L126 G01 `research_bce_executable_memory_bcl_mb4_protocol_eligibility`
- L59 G01 `research_bce_executable_memory_bcl_mb4_protocol_exact_fields`
- L42 G01 `research_bce_executable_memory_bcl_mb4_protocol_file_sha`
- L221 G01 `research_bce_executable_memory_bcl_mb4_protocol_gold`
- L262 G01 `research_bce_executable_memory_bcl_mb4_protocol_input_seal`
- L102 G01 `research_bce_executable_memory_bcl_mb4_protocol_json_file`
- L207 G01 `research_bce_executable_memory_bcl_mb4_protocol_learning`
- L243 G01 `research_bce_executable_memory_bcl_mb4_protocol_matches`
- L136 G01 `research_bce_executable_memory_bcl_mb4_protocol_ops`
- L47 G01 `research_bce_executable_memory_bcl_mb4_protocol_ordinary`
- L1 G01 `research_bce_executable_memory_bcl_mb4_protocol_rationale_1`
- L51 G01 `research_bce_executable_memory_bcl_mb4_protocol_raw_file`
- L111 G01 `research_bce_executable_memory_bcl_mb4_protocol_read_lines`
- L29 G01 `research_bce_executable_memory_bcl_mb4_protocol_require`
- L38 G01 `research_bce_executable_memory_bcl_mb4_protocol_sha`
- L173 G01 `research_bce_executable_memory_bcl_mb4_protocol_statement`
- L72 G01 `research_bce_executable_memory_bcl_mb4_protocol_strict`
- L82 G01 `research_bce_executable_memory_bcl_mb4_protocol_strict_nonfinite`
- L75 G01 `research_bce_executable_memory_bcl_mb4_protocol_strict_object_pairs`
- L63 G01 `research_bce_executable_memory_bcl_mb4_protocol_text`
- L68 G01 `research_bce_executable_memory_bcl_mb4_protocol_valid_sha`
- L250 G01 `research_bce_executable_memory_bcl_mb4_protocol_validate_case_set`
- L106 G01 `research_bce_executable_memory_bcl_mb4_protocol_write_json`

## research/bce-executable-memory/BCL-MB5/common.py

- L28–29:0 `millis` (FunctionDef)
- L32–35:0 `identity` (FunctionDef)
- L38–50:0 `typed` (FunctionDef)
- L53–64:0 `fixture_body` (FunctionDef)
- L67–77:0 `fresh_readback` (FunctionDef)
- L80–99:0 `Controls` (ClassDef)
- L81–82:4 `Controls.__init__` (FunctionDef)
- L84–86:4 `Controls.check` (FunctionDef)
- L88–96:4 `Controls.deny` (FunctionDef)
- L98–99:4 `Controls.report` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bcl_mb5_common`
- L80 G01 `research_bce_executable_memory_bcl_mb5_common_controls`
- L84 G01 `research_bce_executable_memory_bcl_mb5_common_controls_check`
- L88 G01 `research_bce_executable_memory_bcl_mb5_common_controls_deny`
- L81 G01 `research_bce_executable_memory_bcl_mb5_common_controls_init`
- L98 G01 `research_bce_executable_memory_bcl_mb5_common_controls_report`
- L53 G01 `research_bce_executable_memory_bcl_mb5_common_fixture_body`
- L67 G01 `research_bce_executable_memory_bcl_mb5_common_fresh_readback`
- L32 G01 `research_bce_executable_memory_bcl_mb5_common_identity`
- L28 G01 `research_bce_executable_memory_bcl_mb5_common_millis`
- L1 G01 `research_bce_executable_memory_bcl_mb5_common_rationale_1`
- L54 G01 `research_bce_executable_memory_bcl_mb5_common_rationale_54`
- L38 G01 `research_bce_executable_memory_bcl_mb5_common_typed`

## research/bce-executable-memory/experiments/bce5_experiment.py

- L13–24:0 `Address` (ClassDef)
- L16–18:4 `Address.__post_init__` (FunctionDef)
- L19–21:4 `Address.child` (FunctionDef)
- L22–24:4 `Address.parent` (FunctionDef)
- L27–37:0 `Gate` (ClassDef)
- L31–33:4 `Gate.__post_init__` (FunctionDef)
- L34–37:4 `Gate.evaluate` (FunctionDef)
- L39–58:0 `Spark` (ClassDef)
- L40–45:4 `Spark.__init__` (FunctionDef)
- L46–58:4 `Spark.run` (FunctionDef)
- L60–70:0 `induce` (FunctionDef)
- L72–84:0 `circuit` (FunctionDef)
- L86–92:0 `run_add` (FunctionDef)
- L94–108:0 `bundle` (FunctionDef)
- L110–111:0 `rank` (FunctionDef)
- L113–124:0 `hdc_trial` (FunctionDef)
- L126–148:0 `shard_trial` (FunctionDef)
- L150–201:0 `main` (FunctionDef)
- L177–181:8 `main.time_fn` (FunctionDef)
- L1 G01 `research_bce_executable_memory_experiments_bce5_experiment`
- L13 G01 `research_bce_executable_memory_experiments_bce5_experiment_address`
- L19 G01 `research_bce_executable_memory_experiments_bce5_experiment_address_child`
- L22 G01 `research_bce_executable_memory_experiments_bce5_experiment_address_parent`
- L16 G01 `research_bce_executable_memory_experiments_bce5_experiment_address_post_init`
- L94 G01 `research_bce_executable_memory_experiments_bce5_experiment_bundle`
- L72 G01 `research_bce_executable_memory_experiments_bce5_experiment_circuit`
- L27 G01 `research_bce_executable_memory_experiments_bce5_experiment_gate`
- L34 G01 `research_bce_executable_memory_experiments_bce5_experiment_gate_evaluate`
- L31 G01 `research_bce_executable_memory_experiments_bce5_experiment_gate_post_init`
- L113 G01 `research_bce_executable_memory_experiments_bce5_experiment_hdc_trial`
- L60 G01 `research_bce_executable_memory_experiments_bce5_experiment_induce`
- L150 G01 `research_bce_executable_memory_experiments_bce5_experiment_main`
- L177 G01 `research_bce_executable_memory_experiments_bce5_experiment_main_time_fn`
- L110 G01 `research_bce_executable_memory_experiments_bce5_experiment_rank`
- L1 G01 `research_bce_executable_memory_experiments_bce5_experiment_rationale_1`
- L61 G01 `research_bce_executable_memory_experiments_bce5_experiment_rationale_61`
- L95 G01 `research_bce_executable_memory_experiments_bce5_experiment_rationale_95`
- L86 G01 `research_bce_executable_memory_experiments_bce5_experiment_run_add`
- L126 G01 `research_bce_executable_memory_experiments_bce5_experiment_shard_trial`
- L39 G01 `research_bce_executable_memory_experiments_bce5_experiment_spark`
- L40 G01 `research_bce_executable_memory_experiments_bce5_experiment_spark_init`
- L46 G01 `research_bce_executable_memory_experiments_bce5_experiment_spark_run`

## research/mb2-neural/c11/c11b_custody.py

- L9–10:0 `sha` (FunctionDef)
- L11–12:0 `require` (FunctionDef)
- L1 G01 `research_mb2_neural_c11_c11b_custody`
- L1 G01 `research_mb2_neural_c11_c11b_custody_rationale_1`
- L11 G01 `research_mb2_neural_c11_c11b_custody_require`
- L9 G01 `research_mb2_neural_c11_c11b_custody_sha`

## research/mb2-neural/c13/test_studio.py

- L7–42:0 `StudioTests` (ClassDef)
- L8–11:4 `StudioTests.setUp` (FunctionDef)
- L12–12:4 `StudioTests.tearDown` (FunctionDef)
- L13–14:4 `StudioTests.func` (FunctionDef)
- L15–18:4 `StudioTests.isolated` (FunctionDef)
- L19–24:4 `StudioTests.test_route_actual_function` (FunctionDef)
- L25–30:4 `StudioTests.test_picker_callback_cancel_and_select` (FunctionDef)
- L31–37:4 `StudioTests.test_cli_valid_and_refusal` (FunctionDef)
- L38–42:4 `StudioTests.test_existing_route_buttons_preserved` (FunctionDef)
- L1 G01 `research_mb2_neural_c13_test_studio`
- L1 G01 `research_mb2_neural_c13_test_studio_rationale_1`
- L7 G01 `research_mb2_neural_c13_test_studio_studiotests`
- L13 G01 `research_mb2_neural_c13_test_studio_studiotests_func`
- L15 G01 `research_mb2_neural_c13_test_studio_studiotests_isolated`
- L8 G01 `research_mb2_neural_c13_test_studio_studiotests_setup`
- L12 G01 `research_mb2_neural_c13_test_studio_studiotests_teardown`
- L31 G01 `research_mb2_neural_c13_test_studio_studiotests_test_cli_valid_and_refusal`
- L38 G01 `research_mb2_neural_c13_test_studio_studiotests_test_existing_route_buttons_preserved`
- L25 G01 `research_mb2_neural_c13_test_studio_studiotests_test_picker_callback_cancel_and_select`
- L19 G01 `research_mb2_neural_c13_test_studio_studiotests_test_route_actual_function`

## research/mb2-neural/c14/test_brain.py

- L9–112:0 `BrainTests` (ClassDef)
- L10–13:4 `BrainTests.setUp` (FunctionDef)
- L14–14:4 `BrainTests.tearDown` (FunctionDef)
- L15–24:4 `BrainTests.test_roundtrip` (FunctionDef)
- L25–32:4 `BrainTests.test_cancel_resume_determinism` (FunctionDef)
- L33–36:4 `BrainTests.test_tamper_refusal` (FunctionDef)
- L37–41:4 `BrainTests.test_no_overwrite` (FunctionDef)
- L42–44:4 `BrainTests.test_unsupported` (FunctionDef)
- L45–50:4 `BrainTests.test_safetensors` (FunctionDef)
- L51–59:4 `BrainTests.test_crash_tail_and_changed_source` (FunctionDef)
- L60–65:4 `BrainTests.test_corrupt_checkpoint_prefix` (FunctionDef)
- L66–73:4 `BrainTests.test_exact_nonzero_bytes_and_index` (FunctionDef)
- L74–78:4 `BrainTests.test_process_crash_resume` (FunctionDef)
- L79–85:4 `BrainTests.test_tamper_manifest_without_expected` (FunctionDef)
- L86–92:4 `BrainTests.test_stage_link_and_busy` (FunctionDef)
- L93–100:4 `BrainTests.test_safetensors_malformed` (FunctionDef)
- L101–112:4 `BrainTests.test_studio_dispatch_and_picker` (FunctionDef)
- L104–106:8 `BrainTests.test_studio_dispatch_and_picker.fn` (FunctionDef)
- L1 G01 `research_mb2_neural_c14_test_brain`
- L9 G01 `research_mb2_neural_c14_test_brain_braintests`
- L10 G01 `research_mb2_neural_c14_test_brain_braintests_setup`
- L14 G01 `research_mb2_neural_c14_test_brain_braintests_teardown`
- L25 G01 `research_mb2_neural_c14_test_brain_braintests_test_cancel_resume_determinism`
- L60 G01 `research_mb2_neural_c14_test_brain_braintests_test_corrupt_checkpoint_prefix`
- L51 G01 `research_mb2_neural_c14_test_brain_braintests_test_crash_tail_and_changed_source`
- L66 G01 `research_mb2_neural_c14_test_brain_braintests_test_exact_nonzero_bytes_and_index`
- L37 G01 `research_mb2_neural_c14_test_brain_braintests_test_no_overwrite`
- L74 G01 `research_mb2_neural_c14_test_brain_braintests_test_process_crash_resume`
- L15 G01 `research_mb2_neural_c14_test_brain_braintests_test_roundtrip`
- L45 G01 `research_mb2_neural_c14_test_brain_braintests_test_safetensors`
- L93 G01 `research_mb2_neural_c14_test_brain_braintests_test_safetensors_malformed`
- L86 G01 `research_mb2_neural_c14_test_brain_braintests_test_stage_link_and_busy`
- L101 G01 `research_mb2_neural_c14_test_brain_braintests_test_studio_dispatch_and_picker`
- L104 G01 `research_mb2_neural_c14_test_brain_braintests_test_studio_dispatch_and_picker_fn`
- L79 G01 `research_mb2_neural_c14_test_brain_braintests_test_tamper_manifest_without_expected`
- L33 G01 `research_mb2_neural_c14_test_brain_braintests_test_tamper_refusal`
- L42 G01 `research_mb2_neural_c14_test_brain_braintests_test_unsupported`

## research/mb2-neural/c16/test_generation.py

- L16–24:0 `ref_generate` (FunctionDef)
- L26–153:0 `GenerationTests` (ClassDef)
- L27–27:4 `GenerationTests.setUp` (FunctionDef)
- L28–28:4 `GenerationTests.tearDown` (FunctionDef)
- L29–32:4 `GenerationTests.make` (FunctionDef)
- L33–48:4 `GenerationTests.test_autoregressive` (FunctionDef)
- L49–55:4 `GenerationTests.test_cancel_and_reset` (FunctionDef)
- L56–61:4 `GenerationTests.test_context_limit` (FunctionDef)
- L62–69:4 `GenerationTests.test_refusals` (FunctionDef)
- L70–87:4 `GenerationTests.test_eos_and_special` (FunctionDef)
- L72–79:8 `GenerationTests.test_eos_and_special.Stub` (ClassDef)
- L75–75:12 `GenerationTests.test_eos_and_special.Stub.__enter__` (FunctionDef)
- L76–76:12 `GenerationTests.test_eos_and_special.Stub.__exit__` (FunctionDef)
- L77–78:12 `GenerationTests.test_eos_and_special.Stub.step` (FunctionDef)
- L79–79:12 `GenerationTests.test_eos_and_special.Stub.metrics` (FunctionDef)
- L88–108:4 `GenerationTests.test_actual_eos_and_tie` (FunctionDef)
- L109–139:4 `GenerationTests.test_fresh_isolated_process` (FunctionDef)
- L140–153:4 `GenerationTests.test_studio_dispatch` (FunctionDef)
- L1 G01 `research_mb2_neural_c16_test_generation`
- L26 G01 `research_mb2_neural_c16_test_generation_generationtests`
- L29 G01 `research_mb2_neural_c16_test_generation_generationtests_make`
- L27 G01 `research_mb2_neural_c16_test_generation_generationtests_setup`
- L28 G01 `research_mb2_neural_c16_test_generation_generationtests_teardown`
- L88 G01 `research_mb2_neural_c16_test_generation_generationtests_test_actual_eos_and_tie`
- L33 G01 `research_mb2_neural_c16_test_generation_generationtests_test_autoregressive`
- L49 G01 `research_mb2_neural_c16_test_generation_generationtests_test_cancel_and_reset`
- L56 G01 `research_mb2_neural_c16_test_generation_generationtests_test_context_limit`
- L70 G01 `research_mb2_neural_c16_test_generation_generationtests_test_eos_and_special`
- L75 G01 `research_mb2_neural_c16_test_generation_generationtests_test_eos_and_special_enter`
- L76 G01 `research_mb2_neural_c16_test_generation_generationtests_test_eos_and_special_exit`
- L79 G01 `research_mb2_neural_c16_test_generation_generationtests_test_eos_and_special_metrics`
- L77 G01 `research_mb2_neural_c16_test_generation_generationtests_test_eos_and_special_step`
- L109 G01 `research_mb2_neural_c16_test_generation_generationtests_test_fresh_isolated_process`
- L62 G01 `research_mb2_neural_c16_test_generation_generationtests_test_refusals`
- L140 G01 `research_mb2_neural_c16_test_generation_generationtests_test_studio_dispatch`
- L1 G01 `research_mb2_neural_c16_test_generation_rationale_1`
- L16 G01 `research_mb2_neural_c16_test_generation_ref_generate`

## research/mb2-neural/c17/qualify.py

- L13–15:0 `proc_io` (FunctionDef)
- L16–22:0 `proc_memory` (FunctionDef)
- L17–19:4 `proc_memory.fields` (FunctionDef)
- L23–33:0 `worker` (FunctionDef)
- L34–65:0 `main` (FunctionDef)
- L1 G01 `research_mb2_neural_c17_qualify`
- L34 G01 `research_mb2_neural_c17_qualify_main`
- L13 G01 `research_mb2_neural_c17_qualify_proc_io`
- L16 G01 `research_mb2_neural_c17_qualify_proc_memory`
- L17 G01 `research_mb2_neural_c17_qualify_proc_memory_fields`
- L1 G01 `research_mb2_neural_c17_qualify_rationale_1`
- L23 G01 `research_mb2_neural_c17_qualify_worker`

## research/mb2-neural/c18/fixture.py

- L2–16:0 `make_source` (FunctionDef)
- L5–7:4 `make_source.hinge` (FunctionDef)
- L17–20:0 `oracle` (FunctionDef)
- L1 G01 `research_mb2_neural_c18_fixture`
- L2 G01 `research_mb2_neural_c18_fixture_make_source`
- L5 G01 `research_mb2_neural_c18_fixture_make_source_hinge`
- L17 G01 `research_mb2_neural_c18_fixture_oracle`
- L1 G01 `research_mb2_neural_c18_fixture_rationale_1`

## research/mb2-neural/c18/test_progressive.py

- L11–63:0 `Tests` (ClassDef)
- L12–21:4 `Tests.test_progressive_and_ood` (FunctionDef)
- L22–28:4 `Tests.test_source_refusal_and_sham` (FunctionDef)
- L29–35:4 `Tests.test_forged_causal_and_missing_sham` (FunctionDef)
- L36–44:4 `Tests.test_tamper` (FunctionDef)
- L45–63:4 `Tests.test_studio` (FunctionDef)
- L1 G01 `research_mb2_neural_c18_test_progressive`
- L1 G01 `research_mb2_neural_c18_test_progressive_rationale_1`
- L11 G01 `research_mb2_neural_c18_test_progressive_tests`
- L29 G01 `research_mb2_neural_c18_test_progressive_tests_test_forged_causal_and_missing_sham`
- L12 G01 `research_mb2_neural_c18_test_progressive_tests_test_progressive_and_ood`
- L22 G01 `research_mb2_neural_c18_test_progressive_tests_test_source_refusal_and_sham`
- L45 G01 `research_mb2_neural_c18_test_progressive_tests_test_studio`
- L36 G01 `research_mb2_neural_c18_test_progressive_tests_test_tamper`

## research/mb2-neural/c21/internal-f32/numerical-execution/numeric_experiment.py

- L10–11:0 `req` (FunctionDef)
- L12–13:0 `sha` (FunctionDef)
- L14–15:0 `replace_exact` (FunctionDef)
- L35–47:0 `patch_runtime` (FunctionDef)
- L48–65:0 `load_trace` (FunctionDef)
- L66–66:0 `error` (FunctionDef)
- L67–83:0 `generic` (FunctionDef)
- L84–123:0 `worker` (FunctionDef)
- L96–100:12 `worker.obs` (FunctionDef)
- L124–146:0 `main` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_numeric_experiment`
- L66 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_numeric_experiment_error`
- L67 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_numeric_experiment_generic`
- L48 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_numeric_experiment_load_trace`
- L124 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_numeric_experiment_main`
- L35 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_numeric_experiment_patch_runtime`
- L1 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_numeric_experiment_rationale_1`
- L14 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_numeric_experiment_replace_exact`
- L10 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_numeric_experiment_req`
- L12 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_numeric_experiment_sha`
- L84 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_numeric_experiment_worker`
- L96 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_numeric_experiment_worker_obs`

## research/mb2-neural/c21/internal-f32/numerical-execution/reference_envelope.py

- L10–29:0 `main` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_reference_envelope`
- L10 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_reference_envelope_main`
- L1 G01 `research_mb2_neural_c21_internal_f32_numerical_execution_reference_envelope_rationale_1`

## research/mb2-neural/c21/internal-f32/root-cause/ux5_real.py

- L7–8:0 `require` (FunctionDef)
- L9–10:0 `digest` (FunctionDef)
- L11–14:0 `refuses` (FunctionDef)
- L15–33:0 `child` (FunctionDef)
- L34–41:0 `main` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_internal_f32_root_cause_ux5_real`
- L15 G01 `research_mb2_neural_c21_internal_f32_root_cause_ux5_real_child`
- L9 G01 `research_mb2_neural_c21_internal_f32_root_cause_ux5_real_digest`
- L34 G01 `research_mb2_neural_c21_internal_f32_root_cause_ux5_real_main`
- L1 G01 `research_mb2_neural_c21_internal_f32_root_cause_ux5_real_rationale_1`
- L11 G01 `research_mb2_neural_c21_internal_f32_root_cause_ux5_real_refuses`
- L7 G01 `research_mb2_neural_c21_internal_f32_root_cause_ux5_real_require`

## research/mb2-neural/c21/operator-kit/operational/campaign.py

- L10–16:0 `Deadline` (ClassDef)
- L11–13:4 `Deadline.__init__` (FunctionDef)
- L14–14:4 `Deadline.begin` (FunctionDef)
- L15–16:4 `Deadline.remaining` (FunctionDef)
- L17–42:0 `hidden_cases` (FunctionDef)
- L43–55:0 `plan` (FunctionDef)
- L56–58:0 `write` (FunctionDef)
- L59–61:0 `digest_file` (FunctionDef)
- L62–84:0 `run` (FunctionDef)
- L65–67:4 `run.limits` (FunctionDef)
- L85–88:0 `binding` (FunctionDef)
- L89–170:0 `main` (FunctionDef)
- L110–112:8 `main.git_read` (FunctionDef)
- L119–122:8 `main.check_deps` (FunctionDef)
- L133–135:12 `main.loader` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_operator_kit_operational_campaign`
- L85 G01 `research_mb2_neural_c21_operator_kit_operational_campaign_binding`
- L10 G01 `research_mb2_neural_c21_operator_kit_operational_campaign_deadline`
- L14 G01 `research_mb2_neural_c21_operator_kit_operational_campaign_deadline_begin`
- L11 G01 `research_mb2_neural_c21_operator_kit_operational_campaign_deadline_init`
- L15 G01 `research_mb2_neural_c21_operator_kit_operational_campaign_deadline_remaining`
- L59 G01 `research_mb2_neural_c21_operator_kit_operational_campaign_digest_file`
- L17 G01 `research_mb2_neural_c21_operator_kit_operational_campaign_hidden_cases`
- L89 G01 `research_mb2_neural_c21_operator_kit_operational_campaign_main`
- L119 G01 `research_mb2_neural_c21_operator_kit_operational_campaign_main_check_deps`
- L110 G01 `research_mb2_neural_c21_operator_kit_operational_campaign_main_git_read`
- L133 G01 `research_mb2_neural_c21_operator_kit_operational_campaign_main_loader`
- L43 G01 `research_mb2_neural_c21_operator_kit_operational_campaign_plan`
- L1 G01 `research_mb2_neural_c21_operator_kit_operational_campaign_rationale_1`
- L62 G01 `research_mb2_neural_c21_operator_kit_operational_campaign_run`
- L65 G01 `research_mb2_neural_c21_operator_kit_operational_campaign_run_limits`
- L56 G01 `research_mb2_neural_c21_operator_kit_operational_campaign_write`

## research/mb2-neural/c21/operator-kit/operational/guardian.cpp

- L1 G01 `research_mb2_neural_c21_operator_kit_operational_guardian`
- L11 G01 `research_mb2_neural_c21_operator_kit_operational_guardian_wmain`

## research/mb2-neural/c21/operator-kit/operational/test_guardian_root_cause.py

- L10–72:0 `RootCause` (ClassDef)
- L11–12:4 `RootCause.test_module_ascii_crlf` (FunctionDef)
- L13–15:4 `RootCause.test_module_duplicate_and_path_refusal` (FunctionDef)
- L16–18:4 `RootCause.test_module_empty_and_cap` (FunctionDef)
- L19–29:4 `RootCause.test_ledger_independent_after_failure` (FunctionDef)
- L22–22:12 `RootCause.test_ledger_independent_after_failure.bad` (FunctionDef)
- L30–34:4 `RootCause.test_ledger_no_retry_and_all_pass` (FunctionDef)
- L35–42:4 `RootCause.create_positive` (FunctionDef)
- L43–46:4 `RootCause.test_positive_exact_receipt` (FunctionDef)
- L47–52:4 `RootCause.test_positive_fail_on_missing_child_or_stage` (FunctionDef)
- L53–59:4 `RootCause.test_positive_fail_on_metrics_and_share_refusal` (FunctionDef)
- L60–72:4 `RootCause.test_native_source_invariants_not_runtime` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_operator_kit_operational_test_guardian_root_cause`
- L1 G01 `research_mb2_neural_c21_operator_kit_operational_test_guardian_root_cause_rationale_1`
- L10 G01 `research_mb2_neural_c21_operator_kit_operational_test_guardian_root_cause_rootcause`
- L35 G01 `research_mb2_neural_c21_operator_kit_operational_test_guardian_root_cause_rootcause_create_positive`
- L19 G01 `research_mb2_neural_c21_operator_kit_operational_test_guardian_root_cause_rootcause_test_ledger_independent_after_failure`
- L22 G01 `research_mb2_neural_c21_operator_kit_operational_test_guardian_root_cause_rootcause_test_ledger_independent_after_failure_bad`
- L30 G01 `research_mb2_neural_c21_operator_kit_operational_test_guardian_root_cause_rootcause_test_ledger_no_retry_and_all_pass`
- L11 G01 `research_mb2_neural_c21_operator_kit_operational_test_guardian_root_cause_rootcause_test_module_ascii_crlf`
- L13 G01 `research_mb2_neural_c21_operator_kit_operational_test_guardian_root_cause_rootcause_test_module_duplicate_and_path_refusal`
- L16 G01 `research_mb2_neural_c21_operator_kit_operational_test_guardian_root_cause_rootcause_test_module_empty_and_cap`
- L60 G01 `research_mb2_neural_c21_operator_kit_operational_test_guardian_root_cause_rootcause_test_native_source_invariants_not_runtime`
- L43 G01 `research_mb2_neural_c21_operator_kit_operational_test_guardian_root_cause_rootcause_test_positive_exact_receipt`
- L53 G01 `research_mb2_neural_c21_operator_kit_operational_test_guardian_root_cause_rootcause_test_positive_fail_on_metrics_and_share_refusal`
- L47 G01 `research_mb2_neural_c21_operator_kit_operational_test_guardian_root_cause_rootcause_test_positive_fail_on_missing_child_or_stage`

## research/mb2-neural/c21/operator-kit/operational/windows_campaign.py

- L9–81:0 `main` (FunctionDef)
- L29–31:8 `main.git_read` (FunctionDef)
- L40–41:8 `main.runtime_check` (FunctionDef)
- L45–49:8 `main.run` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_operator_kit_operational_windows_campaign`
- L9 G01 `research_mb2_neural_c21_operator_kit_operational_windows_campaign_main`
- L29 G01 `research_mb2_neural_c21_operator_kit_operational_windows_campaign_main_git_read`
- L45 G01 `research_mb2_neural_c21_operator_kit_operational_windows_campaign_main_run`
- L40 G01 `research_mb2_neural_c21_operator_kit_operational_windows_campaign_main_runtime_check`
- L1 G01 `research_mb2_neural_c21_operator_kit_operational_windows_campaign_rationale_1`

## research/mb2-neural/c21/operator-kit/synthetic/gguf.h

- L1 G01 `research_mb2_neural_c21_operator_kit_synthetic_gguf`
- L6 G01 `research_mb2_neural_c21_operator_kit_synthetic_gguf_gguf_context`
- L13 G01 `research_mb2_neural_c21_operator_kit_synthetic_gguf_gguf_find_key`
- L10 G01 `research_mb2_neural_c21_operator_kit_synthetic_gguf_gguf_free`
- L18 G01 `research_mb2_neural_c21_operator_kit_synthetic_gguf_gguf_get_kv_type`
- L12 G01 `research_mb2_neural_c21_operator_kit_synthetic_gguf_gguf_get_n_tensors`
- L19 G01 `research_mb2_neural_c21_operator_kit_synthetic_gguf_gguf_get_val_str`
- L20 G01 `research_mb2_neural_c21_operator_kit_synthetic_gguf_gguf_get_val_u32`
- L11 G01 `research_mb2_neural_c21_operator_kit_synthetic_gguf_gguf_get_version`
- L9 G01 `research_mb2_neural_c21_operator_kit_synthetic_gguf_gguf_init_from_file`
- L7 G01 `research_mb2_neural_c21_operator_kit_synthetic_gguf_gguf_init_params`
- L7 G01 `research_mb2_neural_c21_operator_kit_synthetic_gguf_gguf_init_params_ctx`
- L7 G01 `research_mb2_neural_c21_operator_kit_synthetic_gguf_gguf_init_params_no_alloc`
- L8 G01 `research_mb2_neural_c21_operator_kit_synthetic_gguf_gguf_type`
- L8 G01 `research_mb2_neural_c21_operator_kit_synthetic_gguf_gguf_type_gguf_type_string`
- L8 G01 `research_mb2_neural_c21_operator_kit_synthetic_gguf_gguf_type_gguf_type_uint32`

## research/mb2-neural/c21/operator-kit/test_operator_kit.py

- L8–8:0 `synthetic_case` (FunctionDef)
- L9–14:0 `synthetic_auth` (FunctionDef)
- L15–19:0 `synthetic_output` (FunctionDef)
- L20–102:0 `Controls` (ClassDef)
- L21–22:4 `Controls.setUp` (FunctionDef)
- L23–23:4 `Controls.authorize` (FunctionDef)
- L24–24:4 `Controls.check` (FunctionDef)
- L25–25:4 `Controls.test_synthetic_authority` (FunctionDef)
- L26–30:4 `Controls.test_no_o2` (FunctionDef)
- L31–33:4 `Controls.test_scope` (FunctionDef)
- L34–36:4 `Controls.test_wrong_case` (FunctionDef)
- L37–39:4 `Controls.test_hidden_not_required_and_not_accepted` (FunctionDef)
- L40–42:4 `Controls.test_wrong_evidence` (FunctionDef)
- L43–45:4 `Controls.test_wrong_kit` (FunctionDef)
- L46–48:4 `Controls.test_pin` (FunctionDef)
- L49–54:4 `Controls.test_case_api` (FunctionDef)
- L55–56:4 `Controls.test_duplicate_json` (FunctionDef)
- L57–57:4 `Controls.test_result` (FunctionDef)
- L58–60:4 `Controls.test_result_lengths` (FunctionDef)
- L61–63:4 `Controls.test_result_id` (FunctionDef)
- L64–66:4 `Controls.test_result_missing_piece` (FunctionDef)
- L67–69:4 `Controls.test_result_duplicate_byte` (FunctionDef)
- L70–72:4 `Controls.test_result_forward_refused` (FunctionDef)
- L73–76:4 `Controls.test_result_non_ascii_scope` (FunctionDef)
- L77–79:4 `Controls.test_result_wrong_attr` (FunctionDef)
- L80–82:4 `Controls.test_result_evidence_not_hidden` (FunctionDef)
- L83–90:4 `Controls.test_private_read` (FunctionDef)
- L91–94:4 `Controls.test_windows_refusal_before_read` (FunctionDef)
- L95–100:4 `Controls.test_preflight_has_no_private_fields` (FunctionDef)
- L101–102:4 `Controls.test_build_not_fabricated` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit`
- L20 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls`
- L23 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_authorize`
- L24 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_check`
- L21 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_setup`
- L101 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_build_not_fabricated`
- L49 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_case_api`
- L55 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_duplicate_json`
- L37 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_hidden_not_required_and_not_accepted`
- L26 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_no_o2`
- L46 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_pin`
- L95 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_preflight_has_no_private_fields`
- L83 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_private_read`
- L57 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_result`
- L67 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_result_duplicate_byte`
- L80 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_result_evidence_not_hidden`
- L70 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_result_forward_refused`
- L61 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_result_id`
- L58 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_result_lengths`
- L64 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_result_missing_piece`
- L73 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_result_non_ascii_scope`
- L77 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_result_wrong_attr`
- L31 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_scope`
- L25 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_synthetic_authority`
- L91 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_windows_refusal_before_read`
- L34 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_wrong_case`
- L40 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_wrong_evidence`
- L43 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_controls_test_wrong_kit`
- L1 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_rationale_1`
- L9 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_synthetic_auth`
- L8 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_synthetic_case`
- L15 G01 `research_mb2_neural_c21_operator_kit_test_operator_kit_synthetic_output`

## research/mb2-neural/c21/operator-kit/test_readiness.py

- L15–54:0 `Readiness` (ClassDef)
- L17–19:4 `Readiness.setUpClass` (FunctionDef)
- L20–23:4 `Readiness.test_exact_archives` (FunctionDef)
- L24–27:4 `Readiness.test_truncated_or_tampered_archive` (FunctionDef)
- L28–30:4 `Readiness.test_wrong_platform` (FunctionDef)
- L31–36:4 `Readiness.test_extra_member_refused_even_with_changed_outer_digest` (FunctionDef)
- L37–43:4 `Readiness.test_corrected_identity_and_old_rejected` (FunctionDef)
- L44–48:4 `Readiness.test_corrected_draft_still_not_executable` (FunctionDef)
- L49–50:4 `Readiness.test_public_pin_mismatch` (FunctionDef)
- L51–54:4 `Readiness.test_archive_receipt_mismatch` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_operator_kit_test_readiness`
- L1 G01 `research_mb2_neural_c21_operator_kit_test_readiness_rationale_1`
- L15 G01 `research_mb2_neural_c21_operator_kit_test_readiness_readiness`
- L17 G01 `research_mb2_neural_c21_operator_kit_test_readiness_readiness_setupclass`
- L51 G01 `research_mb2_neural_c21_operator_kit_test_readiness_readiness_test_archive_receipt_mismatch`
- L44 G01 `research_mb2_neural_c21_operator_kit_test_readiness_readiness_test_corrected_draft_still_not_executable`
- L37 G01 `research_mb2_neural_c21_operator_kit_test_readiness_readiness_test_corrected_identity_and_old_rejected`
- L20 G01 `research_mb2_neural_c21_operator_kit_test_readiness_readiness_test_exact_archives`
- L31 G01 `research_mb2_neural_c21_operator_kit_test_readiness_readiness_test_extra_member_refused_even_with_changed_outer_digest`
- L49 G01 `research_mb2_neural_c21_operator_kit_test_readiness_readiness_test_public_pin_mismatch`
- L24 G01 `research_mb2_neural_c21_operator_kit_test_readiness_readiness_test_truncated_or_tampered_archive`
- L28 G01 `research_mb2_neural_c21_operator_kit_test_readiness_readiness_test_wrong_platform`

## research/mb2-neural/c21/reference-capture/test_core.cpp

- L1 G01 `research_mb2_neural_c21_reference_capture_test_core`
- L4 G01 `research_mb2_neural_c21_reference_capture_test_core_main`

## research/mb2-neural/c25/ar09b-windows-package.yml.in


## research/mb2-neural/c25/assembly.py

- L28–35:0 `scope_module` (FunctionDef)
- L38–61:0 `recipe` (FunctionDef)
- L64–74:0 `allowed_file` (FunctionDef)
- L77–87:0 `check_native_payload` (FunctionDef)
- L89–91:0 `check_scope` (FunctionDef)
- L94–116:0 `seal_payload` (FunctionDef)
- L119–127:0 `verify_payload` (FunctionDef)
- L130–132:0 `read_limited` (FunctionDef)
- L135–155:0 `verify_candidate` (FunctionDef)
- L158–185:0 `assemble` (FunctionDef)
- L189–212:0 `attach_arena_installer` (FunctionDef)
- L215–284:0 `attach_arena_application` (FunctionDef)
- L1 G01 `research_mb2_neural_c25_assembly`
- L64 G01 `research_mb2_neural_c25_assembly_allowed_file`
- L158 G01 `research_mb2_neural_c25_assembly_assemble`
- L215 G01 `research_mb2_neural_c25_assembly_attach_arena_application`
- L189 G01 `research_mb2_neural_c25_assembly_attach_arena_installer`
- L77 G01 `research_mb2_neural_c25_assembly_check_native_payload`
- L89 G01 `research_mb2_neural_c25_assembly_check_scope`
- L1 G01 `research_mb2_neural_c25_assembly_rationale_1`
- L159 G01 `research_mb2_neural_c25_assembly_rationale_159`
- L190 G01 `research_mb2_neural_c25_assembly_rationale_190`
- L216 G01 `research_mb2_neural_c25_assembly_rationale_216`
- L39 G01 `research_mb2_neural_c25_assembly_rationale_39`
- L95 G01 `research_mb2_neural_c25_assembly_rationale_95`
- L130 G01 `research_mb2_neural_c25_assembly_read_limited`
- L38 G01 `research_mb2_neural_c25_assembly_recipe`
- L28 G01 `research_mb2_neural_c25_assembly_scope_module`
- L94 G01 `research_mb2_neural_c25_assembly_seal_payload`
- L135 G01 `research_mb2_neural_c25_assembly_verify_candidate`
- L119 G01 `research_mb2_neural_c25_assembly_verify_payload`

## research/mb2-neural/c25/b03-reviewed-distribution.yml.in


## research/mb2-neural/c25/distribution_entry.py

- L29–44:0 `dispatch` (FunctionDef)
- L47–50:0 `approvals` (FunctionDef)
- L53–59:0 `read_limited` (FunctionDef)
- L62–78:0 `verify_provenance` (FunctionDef)
- L81–85:0 `verify_gate_runtime` (FunctionDef)
- L88–100:0 `staged_root` (FunctionDef)
- L103–109:0 `verify_checkout` (FunctionDef)
- L112–125:0 `reviewed_stage` (FunctionDef)
- L128–168:0 `execute` (FunctionDef)
- L171–186:0 `main` (FunctionDef)
- L1 G01 `research_mb2_neural_c25_distribution_entry`
- L47 G01 `research_mb2_neural_c25_distribution_entry_approvals`
- L29 G01 `research_mb2_neural_c25_distribution_entry_dispatch`
- L128 G01 `research_mb2_neural_c25_distribution_entry_execute`
- L171 G01 `research_mb2_neural_c25_distribution_entry_main`
- L1 G01 `research_mb2_neural_c25_distribution_entry_rationale_1`
- L129 G01 `research_mb2_neural_c25_distribution_entry_rationale_129`
- L30 G01 `research_mb2_neural_c25_distribution_entry_rationale_30`
- L53 G01 `research_mb2_neural_c25_distribution_entry_read_limited`
- L112 G01 `research_mb2_neural_c25_distribution_entry_reviewed_stage`
- L88 G01 `research_mb2_neural_c25_distribution_entry_staged_root`
- L103 G01 `research_mb2_neural_c25_distribution_entry_verify_checkout`
- L81 G01 `research_mb2_neural_c25_distribution_entry_verify_gate_runtime`
- L62 G01 `research_mb2_neural_c25_distribution_entry_verify_provenance`

## research/mb2-neural/c25/test_build_governance.py

- L10–69:0 `Gate` (ClassDef)
- L11–23:4 `Gate.setUp` (FunctionDef)
- L24–26:4 `Gate.git` (FunctionDef)
- L27–28:4 `Gate.raw` (FunctionDef)
- L29–32:4 `Gate.evidence` (FunctionDef)
- L33–38:4 `Gate.test_inert_exact_reviewed_recipe` (FunctionDef)
- L39–49:4 `Gate.test_deny_unreviewed_dirty_wrong_event_and_tampered_inputs` (FunctionDef)
- L50–69:4 `Gate.test_failed_or_unbound_required_gate_blocks_assembly` (FunctionDef)
- L52–55:8 `Gate.test_failed_or_unbound_required_gate_blocks_assembly.run` (FunctionDef)
- L1 G01 `research_mb2_neural_c25_test_build_governance`
- L10 G01 `research_mb2_neural_c25_test_build_governance_gate`
- L29 G01 `research_mb2_neural_c25_test_build_governance_gate_evidence`
- L24 G01 `research_mb2_neural_c25_test_build_governance_gate_git`
- L27 G01 `research_mb2_neural_c25_test_build_governance_gate_raw`
- L11 G01 `research_mb2_neural_c25_test_build_governance_gate_setup`
- L39 G01 `research_mb2_neural_c25_test_build_governance_gate_test_deny_unreviewed_dirty_wrong_event_and_tampered_inputs`
- L50 G01 `research_mb2_neural_c25_test_build_governance_gate_test_failed_or_unbound_required_gate_blocks_assembly`
- L52 G01 `research_mb2_neural_c25_test_build_governance_gate_test_failed_or_unbound_required_gate_blocks_assembly_run`
- L33 G01 `research_mb2_neural_c25_test_build_governance_gate_test_inert_exact_reviewed_recipe`
- L1 G01 `research_mb2_neural_c25_test_build_governance_rationale_1`

## research/mb2-neural/c25/test_distribution_entry.py

- L14–182:0 `Distribution` (ClassDef)
- L15–64:4 `Distribution.setUp` (FunctionDef)
- L66–69:4 `Distribution.write` (FunctionDef)
- L71–75:4 `Distribution.git` (FunctionDef)
- L77–97:4 `Distribution.test_inert_dispatch_config_and_fixed_context` (FunctionDef)
- L99–106:4 `Distribution.test_readonly_preflight_reuses_real_review_gates` (FunctionDef)
- L108–123:4 `Distribution.test_provenance_and_approval_mismatch_refuse_before_assembly` (FunctionDef)
- L125–136:4 `Distribution.test_required_evidence_bytes_gate_and_preserve_unknown_stage` (FunctionDef)
- L138–161:4 `Distribution.test_hidden_checkout_and_failed_readback_are_not_admitted` (FunctionDef)
- L150–152:8 `Distribution.test_hidden_checkout_and_failed_readback_are_not_admitted.simulated_assembly` (FunctionDef)
- L164–182:4 `Distribution.test_single_reviewed_handoff_and_create_only_custody_receipt` (FunctionDef)
- L166–168:8 `Distribution.test_single_reviewed_handoff_and_create_only_custody_receipt.simulated_assembly` (FunctionDef)
- L1 G01 `research_mb2_neural_c25_test_distribution_entry`
- L14 G01 `research_mb2_neural_c25_test_distribution_entry_distribution`
- L71 G01 `research_mb2_neural_c25_test_distribution_entry_distribution_git`
- L15 G01 `research_mb2_neural_c25_test_distribution_entry_distribution_setup`
- L138 G01 `research_mb2_neural_c25_test_distribution_entry_distribution_test_hidden_checkout_and_failed_readback_are_not_admitted`
- L150 G01 `research_mb2_neural_c25_test_distribution_entry_distribution_test_hidden_checkout_and_failed_readback_are_not_admitted_simulated_assembly`
- L77 G01 `research_mb2_neural_c25_test_distribution_entry_distribution_test_inert_dispatch_config_and_fixed_context`
- L108 G01 `research_mb2_neural_c25_test_distribution_entry_distribution_test_provenance_and_approval_mismatch_refuse_before_assembly`
- L99 G01 `research_mb2_neural_c25_test_distribution_entry_distribution_test_readonly_preflight_reuses_real_review_gates`
- L125 G01 `research_mb2_neural_c25_test_distribution_entry_distribution_test_required_evidence_bytes_gate_and_preserve_unknown_stage`
- L164 G01 `research_mb2_neural_c25_test_distribution_entry_distribution_test_single_reviewed_handoff_and_create_only_custody_receipt`
- L166 G01 `research_mb2_neural_c25_test_distribution_entry_distribution_test_single_reviewed_handoff_and_create_only_custody_receipt_simulated_assembly`
- L66 G01 `research_mb2_neural_c25_test_distribution_entry_distribution_write`
- L1 G01 `research_mb2_neural_c25_test_distribution_entry_rationale_1`

## research/mb2-neural/c25/test_installed_converter.py

- L14–77:0 `InstalledScope` (ClassDef)
- L15–33:4 `InstalledScope.test_explicit_scope_layout_and_manifest_tamper` (FunctionDef)
- L34–47:4 `InstalledScope.test_runtime_filename_admission_preserves_c25_boundaries` (FunctionDef)
- L49–70:4 `InstalledScope.test_shortcut_process_caches_outside_immutable_payload` (FunctionDef)
- L56–65:12 `InstalledScope.test_shortcut_process_caches_outside_immutable_payload.run` (FunctionDef)
- L72–77:4 `InstalledScope.test_legacy_scope_not_admitted` (FunctionDef)
- L1 G01 `research_mb2_neural_c25_test_installed_converter`
- L14 G01 `research_mb2_neural_c25_test_installed_converter_installedscope`
- L15 G01 `research_mb2_neural_c25_test_installed_converter_installedscope_test_explicit_scope_layout_and_manifest_tamper`
- L72 G01 `research_mb2_neural_c25_test_installed_converter_installedscope_test_legacy_scope_not_admitted`
- L34 G01 `research_mb2_neural_c25_test_installed_converter_installedscope_test_runtime_filename_admission_preserves_c25_boundaries`
- L49 G01 `research_mb2_neural_c25_test_installed_converter_installedscope_test_shortcut_process_caches_outside_immutable_payload`
- L56 G01 `research_mb2_neural_c25_test_installed_converter_installedscope_test_shortcut_process_caches_outside_immutable_payload_run`
- L1 G01 `research_mb2_neural_c25_test_installed_converter_rationale_1`

## research/mb2-neural/c25/test_native_admission.py

- L17–147:0 `Admission` (ClassDef)
- L18–41:4 `Admission.setUp` (FunctionDef)
- L43–63:4 `Admission.write_fixture` (FunctionDef)
- L65–68:4 `Admission.test_existing_runner_receipt_without_claiming_custody` (FunctionDef)
- L70–87:4 `Admission.test_reviewed_binding_is_not_admission` (FunctionDef)
- L89–92:4 `Admission.test_missing_and_wrong_independent_digest` (FunctionDef)
- L94–101:4 `Admission.test_changed_binary_and_missing_custody` (FunctionDef)
- L103–106:4 `Admission.test_link_refused` (FunctionDef)
- L108–112:4 `Admission.test_wrong_parity_even_with_consistent_binding` (FunctionDef)
- L114–120:4 `Admission.test_rights_and_custody_hold` (FunctionDef)
- L122–135:4 `Admission.test_exact_manifest_binding_and_tamper` (FunctionDef)
- L137–147:4 `Admission.test_manifest_extra_native_file_denied` (FunctionDef)
- L1 G01 `research_mb2_neural_c25_test_native_admission`
- L17 G01 `research_mb2_neural_c25_test_native_admission_admission`
- L18 G01 `research_mb2_neural_c25_test_native_admission_admission_setup`
- L94 G01 `research_mb2_neural_c25_test_native_admission_admission_test_changed_binary_and_missing_custody`
- L122 G01 `research_mb2_neural_c25_test_native_admission_admission_test_exact_manifest_binding_and_tamper`
- L65 G01 `research_mb2_neural_c25_test_native_admission_admission_test_existing_runner_receipt_without_claiming_custody`
- L103 G01 `research_mb2_neural_c25_test_native_admission_admission_test_link_refused`
- L137 G01 `research_mb2_neural_c25_test_native_admission_admission_test_manifest_extra_native_file_denied`
- L89 G01 `research_mb2_neural_c25_test_native_admission_admission_test_missing_and_wrong_independent_digest`
- L70 G01 `research_mb2_neural_c25_test_native_admission_admission_test_reviewed_binding_is_not_admission`
- L114 G01 `research_mb2_neural_c25_test_native_admission_admission_test_rights_and_custody_hold`
- L108 G01 `research_mb2_neural_c25_test_native_admission_admission_test_wrong_parity_even_with_consistent_binding`
- L43 G01 `research_mb2_neural_c25_test_native_admission_admission_write_fixture`
- L1 G01 `research_mb2_neural_c25_test_native_admission_rationale_1`

## research/mb2-neural/c3/qualify.py

- L10–12:0 `check` (FunctionDef)
- L13–16:0 `refused` (FunctionDef)
- L17–18:0 `fragment` (FunctionDef)
- L19–20:0 `packet` (FunctionDef)
- L21–25:0 `seed` (FunctionDef)
- L26–27:0 `semantic` (FunctionDef)
- L29–122:0 `run` (FunctionDef)
- L100–101:8 `run.change` (FunctionDef)
- L108–112:8 `run.solve_goal` (FunctionDef)
- L1 G01 `research_mb2_neural_c3_qualify`
- L10 G01 `research_mb2_neural_c3_qualify_check`
- L17 G01 `research_mb2_neural_c3_qualify_fragment`
- L19 G01 `research_mb2_neural_c3_qualify_packet`
- L1 G01 `research_mb2_neural_c3_qualify_rationale_1`
- L13 G01 `research_mb2_neural_c3_qualify_refused`
- L29 G01 `research_mb2_neural_c3_qualify_run`
- L100 G01 `research_mb2_neural_c3_qualify_run_change`
- L108 G01 `research_mb2_neural_c3_qualify_run_solve_goal`
- L21 G01 `research_mb2_neural_c3_qualify_seed`
- L26 G01 `research_mb2_neural_c3_qualify_semantic`

## research/mb2-neural/c5/qualify.py

- L14–25:0 `corpus` (FunctionDef)
- L20–21:16 `corpus.sentence` (FunctionDef)
- L27–29:0 `oracle` (FunctionDef)
- L30–40:0 `compile_table` (FunctionDef)
- L41–46:0 `metrics` (FunctionDef)
- L47–47:0 `source_gate` (FunctionDef)
- L48–48:0 `write` (FunctionDef)
- L49–75:0 `check_source` (FunctionDef)
- L76–112:0 `acquire` (FunctionDef)
- L113–159:0 `main` (FunctionDef)
- L1 G01 `research_mb2_neural_c5_qualify`
- L76 G01 `research_mb2_neural_c5_qualify_acquire`
- L49 G01 `research_mb2_neural_c5_qualify_check_source`
- L30 G01 `research_mb2_neural_c5_qualify_compile_table`
- L14 G01 `research_mb2_neural_c5_qualify_corpus`
- L20 G01 `research_mb2_neural_c5_qualify_corpus_sentence`
- L113 G01 `research_mb2_neural_c5_qualify_main`
- L41 G01 `research_mb2_neural_c5_qualify_metrics`
- L27 G01 `research_mb2_neural_c5_qualify_oracle`
- L1 G01 `research_mb2_neural_c5_qualify_rationale_1`
- L47 G01 `research_mb2_neural_c5_qualify_source_gate`
- L48 G01 `research_mb2_neural_c5_qualify_write`

## research/mb2-neural/c6/recover.py

- L16–19:0 `load` (FunctionDef)
- L20–70:0 `main` (FunctionDef)
- L30–38:4 `main.checked` (FunctionDef)
- L63–65:4 `main.direct` (FunctionDef)
- L1 G01 `research_mb2_neural_c6_recover`
- L16 G01 `research_mb2_neural_c6_recover_load`
- L20 G01 `research_mb2_neural_c6_recover_main`
- L30 G01 `research_mb2_neural_c6_recover_main_checked`
- L63 G01 `research_mb2_neural_c6_recover_main_direct`
- L1 G01 `research_mb2_neural_c6_recover_rationale_1`

## research/mb2-neural/c7/qualify.py

- L30–36:0 `render` (FunctionDef)
- L37–52:0 `protocol` (FunctionDef)
- L53–53:0 `metric` (FunctionDef)
- L54–55:0 `eligible` (FunctionDef)
- L56–59:0 `pred` (FunctionDef)
- L60–60:0 `save` (FunctionDef)
- L61–169:0 `main` (FunctionDef)
- L75–76:8 `main.artifact` (FunctionDef)
- L121–124:12 `main.assess` (FunctionDef)
- L1 G01 `research_mb2_neural_c7_qualify`
- L54 G01 `research_mb2_neural_c7_qualify_eligible`
- L61 G01 `research_mb2_neural_c7_qualify_main`
- L75 G01 `research_mb2_neural_c7_qualify_main_artifact`
- L121 G01 `research_mb2_neural_c7_qualify_main_assess`
- L53 G01 `research_mb2_neural_c7_qualify_metric`
- L56 G01 `research_mb2_neural_c7_qualify_pred`
- L37 G01 `research_mb2_neural_c7_qualify_protocol`
- L1 G01 `research_mb2_neural_c7_qualify_rationale_1`
- L30 G01 `research_mb2_neural_c7_qualify_render`
- L60 G01 `research_mb2_neural_c7_qualify_save`

## tools/local-bridge/bce_panda_rule.py

- L12–22:0 `panda_evidence_matches` (FunctionDef)
- L25–38:0 `_panda_registration` (FunctionDef)
- L41–53:0 `verify_pinned_panda` (FunctionDef)
- L1 G01 `tools_local_bridge_bce_panda_rule`
- L12 G01 `tools_local_bridge_bce_panda_rule_panda_evidence_matches`
- L25 G01 `tools_local_bridge_bce_panda_rule_panda_registration`
- L1 G01 `tools_local_bridge_bce_panda_rule_rationale_1`
- L41 G01 `tools_local_bridge_bce_panda_rule_verify_pinned_panda`

