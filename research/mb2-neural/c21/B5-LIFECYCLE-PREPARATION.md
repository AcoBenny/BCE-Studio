# C21 B5 product lifecycle preparation — 2026-12-18
Parent `faf474743507c4c5d3ef816b2b92f20ce339b93b`. Authorized local source preparation under ASTRA-SCOPE-RECOVERY/B1, not a formal B5 verdict. Status **PASS_LOCAL_FOCUSED / HOLD_REFERENCE**, O2/O3 and R2 HOLD. Guardian ARCHIVED_OPTIONAL. No CI, external cost, model download/open, trained-model inference, real or synthetic Brain conversion, retry of CI, hidden data, publication or Stable. No additional feature family.

## Findings and minimal changes
B2 ASCII/byte fallback and strict tokenizer policy are already implemented; historical 35 controls and independent reference gate retained. B3 selected F32 type / row layout and B4 canonical GQA/RoPE/stage mapping unchanged; historical native model-free and canonical controls retained, no fresh independent parity or expansion of numeric support. No evidence requiring arithmetic rewrites for selected Stories260K. B5 local gap reproduced before editing: a retained Decoder instance kept K/V after exiting, after partial compile and after a poisoned operator failure; reuse of same instance could carry position into new allocation. Adaptive decoded cache was cleared but its byte counter stayed nonzero; report did not disclose/validate evaluated positions independently of selected/emitted counts or propagate stop reason. Invalid evaluation denominators accepted locally. C21B5-P/N and A06 are explicit authority for these changes.
- `llama_decoder.py`: single-use request lifecycle; release request-local K/V references even when close or partial compile raises; closed step and reopen refused. Poisoned step refusal maintained. No arithmetic/tokenizer/quantization/capacity changes. No claim OS allocator releases RSS immediately or memory is securely zeroized.
- `adaptive_decoder.py`: same cleanup path plus clear cache and reset live cache byte count; closed-step guard before horizon check. Governor and plan unchanged.
- `operation_report.py`: actual position/evaluated count and explicit stop reason in redacted run receipts; validate context, prompt, selection and position bounds, cancellation prefill vs decode semantics; impossible counters are refused. Exact C19 reuse validates historical position but reports zero current-request evaluations/live KV, while retained result and route identify historical evidence. Legacy/test-double missing position remains null, not invented; no effect on separate non-run operation receipt fields. Existing emitted/selected/byte-terminal denominator unchanged.
- `test_b5_lifecycle.py`: 12 new model-free methods, synthetic reader/arrays and scripted logits. No actual source or Brain accessed. Original tests are not modified.

## Measured controls and identity
Python 3.12.16 / NumPy 2.3.5, local Linux scratch, OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1. All 14 runtime input source files matched exact parent Git blobs; six canonical helper/test source files and five byte-compatibility dependencies checked by Git blob as well. Baseline on first 9 methods **FAILED as expected** (4 missing receipt fields errors, 9 assertion failures including invalid counter subcases; not 13 distinct tests). After delta, **12/12 new methods PASS**, 4/4 directly impacted historical witness methods PASS, py_compile of three changed runtime files and new test PASS. No blanket replay. Commands (normal repo layout, existing Python/NumPy, no models):
```sh
python research/mb2-neural/c21/test_b5_lifecycle.py
python research/mb2-neural/c21/canonical-evaluation/test_canonical.py Tests.test_observer_parity_and_copy Tests.test_observer_error_poison -v
python research/mb2-neural/c21/test_compatibility.py Compatibility.test_cancel_pending_and_receipt Compatibility.test_c19_projection -v
```
Observed:
| New control | Result |
|---|---|
| close_releases_kv_and_refuses_reentry | PASS |
| compile_failure_releases_partial_kv | PASS |
| reader_close_failure_still_releases | PASS |
| operator_failure_poison_then_release | PASS |
| adaptive_cleanup_on_exit | PASS |
| original_horizon_and_eos | PASS |
| context_full_and_one_slot | PASS |
| cancel_prefill_and_after_selection | PASS |
| invalid_evaluation_receipt_refused | PASS, negative -1/true/0/5/9 at expected 4 |
| exact_reuse_is_not_current_neural_work | PASS |
| legacy_missing_position_remains_unknown | PASS |
| redacted_receipt_counts_no_values | PASS |

| Scripted case | Selected | Emitted | Evaluated/KV during request | Stop |
|---|---:|---:|---:|---|
| C=8 P=3 N=2, no EOS | 2 | 2 | 4 | TOKEN_LIMIT |
| EOS immediately P=3 | 1 | 0 | 3 | EOS |
| P=C=8 | 0 | 0 | 0 | CONTEXT_LIMIT |
| P=7, C=8, N=2 | 1 | 1 | 7 | CONTEXT_LIMIT |
| Cancel prefill at position 1 | 0 | 0 | 1 | CANCELLED |
| Cancel after emitting one P=3 | 1 | 1 | 3 | CANCELLED |
| Exact reuse of prior first result | 2 | 2 | 0 (current) | TOKEN_LIMIT |

