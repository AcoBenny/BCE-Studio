# Micro symbols (source line ranges; G01 IDs where available)

## .github/workflows/bce-ann07c-real-model-once.yml


## .github/workflows/bce-ar09b-windows-once.yml


## .github/workflows/bce-c21-root-cause-once.yml


## .github/workflows/bce-fcr015b-once.yml


## .github/workflows/bce-graphify-incremental.yml


## .github/workflows/bce-mb2-c11b-once.yml


## .github/workflows/bce-mb2-c3-fix-once.yml


## .github/workflows/bce-mb2-c4-once.yml


## .github/workflows/bce-o2-operational-once.yml


## .github/workflows/bce-wq04-com-isolation-once.yml


## .github/workflows/genesis-g10-tests.yml


## .github/workflows/genesis-g12-1-real-telemetry.yml


## .github/workflows/genesis-g14-1-warm-counters.yml


## .github/workflows/genesis-g15r-universal-placement.yml


## .github/workflows/genesis-g16-3-blocker-probe.yml


## .github/workflows/genesis-g16-7r-harness.yml


## .github/workflows/genesis-g17-bounded-genetics.yml


## .github/workflows/genesis-g21-1r-integrated.yml


## .github/workflows/genesis-g21-1r-policy.yml


## .github/workflows/raca-dev004.yml


## .github/workflows/raca-dev008.yml


## app/alpha/Run_Diagnostic.cmd


## app/alpha/bootstrap.ps1

- L1 G01 `app_alpha_bootstrap`
- L23 G01 `app_alpha_bootstrap_assert_plain`
- L128 G01 `app_alpha_bootstrap_check_runtime`
- L62 G01 `app_alpha_bootstrap_download_verified`
- L35 G01 `app_alpha_bootstrap_hash`
- L68 G01 `app_alpha_bootstrap_inventory`
- L43 G01 `app_alpha_bootstrap_invoke_checked`
- L87 G01 `app_alpha_bootstrap_probe`
- L93 G01 `app_alpha_bootstrap_publish_exactruntime`

## app/alpha/tests/test_ar09b_negative.py

- L10–43:0 `MissingRuntimeProbe` (ClassDef)
- L11–17:4 `MissingRuntimeProbe.make_layout` (FunctionDef)
- L19–32:4 `MissingRuntimeProbe.test_same_volume_withdrawal_and_exact_restore` (FunctionDef)
- L34–43:4 `MissingRuntimeProbe.test_exception_restores_exact_original` (FunctionDef)
- L1 G01 `app_alpha_tests_test_ar09b_negative`
- L10 G01 `app_alpha_tests_test_ar09b_negative_missingruntimeprobe`
- L11 G01 `app_alpha_tests_test_ar09b_negative_missingruntimeprobe_make_layout`
- L34 G01 `app_alpha_tests_test_ar09b_negative_missingruntimeprobe_test_exception_restores_exact_original`
- L19 G01 `app_alpha_tests_test_ar09b_negative_missingruntimeprobe_test_same_volume_withdrawal_and_exact_restore`
- L1 G01 `app_alpha_tests_test_ar09b_negative_rationale_1`

## app/alpha/tests/test_ar09c1_commands.py

- L8–27:0 `VisualCommands` (ClassDef)
- L9–16:4 `VisualCommands.test_interactive_and_headless_routes` (FunctionDef)
- L18–23:4 `VisualCommands.test_automation_commands_stay_headless` (FunctionDef)
- L25–27:4 `VisualCommands.test_required_digest` (FunctionDef)
- L1 G01 `app_alpha_tests_test_ar09c1_commands`
- L1 G01 `app_alpha_tests_test_ar09c1_commands_rationale_1`
- L8 G01 `app_alpha_tests_test_ar09c1_commands_visualcommands`
- L18 G01 `app_alpha_tests_test_ar09c1_commands_visualcommands_test_automation_commands_stay_headless`
- L9 G01 `app_alpha_tests_test_ar09c1_commands_visualcommands_test_interactive_and_headless_routes`
- L25 G01 `app_alpha_tests_test_ar09c1_commands_visualcommands_test_required_digest`

## app/arena_fcr.py

- L32–44:0 `goal_pins` (FunctionDef)
- L46–48:0 `goal_available` (FunctionDef)
- L51–62:0 `verify` (FunctionDef)
- L64–69:0 `available` (FunctionDef)
- L71–77:0 `inventory` (FunctionDef)
- L79–80:0 `owner_for` (FunctionDef)
- L82–92:0 `revision` (FunctionDef)
- L94–97:0 `ref` (FunctionDef)
- L99–101:0 `name` (FunctionDef)
- L103–120:0 `packet` (FunctionDef)
- L122–165:0 `goal_request` (FunctionDef)
- L131–133:4 `goal_request.ident` (FunctionDef)
- L167–182:0 `request` (FunctionDef)
- L184–235:0 `Adapter` (ClassDef)
- L186–192:4 `Adapter.__init__` (FunctionDef)
- L193–197:4 `Adapter.state` (FunctionDef)
- L198–216:4 `Adapter._execute` (FunctionDef)
- L217–235:4 `Adapter.call` (FunctionDef)
- L238–253:0 `session` (FunctionDef)
- L255–301:0 `worker` (FunctionDef)
- L1 G01 `app_arena_fcr`
- L184 G01 `app_arena_fcr_adapter`
- L217 G01 `app_arena_fcr_adapter_call`
- L198 G01 `app_arena_fcr_adapter_execute`
- L186 G01 `app_arena_fcr_adapter_init`
- L193 G01 `app_arena_fcr_adapter_state`
- L64 G01 `app_arena_fcr_available`
- L46 G01 `app_arena_fcr_goal_available`
- L32 G01 `app_arena_fcr_goal_pins`
- L122 G01 `app_arena_fcr_goal_request`
- L131 G01 `app_arena_fcr_goal_request_ident`
- L71 G01 `app_arena_fcr_inventory`
- L99 G01 `app_arena_fcr_name`
- L79 G01 `app_arena_fcr_owner_for`
- L103 G01 `app_arena_fcr_packet`
- L1 G01 `app_arena_fcr_rationale_1`
- L123 G01 `app_arena_fcr_rationale_123`
- L33 G01 `app_arena_fcr_rationale_33`
- L94 G01 `app_arena_fcr_ref`
- L167 G01 `app_arena_fcr_request`
- L82 G01 `app_arena_fcr_revision`
- L238 G01 `app_arena_fcr_session`
- L51 G01 `app_arena_fcr_verify`
- L255 G01 `app_arena_fcr_worker`

## app/arena_service.py

- L32–37:0 `fcr_available` (FunctionDef)
- L39–43:0 `selectable_modes` (FunctionDef)
- L46–57:0 `require_route` (FunctionDef)
- L60–68:0 `capabilities` (FunctionDef)
- L71–110:0 `server` (FunctionDef)
- L84–107:4 `server.Handler` (ClassDef)
- L85–92:8 `server.Handler.do_GET` (FunctionDef)
- L94–99:8 `server.Handler.do_POST` (FunctionDef)
- L101–107:8 `server.Handler.send` (FunctionDef)
- L113–230:0 `converter_server` (FunctionDef)
- L128–134:4 `converter_server.unique` (FunctionDef)
- L136–227:4 `converter_server.Handler` (ClassDef)
- L137–161:8 `converter_server.Handler.do_GET` (FunctionDef)
- L163–169:8 `converter_server.Handler.send` (FunctionDef)
- L171–227:8 `converter_server.Handler.do_POST` (FunctionDef)
- L188–189:16 `converter_server.Handler.do_POST.no_constant` (FunctionDef)
- L1 G01 `app_arena_service`
- L60 G01 `app_arena_service_capabilities`
- L113 G01 `app_arena_service_converter_server`
- L137 G01 `app_arena_service_converter_server_do_get`
- L171 G01 `app_arena_service_converter_server_do_post`
- L188 G01 `app_arena_service_converter_server_do_post_no_constant`
- L163 G01 `app_arena_service_converter_server_send`
- L128 G01 `app_arena_service_converter_server_unique`
- L32 G01 `app_arena_service_fcr_available`
- L1 G01 `app_arena_service_rationale_1`
- L114 G01 `app_arena_service_rationale_114`
- L46 G01 `app_arena_service_require_route`
- L39 G01 `app_arena_service_selectable_modes`
- L71 G01 `app_arena_service_server`
- L85 G01 `app_arena_service_server_do_get`
- L94 G01 `app_arena_service_server_do_post`
- L101 G01 `app_arena_service_server_send`

## app/converter.css


## app/fcr.js

- L2–2:8 `$` (arrow_function)
- L5–5:0 `controls` (function_declaration)
- L6–14:0 `call` (function_declaration)
- L15–15:0 `refresh` (function_declaration)
- L16–25:0 `action` (function_declaration)
- L26–26:37 `<callback@26:37>` (arrow_function)
- L27–27:36 `<callback@27:36>` (arrow_function)
- L28–28:35 `<callback@28:35>` (arrow_function)
- L29–29:16 `<callback@29:16>` (arrow_function)
- L29–29:64 `<callback@29:64>` (arrow_function)
- L1 G01 `app_fcr`
- L16 G01 `app_fcr_action`
- L6 G01 `app_fcr_call`
- L5 G01 `app_fcr_controls`
- L15 G01 `app_fcr_refresh`

## app/launch.py

- L38–58:0 `verified_sources` (FunctionDef)
- L61–76:0 `ready` (FunctionDef)
- L79–114:0 `run` (FunctionDef)
- L117–142:0 `converter_ready` (FunctionDef)
- L145–210:0 `run_converter` (FunctionDef)
- L147–149:4 `run_converter.phase` (FunctionDef)
- L213–229:0 `_wait_parent_pipe` (FunctionDef)
- L232–243:0 `supervisor_stop` (FunctionDef)
- L235–241:4 `supervisor_stop.watch` (FunctionDef)
- L246–316:0 `main` (FunctionDef)
- L1 G01 `app_launch`
- L117 G01 `app_launch_converter_ready`
- L246 G01 `app_launch_main`
- L1 G01 `app_launch_rationale_1`
- L118 G01 `app_launch_rationale_118`
- L233 G01 `app_launch_rationale_233`
- L62 G01 `app_launch_rationale_62`
- L61 G01 `app_launch_ready`
- L79 G01 `app_launch_run`
- L145 G01 `app_launch_run_converter`
- L147 G01 `app_launch_run_converter_phase`
- L232 G01 `app_launch_supervisor_stop`
- L235 G01 `app_launch_supervisor_stop_watch`
- L38 G01 `app_launch_verified_sources`
- L213 G01 `app_launch_wait_parent_pipe`

## app/test_ar05_carrier_goal.py

- L13–18:0 `program` (FunctionDef)
- L20–111:0 `AR05` (ClassDef)
- L21–27:4 `AR05.setUp` (FunctionDef)
- L29–92:4 `AR05.test_original_goal_route_and_revision_refusal` (FunctionDef)
- L94–111:4 `AR05.test_goal_pin_absence_does_not_promote_or_break_ar04` (FunctionDef)
- L1 G01 `app_test_ar05_carrier_goal`
- L20 G01 `app_test_ar05_carrier_goal_ar05`
- L21 G01 `app_test_ar05_carrier_goal_ar05_setup`
- L94 G01 `app_test_ar05_carrier_goal_ar05_test_goal_pin_absence_does_not_promote_or_break_ar04`
- L29 G01 `app_test_ar05_carrier_goal_ar05_test_original_goal_route_and_revision_refusal`
- L13 G01 `app_test_ar05_carrier_goal_program`
- L1 G01 `app_test_ar05_carrier_goal_rationale_1`

## app/test_ar08_resources.py

- L22–113:0 `AR08` (ClassDef)
- L29–62:4 `AR08.test_existing_conversion_and_neural_observation_through_http` (FunctionDef)
- L64–73:4 `AR08.check_measured` (FunctionDef)
- L75–88:4 `AR08.test_projection_and_missing_metrics` (FunctionDef)
- L90–99:4 `AR08.test_existing_governor_refuses_pressure_without_writes` (FunctionDef)
- L101–113:4 `AR08.test_existing_sampler_page_fault_counters_and_missing` (FunctionDef)
- L1 G01 `app_test_ar08_resources`
- L22 G01 `app_test_ar08_resources_ar08`
- L64 G01 `app_test_ar08_resources_ar08_check_measured`
- L29 G01 `app_test_ar08_resources_ar08_test_existing_conversion_and_neural_observation_through_http`
- L90 G01 `app_test_ar08_resources_ar08_test_existing_governor_refuses_pressure_without_writes`
- L101 G01 `app_test_ar08_resources_ar08_test_existing_sampler_page_fault_counters_and_missing`
- L75 G01 `app_test_ar08_resources_ar08_test_projection_and_missing_metrics`
- L1 G01 `app_test_ar08_resources_rationale_1`

## app/test_native_qualification.py

- L11–39:0 `CandidateIdentity` (ClassDef)
- L12–19:4 `CandidateIdentity.test_digest_and_header_refusals` (FunctionDef)
- L21–35:4 `CandidateIdentity.test_x64_header_only_and_wrong_machine` (FunctionDef)
- L37–39:4 `CandidateIdentity.test_production_native_remains_held` (FunctionDef)
- L1 G01 `app_test_native_qualification`
- L11 G01 `app_test_native_qualification_candidateidentity`
- L12 G01 `app_test_native_qualification_candidateidentity_test_digest_and_header_refusals`
- L37 G01 `app_test_native_qualification_candidateidentity_test_production_native_remains_held`
- L21 G01 `app_test_native_qualification_candidateidentity_test_x64_header_only_and_wrong_machine`
- L1 G01 `app_test_native_qualification_rationale_1`

## app/win_supervision.py

- L17–28:0 `api` (FunctionDef)
- L31–65:0 `Parent` (ClassDef)
- L32–36:4 `Parent.__init__` (FunctionDef)
- L38–56:4 `Parent.spawn` (FunctionDef)
- L58–60:4 `Parent.stop` (FunctionDef)
- L62–65:4 `Parent.close` (FunctionDef)
- L68–89:0 `child_stop` (FunctionDef)
- L81–87:4 `child_stop.watch` (FunctionDef)
- L1 G01 `app_win_supervision`
- L17 G01 `app_win_supervision_api`
- L68 G01 `app_win_supervision_child_stop`
- L81 G01 `app_win_supervision_child_stop_watch`
- L31 G01 `app_win_supervision_parent`
- L62 G01 `app_win_supervision_parent_close`
- L32 G01 `app_win_supervision_parent_init`
- L38 G01 `app_win_supervision_parent_spawn`
- L58 G01 `app_win_supervision_parent_stop`
- L1 G01 `app_win_supervision_rationale_1`

## docs/ann/alpha_pilot.py

- L44–51:0 `job_cap` (FunctionDef)
- L60–97:0 `kv_bytes` (FunctionDef)
- L66–67:4 `kv_bytes.positive` (FunctionDef)
- L71–73:4 `kv_bytes.heads` (FunctionDef)
- L100–126:0 `product_budget` (FunctionDef)
- L129–145:0 `resolve_profile` (FunctionDef)
- L148–155:0 `cpu_identity` (FunctionDef)
- L158–162:0 `product_flags` (FunctionDef)
- L165–173:0 `bounded_route` (FunctionDef)
- L176–190:0 `execution_model` (FunctionDef)
- L193–197:0 `select_plan` (FunctionDef)
- L200–206:0 `assert_guard` (FunctionDef)
- L209–254:0 `SuspendedProcess` (ClassDef)
- L211–233:4 `SuspendedProcess.__init__` (FunctionDef)
- L235–236:4 `SuspendedProcess.alive` (FunctionDef)
- L238–240:4 `SuspendedProcess.resume` (FunctionDef)
- L242–244:4 `SuspendedProcess.terminate` (FunctionDef)
- L246–248:4 `SuspendedProcess.wait` (FunctionDef)
- L250–254:4 `SuspendedProcess.close` (FunctionDef)
- L257–278:0 `listener_is_owned` (FunctionDef)
- L281–294:0 `local_post` (FunctionDef)
- L297–312:0 `validate_completion` (FunctionDef)
- L315–320:0 `sample_host` (FunctionDef)
- L323–333:0 `remaining_fit` (FunctionDef)
- L336–354:0 `lookup_policy` (FunctionDef)
- L358–384:0 `CompletionRequest` (ClassDef)
- L368–384:4 `CompletionRequest.workload` (FunctionDef)
- L387–388:0 `check_cancel` (FunctionDef)
- L391–423:0 `cancellable_post` (FunctionDef)
- L396–403:4 `cancellable_post.call` (FunctionDef)
- L407–414:4 `cancellable_post.monitor` (FunctionDef)
- L426–437:0 `run_pilot` (FunctionDef)
- L440–779:0 `_engine` (FunctionDef)
- L451–453:4 `_engine.progress` (FunctionDef)
- L454–455:4 `_engine.event` (FunctionDef)
- L456–461:4 `_engine.hashing` (FunctionDef)
- L463–466:4 `_engine.job_activity` (FunctionDef)
- L467–472:4 `_engine.revalidate` (FunctionDef)
- L556–571:20 `_engine.sample` (FunctionDef)
- L782–815:0 `main` (FunctionDef)
- L1 G01 `docs_ann_alpha_pilot`
- L200 G01 `docs_ann_alpha_pilot_assert_guard`
- L165 G01 `docs_ann_alpha_pilot_bounded_route`
- L391 G01 `docs_ann_alpha_pilot_cancellable_post`
- L396 G01 `docs_ann_alpha_pilot_cancellable_post_call`
- L407 G01 `docs_ann_alpha_pilot_cancellable_post_monitor`
- L387 G01 `docs_ann_alpha_pilot_check_cancel`
- L358 G01 `docs_ann_alpha_pilot_completionrequest`
- L368 G01 `docs_ann_alpha_pilot_completionrequest_workload`
- L148 G01 `docs_ann_alpha_pilot_cpu_identity`
- L440 G01 `docs_ann_alpha_pilot_engine`
- L454 G01 `docs_ann_alpha_pilot_engine_event`
- L456 G01 `docs_ann_alpha_pilot_engine_hashing`
- L463 G01 `docs_ann_alpha_pilot_engine_job_activity`
- L451 G01 `docs_ann_alpha_pilot_engine_progress`
- L467 G01 `docs_ann_alpha_pilot_engine_revalidate`
- L556 G01 `docs_ann_alpha_pilot_engine_sample`
- L176 G01 `docs_ann_alpha_pilot_execution_model`
- L44 G01 `docs_ann_alpha_pilot_job_cap`
- L60 G01 `docs_ann_alpha_pilot_kv_bytes`
- L71 G01 `docs_ann_alpha_pilot_kv_bytes_heads`
- L66 G01 `docs_ann_alpha_pilot_kv_bytes_positive`
- L257 G01 `docs_ann_alpha_pilot_listener_is_owned`
- L281 G01 `docs_ann_alpha_pilot_local_post`
- L336 G01 `docs_ann_alpha_pilot_lookup_policy`
- L782 G01 `docs_ann_alpha_pilot_main`
- L100 G01 `docs_ann_alpha_pilot_product_budget`
- L158 G01 `docs_ann_alpha_pilot_product_flags`
- L1 G01 `docs_ann_alpha_pilot_rationale_1`
- L101 G01 `docs_ann_alpha_pilot_rationale_101`
- L130 G01 `docs_ann_alpha_pilot_rationale_130`
- L149 G01 `docs_ann_alpha_pilot_rationale_149`
- L166 G01 `docs_ann_alpha_pilot_rationale_166`
- L177 G01 `docs_ann_alpha_pilot_rationale_177`
- L210 G01 `docs_ann_alpha_pilot_rationale_210`
- L258 G01 `docs_ann_alpha_pilot_rationale_258`
- L282 G01 `docs_ann_alpha_pilot_rationale_282`
- L337 G01 `docs_ann_alpha_pilot_rationale_337`
- L392 G01 `docs_ann_alpha_pilot_rationale_392`
- L428 G01 `docs_ann_alpha_pilot_rationale_428`
- L442 G01 `docs_ann_alpha_pilot_rationale_442`
- L45 G01 `docs_ann_alpha_pilot_rationale_45`
- L61 G01 `docs_ann_alpha_pilot_rationale_61`
- L323 G01 `docs_ann_alpha_pilot_remaining_fit`
- L129 G01 `docs_ann_alpha_pilot_resolve_profile`
- L426 G01 `docs_ann_alpha_pilot_run_pilot`
- L315 G01 `docs_ann_alpha_pilot_sample_host`
- L193 G01 `docs_ann_alpha_pilot_select_plan`
- L209 G01 `docs_ann_alpha_pilot_suspendedprocess`
- L235 G01 `docs_ann_alpha_pilot_suspendedprocess_alive`
- L250 G01 `docs_ann_alpha_pilot_suspendedprocess_close`
- L211 G01 `docs_ann_alpha_pilot_suspendedprocess_init`
- L238 G01 `docs_ann_alpha_pilot_suspendedprocess_resume`
- L242 G01 `docs_ann_alpha_pilot_suspendedprocess_terminate`
- L246 G01 `docs_ann_alpha_pilot_suspendedprocess_wait`
- L297 G01 `docs_ann_alpha_pilot_validate_completion`

## docs/ann/ann_ui.css


## docs/ann/gpu_offload.py

- L16–22:0 `adapter` (FunctionDef)
- L25–26:0 `verify_dll` (FunctionDef)
- L29–48:0 `identify` (FunctionDef)
- L51–52:0 `row_key` (FunctionDef)
- L55–59:0 `live` (FunctionDef)
- L62–84:0 `placement` (FunctionDef)
- L87–99:0 `route` (FunctionDef)
- L102–106:0 `flags` (FunctionDef)
- L109–124:0 `witness` (FunctionDef)
- L1 G01 `docs_ann_gpu_offload`
- L16 G01 `docs_ann_gpu_offload_adapter`
- L102 G01 `docs_ann_gpu_offload_flags`
- L29 G01 `docs_ann_gpu_offload_identify`
- L55 G01 `docs_ann_gpu_offload_live`
- L62 G01 `docs_ann_gpu_offload_placement`
- L1 G01 `docs_ann_gpu_offload_rationale_1`
- L30 G01 `docs_ann_gpu_offload_rationale_30`
- L63 G01 `docs_ann_gpu_offload_rationale_63`
- L87 G01 `docs_ann_gpu_offload_route`
- L51 G01 `docs_ann_gpu_offload_row_key`
- L25 G01 `docs_ann_gpu_offload_verify_dll`
- L109 G01 `docs_ann_gpu_offload_witness`

## docs/ann/test_gpu_offload.py

- L20–129:0 `GPU` (ClassDef)
- L21–45:4 `GPU.setUp` (FunctionDef)
- L33–36:8 `GPU.setUp.start` (FunctionDef)
- L47–51:4 `GPU.turn` (FunctionDef)
- L53–65:4 `GPU.test_auto_and_warm` (FunctionDef)
- L67–73:4 `GPU.test_cold_no_cpu_retry` (FunctionDef)
- L75–78:4 `GPU.test_wrong_device` (FunctionDef)
- L80–83:4 `GPU.test_absent_buffer` (FunctionDef)
- L85–88:4 `GPU.test_no_driver_budget` (FunctionDef)
- L90–95:4 `GPU.test_gpu_pressure_on_warm` (FunctionDef)
- L97–102:4 `GPU.test_device_switch_drains` (FunctionDef)
- L104–107:4 `GPU.test_duplicate_adapter` (FunctionDef)
- L109–119:4 `GPU.test_partial_suffix` (FunctionDef)
- L121–124:4 `GPU.test_missing_archive` (FunctionDef)
- L126–129:4 `GPU.test_require_sm86` (FunctionDef)
- L1 G01 `docs_ann_test_gpu_offload`
- L20 G01 `docs_ann_test_gpu_offload_gpu`
- L21 G01 `docs_ann_test_gpu_offload_gpu_setup`
- L33 G01 `docs_ann_test_gpu_offload_gpu_setup_start`
- L80 G01 `docs_ann_test_gpu_offload_gpu_test_absent_buffer`
- L53 G01 `docs_ann_test_gpu_offload_gpu_test_auto_and_warm`
- L67 G01 `docs_ann_test_gpu_offload_gpu_test_cold_no_cpu_retry`
- L97 G01 `docs_ann_test_gpu_offload_gpu_test_device_switch_drains`
- L104 G01 `docs_ann_test_gpu_offload_gpu_test_duplicate_adapter`
- L90 G01 `docs_ann_test_gpu_offload_gpu_test_gpu_pressure_on_warm`
- L121 G01 `docs_ann_test_gpu_offload_gpu_test_missing_archive`
- L85 G01 `docs_ann_test_gpu_offload_gpu_test_no_driver_budget`
- L109 G01 `docs_ann_test_gpu_offload_gpu_test_partial_suffix`
- L126 G01 `docs_ann_test_gpu_offload_gpu_test_require_sm86`
- L75 G01 `docs_ann_test_gpu_offload_gpu_test_wrong_device`
- L47 G01 `docs_ann_test_gpu_offload_gpu_turn`
- L1 G01 `docs_ann_test_gpu_offload_rationale_1`

## docs/ann/test_navigator.py

