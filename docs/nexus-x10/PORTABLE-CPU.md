# Product 1 · BCE Genesis Portable CPU

**Historical parent**. Follow [RC preparation](PORTABLE-CPU-RC.md) for the separate 901-file derivative, current launcher and recovery controls. Match the exact manifest before use.

Experimental development snapshot. The [Stable matrix](STABLE-WINDOWS-CPU.md) still governs promotion. This path supersedes the single-request design for new development. Historical receipts stay scoped to their original candidates. The [G00 v1.1 prospective delta](G00-V1.1.md) is independent. No performance, release or hardware claim.

## Trust and reproduction

[External inventory](PORTABLE-CPU-INVENTORY.json) binds payload source `20b8f4e5164a3791da614c9b0a9318e1d4087320`, base ZIP and manifest, engine and final manifest. [Builder](../../.github/genesis/g21_portable_candidate.py) at `a7346f4e596d295fff6b432aad1c871872d2f8b4` uses trusted Git objects and Python outside the package. Verify the exact development checkout independently first. Require a private, trusted, stable parent outside the repo. Use absolute paths and an absent destination. No network acquisition or execution of the target.

```text
python -I -B -S .github/genesis/g21_portable_candidate.py <new-directory> --base-zip <existing-pinned-G16.9R-zip>
python -I -B -S .github/genesis/g21_portable_candidate.py <existing-candidate-directory>
python -I -B -S .github/genesis/g21_portable_plan.py
```

Compare the last output to the [20-source static plan](PORTABLE-CPU-PLAN.json). Source pins include explicit delivery inputs in addition to the qualification imports. The separate checkout, envelope and manifest are trust inputs. Recheck the external inventory before each prospective launch. No package signature, trusted standalone bootstrap or protection against simultaneous same-user replacement between verification and execution has been demonstrated. No package was uploaded. The delivered interpreter is private Python 3.12.10. Only Start, Probe and Stop wrappers targeting the new entrypoint belong to this candidate. Retained legacy sources have separate entrypoints outside this qualification.

## Private state and custody

- [Scope](../../.github/genesis/g21_portable_scope.py) resolves LocalAppData by Known Folder and checks the original SSD admission against the model volume before creating the dedicated BCE-Genesis-PortableCPU child. Neither CI variables nor a user-selected state root are needed. Production checks recur on the original paths. UNKNOWN and HDD remain refusals. Local volume identity alone cannot establish medium.
- Require fresh exclusive creation or a fully verifiable prior registration. Bind TokenUser, pinned directory identities, SSD volume and exclusive owner guard. Use the existing protected DACL, single explicit ACE and same-directory no-replace handle rename. Refuse missing links in registration history, invalid user protection, unfamiliar entries, links or abandoned sessions. No takeover or ACL repair.
- [Storage](../../.github/genesis/g21_portable_store.py) checks the exact inventory before lookup, at the pre-process gate and at finalization. Use the original lock cycle, first empty to ASCII 0, later ASCII 0 unchanged. Never adopt a policy snapshot or unlink a foreign stage. Permit only verified empty policy lookup and advisory measured history. A successful completion needs exactly one additional verified observation through the original export code. A cancellation needs unchanged reports. No automatic policy promotion, cache equivalence, or persistence of prompts and generated content in retained reports.
- Up to 32 reports of at most 256 KiB each. Up to 34 append-only CurrentUser DPAPI records at 16 KiB each cover initialization, the lock byte and each completion. Check free space for staging before admission. This is a point-in-time check. An interrupted write, quota exhaustion or unrecognized migration stops progress. A valid previous copy of the entire state or malicious code running as the same user can defeat local continuity assumptions. No anti-rollback guarantee.
- [Owner](../../.github/genesis/g21_portable_service.py) accepts a local Rapid GGUF by explicit selection. Credentials are separate for API and owner. Ready output and credential paths are private. Capture in a private channel only. [Controller](../../.github/genesis/g21_portable_controller.py) binds held identity, digest and tensor map, delegates to the original cold CPU bridge and uses private function bindings for one validated lookup before creating the inference process. The model-free capability check remains separate. Only a new session should change the local model in this CLI.
- [Turn](../../.github/genesis/g21_portable_lifecycle.py) separates HTTP lease completion from worker ownership. Never accept another task until worker exit, verified release, exact retention, handle closure and READY. Refuse reused IDs within the owner, keep cancellation scoped to its task, preserve unknown effect and null dispatch count, never replay. A successful completion winning a race requires its report and keeps cancellation on HOLD. Quarantine on uncertain release or custody. Original shutdown joins the worker and may withhold cleanup on uncertainty.

