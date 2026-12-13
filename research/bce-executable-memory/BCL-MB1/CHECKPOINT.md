# BCL-MB1 | Codex Windows qualification and checkpoint

13 December 2026. **PASS for the experimental reference implementation on Windows.** Qualification started from a clean checkout of `8869f4ca85103ce3e0e1c81745836d20af444e7f` on `research/bce-cognitive-lab`. The [redacted Windows receipt](RESULTS_WINDOWS.json) identifies the tested source files, exact evidence hashes, benchmark counts and remaining gates. Raw logs and test workspaces stay local.

## Source review

The learning ledger is the fourth revision-manifest field and uses the existing SQLite store and content-bound CURRENT pointer. The extended reader from `691b475aee7eb16d8a8f79c95b16740c99e788eb` and ancestor restoration control from `02bca52800a03cc1adfb4239c30e1c90ddaf30d4` passed on Windows. Effective REVOKED describes an admitted cell absent from the current revision. INVALID describes a contradiction to the trusted catalog. INSUFICIENT covers unsupported or unavailable evidence. Proposal records store a SHA-256 of raw text. The catalog is closed, approval digests preserve content integrity and the explicit BCL-LAB marker is a cooperative test guard.

- A rule preview without the active Ohm current premise now returns INSUFICIENT. With the independently seeded Studio premise, all nine scoped compiler checks pass and the learned rule proves 48 W.
- Previously admitted rule, fact and macro identities retain their admission history after an ancestor restore. The admission paths require reconciliation before a repeated admission. Explicit restoration of the admitted revision can reactivate the identity.
- The Windows compiler publishes its prepared file through a same-volume rename that refuses an existing destination. The regression inserts an output after the initial existence check and confirms the competing file and original database survive byte-for-byte, with the old grant consumed. [Python's `os.rename` documentation](https://docs.python.org/3/library/os.html#os.rename)

## Local results

- **Reference registry and regressions.** Eleven scoped suites passed. These include 9 registry tests, 64 compiler assertions, 30 fixture guard assertions, the 6 Plasticity tests and 33 Studio HTTP checks. The registry reopened in a fresh process with the same revision, records and verified macro proof. Tests covered cascade revocation, ancestor restoration, complete history readback from a quiescent workspace copy, byte equality after negative admissions, competing publication, 128 ledger entries, conflicts and database/record tamper rejection. The first Imagination HTTP run hit a Windows connection reset on a rejected request. The isolated HTTP check and complete six-test suite subsequently passed. Four Node syntax checks passed.
- **Visible benchmarks.** BCE-015 and BCE-016 each ran 144 case/arm rows. The learned arm had 48/48 exact, with 30 verified positives and 18 correct nonpositive outcomes. Zero false verified results were observed. Timing and coverage describe the visible fixtures. Raw rows stay local.
- **Pinned native R2.** Offline Windows compilation and the Rust unit tests passed. The paired legacy benchmark completed 32/32 trials. Single-write process crash recovery passed and the reference/native lifecycle parity matched at 1,024 cells. The separate bulk-crash gate remains HOLD. A rollback sidecar was present after precommit exit and remained after a writable reopen recheck. The closed-snapshot guard refused the copy. The compiled R2 binary is a legacy engine and the BCL registry scope remains reference-only.
- **Existing local model.** Ollama 0.40.18 with the cached Qwen3 4B weights ran in a separate loopback-only process with cloud disabled. The two CUDA compatibility attempts timed out. The CPU attempt returned an incomplete response at the frozen 96-token limit. The benchmark arm is NOT_RUN. The CPU diagnostic token usage is recorded separately. [Ollama local-only configuration](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features)

## Reproduction

Run from the root of a distinct experimental checkout. The Local Bridge creates run-specific scratch directories and keeps raw logs local. Use scratch and cached Rust inputs separate from the installed BCE tree.

```powershell
python -B .\research\bce-executable-memory\BCL-MB1\qualify_local.py --work <experimental-scratch-root>
python -B .\research\bce-executable-memory\BCL-MB1\qualify_native_r2.py <existing-local-bridge-cache> <experimental-native-scratch-root>
```

The first command covers BCL-MB1, compiler, composition, the BCE-016 reference fixture and guards, and the Studio and macro lifecycle regressions. The second uses the pinned R2 generator in a separate offline checkout and runs the legacy probes. It reports the bulk-crash hold if the sidecar recurs. Keep the tests away from the installed application and personal memory.

## Benchmark contract (not results)
Minimum 120 reviewer-held cases, fixed before trials: 30 typed arithmetic (including wrong unit, zero, signed quantities and applicability), 30 graph/structural composition (novel combinations, cycles, macro dependencies), 20 RO/EN paraphrases (supported and unsupported), 20 conflict/revocation/restore, 20 missing/unsupported/work budget. Independent expected answers and status; no model grading itself. Visible smoke is not blind. Compare specialized direct algorithm, frozen unlearned BCE, existing learned BCE, local LLM alone, BCL hybrid; common facts and goals, supported coverage recorded. Record per-case family, split, arm, expected status/value, actual status/value, proof verified by existing checker, model calls, acquisition and query tokens, end-to-end cold/warm elapsed time, memory where measured, disk bytes, revision and errors. Distinguish correct abstentions from verified positive answers, no missing observations treated as zero tokens. Report p50/p95, total acquisition+query cost, coverage and exact/equivalent correctness; only estimate break-even for comparable quality. Hard gates zero false verified and unauthorized mutations, scoped regressions pass, exact restart proof and revision identity, negative learning leaves DB bytes unchanged. No general intelligence or speed claim.

## Remaining gates

Independent qualification awaits the reviewer-held 120-case corpus. Native BCL integration awaits a native adapter. The legacy R2 bulk-crash gate awaits a recovery procedure that produces a closed snapshot while preserving the original evidence. The Playwright render suite awaits a compatible local test dependency. Publication is limited to this research branch and its redacted evidence.
