# Windows restricted guardian — source closure / native HOLD

Base 9f64e0b160f29bb6bd4fbd2de3cd1d126d864526. Run 50341765350/job 155295898712/attempt 1, evidence custody 5949615d24e2663953a25bd09c48548f3a098203. The prior 89/89 Ninja steps, six linked PE candidates, five CLI/contract probes, ten-module baseline, nine local controls and earlier Linux/Windows source-qualified evidence are historical, not proof for changed source. No archive from the failed run; no binary reuse possible. Use this plan once only after separate owner authorization.

## Evidence and bounded root-cause analysis

| Question | Actual evidence / finding | Disposition |
|---|---|---|
| Did construction fail? | CMake and 89/89 build actions succeeded; guardian reached child-result refusal after its wait/drain loop. Guardian exit 2 is not evidence that the child exited 2, rather than returning 0 with empty stdout or another nonzero status. | Earlier build PASS, not current native qualification. |
| DLL closure? | Historical unrestricted discovery contains ten DLLs including apphelp.dll. The historical fixture used a different enumeration/path-identity algorithm and a distinct executable path from the restricted child. Token/Job/loader context also differs. No child module snapshot was preserved. | Proven baseline methodology mismatch; actual missing/extra/hash-mismatched module remains UNCONFIRMED. |
| Token or loader? | Parent crossed CreateRestrictedToken/CreateProcessAsUser and assignment checks before child-result refusal. CreateProcessAsUser returns before initialization completes. A later loader/token/access problem is possible; exact child exit and stage were lost. | Fail closed; do not broaden restricting SIDs, DLL closure or permissions. |
| Handle custody? | Historical exact SHA, ACL and handle locks preceded process creation; no independent child stream proved successful admission. Duplicate handles share file position; guardian hashes before launch, rewinds request and hashes after exit. | No speculative pathname reopening, no change to source SHA/size, no file mutation. |
| Job? | Parent set limits and assigned suspended child; fixture checked any Job and restricted token, but no child profile proof. Error path previously ignored termination confirmation. | Add child immediate Job readback, parent non-destructive share access refusal, confirmed termination/accounting; no relaxed limits. |
| Probe integrity? | Historical expected exit+message could confuse pre-spawn deadline with actual child timeout; guardian positive only required nonempty stdout; watchdog timeout only exit code. First failure masked independent controls. | Require exact child sentinel/stages/bytes/Job metrics and actual timeout/flood entry; attempt independent cases once, explicit NOT_RUN_DEPENDENCY. |

Microsoft API references (reviewed 2026-12-18; documentation, not runner observations):
- https://learn.microsoft.com/en-us/windows/win32/api/securitybaseapi/nf-securitybaseapi-createrestrictedtoken — two access checks for restricted SIDs; no permission broadening.
- https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-createprocessasuserw — returns before DLL initialization, child exit status needed.
- https://learn.microsoft.com/en-us/windows/win32/api/psapi/nf-psapi-enumprocessmodules — snapshot may be inconsistent during module load/unload; cannot establish transient loader closure.
- https://learn.microsoft.com/en-us/windows/win32/api/handleapi/nf-handleapi-duplicatehandle — duplicates share file position.
- https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-queryinformationjobobject — NULL queries immediate nested Job.
- https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_extended_limit_information — memory commit limits and accounting.
- https://learn.microsoft.com/en-us/windows/win32/fileio/creating-and-opening-files — incompatible share/access opens fail.

## Material source changes

