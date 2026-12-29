# GENESIS G14 — Exact Prefix/KV economic probe (2026-12-29)

**PASS_RESTRICTED_CONTRACT_AND_ONE_REAL_CACHE_OFF_BASELINE / HOLD_PREFIX_REUSE / NO_CHANGE.**

Base `3565120a6912dbeb07c44a8bfed15bd67cc195be`; exact probe source `d11d40bac799e370c4ec784a89e06a2ab55b4b3c`. Retain G00–G13 (509/509) and original full per-turn identity checks; G05 disabled, G07 restricted, G08–G10 and G13 NO_CHANGE. G12.2b cold hosted CPU scope remains qualified as before. No production changes, Rust rebuild, merge or physical qualification.

## Scope and method
Use the original qualified CPU b13667 ANN route, original isolated G12.2b detached launcher and original persistent alpha pilot engine. Same exact previously qualified 144811072-byte SmolLM2-135M-Instruct-Q8_0 GGUF (SHA256 40f7094960b6ede829145d102ca79451b364b27d9d8694d4406e002024cff357), its verified mapping (SHA256 ec0ef57fe564da7b8e5d6dde3b09f3d2444b7d38dd722834145fd9c1a1abe2c6), model revision 91e94c6d3178482531fc34c5532744446f584317, original runtime reconstructed from 46 existing pinned Git parts (archive SHA256 1210d24cd62458225181108ebd71fb80ae58765ff018ebd0865d6577dce6cd91, executable SHA256 9bffa472725bde2de0cf2935dfbef978aa3a49e7f10c68093680f90bdae0dd81). One disposable acquisition, exact bytes and cleanup PASS. No new runtime or model committed. One owned persistent Job, CPU only, one explicit slot (0), fixed seed 1, temperature 0, context 256, max 4 predicted tokens/turn, at most eight turns. Actual native /tokenize output passed into original /completion transport and original streaming parser; bounded read-only SSE witness validates observed token IDs, first generated token, slot and exact counters. Three planned identical-prompt pairs and two divergent turns; fail closed at any missing witness. No independent execution engine or raw KV access.

## Hosted evidence
[Windows run 52504074112](https://github.com/AcoBenny/BCE-Studio/actions/runs/52504074112), job 162433084060, conclusion **failure** because the economic experiment returned HOLD; exact checkout/source, 8/8 focused methods, host/runtime preflight, exact model acquisition and cleanup passed. Same eight methods also passed locally, not double counted. Cumulative **517/517** final scoped test executions (509 retained + 8 new); this is not 517 real inferences.

| Observed native baseline, cache_prompt=false only | Value |
|---|---:|
| Native input tokens evaluated | 89 |
| Native generated token IDs | 4 |
| Native cache_n | 0 |
| First generated token, client stream TTFT | 194.6136 ms |
| Backend prompt processing | 181.788 ms |
| Backend predicted time | 22.919 ms |
| Backend completion wall | 217.761 ms |
| OS Job peak/private committed bytes | 234471424 |
| OS working set bytes | 193536000 |
| Active processes | 1 |
| Native Job commit cap | 2147483648 |
| Cold turn end-to-end including initial launch and full identity checks (preceding Atlas verification excluded) | 7424.1399 ms |

Exact output digest, prompt IDs and generated IDs are in the raw receipt. This single cold baseline cannot establish warm economic benefit or instrumentation overhead.

## Demonstrated blocker
Native first completion succeeded. Second attempted turn stopped **before tokenization or completion dispatch** at `HOLD_NONZERO_TOKEN_COUNTER`: original `alpha_pilot._engine` calls `real_model_probe.counters` on /metrics before every turn, including persistent turns. That original validator rejects nonzero recognized counters (`prompt_tokens_total`, `tokens_predicted_total`, `prompt_tokens`, `tokens_predicted`). Prior successful completion makes this cold zero-counter predicate unsuitable as the sole warm-session predicate. Exact triggering metric name/value was not captured; no inference about it. One observed dispatch, one verified turn, two attempted, zero cache-on dispatches, no unknown dispatch effect, OWNED_JOB_EXIT. Neither deterministic parity across cache modes, prefix invalidation, TTFT/RAM benefit nor actual reused KV bytes are demonstrated. Actual KV bytes and VRAM remain OPAQUE; full logits UNSUPPORTED. No relaxation, replay, inferred reuse or change to original guards. Product route remains NO_CHANGE.

## Graphify and custody
[Graphify 52504097882](https://github.com/AcoBenny/BCE-Studio/actions/runs/52504097882), graph-only commit `55960cc72eca34ef3945c703c06fb0f7e313dc6c`: G01/G02 both FRESH (four recorded checks), source marker `c21d356f6eb2e7cea59a97f1f70363e087ee8838`, exact two new Python blobs, G02 coverage 18/18 probe and 13/14 test symbols (nested local class R unmatched), no parse errors. G02 graph hash agrees with G01. No original source changes. The final evidence/checkpoint commit is documentation only.

Free First: one standard public Windows job plus one standard public Graphify job; expected incremental USD 0, actual billing inaccessible, no Paid Fallback. No further hosted replay.

## Next bounded increment
If authorized, G14.1 only: inspect real warm-session counter schema and actual metric values on the same owned backend, preserve exact cold-zero admission and all other original protections. Require exact monotonic reconciliation against authenticated prior accepted requests and directly validated native counters; reject unknown, external, replayed or mismatched activity. Do not equate any nonzero value with success, disable the original guard, or proceed to a prefix economic comparison without proving that warm admission can remain exact. Otherwise HOLD.
