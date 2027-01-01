# Portable CPU · RC qualification preparation

**Historical launcher.** Use the [pre-RC review](PORTABLE-CPU-PRE-RC.md) and [new source plan](PORTABLE-CPU-REVIEW-PLAN.json) for the current external contract. The 901 manifest remains identical.

Cloud scope from `202cbb8dd87b386708a69eace6452a30020f53b6`. Implementation through `f605b6534818807ff6124936dd12a41849ad6f3f`. No Windows authorization, distribution upload or promotion. See the [acceptance matrix](STABLE-WINDOWS-CPU.md).

## Which build

| Input | Bound identity |
| --- | --- |
| [Historical 901](PORTABLE-CPU-INVENTORY.json) | Payload source `20b8f4e5164a3791da614c9b0a9318e1d4087320`, manifest `54f647a6cb33c8818b0dd34a41f76f3616dfdac639c99cd80840de3a4f96dbaa` |
| [RC preparation 901](PORTABLE-CPU-RC-INVENTORY.json) | Derivation and model guard at `d24d51cb733d600d963902844037b94882ad5374`, manifest `d906c95e101053057e434f90205adad44d617145b86c69970954553af4fc4743` |
| [Launcher plan](PORTABLE-CPU-RC-PLAN.json) | 27 source files. Plan SHA-256 `3b551ee2d8874c9f118930204d64649d2eb8ad3066863a14ea7dc831c72ce723`. Supply the separately reviewed branch HEAD as the parent pin. No marker or YAML. |

The old portable_harness.py exposed an independent startup path with configurable state parent. The two gateway libraries had standalone main functions using settings and a workspace outside the Portable CPU controller. The underlying GGUF reader checked a positive link count. It allowed multiple names for one object. These are source findings. No Windows behavior or exploitation was inferred.

The [derivative](../../.github/genesis/g21_rc_derivation.py) checks the complete original candidate in memory, omits portable_harness.py, removes both gateway command entrypoints, updates the embedded cold gateway hash and retains the other library statements. Its private entry and controller check local model names, held and current single-link identities at selection, the fence and the pre-process gate. README identifies the new scope. One omitted file, one added model guard, five replacements and 895 identical files relative to the parent. Python libraries and the interpreter remain executable by a local user. This does not isolate a malicious process running under the same account.

Use a separately trusted checkout with the exact source objects, LF bytes, Git and isolated Python 3.12. The following commands only build or verify local files. Supply absolute paths, an existing independently pinned base archive and a private empty parent with an absent destination.

```text
python -I -B -S .github/genesis/g21_rc_delivery.py <new-directory> --base-zip <existing-G16.9R-zip>
python -I -B -S .github/genesis/g21_rc_delivery.py <candidate-directory>
python -I -B -S .github/genesis/g21_rc_plan.py
```

[External verification](../../.github/genesis/g21_rc_delivery.py) checks the pinned manifest before parsing and the whole directory and file inventory before import. The source plan covers the external Python closure and explicit derivation inputs. The payload manifest covers the private runtime and libraries. A trusted caller must independently verify the launcher and pins before importing the launcher. Git checkout provenance and stable, access-controlled parents remain necessary. File identity at the checks cannot attest all changes between a check and a later use.

## Future qualification protocol

The [parent library](../../.github/genesis/g21_rc_launcher.py) has no parent CLI. The private child entry requires anonymous pipe input. No job in this stage. A separately approved caller must use an eligible Windows x64 host, exact HTTPS origin and named branch, supplied review SHA, plan digest, isolated trusted Python and a private, preverified job-owned GGUF. No speculative retry after 52952579848 or 52956936541. A previous host never admits the next one.