- L16–217:0 `NavigatorTests` (ClassDef)
- L17–23:4 `NavigatorTests.setUp` (FunctionDef)
- L25–26:4 `NavigatorTests.nav` (FunctionDef)
- L28–30:4 `NavigatorTests.train` (FunctionDef)
- L32–38:4 `NavigatorTests.test_initial_auto_declared_baseline` (FunctionDef)
- L40–45:4 `NavigatorTests.test_explicit_manual_overrides_advice` (FunctionDef)
- L47–53:4 `NavigatorTests.test_auto_three_roles` (FunctionDef)
- L55–72:4 `NavigatorTests.test_preview_no_reservation_and_no_observation` (FunctionDef)
- L74–87:4 `NavigatorTests.test_cold_warm_restart_advice` (FunctionDef)
- L89–115:4 `NavigatorTests.test_advice_invalidated_by_new_resource_budget` (FunctionDef)
- L90–99:8 `NavigatorTests.test_advice_invalidated_by_new_resource_budget.ShrinkCPU` (ClassDef)
- L92–99:12 `NavigatorTests.test_advice_invalidated_by_new_resource_budget.ShrinkCPU.routes` (FunctionDef)
- L94–98:16 `NavigatorTests.test_advice_invalidated_by_new_resource_budget.ShrinkCPU.routes.cpu_sample` (FunctionDef)
- L104–107:8 `NavigatorTests.test_advice_invalidated_by_new_resource_budget.advise` (FunctionDef)
- L117–127:4 `NavigatorTests.test_model_changed_after_advice` (FunctionDef)
- L120–124:8 `NavigatorTests.test_model_changed_after_advice.changed` (FunctionDef)
- L129–141:4 `NavigatorTests.test_mismatched_strategy_preview_no_execution` (FunctionDef)
- L132–135:8 `NavigatorTests.test_mismatched_strategy_preview_no_execution.changed` (FunctionDef)
- L143–155:4 `NavigatorTests.test_trace_equivalence_failure_no_learning` (FunctionDef)
- L146–149:8 `NavigatorTests.test_trace_equivalence_failure_no_learning.broken` (FunctionDef)
- L157–163:4 `NavigatorTests.test_observation_failure_no_fallback` (FunctionDef)
- L165–170:4 `NavigatorTests.test_corrupt_memory_holds_auto` (FunctionDef)
- L172–174:4 `NavigatorTests.test_role_route_mismatch_no_fallback` (FunctionDef)
- L176–182:4 `NavigatorTests.test_unknown_gpu_budget_cpu_fit_explicit` (FunctionDef)
- L177–179:8 `NavigatorTests.test_unknown_gpu_budget_cpu_fit_explicit.UnknownGpu` (ClassDef)
- L178–179:12 `NavigatorTests.test_unknown_gpu_budget_cpu_fit_explicit.UnknownGpu.sample` (FunctionDef)
- L184–186:4 `NavigatorTests.test_no_live_backend` (FunctionDef)
- L188–203:4 `NavigatorTests.test_actual_process_restart_cli` (FunctionDef)
- L189–192:8 `NavigatorTests.test_actual_process_restart_cli.cli` (FunctionDef)
- L205–211:4 `NavigatorTests.test_demo_requires_empty_store` (FunctionDef)
- L213–217:4 `NavigatorTests.test_cli_requires_explicit_synthetic` (FunctionDef)
- L1 G01 `docs_ann_test_navigator`
- L16 G01 `docs_ann_test_navigator_navigatortests`
- L25 G01 `docs_ann_test_navigator_navigatortests_nav`
- L17 G01 `docs_ann_test_navigator_navigatortests_setup`
- L188 G01 `docs_ann_test_navigator_navigatortests_test_actual_process_restart_cli`
- L189 G01 `docs_ann_test_navigator_navigatortests_test_actual_process_restart_cli_cli`
- L89 G01 `docs_ann_test_navigator_navigatortests_test_advice_invalidated_by_new_resource_budget`
- L104 G01 `docs_ann_test_navigator_navigatortests_test_advice_invalidated_by_new_resource_budget_advise`
- L92 G01 `docs_ann_test_navigator_navigatortests_test_advice_invalidated_by_new_resource_budget_routes`
- L94 G01 `docs_ann_test_navigator_navigatortests_test_advice_invalidated_by_new_resource_budget_routes_cpu_sample`
- L47 G01 `docs_ann_test_navigator_navigatortests_test_auto_three_roles`
- L213 G01 `docs_ann_test_navigator_navigatortests_test_cli_requires_explicit_synthetic`
- L74 G01 `docs_ann_test_navigator_navigatortests_test_cold_warm_restart_advice`
- L165 G01 `docs_ann_test_navigator_navigatortests_test_corrupt_memory_holds_auto`
- L205 G01 `docs_ann_test_navigator_navigatortests_test_demo_requires_empty_store`
- L40 G01 `docs_ann_test_navigator_navigatortests_test_explicit_manual_overrides_advice`
- L32 G01 `docs_ann_test_navigator_navigatortests_test_initial_auto_declared_baseline`
- L129 G01 `docs_ann_test_navigator_navigatortests_test_mismatched_strategy_preview_no_execution`
- L132 G01 `docs_ann_test_navigator_navigatortests_test_mismatched_strategy_preview_no_execution_changed`
- L117 G01 `docs_ann_test_navigator_navigatortests_test_model_changed_after_advice`
- L120 G01 `docs_ann_test_navigator_navigatortests_test_model_changed_after_advice_changed`
- L184 G01 `docs_ann_test_navigator_navigatortests_test_no_live_backend`
- L157 G01 `docs_ann_test_navigator_navigatortests_test_observation_failure_no_fallback`
- L55 G01 `docs_ann_test_navigator_navigatortests_test_preview_no_reservation_and_no_observation`
- L172 G01 `docs_ann_test_navigator_navigatortests_test_role_route_mismatch_no_fallback`
- L143 G01 `docs_ann_test_navigator_navigatortests_test_trace_equivalence_failure_no_learning`
- L146 G01 `docs_ann_test_navigator_navigatortests_test_trace_equivalence_failure_no_learning_broken`
- L176 G01 `docs_ann_test_navigator_navigatortests_test_unknown_gpu_budget_cpu_fit_explicit`
- L178 G01 `docs_ann_test_navigator_navigatortests_test_unknown_gpu_budget_cpu_fit_explicit_sample`
- L28 G01 `docs_ann_test_navigator_navigatortests_train`
- L1 G01 `docs_ann_test_navigator_rationale_1`

## docs/ann/test_pilot_qualification.py

- L23–36:0 `native_fixture` (FunctionDef)
- L39–215:0 `PilotTests` (ClassDef)
- L40–49:4 `PilotTests.setUp` (FunctionDef)
- L51–58:4 `PilotTests.test_real_native_artifact` (FunctionDef)
- L61–66:4 `PilotTests.test_real_process_witness` (FunctionDef)
- L69–74:4 `PilotTests.test_wrong_process_image_rejected` (FunctionDef)
- L76–80:4 `PilotTests.test_pid_reuse_guard` (FunctionDef)
- L82–89:4 `PilotTests.test_windows_pe_arm_and_x64_headers` (FunctionDef)
- L91–95:4 `PilotTests.test_mac_thin_header_only` (FunctionDef)
- L97–103:4 `PilotTests.test_malformed_headers_hold` (FunctionDef)
- L105–108:4 `PilotTests.test_runtime_digest_required` (FunctionDef)
- L110–118:4 `PilotTests.test_large_runtime_envelope_explicit` (FunctionDef)
- L120–129:4 `PilotTests.test_model_full_identity_and_export_hold` (FunctionDef)
- L131–136:4 `PilotTests.test_no_model_or_provider_no_authority` (FunctionDef)
- L138–147:4 `PilotTests.test_create_only_report` (FunctionDef)
- L149–177:4 `PilotTests.observation` (FunctionDef)
- L179–184:4 `PilotTests.test_matching_observation_never_grants_admission` (FunctionDef)
- L186–199:4 `PilotTests.test_observation_identity_and_abi_rejects_mismatch` (FunctionDef)
- L201–204:4 `PilotTests.test_route_strategy_changes_hold` (FunctionDef)
- L206–210:4 `PilotTests.test_engine_fit_actual_budget_required` (FunctionDef)
- L212–215:4 `PilotTests.test_stale_observation_rejects` (FunctionDef)
- L1 G01 `docs_ann_test_pilot_qualification`
- L23 G01 `docs_ann_test_pilot_qualification_native_fixture`
- L39 G01 `docs_ann_test_pilot_qualification_pilottests`
- L149 G01 `docs_ann_test_pilot_qualification_pilottests_observation`
- L40 G01 `docs_ann_test_pilot_qualification_pilottests_setup`
- L138 G01 `docs_ann_test_pilot_qualification_pilottests_test_create_only_report`
- L206 G01 `docs_ann_test_pilot_qualification_pilottests_test_engine_fit_actual_budget_required`
- L110 G01 `docs_ann_test_pilot_qualification_pilottests_test_large_runtime_envelope_explicit`
- L91 G01 `docs_ann_test_pilot_qualification_pilottests_test_mac_thin_header_only`
- L97 G01 `docs_ann_test_pilot_qualification_pilottests_test_malformed_headers_hold`
- L179 G01 `docs_ann_test_pilot_qualification_pilottests_test_matching_observation_never_grants_admission`
- L120 G01 `docs_ann_test_pilot_qualification_pilottests_test_model_full_identity_and_export_hold`
- L131 G01 `docs_ann_test_pilot_qualification_pilottests_test_no_model_or_provider_no_authority`
- L186 G01 `docs_ann_test_pilot_qualification_pilottests_test_observation_identity_and_abi_rejects_mismatch`
- L76 G01 `docs_ann_test_pilot_qualification_pilottests_test_pid_reuse_guard`
- L51 G01 `docs_ann_test_pilot_qualification_pilottests_test_real_native_artifact`
- L61 G01 `docs_ann_test_pilot_qualification_pilottests_test_real_process_witness`
- L201 G01 `docs_ann_test_pilot_qualification_pilottests_test_route_strategy_changes_hold`
- L105 G01 `docs_ann_test_pilot_qualification_pilottests_test_runtime_digest_required`
- L212 G01 `docs_ann_test_pilot_qualification_pilottests_test_stale_observation_rejects`
- L82 G01 `docs_ann_test_pilot_qualification_pilottests_test_windows_pe_arm_and_x64_headers`
- L69 G01 `docs_ann_test_pilot_qualification_pilottests_test_wrong_process_image_rejected`
- L1 G01 `docs_ann_test_pilot_qualification_rationale_1`

## docs/ann/test_real_model_probe.py

- L8–99:0 `RealModelGuardTests` (ClassDef)
- L9–20:4 `RealModelGuardTests.test_exact_pins` (FunctionDef)
- L22–33:4 `RealModelGuardTests.test_get_only_and_loopback` (FunctionDef)
- L35–43:4 `RealModelGuardTests.test_reply_bound_and_http` (FunctionDef)
- L45–49:4 `RealModelGuardTests.test_model_alias_exact` (FunctionDef)
- L51–56:4 `RealModelGuardTests.test_token_counters` (FunctionDef)
- L58–60:4 `RealModelGuardTests.test_environment_isolation` (FunctionDef)
- L62–71:4 `RealModelGuardTests.test_option_check_names_and_parser_only` (FunctionDef)
- L73–76:4 `RealModelGuardTests.test_pre_acquisition_host_reserve_rejects_insufficient` (FunctionDef)
- L78–93:4 `RealModelGuardTests.test_pre_acquisition_job_guard_releases_owned_child` (FunctionDef)
- L95–99:4 `RealModelGuardTests.test_non_windows_fails_before_download_or_load` (FunctionDef)
- L1 G01 `docs_ann_test_real_model_probe`
- L1 G01 `docs_ann_test_real_model_probe_rationale_1`
- L8 G01 `docs_ann_test_real_model_probe_realmodelguardtests`
- L58 G01 `docs_ann_test_real_model_probe_realmodelguardtests_test_environment_isolation`
- L9 G01 `docs_ann_test_real_model_probe_realmodelguardtests_test_exact_pins`
- L22 G01 `docs_ann_test_real_model_probe_realmodelguardtests_test_get_only_and_loopback`
- L45 G01 `docs_ann_test_real_model_probe_realmodelguardtests_test_model_alias_exact`
- L95 G01 `docs_ann_test_real_model_probe_realmodelguardtests_test_non_windows_fails_before_download_or_load`
- L62 G01 `docs_ann_test_real_model_probe_realmodelguardtests_test_option_check_names_and_parser_only`
- L73 G01 `docs_ann_test_real_model_probe_realmodelguardtests_test_pre_acquisition_host_reserve_rejects_insufficient`
- L78 G01 `docs_ann_test_real_model_probe_realmodelguardtests_test_pre_acquisition_job_guard_releases_owned_child`
- L35 G01 `docs_ann_test_real_model_probe_realmodelguardtests_test_reply_bound_and_http`
- L51 G01 `docs_ann_test_real_model_probe_realmodelguardtests_test_token_counters`

## docs/nexus-x10/cambrian.js

- L1–11:0 `run` (function_declaration)
- L2–2:10 `run.gcd` (arrow_function)
- L3–3:10 `run.sub` (arrow_function)
- L4–4:36 `run.<callback@4:36>` (arrow_function)
- L5–5:22 `run.<callback@5:22>` (arrow_function)
- L6–6:14 `run.<callback@6:14>` (arrow_function)
- L7–7:0 `run.route` (function_declaration)
- L7–7:181 `run.route.<callback@7:181>` (arrow_function)
- L7–7:226 `run.route.<callback@7:226>` (arrow_function)
- L8–8:22 `run.<callback@8:22>` (arrow_function)
- L8–8:38 `run.<callback@8:22>.<callback@8:38>` (arrow_function)
- L8–8:79 `run.<callback@8:79>` (arrow_function)
- L10–10:24 `run.<callback@10:24>` (arrow_function)
- L10–10:86 `run.<callback@10:86>` (arrow_function)
- L10–10:121 `run.<callback@10:121>` (arrow_function)
- L1 G01 `docs_nexus_x10_cambrian`
- L1 G01 `docs_nexus_x10_cambrian_run`
- L7 G01 `docs_nexus_x10_cambrian_run_route`

## docs/nexus-x10/evolution_experiment.js

- L1–34:0 `run` (function_declaration)
- L2–2:16 `run.cycle` (function_declaration)
- L3–3:9 `run.eq` (arrow_function)
- L6–6:34 `run.<callback@6:34>` (arrow_function)
- L6–6:56 `run.<callback@6:56>` (arrow_function)
- L7–7:34 `run.<callback@7:34>` (arrow_function)
- L7–7:56 `run.<callback@7:56>` (arrow_function)
- L8–8:28 `run.<callback@8:28>` (arrow_function)
- L8–8:44 `run.<callback@8:44>` (arrow_function)
- L10–10:11 `run.step` (arrow_function)
- L10–10:52 `run.fold` (arrow_function)
- L11–11:13 `run.prefix` (arrow_function)
- L13–13:28 `run.<callback@13:28>` (arrow_function)
- L13–13:71 `run.<callback@13:71>` (arrow_function)
- L14–14:31 `run.<callback@14:31>` (arrow_function)
- L14–14:57 `run.<callback@14:57>` (arrow_function)
- L15–15:26 `run.<callback@15:26>` (arrow_function)
- L15–15:52 `run.<callback@15:52>` (arrow_function)
- L17–17:25 `run.fit` (arrow_function)
- L18–18:27 `run.<callback@18:27>` (arrow_function)
- L18–18:43 `run.<callback@18:43>` (arrow_function)
- L19–19:22 `run.<callback@19:22>` (arrow_function)
- L19–19:38 `run.<callback@19:38>` (arrow_function)
- L20–20:13 `run.choose` (arrow_function)
- L21–21:28 `run.<callback@21:28>` (arrow_function)
- L21–21:47 `run.<callback@21:47>` (arrow_function)
- L23–23:12 `run.bytes` (arrow_function)
- L24–24:10 `run.key` (arrow_function)
- L26–26:28 `run.<callback@26:28>` (arrow_function)
- L26–26:52 `run.<callback@26:52>` (arrow_function)
- L27–27:22 `run.<callback@27:22>` (arrow_function)
- L27–27:40 `run.<callback@27:40>` (arrow_function)
- L28–28:26 `run.<callback@28:26>` (arrow_function)
- L28–28:35 `run.<callback@28:35>` (arrow_function)
- L29–29:0 `run.work` (function_declaration)
- L30–30:0 `run.adaptive` (function_declaration)
- L30–30:76 `run.adaptive.call` (method_definition)
- L30–30:357 `run.adaptive.stats` (method_definition)
- L31–31:13 `run.rnd` (function_declaration)
- L32–32:112 `run.<callback@32:112>` (arrow_function)
- L32–32:203 `run.B` (arrow_function)
- L32–32:266 `run.C` (arrow_function)
- L32–32:303 `run.C.<callback@32:303>` (arrow_function)
- L1 G01 `docs_nexus_x10_evolution_experiment`
- L1 G01 `docs_nexus_x10_evolution_experiment_run`
- L30 G01 `docs_nexus_x10_evolution_experiment_run_adaptive`
- L2 G01 `docs_nexus_x10_evolution_experiment_run_cycle`
- L31 G01 `docs_nexus_x10_evolution_experiment_run_rnd`
- L29 G01 `docs_nexus_x10_evolution_experiment_run_work`

## docs/nexus-x10/genesis/atlas_c17.py

- L46–56:0 `Binding` (ClassDef)
- L52–54:4 `Binding.valid` (FunctionDef)
- L55–56:4 `Binding.fixture` (FunctionDef)
- L59–66:0 `verify_sources` (FunctionDef)
- L69–71:0 `_provider_id` (FunctionDef)
- L74–76:0 `_failure` (FunctionDef)
- L79–84:0 `_empty` (FunctionDef)
- L87–106:0 `_held_map` (FunctionDef)
- L109–110:0 `_host_key` (FunctionDef)
- L113–116:0 `_fit` (FunctionDef)
- L119–126:0 `_span` (FunctionDef)
- L129–133:0 `_FixtureReader` (ClassDef)
- L131–133:4 `_FixtureReader._bind` (FunctionDef)
- L136–219:0 `_Decoder` (ClassDef)
- L137–149:4 `_Decoder.__init__` (FunctionDef)
- L151–172:4 `_Decoder._admit` (FunctionDef)
- L174–182:4 `_Decoder.allocate_kv` (FunctionDef)
- L184–186:4 `_Decoder.step` (FunctionDef)
- L188–211:4 `_Decoder.event` (FunctionDef)
- L213–219:4 `_Decoder.observation` (FunctionDef)
- L222–223:0 `_released` (FunctionDef)
- L226–272:0 `_execute` (FunctionDef)
- L235–239:4 `_execute.factory` (FunctionDef)
- L275–297:0 `run` (FunctionDef)
- L1 G01 `docs_nexus_x10_genesis_atlas_c17`
- L46 G01 `docs_nexus_x10_genesis_atlas_c17_binding`
- L55 G01 `docs_nexus_x10_genesis_atlas_c17_binding_fixture`
- L52 G01 `docs_nexus_x10_genesis_atlas_c17_binding_valid`
- L136 G01 `docs_nexus_x10_genesis_atlas_c17_decoder`
- L151 G01 `docs_nexus_x10_genesis_atlas_c17_decoder_admit`
- L174 G01 `docs_nexus_x10_genesis_atlas_c17_decoder_allocate_kv`
- L188 G01 `docs_nexus_x10_genesis_atlas_c17_decoder_event`
- L137 G01 `docs_nexus_x10_genesis_atlas_c17_decoder_init`
- L213 G01 `docs_nexus_x10_genesis_atlas_c17_decoder_observation`
- L184 G01 `docs_nexus_x10_genesis_atlas_c17_decoder_step`
- L79 G01 `docs_nexus_x10_genesis_atlas_c17_empty`
- L226 G01 `docs_nexus_x10_genesis_atlas_c17_execute`
- L235 G01 `docs_nexus_x10_genesis_atlas_c17_execute_factory`
- L74 G01 `docs_nexus_x10_genesis_atlas_c17_failure`
- L113 G01 `docs_nexus_x10_genesis_atlas_c17_fit`
- L129 G01 `docs_nexus_x10_genesis_atlas_c17_fixturereader`
- L131 G01 `docs_nexus_x10_genesis_atlas_c17_fixturereader_bind`
- L87 G01 `docs_nexus_x10_genesis_atlas_c17_held_map`
- L109 G01 `docs_nexus_x10_genesis_atlas_c17_host_key`
- L69 G01 `docs_nexus_x10_genesis_atlas_c17_provider_id`
- L1 G01 `docs_nexus_x10_genesis_atlas_c17_rationale_1`
- L120 G01 `docs_nexus_x10_genesis_atlas_c17_rationale_120`
- L277 G01 `docs_nexus_x10_genesis_atlas_c17_rationale_277`
- L88 G01 `docs_nexus_x10_genesis_atlas_c17_rationale_88`
- L222 G01 `docs_nexus_x10_genesis_atlas_c17_released`
- L275 G01 `docs_nexus_x10_genesis_atlas_c17_run`
- L119 G01 `docs_nexus_x10_genesis_atlas_c17_span`
- L59 G01 `docs_nexus_x10_genesis_atlas_c17_verify_sources`

## docs/nexus-x10/genesis/bounded_genetics.py

- L35–36:0 `need` (FunctionDef)
- L39–40:0 `digest` (FunctionDef)
- L43–51:0 `pins` (FunctionDef)
- L54–59:0 `domain` (FunctionDef)
- L63–66:0 `Case` (ClassDef)
- L69–75:0 `prepare` (FunctionDef)
- L78–91:0 `guard` (FunctionDef)
- L94–95:0 `reference` (FunctionDef)
- L98–107:0 `margins_and_units` (FunctionDef)
- L110–115:0 `assemble` (FunctionDef)
- L118–121:0 `direct` (FunctionDef)
- L124–124:0 `v` (FunctionDef)
- L127–127:0 `const` (FunctionDef)
- L130–152:0 `compile_expr` (FunctionDef)
- L133–149:4 `compile_expr.visit` (FunctionDef)
- L155–175:0 `interpret` (FunctionDef)
- L185–189:0 `Candidate` (ClassDef)
- L192–196:0 `make_candidate` (FunctionDef)
- L199–214:0 `certify` (FunctionDef)
- L217–223:0 `candidate_project` (FunctionDef)
- L226–234:0 `genes` (FunctionDef)
- L237–242:0 `case_at` (FunctionDef)
- L245–254:0 `training_values` (FunctionDef)
- L257–278:0 `held_values` (FunctionDef)
- L281–304:0 `search` (FunctionDef)
- L307–313:0 `plan_receipt` (FunctionDef)
- L316–318:0 `validate_receipt` (FunctionDef)
- L321–323:0 `rollback` (FunctionDef)
- L326–332:0 `compare` (FunctionDef)
- L335–351:0 `windows_resources` (FunctionDef)
- L338–341:4 `windows_resources.Mem` (ClassDef)
- L342–343:4 `windows_resources.IO` (ClassDef)
- L354–364:0 `time_batch` (FunctionDef)
- L367–389:0 `benchmark` (FunctionDef)
- L392–409:0 `economics` (FunctionDef)
- L412–451:0 `run` (FunctionDef)
- L414–415:4 `run.timed` (FunctionDef)
- L454–468:0 `main` (FunctionDef)
- L1 G01 `docs_nexus_x10_genesis_bounded_genetics`
- L110 G01 `docs_nexus_x10_genesis_bounded_genetics_assemble`
- L367 G01 `docs_nexus_x10_genesis_bounded_genetics_benchmark`
- L185 G01 `docs_nexus_x10_genesis_bounded_genetics_candidate`
- L217 G01 `docs_nexus_x10_genesis_bounded_genetics_candidate_project`
- L63 G01 `docs_nexus_x10_genesis_bounded_genetics_case`
- L237 G01 `docs_nexus_x10_genesis_bounded_genetics_case_at`
- L199 G01 `docs_nexus_x10_genesis_bounded_genetics_certify`
- L326 G01 `docs_nexus_x10_genesis_bounded_genetics_compare`
- L130 G01 `docs_nexus_x10_genesis_bounded_genetics_compile_expr`
- L133 G01 `docs_nexus_x10_genesis_bounded_genetics_compile_expr_visit`
- L127 G01 `docs_nexus_x10_genesis_bounded_genetics_const`
- L39 G01 `docs_nexus_x10_genesis_bounded_genetics_digest`
- L118 G01 `docs_nexus_x10_genesis_bounded_genetics_direct`
- L54 G01 `docs_nexus_x10_genesis_bounded_genetics_domain`
- L392 G01 `docs_nexus_x10_genesis_bounded_genetics_economics`
- L226 G01 `docs_nexus_x10_genesis_bounded_genetics_genes`
- L78 G01 `docs_nexus_x10_genesis_bounded_genetics_guard`
- L257 G01 `docs_nexus_x10_genesis_bounded_genetics_held_values`
- L155 G01 `docs_nexus_x10_genesis_bounded_genetics_interpret`
- L454 G01 `docs_nexus_x10_genesis_bounded_genetics_main`
- L192 G01 `docs_nexus_x10_genesis_bounded_genetics_make_candidate`
- L98 G01 `docs_nexus_x10_genesis_bounded_genetics_margins_and_units`
- L35 G01 `docs_nexus_x10_genesis_bounded_genetics_need`
- L43 G01 `docs_nexus_x10_genesis_bounded_genetics_pins`
- L307 G01 `docs_nexus_x10_genesis_bounded_genetics_plan_receipt`
- L69 G01 `docs_nexus_x10_genesis_bounded_genetics_prepare`
- L1 G01 `docs_nexus_x10_genesis_bounded_genetics_rationale_1`
- L131 G01 `docs_nexus_x10_genesis_bounded_genetics_rationale_131`
- L200 G01 `docs_nexus_x10_genesis_bounded_genetics_rationale_200`
- L94 G01 `docs_nexus_x10_genesis_bounded_genetics_reference`
- L321 G01 `docs_nexus_x10_genesis_bounded_genetics_rollback`
- L412 G01 `docs_nexus_x10_genesis_bounded_genetics_run`
- L414 G01 `docs_nexus_x10_genesis_bounded_genetics_run_timed`
- L281 G01 `docs_nexus_x10_genesis_bounded_genetics_search`
- L354 G01 `docs_nexus_x10_genesis_bounded_genetics_time_batch`
- L245 G01 `docs_nexus_x10_genesis_bounded_genetics_training_values`
- L124 G01 `docs_nexus_x10_genesis_bounded_genetics_v`
- L316 G01 `docs_nexus_x10_genesis_bounded_genetics_validate_receipt`
- L335 G01 `docs_nexus_x10_genesis_bounded_genetics_windows_resources`

## docs/nexus-x10/genesis/neural_memory.py

