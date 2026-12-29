# GENESIS G14.1 — Exact warm-session counter reconciliation (2026-12-29)

**PASS_SCOPED_CACHE_OFF_WARM_COUNTER_RECONCILIATION / PRODUCT_NO_CHANGE / G14_PREFIX_REUSE_HOLD.**

Base `5cdc279dd27fb67d41bf2fc0987a9b1c830e3249`; probe source `90b321ddd20fd221e185d446b1d53bc8f36beda4`. Retain 517/517 historical final scoped executions, add 11/11 new Windows focused contract methods (the same eleven also pass locally, not double counted): **528/528 total**. G05 disabled; G07 restricted; G08–G10 and G13 NO_CHANGE. No original ANN/BCE/FCR015 file edits, Rust rebuild, merge or physical qualification.

## Real qualified backend evidence

[Windows run 52506033215](https://github.com/AcoBenny/BCE-Studio/actions/runs/52506033215), job 162439785622, all steps success. Exact source/parent and 29 blob checks, original CPU b13667 runtime reconstructed from 46 existing pinned Git parts, host Job preflight PASS. One disposable acquisition of same exact 144811072-byte SmolLM2-135M-Instruct-Q8_0 (SHA256 40f7094960b6ede829145d102ca79451b364b27d9d8694d4406e002024cff357; revision 91e94c6d3178482531fc34c5532744446f584317; map SHA256 ec0ef57fe564da7b8e5d6dde3b09f3d2444b7d38dd722834145fd9c1a1abe2c6). Same original G12.2b detached launcher and persistent engine, CPU only, one Job, slot 0, fixed Rapid role, context 256, 2 threads, seed 1, temperature 0, four output tokens; three cache-off completions only. Original full per-turn file/model/runtime verification, owner/listener, governor, Job/memory/lease, request/response and release checks unchanged. Diagnostic observer also verifies handle membership, process creation and image identity, exact endpoint/key, call sequence and bounded native /metrics evidence. No secrets retained.

## Exact blocker and reconciliation

Native declared counter HELP/TYPE:
- `llamacpp:prompt_tokens_total`: prompt tokens processed, excluding cached tokens.
- `llamacpp:tokens_predicted_total`: generation tokens processed.
- `llamacpp:prompt_tokens_cached_total`: prompt tokens reused from cache (observed separate counter, zero in all nine samples, NOT yet part of the admission ledger).

Original warm gate on the unchanged native bytes rejected twice with `HOLD_NONZERO_TOKEN_COUNTER`. Native metrics line order and original regex identify the first failed predicate: `llamacpp:prompt_tokens_total 89` at turn 2, `178` at turn 3; `tokens_predicted_total` was 4 and 8 respectively and also nonzero. Cold original validator executed unchanged and observed zero for both counters.

| Turn | Load | Before processed/generated | Delta | After | TTFT ms | Private bytes |
|---|---|---|---|---|---:|---:|
| 1 | COLD | 0 / 0 | 89 / 4 | 89 / 4 | 140.4993 | 234700800 |
| 2 | WARM | 89 / 4 | 89 / 4 | 178 / 8 | 152.5858 | 234848256 |
| 3 | WARM | 178 / 8 | 89 / 4 | 267 / 12 | 157.4981 | 235446272 |

Every turn used the same exact native input/output IDs and output digest as G14 cold baseline. All nine snapshots (original guard, pre-POST, post verified completion) reconcile the two native totals exactly; plus observed zero cache counter and idle processing/deferred gauges. Three real completions, no unknown dispatch effect, one active process, 2 GiB enforced Job cap, confirmed OWNED_JOB_EXIT, cleanup PASS. No replay or fallback; exact same native prompt/output parity in this one cache-off family, not cross-mode parity or a speedup.

Only in this disposable diagnostic process, the existing `real.counters` callable is intercepted: actual unmodified bytes go to the original validator first; all original cold checks retained, original warm failure recorded rather than hidden, then strict warm predicate admits only exact preceding ledger totals for the same endpoint/owner/turn. No synthetic zero, no original file modification, no product route replacement. A second native sample before each completion and an actual post-completion sample compared against exact native token IDs and count; failures never advance ledger. Eleven focused tests reject malformed/unknown schemas, duplicate/labelled/fractional counts, non-idle observations, external delta, reset, invalid receipt, replay and cap. These are contract negatives, not hostile same-user OS tests. No proof against privileged local host interference; exact scope is an isolated authenticated owned runner. The third cache counter is observed, not enforced yet, so no cache-on qualification. Raw samples are scoped evidence, not actual KV allocator bytes, logits or VRAM.

## Graphify

[Graphify 52506063080](https://github.com/AcoBenny/BCE-Studio/actions/runs/52506063080) success, G01/G02 FRESH before and after graph-only commit `854505ff88ed55e64da1da85058f79d675716917`, source marker `39de682486184f6eeaa3759f7096b1c715ea69cb`. Exact two changed Python blob pins, 19/19 probe + 14/14 test symbols, no parse errors, graph hash link correct; 3 parsed / 938 reused. Final evidence/checkpoint/roadmap status commit is documentation only.

Free First standard public Windows runner plus public Graphify runner; expected incremental USD 0, actual billing inaccessible, no Paid Fallback. No physical qualification.

## Next bounded step

G14.2: extend the isolated ledger to include the *native separate cached prompt token total* and exact per-turn processed/cached/generated delta, idle/identity/slot and original guards. Cold zero, reject missing/schema drift or unexpected activity. Then repeat G14's predeclared exact cache-off/on and divergent-prefix comparison only if the third counter and exact other witnesses can be reconciled, including invalidation and release. No claims of broad cache authority, actual KV bytes or performance if not exposed or no benefit. Otherwise HOLD/NO_CHANGE. G15 independent if G14 cannot prove benefit.