1. Reconcile all 28 Git blobs before each owner and disposal review. Verify source ancestry and package externally before loading package code. Check the original engine, temporary model length, file identity, model SHA and actual admitted map. Require an absent per-user root before session one. Reject any prior registration in a fresh trial.
2. [Owner](../../.github/genesis/g21_rc_owner.py) invokes the derived service main. The setup trace binds the actual Scope.open and original SSD check. It shares the owner thread with the original cleanup trace. Native cancellation tracing is reserved for session two. Require a second owner.guard open to fail with sharing violation, a verified inventory and matching private seal. An early admission refusal can only show a pre-session refusal with no entry into service.run, no credential creation, no worker, exit 2 and preserved state. Never award full cleanup here.
3. [Protocol](../../.github/genesis/g21_rc_protocol.py) accepts at most eight frames per owner, up to 8192 bytes each, with fresh nonce and exact sequence. Reject duplicates, length overflow, wrong type, origin or task, unexpected suffixes, missing EOF and contradictory wire results. The owner never forwards an arbitrary stdout line. Ready metadata, paths, request IDs, private seals, content digests and raw receipts stay private. Output only the bounded projection. Anonymous pipes provide local transport, not remote attestation.
4. [Coordinator](../../.github/genesis/g21_rc_session.py) verifies both distinct credentials, origin and auth refusals, Rapid-only profile and independent inventory. Use context 512, two threads, 64 output tokens, temperature 0, seed 1 and the 800 MiB Job limit. Only the exact previously scoped SmolLM2 Q8_0 is eligible for this trial. One unary and one stream, independently linked to actual response, usage, task, release and new report. Never advance on HTTP closure alone. Require a stopped worker, closed custody, controlled shutdown, exit 0, all 18 cleanup operations and independent absence.
5. Require the previous registration, lock and both reports unchanged before owner two, with distinct session and credentials. Use the existing [native order contract](GENESIS-G21.1R-NATIVE-CANCEL-CONTRACT.md). Send at most one authenticated cancel after nonterminal native content. Require HTTP 202, HOLD_CANCELLED without success or DONE, HOLD_PILOT, null real_dispatches, HOLD_UNKNOWN_EFFECT, owned exit, empty Job and closed handles. Retain the same two reports and lock. A valid completion winning the race needs its third report and keeps cancellation on HOLD.
6. Stop new work on the first failure. Attempt authenticated shutdown when bound owner credentials are available. An invalid channel, absent control, timeout or uncertain release withholds disposal. No automatic kill, retry or file removal. The optional one-use final checker requires explicit prior authorization and independent proof from a trusted external custodian, actual absence of both temporary objects and unchanged retained state. It contains no deletion procedure. A user-selected model is never a disposable qualification object. The caller must enforce the 30-minute outer job limit and separate authorization. Structural MATCH values always leave qualification HOLD pending review of real evidence.

## Stopped-owner recovery

[Read-only recovery](../../.github/genesis/g21_rc_recovery.py) runs after external verification with the trusted package imports. It takes an exclusive read handle on the guard while inspecting stopped state. It does not initialize, migrate, rekey, repair or delete anything.

| Condition | Disposition |
| --- | --- |
| Missing root | ROOT_ABSENT. Fresh creation remains subject to normal admission. Absence alone cannot establish that credentials were never created. |
| Verified closed inventory | REVALIDATE_ON_RESTART. Check identity, registration and SSD again under the new owner. |
| Owner or guard conflict | HOLD_OWNER_OR_GUARD. Do not infer liveness from a filename. |
| Stale session | Check both credential names independently without reading secrets. Refuse abandoned or ambiguous state, even if both names are absent. |
| Unexpected stage, part, entry or link | Preserve it. Refuse interrupted publication or inventory contamination. No adoption. |
| User protection or registration failure | HOLD_USER_PROTECTION or HOLD_STORE_CONTINUITY. No automatic replacement. DPAPI alone cannot prevent full-state rollback. |
| 32 reports | HOLD_REPORT_QUOTA before dispatch. Preserve all reports, maximum 256 KiB each. |
| Incompatible version | HOLD_MIGRATION_REQUIRED. Unreviewed targets stay on HOLD. |
| Potential rollback | Review the target's independent pin, schema and full inventory against the private continuity seal. Matching allows review only. No older distribution has been approved as a rollback target. |

**Owner decisions reserved**. Approve an explicit retention operation and exact eligible data before any export or removal at quota. Define how owner revocation is established, how recovery is authorized after DPAPI loss and which state must be preserved. Separately approve migrations, the exact fallback distribution and a rollback procedure with independently recoverable state. No decision is needed for routine refusal and evidence preservation.

## Cloud evidence and unresolved Windows checks

49 new tests in a combined run. Four [derivation](../../.github/genesis/test_g21_rc_derivation.py), four [distribution](../../.github/genesis/test_g21_rc_delivery.py), eight [recovery](../../.github/genesis/test_g21_rc_recovery.py), 21 [protocol](../../.github/genesis/test_g21_rc_protocol.py) and 12 [launcher](../../.github/genesis/test_g21_rc_launcher.py). The verified original ZIP was available locally. Independent builds matched. Isolated Cloud Python imported the derived modules after verification and resolved the pinned sources. Native boundaries, process transport, credentials, HTTP and model outcomes in the tests are fixtures. No historical count increments.

The code uses LocalAppData Known Folder, user DPAPI with UI forbidden, explicit TokenUser and protected ACL, no-delete directory pins, a share-zero owner handle, share-read/write lock and a same-directory no-replace handle rename. Actual Windows descriptor access and concurrent metadata reads under sharing restrictions, 128-bit file identity, lock byte, second owner exclusion, publication durability, DPAPI restart and private Python execution are still unproved. No qualification is inherited from other candidates. No actual Windows disposal, SSD admission, client qualification, release or across-job persistence claim.