- L30–31:0 `need` (FunctionDef)
- L34–35:0 `sha` (FunctionDef)
- L38–44:0 `verify_sources` (FunctionDef)
- L58–59:0 `canonical` (FunctionDef)
- L62–186:0 `MemoryDecoder` (ClassDef)
- L64–72:4 `MemoryDecoder.__init__` (FunctionDef)
- L74–86:4 `MemoryDecoder.allocate_kv` (FunctionDef)
- L88–93:4 `MemoryDecoder.event` (FunctionDef)
- L95–110:4 `MemoryDecoder.raw` (FunctionDef)
- L112–121:4 `MemoryDecoder.hit` (FunctionDef)
- L123–141:4 `MemoryDecoder.decode` (FunctionDef)
- L143–148:4 `MemoryDecoder.mat` (FunctionDef)
- L150–154:4 `MemoryDecoder.rows` (FunctionDef)
- L156–161:4 `MemoryDecoder.step` (FunctionDef)
- L163–165:4 `MemoryDecoder._release_state` (FunctionDef)
- L167–186:4 `MemoryDecoder.observation` (FunctionDef)
- L189–207:0 `generate` (FunctionDef)
- L196–199:4 `generate.factory` (FunctionDef)
- L210–212:0 `parity` (FunctionDef)
- L215–231:0 `probe` (FunctionDef)
- L1 G01 `docs_nexus_x10_genesis_neural_memory`
- L58 G01 `docs_nexus_x10_genesis_neural_memory_canonical`
- L189 G01 `docs_nexus_x10_genesis_neural_memory_generate`
- L196 G01 `docs_nexus_x10_genesis_neural_memory_generate_factory`
- L62 G01 `docs_nexus_x10_genesis_neural_memory_memorydecoder`
- L74 G01 `docs_nexus_x10_genesis_neural_memory_memorydecoder_allocate_kv`
- L123 G01 `docs_nexus_x10_genesis_neural_memory_memorydecoder_decode`
- L88 G01 `docs_nexus_x10_genesis_neural_memory_memorydecoder_event`
- L112 G01 `docs_nexus_x10_genesis_neural_memory_memorydecoder_hit`
- L64 G01 `docs_nexus_x10_genesis_neural_memory_memorydecoder_init`
- L143 G01 `docs_nexus_x10_genesis_neural_memory_memorydecoder_mat`
- L167 G01 `docs_nexus_x10_genesis_neural_memory_memorydecoder_observation`
- L95 G01 `docs_nexus_x10_genesis_neural_memory_memorydecoder_raw`
- L163 G01 `docs_nexus_x10_genesis_neural_memory_memorydecoder_release_state`
- L150 G01 `docs_nexus_x10_genesis_neural_memory_memorydecoder_rows`
- L156 G01 `docs_nexus_x10_genesis_neural_memory_memorydecoder_step`
- L30 G01 `docs_nexus_x10_genesis_neural_memory_need`
- L210 G01 `docs_nexus_x10_genesis_neural_memory_parity`
- L215 G01 `docs_nexus_x10_genesis_neural_memory_probe`
- L1 G01 `docs_nexus_x10_genesis_neural_memory_rationale_1`
- L191 G01 `docs_nexus_x10_genesis_neural_memory_rationale_191`
- L216 G01 `docs_nexus_x10_genesis_neural_memory_rationale_216`
- L63 G01 `docs_nexus_x10_genesis_neural_memory_rationale_63`
- L34 G01 `docs_nexus_x10_genesis_neural_memory_sha`
- L38 G01 `docs_nexus_x10_genesis_neural_memory_verify_sources`

## docs/nexus-x10/genesis/portable_acl.py

- L14–15:0 `SecurityAttributes` (ClassDef)
- L17–18:0 `ACL` (ClassDef)
- L20–111:0 `WindowsACL` (ClassDef)
- L21–39:4 `WindowsACL.__init__` (FunctionDef)
- L25–26:8 `WindowsACL.__init__.signature` (FunctionDef)
- L41–44:4 `WindowsACL.string_sid` (FunctionDef)
- L46–55:4 `WindowsACL.current_sid` (FunctionDef)
- L57–60:4 `WindowsACL.attributes` (FunctionDef)
- L62–75:4 `WindowsACL.verify` (FunctionDef)
- L77–83:4 `WindowsACL.new_root` (FunctionDef)
- L85–97:4 `WindowsACL.write` (FunctionDef)
- L99–100:4 `WindowsACL.identity` (FunctionDef)
- L102–106:4 `WindowsACL.read` (FunctionDef)
- L108–111:4 `WindowsACL.remove` (FunctionDef)
- L1 G01 `docs_nexus_x10_genesis_portable_acl`
- L17 G01 `docs_nexus_x10_genesis_portable_acl_acl`
- L1 G01 `docs_nexus_x10_genesis_portable_acl_rationale_1`
- L14 G01 `docs_nexus_x10_genesis_portable_acl_securityattributes`
- L20 G01 `docs_nexus_x10_genesis_portable_acl_windowsacl`
- L57 G01 `docs_nexus_x10_genesis_portable_acl_windowsacl_attributes`
- L46 G01 `docs_nexus_x10_genesis_portable_acl_windowsacl_current_sid`
- L99 G01 `docs_nexus_x10_genesis_portable_acl_windowsacl_identity`
- L21 G01 `docs_nexus_x10_genesis_portable_acl_windowsacl_init`
- L25 G01 `docs_nexus_x10_genesis_portable_acl_windowsacl_init_signature`
- L77 G01 `docs_nexus_x10_genesis_portable_acl_windowsacl_new_root`
- L102 G01 `docs_nexus_x10_genesis_portable_acl_windowsacl_read`
- L108 G01 `docs_nexus_x10_genesis_portable_acl_windowsacl_remove`
- L41 G01 `docs_nexus_x10_genesis_portable_acl_windowsacl_string_sid`
- L62 G01 `docs_nexus_x10_genesis_portable_acl_windowsacl_verify`
- L85 G01 `docs_nexus_x10_genesis_portable_acl_windowsacl_write`

## docs/nexus-x10/genesis/portable_harness.py

- L14–41:0 `main` (FunctionDef)
- L1 G01 `docs_nexus_x10_genesis_portable_harness`
- L14 G01 `docs_nexus_x10_genesis_portable_harness_main`
- L1 G01 `docs_nexus_x10_genesis_portable_harness_rationale_1`

## docs/nexus-x10/genesis/test_atlas_dynamic.py

- L13–219:0 `DynamicTests` (ClassDef)
- L14–40:4 `DynamicTests.setUp` (FunctionDef)
- L42–47:4 `DynamicTests.project` (FunctionDef)
- L49–54:4 `DynamicTests.held` (FunctionDef)
- L56–60:4 `DynamicTests.test_exact_pins` (FunctionDef)
- L62–63:4 `DynamicTests.test_not_authorized` (FunctionDef)
- L65–68:4 `DynamicTests.test_no_windows` (FunctionDef)
- L70–73:4 `DynamicTests.test_no_inputs` (FunctionDef)
- L75–79:4 `DynamicTests.test_pair_required` (FunctionDef)
- L81–83:4 `DynamicTests.test_wrong_role_runtime` (FunctionDef)
- L85–95:4 `DynamicTests.test_scoped_projection` (FunctionDef)
- L97–100:4 `DynamicTests.test_identity_mismatches` (FunctionDef)
- L102–110:4 `DynamicTests.test_status_release_provenance` (FunctionDef)
- L112–115:4 `DynamicTests.test_atlas_header_or_mutation_hold` (FunctionDef)
- L117–122:4 `DynamicTests.test_map_summary` (FunctionDef)
- L124–131:4 `DynamicTests.test_no_guessed_metrics` (FunctionDef)
- L133–137:4 `DynamicTests.test_wrong_estimate_binding` (FunctionDef)
- L139–144:4 `DynamicTests.test_missing_and_invalid_counters_hold` (FunctionDef)
- L146–149:4 `DynamicTests.test_memory_boundary` (FunctionDef)
- L151–155:4 `DynamicTests.test_wrong_sample_cap_dropped` (FunctionDef)
- L157–160:4 `DynamicTests.test_privacy` (FunctionDef)
- L162–170:4 `DynamicTests.test_session_unique_and_closed` (FunctionDef)
- L172–176:4 `DynamicTests.test_session_replay_hold` (FunctionDef)
- L178–188:4 `DynamicTests.test_callback_cap_concurrency` (FunctionDef)
- L180–181:8 `DynamicTests.test_callback_cap_concurrency.f` (FunctionDef)
- L190–193:4 `DynamicTests.test_time_cap` (FunctionDef)
- L195–201:4 `DynamicTests.test_malformed_callbacks` (FunctionDef)
- L203–208:4 `DynamicTests.test_attempt_unknown_not_zero_or_success` (FunctionDef)
- L210–219:4 `DynamicTests.test_overhead_evidence_separate` (FunctionDef)
- L1 G01 `docs_nexus_x10_genesis_test_atlas_dynamic`
- L13 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests`
- L49 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_held`
- L42 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_project`
- L14 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_setup`
- L112 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_atlas_header_or_mutation_hold`
- L203 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_attempt_unknown_not_zero_or_success`
- L178 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_callback_cap_concurrency`
- L180 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_callback_cap_concurrency_f`
- L56 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_exact_pins`
- L97 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_identity_mismatches`
- L195 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_malformed_callbacks`
- L117 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_map_summary`
- L146 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_memory_boundary`
- L139 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_missing_and_invalid_counters_hold`
- L124 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_no_guessed_metrics`
- L70 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_no_inputs`
- L65 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_no_windows`
- L62 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_not_authorized`
- L210 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_overhead_evidence_separate`
- L75 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_pair_required`
- L157 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_privacy`
- L85 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_scoped_projection`
- L172 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_session_replay_hold`
- L162 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_session_unique_and_closed`
- L102 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_status_release_provenance`
- L190 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_time_cap`
- L133 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_wrong_estimate_binding`
- L81 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_wrong_role_runtime`
- L151 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_dynamictests_test_wrong_sample_cap_dropped`
- L1 G01 `docs_nexus_x10_genesis_test_atlas_dynamic_rationale_1`

## docs/nexus-x10/genesis/test_atlas_real_qualification.py

- L18–81:0 `DeclaredTypeTests` (ClassDef)
- L19–22:4 `DeclaredTypeTests.setUp` (FunctionDef)
- L24–26:4 `DeclaredTypeTests.map` (FunctionDef)
- L28–29:4 `DeclaredTypeTests.opened` (FunctionDef)
- L31–37:4 `DeclaredTypeTests.test_exact_model_opt_in` (FunctionDef)
- L39–42:4 `DeclaredTypeTests.test_default_preserves_g11_hold` (FunctionDef)
- L44–47:4 `DeclaredTypeTests.test_no_inference_from_absent` (FunctionDef)
- L49–53:4 `DeclaredTypeTests.test_other_values_hold` (FunctionDef)
- L55–57:4 `DeclaredTypeTests.test_wrong_metadata_type_hold` (FunctionDef)
- L59–63:4 `DeclaredTypeTests.test_unprojected_value_hold` (FunctionDef)
- L65–70:4 `DeclaredTypeTests.test_same_file_digest_stays_required` (FunctionDef)
- L72–76:4 `DeclaredTypeTests.test_header_only_never_authority` (FunctionDef)
- L78–81:4 `DeclaredTypeTests.test_option_is_boolean` (FunctionDef)
- L84–109:0 `MeasuredCallbackTests` (ClassDef)
- L85–93:4 `MeasuredCallbackTests.test_actual_callback_body_timing` (FunctionDef)
- L95–98:4 `MeasuredCallbackTests.test_explicit_cap_is_narrow` (FunctionDef)
- L100–109:4 `MeasuredCallbackTests.test_timer_threadsafe_bounded_collector` (FunctionDef)
- L102–103:8 `MeasuredCallbackTests.test_timer_threadsafe_bounded_collector.run` (FunctionDef)
- L1 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification`
- L18 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_declaredtypetests`
- L24 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_declaredtypetests_map`
- L28 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_declaredtypetests_opened`
- L19 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_declaredtypetests_setup`
- L39 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_declaredtypetests_test_default_preserves_g11_hold`
- L31 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_declaredtypetests_test_exact_model_opt_in`
- L72 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_declaredtypetests_test_header_only_never_authority`
- L44 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_declaredtypetests_test_no_inference_from_absent`
- L78 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_declaredtypetests_test_option_is_boolean`
- L49 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_declaredtypetests_test_other_values_hold`
- L65 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_declaredtypetests_test_same_file_digest_stays_required`
- L59 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_declaredtypetests_test_unprojected_value_hold`
- L55 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_declaredtypetests_test_wrong_metadata_type_hold`
- L84 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_measuredcallbacktests`
- L85 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_measuredcallbacktests_test_actual_callback_body_timing`
- L95 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_measuredcallbacktests_test_explicit_cap_is_narrow`
- L100 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_measuredcallbacktests_test_timer_threadsafe_bounded_collector`
- L102 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_measuredcallbacktests_test_timer_threadsafe_bounded_collector_run`
- L1 G01 `docs_nexus_x10_genesis_test_atlas_real_qualification_rationale_1`

## docs/nexus-x10/genesis/test_linux_isolated_c17.py

- L13–139:0 `IsolatedTests` (ClassDef)
- L15–17:4 `IsolatedTests.setUpClass` (FunctionDef)
- L19–28:4 `IsolatedTests.test_native_parent_readback_and_refusals` (FunctionDef)
- L30–40:4 `IsolatedTests.test_exact_atlas_fixture_parity_and_release` (FunctionDef)
- L42–51:4 `IsolatedTests.test_actual_linux_missing_commit_fail_closed` (FunctionDef)
- L53–57:4 `IsolatedTests.test_authorize_and_precancel` (FunctionDef)
- L59–69:4 `IsolatedTests.test_invalid_or_tampered_fixture` (FunctionDef)
- L71–83:4 `IsolatedTests.test_native_cancellation_owned_exit` (FunctionDef)
- L73–76:8 `IsolatedTests.test_native_cancellation_owned_exit.cancel` (FunctionDef)
- L85–91:4 `IsolatedTests.test_concurrent_slot_denial_and_release` (FunctionDef)
- L93–101:4 `IsolatedTests.test_pressure_guard_rejects_before_worker` (FunctionDef)
- L103–106:4 `IsolatedTests.test_frame_bounds_and_duplicate_refusal` (FunctionDef)
- L108–117:4 `IsolatedTests.test_result_binding_and_parity_attack` (FunctionDef)
- L119–125:4 `IsolatedTests.test_no_contract_promotion_into_live` (FunctionDef)
- L127–139:4 `IsolatedTests.test_inherited_lower_cap_not_raised` (FunctionDef)
- L1 G01 `docs_nexus_x10_genesis_test_linux_isolated_c17`
- L13 G01 `docs_nexus_x10_genesis_test_linux_isolated_c17_isolatedtests`
- L15 G01 `docs_nexus_x10_genesis_test_linux_isolated_c17_isolatedtests_setupclass`
- L42 G01 `docs_nexus_x10_genesis_test_linux_isolated_c17_isolatedtests_test_actual_linux_missing_commit_fail_closed`
- L53 G01 `docs_nexus_x10_genesis_test_linux_isolated_c17_isolatedtests_test_authorize_and_precancel`
- L85 G01 `docs_nexus_x10_genesis_test_linux_isolated_c17_isolatedtests_test_concurrent_slot_denial_and_release`
- L30 G01 `docs_nexus_x10_genesis_test_linux_isolated_c17_isolatedtests_test_exact_atlas_fixture_parity_and_release`
- L103 G01 `docs_nexus_x10_genesis_test_linux_isolated_c17_isolatedtests_test_frame_bounds_and_duplicate_refusal`
- L127 G01 `docs_nexus_x10_genesis_test_linux_isolated_c17_isolatedtests_test_inherited_lower_cap_not_raised`
- L59 G01 `docs_nexus_x10_genesis_test_linux_isolated_c17_isolatedtests_test_invalid_or_tampered_fixture`
- L71 G01 `docs_nexus_x10_genesis_test_linux_isolated_c17_isolatedtests_test_native_cancellation_owned_exit`
- L73 G01 `docs_nexus_x10_genesis_test_linux_isolated_c17_isolatedtests_test_native_cancellation_owned_exit_cancel`
- L19 G01 `docs_nexus_x10_genesis_test_linux_isolated_c17_isolatedtests_test_native_parent_readback_and_refusals`
- L119 G01 `docs_nexus_x10_genesis_test_linux_isolated_c17_isolatedtests_test_no_contract_promotion_into_live`
- L93 G01 `docs_nexus_x10_genesis_test_linux_isolated_c17_isolatedtests_test_pressure_guard_rejects_before_worker`
- L108 G01 `docs_nexus_x10_genesis_test_linux_isolated_c17_isolatedtests_test_result_binding_and_parity_attack`
- L1 G01 `docs_nexus_x10_genesis_test_linux_isolated_c17_rationale_1`

## docs/nexus-x10/multiverse.js

- L1–13:0 `run` (function_declaration)
- L2–2:36 `run.<callback@2:36>` (arrow_function)
- L2–2:140 `run.<callback@2:140>` (arrow_function)
- L3–3:0 `run.fork` (function_declaration)
- L5–5:69 `run.decode` (function_declaration)
- L5–5:144 `run.decode.<callback@5:144>` (arrow_function)
- L5–5:157 `run.decode.<callback@5:144>.<callback@5:157>` (arrow_function)
- L7–7:16 `run.check` (function_declaration)
- L1 G01 `docs_nexus_x10_multiverse`
- L1 G01 `docs_nexus_x10_multiverse_run`
- L7 G01 `docs_nexus_x10_multiverse_run_check`
- L5 G01 `docs_nexus_x10_multiverse_run_decode`
- L3 G01 `docs_nexus_x10_multiverse_run_fork`

## docs/nexus-x10/selection.js

- L1–10:0 `run` (function_declaration)
- L2–2:11 `run.scan` (arrow_function)
- L2–2:27 `run.scan.<callback@2:27>` (arrow_function)
- L3–3:14 `run.indexed` (arrow_function)
- L3–3:57 `run.indexed.<callback@3:57>` (arrow_function)
- L4–4:25 `run.<callback@4:25>` (arrow_function)
- L4–4:57 `run.<callback@4:25>.<callback@4:57>` (arrow_function)
- L4–4:93 `run.<callback@4:25>.<callback@4:93>` (arrow_function)
- L5–5:13 `run.choose` (arrow_function)
- L1 G01 `docs_nexus_x10_selection`
- L1 G01 `docs_nexus_x10_selection_run`

## research/bce-executable-memory/BCE-008-B/benchmark.py

- L8–9:0 `timed` (FunctionDef)
- L11–15:0 `median` (FunctionDef)
- L17–18:0 `peak` (FunctionDef)
- L26–30:4 `baseline_build` (FunctionDef)
- L32–35:4 `combined_build` (FunctionDef)
- L40–41:4 `inv` (FunctionDef)
- L52–58:4 `bfs` (FunctionDef)
- L60–61:4 `core` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_008_b_benchmark`
- L26 G01 `research_bce_executable_memory_bce_008_b_benchmark_baseline_build`
- L52 G01 `research_bce_executable_memory_bce_008_b_benchmark_bfs`
- L32 G01 `research_bce_executable_memory_bce_008_b_benchmark_combined_build`
- L60 G01 `research_bce_executable_memory_bce_008_b_benchmark_core`
- L40 G01 `research_bce_executable_memory_bce_008_b_benchmark_inv`
- L11 G01 `research_bce_executable_memory_bce_008_b_benchmark_median`
- L17 G01 `research_bce_executable_memory_bce_008_b_benchmark_peak`
- L1 G01 `research_bce_executable_memory_bce_008_b_benchmark_rationale_1`
- L8 G01 `research_bce_executable_memory_bce_008_b_benchmark_timed`

## research/bce-executable-memory/BCE-008-B/genesis.py

- L17–17:0 `Hold` (ClassDef)
- L19–19:0 `canonical` (FunctionDef)
- L20–20:0 `digest` (FunctionDef)
- L21–25:0 `validate_value` (FunctionDef)
- L27–34:0 `validate_rule` (FunctionDef)
- L36–62:0 `Tree` (ClassDef)
- L38–48:4 `Tree.__init__` (FunctionDef)
- L50–50:4 `Tree.tags` (FunctionDef)
- L51–62:4 `Tree.find` (FunctionDef)
- L54–61:8 `Tree.find.visit` (FunctionDef)
- L64–154:0 `Engine` (ClassDef)
- L65–71:4 `Engine.__init__` (FunctionDef)
- L72–72:4 `Engine.close` (FunctionDef)
- L73–80:4 `Engine.active` (FunctionDef)
- L81–90:4 `Engine.register` (FunctionDef)
- L91–95:4 `Engine.revoke` (FunctionDef)
- L96–154:4 `Engine.query` (FunctionDef)
- L98–101:8 `Engine.query.tick` (FunctionDef)
- L115–122:12 `Engine.query.derive` (FunctionDef)
- L157–200:0 `selftest` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_008_b_genesis`
- L19 G01 `research_bce_executable_memory_bce_008_b_genesis_canonical`
- L20 G01 `research_bce_executable_memory_bce_008_b_genesis_digest`
- L64 G01 `research_bce_executable_memory_bce_008_b_genesis_engine`
- L73 G01 `research_bce_executable_memory_bce_008_b_genesis_engine_active`
- L72 G01 `research_bce_executable_memory_bce_008_b_genesis_engine_close`
- L65 G01 `research_bce_executable_memory_bce_008_b_genesis_engine_init`
- L96 G01 `research_bce_executable_memory_bce_008_b_genesis_engine_query`
- L115 G01 `research_bce_executable_memory_bce_008_b_genesis_engine_query_derive`
- L98 G01 `research_bce_executable_memory_bce_008_b_genesis_engine_query_tick`
- L81 G01 `research_bce_executable_memory_bce_008_b_genesis_engine_register`
- L91 G01 `research_bce_executable_memory_bce_008_b_genesis_engine_revoke`
- L17 G01 `research_bce_executable_memory_bce_008_b_genesis_hold`
- L1 G01 `research_bce_executable_memory_bce_008_b_genesis_rationale_1`
- L37 G01 `research_bce_executable_memory_bce_008_b_genesis_rationale_37`
- L157 G01 `research_bce_executable_memory_bce_008_b_genesis_selftest`
- L36 G01 `research_bce_executable_memory_bce_008_b_genesis_tree`
- L51 G01 `research_bce_executable_memory_bce_008_b_genesis_tree_find`
- L54 G01 `research_bce_executable_memory_bce_008_b_genesis_tree_find_visit`
- L38 G01 `research_bce_executable_memory_bce_008_b_genesis_tree_init`
- L50 G01 `research_bce_executable_memory_bce_008_b_genesis_tree_tags`
- L27 G01 `research_bce_executable_memory_bce_008_b_genesis_validate_rule`
- L21 G01 `research_bce_executable_memory_bce_008_b_genesis_validate_value`

## research/bce-executable-memory/BCE-009/adaptive.py

- L14–15:0 `hv` (FunctionDef)
- L17–39:0 `bundle` (FunctionDef)
- L41–42:0 `atom_features` (FunctionDef)
- L44–49:0 `features` (FunctionDef)
- L51–209:0 `AdaptiveCore` (ClassDef)
- L52–58:4 `AdaptiveCore.__init__` (FunctionDef)
- L59–63:4 `AdaptiveCore._index` (FunctionDef)
- L64–68:4 `AdaptiveCore._drop` (FunctionDef)
- L69–72:4 `AdaptiveCore._invalidate` (FunctionDef)
- L73–77:4 `AdaptiveCore.add` (FunctionDef)
- L78–93:4 `AdaptiveCore.revoke` (FunctionDef)
- L94–102:4 `AdaptiveCore.dependencies` (FunctionDef)
- L103–119:4 `AdaptiveCore.demand_plan` (FunctionDef)
- L120–127:4 `AdaptiveCore.head_candidates` (FunctionDef)
- L128–153:4 `AdaptiveCore.query` (FunctionDef)
- L154–161:4 `AdaptiveCore.store_result` (FunctionDef)
- L162–163:4 `AdaptiveCore.evaluate` (FunctionDef)
- L164–165:4 `AdaptiveCore.inspect` (FunctionDef)
- L166–176:4 `AdaptiveCore.suggest` (FunctionDef)
- L178–209:4 `AdaptiveCore.context_suggest` (FunctionDef)
- L197–202:8 `AdaptiveCore.context_suggest.signature` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_009_adaptive`
- L51 G01 `research_bce_executable_memory_bce_009_adaptive_adaptivecore`
- L73 G01 `research_bce_executable_memory_bce_009_adaptive_adaptivecore_add`
- L178 G01 `research_bce_executable_memory_bce_009_adaptive_adaptivecore_context_suggest`
- L197 G01 `research_bce_executable_memory_bce_009_adaptive_adaptivecore_context_suggest_signature`
- L103 G01 `research_bce_executable_memory_bce_009_adaptive_adaptivecore_demand_plan`
- L94 G01 `research_bce_executable_memory_bce_009_adaptive_adaptivecore_dependencies`
- L64 G01 `research_bce_executable_memory_bce_009_adaptive_adaptivecore_drop`
- L162 G01 `research_bce_executable_memory_bce_009_adaptive_adaptivecore_evaluate`
- L120 G01 `research_bce_executable_memory_bce_009_adaptive_adaptivecore_head_candidates`
- L59 G01 `research_bce_executable_memory_bce_009_adaptive_adaptivecore_index`
- L52 G01 `research_bce_executable_memory_bce_009_adaptive_adaptivecore_init`
- L164 G01 `research_bce_executable_memory_bce_009_adaptive_adaptivecore_inspect`
- L69 G01 `research_bce_executable_memory_bce_009_adaptive_adaptivecore_invalidate`
- L128 G01 `research_bce_executable_memory_bce_009_adaptive_adaptivecore_query`
- L78 G01 `research_bce_executable_memory_bce_009_adaptive_adaptivecore_revoke`
- L154 G01 `research_bce_executable_memory_bce_009_adaptive_adaptivecore_store_result`
- L166 G01 `research_bce_executable_memory_bce_009_adaptive_adaptivecore_suggest`
- L41 G01 `research_bce_executable_memory_bce_009_adaptive_atom_features`
- L17 G01 `research_bce_executable_memory_bce_009_adaptive_bundle`
- L44 G01 `research_bce_executable_memory_bce_009_adaptive_features`
- L14 G01 `research_bce_executable_memory_bce_009_adaptive_hv`
- L1 G01 `research_bce_executable_memory_bce_009_adaptive_rationale_1`
- L179 G01 `research_bce_executable_memory_bce_009_adaptive_rationale_179`

## research/bce-executable-memory/BCE-009/reader.html


## research/bce-executable-memory/BCE-009/test_reader_009.py

- L9–9:0 `check` (FunctionDef)
- L12–16:4 `request` (FunctionDef)
- L41–42:8 `load` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_009_test_reader_009`
- L9 G01 `research_bce_executable_memory_bce_009_test_reader_009_check`
- L41 G01 `research_bce_executable_memory_bce_009_test_reader_009_load`
- L1 G01 `research_bce_executable_memory_bce_009_test_reader_009_rationale_1`
- L12 G01 `research_bce_executable_memory_bce_009_test_reader_009_request`

## research/bce-executable-memory/BCE-010-C/packet_worker.py

- L5–59:0 `main` (FunctionDef)
- L12–16:4 `main.emit` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_010_c_packet_worker`
- L5 G01 `research_bce_executable_memory_bce_010_c_packet_worker_main`
- L12 G01 `research_bce_executable_memory_bce_010_c_packet_worker_main_emit`
- L1 G01 `research_bce_executable_memory_bce_010_c_packet_worker_rationale_1`

## research/bce-executable-memory/BCE-011-A/src/main.rs

- L1 G01 `research_bce_executable_memory_bce_011_a_src_main`
- L6 G01 `research_bce_executable_memory_bce_011_a_src_main_handle`
- L24 G01 `research_bce_executable_memory_bce_011_a_src_main_main`
- L5 G01 `research_bce_executable_memory_bce_011_a_src_main_s`

## research/bce-executable-memory/BCE-011-B/Cargo.toml


## research/bce-executable-memory/BCE-011-C/ci_build.py

- L7–8:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_011_c_ci_build`
- L1 G01 `research_bce_executable_memory_bce_011_c_ci_build_rationale_1`
- L7 G01 `research_bce_executable_memory_bce_011_c_ci_build_run`

