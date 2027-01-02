# Product 1 Windows x64 CPU acceptance matrix

## Current decision · HOLD_RC and HOLD_STABLE

See [pre-RC review and operating proposal](PORTABLE-CPU-PRE-RC.md), [previous Windows inventory](PORTABLE-CPU-RC-INVENTORY.json), [storage derivative](PORTABLE-CPU-STORAGE-INVENTORY.json) and [previous external inputs](PORTABLE-CPU-STORAGE-PLAN.json). Historical plans are scoped to their original commits.

| Decision | Evidence now | Still required |
| --- | --- | --- |
| [Repeated lookup](PORTABLE-CPU-LOOKUP-INVENTORY.json) | Cloud build, new lock guard, private fault codes, [staged package and controls](PORTABLE-CPU-RO.md). | HOLD Windows. Confirm repeated lookup, clean shutdown and remaining functional gates on this exact derivative. No release. |
| [Local CPU 53295836693](PORTABLE-CPU-LOCAL-EVIDENCE.json) | Same trial derivative, corrected stream operator. CIM 0 remained UNKNOWN, volume and CPU identity, authentication, unary, release and one report matched. | HOLD at second lookup before streaming dispatch. Quarantined. Both credential paths still present on exit. No restart, cancellation or disposal. |
| [Stream qualification 53293168244](PORTABLE-CPU-STREAM-EVIDENCE.json) | Frozen 901 build, lineage and model verified. One Storage collection, 20/20 markers. Guest UNSPECIFIED. Both credentials never created. | PARK this host path. No new streaming, restart, cancellation, cleanup or disposal evidence. |
| [Temporary trial 53253106837](PORTABLE-CPU-TRIAL-EVIDENCE.json) | Windows startup reported SSD. Authentication, real unary, release and one report verified on a separate derivative. | HOLD stream custody, cleanup, restart, cancellation and disposal. No proof for CIM zero. |
| [Typed CIM](PORTABLE-CPU-CIM-INVENTORY.json) | [Windows 53170181261](PORTABLE-CPU-CIM-EVIDENCE.json) verified the package and model transfer. 20/20 frames in one query. [Plan](PORTABLE-CPU-CIM-PLAN.json). | PARK standard runner. Guest MediaType UNSPECIFIED. HOLD product admission. |
| [System Storage](PORTABLE-CPU-DISCOVERY-INVENTORY.json) | [Windows 53164972928](PORTABLE-CPU-DISCOVERY-EVIDENCE.json) verified delivery and model transfer. One command returned through JSON with 20/20 markers and a unique association. [External pins](PORTABLE-CPU-DISCOVERY-PLAN.json). | HOLD MEDIA_UNRECOGNIZED. No session or inference. |
| Storage derivative | [Windows 30 s build](PORTABLE-CPU-STORAGE-EVIDENCE.json) passed lineage, verified delivery, staging and model supply. 1,813 stable reads with 50 differing ctimes. Single storage command timed out before the first session. | HOLD SSD. Identify the blocking operation before a new execution decision. |
| Previous Windows delivery | [Corrected run](PORTABLE-CPU-CORRECTED-EVIDENCE.json) passed lineage, G16.9R input, 901 payloads, staging ACL and model transfer. 1,813 stable reads, including 42 with distinct ctimes. | HOLD service admission. Verified model bytes alone cannot establish GGUF runtime compatibility. |
| Retention | [Private preservation](PORTABLE-CPU-ARCHIVE.md) checked on 45 synthetic Cloud cases. Exact source and copy, binding and 32-report stop. [Separate source pins](PORTABLE-CPU-ARCHIVE-PLAN.json) outside the 901 payloads. | HOLD actual preservation. Need a protected destination, independent fresh tip, Windows security evidence and explicitly approved generation management. |
| Recovery | Stopped-state triage only. A matching copy still embeds original IDs. No compatible fallback is approved. | HOLD recovery and rollback. Rehearse interrupted transitions and identity rebinding with synthetic data. Require proof of key recovery, controlled revocation, restart, migration and rollback before Stable. |
| Release Candidate | HOLD. Local CPU admitted. Only the unary turn completed. | Successful repeated lookup, streaming and second report, two clean exits including credential removal, restart, native cancellation, release, disposal and final retention on one qualified build. |
| Stable Windows CPU | HOLD. Quota stops admission. No formal independent sign-off. | Frozen build, named client, authorized retention management, revocation and interrupted-state recovery, approved migration and rollback, matched G00 quality and resources, independent evaluation and owner approval. |
| G21 | 0/24 complete pairs. [G00 v1.1](G00-V1.1.md) resolved the prospective N3 input collision only. | Tokenizer, controls, calibration, matched mixed evaluation and independent review. The 10× goal remains separate. |
| Physical qualification | PARK. Genesis 19/22 (86.4%). G01, G15 and G21 remain open. | Independent physical host, weak CPU control and GPU evidence after separate authorization. No owner laptop before Stable. |

