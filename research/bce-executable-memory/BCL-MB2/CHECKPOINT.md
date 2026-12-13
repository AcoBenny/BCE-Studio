# BCL-MB2 | Windows native qualification

13 December 2026. **PASS for the scoped Windows native lab.** Qualification started from clean checkpoint `0cdca6336ec51932bdc2397427cc053b5c791a83` on `research/bce-cognitive-lab`. The reference evidence is [MB1](../BCL-MB1/RESULTS_WINDOWS.json) at `05471e55b80fe61e6c33a200b290c33c3f6c9c2e`. [The MB2 receipt](RESULTS_WINDOWS.json) records the source and build identities, test results, runtime failures and raw log hashes. Test workspaces and raw logs stay local.

## Implementation

`native_registry.py` uses the R2 transport for native add, compose, revoke and query. Native snapshots are compared with Python's structural verifier before publication to the existing revision store. The fixed bulk path preserves the transport byte and logical budgets, with a maximum group of 32. The 65-cell probe used groups of 32, 32 and 1 and read all 65 cells back. The MB2 registry's address limit is 256 cells. Native bundle import and preview return explicit refusals.

- A macro preview at the 256-cell ceiling previously inherited the 1,024-cell reference guard. The native preview now enforces the same slot limit as rule admission. The regression checks refusal and unchanged CURRENT and database bytes at 256 cells.
- A rejected native transport call previously propagated an internal HOLD exception outside the inherited Store rejection path. The adapter now returns through the existing exception contract and retains operation timing. The forced-failure control verifies refusal, with no second execution path or revision change.
- The final native suite passed all five tests. A fresh process reopened the exact admitted revision and reproduced the verified 48 W macro proof. Tests covered VALID admission, byte-for-byte isolation of INVALID and INSUFICIENT, cascade revocation and restoration of the same proof.

## R2.1 recovery

Offline R2 compilation used the cached Cargo inputs and the pinned generator. All frozen R2 and both derived R2.1 identities matched. The generated adapter suite and recovery fixture suite each passed five tests. Eleven native controls passed, including SQLite integrity and foreign-key checks, exact recovered snapshot identity, original base byte equality and absence of sidecars on both recovered copies.

Precommit recovery yielded 8 cells with sequence 8. The 12,824-byte journal was still present beside the original crash fixture after the SQLite backup. Postcommit recovery yielded 12 cells with sequence 12. The R2.1 results qualify recovery of these disposable fixtures. The cause of the MB1 writable-reopen residue and physical power-loss recovery remain open.

## Qwen3

The local Ollama 0.40.18 diagnostic reused the cached `qwen3:4b` Q4_K_M weights in a separate CPU process on loopback. Cloud mode was disabled. The native chat endpoint received an explicit JSON schema, `think:false` after capability discovery, and a 256-token limit. The request completed with `done_reason=stop`, 150 prompt tokens and 50 generated tokens in 15.812 s, including 6.246 s of model loading. The response put the unit in the canonical numeric field. BCE-013 rejected the quantity, leaving the diagnostic at HOLD. The completed response did not meet the condition for a 512-token follow-up. [Ollama chat parameters](https://docs.ollama.com/api/chat)

## Visible benchmark and reproduction

The matched benchmark passed all 32 visible trials. Four arms ran twice at each initial occupancy. Each trial added 32 cells and checked 12 exact queries. `bulk_fixed` used two adapter sessions in each trial. The legacy benchmark has a wider address range than the MB2 registry. Both runs used the pinned generator, with distinct executable hashes. Measurements are descriptive.

| Initial occupancy | MB1 `bulk_fixed` median | MB2 `bulk_fixed` median |
|---:|---:|---:|
| 0 | 2,355 ms | 1,047 ms |
| 256 | 2,387 ms | 1,105 ms |
| 768 | 2,351 ms | 1,414 ms |
| 992 | 2,664 ms | 1,422 ms |

Run these commands from the root of a distinct experimental checkout with a new scratch directory outside the installed BCE tree. The first command uses the Local Bridge and existing offline toolchain. The second uses model assets already present on the laptop.

```powershell
python -B .\research\bce-executable-memory\BCL-MB2\qualify_mb2.py <offline-toolchain-cache> <native-scratch-root>
python -B .\research\bce-executable-memory\BCL-MB2\diagnose_qwen.py <ollama-exe> <existing-model-cache> <model-scratch-root>
```

## Independent 120-case protocol
Reviewer other than implementer prepares private immutable corpus and independent expected answers before evaluation, publishes only SHA256 and family counts until candidate frozen. 30 typed arithmetic and units, 30 structural composition/graphs, 20 RO/EN paraphrases, 20 contradiction/revocation/restore, 20 missing/unsupported/budget. Distinguish structural split from mere numeric change. Same facts and goals for specialized direct baseline, unlearned BCE, existing learned BCE, local LLM and MB2 hybrid; mark unsupported arms explicitly. Record case ID, expected/actual status and value, proof validity, acquisition/query tokens and calls, latency incl startup/IPC, RAM where observed, disk growth, source revision and failures. Zero false verified and unauthorized mutations, scoped regressions, restart proof and revision equality; separate correct abstentions from verified answers. Report p50/p95 and total costs only on comparable quality. Reviewer-held corpus absent: NOT_RUN, no independent certification.

Publication stays on the research branch. Browser integration, broader model qualification and physical recovery remain open.