## Restart, recovery and refusal

1. On a clean exit require both temporary credential names and every session directory absent. Reopen using a fresh session only after matching the complete private registration. A setup refusal before session creation cannot earn a normal cleanup score.
2. On contamination, interrupted publication, abandoned workspace, changed owner or revoked DPAPI access, refuse admission. Preserve the private state. No recursion, deletion, automatic repair, recovery from partial files, reset or new registration over existing contents. Stop using stale credentials. Withhold disposal if release or cleanup is uncertain.
3. At quota, refuse before launch. A safe, explicitly authorized way to manage retention and revoke or recover state remains required for Stable. No such destructive command is provided here.
4. Stage upgrades in a new verified directory. Keep data separate. Require compatible schema, identities and inventory. On incompatible schema hold for migration. Roll back only to a separately approved compatible distribution in a fresh directory. If no approved target exists, remain stopped. No downgrade or store rewriting on trust alone.

## Qualification plan, parked

The [reader and sequence checks](../../.github/genesis/g21_portable_qualification.py) have no job, process or inference entrypoint. They check private evidence. The sequence accepts structural inputs and never grants runtime authority. Never publish raw trace frames, seals, identifiers, private paths or credentials.

| Future gate | Required evidence on one candidate and host |
| --- | --- |
| Eligibility | Independently reviewed external launcher, provenance, same-volume SSD route with material eligibility evidence and new authorization. Refuse speculative runner retries. Trace only the original owner setup with setup_trace. Unknown media must stop before dispatch. |
| First start | Fresh registered store, empty lock and no reports. Exclusive owner, separate model and package, protected credentials. Check absent auth, owner bearer isolation, foreign origin refusal, exact catalog and CPU profile, then independent store read. |
| Two turns | One real unary and one real stream with distinct IDs. Require original admission each time, authenticated output, one attempt, owned exit, full binding of each observation to actual receipt and exact previous inventory plus one. Read closed only after the worker finishes. Compare owner seal and independent snapshot before proceeding. |
| Exit and restart | Authenticated stop, exit 0, original 18 operations, independent credential and directory absence. Compare identical retained lock and two reports after exit. Start the same verified package on the same host with fresh session credentials and recheck all identities and the registration chain. |
| Active cancel | Use the original read-only native witness in the second owner only. One stream, maximum one authenticated cancellation after nonempty nonterminal native SSE. Require [native ordering](GENESIS-G21.1R-NATIVE-CANCEL-CONTRACT.md), HTTP 202, cancellation error without success or DONE, empty owned Job and closed handles. Preserve HOLD_PILOT, HOLD_UNKNOWN_EFFECT and null real_dispatches. Retain the same two reports and lock. |
| Exit and disposal | Second full cleanup. Independent inventory before shutdown, after exit and after authorized disposal. Only an explicitly job-owned temporary model may ever be eligible for disposal. User-selected data must remain untouched. Preserve authorized state. No inter-job persistence claim. |

No Windows authorization. If later justified, propose at most one standard 30-minute Windows job, two sessions, three CPU requests and one authenticated cancellation under the previously scoped limits. Any violation stops new work. Record unknowns and complete safe shutdown when possible. A real Windows launcher still needs reviewed private transport, per-turn wire and receipt binding, capability and lineage checks, and safe disposal. The static source plan grants no execution approval.

## Cloud evidence

| New tests | Scope |
| --- | --- |
| [3](../../.github/genesis/test_g21_workload_v11.py) | Prospective G00 input delta, inverse and symmetric structural validation |
| [20](../../.github/genesis/test_g21_portable_store.py) | Storage, links, interrupted publication, quota, restart and refusal |
| [13](../../.github/genesis/test_g21_portable_controller.py) | Controller concurrency, release barrier, shutdown, replay and owner boundaries |
| [8](../../.github/genesis/test_g21_portable_candidate.py) | Actual archive and two distinct paths, tamper, pins and source closure. Requires BCE_TEST_G169R_ZIP pointing to the existing pinned archive. Missing archive skips this group and keeps delivery unverified. |
| [15](../../.github/genesis/test_g21_portable_qualification.py) | Independent private inventory, two-session sequence, owner seal, bad effects, single storage command, short-circuit and checkout plan |

Cloud fixtures replace native boundaries. No new measured results. Windows Known Folder, DPAPI, sharing, ACLs, SSD, Job, private interpreter, named client, real turns, recovery and disposal remain unqualified. Independent review, G00 evaluation and explicit owner approval remain open. No speculative reuse of Windows admissions from other hosts.