## Current qualification decision

SSD remains preferred. The separate [local CPU trial](PORTABLE-CPU-LOCAL-INVENTORY.json) admits a uniquely associated typed CIM zero only with native volume and CPU identity. UNKNOWN stays UNKNOWN. This does not qualify hardware or change the strict SSD build. Stop on unverified custody, preserve state and keep credentials private. No automatic replay.

## Prior strict SSD decision

The [typed reader](../../.github/genesis/g21_cim_delta.py#L9) produced [UNSPECIFIED](https://learn.microsoft.com/en-us/windows-hardware/drivers/storage/msft-physicaldisk) on this VM. The first failing condition was [medium](../../.github/genesis/g21_policy_store.py#L382). Do not rerun this infrastructure, extend the timeout, alter the device metadata or infer SSD from a runner label. The historical string-only result remains unresolved for its own host.

Freeze the 901-file candidate. Further qualification requires an isolated, owner-approved Windows x64 environment with prior evidence of guest SSD reporting for the LocalAppData volume. Keep the model on the same volume and preserve original admission. The [workflow](../../.github/workflows/genesis-portable-cpu.yml#L103) and [custody](../../.github/genesis/g21_rc_custody.py#L43) both require GitHub-hosted execution. A different trust boundary requires a separate owner decision and review before any job. Never spoof host variables or attach a persistent machine to untrusted public workflows.

## Prior system Storage decision

The [derived probe](../../.github/genesis/g21_discovery_delta.py) reached JSON serialization. This rules out a blocked command for this job only. The first failing condition was medium at [require_ssd](../../.github/genesis/g21_policy_store.py#L382). Neither HDD nor SSD nor the numeric provider code can be inferred. Identity checks were short-circuited. The verified refusal is separate from session cleanup.

Park speculative reruns. Seek an isolated, approved environment with prior evidence of guest SSD reporting for the Known Folder volume. Keep the same candidate and require its original runtime checks. Changing model drives, timing or relying on a host specification cannot qualify this placement. No further Windows execution authorized.

## Previous escalation · storage admission

[8 s parent](PORTABLE-CPU-CORRECTED-EVIDENCE.json) and [30 s derivative](PORTABLE-CPU-STORAGE-EVIDENCE.json) independently reported TIMEOUT and UNKNOWN. The timeout covers PowerShell startup, module loading, volume, partition, disk association and serialization. No evidence singles out one command or establishes physical media. Neither credential was created. No service turn or normal cleanup ran. Operator disposal was withheld because both verified exits are required.

Review the [restricted owner environment](../../.github/genesis/g21_rc_session.py#L98), [query](../ann/hardware_discovery.py#L193), [deadline change](../../.github/genesis/g21_storage_delta.py) and [observer](../../.github/genesis/g21_setup_observer.py#L136). Decide whether a bounded, single-pass diagnostic can distinguish these operations without exposing device identities or changing admission. No blind deadline increase or runner retry. No further job authorized.

## Corrected delivery · previous candidate

The first owner reached the [original admission](../../.github/genesis/g21_policy_store.py#L382). The [fixed command](../ann/hardware_discovery.py#L40) hit its 8 s timeout. The command covers multiple PowerShell operations. No specific slow cmdlet, physical medium or reason for the delay is established. This differs from the earlier unrecognized media result on another build. Startup refusal preserved the absent root and created no credentials. Full cleanup and retention remain unobserved, operator disposal withheld.

The timeout is part of a pinned payload. No external reader change can extend it under this manifest. Park unchanged runs. Evaluate a separately approved derivative with a bounded storage-only deadline, no second query and unchanged fail-closed classification. No approval for a new job or release.

## Sprint 3 · Windows delivery decision (historical)

Job 164524508908 verified the input ZIP digest. Only ctime differed at the first descriptor comparison. Job 164525728717 reached checkout and stopped in lineage. The second job never tested the archive correction. The uninstrumented inner predicate is unknown. A separate Cloud reproduction found the same comparison pattern in source pinning. Both external readers now require matching Windows creation time and stable path and descriptor views, with digest, link and identity checks intact. No payload changed. No Windows runtime or release credit. The latest workflow is dormant pending new authority and a fresh marker binding.

### Ghid scurt pentru candidatul CIM după autorizare separată

Pachetul experimental include Python privat 3.12.10 și trei comenzi. Nu este eligibil pentru instalare pe laptop. Înainte de pornire verifică dintr-un checkout de încredere inventarul complet prin `python -I -B -S .github/genesis/g21_cim_delivery.py "<director absolut>"` și compară manifestul cu [inventarul CIM](PORTABLE-CPU-CIM-INVENTORY.json). Oprește-te la orice diferență.

1. Din directorul verificat, `Start_BCE_Genesis_Harness.cmd --rapid "<cale absolută GGUF>"` selectează un model local extern pe același SSD confirmat cu LocalAppData. Pentru agent folosește adresa locală și cheia API din fișierul privat al sesiunii, rol Rapid. Păstrează separat cheia de control.
2. În alt terminal, `Probe_BCE_Genesis_Harness.cmd "<cale session.json>"` verifică serviciul configurat. Admiterea inferenței se face la fiecare cerere.
3. `Stop_BCE_Genesis_Harness.cmd "<cale owner.json>"` solicită oprirea. Așteaptă ieșirea și confirmarea curățării. La refuz, reziduuri, pierdere DPAPI sau 32 de rapoarte, păstrează starea și folosește diagnosticul [read-only](PORTABLE-CPU-PRE-RC.md). Fără ștergere, schimbare ACL, restaurare sau relansare automată.

## Sprint 2 · first Windows attempt

One job consumed the authorization. The pre-RC source and ZIP checks passed. The expression calling parent preparation and RC derivation failed before the new package could be verified. No observation about this runner’s medium or the executable follows. Keep the 901 payloads frozen. A new approved attempt must bind new lineage, report the exact inner site on failure and reach a verified package before model acquisition. Full native criteria still apply. G00 v1.1 measurements and independent evaluation remain outstanding.

## Sprint 1 · Windows handoff (historical)

The [pre-RC contract](PORTABLE-CPU-PRE-RC.md) still specifies the two sessions. Its missing operator is now implemented externally. The 29-source plan and trust entry remain frozen. Operator SHA-256 `3bcd0f14e3222f1b742dfa2afbd2094c6c9b5c046c13d6d92d99ee0950c87d75` is a separate required pin.

* A future authorized standard public Windows x64 job must guard the exact source, workflow and marker lineage, first attempt, named branch, full LF history, read-only token and 30-minute outer timeout. Reserve the path `.github/workflows/genesis-portable-cpu.yml` for that future push only. Provide the original read-only G16.9R ZIP as `RUNNER_TEMP/BCE-Genesis-G16.9R-Windows-x64.zip` using the pinned [inventory](PORTABLE-CPU-RC-INVENTORY.json). This input stays outside the disposable tree.
* In fresh trusted host Python 3.12 with `-I -B -S`, hash the operator bytes against the independent pin **before** compiling those exact bytes in a private namespace with absolute __file__ and __name__ set to "operator_entry". Call `run(head, operator_pin, job_start)` exactly once with the approved push SHA and the original monotonic job start in seconds. No checkout import path. Keep the marker and pin validation outside this code. Supply the trusted start before staging, including elapsed setup. Only the returned sanitized projection may leave the job.
* The operator allows the single fixed Q8_0 HTTPS source under curl time and byte limits with no retry. Disposal requires every pre-disposal check, identical stopped retention and all temporary handles pinned, rehashed and checked for substitutions and foreign streams. It requests normal disposition on those handles only. No recursive walk for deletion, forced removal or permission change. A failure during removal can leave a partial temporary tree. Stop and report UNCONFIRMED. No retry. Require the final independent absence and retained-store checks. Structural MATCH never grants release authority.
* [GitHub runner specifications](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) list 14 GB SSD for standard public Windows x64 VMs. The label provides no documented guarantee for the guest MediaType, disk association or placement of LocalAppData. This fixed Known Folder determines the volume. A different model drive cannot fix its admission. A new eligibility decision requires the original SSD check on the assigned VM. The launcher verifies the GGUF before starting the first owner. A pre-download repeat of the same disk query is excluded. No speculative rerun. The minimal alternative is explicit acceptance of one bounded, conditional first qualification of this new distribution with possible pre-inference refusal after acquisition. If that exposure is unacceptable, keep PARK until the environment changes.

Advanced rotation and recovery remain Stable requirements. No expansion of synthetic recovery work on the RC path.

## Earlier decision and scoped evidence

Decision at `9208f9e18e3259d96b1483917e09d40a6800d35c`. Preparation only. RC is a frozen, reproducible candidate for qualification. Stable needs evidence on the same distribution, independent review and explicit owner approval. No Stable or hardware endorsement today. This matrix supplements the [checkpoint](CHECKPOINT.md), [G00](G00_BASELINE_CONTRACT.md) and [G21](GENESIS-G21-RESUME-CONTRACT.md). Genesis counts scoped decisions separately.

| Scope and gate | Existing evidence and boundary | Required evidence or action |
|---|---|---|
| RC required · delivery | [G16.9R](GENESIS-G16.9R-PORTABLE-HARNESS.md) portable CMD, private Python and CPU archive, 895 entries, model-free smoke. Unsigned experimental prerelease. Alpha 2.4 remains control A. | Freeze an independent RC source, launcher, complete file inventory, digests, runtime provenance, notices and verification outside the bundle. Verify clean extraction, rejection of tamper, start, probe and stop without installation or download. No replacement of either release. |
| RC required · usable session | [897 identity](GENESIS-G21.1R-INSTRUMENTED-SETUP-EVIDENCE.json) verified for qualification. [locations](../../.github/genesis/g21_policy_store.py) binds Actions attempt, run and session. [StreamController](../../.github/genesis/g21_stream_policy.py) accepts one nonpersistent Rapid CPU stream and fixed model. | A separately reviewed portable private root and model selection contract independent of Actions. No invented environment. Bind explicit local GGUF, stable verified handles, protected state, limited retention, repeated turns, unary and stream under one owner. Prove two successive turns and restart, session isolation and bounded growth. Keep historical candidates immutable. |
| CPU required · resources | [52956936541](GENESIS-G21.1R-INSTRUMENTED-SETUP-EVIDENCE.json) refused UNKNOWN at medium. [52952579848](GENESIS-G21.1R-INTEGRATED-EVIDENCE.json) failed combined setup only. | Original SSD, CPU and volume identity, same model volume, safe paths, RAM, commit, disk and owned Job budgets on actual host. HOLD missing evidence. No runner lottery. |
| CPU required · gateway | [52812340241](GENESIS-G21.1R-MATCHED-DETACHED-EVIDENCE.json) real Aider auth, unary, streaming, matched direct and release in earlier scope. | Bind named client and correct output to RC, reuse only identical applicable dependencies. Prove loopback, credential separation, auth refusal, concurrency refusal and no replay. |
| CPU required · storage | [52908702176](GENESIS-G21.1R-EXPLICIT-LOCK-EVIDENCE.json) lock, [52922690422](GENESIS-G21.1R-INDEPENDENT-REPORT-EVIDENCE.json) fixture, [52923853875](GENESIS-G21.1R-REAL-LIFECYCLE-EVIDENCE.json) unary real report, retention and 18/18 within job. | Same build, exclusive TokenUser lock, protected DACL and ACE, identity through lookup, atomic verified report on completion only, no promotion. Reject unknown, substituted or linked entries. Verify retention across restart under authorized policy. |
| CPU required · stream cancellation | [52947513134](GENESIS-G21.1R-NATIVE-CANCEL-EVIDENCE.json) native cancellation and release, unknown effect, cleanup 15/18. 52817774210 ended with lock and report. | [Native order](GENESIS-G21.1R-NATIVE-CANCEL-CONTRACT.md), no success/DONE on cancel, no replay, empty Job and closed handles. On integrated cancellation bind independent lock-only check to private final receipt before shutdown, after exit and after disposal. Completion winning requires verified real report and cancellation HOLD. |
| CPU required · recovery | Startup refusal cleanup verified separately. Full integrated exit and disposal unproved. | Accepted shutdown, exit 0, both credentials absent, normal 18/18, temporary inventory disposed, authorized retained data unchanged. Exercise controlled refusal, interrupted startup, release uncertainty and clean restart. Sanitized bounded receipts only. |
| CPU required · quality and resources | G21 0/24 complete pairs. N3 collision in [proposal](G00-N3-PROPOSAL.md). | Freeze reviewed fixtures, oracle and calibrated strongest controls, complete matched coverage with no safety, quality or resource regression under G00 and blinded independent assessment. Keep 10× a separate evidence claim. |
| Stable required · decision | No RC qualification or independent sign-off. | Independent review of exact digests, dependency deltas, all failures, recovery, supported profiles and limits. Owner authorizes promotion separately. No automatic release. |
| Extended physical · deferred | G01 control and G15 GPU economics HOLD. Hosted CPU evidence cannot prove either. | Only after separate authorization and Stable for owner laptop. Actual physical identity, cold/warm control, real offload, dedicated memory, resource peaks and release per device. No GPU fallback or promise. |
| Optional · parked | Warm economics, other roles/backends, tools, Linux and C17 remain separate. | Reopen only on material evidence and authorization. Disabled or refused when unsupported. |

## Stop and rollback

On identity, admission or auth failure refuse before dispatch. On uncertain dispatch or release quarantine the session, preserve unknown state, do not replay, delete or reuse. Use only the original authenticated owner stop when safe. Acknowledgment alone never authorizes disposal. Reconcile actual Job exit, handle closure, independent credential absence and exact owned temporary inventory first. Withhold disposal on any mismatch. Keep private policy data outside package rollback, never adopt or rewrite old data. Record only sanitized reason codes. Withdraw a failing candidate from consideration. Restore only a separately verified previously approved distribution into a fresh root after explicit authorization and compatibility review. If none exists, remain stopped. No known Stable fallback is assumed.

## Evidence boundary

Reuse 844 historical methods and focused 23/14/17/5/6/8/19/25 plus one pipe regression, NativeFence 10, comparator 9 and identity 7 in their original scopes. Do not sum overlapping checks or combine runs into an integrated verdict. Graph freshness is source custody only. Keep the two failed Windows admissions parked pending a materially different eligible route and new authorization.