1. Shared strict module scanner for baseline and restricted checks; same staged positive executable/fixture path, same token and Job membership queries, no equals-by-count-only or automatic manifest widening/narrowing. Exact canonical System32 path, digest, no duplicate, complete exit equality remain mandatory. Phase-tagged safe module names/hashes, unexpected/missing entries and Win32 open errors only in public synthetic trace. Unrestricted baseline is not an authoritative reviewed runtime closure.
2. Fixture now records actual job membership, restricted token and immediate Job profile; exact newline/EOF parsing and stages, memory allocation denial. Parent synthetic-only proves actual write/delete share-access denial using OPEN_EXISTING without writing/deleting. Parent requires zero active processes, exactly one total process and memory peaks within caps. Failure handling requires observed job tree termination; failed assignment must confirm termination of unassigned suspended child. Timeout proof includes reached child stage and confirmed cleanup. Cleanup confirmation may spend bounded time after kill; not extended child execution.
3. Qualification ledger runs independent pre-spawn negatives and watchdog even after guardian failure. Dependent timeout/overflow probes require a proven positive route; watchdog timeout depends on watchdog positive. Public synthetic child streams saved even on failure. Candidate packaging requires all 12 new-plan control records PASS, same frozen native/toolset hashes before/after, exact PE/import/hash, current source build and five quick CLI contract checks. Historical archive/receipt remains immutable. No original/private source, inference, reconversion or hidden inputs.

## Next qualification (NOT AUTHORIZED, NOT RUN)

One new public standard windows-2022 x64 GitHub Actions job, max 30 minutes, expected $0 standard public compute only if repository and runner still eligible; no Actions artifacts/cache, paid runner, retries or second job. Reuse historical pinned upstream commit/tree/5246 blobs, CMake flags and prior evidence; one source acquisition, shared build of all six targets because shared native header changed and previous failed run has no candidate binaries. No new workflow or trigger in this source-only checkpoint. After approval, use a unique exact-path push-only workflow guarded by exact approved HEAD/parent, public repo, attempt=1, hard timeout, no rerun, always preserve public logs (including progress JSON and synthetic child streams) into a new non-overwriting Git evidence directory. Keep source acquisition bounded, reserve time for evidence custody. Output only model-free candidate archive if current qualification passes, no Stable or operational independent admission.

Dependency group | Controls | Required evidence
---|---|---
Build and immutable identity | CMake, 6 x PE/direct imports/SHA and 5 CLI/contract smoke probes | build logs, frozen source/toolset digests
Baseline | module-baseline | exact staged path bytes, strict module rows, diagnostic context
Guardian positive | fixture-positive | exact child sentinel, context, Job profile, share-lock proof, memory denial, exact module closure, stream sizes and peaks
Independent pre-spawn negatives | fixture-wrong-source, fixture-sidecar, fixture-acl, fixture-dll-pin, fixture-manifest-tamper | specific refusal; only if baseline available, independent of positive
Dependent native limits | fixture-timeout, fixture-stdout, fixture-stderr | positive prerequisite, reached stage, exact refusal, confirmed termination
Independent watchdog | watchdog-positive, watchdog-timeout | exact sentinel, timeout entered and confirmed job terminated; timeout requires positive

If any case fails, preserve reason and stage, no candidate archive, HOLD_REFERENCE; do not retry or silently admit a learned module set. If actual restricted snapshot differs, determine whether difference is legitimate on reviewed host, and require separate authorization/review for any manifest change. Do not waive strict completeness. Exact root cause of original run remains unknown until new native evidence. Even successful model-free native qualification never substitutes for independent O2 appointment/rights/offline host/criteria/freeze, O3 separately authorized paired real campaign, independent recursive loader trust and R2. G01 GO, G02 PASS, A3 PASS_LOCAL_STRUCTURAL, O1 complete; 14/60 and 14/33 formal progression unchanged. No CI or costs in this batch.

Local tests: guardian-root-controls.txt (9 methods, parser/ledger/evidence and static source checks); no Windows SDK/native execution available. Existing 9 controls and historical 15 reused without replay. AEGIS Unified GUIDED, DRP/ARD bounded source + Microsoft API review, ARA evidence reuse, AI-Psychiatry permission/completion, focused HARD RED TEAM, Product First/Anti-Loop. No independent review simulated.