## research/bce-executable-memory/BCE-011-D/serve.py

- L10–10:0 `fact` (FunctionDef)
- L11–11:0 `rule` (FunctionDef)
- L13–17:0 `seed` (FunctionDef)
- L18–44:0 `serve` (FunctionDef)
- L23–42:8 `serve.Handler` (ClassDef)
- L25–25:12 `serve.Handler.setup` (FunctionDef)
- L26–27:12 `serve.Handler.allowed` (FunctionDef)
- L28–29:12 `serve.Handler.send` (FunctionDef)
- L30–34:12 `serve.Handler.do_GET` (FunctionDef)
- L35–41:12 `serve.Handler.do_POST` (FunctionDef)
- L42–42:12 `serve.Handler.log_message` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_011_d_serve`
- L10 G01 `research_bce_executable_memory_bce_011_d_serve_fact`
- L1 G01 `research_bce_executable_memory_bce_011_d_serve_rationale_1`
- L11 G01 `research_bce_executable_memory_bce_011_d_serve_rule`
- L13 G01 `research_bce_executable_memory_bce_011_d_serve_seed`
- L18 G01 `research_bce_executable_memory_bce_011_d_serve_serve`
- L26 G01 `research_bce_executable_memory_bce_011_d_serve_serve_allowed`
- L30 G01 `research_bce_executable_memory_bce_011_d_serve_serve_do_get`
- L35 G01 `research_bce_executable_memory_bce_011_d_serve_serve_do_post`
- L42 G01 `research_bce_executable_memory_bce_011_d_serve_serve_log_message`
- L28 G01 `research_bce_executable_memory_bce_011_d_serve_serve_send`
- L25 G01 `research_bce_executable_memory_bce_011_d_serve_serve_setup`

## research/bce-executable-memory/BCE-011-D/supervisor.py

- L13–69:0 `bounded` (FunctionDef)
- L23–31:4 `bounded.reader` (FunctionDef)
- L32–34:4 `bounded.writer` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_011_d_supervisor`
- L13 G01 `research_bce_executable_memory_bce_011_d_supervisor_bounded`
- L23 G01 `research_bce_executable_memory_bce_011_d_supervisor_bounded_reader`
- L32 G01 `research_bce_executable_memory_bce_011_d_supervisor_bounded_writer`
- L1 G01 `research_bce_executable_memory_bce_011_d_supervisor_rationale_1`

## research/bce-executable-memory/BCE-011-D/test_runtime.py

- L12–14:0 `ck` (FunctionDef)
- L15–18:0 `Child` (ClassDef)
- L16–18:4 `Child.__init__` (FunctionDef)
- L19–19:0 `digest` (FunctionDef)
- L20–53:0 `tree_batch` (FunctionDef)
- L55–65:0 `protocol` (FunctionDef)
- L67–77:0 `recovery` (FunctionDef)
- L79–93:0 `limits` (FunctionDef)
- L95–99:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_011_d_test_runtime`
- L15 G01 `research_bce_executable_memory_bce_011_d_test_runtime_child`
- L16 G01 `research_bce_executable_memory_bce_011_d_test_runtime_child_init`
- L12 G01 `research_bce_executable_memory_bce_011_d_test_runtime_ck`
- L19 G01 `research_bce_executable_memory_bce_011_d_test_runtime_digest`
- L79 G01 `research_bce_executable_memory_bce_011_d_test_runtime_limits`
- L95 G01 `research_bce_executable_memory_bce_011_d_test_runtime_main`
- L55 G01 `research_bce_executable_memory_bce_011_d_test_runtime_protocol`
- L1 G01 `research_bce_executable_memory_bce_011_d_test_runtime_rationale_1`
- L67 G01 `research_bce_executable_memory_bce_011_d_test_runtime_recovery`
- L20 G01 `research_bce_executable_memory_bce_011_d_test_runtime_tree_batch`

## research/bce-executable-memory/BCE-012/bridge.py

- L11–11:0 `Rejected` (ClassDef)
- L13–14:0 `need` (FunctionDef)
- L15–15:0 `canon` (FunctionDef)
- L16–16:0 `sha` (FunctionDef)
- L17–26:0 `strict` (FunctionDef)
- L19–23:4 `strict.obj` (FunctionDef)
- L24–24:4 `strict.bad` (FunctionDef)
- L28–29:0 `norm` (FunctionDef)
- L31–43:0 `intent` (FunctionDef)
- L45–56:0 `goalcheck` (FunctionDef)
- L60–81:0 `Llama` (ClassDef)
- L61–63:4 `Llama.__init__` (FunctionDef)
- L64–81:4 `Llama.call` (FunctionDef)
- L83–85:0 `file_state` (FunctionDef)
- L87–96:0 `read_cells` (FunctionDef)
- L98–152:0 `verify` (FunctionDef)
- L109–115:4 `verify.bind` (FunctionDef)
- L117–150:4 `verify.walk` (FunctionDef)
- L126–137:12 `verify.walk.guards` (FunctionDef)
- L127–127:16 `verify.walk.guards.val` (FunctionDef)
- L138–148:12 `verify.walk.search` (FunctionDef)
- L154–167:0 `Native` (ClassDef)
- L155–157:4 `Native.__init__` (FunctionDef)
- L158–167:4 `Native.query` (FunctionDef)
- L169–172:0 `render` (FunctionDef)
- L174–175:0 `answer_text` (FunctionDef)
- L177–196:0 `bridge` (FunctionDef)
- L198–201:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_012_bridge`
- L174 G01 `research_bce_executable_memory_bce_012_bridge_answer_text`
- L177 G01 `research_bce_executable_memory_bce_012_bridge_bridge`
- L15 G01 `research_bce_executable_memory_bce_012_bridge_canon`
- L83 G01 `research_bce_executable_memory_bce_012_bridge_file_state`
- L45 G01 `research_bce_executable_memory_bce_012_bridge_goalcheck`
- L31 G01 `research_bce_executable_memory_bce_012_bridge_intent`
- L60 G01 `research_bce_executable_memory_bce_012_bridge_llama`
- L64 G01 `research_bce_executable_memory_bce_012_bridge_llama_call`
- L61 G01 `research_bce_executable_memory_bce_012_bridge_llama_init`
- L198 G01 `research_bce_executable_memory_bce_012_bridge_main`
- L154 G01 `research_bce_executable_memory_bce_012_bridge_native`
- L155 G01 `research_bce_executable_memory_bce_012_bridge_native_init`
- L158 G01 `research_bce_executable_memory_bce_012_bridge_native_query`
- L13 G01 `research_bce_executable_memory_bce_012_bridge_need`
- L28 G01 `research_bce_executable_memory_bce_012_bridge_norm`
- L1 G01 `research_bce_executable_memory_bce_012_bridge_rationale_1`
- L32 G01 `research_bce_executable_memory_bce_012_bridge_rationale_32`
- L99 G01 `research_bce_executable_memory_bce_012_bridge_rationale_99`
- L87 G01 `research_bce_executable_memory_bce_012_bridge_read_cells`
- L11 G01 `research_bce_executable_memory_bce_012_bridge_rejected`
- L169 G01 `research_bce_executable_memory_bce_012_bridge_render`
- L16 G01 `research_bce_executable_memory_bce_012_bridge_sha`
- L17 G01 `research_bce_executable_memory_bce_012_bridge_strict`
- L24 G01 `research_bce_executable_memory_bce_012_bridge_strict_bad`
- L19 G01 `research_bce_executable_memory_bce_012_bridge_strict_obj`
- L98 G01 `research_bce_executable_memory_bce_012_bridge_verify`
- L109 G01 `research_bce_executable_memory_bce_012_bridge_verify_bind`
- L117 G01 `research_bce_executable_memory_bce_012_bridge_verify_walk`
- L126 G01 `research_bce_executable_memory_bce_012_bridge_verify_walk_guards`
- L127 G01 `research_bce_executable_memory_bce_012_bridge_verify_walk_guards_val`
- L138 G01 `research_bce_executable_memory_bce_012_bridge_verify_walk_search`

## research/bce-executable-memory/BCE-013/ci_build.py

- L5–6:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_013_ci_build`
- L1 G01 `research_bce_executable_memory_bce_013_ci_build_rationale_1`
- L5 G01 `research_bce_executable_memory_bce_013_ci_build_run`

## research/bce-executable-memory/BCE-013/pilot.py

- L16–17:0 `usage` (FunctionDef)
- L19–24:0 `normalized` (FunctionDef)
- L26–68:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_013_pilot`
- L26 G01 `research_bce_executable_memory_bce_013_pilot_main`
- L19 G01 `research_bce_executable_memory_bce_013_pilot_normalized`
- L1 G01 `research_bce_executable_memory_bce_013_pilot_rationale_1`
- L16 G01 `research_bce_executable_memory_bce_013_pilot_usage`

## research/bce-executable-memory/BCE-014/audit.mjs

- L2–52:0 `audit` (function_declaration)
- L3–3:13 `audit.need` (arrow_function)
- L4–4:14 `audit.canon` (arrow_function)
- L4–4:34 `audit.canon.<callback@4:34>` (arrow_function)
- L4–4:129 `audit.canon.<callback@4:34>.<callback@4:129>` (arrow_function)
- L5–5:13 `audit.same` (arrow_function)
- L6–6:14 `audit.parse` (arrow_function)
- L6–6:52 `audit.parse.<callback@6:52>` (arrow_function)
- L7–7:12 `audit.gcd` (arrow_function)
- L8–8:13 `audit.frac` (arrow_function)
- L9–9:18 `audit.normalize` (arrow_function)
- L10–10:12 `audit.sum` (arrow_function)
- L10–10:26 `audit.sum.<callback@10:26>` (arrow_function)
- L11–11:14 `audit.count` (arrow_function)
- L12–12:14 `audit.usage` (arrow_function)
- L12–12:86 `audit.usage.<callback@12:86>` (arrow_function)
- L12–12:173 `audit.usage.<callback@12:86>.<callback@12:173>` (arrow_function)
- L28–28:22 `audit.<callback@28:22>` (arrow_function)
- L28–28:192 `audit.<callback@28:22>.<callback@28:192>` (arrow_function)
- L32–32:23 `audit.<callback@32:23>` (arrow_function)
- L48–48:98 `audit.<callback@48:98>` (arrow_function)
- L49–49:28 `audit.<callback@49:28>` (arrow_function)
- L51–51:76 `audit.<callback@51:76>` (arrow_function)
- L1 G01 `research_bce_executable_memory_bce_014_audit`
- L2 G01 `research_bce_executable_memory_bce_014_audit_audit`

## research/bce-executable-memory/BCE-017/START_NATIVE.cmd


## research/bce-executable-memory/BCE-017/START_REFERENCE.cmd


## research/bce-executable-memory/BCE-022-R1/benchmark_r1.py

- L8–25:0 `trial` (FunctionDef)
- L27–39:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_022_r1_benchmark_r1`
- L27 G01 `research_bce_executable_memory_bce_022_r1_benchmark_r1_main`
- L1 G01 `research_bce_executable_memory_bce_022_r1_benchmark_r1_rationale_1`
- L8 G01 `research_bce_executable_memory_bce_022_r1_benchmark_r1_trial`

## research/bce-executable-memory/BCE-022-R1/prepare_r1.py

- L9–12:0 `read` (FunctionDef)
- L13–38:0 `build` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_022_r1_prepare_r1`
- L13 G01 `research_bce_executable_memory_bce_022_r1_prepare_r1_build`
- L1 G01 `research_bce_executable_memory_bce_022_r1_prepare_r1_rationale_1`
- L9 G01 `research_bce_executable_memory_bce_022_r1_prepare_r1_read`

## research/bce-executable-memory/BCE-022-R2.1/test_recovery.py

- L17–46:0 `Recovery` (ClassDef)
- L18–20:1 `Recovery.seed` (FunctionDef)
- L21–22:1 `Recovery.rows` (FunctionDef)
- L23–23:1 `Recovery.call` (FunctionDef)
- L24–32:1 `Recovery.test_crash_phases` (FunctionDef)
- L33–37:1 `Recovery.test_locked` (FunctionDef)
- L38–40:1 `Recovery.test_unexpected_sidecar` (FunctionDef)
- L41–43:1 `Recovery.test_existing_destination` (FunctionDef)
- L44–46:1 `Recovery.test_gate_and_phase` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_022_r2_1_test_recovery`
- L1 G01 `research_bce_executable_memory_bce_022_r2_1_test_recovery_rationale_1`
- L17 G01 `research_bce_executable_memory_bce_022_r2_1_test_recovery_recovery`
- L23 G01 `research_bce_executable_memory_bce_022_r2_1_test_recovery_recovery_call`
- L21 G01 `research_bce_executable_memory_bce_022_r2_1_test_recovery_recovery_rows`
- L18 G01 `research_bce_executable_memory_bce_022_r2_1_test_recovery_recovery_seed`
- L24 G01 `research_bce_executable_memory_bce_022_r2_1_test_recovery_recovery_test_crash_phases`
- L41 G01 `research_bce_executable_memory_bce_022_r2_1_test_recovery_recovery_test_existing_destination`
- L44 G01 `research_bce_executable_memory_bce_022_r2_1_test_recovery_recovery_test_gate_and_phase`
- L33 G01 `research_bce_executable_memory_bce_022_r2_1_test_recovery_recovery_test_locked`
- L38 G01 `research_bce_executable_memory_bce_022_r2_1_test_recovery_recovery_test_unexpected_sidecar`

## research/bce-executable-memory/BCE-022-R2/QUALIFY_WINDOWS_R2.cmd


## research/bce-executable-memory/BCE-022-R2/cognition_r2.py

- L16–116:0 `Store` (ClassDef)
- L17–18:4 `Store.runtime` (FunctionDef)
- L19–26:4 `Store.call` (FunctionDef)
- L27–29:4 `Store.publish` (FunctionDef)
- L30–32:4 `Store.capacity` (FunctionDef)
- L33–35:4 `Store.state` (FunctionDef)
- L36–44:4 `Store.preview` (FunctionDef)
- L45–54:4 `Store.commit` (FunctionDef)
- L55–69:4 `Store.page` (FunctionDef)
- L70–91:4 `Store.clues` (FunctionDef)
- L92–116:4 `Store.execute` (FunctionDef)
- L118–151:0 `server` (FunctionDef)
- L120–140:4 `server.Handler` (ClassDef)
- L121–123:8 `server.Handler.send` (FunctionDef)
- L124–129:8 `server.Handler.do_GET` (FunctionDef)
- L130–140:8 `server.Handler.do_POST` (FunctionDef)
- L142–150:4 `server.UI` (ClassDef)
- L143–144:8 `server.UI.do_GET` (FunctionDef)
- L145–150:8 `server.UI.send` (FunctionDef)
- L153–160:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2`
- L153 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2_main`
- L1 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2_rationale_1`
- L118 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2_server`
- L124 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2_server_do_get`
- L130 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2_server_do_post`
- L121 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2_server_send`
- L16 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2_store`
- L19 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2_store_call`
- L30 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2_store_capacity`
- L70 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2_store_clues`
- L45 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2_store_commit`
- L92 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2_store_execute`
- L55 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2_store_page`
- L36 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2_store_preview`
- L27 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2_store_publish`
- L17 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2_store_runtime`
- L33 G01 `research_bce_executable_memory_bce_022_r2_cognition_r2_store_state`

## research/bce-executable-memory/BCE-022/cognition22.py

- L16–109:0 `Store` (ClassDef)
- L17–18:4 `Store.runtime` (FunctionDef)
- L19–21:4 `Store.publish` (FunctionDef)
- L22–24:4 `Store.capacity` (FunctionDef)
- L25–27:4 `Store.state` (FunctionDef)
- L28–36:4 `Store.preview` (FunctionDef)
- L37–46:4 `Store.commit` (FunctionDef)
- L47–61:4 `Store.page` (FunctionDef)
- L62–83:4 `Store.clues` (FunctionDef)
- L84–109:4 `Store.execute` (FunctionDef)
- L111–144:0 `server` (FunctionDef)
- L113–133:4 `server.Handler` (ClassDef)
- L114–116:8 `server.Handler.send` (FunctionDef)
- L117–122:8 `server.Handler.do_GET` (FunctionDef)
- L123–133:8 `server.Handler.do_POST` (FunctionDef)
- L135–143:4 `server.UI` (ClassDef)
- L136–137:8 `server.UI.do_GET` (FunctionDef)
- L138–143:8 `server.UI.send` (FunctionDef)
- L146–153:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_022_cognition22`
- L146 G01 `research_bce_executable_memory_bce_022_cognition22_main`
- L1 G01 `research_bce_executable_memory_bce_022_cognition22_rationale_1`
- L111 G01 `research_bce_executable_memory_bce_022_cognition22_server`
- L117 G01 `research_bce_executable_memory_bce_022_cognition22_server_do_get`
- L123 G01 `research_bce_executable_memory_bce_022_cognition22_server_do_post`
- L114 G01 `research_bce_executable_memory_bce_022_cognition22_server_send`
- L16 G01 `research_bce_executable_memory_bce_022_cognition22_store`
- L22 G01 `research_bce_executable_memory_bce_022_cognition22_store_capacity`
- L62 G01 `research_bce_executable_memory_bce_022_cognition22_store_clues`
- L37 G01 `research_bce_executable_memory_bce_022_cognition22_store_commit`
- L84 G01 `research_bce_executable_memory_bce_022_cognition22_store_execute`
- L47 G01 `research_bce_executable_memory_bce_022_cognition22_store_page`
- L28 G01 `research_bce_executable_memory_bce_022_cognition22_store_preview`
- L19 G01 `research_bce_executable_memory_bce_022_cognition22_store_publish`
- L17 G01 `research_bce_executable_memory_bce_022_cognition22_store_runtime`
- L25 G01 `research_bce_executable_memory_bce_022_cognition22_store_state`

## research/bce-executable-memory/BCE-023-B/portability_gate.py

- L11–12:0 `need` (FunctionDef)
- L14–14:0 `sha` (FunctionDef)
- L15–15:0 `api` (FunctionDef)
- L17–19:0 `data` (FunctionDef)
- L21–67:0 `pe` (FunctionDef)
- L23–24:4 `pe.u` (FunctionDef)
- L36–38:4 `pe.locate` (FunctionDef)
- L39–39:4 `pe.at` (FunctionDef)
- L40–41:4 `pe.string` (FunctionDef)
- L42–43:4 `pe.dll` (FunctionDef)
- L44–46:4 `pe.directory` (FunctionDef)
- L69–69:0 `dependencies` (FunctionDef)
- L71–79:0 `inspect` (FunctionDef)
- L81–92:0 `runtime` (FunctionDef)
- L94–103:0 `verify` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_023_b_portability_gate`
- L15 G01 `research_bce_executable_memory_bce_023_b_portability_gate_api`
- L17 G01 `research_bce_executable_memory_bce_023_b_portability_gate_data`
- L69 G01 `research_bce_executable_memory_bce_023_b_portability_gate_dependencies`
- L71 G01 `research_bce_executable_memory_bce_023_b_portability_gate_inspect`
- L11 G01 `research_bce_executable_memory_bce_023_b_portability_gate_need`
- L21 G01 `research_bce_executable_memory_bce_023_b_portability_gate_pe`
- L39 G01 `research_bce_executable_memory_bce_023_b_portability_gate_pe_at`
- L44 G01 `research_bce_executable_memory_bce_023_b_portability_gate_pe_directory`
- L42 G01 `research_bce_executable_memory_bce_023_b_portability_gate_pe_dll`
- L36 G01 `research_bce_executable_memory_bce_023_b_portability_gate_pe_locate`
- L40 G01 `research_bce_executable_memory_bce_023_b_portability_gate_pe_string`
- L23 G01 `research_bce_executable_memory_bce_023_b_portability_gate_pe_u`
- L1 G01 `research_bce_executable_memory_bce_023_b_portability_gate_rationale_1`
- L81 G01 `research_bce_executable_memory_bce_023_b_portability_gate_runtime`
- L14 G01 `research_bce_executable_memory_bce_023_b_portability_gate_sha`
- L94 G01 `research_bce_executable_memory_bce_023_b_portability_gate_verify`

## research/bce-executable-memory/BCE-023-B/test_runtime_probe.py

- L5–19:0 `Probe` (ClassDef)
- L6–8:4 `Probe.test_loopback` (FunctionDef)
- L9–11:4 `Probe.test_socket_block` (FunctionDef)
- L12–13:4 `Probe.test_socket_permit` (FunctionDef)
- L14–19:4 `Probe.test_module_origin` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_023_b_test_runtime_probe`
- L5 G01 `research_bce_executable_memory_bce_023_b_test_runtime_probe_probe`
- L6 G01 `research_bce_executable_memory_bce_023_b_test_runtime_probe_probe_test_loopback`
- L14 G01 `research_bce_executable_memory_bce_023_b_test_runtime_probe_probe_test_module_origin`
- L9 G01 `research_bce_executable_memory_bce_023_b_test_runtime_probe_probe_test_socket_block`
- L12 G01 `research_bce_executable_memory_bce_023_b_test_runtime_probe_probe_test_socket_permit`
- L1 G01 `research_bce_executable_memory_bce_023_b_test_runtime_probe_rationale_1`

## research/bce-executable-memory/BCE-023/theme.css


## research/bce-executable-memory/BCE-FCR003/public_qualification.py

- L18–19:0 `save` (FunctionDef)
- L20–31:0 `timed_proc` (FunctionDef)
- L33–58:0 `causal` (FunctionDef)
- L59–126:0 `main` (FunctionDef)
- L99–100:8 `main.semantic` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr003_public_qualification`
- L33 G01 `research_bce_executable_memory_bce_fcr003_public_qualification_causal`
- L59 G01 `research_bce_executable_memory_bce_fcr003_public_qualification_main`
- L99 G01 `research_bce_executable_memory_bce_fcr003_public_qualification_main_semantic`
- L1 G01 `research_bce_executable_memory_bce_fcr003_public_qualification_rationale_1`
- L34 G01 `research_bce_executable_memory_bce_fcr003_public_qualification_rationale_34`
- L18 G01 `research_bce_executable_memory_bce_fcr003_public_qualification_save`
- L20 G01 `research_bce_executable_memory_bce_fcr003_public_qualification_timed_proc`

## research/bce-executable-memory/BCE-FCR003/replay.py

- L10–30:0 `main` (FunctionDef)
- L13–23:4 `main.guard` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr003_replay`
- L10 G01 `research_bce_executable_memory_bce_fcr003_replay_main`
- L13 G01 `research_bce_executable_memory_bce_fcr003_replay_main_guard`
- L1 G01 `research_bce_executable_memory_bce_fcr003_replay_rationale_1`

## research/bce-executable-memory/BCE-FCR003/test_fcr003.py

- L6–90:0 `VerticalSlice` (ClassDef)
- L8–10:4 `VerticalSlice.setUpClass` (FunctionDef)
- L11–15:4 `VerticalSlice.test_public_fixture` (FunctionDef)
- L16–19:4 `VerticalSlice.test_source_mismatch` (FunctionDef)
- L20–22:4 `VerticalSlice.test_wrong_oracle` (FunctionDef)
- L23–26:4 `VerticalSlice.test_symmetry` (FunctionDef)
- L27–30:4 `VerticalSlice.test_parser` (FunctionDef)
- L31–34:4 `VerticalSlice.test_bad_live_gate` (FunctionDef)
- L35–36:4 `VerticalSlice.test_missing_source` (FunctionDef)
- L37–39:4 `VerticalSlice.test_invalid_state` (FunctionDef)
- L40–42:4 `VerticalSlice.test_tamper_row_receipt` (FunctionDef)
- L43–45:4 `VerticalSlice.test_tamper_dead_receipt` (FunctionDef)
- L46–48:4 `VerticalSlice.test_stale_dependency` (FunctionDef)
- L49–54:4 `VerticalSlice.test_rehashed_wrong_program` (FunctionDef)
- L55–58:4 `VerticalSlice.test_guard_invalid` (FunctionDef)
- L59–64:4 `VerticalSlice.test_hidden_runtime_and_cycle` (FunctionDef)
- L65–68:4 `VerticalSlice.test_incomplete_table` (FunctionDef)
- L69–71:4 `VerticalSlice.test_type_confusion` (FunctionDef)
- L72–74:4 `VerticalSlice.test_guard_false` (FunctionDef)
- L75–77:4 `VerticalSlice.test_blind_is_not_sealed` (FunctionDef)
- L78–81:4 `VerticalSlice.test_mutation_after_check` (FunctionDef)
- L82–85:4 `VerticalSlice.test_candidate_budget` (FunctionDef)
- L86–90:4 `VerticalSlice.test_source_sham` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003`
- L6 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice`
- L8 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_setupclass`
- L31 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_bad_live_gate`
- L75 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_blind_is_not_sealed`
- L82 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_candidate_budget`
- L72 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_guard_false`
- L55 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_guard_invalid`
- L59 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_hidden_runtime_and_cycle`
- L65 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_incomplete_table`
- L37 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_invalid_state`
- L35 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_missing_source`
- L78 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_mutation_after_check`
- L27 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_parser`
- L11 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_public_fixture`
- L49 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_rehashed_wrong_program`
- L16 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_source_mismatch`
- L86 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_source_sham`
- L46 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_stale_dependency`
- L23 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_symmetry`
- L43 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_tamper_dead_receipt`
- L40 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_tamper_row_receipt`
- L69 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_type_confusion`
- L20 G01 `research_bce_executable_memory_bce_fcr003_test_fcr003_verticalslice_test_wrong_oracle`

## research/bce-executable-memory/BCE-FCR004/codec.py

