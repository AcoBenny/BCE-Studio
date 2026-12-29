# G12.1 — Hosted real telemetry qualification

**Result: PASS_IN_RESTRICTED_SOURCE_SCOPE_AND_REAL_FILE_STRUCTURE / REAL_INFERENCE_HOLD.** The source and a real immutable file structure are verified; actual inference is not qualified.

## Evidence and gate results
| Gate | First attempt | Bounded correction |
|---|---|---|
| Source | a31d2cdd03af4ebdf8e4796276b673b765290516 | 25cd5fa83adc2037b592854755352213b5f87574 |
| Hosted workflow | [52481820418](https://github.com/AcoBenny/BCE-Studio/actions/runs/52481820418) (FAIL) | [52482256341](https://github.com/AcoBenny/BCE-Studio/actions/runs/52482256341) (FAIL) |
| Focused methods | 11/11 | 12/12 |
| Retained regressions | 51/51 G11–G12 | 24/24 G12 |
| Runtime | 46 existing Git parts verified and assembled, 27763086 bytes | exact source custody PASS; preflight failed before model acquisition |
| Host admission | PASS | HOLD_CPU_HOST_IDENTITY |
| Real model | exact source/map, 272 tensors, 63 macros, verified structural only | SKIPPED |
| Backend | invoked, HOLD_LIVE_JOB_ACCOUNTING | NOT_RUN |
| Inference | backend reported 0 requests and 0 real dispatches; no accepted successful-trace receipt | no dispatch |
| Cleanup | PASS | PASS |

Original CPU identity asserts a valid digest and identical CPU digest on both discoveries; which predicate failed was not exposed. Original live accounting asserts a single active process, exact job limit, positive private bytes and peak commit each within cap; which predicate failed was not exposed. The bounded supported caller cap of 2048 MiB never reached the backend in the correction. No further replay, no evidence of improved accounting.

The real file was acquired once, exact pinned SHA-256 and size, from the previously qualified source revision. Original bounded C13 projection of general.type from the held descriptor is opt-in and admits only the exact string model; general.type absent/unknown handling and neural authority restrictions remain fail-closed. No second parser, runtime download, GGUF modification, model installation or commit. Callback body timing is implemented and tested but not measured on accepted inference; even a measured value would not be controlled end-to-end instrumentation overhead. No actual token, latency, RAM, VRAM, KV, residency or transfer observations accepted.

## Scope
Prior 467/467 retained, plus 12/12 distinct final Windows methods = 479/479 final scoped hosted methods. Repeated regression methods not counted as new; the two hosted executions were 62/62 and 36/36 test methods, while the actual workflow outcomes were both failures. Graphify G01/G02 [52482280757](https://github.com/AcoBenny/BCE-Studio/actions/runs/52482280757) FRESH and 75/75 changed-scope Python symbols matched; parse errors none. Original BCE, ANN, FCR015 and runtime bytes unchanged, no Rust rebuild or merge. G05 disabled, G07 restricted, G08–G10 NO_CHANGE. Physical Lenovo qualification NOT_RUN.

Free First: 2 standard Windows jobs plus 1 standard Graphify job on public repository; no paid fallback used; incremental expected USD0, actual billing inaccessible. Stop until targeted diagnosis of the two original predicates is authorized or actual supported local Windows host is available. G13 is separately conditional on exact custody/exclusion and economic evidence; no original full verification relaxation.
