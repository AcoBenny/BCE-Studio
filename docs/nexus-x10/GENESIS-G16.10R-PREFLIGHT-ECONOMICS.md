# GENESIS G16.10R — Exact native preflight reliability and economics

**Disposition: PASS_SCOPED_DIAGNOSTIC; historical refusal UNKNOWN; optimization PARK / production NO_CHANGE.**

Anchor `049daccc38d85d7dca3359562241fa868c63b39c`; diagnostic `e038b766f9b4fb8c035bf7982d301a585ecb52bf`; exact experimental branch `the-impossible-dreams-about-me`. Reuse 813/813 G00–G16.9R final methods and prior graph; 13/13 new Windows diagnostic tests, 826/826 cumulative. Four actual model-free preflight observations are separate from test-method count. No trained inference or actual harness qualification.

## Measurement design
One standard public Windows-2022 job [52711587427](https://github.com/AcoBenny/BCE-Studio/actions/runs/52711587427), job 163134903783. The exact G16.9R release ZIP 40,916,003 bytes, SHA256 8a793045f09f4acd8f6954207dd00ae8fd966e67295e958018da98317129fd6a, tag genesis-g169r-885f8aa3872c was downloaded from this repository and verified before extraction; no model download, new runtime build or repackage. Both modes use the same pinned CPU archive 1210d24cd62458225181108ebd71fb80ae58765ff018ebd0865d6577dce6cd91. Actual installed and bundled CPython 3.12.10. Four sequential bounded trials (installed baseline, installed traced, portable baseline, portable traced), each fresh process and owner-created session, same directory for model/work because no model. Baseline calls unmodified bridge; traced wrapper calls original functions once with original returns/exceptions, separate owned diagnostic worker entry preserving original code object, interpreter flags, command, environment, cwd, native calls, limits, original witness and exit. Trace receipt is diagnostic only, never admission authority. Original source custody gate passed, no changes to original modules. Session and job-owned directory cleanup PASS. Explicit source/manifest verification separately timed outside bridge.

## Results
| Trial | Bridge seconds | Original status | Exact scope |
|---|---:|---|---|
| installed-baseline | 20.130011700 | PASS_SCOPED_MODEL_FREE_CPU_CAPABILITY | equal |
| installed-traced | 14.492381100 | PASS_SCOPED_MODEL_FREE_CPU_CAPABILITY | equal |
| portable-baseline | 14.873071600 | PASS_SCOPED_MODEL_FREE_CPU_CAPABILITY | equal |
| portable-traced | 15.521442300 | PASS_SCOPED_MODEL_FREE_CPU_CAPABILITY | equal |

Detailed inclusive phases (seconds; rows nest and must not be added as independent totals):

| Phase | Installed traced | Portable traced |
|---|---:|---:|
| Whole bridge | 14.492381100 | 15.521442300 |
| Host capture (two; four discoveries) | 12.728699300 | 13.364534000 |
| PowerShell CPU/GPU identity (four) | 5.095883600 | 5.525218100 |
| PowerShell storage inventory (four) | 7.588375800 | 7.794293900 |
| Native volume identity (eight) | 0.003582300 | 0.003760500 |
| Parent budget guard and OS samples | 0.003597600 | 0.003654000 |
| Worker native reserve guard | 0.001559000 | 0.001620100 |
| Direct timed SHA-256 calls (excluding embedded hashes) | 0.050292400 | 0.050954300 |
| Archive verified extraction (includes its verification) | 0.356281600 | 0.360630300 |
| Native parser help/version (22 launches) | 0.978818300 | 0.996251600 |
| Job guard including reserve and release | 0.002872500 | 0.003087400 |
| ABI allocator (including native DLL digests) | 0.017362000 | 0.017873100 |
| Owned worker transport | 1.715617000 | 2.108033500 |
| Owned worker timed body | 1.409157500 | 1.433835300 |
| Child process wait minus measured body (startup/import/teardown/transport, not pure spawn) | 0.297997600 | 0.664292100 |
| Explicit source/manifest verification outside bridge | 0.009206700 | 0.234775400 |

Parent and worker exclusive ledgers independently reconcile exactly in nanoseconds, not across process boundaries; raw rows and nested counts are in G1610R_HOSTED_EVIDENCE.json. Baselines intentionally uninstrumented. Four trials are a bounded matched observation, not repeated statistical benchmarking: installed traced is faster than baseline whereas portable traced is slower; no instrumentation overhead or speedup isolated from run-order/host variability. Host capture accounts for 87.83–86.10% of traced bridge; previous G16.9R 21.171753400 s is consistent with whole bridge scope, not inner worker or TTFT.

## Reliability and economic decision
All 4/4 exact original statuses PASS, exact observed stable scope parity (CPU/volumes, runtime/archive, DLL digests, profile matrix, allocation/guard/release, RAM total/cores), authority false, zero downloads/loads/dispatches, worker released and Job active after=0. Traced native Job active at sample=1, 2 GiB limit, positive peak job commit 397312 and 393216 bytes respectively. Prior generic HOLD_NATIVE_CHECK observation failed to retain exact native status. It is not reproduced here and cannot be diagnosed retroactively; no repair claimed. A new refusal must retain the exact original reason and observations; stop rather than retry blindly.

The dominant metadata costs are PowerShell CPU/GPU and storage inventory. Two captures each independently check model/work CPU and native volume identity and before/after revalidate host/budgets. Even when the directory is identical, replacing two observations by one would make CPU equality a tautology. Storage media/bus are not used in CPU-only admission, but original discover can fall back to metadata identity and independently re-observes native volume. A possible future exact native-only storage metadata subset requires its own parity, failure/identity/ABA tests and economics proof; no such candidate has been qualified here. Do not elide or amortize any checks from this timing observation alone. Original protected route and distribution unchanged; no speedup, TTFT, small-host physical fit, or general availability claim. PARK/NO_CHANGE is intentional rather than forced optimization.

## Gates
- Windows intermediate tests exclusively standard GitHub Actions Free First; one Windows job and existing code-only graph sync, public repo, expected incremental USD0; actual account billing unavailable and no paid fallback used. No personal laptop until Stable.
- Graphify [52711899531](https://github.com/AcoBenny/BCE-Studio/actions/runs/52711899531), G01/G02 FRESH, four checks, changed files 45/45 symbols, zero parse errors. Source 55488993e91fda4b08f918f71e9cf6f39e4921b3, graph publication d73526e0418168db2420928ff33c078ec242d996.
- Cold implicit; warm economic HOLD; Linux PARK. G05 disabled, G07 restricted, G08–G10/G13 NO_CHANGE. No original BCE, Rust rebuild, model download, merge, or premature Stable. 15/22 scoped closed, 17/22 reached.
- Next G17 independent bounded PROMETHEUS/Genetics using existing resume contract, unless exact authorized evidence enables actual named harness qualification (priority 1). Do not loop G16 preflight absent new reproducible evidence.