Historical witness results above: observer parity/copy and observer poison PASS; pending UTF-8 cancellation/receipt and C19 projection PASS. Actual native reference/model parity NOT_RUN. No real memory or Windows physical claim. SHA256 precise changed source+test:
- decoder `dd958c28f8bad7bfc5b4420d8a7d48c257ed374994ff45654c109dbb9aeb43ee`
- adaptive `75df953b7c5f0fc5b4420d8a7d5bfe16376051f392e928af9154a5b2c82a4f`
- report `b7c1e1a004cb973b09e19f306852ce4991aa36a70f932b2d9c34c10012de85e7`
- test `ad67fe7b3a7044f184aac30ac8e39f8be59b08bb37f4da88bddc07fd930a5323`

Observed source/environment-bound runtime digest in local scratch `446c1da681b0967daee38edca0dfe06c2a2314ebe6ca11fdfb950c071b7836bb`; actual evaluator must recompute on reviewed host. Previous O1 runtime digest is historical; source/Brain bytes, plan/container/compiler format, native archive and reference tooling unchanged, not retested or recertified by this patch. No reconversion: existing O1 source SHA `047bf46455a544931cff6fef14d7910154c56afbc23ab1c5e56a72e69912c04b`, Brain SHA `2d11b4f9070fd2ab0093015424e5c745b3988a066e5143ae214509c1d1ac0875`; custody remains private and actual availability/rights to evaluate not established here. Changed runtime and dependent outputs must be independently frozen against this new revision; C19 runtime binding makes stale cache revisions ineligible. Original canonical freeze draft's actual runtime/commit fields remain null; do not alter original protocol thresholds or retroactively admit previous captures. Native model-free archives unchanged, no rebuild.

## Exact remaining product sequence (no new infrastructure)
- B1/B2/B3/B4 reference and actual parity HOLD; B5 only local lifecycle/receipt preparation PASS, independent B5-P/N and formal closure require B2/B4 and A5. B8 waits B5 and B7 (B7 prior local scope only). Existing service has Inspect/Convert/Validate/Load/Run, C17 and operation receipt; do not introduce new dispatcher. Once admitted, check one service integration with two independent request IDs/KV, changed Brain/profile refusal and source-free synthetic witness. B8 formal NOT_RUN. UX4 waits B8/UX2: existing worker/poll event identity, progress, pause/cancel and stale event refusals; UX5 waits UX4/UX3: verified library/relocation, restart, redacted reports; UX6 waits UX5: actual interaction/accessibility and participant/physical environment. No UI source edits or early formal acceptance while dependencies stay HOLD. C21C1–3, C22–25 and R2 unchanged.
- **O2 actual entry now, not a repeat audit**: owner appoints named/coded distinct operator/evaluator, provides separately controlled compatible offline Linux x86-64 host or equivalent independently reviewed evidence route (Windows Native delivery remains final requirement), confirms authorized private original/Brain custody and rights including tokenizer-only access to the exact original for hidden category verification. Operator rechecks both artifact hashes/sizes, signed separation/no tuning, exact corrected upstream tokenizer and Capture V2 archive, actual loader/backend/host and resource/output bounds, canonical stage mapping/precision and public criteria. [Intake](evaluator-freeze/OWNER-AND-EVALUATOR-INTAKE.md) and [readiness](operator-kit/OPERATOR-READINESS.md) retained; corrected Linux archive SHA `13114509c03a31a9abe692d9d072d82a57d7c3c8e858dd35b2240450ea7c6f12` model-free only. Use admitted existing tokenizer-only route to independently verify categories, no neural forward, privately create 12 valid incl exact context boundaries / 8 invalid / 4 teacher schedules, salt >=128 bits, genuine signed commitment; no developer raw cases or salt. Exact tested BCE commit/Brain/plan/runtime, corrected binary/build receipt, actual host/dependencies, criteria/public suite and per-case binding in signed freeze. Required actually enforced hard cumulative deadline and limits; no Guardian obligation, no bypass via unchecked launcher. If no qualifying operator, host, artifact or rights, HOLD_REFERENCE; no speculative build or repeat paperwork.
- **O3 not requested for execution yet**: after genuine independent freeze exists, ask for a distinct owner authorization for one exact offline CPU-only paired campaign under original 300 s per complete case and 1800 s total, all approved public/hidden and teacher schedules, no retry. If independently eligible external evidence matches all identities, reuse it. Preserve failure/refusal and independent verdict, no self-certification. Do not treat successful local tests as B1–B5 formal PASS. R2 independent final remains separate.

Formal progress unchanged 14/60 (23.3%) and 14/33 (42.4%) count proxies; G01 development GO, G02 PASS, A3 PASS_LOCAL_STRUCTURAL, O1 complete, HOLD_REFERENCE. AEGIS Unified/AI-Psychiatry Anti-Loop GUIDED; no native/executable governance or independent certificate, no usage telemetry. Stop here until real O2 inputs or demonstrably new eligible source defect.