- L6–8:0 `require` (FunctionDef)
- L11–18:0 `rank` (FunctionDef)
- L21–28:0 `unrank` (FunctionDef)
- L31–38:0 `encode` (FunctionDef)
- L41–81:0 `decode` (FunctionDef)
- L47–52:4 `decode.take` (FunctionDef)
- L65–66:12 `decode.apply` (FunctionDef)
- L71–78:12 `decode.apply` (FunctionDef)
- L84–90:0 `play` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr004_codec`
- L41 G01 `research_bce_executable_memory_bce_fcr004_codec_decode`
- L65 G01 `research_bce_executable_memory_bce_fcr004_codec_decode_apply`
- L47 G01 `research_bce_executable_memory_bce_fcr004_codec_decode_take`
- L31 G01 `research_bce_executable_memory_bce_fcr004_codec_encode`
- L84 G01 `research_bce_executable_memory_bce_fcr004_codec_play`
- L11 G01 `research_bce_executable_memory_bce_fcr004_codec_rank`
- L1 G01 `research_bce_executable_memory_bce_fcr004_codec_rationale_1`
- L6 G01 `research_bce_executable_memory_bce_fcr004_codec_require`
- L21 G01 `research_bce_executable_memory_bce_fcr004_codec_unrank`

## research/bce-executable-memory/BCE-FCR005/judge.py

- L7–41:0 `reference` (FunctionDef)
- L12–16:4 `reference.gates` (FunctionDef)
- L17–21:4 `reference.down` (FunctionDef)
- L44–60:0 `score` (FunctionDef)
- L48–52:4 `score.truth` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr005_judge`
- L1 G01 `research_bce_executable_memory_bce_fcr005_judge_rationale_1`
- L7 G01 `research_bce_executable_memory_bce_fcr005_judge_reference`
- L17 G01 `research_bce_executable_memory_bce_fcr005_judge_reference_down`
- L12 G01 `research_bce_executable_memory_bce_fcr005_judge_reference_gates`
- L44 G01 `research_bce_executable_memory_bce_fcr005_judge_score`
- L48 G01 `research_bce_executable_memory_bce_fcr005_judge_score_truth`

## research/bce-executable-memory/BCE-FCR011/governor11.py

- L9–9:0 `cls` (FunctionDef)
- L10–77:0 `Reclaim` (ClassDef)
- L13–16:4 `Reclaim.__init__` (FunctionDef)
- L17–29:4 `Reclaim.append` (FunctionDef)
- L30–34:4 `Reclaim.retire` (FunctionDef)
- L35–41:4 `Reclaim.set` (FunctionDef)
- L42–50:4 `Reclaim.delete` (FunctionDef)
- L51–53:4 `Reclaim.observe` (FunctionDef)
- L54–54:4 `Reclaim.finish_restore` (FunctionDef)
- L55–58:4 `Reclaim.managed` (FunctionDef)
- L59–59:4 `Reclaim.active` (FunctionDef)
- L60–75:4 `Reclaim.compact` (FunctionDef)
- L76–77:4 `Reclaim.close` (FunctionDef)
- L79–139:0 `Governor` (ClassDef)
- L82–83:4 `Governor.__init__` (FunctionDef)
- L84–84:4 `Governor.__len__` (FunctionDef)
- L86–86:4 `Governor.n` (FunctionDef)
- L88–89:4 `Governor.n` (FunctionDef)
- L90–90:4 `Governor.managed` (FunctionDef)
- L91–92:4 `Governor.get` (FunctionDef)
- L93–93:4 `Governor.set` (FunctionDef)
- L94–94:4 `Governor.delete` (FunctionDef)
- L95–95:4 `Governor.items` (FunctionDef)
- L96–99:4 `Governor.chunks` (FunctionDef)
- L100–100:4 `Governor.active` (FunctionDef)
- L101–107:4 `Governor.check_budget` (FunctionDef)
- L108–114:4 `Governor.migrate` (FunctionDef)
- L115–127:4 `Governor.select` (FunctionDef)
- L128–132:4 `Governor.write` (FunctionDef)
- L133–135:4 `Governor.finish_restore` (FunctionDef)
- L136–137:4 `Governor.compact` (FunctionDef)
- L138–139:4 `Governor.close` (FunctionDef)
- L141–181:0 `ReservedGovernor` (ClassDef)
- L144–153:4 `ReservedGovernor.projected` (FunctionDef)
- L154–171:4 `ReservedGovernor.select` (FunctionDef)
- L172–181:4 `ReservedGovernor.compact` (FunctionDef)
- L183–223:0 `Store` (ClassDef)
- L184–219:4 `Store.__init__` (FunctionDef)
- L220–223:4 `Store.step` (FunctionDef)
- L225–247:0 `trial` (FunctionDef)
- L248–254:0 `fresh` (FunctionDef)
- L255–273:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr011_governor11`
- L9 G01 `research_bce_executable_memory_bce_fcr011_governor11_cls`
- L248 G01 `research_bce_executable_memory_bce_fcr011_governor11_fresh`
- L79 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor`
- L100 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor_active`
- L101 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor_check_budget`
- L96 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor_chunks`
- L138 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor_close`
- L136 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor_compact`
- L94 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor_delete`
- L133 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor_finish_restore`
- L91 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor_get`
- L82 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor_init`
- L95 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor_items`
- L84 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor_len`
- L90 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor_managed`
- L108 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor_migrate`
- L86 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor_n`
- L115 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor_select`
- L93 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor_set`
- L128 G01 `research_bce_executable_memory_bce_fcr011_governor11_governor_write`
- L1 G01 `research_bce_executable_memory_bce_fcr011_governor11_rationale_1`
- L11 G01 `research_bce_executable_memory_bce_fcr011_governor11_rationale_11`
- L142 G01 `research_bce_executable_memory_bce_fcr011_governor11_rationale_142`
- L80 G01 `research_bce_executable_memory_bce_fcr011_governor11_rationale_80`
- L10 G01 `research_bce_executable_memory_bce_fcr011_governor11_reclaim`
- L59 G01 `research_bce_executable_memory_bce_fcr011_governor11_reclaim_active`
- L17 G01 `research_bce_executable_memory_bce_fcr011_governor11_reclaim_append`
- L76 G01 `research_bce_executable_memory_bce_fcr011_governor11_reclaim_close`
- L60 G01 `research_bce_executable_memory_bce_fcr011_governor11_reclaim_compact`
- L42 G01 `research_bce_executable_memory_bce_fcr011_governor11_reclaim_delete`
- L54 G01 `research_bce_executable_memory_bce_fcr011_governor11_reclaim_finish_restore`
- L13 G01 `research_bce_executable_memory_bce_fcr011_governor11_reclaim_init`
- L55 G01 `research_bce_executable_memory_bce_fcr011_governor11_reclaim_managed`
- L51 G01 `research_bce_executable_memory_bce_fcr011_governor11_reclaim_observe`
- L30 G01 `research_bce_executable_memory_bce_fcr011_governor11_reclaim_retire`
- L35 G01 `research_bce_executable_memory_bce_fcr011_governor11_reclaim_set`
- L141 G01 `research_bce_executable_memory_bce_fcr011_governor11_reservedgovernor`
- L172 G01 `research_bce_executable_memory_bce_fcr011_governor11_reservedgovernor_compact`
- L144 G01 `research_bce_executable_memory_bce_fcr011_governor11_reservedgovernor_projected`
- L154 G01 `research_bce_executable_memory_bce_fcr011_governor11_reservedgovernor_select`
- L255 G01 `research_bce_executable_memory_bce_fcr011_governor11_run`
- L183 G01 `research_bce_executable_memory_bce_fcr011_governor11_store`
- L184 G01 `research_bce_executable_memory_bce_fcr011_governor11_store_init`
- L220 G01 `research_bce_executable_memory_bce_fcr011_governor11_store_step`
- L225 G01 `research_bce_executable_memory_bce_fcr011_governor11_trial`

## research/bce-executable-memory/BCE-FCR012/selective_probe.py

- L4–23:0 `fixture` (FunctionDef)
- L24–28:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr012_selective_probe`
- L4 G01 `research_bce_executable_memory_bce_fcr012_selective_probe_fixture`
- L1 G01 `research_bce_executable_memory_bce_fcr012_selective_probe_rationale_1`
- L24 G01 `research_bce_executable_memory_bce_fcr012_selective_probe_run`

## research/bce-executable-memory/BCE-FCR013/continuation.py

- L4–24:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr013_continuation`
- L1 G01 `research_bce_executable_memory_bce_fcr013_continuation_rationale_1`
- L4 G01 `research_bce_executable_memory_bce_fcr013_continuation_run`

## research/bce-executable-memory/BCE-FCR014/Demo-Windows.cmd


## research/bce-executable-memory/BCE-FCR014/atomic_test.py

- L6–17:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr014_atomic_test`
- L6 G01 `research_bce_executable_memory_bce_fcr014_atomic_test_main`
- L1 G01 `research_bce_executable_memory_bce_fcr014_atomic_test_rationale_1`

## research/bce-executable-memory/BCE-FCR014/qualify.py

- L11–13:0 `check` (FunctionDef)
- L14–14:0 `digest` (FunctionDef)
- L15–15:0 `save` (FunctionDef)
- L16–24:0 `call` (FunctionDef)
- L25–26:0 `reduced` (FunctionDef)
- L27–28:0 `result` (FunctionDef)
- L29–30:0 `semantic_digest` (FunctionDef)
- L31–40:0 `db_digest` (FunctionDef)
- L41–73:0 `Oracle` (ClassDef)
- L43–43:4 `Oracle.__init__` (FunctionDef)
- L44–48:4 `Oracle.add` (FunctionDef)
- L49–64:4 `Oracle.expected` (FunctionDef)
- L65–73:4 `Oracle.judge` (FunctionDef)
- L74–74:0 `q` (FunctionDef)
- L76–100:0 `prepare` (FunctionDef)
- L102–170:0 `experiment` (FunctionDef)
- L106–108:4 `experiment.invoke` (FunctionDef)
- L109–111:4 `experiment.load` (FunctionDef)
- L112–122:4 `experiment.ask` (FunctionDef)
- L123–128:4 `experiment.consolidate` (FunctionDef)
- L172–231:0 `faults` (FunctionDef)
- L216–218:4 `faults.reader` (FunctionDef)
- L233–247:0 `source_check` (FunctionDef)
- L249–266:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr014_qualify`
- L16 G01 `research_bce_executable_memory_bce_fcr014_qualify_call`
- L11 G01 `research_bce_executable_memory_bce_fcr014_qualify_check`
- L31 G01 `research_bce_executable_memory_bce_fcr014_qualify_db_digest`
- L14 G01 `research_bce_executable_memory_bce_fcr014_qualify_digest`
- L102 G01 `research_bce_executable_memory_bce_fcr014_qualify_experiment`
- L112 G01 `research_bce_executable_memory_bce_fcr014_qualify_experiment_ask`
- L123 G01 `research_bce_executable_memory_bce_fcr014_qualify_experiment_consolidate`
- L106 G01 `research_bce_executable_memory_bce_fcr014_qualify_experiment_invoke`
- L109 G01 `research_bce_executable_memory_bce_fcr014_qualify_experiment_load`
- L172 G01 `research_bce_executable_memory_bce_fcr014_qualify_faults`
- L216 G01 `research_bce_executable_memory_bce_fcr014_qualify_faults_reader`
- L249 G01 `research_bce_executable_memory_bce_fcr014_qualify_main`
- L41 G01 `research_bce_executable_memory_bce_fcr014_qualify_oracle`
- L44 G01 `research_bce_executable_memory_bce_fcr014_qualify_oracle_add`
- L49 G01 `research_bce_executable_memory_bce_fcr014_qualify_oracle_expected`
- L43 G01 `research_bce_executable_memory_bce_fcr014_qualify_oracle_init`
- L65 G01 `research_bce_executable_memory_bce_fcr014_qualify_oracle_judge`
- L76 G01 `research_bce_executable_memory_bce_fcr014_qualify_prepare`
- L74 G01 `research_bce_executable_memory_bce_fcr014_qualify_q`
- L1 G01 `research_bce_executable_memory_bce_fcr014_qualify_rationale_1`
- L42 G01 `research_bce_executable_memory_bce_fcr014_qualify_rationale_42`
- L25 G01 `research_bce_executable_memory_bce_fcr014_qualify_reduced`
- L27 G01 `research_bce_executable_memory_bce_fcr014_qualify_result`
- L15 G01 `research_bce_executable_memory_bce_fcr014_qualify_save`
- L29 G01 `research_bce_executable_memory_bce_fcr014_qualify_semantic_digest`
- L233 G01 `research_bce_executable_memory_bce_fcr014_qualify_source_check`

## research/bce-executable-memory/BCE-FCR015/brain_container.py

- L19–19:0 `BrainError` (ClassDef)
- L20–20:0 `Paused` (ClassDef)
- L21–22:0 `require` (FunctionDef)
- L23–24:0 `canonical` (FunctionDef)
- L25–29:0 `unique` (FunctionDef)
- L30–32:0 `decode` (FunctionDef)
- L33–34:0 `sync` (FunctionDef)
- L35–39:0 `sync_dir` (FunctionDef)
- L40–40:0 `stage_path` (FunctionDef)
- L41–42:0 `regular` (FunctionDef)
- L44–50:0 `opened` (FunctionDef)
- L51–52:0 `stable` (FunctionDef)
- L53–54:0 `exact` (FunctionDef)
- L55–59:0 `digest_range` (FunctionDef)
- L60–67:0 `Segment` (ClassDef)
- L62–62:4 `Segment.__init__` (FunctionDef)
- L63–63:4 `Segment.tell` (FunctionDef)
- L64–64:4 `Segment.read` (FunctionDef)
- L65–67:4 `Segment.seek` (FunctionDef)
- L69–95:0 `safe_ir` (FunctionDef)
- L97–107:0 `ir_for` (FunctionDef)
- L108–113:0 `state_write` (FunctionDef)
- L114–117:0 `state_read` (FunctionDef)
- L119–136:0 `lock` (FunctionDef)
- L138–143:0 `ReadLedger` (ClassDef)
- L140–141:4 `ReadLedger.__init__` (FunctionDef)
- L142–142:4 `ReadLedger.add` (FunctionDef)
- L143–143:4 `ReadLedger.snapshot` (FunctionDef)
- L145–156:0 `RangeView` (ClassDef)
- L147–148:4 `RangeView.__init__` (FunctionDef)
- L149–149:4 `RangeView.tell` (FunctionDef)
- L150–152:4 `RangeView.seek` (FunctionDef)
- L153–156:4 `RangeView.read` (FunctionDef)
- L158–193:0 `VerifiedAccess` (ClassDef)
- L163–165:4 `VerifiedAccess.__init__` (FunctionDef)
- L166–168:4 `VerifiedAccess.invalidate` (FunctionDef)
- L169–192:4 `VerifiedAccess.read_at` (FunctionDef)
- L193–193:4 `VerifiedAccess.segment` (FunctionDef)
- L195–237:0 `scan_manifest` (FunctionDef)
- L238–239:0 `read_manifest` (FunctionDef)
- L240–242:0 `manifest` (FunctionDef)
- L243–248:0 `verify` (FunctionDef)
- L250–273:0 `VerifiedReader` (ClassDef)
- L252–257:4 `VerifiedReader._bind` (FunctionDef)
- L258–261:4 `VerifiedReader.check` (FunctionDef)
- L262–263:4 `VerifiedReader.segment` (FunctionDef)
- L264–269:4 `VerifiedReader.read` (FunctionDef)
- L270–270:4 `VerifiedReader.stats` (FunctionDef)
- L271–273:4 `VerifiedReader.invalidate` (FunctionDef)
- L274–290:0 `BrainReader` (ClassDef)
- L276–278:4 `BrainReader.__init__` (FunctionDef)
- L279–285:4 `BrainReader.__enter__` (FunctionDef)
- L286–290:4 `BrainReader.__exit__` (FunctionDef)
- L291–292:0 `read_tensor` (FunctionDef)
- L294–297:0 `dir_identity` (FunctionDef)
- L298–299:0 `pinned_dir` (FunctionDef)
- L300–301:0 `same_file` (FunctionDef)
- L302–304:0 `publish_link` (FunctionDef)
- L305–321:0 `probe_publication` (FunctionDef)
- L323–328:0 `recovery_reader` (FunctionDef)
- L330–445:0 `build` (FunctionDef)
- L343–344:4 `build.event` (FunctionDef)
- L363–364:16 `build.dirs` (FunctionDef)
- L374–377:16 `build.checkpoint` (FunctionDef)
- L380–380:20 `build.matches` (FunctionDef)
- L447–455:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_brain_container`
- L19 G01 `research_bce_executable_memory_bce_fcr015_brain_container_brainerror`
- L274 G01 `research_bce_executable_memory_bce_fcr015_brain_container_brainreader`
- L279 G01 `research_bce_executable_memory_bce_fcr015_brain_container_brainreader_enter`
- L286 G01 `research_bce_executable_memory_bce_fcr015_brain_container_brainreader_exit`
- L276 G01 `research_bce_executable_memory_bce_fcr015_brain_container_brainreader_init`
- L330 G01 `research_bce_executable_memory_bce_fcr015_brain_container_build`
- L374 G01 `research_bce_executable_memory_bce_fcr015_brain_container_build_checkpoint`
- L363 G01 `research_bce_executable_memory_bce_fcr015_brain_container_build_dirs`
- L343 G01 `research_bce_executable_memory_bce_fcr015_brain_container_build_event`
- L380 G01 `research_bce_executable_memory_bce_fcr015_brain_container_build_matches`
- L23 G01 `research_bce_executable_memory_bce_fcr015_brain_container_canonical`
- L30 G01 `research_bce_executable_memory_bce_fcr015_brain_container_decode`
- L55 G01 `research_bce_executable_memory_bce_fcr015_brain_container_digest_range`
- L294 G01 `research_bce_executable_memory_bce_fcr015_brain_container_dir_identity`
- L53 G01 `research_bce_executable_memory_bce_fcr015_brain_container_exact`
- L97 G01 `research_bce_executable_memory_bce_fcr015_brain_container_ir_for`
- L119 G01 `research_bce_executable_memory_bce_fcr015_brain_container_lock`
- L447 G01 `research_bce_executable_memory_bce_fcr015_brain_container_main`
- L240 G01 `research_bce_executable_memory_bce_fcr015_brain_container_manifest`
- L44 G01 `research_bce_executable_memory_bce_fcr015_brain_container_opened`
- L20 G01 `research_bce_executable_memory_bce_fcr015_brain_container_paused`
- L298 G01 `research_bce_executable_memory_bce_fcr015_brain_container_pinned_dir`
- L305 G01 `research_bce_executable_memory_bce_fcr015_brain_container_probe_publication`
- L302 G01 `research_bce_executable_memory_bce_fcr015_brain_container_publish_link`
- L145 G01 `research_bce_executable_memory_bce_fcr015_brain_container_rangeview`
- L147 G01 `research_bce_executable_memory_bce_fcr015_brain_container_rangeview_init`
- L153 G01 `research_bce_executable_memory_bce_fcr015_brain_container_rangeview_read`
- L150 G01 `research_bce_executable_memory_bce_fcr015_brain_container_rangeview_seek`
- L149 G01 `research_bce_executable_memory_bce_fcr015_brain_container_rangeview_tell`
- L1 G01 `research_bce_executable_memory_bce_fcr015_brain_container_rationale_1`
- L139 G01 `research_bce_executable_memory_bce_fcr015_brain_container_rationale_139`
- L146 G01 `research_bce_executable_memory_bce_fcr015_brain_container_rationale_146`
- L159 G01 `research_bce_executable_memory_bce_fcr015_brain_container_rationale_159`
- L196 G01 `research_bce_executable_memory_bce_fcr015_brain_container_rationale_196`
- L251 G01 `research_bce_executable_memory_bce_fcr015_brain_container_rationale_251`
- L275 G01 `research_bce_executable_memory_bce_fcr015_brain_container_rationale_275`
- L306 G01 `research_bce_executable_memory_bce_fcr015_brain_container_rationale_306`
- L324 G01 `research_bce_executable_memory_bce_fcr015_brain_container_rationale_324`
- L61 G01 `research_bce_executable_memory_bce_fcr015_brain_container_rationale_61`
- L238 G01 `research_bce_executable_memory_bce_fcr015_brain_container_read_manifest`
- L291 G01 `research_bce_executable_memory_bce_fcr015_brain_container_read_tensor`
- L138 G01 `research_bce_executable_memory_bce_fcr015_brain_container_readledger`
- L142 G01 `research_bce_executable_memory_bce_fcr015_brain_container_readledger_add`
- L140 G01 `research_bce_executable_memory_bce_fcr015_brain_container_readledger_init`
- L143 G01 `research_bce_executable_memory_bce_fcr015_brain_container_readledger_snapshot`
- L323 G01 `research_bce_executable_memory_bce_fcr015_brain_container_recovery_reader`
- L41 G01 `research_bce_executable_memory_bce_fcr015_brain_container_regular`
- L21 G01 `research_bce_executable_memory_bce_fcr015_brain_container_require`
- L69 G01 `research_bce_executable_memory_bce_fcr015_brain_container_safe_ir`
- L300 G01 `research_bce_executable_memory_bce_fcr015_brain_container_same_file`
- L195 G01 `research_bce_executable_memory_bce_fcr015_brain_container_scan_manifest`
- L60 G01 `research_bce_executable_memory_bce_fcr015_brain_container_segment`
- L62 G01 `research_bce_executable_memory_bce_fcr015_brain_container_segment_init`
- L64 G01 `research_bce_executable_memory_bce_fcr015_brain_container_segment_read`
- L65 G01 `research_bce_executable_memory_bce_fcr015_brain_container_segment_seek`
- L63 G01 `research_bce_executable_memory_bce_fcr015_brain_container_segment_tell`
- L51 G01 `research_bce_executable_memory_bce_fcr015_brain_container_stable`
- L40 G01 `research_bce_executable_memory_bce_fcr015_brain_container_stage_path`
- L114 G01 `research_bce_executable_memory_bce_fcr015_brain_container_state_read`
- L108 G01 `research_bce_executable_memory_bce_fcr015_brain_container_state_write`
- L33 G01 `research_bce_executable_memory_bce_fcr015_brain_container_sync`
- L35 G01 `research_bce_executable_memory_bce_fcr015_brain_container_sync_dir`
- L25 G01 `research_bce_executable_memory_bce_fcr015_brain_container_unique`
- L158 G01 `research_bce_executable_memory_bce_fcr015_brain_container_verifiedaccess`
- L163 G01 `research_bce_executable_memory_bce_fcr015_brain_container_verifiedaccess_init`
- L166 G01 `research_bce_executable_memory_bce_fcr015_brain_container_verifiedaccess_invalidate`
- L169 G01 `research_bce_executable_memory_bce_fcr015_brain_container_verifiedaccess_read_at`
- L193 G01 `research_bce_executable_memory_bce_fcr015_brain_container_verifiedaccess_segment`
- L250 G01 `research_bce_executable_memory_bce_fcr015_brain_container_verifiedreader`
- L252 G01 `research_bce_executable_memory_bce_fcr015_brain_container_verifiedreader_bind`
- L258 G01 `research_bce_executable_memory_bce_fcr015_brain_container_verifiedreader_check`
- L271 G01 `research_bce_executable_memory_bce_fcr015_brain_container_verifiedreader_invalidate`
- L264 G01 `research_bce_executable_memory_bce_fcr015_brain_container_verifiedreader_read`
- L262 G01 `research_bce_executable_memory_bce_fcr015_brain_container_verifiedreader_segment`
- L270 G01 `research_bce_executable_memory_bce_fcr015_brain_container_verifiedreader_stats`
- L243 G01 `research_bce_executable_memory_bce_fcr015_brain_container_verify`

## research/bce-executable-memory/BCE-FCR015/brain_session.py

- L9–13:0 `LeaseSegment` (ClassDef)
- L10–10:4 `LeaseSegment.__init__` (FunctionDef)
- L11–11:4 `LeaseSegment.tell` (FunctionDef)
- L12–12:4 `LeaseSegment.seek` (FunctionDef)
- L13–13:4 `LeaseSegment.read` (FunctionDef)
- L15–45:0 `ReaderLease` (ClassDef)
- L17–18:4 `ReaderLease.__init__` (FunctionDef)
- L19–28:4 `ReaderLease.__enter__` (FunctionDef)
- L29–33:4 `ReaderLease.check` (FunctionDef)
- L34–35:4 `ReaderLease.segment` (FunctionDef)
- L36–41:4 `ReaderLease.read` (FunctionDef)
- L42–42:4 `ReaderLease.stats` (FunctionDef)
- L43–45:4 `ReaderLease.__exit__` (FunctionDef)
- L47–103:0 `BrainSession` (ClassDef)
- L54–59:4 `BrainSession.__init__` (FunctionDef)
- L60–68:4 `BrainSession.__enter__` (FunctionDef)
- L69–69:4 `BrainSession._thread` (FunctionDef)
- L70–76:4 `BrainSession._check` (FunctionDef)
- L77–78:4 `BrainSession.lease` (FunctionDef)
- L79–87:4 `BrainSession._acquire` (FunctionDef)
- L88–90:4 `BrainSession.verify` (FunctionDef)
- L91–95:4 `BrainSession._release` (FunctionDef)
- L96–99:4 `BrainSession.invalidate` (FunctionDef)
- L100–100:4 `BrainSession.stats` (FunctionDef)
- L101–103:4 `BrainSession.__exit__` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_brain_session`
- L47 G01 `research_bce_executable_memory_bce_fcr015_brain_session_brainsession`
- L79 G01 `research_bce_executable_memory_bce_fcr015_brain_session_brainsession_acquire`
- L70 G01 `research_bce_executable_memory_bce_fcr015_brain_session_brainsession_check`
- L60 G01 `research_bce_executable_memory_bce_fcr015_brain_session_brainsession_enter`
- L101 G01 `research_bce_executable_memory_bce_fcr015_brain_session_brainsession_exit`
- L54 G01 `research_bce_executable_memory_bce_fcr015_brain_session_brainsession_init`
- L96 G01 `research_bce_executable_memory_bce_fcr015_brain_session_brainsession_invalidate`
- L77 G01 `research_bce_executable_memory_bce_fcr015_brain_session_brainsession_lease`
- L91 G01 `research_bce_executable_memory_bce_fcr015_brain_session_brainsession_release`
- L100 G01 `research_bce_executable_memory_bce_fcr015_brain_session_brainsession_stats`
- L69 G01 `research_bce_executable_memory_bce_fcr015_brain_session_brainsession_thread`
- L88 G01 `research_bce_executable_memory_bce_fcr015_brain_session_brainsession_verify`
- L9 G01 `research_bce_executable_memory_bce_fcr015_brain_session_leasesegment`
- L10 G01 `research_bce_executable_memory_bce_fcr015_brain_session_leasesegment_init`
- L13 G01 `research_bce_executable_memory_bce_fcr015_brain_session_leasesegment_read`
- L12 G01 `research_bce_executable_memory_bce_fcr015_brain_session_leasesegment_seek`
- L11 G01 `research_bce_executable_memory_bce_fcr015_brain_session_leasesegment_tell`
- L1 G01 `research_bce_executable_memory_bce_fcr015_brain_session_rationale_1`
- L16 G01 `research_bce_executable_memory_bce_fcr015_brain_session_rationale_16`
- L48 G01 `research_bce_executable_memory_bce_fcr015_brain_session_rationale_48`
- L15 G01 `research_bce_executable_memory_bce_fcr015_brain_session_readerlease`
- L29 G01 `research_bce_executable_memory_bce_fcr015_brain_session_readerlease_check`
- L19 G01 `research_bce_executable_memory_bce_fcr015_brain_session_readerlease_enter`
- L43 G01 `research_bce_executable_memory_bce_fcr015_brain_session_readerlease_exit`
- L17 G01 `research_bce_executable_memory_bce_fcr015_brain_session_readerlease_init`
- L36 G01 `research_bce_executable_memory_bce_fcr015_brain_session_readerlease_read`
- L34 G01 `research_bce_executable_memory_bce_fcr015_brain_session_readerlease_segment`
- L42 G01 `research_bce_executable_memory_bce_fcr015_brain_session_readerlease_stats`

