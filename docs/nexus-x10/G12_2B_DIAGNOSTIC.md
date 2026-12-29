# G12.2b — Windows Job accounting correction

**PASS_SCOPED_REAL_INFERENCE_AFTER_LAUNCHER_CORRECTION.** The exact cause and a minimal corrected experimental route have real hosted evidence. Original BCE/ANN/FCR015 files, executable and process/resource guards remain unchanged.

## Before/after
| Evidence | Original launch | Detached launch |
|---|---|---|
| Hosted run | [52489678083](https://github.com/AcoBenny/BCE-Studio/actions/runs/52489678083) (FAIL) | [52490194397](https://github.com/AcoBenny/BCE-Studio/actions/runs/52490194397) (PASS) |
| Tests | 45/45 | 50/50 |
| Native Job list at accounting gate | llama-server.exe PID 7276 + conhost.exe PID 5980, both LIVE | only owned llama-server.exe, all 3 observed samples |
| Configured active limit / cap | 1 / 2147483648 bytes | unchanged |
| Inference | 0 backend-reported dispatches, HOLD | 1 real dispatch, 4 evaluated and 4 predicted tokens |
| Release | empty list at close | OWNED_JOB_EXIT; verified empty list at close |

Model-free control reproduced conhost.exe with the original launcher and rejected execution of a prohibited child. Native JobObjectBasicProcessIdList returned a complete stable two-member list at the actual gate; both members verified by native process handle, creation timestamp and image basename/path hash; conhost created 61000 100ns ticks (6.1 ms) after the owner. It remained live when observed; job was empty at release. Exact conhost exit timestamp not observed; no claims about continuous monitoring. No unrelated process scanning, killing, or disabling conhost globally.

Only the original CREATE_NO_WINDOW flag is exchanged for DETACHED_PROCESS in an isolated runtime subclass; exact init source equality apart from that expression is checked. CREATE_SUSPENDED, CREATE_UNICODE_ENVIRONMENT, standard handles, original pre-resume Job assignment, ownership, memory limit, one-process guard and fail-closed checks unchanged. No breakaway. Original Python class restored at exit. Model-free inert and child-attempt controls passed with no conhost members in sampled lists and zero final members; child execution rejected.

## Actual backend telemetry (corrected run)
- SmolLM2-135M-Instruct-Q8_0 exact verified source and canonical map, 272 tensors/63 macros; pinned CPU b13667 recovered from original 46 committed parts; no runtime download.
- Load 266 ms, completion 46.512 ms, Atlas adapter E2E 19.313575100 s (includes full identity checks/extraction/profiling; not an economic benchmark).
- OS Job process private memory and peak commit 234491904 bytes; working set 191254528 bytes; active count 1. 26 callback handler calls, sampled body wall sum 700500 ns; no callback dropped/invalid. No controlled end-to-end instrumentation overhead measurement; actual KV, allocator, model RAM/VRAM/residency opaque and operators/blocks/transfers/native session unsupported.

## Scope and custody
Prior 483/483 + 10/10 new final methods = 493/493 scoped tests (no duplicate regressions). Two Windows standard jobs, one Graphify standard job; public repo Free First, expected USD0 incremental, actual billing inaccessible, no Paid Fallback. Same pinned model acquired once per disposable job, both cleanup PASS, no model or rebuilt executable committed. Prior CPU identity HOLD did not reproduce; it is not generalized as fixed. No physical qualification, product route promotion, Rust rebuild or merge.

Graphify [52490221213](https://github.com/AcoBenny/BCE-Studio/actions/runs/52490221213) G01/G02 FRESH, 34/35 scoped Python symbols matched; nested DetachedSuspendedProcess class not matched by G01, no parse errors and exact four source blobs present. See G12_2B_MEMBERSHIP_FIRST.json, G12_2B_EVIDENCE.json and G12_2B_GRAPHIFY_EVIDENCE.json. G13 can proceed with full identity verification retained and any change contingent on exact custody/exclusion and measured benefit. The detached correction is qualified only in this experimental cold CPU Rapid route on hosted Windows, not the original product launcher, warm/GPU or physical Lenovo.
