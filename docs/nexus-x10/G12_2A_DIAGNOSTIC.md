# G12.2a — exact failing neural gate
**EXACT_FAILING_PREDICATE_IDENTIFIED / REAL_INFERENCE_HOLD**.

[Hosted Windows job 52486059126](https://github.com/AcoBenny/BCE-Studio/actions/runs/52486059126) ran original, byte-pinned G12.1 through a bounded read-only Python profile witness. 4/4 new predicate tests, 36/36 retained G12/G12.1 regression methods. Prior 479/479 + 4/4 = 483/483 final scoped methods, no duplicate regression counts. Overall workflow failed, not a neural completion.

Model/Atlas and CPU identity passed; all three actual CPU identity comparisons returned matching valid digests, including both discovery components, and volume digests present. Earlier G12.1 CPU identity HOLD did not reproduce; the exact historical failing subpredicate is still unknown. One acquisition of the previously verified 144811072-byte GGUF and existing 46-part CPU runtime; cleanup PASS.

Original WinJob sample during initial load: 1 active process, private bytes 389120. At the exact original remaining_fit call after tokenization the arguments were:

| Original predicate | Observed | Result |
|---|---:|---|
| active_processes == 1 | 2 | FAIL |
| job_limit_bytes == cap | 2147483648 | PASS |
| 0 < private_bytes <= cap | 233922560 | PASS |
| 0 < peak_job_commit_bytes <= cap | 240455680 | PASS |

Original assert_guard precedes remaining_fit and requires ActiveProcessLimit=1, job/process memory cap and flags unchanged. Remaining_fit rejects ActiveProcesses=2. This is **not a RAM-capacity failure**. No inference was dispatched according to the directly returned backend failure receipt; original release OWNED_JOB_EXIT, successful-trace release remains unverified. No accepted neural observations or overhead qualification. The membership of the second accounted process, any transient process exit/handle anomaly, and the historical identity failure remain unresolved. Do not equate reported active count with two verified live images, change cap/limit, or bypass ownership.

Next bounded increment G12.2b: native JobObjectBasicProcessIdList membership, exact owned PID, native read-only job-member image identity and lifetimes; compare accounting with actual list; model-free control first, no artificial evidence. Correct only the proven defect, with exact process containment and original checks retained. No further unchanged inference replay.

Graphify [52486107077](https://github.com/AcoBenny/BCE-Studio/actions/runs/52486107077) G01/G02 FRESH, 14/14 scoped symbols, no parse errors. Diagnostic code only; original ANN/FCR015/BCE and runtime unmodified. Free public standard runners, expected incremental USD0, actual billing unavailable, no Paid Fallback. No Rust rebuild, merge, or physical qualification.