## research/bce-executable-memory/BCE-FCR015/cer_foundation.py

- L12–12:0 `Hold` (ClassDef)
- L13–13:0 `canon` (FunctionDef)
- L14–14:0 `sha` (FunctionDef)
- L18–31:0 `validate` (FunctionDef)
- L33–43:0 `apply` (FunctionDef)
- L45–56:0 `Catalog` (ClassDef)
- L47–54:4 `Catalog.__init__` (FunctionDef)
- L55–55:4 `Catalog.close` (FunctionDef)
- L56–56:4 `Catalog.producers` (FunctionDef)
- L58–68:0 `Session` (ClassDef)
- L59–61:4 `Session.__init__` (FunctionDef)
- L62–64:4 `Session.acquire` (FunctionDef)
- L65–67:4 `Session.revoke` (FunctionDef)
- L68–68:4 `Session.query` (FunctionDef)
- L70–127:0 `Query` (ClassDef)
- L72–74:4 `Query.__init__` (FunctionDef)
- L75–77:4 `Query.tick` (FunctionDef)
- L78–80:4 `Query.mute` (FunctionDef)
- L81–83:4 `Query.restore` (FunctionDef)
- L84–127:4 `Query.run` (FunctionDef)
- L86–86:8 `Query.run.result` (FunctionDef)
- L130–141:0 `reference` (FunctionDef)
- L143–163:0 `missing_sets` (FunctionDef)
- L148–162:4 `missing_sets.visit` (FunctionDef)
- L165–180:0 `curriculum` (FunctionDef)
- L171–171:4 `curriculum.utility` (FunctionDef)
- L182–193:0 `consolidate` (FunctionDef)
- L195–227:0 `CompiledPlan` (ClassDef)
- L199–216:4 `CompiledPlan.__init__` (FunctionDef)
- L202–213:8 `CompiledPlan.__init__.visit` (FunctionDef)
- L217–227:4 `CompiledPlan.run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation`
- L33 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_apply`
- L13 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_canon`
- L45 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_catalog`
- L55 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_catalog_close`
- L47 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_catalog_init`
- L56 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_catalog_producers`
- L195 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_compiledplan`
- L199 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_compiledplan_init`
- L202 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_compiledplan_init_visit`
- L217 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_compiledplan_run`
- L182 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_consolidate`
- L165 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_curriculum`
- L171 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_curriculum_utility`
- L12 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_hold`
- L143 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_missing_sets`
- L148 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_missing_sets_visit`
- L70 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_query`
- L72 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_query_init`
- L78 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_query_mute`
- L81 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_query_restore`
- L84 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_query_run`
- L86 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_query_run_result`
- L75 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_query_tick`
- L1 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_rationale_1`
- L144 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_rationale_144`
- L183 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_rationale_183`
- L196 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_rationale_196`
- L46 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_rationale_46`
- L71 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_rationale_71`
- L130 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_reference`
- L58 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_session`
- L62 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_session_acquire`
- L59 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_session_init`
- L68 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_session_query`
- L65 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_session_revoke`
- L14 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_sha`
- L18 G01 `research_bce_executable_memory_bce_fcr015_cer_foundation_validate`

## research/bce-executable-memory/BCE-FCR015/cognitive_ops.py

- L9–10:0 `canonical` (FunctionDef)
- L11–11:0 `digest` (FunctionDef)
- L12–14:0 `permutation` (FunctionDef)
- L15–21:0 `compile_operator` (FunctionDef)
- L22–26:0 `evaluate` (FunctionDef)
- L27–46:0 `learn` (FunctionDef)
- L47–58:0 `smoke` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_cognitive_ops`
- L9 G01 `research_bce_executable_memory_bce_fcr015_cognitive_ops_canonical`
- L15 G01 `research_bce_executable_memory_bce_fcr015_cognitive_ops_compile_operator`
- L11 G01 `research_bce_executable_memory_bce_fcr015_cognitive_ops_digest`
- L22 G01 `research_bce_executable_memory_bce_fcr015_cognitive_ops_evaluate`
- L27 G01 `research_bce_executable_memory_bce_fcr015_cognitive_ops_learn`
- L12 G01 `research_bce_executable_memory_bce_fcr015_cognitive_ops_permutation`
- L1 G01 `research_bce_executable_memory_bce_fcr015_cognitive_ops_rationale_1`
- L47 G01 `research_bce_executable_memory_bce_fcr015_cognitive_ops_smoke`

## research/bce-executable-memory/BCE-FCR015/contextual_operator.py

- L14–15:0 `require` (FunctionDef)
- L16–26:0 `shapes` (FunctionDef)
- L18–18:4 `shapes.norm` (FunctionDef)
- L19–19:4 `shapes.lin` (FunctionDef)
- L28–29:0 `hashfile` (FunctionDef)
- L30–35:0 `npy` (FunctionDef)
- L36–71:0 `Archive` (ClassDef)
- L37–61:4 `Archive.__init__` (FunctionDef)
- L62–62:4 `Archive.close` (FunctionDef)
- L63–71:4 `Archive.array` (FunctionDef)
- L72–88:0 `tokenize` (FunctionDef)
- L89–93:0 `gelu` (FunctionDef)
- L94–113:0 `forward` (FunctionDef)
- L96–96:4 `forward.linear` (FunctionDef)
- L97–99:4 `forward.norm` (FunctionDef)
- L104–104:8 `forward.split` (FunctionDef)
- L114–119:0 `execute` (FunctionDef)
- L120–122:0 `read` (FunctionDef)
- L123–126:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator`
- L36 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_archive`
- L63 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_archive_array`
- L62 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_archive_close`
- L37 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_archive_init`
- L114 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_execute`
- L94 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_forward`
- L96 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_forward_linear`
- L97 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_forward_norm`
- L104 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_forward_split`
- L89 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_gelu`
- L28 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_hashfile`
- L30 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_npy`
- L1 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_rationale_1`
- L120 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_read`
- L14 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_require`
- L123 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_run`
- L16 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_shapes`
- L19 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_shapes_lin`
- L18 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_shapes_norm`
- L72 G01 `research_bce_executable_memory_bce_fcr015_contextual_operator_tokenize`

## research/bce-executable-memory/BCE-FCR015/studio_help.py

- L29–56:0 `HoverGate` (ClassDef)
- L31–33:4 `HoverGate.__init__` (FunctionDef)
- L34–37:4 `HoverGate.clear` (FunctionDef)
- L38–45:4 `HoverGate.enter` (FunctionDef)
- L42–44:8 `HoverGate.enter.fire` (FunctionDef)
- L46–52:4 `HoverGate.leave` (FunctionDef)
- L49–51:8 `HoverGate.leave.fire` (FunctionDef)
- L53–53:4 `HoverGate.keep` (FunctionDef)
- L54–55:4 `HoverGate.persistent` (FunctionDef)
- L56–56:4 `HoverGate.enable` (FunctionDef)
- L58–112:0 `TkHelp` (ClassDef)
- L59–61:4 `TkHelp.__init__` (FunctionDef)
- L62–69:4 `TkHelp.hide` (FunctionDef)
- L70–70:4 `TkHelp.dismiss` (FunctionDef)
- L71–96:4 `TkHelp.show` (FunctionDef)
- L97–105:4 `TkHelp.attach` (FunctionDef)
- L103–103:8 `TkHelp.attach.f1` (FunctionDef)
- L106–112:4 `TkHelp.pair` (FunctionDef)
- L146–149:0 `legacy_help_key` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_studio_help`
- L29 G01 `research_bce_executable_memory_bce_fcr015_studio_help_hovergate`
- L34 G01 `research_bce_executable_memory_bce_fcr015_studio_help_hovergate_clear`
- L56 G01 `research_bce_executable_memory_bce_fcr015_studio_help_hovergate_enable`
- L38 G01 `research_bce_executable_memory_bce_fcr015_studio_help_hovergate_enter`
- L42 G01 `research_bce_executable_memory_bce_fcr015_studio_help_hovergate_enter_fire`
- L31 G01 `research_bce_executable_memory_bce_fcr015_studio_help_hovergate_init`
- L53 G01 `research_bce_executable_memory_bce_fcr015_studio_help_hovergate_keep`
- L46 G01 `research_bce_executable_memory_bce_fcr015_studio_help_hovergate_leave`
- L49 G01 `research_bce_executable_memory_bce_fcr015_studio_help_hovergate_leave_fire`
- L54 G01 `research_bce_executable_memory_bce_fcr015_studio_help_hovergate_persistent`
- L146 G01 `research_bce_executable_memory_bce_fcr015_studio_help_legacy_help_key`
- L1 G01 `research_bce_executable_memory_bce_fcr015_studio_help_rationale_1`
- L30 G01 `research_bce_executable_memory_bce_fcr015_studio_help_rationale_30`
- L58 G01 `research_bce_executable_memory_bce_fcr015_studio_help_tkhelp`
- L97 G01 `research_bce_executable_memory_bce_fcr015_studio_help_tkhelp_attach`
- L103 G01 `research_bce_executable_memory_bce_fcr015_studio_help_tkhelp_attach_f1`
- L70 G01 `research_bce_executable_memory_bce_fcr015_studio_help_tkhelp_dismiss`
- L62 G01 `research_bce_executable_memory_bce_fcr015_studio_help_tkhelp_hide`
- L59 G01 `research_bce_executable_memory_bce_fcr015_studio_help_tkhelp_init`
- L106 G01 `research_bce_executable_memory_bce_fcr015_studio_help_tkhelp_pair`
- L71 G01 `research_bce_executable_memory_bce_fcr015_studio_help_tkhelp_show`

## research/bce-executable-memory/BCE-FCR015/unified_converter.py

- L15–52:0 `convert` (FunctionDef)
- L53–83:0 `replay` (FunctionDef)
- L61–63:4 `replay.finite` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_fcr015_unified_converter`
- L15 G01 `research_bce_executable_memory_bce_fcr015_unified_converter_convert`
- L1 G01 `research_bce_executable_memory_bce_fcr015_unified_converter_rationale_1`
- L53 G01 `research_bce_executable_memory_bce_fcr015_unified_converter_replay`
- L61 G01 `research_bce_executable_memory_bce_fcr015_unified_converter_replay_finite`

## research/bce-executable-memory/BCE-RACA/CAPTURE/report_tools.py

- L13–15:0 `need` (FunctionDef)
- L18–19:0 `ordinary` (FunctionDef)
- L22–25:0 `reports_root` (FunctionDef)
- L28–41:0 `previous_folder` (FunctionDef)
- L44–65:0 `folder` (FunctionDef)
- L68–106:0 `action` (FunctionDef)
- L109–133:0 `wrap` (FunctionDef)
- L110–132:4 `wrap.ReportHandler` (ClassDef)
- L111–116:8 `wrap.ReportHandler.do_GET` (FunctionDef)
- L118–132:8 `wrap.ReportHandler.do_POST` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_capture_report_tools`
- L68 G01 `research_bce_executable_memory_bce_raca_capture_report_tools_action`
- L44 G01 `research_bce_executable_memory_bce_raca_capture_report_tools_folder`
- L13 G01 `research_bce_executable_memory_bce_raca_capture_report_tools_need`
- L18 G01 `research_bce_executable_memory_bce_raca_capture_report_tools_ordinary`
- L28 G01 `research_bce_executable_memory_bce_raca_capture_report_tools_previous_folder`
- L1 G01 `research_bce_executable_memory_bce_raca_capture_report_tools_rationale_1`
- L22 G01 `research_bce_executable_memory_bce_raca_capture_report_tools_reports_root`
- L109 G01 `research_bce_executable_memory_bce_raca_capture_report_tools_wrap`
- L111 G01 `research_bce_executable_memory_bce_raca_capture_report_tools_wrap_do_get`
- L118 G01 `research_bce_executable_memory_bce_raca_capture_report_tools_wrap_do_post`

## research/bce-executable-memory/BCE-RACA/MB1/START_BCE.cmd


## research/bce-executable-memory/BCE-RACA/MB1/mb1_bootstrap.py

- L31–33:0 `need` (FunctionDef)
- L36–37:0 `blob` (FunctionDef)
- L40–41:0 `ordinary` (FunctionDef)
- L44–50:0 `valid_name` (FunctionDef)
- L53–57:0 `checked` (FunctionDef)
- L60–115:0 `Source` (ClassDef)
- L61–88:4 `Source.__init__` (FunctionDef)
- L90–111:4 `Source.read` (FunctionDef)
- L113–115:4 `Source.close` (FunctionDef)
- L118–142:0 `stage` (FunctionDef)
- L145–154:0 `verify_engine` (FunctionDef)
- L157–168:0 `source_choice` (FunctionDef)
- L171–212:0 `prepare` (FunctionDef)
- L215–226:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_bootstrap`
- L36 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_bootstrap_blob`
- L53 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_bootstrap_checked`
- L215 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_bootstrap_main`
- L31 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_bootstrap_need`
- L40 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_bootstrap_ordinary`
- L171 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_bootstrap_prepare`
- L1 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_bootstrap_rationale_1`
- L119 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_bootstrap_rationale_119`
- L60 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_bootstrap_source`
- L157 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_bootstrap_source_choice`
- L113 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_bootstrap_source_close`
- L61 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_bootstrap_source_init`
- L90 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_bootstrap_source_read`
- L118 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_bootstrap_stage`
- L44 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_bootstrap_valid_name`
- L145 G01 `research_bce_executable_memory_bce_raca_mb1_mb1_bootstrap_verify_engine`

## research/bce-executable-memory/BCE-RACA/REPORTS/report_tools.py

- L12–14:0 `need` (FunctionDef)
- L17–18:0 `ordinary` (FunctionDef)
- L21–24:0 `reports_root` (FunctionDef)
- L27–40:0 `previous_folder` (FunctionDef)
- L43–64:0 `folder` (FunctionDef)
- L67–97:0 `action` (FunctionDef)
- L100–124:0 `wrap` (FunctionDef)
- L101–123:4 `wrap.ReportHandler` (ClassDef)
- L102–107:8 `wrap.ReportHandler.do_GET` (FunctionDef)
- L109–123:8 `wrap.ReportHandler.do_POST` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_reports_report_tools`
- L67 G01 `research_bce_executable_memory_bce_raca_reports_report_tools_action`
- L43 G01 `research_bce_executable_memory_bce_raca_reports_report_tools_folder`
- L12 G01 `research_bce_executable_memory_bce_raca_reports_report_tools_need`
- L17 G01 `research_bce_executable_memory_bce_raca_reports_report_tools_ordinary`
- L27 G01 `research_bce_executable_memory_bce_raca_reports_report_tools_previous_folder`
- L1 G01 `research_bce_executable_memory_bce_raca_reports_report_tools_rationale_1`
- L21 G01 `research_bce_executable_memory_bce_raca_reports_report_tools_reports_root`
- L100 G01 `research_bce_executable_memory_bce_raca_reports_report_tools_wrap`
- L102 G01 `research_bce_executable_memory_bce_raca_reports_report_tools_wrap_do_get`
- L109 G01 `research_bce_executable_memory_bce_raca_reports_report_tools_wrap_do_post`

## research/bce-executable-memory/BCE-RACA/UX/test_ux.py

- L14–17:0 `FakeP` (ClassDef)
- L15–15:4 `FakeP.listener` (FunctionDef)
- L16–16:4 `FakeP.process_token` (FunctionDef)
- L17–17:4 `FakeP.observed` (FunctionDef)
- L18–20:0 `FakeR` (ClassDef)
- L20–20:4 `FakeR.margins` (FunctionDef)
- L22–25:0 `wait` (FunctionDef)
- L27–108:0 `UX` (ClassDef)
- L28–31:4 `UX.setUp` (FunctionDef)
- L32–32:4 `UX.tearDown` (FunctionDef)
- L33–35:4 `UX.test_exact_user_greeting_no_worker` (FunctionDef)
- L36–37:4 `UX.test_two_messages_without_model` (FunctionDef)
- L38–43:4 `UX.test_port_rejects_chat_preserves_prompt` (FunctionDef)
- L44–49:4 `UX.test_numeric_bounds_and_digest` (FunctionDef)
- L50–51:4 `UX.test_technical_cancel` (FunctionDef)
- L52–53:4 `UX.test_no_native_lab_no_execution` (FunctionDef)
- L54–60:4 `UX.test_native_answer_requires_receipt` (FunctionDef)
- L61–66:4 `UX.test_async_failure_recovery` (FunctionDef)
- L67–70:4 `UX.test_one_active_operation` (FunctionDef)
- L71–79:4 `UX.test_model_discovery_read_only_and_cpu_consent` (FunctionDef)
- L73–74:8 `UX.test_model_discovery_read_only_and_cpu_consent.local` (FunctionDef)
- L80–82:4 `UX.test_ollama_only_resident_cpu` (FunctionDef)
- L83–89:4 `UX.test_model_context_and_unverified_label` (FunctionDef)
- L85–86:8 `UX.test_model_context_and_unverified_label.local` (FunctionDef)
- L90–94:4 `UX.test_model_changed_no_request` (FunctionDef)
- L95–108:4 `UX.test_http_separation_and_origin` (FunctionDef)
- L97–101:8 `UX.test_http_separation_and_origin.req` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_ux_test_ux`
- L14 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_fakep`
- L15 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_fakep_listener`
- L17 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_fakep_observed`
- L16 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_fakep_process_token`
- L18 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_faker`
- L20 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_faker_margins`
- L27 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux`
- L28 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_setup`
- L32 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_teardown`
- L61 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_test_async_failure_recovery`
- L33 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_test_exact_user_greeting_no_worker`
- L95 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_test_http_separation_and_origin`
- L97 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_test_http_separation_and_origin_req`
- L90 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_test_model_changed_no_request`
- L83 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_test_model_context_and_unverified_label`
- L85 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_test_model_context_and_unverified_label_local`
- L71 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_test_model_discovery_read_only_and_cpu_consent`
- L73 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_test_model_discovery_read_only_and_cpu_consent_local`
- L54 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_test_native_answer_requires_receipt`
- L52 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_test_no_native_lab_no_execution`
- L44 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_test_numeric_bounds_and_digest`
- L80 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_test_ollama_only_resident_cpu`
- L67 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_test_one_active_operation`
- L38 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_test_port_rejects_chat_preserves_prompt`
- L50 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_test_technical_cancel`
- L36 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_ux_test_two_messages_without_model`
- L22 G01 `research_bce_executable_memory_bce_raca_ux_test_ux_wait`

## research/bce-executable-memory/BCE-RACA/UX/ux_app.py

- L35–36:0 `need` (FunctionDef)
- L38–39:0 `sha` (FunctionDef)
- L41–42:0 `text_value` (FunctionDef)
- L44–45:0 `number` (FunctionDef)
- L47–62:0 `validate_prompt` (FunctionDef)
- L64–73:0 `LabJob` (ClassDef)
- L65–69:4 `LabJob.respond` (FunctionDef)
- L70–73:4 `LabJob.cancel` (FunctionDef)
- L76–95:0 `local_json` (FunctionDef)
- L97–109:0 `listener_inventory` (FunctionDef)
- L111–112:0 `model_id` (FunctionDef)
- L114–122:0 `resident_cpu` (FunctionDef)
- L124–170:0 `Brain` (ClassDef)
- L125–125:4 `Brain.__init__` (FunctionDef)
- L126–141:4 `Brain.discover` (FunctionDef)
- L142–145:4 `Brain.select` (FunctionDef)
- L146–151:4 `Brain.check` (FunctionDef)
- L152–167:4 `Brain.complete` (FunctionDef)
- L168–170:4 `Brain.public` (FunctionDef)
- L172–173:0 `text_value_multiline` (FunctionDef)
- L175–180:0 `identify` (FunctionDef)
- L182–242:0 `App` (ClassDef)
- L183–185:4 `App.__init__` (FunctionDef)
- L186–186:4 `App.idle` (FunctionDef)
- L187–188:4 `App.append` (FunctionDef)
- L189–190:4 `App.state` (FunctionDef)
- L191–200:4 `App.task` (FunctionDef)
- L194–199:8 `App.task.run` (FunctionDef)
- L201–210:4 `App.native_run` (FunctionDef)
- L211–216:4 `App.seed` (FunctionDef)
- L212–215:8 `App.seed.go` (FunctionDef)
- L217–223:4 `App.attach` (FunctionDef)
- L224–242:4 `App.chat` (FunctionDef)
- L232–241:12 `App.chat.go` (FunctionDef)
- L245–276:0 `handler` (FunctionDef)
- L247–275:4 `handler.Handler` (ClassDef)
- L248–254:8 `handler.Handler.do_GET` (FunctionDef)
- L255–275:8 `handler.Handler.do_POST` (FunctionDef)
- L278–290:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_ux_ux_app`
- L182 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_app`
- L187 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_app_append`
- L217 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_app_attach`
- L224 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_app_chat`
- L232 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_app_chat_go`
- L186 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_app_idle`
- L183 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_app_init`
- L201 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_app_native_run`
- L211 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_app_seed`
- L212 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_app_seed_go`
- L189 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_app_state`
- L191 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_app_task`
- L194 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_app_task_run`
- L124 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_brain`
- L146 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_brain_check`
- L152 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_brain_complete`
- L126 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_brain_discover`
- L125 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_brain_init`
- L168 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_brain_public`
- L142 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_brain_select`
- L245 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_handler`
- L248 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_handler_do_get`
- L255 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_handler_do_post`
- L175 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_identify`
- L64 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_labjob`
- L70 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_labjob_cancel`
- L65 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_labjob_respond`
- L97 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_listener_inventory`
- L76 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_local_json`
- L278 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_main`
- L111 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_model_id`
- L35 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_need`
- L44 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_number`
- L1 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_rationale_1`
- L48 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_rationale_48`
- L77 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_rationale_77`
- L98 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_rationale_98`
- L114 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_resident_cpu`
- L38 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_sha`
- L41 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_text_value`
- L172 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_text_value_multiline`
- L47 G01 `research_bce_executable_memory_bce_raca_ux_ux_app_validate_prompt`

## research/bce-executable-memory/BCE-RACA/cog002_native_bridge.py

- L22–24:0 `need` (FunctionDef)
- L27–29:0 `sha` (FunctionDef)
- L32–47:0 `source_expression` (FunctionDef)
- L37–43:4 `source_expression.walk` (FunctionDef)
- L50–73:0 `recall` (FunctionDef)
- L76–164:0 `route` (FunctionDef)
- L167–193:0 `demo` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_cog002_native_bridge`
- L167 G01 `research_bce_executable_memory_bce_raca_cog002_native_bridge_demo`
- L22 G01 `research_bce_executable_memory_bce_raca_cog002_native_bridge_need`
- L1 G01 `research_bce_executable_memory_bce_raca_cog002_native_bridge_rationale_1`
- L168 G01 `research_bce_executable_memory_bce_raca_cog002_native_bridge_rationale_168`
- L77 G01 `research_bce_executable_memory_bce_raca_cog002_native_bridge_rationale_77`
- L50 G01 `research_bce_executable_memory_bce_raca_cog002_native_bridge_recall`
- L76 G01 `research_bce_executable_memory_bce_raca_cog002_native_bridge_route`
- L27 G01 `research_bce_executable_memory_bce_raca_cog002_native_bridge_sha`
- L32 G01 `research_bce_executable_memory_bce_raca_cog002_native_bridge_source_expression`
- L37 G01 `research_bce_executable_memory_bce_raca_cog002_native_bridge_source_expression_walk`

## research/bce-executable-memory/BCE-RACA/cog005_product.py

- L26–27:0 `need` (FunctionDef)
- L30–41:0 `commit_free` (FunctionDef)
- L32–35:4 `commit_free.Info` (ClassDef)
- L44–59:0 `listener` (FunctionDef)
- L62–76:0 `process_token` (FunctionDef)
- L79–88:0 `observed` (FunctionDef)
- L91–95:0 `backend` (FunctionDef)
- L98–102:0 `record_dispatch` (FunctionDef)
- L105–117:0 `memory` (FunctionDef)
- L120–126:0 `native_router` (FunctionDef)
- L129–137:0 `native_fixture` (FunctionDef)
- L130–135:4 `native_fixture.routed` (FunctionDef)
- L140–152:0 `direct_fixture` (FunctionDef)
- L155–179:0 `direct_lab` (FunctionDef)
- L165–167:4 `direct_lab.parse` (FunctionDef)
- L182–204:0 `model_factory` (FunctionDef)
- L187–188:4 `model_factory.check` (FunctionDef)
- L197–203:4 `model_factory.Model` (ClassDef)
- L199–199:8 `model_factory.Model.attempts` (FunctionDef)
- L200–203:8 `model_factory.Model.complete` (FunctionDef)
- L207–216:0 `combined` (FunctionDef)
- L219–243:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_cog005_product`
- L91 G01 `research_bce_executable_memory_bce_raca_cog005_product_backend`
- L207 G01 `research_bce_executable_memory_bce_raca_cog005_product_combined`
- L30 G01 `research_bce_executable_memory_bce_raca_cog005_product_commit_free`
- L140 G01 `research_bce_executable_memory_bce_raca_cog005_product_direct_fixture`
- L155 G01 `research_bce_executable_memory_bce_raca_cog005_product_direct_lab`
- L165 G01 `research_bce_executable_memory_bce_raca_cog005_product_direct_lab_parse`
- L44 G01 `research_bce_executable_memory_bce_raca_cog005_product_listener`
- L219 G01 `research_bce_executable_memory_bce_raca_cog005_product_main`
- L105 G01 `research_bce_executable_memory_bce_raca_cog005_product_memory`
- L182 G01 `research_bce_executable_memory_bce_raca_cog005_product_model_factory`
- L199 G01 `research_bce_executable_memory_bce_raca_cog005_product_model_factory_attempts`
- L187 G01 `research_bce_executable_memory_bce_raca_cog005_product_model_factory_check`
- L200 G01 `research_bce_executable_memory_bce_raca_cog005_product_model_factory_complete`
- L129 G01 `research_bce_executable_memory_bce_raca_cog005_product_native_fixture`
- L130 G01 `research_bce_executable_memory_bce_raca_cog005_product_native_fixture_routed`
- L120 G01 `research_bce_executable_memory_bce_raca_cog005_product_native_router`
- L26 G01 `research_bce_executable_memory_bce_raca_cog005_product_need`
- L79 G01 `research_bce_executable_memory_bce_raca_cog005_product_observed`
- L62 G01 `research_bce_executable_memory_bce_raca_cog005_product_process_token`
- L1 G01 `research_bce_executable_memory_bce_raca_cog005_product_rationale_1`
- L98 G01 `research_bce_executable_memory_bce_raca_cog005_product_record_dispatch`

## research/bce-executable-memory/BCE-RACA/evidence/convergence/convergence.js

- L2–118:0 `campaign` (function_declaration)
- L4–4:1 `campaign.rng` (function_declaration)
- L4–4:42 `campaign.rng.<callback@4:42>` (arrow_function)
- L5–5:1 `campaign.shuffle` (function_declaration)
- L6–6:11 `campaign.bit` (arrow_function)
- L6–6:31 `campaign.mod` (arrow_function)
- L8–8:40 `campaign.<callback@8:40>` (arrow_function)
- L9–9:13 `campaign.apply` (arrow_function)
- L10–10:15 `campaign.compose` (arrow_function)
- L11–11:1 `campaign.raw` (function_declaration)
- L12–12:1 `campaign.fresh` (function_declaration)
- L13–13:1 `campaign.total` (function_declaration)
- L13–13:50 `campaign.total.<callback@13:50>` (arrow_function)
- L14–14:1 `campaign.demand` (function_declaration)
- L16–30:1 `campaign.fit` (function_declaration)
- L25–25:24 `campaign.fit.<callback@25:24>` (arrow_function)
- L25–25:59 `campaign.fit.<callback@25:24>.<callback@25:59>` (arrow_function)
- L28–28:54 `campaign.fit.<callback@28:54>` (arrow_function)
- L28–28:75 `campaign.fit.<callback@28:54>.<callback@28:75>` (arrow_function)
- L31–31:1 `campaign.predict` (function_declaration)
- L32–32:1 `campaign.depth` (function_declaration)
- L33–33:1 `campaign.trainPrograms` (function_declaration)
- L33–33:67 `campaign.trainPrograms.<callback@33:67>` (arrow_function)
- L33–33:82 `campaign.trainPrograms.<callback@33:82>` (arrow_function)
- L33–33:98 `campaign.trainPrograms.<callback@33:98>` (arrow_function)
- L34–34:1 `campaign.compile` (function_declaration)
- L36–60:1 `campaign.fold` (function_declaration)
- L37–37:26 `campaign.fold.<callback@37:26>` (arrow_function)
- L37–37:102 `campaign.fold.<callback@37:102>` (arrow_function)
- L37–37:143 `campaign.fold.<callback@37:143>` (arrow_function)
- L48–48:35 `campaign.fold.<callback@48:35>` (arrow_function)
- L53–53:53 `campaign.fold.<callback@53:53>` (arrow_function)
- L53–53:155 `campaign.fold.<callback@53:155>` (arrow_function)
- L55–55:23 `campaign.fold.mark` (function_declaration)
- L58–58:26 `campaign.fold.<callback@58:26>` (arrow_function)
- L64–64:89 `campaign.<callback@64:89>` (arrow_function)
- L65–65:68 `campaign.<callback@65:68>` (arrow_function)
- L65–65:123 `campaign.<callback@65:68>.<callback@65:123>` (arrow_function)
- L66–66:34 `campaign.<callback@66:34>` (arrow_function)
- L67–67:35 `campaign.<callback@67:35>` (arrow_function)
- L67–67:80 `campaign.<callback@67:80>` (arrow_function)
- L70–70:32 `campaign.<callback@70:32>` (arrow_function)
- L70–70:85 `campaign.<callback@70:85>` (arrow_function)
- L70–70:176 `campaign.<callback@70:176>` (arrow_function)
- L71–71:31 `campaign.<callback@71:31>` (arrow_function)
- L92–92:32 `campaign.<callback@92:32>` (arrow_function)
- L92–92:91 `campaign.<callback@92:91>` (arrow_function)
- L94–94:44 `campaign.<callback@94:44>` (arrow_function)
- L102–102:2 `campaign.read` (function_declaration)
- L106–106:95 `campaign.<callback@106:95>` (arrow_function)
- L108–108:55 `campaign.<callback@108:55>` (arrow_function)
- L109–109:40 `campaign.<callback@109:40>` (arrow_function)
- L111–111:11 `campaign.avg` (arrow_function)
- L111–111:27 `campaign.avg.<callback@111:27>` (arrow_function)
- L112–112:13 `campaign.round` (arrow_function)
- L114–114:87 `campaign.<callback@114:87>` (arrow_function)
- L115–115:44 `campaign.<callback@115:44>` (arrow_function)
- L115–115:97 `campaign.<callback@115:97>` (arrow_function)
- L115–115:157 `campaign.<callback@115:157>` (arrow_function)
- L115–115:193 `campaign.<callback@115:193>` (arrow_function)
- L115–115:227 `campaign.<callback@115:227>` (arrow_function)
- L115–115:265 `campaign.<callback@115:265>` (arrow_function)
- L115–115:302 `campaign.<callback@115:302>` (arrow_function)
- L115–115:333 `campaign.<callback@115:333>` (arrow_function)
- L115–115:368 `campaign.<callback@115:368>` (arrow_function)
- L115–115:404 `campaign.<callback@115:404>` (arrow_function)
- L115–115:459 `campaign.<callback@115:459>` (arrow_function)
- L115–115:474 `campaign.<callback@115:459>.<callback@115:474>` (arrow_function)
- L115–115:599 `campaign.<callback@115:599>` (arrow_function)
- L115–115:614 `campaign.<callback@115:599>.<callback@115:614>` (arrow_function)
- L115–115:757 `campaign.<callback@115:757>` (arrow_function)
- L115–115:772 `campaign.<callback@115:757>.<callback@115:772>` (arrow_function)
- L115–115:833 `campaign.<callback@115:833>` (arrow_function)
- L1 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_convergence`
- L2 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_convergence_campaign`
- L34 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_convergence_campaign_compile`
- L14 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_convergence_campaign_demand`
- L32 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_convergence_campaign_depth`
- L16 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_convergence_campaign_fit`
- L36 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_convergence_campaign_fold`
- L55 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_convergence_campaign_fold_mark`
- L12 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_convergence_campaign_fresh`
- L31 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_convergence_campaign_predict`
- L11 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_convergence_campaign_raw`
- L102 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_convergence_campaign_read`
- L4 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_convergence_campaign_rng`
- L5 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_convergence_campaign_shuffle`
- L13 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_convergence_campaign_total`
- L33 G01 `research_bce_executable_memory_bce_raca_evidence_convergence_convergence_campaign_trainprograms`

## research/bce-executable-memory/BCE-RACA/qualify_abstraction.py

- L23–24:0 `need` (FunctionDef)
- L26–27:0 `bound` (FunctionDef)
- L29–37:0 `rules_for` (FunctionDef)
- L39–60:0 `fixture` (FunctionDef)
- L62–92:0 `execute` (FunctionDef)
- L94–99:0 `inspect` (FunctionDef)
- L101–135:0 `train` (FunctionDef)
- L137–148:0 `fit` (FunctionDef)
- L150–153:0 `choice` (FunctionDef)
- L155–161:0 `route` (FunctionDef)
- L163–168:0 `remember` (FunctionDef)
- L170–188:0 `reload_child` (FunctionDef)
- L190–226:0 `run_arm` (FunctionDef)
- L228–247:0 `controls` (FunctionDef)
- L249–303:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_qualify_abstraction`
- L26 G01 `research_bce_executable_memory_bce_raca_qualify_abstraction_bound`
- L150 G01 `research_bce_executable_memory_bce_raca_qualify_abstraction_choice`
- L228 G01 `research_bce_executable_memory_bce_raca_qualify_abstraction_controls`
- L62 G01 `research_bce_executable_memory_bce_raca_qualify_abstraction_execute`
- L137 G01 `research_bce_executable_memory_bce_raca_qualify_abstraction_fit`
- L39 G01 `research_bce_executable_memory_bce_raca_qualify_abstraction_fixture`
- L94 G01 `research_bce_executable_memory_bce_raca_qualify_abstraction_inspect`
- L23 G01 `research_bce_executable_memory_bce_raca_qualify_abstraction_need`
- L1 G01 `research_bce_executable_memory_bce_raca_qualify_abstraction_rationale_1`
- L170 G01 `research_bce_executable_memory_bce_raca_qualify_abstraction_reload_child`
- L163 G01 `research_bce_executable_memory_bce_raca_qualify_abstraction_remember`
- L155 G01 `research_bce_executable_memory_bce_raca_qualify_abstraction_route`
- L29 G01 `research_bce_executable_memory_bce_raca_qualify_abstraction_rules_for`
- L249 G01 `research_bce_executable_memory_bce_raca_qualify_abstraction_run`
- L190 G01 `research_bce_executable_memory_bce_raca_qualify_abstraction_run_arm`
- L101 G01 `research_bce_executable_memory_bce_raca_qualify_abstraction_train`

## research/bce-executable-memory/BCE-RACA/qualify_dream_ci.py

- L18–20:0 `check` (FunctionDef)
- L22–24:0 `gitsha` (FunctionDef)
- L26–27:0 `sha` (FunctionDef)
- L29–30:0 `emit` (FunctionDef)
- L32–107:0 `main` (FunctionDef)
- L41–51:4 `main.run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_qualify_dream_ci`
- L18 G01 `research_bce_executable_memory_bce_raca_qualify_dream_ci_check`
- L29 G01 `research_bce_executable_memory_bce_raca_qualify_dream_ci_emit`
- L22 G01 `research_bce_executable_memory_bce_raca_qualify_dream_ci_gitsha`
- L32 G01 `research_bce_executable_memory_bce_raca_qualify_dream_ci_main`
- L41 G01 `research_bce_executable_memory_bce_raca_qualify_dream_ci_main_run`
- L1 G01 `research_bce_executable_memory_bce_raca_qualify_dream_ci_rationale_1`
- L26 G01 `research_bce_executable_memory_bce_raca_qualify_dream_ci_sha`

## research/bce-executable-memory/BCE-RACA/qualify_structural.py

- L13–14:0 `need` (FunctionDef)
- L16–31:0 `fixture` (FunctionDef)
- L33–35:0 `observed_mask` (FunctionDef)
- L37–53:0 `read_rows` (FunctionDef)
- L55–75:0 `previews` (FunctionDef)
- L77–103:0 `compare` (FunctionDef)
- L86–91:12 `compare.predict` (FunctionDef)
- L105–110:0 `deny` (FunctionDef)
- L112–179:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_raca_qualify_structural`
- L77 G01 `research_bce_executable_memory_bce_raca_qualify_structural_compare`
- L86 G01 `research_bce_executable_memory_bce_raca_qualify_structural_compare_predict`
- L105 G01 `research_bce_executable_memory_bce_raca_qualify_structural_deny`
- L16 G01 `research_bce_executable_memory_bce_raca_qualify_structural_fixture`
- L13 G01 `research_bce_executable_memory_bce_raca_qualify_structural_need`
- L33 G01 `research_bce_executable_memory_bce_raca_qualify_structural_observed_mask`
- L55 G01 `research_bce_executable_memory_bce_raca_qualify_structural_previews`
- L1 G01 `research_bce_executable_memory_bce_raca_qualify_structural_rationale_1`
- L37 G01 `research_bce_executable_memory_bce_raca_qualify_structural_read_rows`
- L112 G01 `research_bce_executable_memory_bce_raca_qualify_structural_run`

## research/bce-executable-memory/BCE-SDM-002/test_defender_trust.py

- L11–119:0 `Policy` (ClassDef)
- L12–13:4 `Policy.accept` (FunctionDef)
- L14–16:4 `Policy.test_registered_signed_provider` (FunctionDef)
- L17–20:4 `Policy.test_automatic_platform_update` (FunctionDef)
- L21–23:4 `Policy.test_same_name_wrong_location` (FunctionDef)
- L24–26:4 `Policy.test_wrong_name_version_ads_traversal` (FunctionDef)
- L27–28:4 `Policy.test_unregistered` (FunctionDef)
- L29–31:4 `Policy.test_signature_failure` (FunctionDef)
- L32–34:4 `Policy.test_unknown_root_or_publisher` (FunctionDef)
- L35–37:4 `Policy.test_incomplete_receipt` (FunctionDef)
- L38–47:4 `Policy.test_existing_origin_guards` (FunctionDef)
- L41–41:8 `Policy.test_existing_origin_guards.reject` (FunctionDef)
- L49–56:4 `Policy.test_registration_variants` (FunctionDef)
- L57–84:4 `Policy.test_discovery_diagnostics` (FunctionDef)
- L58–61:8 `Policy.test_discovery_diagnostics.Key` (ClassDef)
- L59–59:12 `Policy.test_discovery_diagnostics.Key.__init__` (FunctionDef)
- L60–60:12 `Policy.test_discovery_diagnostics.Key.__enter__` (FunctionDef)
- L61–61:12 `Policy.test_discovery_diagnostics.Key.__exit__` (FunctionDef)
- L62–76:8 `Policy.test_discovery_diagnostics.Registry` (ClassDef)
- L66–73:12 `Policy.test_discovery_diagnostics.Registry.OpenKey` (FunctionDef)
- L74–74:12 `Policy.test_discovery_diagnostics.Registry.QueryInfoKey` (FunctionDef)
- L75–75:12 `Policy.test_discovery_diagnostics.Registry.EnumKey` (FunctionDef)
- L76–76:12 `Policy.test_discovery_diagnostics.Registry.QueryValueEx` (FunctionDef)
- L87–102:4 `Policy.test_receipt_coverage` (FunctionDef)
- L93–94:12 `Policy.test_receipt_coverage.write` (FunctionDef)
- L105–119:4 `Policy.test_native_fixture_identity` (FunctionDef)
- L121–122:0 `fixture_need` (FunctionDef)
- L124–138:0 `fixture_directory` (FunctionDef)
- L127–132:4 `fixture_directory.check` (FunctionDef)
- L140–169:0 `fixture_file` (FunctionDef)
- L171–176:0 `diagnostics` (FunctionDef)
- L178–209:0 `observed_receipts` (FunctionDef)
- L211–217:0 `negative` (FunctionDef)
- L219–277:0 `native` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust`
- L171 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_diagnostics`
- L124 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_fixture_directory`
- L127 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_fixture_directory_check`
- L140 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_fixture_file`
- L121 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_fixture_need`
- L219 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_native`
- L211 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_negative`
- L178 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_observed_receipts`
- L11 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy`
- L12 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_accept`
- L17 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_automatic_platform_update`
- L57 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_discovery_diagnostics`
- L60 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_discovery_diagnostics_enter`
- L75 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_discovery_diagnostics_enumkey`
- L61 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_discovery_diagnostics_exit`
- L59 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_discovery_diagnostics_init`
- L66 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_discovery_diagnostics_openkey`
- L74 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_discovery_diagnostics_queryinfokey`
- L76 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_discovery_diagnostics_queryvalueex`
- L38 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_existing_origin_guards`
- L41 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_existing_origin_guards_reject`
- L35 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_incomplete_receipt`
- L105 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_native_fixture_identity`
- L87 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_receipt_coverage`
- L93 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_receipt_coverage_write`
- L14 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_registered_signed_provider`
- L49 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_registration_variants`
- L21 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_same_name_wrong_location`
- L29 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_signature_failure`
- L32 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_unknown_root_or_publisher`
- L27 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_unregistered`
- L24 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_policy_test_wrong_name_version_ads_traversal`
- L1 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_rationale_1`
- L125 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_rationale_125`
- L141 G01 `research_bce_executable_memory_bce_sdm_002_test_defender_trust_rationale_141`

## research/bce-executable-memory/BCE-UCA-003A/autonomous.py

- L5–20:0 `calc` (FunctionDef)
- L21–30:0 `evaluate` (FunctionDef)
- L31–38:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_uca_003a_autonomous`
- L5 G01 `research_bce_executable_memory_bce_uca_003a_autonomous_calc`
- L21 G01 `research_bce_executable_memory_bce_uca_003a_autonomous_evaluate`
- L31 G01 `research_bce_executable_memory_bce_uca_003a_autonomous_main`
- L1 G01 `research_bce_executable_memory_bce_uca_003a_autonomous_rationale_1`

## research/bce-executable-memory/BCE-UCA-MCC-001/experiment.py

- L12–25:0 `cases` (FunctionDef)
- L27–32:0 `learn` (FunctionDef)
- L34–34:0 `weights` (FunctionDef)
- L35–37:0 `choose` (FunctionDef)
- L39–58:0 `solve` (FunctionDef)
- L61–76:0 `mcc` (FunctionDef)
- L78–100:0 `synthetic` (FunctionDef)
- L102–107:0 `label_groups` (FunctionDef)
- L109–120:0 `archived` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_uca_mcc_001_experiment`
- L109 G01 `research_bce_executable_memory_bce_uca_mcc_001_experiment_archived`
- L12 G01 `research_bce_executable_memory_bce_uca_mcc_001_experiment_cases`
- L35 G01 `research_bce_executable_memory_bce_uca_mcc_001_experiment_choose`
- L102 G01 `research_bce_executable_memory_bce_uca_mcc_001_experiment_label_groups`
- L27 G01 `research_bce_executable_memory_bce_uca_mcc_001_experiment_learn`
- L61 G01 `research_bce_executable_memory_bce_uca_mcc_001_experiment_mcc`
- L1 G01 `research_bce_executable_memory_bce_uca_mcc_001_experiment_rationale_1`
- L39 G01 `research_bce_executable_memory_bce_uca_mcc_001_experiment_solve`
- L78 G01 `research_bce_executable_memory_bce_uca_mcc_001_experiment_synthetic`
- L34 G01 `research_bce_executable_memory_bce_uca_mcc_001_experiment_weights`

## research/bce-executable-memory/BCE-UCA-MCC-001/red_team.py

- L5–16:0 `run` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_uca_mcc_001_red_team`
- L1 G01 `research_bce_executable_memory_bce_uca_mcc_001_red_team_rationale_1`
- L5 G01 `research_bce_executable_memory_bce_uca_mcc_001_red_team_run`

## research/bce-executable-memory/BCE-UCA-MCC-007/experiment.py

- L7–7:0 `digest` (FunctionDef)
- L8–13:0 `report` (FunctionDef)
- L15–79:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bce_uca_mcc_007_experiment`
- L7 G01 `research_bce_executable_memory_bce_uca_mcc_007_experiment_digest`
- L15 G01 `research_bce_executable_memory_bce_uca_mcc_007_experiment_main`
- L1 G01 `research_bce_executable_memory_bce_uca_mcc_007_experiment_rationale_1`
- L8 G01 `research_bce_executable_memory_bce_uca_mcc_007_experiment_report`

## research/bce-executable-memory/BCL-MB1/qualify_native_r2.py

- L1 G01 `research_bce_executable_memory_bcl_mb1_qualify_native_r2`
- L1 G01 `research_bce_executable_memory_bcl_mb1_qualify_native_r2_rationale_1`

## research/bce-executable-memory/BCL-MB3/coordinator.py

- L30–32:0 `engine_sha` (FunctionDef)
- L35–41:0 `initialize` (FunctionDef)
- L44–62:0 `Lab` (ClassDef)
- L45–55:4 `Lab.__init__` (FunctionDef)
- L57–62:4 `Lab.call` (FunctionDef)
- L65–68:0 `valid_goal` (FunctionDef)
- L71–87:0 `classify` (FunctionDef)
- L90–107:0 `quarantine` (FunctionDef)
- L110–141:0 `verify_spec` (FunctionDef)
- L144–149:0 `envelope` (FunctionDef)
- L152–462:0 `Coordinator` (ClassDef)
- L153–162:4 `Coordinator.__init__` (FunctionDef)
- L164–168:4 `Coordinator.evaluate` (FunctionDef)
- L170–233:4 `Coordinator._evaluate` (FunctionDef)
- L235–267:4 `Coordinator.extract` (FunctionDef)
- L269–274:4 `Coordinator._check_gap` (FunctionDef)
- L276–319:4 `Coordinator.preview` (FunctionDef)
- L321–334:4 `Coordinator.review_failure` (FunctionDef)
- L336–339:4 `Coordinator._draft` (FunctionDef)
- L341–349:4 `Coordinator.authorize` (FunctionDef)
- L351–357:4 `Coordinator.preauthorize` (FunctionDef)
- L359–371:4 `Coordinator.auto_step` (FunctionDef)
- L373–413:4 `Coordinator.commit` (FunctionDef)
- L415–423:4 `Coordinator._publish` (FunctionDef)
- L425–443:4 `Coordinator._feedback` (FunctionDef)
- L445–462:4 `Coordinator.consolidate` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bcl_mb3_coordinator`
- L71 G01 `research_bce_executable_memory_bcl_mb3_coordinator_classify`
- L152 G01 `research_bce_executable_memory_bcl_mb3_coordinator_coordinator`
- L341 G01 `research_bce_executable_memory_bcl_mb3_coordinator_coordinator_authorize`
- L359 G01 `research_bce_executable_memory_bcl_mb3_coordinator_coordinator_auto_step`
- L269 G01 `research_bce_executable_memory_bcl_mb3_coordinator_coordinator_check_gap`
- L373 G01 `research_bce_executable_memory_bcl_mb3_coordinator_coordinator_commit`
- L445 G01 `research_bce_executable_memory_bcl_mb3_coordinator_coordinator_consolidate`
- L336 G01 `research_bce_executable_memory_bcl_mb3_coordinator_coordinator_draft`
- L164 G01 `research_bce_executable_memory_bcl_mb3_coordinator_coordinator_evaluate`
- L170 G01 `research_bce_executable_memory_bcl_mb3_coordinator_coordinator_evaluate_6e0c51`
- L235 G01 `research_bce_executable_memory_bcl_mb3_coordinator_coordinator_extract`
- L425 G01 `research_bce_executable_memory_bcl_mb3_coordinator_coordinator_feedback`
- L153 G01 `research_bce_executable_memory_bcl_mb3_coordinator_coordinator_init`
- L351 G01 `research_bce_executable_memory_bcl_mb3_coordinator_coordinator_preauthorize`
- L276 G01 `research_bce_executable_memory_bcl_mb3_coordinator_coordinator_preview`
- L415 G01 `research_bce_executable_memory_bcl_mb3_coordinator_coordinator_publish`
- L321 G01 `research_bce_executable_memory_bcl_mb3_coordinator_coordinator_review_failure`
- L30 G01 `research_bce_executable_memory_bcl_mb3_coordinator_engine_sha`
- L144 G01 `research_bce_executable_memory_bcl_mb3_coordinator_envelope`
- L35 G01 `research_bce_executable_memory_bcl_mb3_coordinator_initialize`
- L44 G01 `research_bce_executable_memory_bcl_mb3_coordinator_lab`
- L57 G01 `research_bce_executable_memory_bcl_mb3_coordinator_lab_call`
- L45 G01 `research_bce_executable_memory_bcl_mb3_coordinator_lab_init`
- L90 G01 `research_bce_executable_memory_bcl_mb3_coordinator_quarantine`
- L1 G01 `research_bce_executable_memory_bcl_mb3_coordinator_rationale_1`
- L236 G01 `research_bce_executable_memory_bcl_mb3_coordinator_rationale_236`
- L72 G01 `research_bce_executable_memory_bcl_mb3_coordinator_rationale_72`
- L91 G01 `research_bce_executable_memory_bcl_mb3_coordinator_rationale_91`
- L65 G01 `research_bce_executable_memory_bcl_mb3_coordinator_valid_goal`
- L110 G01 `research_bce_executable_memory_bcl_mb3_coordinator_verify_spec`

## research/bce-executable-memory/BCL-MB3/normalizer.py

- L26–69:0 `normalize` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bcl_mb3_normalizer`
- L26 G01 `research_bce_executable_memory_bcl_mb3_normalizer_normalize`
- L1 G01 `research_bce_executable_memory_bcl_mb3_normalizer_rationale_1`
- L27 G01 `research_bce_executable_memory_bcl_mb3_normalizer_rationale_27`

## research/bce-executable-memory/BCL-MB4/test_mb4.py

- L21–91:0 `Protocol` (ClassDef)
- L22–24:4 `Protocol.test_strict_json_duplicate` (FunctionDef)
- L26–28:4 `Protocol.test_strict_json_depth` (FunctionDef)
- L30–33:4 `Protocol.test_strict_rejects_nonfinite_and_non_utf8` (FunctionDef)
- L35–47:4 `Protocol.test_count_bounds_and_sealed_bytes` (FunctionDef)
- L49–56:4 `Protocol.test_extra_file_is_refused_before_any_input_read` (FunctionDef)
- L58–63:4 `Protocol.test_schema_refuses_score_fields_and_blind_goal_leak` (FunctionDef)
- L65–74:4 `Protocol.test_frozen_operation_authority_and_order` (FunctionDef)
- L76–81:4 `Protocol.test_case_ids_and_separation_of_independent_scope` (FunctionDef)
- L83–91:4 `Protocol.test_all_development_inputs_have_explicit_eligibility` (FunctionDef)
- L94–131:0 `Execution` (ClassDef)
- L95–99:4 `Execution.test_arms_rotated_once_and_repeatably` (FunctionDef)
- L101–104:4 `Execution.test_elapsed_budget_and_ineligible_arm_have_distinct_status` (FunctionDef)
- L106–121:4 `Execution.test_qwen_language_context_never_receives_gold_or_goal` (FunctionDef)
- L109–112:8 `Execution.test_qwen_language_context_never_receives_gold_or_goal.Fake` (ClassDef)
- L110–112:12 `Execution.test_qwen_language_context_never_receives_gold_or_goal.Fake.standalone` (FunctionDef)
- L123–131:4 `Execution.test_unavailable_model_keeps_explicit_row_and_unknown_tokens` (FunctionDef)
- L134–212:0 `Audit` (ClassDef)
- L135–142:4 `Audit.test_model_parser_preserves_exact_and_equivalent_answers` (FunctionDef)
- L144–151:4 `Audit.test_token_null_and_zero_are_distinct` (FunctionDef)
- L153–159:4 `Audit.test_timing_nearest_rank_and_quality_gate_math` (FunctionDef)
- L161–166:4 `Audit.test_unapproved_or_unlogged_mutation_fails` (FunctionDef)
- L168–173:4 `Audit.test_missing_proof_is_unverifiable_and_path_traversal_is_invalid` (FunctionDef)
- L175–212:4 `Audit.test_scorer_rejects_unauthorized_qwen_proof_and_changed_rows` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bcl_mb4_test_mb4`
- L134 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_audit`
- L168 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_audit_test_missing_proof_is_unverifiable_and_path_traversal_is_invalid`
- L135 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_audit_test_model_parser_preserves_exact_and_equivalent_answers`
- L175 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_audit_test_scorer_rejects_unauthorized_qwen_proof_and_changed_rows`
- L153 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_audit_test_timing_nearest_rank_and_quality_gate_math`
- L144 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_audit_test_token_null_and_zero_are_distinct`
- L161 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_audit_test_unapproved_or_unlogged_mutation_fails`
- L94 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_execution`
- L95 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_execution_test_arms_rotated_once_and_repeatably`
- L101 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_execution_test_elapsed_budget_and_ineligible_arm_have_distinct_status`
- L106 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_execution_test_qwen_language_context_never_receives_gold_or_goal`
- L110 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_execution_test_qwen_language_context_never_receives_gold_or_goal_standalone`
- L123 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_execution_test_unavailable_model_keeps_explicit_row_and_unknown_tokens`
- L21 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_protocol`
- L83 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_protocol_test_all_development_inputs_have_explicit_eligibility`
- L76 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_protocol_test_case_ids_and_separation_of_independent_scope`
- L35 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_protocol_test_count_bounds_and_sealed_bytes`
- L49 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_protocol_test_extra_file_is_refused_before_any_input_read`
- L65 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_protocol_test_frozen_operation_authority_and_order`
- L58 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_protocol_test_schema_refuses_score_fields_and_blind_goal_leak`
- L26 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_protocol_test_strict_json_depth`
- L22 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_protocol_test_strict_json_duplicate`
- L30 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_protocol_test_strict_rejects_nonfinite_and_non_utf8`
- L1 G01 `research_bce_executable_memory_bcl_mb4_test_mb4_rationale_1`

## research/bce-executable-memory/BCL-MB6/mb6_experiments.py

- L19–24:0 `describe` (FunctionDef)
- L27–38:0 `difference` (FunctionDef)
- L41–43:0 `exact` (FunctionDef)
- L46–50:0 `expect_group` (FunctionDef)
- L53–69:0 `groups` (FunctionDef)
- L72–90:0 `summarize_groups` (FunctionDef)
- L93–182:0 `session_controls` (FunctionDef)
- L125–129:4 `session_controls.tamper` (FunctionDef)
- L185–226:0 `phase_a` (FunctionDef)
- L229–270:0 `CostTable` (ClassDef)
- L232–234:4 `CostTable.__init__` (FunctionDef)
- L237–238:4 `CostTable.key` (FunctionDef)
- L240–249:4 `CostTable.train` (FunctionDef)
- L251–270:4 `CostTable.choose` (FunctionDef)
- L273–279:0 `measure_one` (FunctionDef)
- L282–302:0 `profile` (FunctionDef)
- L305–313:0 `route_summary` (FunctionDef)
- L316–369:0 `phase_b` (FunctionDef)
- L372–390:0 `stage_macro` (FunctionDef)
- L393–401:0 `consolidate_policy` (FunctionDef)
- L404–421:0 `macro_conflict` (FunctionDef)
- L424–523:0 `phase_c` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments`
- L393 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_consolidate_policy`
- L229 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_costtable`
- L251 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_costtable_choose`
- L232 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_costtable_init`
- L237 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_costtable_key`
- L240 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_costtable_train`
- L19 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_describe`
- L27 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_difference`
- L41 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_exact`
- L46 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_expect_group`
- L53 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_groups`
- L404 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_macro_conflict`
- L273 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_measure_one`
- L185 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_phase_a`
- L316 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_phase_b`
- L424 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_phase_c`
- L282 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_profile`
- L1 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_rationale_1`
- L230 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_rationale_230`
- L305 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_route_summary`
- L93 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_session_controls`
- L125 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_session_controls_tamper`
- L372 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_stage_macro`
- L72 G01 `research_bce_executable_memory_bcl_mb6_mb6_experiments_summarize_groups`

## research/bce-executable-memory/BCL-MB6/qualify.py

- L25–26:0 `git` (FunctionDef)
- L29–37:0 `protect` (FunctionDef)
- L40–84:0 `main` (FunctionDef)
- L1 G01 `research_bce_executable_memory_bcl_mb6_qualify`
- L25 G01 `research_bce_executable_memory_bcl_mb6_qualify_git`
- L40 G01 `research_bce_executable_memory_bcl_mb6_qualify_main`
- L29 G01 `research_bce_executable_memory_bcl_mb6_qualify_protect`
- L1 G01 `research_bce_executable_memory_bcl_mb6_qualify_rationale_1`

## research/mb2-neural/c17/test_adaptive.py

- L13–60:0 `AdaptiveTests` (ClassDef)
- L14–25:4 `AdaptiveTests.test_equal_paths` (FunctionDef)
- L26–34:4 `AdaptiveTests.test_budget_and_cancel` (FunctionDef)
- L35–42:4 `AdaptiveTests.test_cache_integrity` (FunctionDef)
- L43–46:4 `AdaptiveTests.test_planned_kv` (FunctionDef)
- L47–60:4 `AdaptiveTests.test_studio_dispatch` (FunctionDef)
- L1 G01 `research_mb2_neural_c17_test_adaptive`
- L13 G01 `research_mb2_neural_c17_test_adaptive_adaptivetests`
- L26 G01 `research_mb2_neural_c17_test_adaptive_adaptivetests_test_budget_and_cancel`
- L35 G01 `research_mb2_neural_c17_test_adaptive_adaptivetests_test_cache_integrity`
- L14 G01 `research_mb2_neural_c17_test_adaptive_adaptivetests_test_equal_paths`
- L43 G01 `research_mb2_neural_c17_test_adaptive_adaptivetests_test_planned_kv`
- L47 G01 `research_mb2_neural_c17_test_adaptive_adaptivetests_test_studio_dispatch`
- L1 G01 `research_mb2_neural_c17_test_adaptive_rationale_1`

## research/mb2-neural/c21/operator-kit/build_tokenizer.py

- L9–13:0 `source_hashes` (FunctionDef)
- L15–51:0 `main` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_operator_kit_build_tokenizer`
- L15 G01 `research_mb2_neural_c21_operator_kit_build_tokenizer_main`
- L2 G01 `research_mb2_neural_c21_operator_kit_build_tokenizer_rationale_2`
- L9 G01 `research_mb2_neural_c21_operator_kit_build_tokenizer_source_hashes`

## research/mb2-neural/c21/operator-kit/operational/custody.hpp

- L1 G01 `research_mb2_neural_c21_operator_kit_operational_custody`
- L7 G01 `research_mb2_neural_c21_operator_kit_operational_custody_ascii`
- L44 G01 `research_mb2_neural_c21_operator_kit_operational_custody_drain`
- L35 G01 `research_mb2_neural_c21_operator_kit_operational_custody_duplicate`
- L28 G01 `research_mb2_neural_c21_operator_kit_operational_custody_lock_root`
- L22 G01 `research_mb2_neural_c21_operator_kit_operational_custody_locked`
- L38 G01 `research_mb2_neural_c21_operator_kit_operational_custody_output`
- L43 G01 `research_mb2_neural_c21_operator_kit_operational_custody_pipe`
- L43 G01 `research_mb2_neural_c21_operator_kit_operational_custody_pipe_close_writer`
- L43 G01 `research_mb2_neural_c21_operator_kit_operational_custody_pipe_pipe`
- L43 G01 `research_mb2_neural_c21_operator_kit_operational_custody_pipe_read`
- L43 G01 `research_mb2_neural_c21_operator_kit_operational_custody_pipe_write`
- L12 G01 `research_mb2_neural_c21_operator_kit_operational_custody_private_acl`
- L53 G01 `research_mb2_neural_c21_operator_kit_operational_custody_terminate_confirmed`
- L8 G01 `research_mb2_neural_c21_operator_kit_operational_custody_user`

## research/mb2-neural/c21/operator-kit/operational/fixture.cpp

- L1 G01 `research_mb2_neural_c21_operator_kit_operational_fixture`
- L5 G01 `research_mb2_neural_c21_operator_kit_operational_fixture_main`

## research/mb2-neural/c21/operator-kit/operational/test_adapter_fix.py

- L5–16:0 `Fix` (ClassDef)
- L6–14:4 `Fix.test_actual_portable_comparator` (FunctionDef)
- L15–16:4 `Fix.test_native_digest` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_operator_kit_operational_test_adapter_fix`
- L5 G01 `research_mb2_neural_c21_operator_kit_operational_test_adapter_fix_fix`
- L6 G01 `research_mb2_neural_c21_operator_kit_operational_test_adapter_fix_fix_test_actual_portable_comparator`
- L15 G01 `research_mb2_neural_c21_operator_kit_operational_test_adapter_fix_fix_test_native_digest`
- L1 G01 `research_mb2_neural_c21_operator_kit_operational_test_adapter_fix_rationale_1`

## research/mb2-neural/c21/operator-kit/operational/windows_worker.py

- L7–17:0 `canonical_modules` (FunctionDef)
- L18–48:0 `main` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_operator_kit_operational_windows_worker`
- L7 G01 `research_mb2_neural_c21_operator_kit_operational_windows_worker_canonical_modules`
- L18 G01 `research_mb2_neural_c21_operator_kit_operational_windows_worker_main`
- L1 G01 `research_mb2_neural_c21_operator_kit_operational_windows_worker_rationale_1`

## research/mb2-neural/c21/operator-kit/windows-native/One-Click-Windows.cmd


## research/mb2-neural/c21/reference-capture/test_controls.py

- L6–6:0 `floats` (FunctionDef)
- L7–7:0 `head` (FunctionDef)
- L8–8:0 `end` (FunctionDef)
- L9–11:0 `log` (FunctionDef)
- L12–63:0 `Controls` (ClassDef)
- L13–15:4 `Controls.test_strict_numeric` (FunctionDef)
- L16–18:4 `Controls.test_equal_limit_is_not_waived` (FunctionDef)
- L19–21:4 `Controls.test_near_tie_rank_refusal` (FunctionDef)
- L22–27:4 `Controls.test_logits_rank_and_missing_position` (FunctionDef)
- L28–30:4 `Controls.test_prefix_recompute_position` (FunctionDef)
- L31–35:4 `Controls.test_false_complete_stage_still_hold` (FunctionDef)
- L36–39:4 `Controls.test_generation_counts` (FunctionDef)
- L40–42:4 `Controls.test_wrong_vocab_and_inventory` (FunctionDef)
- L43–46:4 `Controls.test_request_modes_and_bounds` (FunctionDef)
- L47–50:4 `Controls.freeze` (FunctionDef)
- L51–54:4 `Controls.test_freeze_is_exact_and_required` (FunctionDef)
- L55–60:4 `Controls.test_digest_custody_and_symlink` (FunctionDef)
- L61–63:4 `Controls.test_duplicate_keys` (FunctionDef)
- L1 G01 `research_mb2_neural_c21_reference_capture_test_controls`
- L12 G01 `research_mb2_neural_c21_reference_capture_test_controls_controls`
- L47 G01 `research_mb2_neural_c21_reference_capture_test_controls_controls_freeze`
- L55 G01 `research_mb2_neural_c21_reference_capture_test_controls_controls_test_digest_custody_and_symlink`
- L61 G01 `research_mb2_neural_c21_reference_capture_test_controls_controls_test_duplicate_keys`
- L16 G01 `research_mb2_neural_c21_reference_capture_test_controls_controls_test_equal_limit_is_not_waived`
- L31 G01 `research_mb2_neural_c21_reference_capture_test_controls_controls_test_false_complete_stage_still_hold`
- L51 G01 `research_mb2_neural_c21_reference_capture_test_controls_controls_test_freeze_is_exact_and_required`
- L36 G01 `research_mb2_neural_c21_reference_capture_test_controls_controls_test_generation_counts`
- L22 G01 `research_mb2_neural_c21_reference_capture_test_controls_controls_test_logits_rank_and_missing_position`
- L19 G01 `research_mb2_neural_c21_reference_capture_test_controls_controls_test_near_tie_rank_refusal`
- L28 G01 `research_mb2_neural_c21_reference_capture_test_controls_controls_test_prefix_recompute_position`
- L43 G01 `research_mb2_neural_c21_reference_capture_test_controls_controls_test_request_modes_and_bounds`
- L13 G01 `research_mb2_neural_c21_reference_capture_test_controls_controls_test_strict_numeric`
- L40 G01 `research_mb2_neural_c21_reference_capture_test_controls_controls_test_wrong_vocab_and_inventory`
- L8 G01 `research_mb2_neural_c21_reference_capture_test_controls_end`
- L6 G01 `research_mb2_neural_c21_reference_capture_test_controls_floats`
- L7 G01 `research_mb2_neural_c21_reference_capture_test_controls_head`
- L9 G01 `research_mb2_neural_c21_reference_capture_test_controls_log`

## research/mb2-neural/c24/test_registry.py

- L16–16:0 `digest` (FunctionDef)
- L18–156:0 `Tests` (ClassDef)
- L19–21:4 `Tests.setUp` (FunctionDef)
- L22–22:4 `Tests.tearDown` (FunctionDef)
- L23–29:4 `Tests.test_explicit` (FunctionDef)
- L30–33:4 `Tests.test_structural_only` (FunctionDef)
- L34–43:4 `Tests.test_text_reselection` (FunctionDef)
- L37–39:12 `Tests.test_text_reselection.complete` (FunctionDef)
- L44–54:4 `Tests.test_finite_aba_conflict` (FunctionDef)
- L48–51:12 `Tests.test_finite_aba_conflict.conflict` (FunctionDef)
- L55–71:4 `Tests.test_persistent_generation_and_backup` (FunctionDef)
- L72–85:4 `Tests.test_old_stamp_preserved` (FunctionDef)
- L86–96:4 `Tests.test_stale_cancel_and_expected_generation` (FunctionDef)
- L89–91:12 `Tests.test_stale_cancel_and_expected_generation.complete` (FunctionDef)
- L97–105:4 `Tests.test_service_preflight_reselection` (FunctionDef)
- L100–102:8 `Tests.test_service_preflight_reselection.race` (FunctionDef)
- L106–110:4 `Tests.test_frozen_refusal` (FunctionDef)
- L111–118:4 `Tests.test_cancelled_audit_keeps_verified` (FunctionDef)
- L119–124:4 `Tests.test_registry_export_rejects_unknown_schema` (FunctionDef)
- L125–156:4 `Tests.test_real_brain_aba_and_u2_restart` (FunctionDef)
- L132–138:12 `Tests.test_real_brain_aba_and_u2_restart.completion` (FunctionDef)
- L1 G01 `research_mb2_neural_c24_test_registry`
- L16 G01 `research_mb2_neural_c24_test_registry_digest`
- L1 G01 `research_mb2_neural_c24_test_registry_rationale_1`
- L18 G01 `research_mb2_neural_c24_test_registry_tests`
- L19 G01 `research_mb2_neural_c24_test_registry_tests_setup`
- L22 G01 `research_mb2_neural_c24_test_registry_tests_teardown`
- L111 G01 `research_mb2_neural_c24_test_registry_tests_test_cancelled_audit_keeps_verified`
- L23 G01 `research_mb2_neural_c24_test_registry_tests_test_explicit`
- L44 G01 `research_mb2_neural_c24_test_registry_tests_test_finite_aba_conflict`
- L48 G01 `research_mb2_neural_c24_test_registry_tests_test_finite_aba_conflict_conflict`
- L106 G01 `research_mb2_neural_c24_test_registry_tests_test_frozen_refusal`
- L72 G01 `research_mb2_neural_c24_test_registry_tests_test_old_stamp_preserved`
- L55 G01 `research_mb2_neural_c24_test_registry_tests_test_persistent_generation_and_backup`
- L125 G01 `research_mb2_neural_c24_test_registry_tests_test_real_brain_aba_and_u2_restart`
- L132 G01 `research_mb2_neural_c24_test_registry_tests_test_real_brain_aba_and_u2_restart_completion`
- L119 G01 `research_mb2_neural_c24_test_registry_tests_test_registry_export_rejects_unknown_schema`
- L97 G01 `research_mb2_neural_c24_test_registry_tests_test_service_preflight_reselection`
- L100 G01 `research_mb2_neural_c24_test_registry_tests_test_service_preflight_reselection_race`
- L86 G01 `research_mb2_neural_c24_test_registry_tests_test_stale_cancel_and_expected_generation`
- L89 G01 `research_mb2_neural_c24_test_registry_tests_test_stale_cancel_and_expected_generation_complete`
- L30 G01 `research_mb2_neural_c24_test_registry_tests_test_structural_only`
- L34 G01 `research_mb2_neural_c24_test_registry_tests_test_text_reselection`
- L37 G01 `research_mb2_neural_c24_test_registry_tests_test_text_reselection_complete`

## research/mb2-neural/c25/arena_installer_entry.py

- L21–117:0 `main` (FunctionDef)
- L72–88:8 `main.dispatch` (FunctionDef)
- L1 G01 `research_mb2_neural_c25_arena_installer_entry`
- L21 G01 `research_mb2_neural_c25_arena_installer_entry_main`
- L72 G01 `research_mb2_neural_c25_arena_installer_entry_main_dispatch`
- L1 G01 `research_mb2_neural_c25_arena_installer_entry_rationale_1`

## research/mb2-neural/c25/installer_cli.py

- L24–103:0 `_service` (FunctionDef)
- L41–46:4 `_service.drain` (FunctionDef)
- L106–108:0 `readiness` (FunctionDef)
- L111–116:0 `shell_paths` (FunctionDef)
- L125–137:0 `entrypoints` (FunctionDef)
- L140–151:0 `center_scope` (FunctionDef)
- L154–195:0 `_center` (FunctionDef)
- L176–180:4 `_center.drain` (FunctionDef)
- L198–214:0 `_diagnose` (FunctionDef)
- L216–230:0 `shortcut` (FunctionDef)
- L233–240:0 `remove_shell` (FunctionDef)
- L243–354:0 `main` (FunctionDef)
- L1 G01 `research_mb2_neural_c25_installer_cli`
- L154 G01 `research_mb2_neural_c25_installer_cli_center`
- L176 G01 `research_mb2_neural_c25_installer_cli_center_drain`
- L140 G01 `research_mb2_neural_c25_installer_cli_center_scope`
- L198 G01 `research_mb2_neural_c25_installer_cli_diagnose`
- L125 G01 `research_mb2_neural_c25_installer_cli_entrypoints`
- L243 G01 `research_mb2_neural_c25_installer_cli_main`
- L1 G01 `research_mb2_neural_c25_installer_cli_rationale_1`
- L199 G01 `research_mb2_neural_c25_installer_cli_rationale_199`
- L244 G01 `research_mb2_neural_c25_installer_cli_rationale_244`
- L106 G01 `research_mb2_neural_c25_installer_cli_readiness`
- L233 G01 `research_mb2_neural_c25_installer_cli_remove_shell`
- L24 G01 `research_mb2_neural_c25_installer_cli_service`
- L41 G01 `research_mb2_neural_c25_installer_cli_service_drain`
- L111 G01 `research_mb2_neural_c25_installer_cli_shell_paths`
- L216 G01 `research_mb2_neural_c25_installer_cli_shortcut`

## research/mb2-neural/c25/lifecycle.py

- L9–65:0 `Lifecycle` (ClassDef)
- L10–20:4 `Lifecycle.__init__` (FunctionDef)
- L22–23:4 `Lifecycle.initialize` (FunctionDef)
- L25–41:4 `Lifecycle.install` (FunctionDef)
- L43–45:4 `Lifecycle.verify` (FunctionDef)
- L47–55:4 `Lifecycle.uninstall` (FunctionDef)
- L57–65:4 `Lifecycle.launch` (FunctionDef)
- L1 G01 `research_mb2_neural_c25_lifecycle`
- L9 G01 `research_mb2_neural_c25_lifecycle_lifecycle`
- L10 G01 `research_mb2_neural_c25_lifecycle_lifecycle_init`
- L22 G01 `research_mb2_neural_c25_lifecycle_lifecycle_initialize`
- L25 G01 `research_mb2_neural_c25_lifecycle_lifecycle_install`
- L57 G01 `research_mb2_neural_c25_lifecycle_lifecycle_launch`
- L47 G01 `research_mb2_neural_c25_lifecycle_lifecycle_uninstall`
- L43 G01 `research_mb2_neural_c25_lifecycle_lifecycle_verify`
- L1 G01 `research_mb2_neural_c25_lifecycle_rationale_1`

## research/mb2-neural/c25/native/bce_core.h

- L1 G01 `research_mb2_neural_c25_native_bce_core_h_research_mb2_neural_c25_native_bce_core`

## research/mb2-neural/c25/package_inventory.py

- L17–76:0 `prepare` (FunctionDef)
- L52–53:4 `prepare.has` (FunctionDef)
- L1 G01 `research_mb2_neural_c25_package_inventory`
- L17 G01 `research_mb2_neural_c25_package_inventory_prepare`
- L52 G01 `research_mb2_neural_c25_package_inventory_prepare_has`
- L1 G01 `research_mb2_neural_c25_package_inventory_rationale_1`

## research/mb2-neural/c25/test_installer_ui.py

- L19–22:0 `identity` (FunctionDef)
- L25–31:0 `change` (FunctionDef)
- L34–148:0 `ProductFlowTest` (ClassDef)
- L35–60:4 `ProductFlowTest.setUp` (FunctionDef)
- L62–63:4 `ProductFlowTest.call` (FunctionDef)
- L65–75:4 `ProductFlowTest.fake_shell` (FunctionDef)
- L77–96:4 `ProductFlowTest.test_ui_install_verify_start_uninstall` (FunctionDef)
- L84–89:12 `ProductFlowTest.test_ui_install_verify_start_uninstall.service` (FunctionDef)
- L98–110:4 `ProductFlowTest.test_recover_after_shortcut_interruption` (FunctionDef)
- L99–100:8 `ProductFlowTest.test_recover_after_shortcut_interruption.interrupted` (FunctionDef)
- L112–119:4 `ProductFlowTest.test_foreign_shortcut_refused_before_root_creation` (FunctionDef)
- L121–125:4 `ProductFlowTest.test_wrong_version_refused_before_root_creation` (FunctionDef)
- L127–137:4 `ProductFlowTest.test_missing_manifest_owned_cli_dependency_refused` (FunctionDef)
- L139–143:4 `ProductFlowTest.test_attach_refuses_existing_installer` (FunctionDef)
- L145–148:4 `ProductFlowTest.test_ui_requires_explicit_digest` (FunctionDef)
- L151–182:0 `SupervisorAndEntryTest` (ClassDef)
- L152–174:4 `SupervisorAndEntryTest.test_ready_event_and_gui_stop` (FunctionDef)
- L165–167:12 `SupervisorAndEntryTest.test_ready_event_and_gui_stop.report` (FunctionDef)
- L176–182:4 `SupervisorAndEntryTest.test_existing_wrapper_opens_distinct_arena_ui` (FunctionDef)
- L1 G01 `research_mb2_neural_c25_test_installer_ui`
- L25 G01 `research_mb2_neural_c25_test_installer_ui_change`
- L19 G01 `research_mb2_neural_c25_test_installer_ui_identity`
- L34 G01 `research_mb2_neural_c25_test_installer_ui_productflowtest`
- L62 G01 `research_mb2_neural_c25_test_installer_ui_productflowtest_call`
- L65 G01 `research_mb2_neural_c25_test_installer_ui_productflowtest_fake_shell`
- L35 G01 `research_mb2_neural_c25_test_installer_ui_productflowtest_setup`
- L139 G01 `research_mb2_neural_c25_test_installer_ui_productflowtest_test_attach_refuses_existing_installer`
- L112 G01 `research_mb2_neural_c25_test_installer_ui_productflowtest_test_foreign_shortcut_refused_before_root_creation`
- L127 G01 `research_mb2_neural_c25_test_installer_ui_productflowtest_test_missing_manifest_owned_cli_dependency_refused`
- L98 G01 `research_mb2_neural_c25_test_installer_ui_productflowtest_test_recover_after_shortcut_interruption`
- L99 G01 `research_mb2_neural_c25_test_installer_ui_productflowtest_test_recover_after_shortcut_interruption_interrupted`
- L77 G01 `research_mb2_neural_c25_test_installer_ui_productflowtest_test_ui_install_verify_start_uninstall`
- L84 G01 `research_mb2_neural_c25_test_installer_ui_productflowtest_test_ui_install_verify_start_uninstall_service`
- L145 G01 `research_mb2_neural_c25_test_installer_ui_productflowtest_test_ui_requires_explicit_digest`
- L121 G01 `research_mb2_neural_c25_test_installer_ui_productflowtest_test_wrong_version_refused_before_root_creation`
- L1 G01 `research_mb2_neural_c25_test_installer_ui_rationale_1`
- L151 G01 `research_mb2_neural_c25_test_installer_ui_supervisorandentrytest`
- L176 G01 `research_mb2_neural_c25_test_installer_ui_supervisorandentrytest_test_existing_wrapper_opens_distinct_arena_ui`
- L152 G01 `research_mb2_neural_c25_test_installer_ui_supervisorandentrytest_test_ready_event_and_gui_stop`
- L165 G01 `research_mb2_neural_c25_test_installer_ui_supervisorandentrytest_test_ready_event_and_gui_stop_report`

## research/mb2-neural/c8/qualify.py

- L20–31:0 `protocol` (FunctionDef)
- L32–32:0 `metric` (FunctionDef)
- L33–34:0 `validgate` (FunctionDef)
- L35–37:0 `pred` (FunctionDef)
- L38–38:0 `save` (FunctionDef)
- L39–54:0 `controls` (FunctionDef)
- L55–159:0 `main` (FunctionDef)
- L97–97:12 `main.artifact` (FunctionDef)
- L100–106:12 `main.parts` (FunctionDef)
- L108–113:12 `main.assess` (FunctionDef)
- L1 G01 `research_mb2_neural_c8_qualify`
- L39 G01 `research_mb2_neural_c8_qualify_controls`
- L55 G01 `research_mb2_neural_c8_qualify_main`
- L97 G01 `research_mb2_neural_c8_qualify_main_artifact`
- L108 G01 `research_mb2_neural_c8_qualify_main_assess`
- L100 G01 `research_mb2_neural_c8_qualify_main_parts`
- L32 G01 `research_mb2_neural_c8_qualify_metric`
- L35 G01 `research_mb2_neural_c8_qualify_pred`
- L20 G01 `research_mb2_neural_c8_qualify_protocol`
- L1 G01 `research_mb2_neural_c8_qualify_rationale_1`
- L38 G01 `research_mb2_neural_c8_qualify_save`
- L33 G01 `research_mb2_neural_c8_qualify_validgate`

