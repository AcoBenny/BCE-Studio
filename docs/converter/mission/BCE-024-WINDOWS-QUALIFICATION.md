# Windows Qualification Factory — owner-authorized run 1

Base b4c4673052013b807086b45609d57cf163faac88; development/bce-llm-converter only.
Public repository visibility verified before activation. Official standard runner
pricing: https://docs.github.com/en/actions/concepts/billing-and-usage (free
standard compute for public repositories), https://docs.github.com/en/billing/reference/actions-runner-pricing
(private 2-core Windows fallback $0.010/min). One Windows-2022 job, 35 minute cap,
first attempt only, exact parent and path; no retry or independent parallel jobs.
Conservative compute reservation $0.35 of $2.00; actual compute expected $0 on
public standard runner; small synthetic evidence retained one day, no cache
or binary artifact. Account-level storage/billing balance not observed.

| Batch | Execution / acceptance |
|---|---|
| WQ01 | Compose exact portable, fresh pinned private bootstrap, parent runtime verification without downloads or diagnostic replay. |
| WQ02 | Existing 29 synthetic diagnostic checks + 21 regressions on native Windows; GGUF/C17, hybrid, cooperative stop, actual phase evidence. |
| WQ03 | Native shell handle collision and COM readback, lifecycle, interrupted recovery and installer UI fixture methods, even after diagnostic failure. |
| WQ04 | Existing C25 assembly recipe and B03 reviewed distribution reused. HOLD until pinned build-dependency closure, reviewed payload inventory/provenance and independent R2/O2/O3 requirements are available. No legacy wrapper presented as final Arena installer. |
| WQ05 | Source portable E2E via WQ02; packaged EXE and independent release qualification NOT_RUN until WQ04. |

No real models, GPU inference, paid runners, merge, Stable or releases. No laptop
retest requested until native CI results reviewed. Physical GPU/VRAM, SSD
performance, SmartScreen, Defender and interactive desktop UX remain NOT_RUN.
Workflow is a one-shot qualification, not a recurrent CI pipeline; original
workflows and inert B03 release template are unchanged. Any new attempt needs
material evidence or an independent next stage and remaining budget.

## Run receipt
Source bccc4377b630c38a6a329925f5aad36ce64f1639; public GitHub run
50989610492, job 157416771184, checkout PASS, qualification in progress at
initial receipt. No second run authorized by this receipt.
Graphify G01/G02 refreshed for exact source, 725 files (3 parsed, 722 reused),
5554/5650 Python AST matches, 502 cross-layer links; FRESH.

## Run 1 actual result — FAIL
Run 50989610492, job 157416771184; checkout and preview composition PASS,
bootstrap HOLD before dependency download (Windows PowerShell inherited
module path; Get-FileHash unavailable), diagnostic export PASS (artifact
17517368539, 1205 bytes, SHA-256 68314ef2486231b75f31c2b25bca13d948263d6740fc2eab9193b0a56081aac0).
Native handle rename/collision/deletion PASS; COM shortcut failed system
PowerShell file single-link check. Lifecycle 10/19 PASS, 9 same marker read
PermissionError during Windows byte-range lease. GGUF/C17 NOT_RUN. Runner
system Python 3.12.10 used for independent C25 tests, not private runtime.

Material correction before second run: reset Windows PowerShell module path,
stream SHA-256 using .NET; exact native system directory and regular non-reparse
PowerShell permits OS component-store hardlinks only, not package files;
reuse same leased owner handle for marker checks while preserving original
byte-zero locking protocol and validate identity via stat. Three affected Linux
methods PASS; native reread NOT_RUN pending second one-shot. Second attempt
uses exact parent 38965ae065b1a3fafd1637f54f39e4c96d4726ce, 35-minute cap,
only 10 failed C25 methods, full previously blocked diagnostic; aggregate
70 minutes maximum and $0.70 conservative taxable compute reservation, public
standard compute expected $0. No automatic retry.

Correction source 1fd376a92f169da83bb0703ac88478168123b5b5, GitHub run
50990253041, job 157418873717, checkout PASS at time of receipt. G01/G02
FRESH for corrected source, 726 files (5 parsed, 721 reused), 5554/5650
AST matches, 503 cross-layer links.

## Run 2 result and WQ02/WQ04 delta
50990253041/job 157418873717, source 1fd376a92f169da83bb0703ac88478168123b5b5:
verified private bootstrap and offline parent reuse PASS, WQ01 PASS;
COM shortcut + nine failed lifecycle methods now 10/10 PASS on the private
Python, WQ03 PASS with earlier valid methods retained. WQ02/WQ05 FAIL:
21 Arena regression methods 20 PASS, C17 Start Center readiness failure;
six diagnostic controls PASS, GGUF readiness timed out. Artifact 17517902915,
SHA-256 4a909bca54b43a372e6d5438bd0e89dae58b27b550e728bc7458a8aa10b22d66
download and ZIP readback verified. Main thread in NumPy multiarray import,
watcher blocked in ReadFile; after parent closes pipe all phases through ready
appear. Causation not independently proven. Replace converter Windows supervision
with inherited manual-reset event and SYNCHRONIZE-only actual parent handle;
child stdin DEVNULL; wait on both kernel handles, no pending pipe read. Stop
before readiness refuses publication. Existing symbolic and Unix pipe unchanged.
New Windows parent-death control added; C17 affected test and full synthetic
29-chain only, 20 previous regressions and C25 not replayed. Fresh ephemeral
runner necessarily acquires private runtime once; no redundant reuse test.
WQ04 independent source UI startup probe on a fresh isolated temporary root,
no install or workspace creation. Existing EXE reviewed recipe remains HOLD
for reviewed toolchain closure, installed converter scope and independent
admission; no EXE claim. Local Start Center 5/5 PASS before adding native-only
parent-death method. Third one-shot 30 minute cap, cumulative all three maximum
100 minutes (conservative $1.00 / $2, standard public compute expected free).

Third correction source 8eae3fd5e00fd9984bab2690d62a9daaa4aea539,
run 50991823881/job 157423953592, checkout PASS, qualification in progress at
receipt. G01/G02 FRESH: 728 files, 11 parsed, 717 reused, 5563/5659 AST
matches, 504 cross-layer links.

## Run 3 result and destination delta
50991823881/job 157423953592: SHA-256 verified artifact 17519376404
(7fa3d53a0360e8f30c0b7257d9e97d6af8b66a31b662dc7eb8be3e51864e4be2).
GGUF actual ready in 0.6293 s, C17 failed regression + parent-death control
2/2 PASS; installer real Tk UI probe 0.5 s PASS (WQ04 source UI).
11/11 reached synthetic controls PASS, remaining blocked by convert HTTP
400 with reason DESTINATION_BUSY, admitted disk/RAM and zero custody bytes.
C14 checks destination existence/alias, extension and canonical directory
before ledger; target absent after rights refusal and distinct from source.
Noncanonical ordinary Windows path spelling is a plausible remaining cause,
not confirmed exact exception. Canonicalize only after no-reparse ancestor
verification and same parent identity check; validate protected trees by
canonical name. C14 remains unchanged. Export only fixed failure-hint codes
for precise verification if still refused. Four affected Linux GGUF tests
PASS. Run 4 only continued source E2E; runtime acquisition mandatory on
fresh runner, no C25, C17 regression or UI replay. 25 minute cap; total
125 minutes maximum conservative compute reservation $1.25 of $2.00,
public standard runner compute expected $0. EXE remains HOLD.

Destination correction source 3ca21ead0014eb540714978eaede34374e5ef4cb;
run 50992489919/job 157426097540, checkout PASS. G01/G02 FRESH, 729 files,
5 parsed, 724 reused, 5563/5659 AST matches, 505 cross-layer links.

## Run 4 verified SUCCESS — Windows source qualification
Run 50992489919/job 157426097540 succeeded on Windows-2022 x64, source
3ca21ead0014eb540714978eaede34374e5ef4cb. Artifact 17519561960 SHA-256
473fc7aa76b24a3cf6a65acdc666782aa137d274c5b21e87e1f2de9909547075 verified
against downloaded bytes and both ZIP CRCs. Exact preview SHA-256
a3d066a819735190bc97c5e177fe76cfb3c00dc0653976013bf78f3d113e1613.
CPython 3.12.16/NumPy 2.5.5, 29/29 actual synthetic checks PASS, Tk mapping
PASS, 12.30665 s diagnostic wall, 82.656 s fresh bootstrap+diagnostic.
Synthetic GGUF 62880 bytes -> verified Brain 66547 bytes, exact pinned digest,
C17 generated without separate GGUF; Hybrid exact reuse and persistence
across restart PASS; workspace roots and owner file preserved. Readiness
seconds: symbolic .7031, GGUF .9543, C17 1.1016, Hybrid 1.0848/1.0861,
symbolic restart .5385. No real-trained model, GPU, physical desktop or
performance qualification. Independent historical 20 regression passes
plus the failed C17 test fixed and passed and new parent-death control PASS
at their original source scopes. WQ01 and WQ03 prior native evidence retained;
WQ02 and WQ05 source E2E PASS. WQ04 real installer UI probe PASS (run 3),
EXE build/installed converter HOLD. Canonicalization enabled conversion,
but previous exact exception not captured, so root cause remains inferred.

Next product work: separately admit converter source layout to the installed
Arena candidate using externally trusted manifest/scope; current
assembly.attach_arena_application attaches symbolic layout only, while
launch.run_converter and start_center.command_for refuse packaged converter
scope. Reuse C25B, not the legacy Studio EXE as installed Arena. Then compose
reviewed/pinned runtime, wrapper/toolchain/notice inventory and perform
experimental EXE build + isolated installed E2E, with remaining budget.
Independent B03/R2/O2/O3 and HOLD_REFERENCE remain binding for release.
No merge/Stable/real models. Four one-shot compute limits 35+35+30+25=125
minutes, conservative taxable reservation $1.25, $0.75 remaining against
$2; public standard compute expected $0, actual invoice/storage not observed.

## WQ04 installed converter delta — experimental only
Parent 477381ad436c864da9edbea665f3714ff7c6b1e7, exact owner branch and
existing WQ evidence reused. Graph First/Impact First verified. The C25B
assembly opt-in adds exact converter pin inventory, Start Center,
native supervision and browser assets with explicit
BCE-ARENA-INSTALLED-CONVERTER-1:EXPERIMENTAL_HOLD_REFERENCE scope.
Legacy symbolic layout and reviewed frozen Studio/B03 policies unchanged.
The installer dispatcher and owned shortcut now open the Center under
the existing lifecycle/CLI leases with a fixed separate workspace; ordinary
symbolic start remains available. No implicit profile migration, model
distribution, release or fallback. New runtime-acquire-only bootstrap uses
the previously qualified pins without source diagnostic replay.
The installed candidate manifest covers every copied runtime receipt byte
and converter file; original upstream notices and actual runtime provenance
recorded. This is an internal qualification manifest, not independently
approved redistribution inventory. Historical PyInstaller 6.16.0 and
NumPy 2.2.6 reviewed recipe cannot be silently replaced by the Alpha
NumPy 2.5.5 runtime. The historical toolchain versions are known but the
hash-pinned complete reviewed build closure and independent distribution
admission are absent; EXE remains HOLD, not a legacy EXE substitute.
Local new scope/manifest checks 2/2 PASS; historical installed-scope refusal
delta PASS; exact installed source layout staged via real C25B and 29/29
synthetic HTTP checks passed locally using host Python, followed by owned
payload uninstall and unchanged workspace owner file. Native runtime,
COM shortcut and installed Tk readiness require runner proof.
One new Windows-2022 standard public job, 35 minute cap, first attempt and
exact parent guard, one-day evidence only, no binary or model upload.
Public visibility reverified, prior pricing/reservations reused: total
160 minutes conservative $1.60 cap against $2, $0.40 remaining after
activation. Actual billing/storage not observed. WQ04 EXE and independent
review remain HOLD; physical NOT_RUN. No merge/Stable.

Run 5 (51002758708/job 157459577133) failed at runtime inventory path
admission. Artifact 17522578842 downloaded, SHA-256
b71b327230dc0698f002c84644a7d150b3b689f3d083602b0dc6870525bbebc9 and
ZIP CRC verified. Exact runtime acquisition verified in 51.891s and
converter layout PASS; unsafe Windows path refused before manifest
creation. The exact upstream filename was not reported. Native installed
lifecycle/E2E NOT_RUN. Graphify 733 files, 13 parsed/720 reused,
5580/5676 AST matches, 506 cross-layer edges. No EXE build.

Run 6 material correction: runtime subtree admits ordinary safe ASCII
filename punctuation (e.g. Tcl timezone GMT+1, script (dev).tmpl). The
first runner's exact offending filename remains UNKNOWN, so this is a
targeted compatibility correction rather than a demonstrated exact name.
Generic paths remain strict. Windows device/ADS/traversal/trailing
dot/space, model suffix, links, ownership, manifest SHA and case collision
controls remain. All denied receipt filenames now exported before copying.
Focused manifest path tests PASS, including refusal witnesses.
One final 30 minute standard public runner cap, total 190 minutes and
conservative $1.90 / $2 reserved, $0.10 remaining. No source E2E replay;
previous runtime acquisition is required only on the fresh runner.

Run 6 source bf8bcc966e4afb3fda119155d762154b44d9175b, run
51003599580/job 157462329822, exact native checkout PASS. At this
receipt qualification is in progress. G01/G02 refreshed: 734 files,
4 parsed/730 reused, 5581/5677 matched AST, 507 cross-layer edges.
No further runner initiated.

Run 6 result: FAIL after installation. Downloaded artifact 17524391046
SHA-256 2b7770cc45161573e7738e3f41f6557505024f1901f4427f515e71ecc0f28eec
and ZIP CRC verified. Actual runtime inventory 4368 files, zero denied;
C25B manifest 4440 files, SHA256
9d368075be1a79563d4523f29aaf4e72998adfaa684b5894a10dfb0d7fc49f53.
Runtime provenance/receipt SHA
4bd5f3977fdd8d93d6729d2acbac36d90047ee2a8b834c9fbca1e2b634ee2419.
Native setup + symbolic readiness + owned COM shortcut PASS (25.796s).
Subsequent independent manifest verification FAIL unexpected directory;
mapped Center, installed 29 E2E and uninstall NOT_RUN. The manifest confirms
exactly fourteen Tcl timezone files with GMT+ names; narrowed path policy to
that exact set, retaining all prior generic filename refusals. The observed
post-shortcut mutation is consistent with the C25 COM helper's
LOCALAPPDATA=target.parent.parent (Arena payload) and PowerShell cache;
the exact added directory is not observed. Isolate COM process cwd,
LOCALAPPDATA, APPDATA, TEMP/TMP and module analysis cache to fresh scratch;
reverify installed manifest within the shortcut lease, expose relative
unexpected directory on refusal. No unknown directory removed or admitted.
Local scope/manifest and scratch write witness 4/4 PASS; native correction
NOT_RUN. No further runner: conservative reserve $1.90, $0.10 remaining,
actual billing not observed. Independent review, EXE, installed E2E remain
HOLD/NOT_RUN. Final Graphify refresh required after source commit.

Final source correction 9b5b78ef1d898b8de0f34baac251bcce1bdb5f7c.
Actual downloaded 4440-file native manifest parses unchanged under the
narrow exact Tcl filename policy, digest 9d368075be1a79563d4523f29aaf4e72998adfaa684b5894a10dfb0d7fc49f53.
G01/G02 refreshed 734 files, 4 parsed/730 reused, 5584/5680 AST matches,
507 cross-layer edges. No new runner or EXE. Next: use the COM isolation
correction with explicit budget admission and exact installed E2E,
then reviewed pinned wrapper toolchain/notice closure and authorized
experimental EXE qualification. No repeated source diagnostic.


## Run 7 — installed Windows qualification PASS (2026-12-22)
Owner authorization: Free First, Paid Fallback, cumulative actual paid cap USD 5;
public standard runner compute free per https://docs.github.com/en/actions/concepts/billing-and-usage.
Historical USD 1.90 was a conservative hypothetical reservation, not confirmed charges.
No paid runner used; account invoice/storage balance not observed. One-day small artifacts.
Run 51038319028/job 157579744897, exact source 109ffc987b6aa5b4461729b2061cf9e410251c54,
parent 2ba90a028198a2b174308ff940658e9aa8c396f2. Windows-2022 standard, first attempt,
25-minute cap. Workflow and source guard verified, only new workflow added; existing driver
unchanged, its parent pin explicitly rebound to authorized parent for this one-shot.
SUCCESS; artifact 17538572492, 228718 bytes, downloaded archive SHA256
33f2750eccc17690f9f388b1f2b50c13c3e805eb26d1dd87acbf16e16bc049ed and ZIP CRC verified.
WQ04 INSTALLED_CONVERTER_PASS_EXE_HOLD, WQ05 INSTALLED_E2E_PASS, 29/29 installed
synthetic controls PASS, all nine actual phase steps PASS, workspace_preserved=true.
Private runtime 63.312s; layout .078s; inventory 7.203s; manifest 7.953s;
setup and owned shortcut 53.516s; verification 3.969s; mapped Center 8.688s;
installed converter E2E 19.953s; uninstall 11.750s. 4440-file manifest SHA256
0891b61b35e0d1a833ac1e49781b499283f86076be151c9732c1411f56b40235.
C17 generated without separate synthetic GGUF, Hybrid verified reuse and persistence,
immutable payload verified after COM, owned shortcut removed and owner workspace unchanged.
No historical source diagnostic replay, real model, physical GPU or independent review.

## Graphify automation and EXE preparation
Commit 44f7d576145d396746fc0be27db899785fe967bf introduces branch-only public
Ubuntu standard push workflow, G01/G02 exact pinned local code-only checks,
non-force graph-only commit after checking remote head, no docs-only trigger,
no retry/PR input. Run 51038530886/job 157580460815 SUCCESS, readback
857e31272d2d9230a924977c4c6b13b66adf8bb9: G02 736 files, 2 parsed/734 reused,
5584/5680 AST matches, 508 cross-layer links. G01 unchanged and check passed,
no semantic tokens. No new graph refresh needed for docs-only updates.
Commit 9a97037e5c8f7cce2f2845f5dc00db209cd6174c records seven PyPI-published
wheel hashes for experimental wrapper build toolchain (candidate pins only).
Dependency download/closure validation, build, EXE, notices review, distribution
and physical qualification remain NOT_RUN/HOLD. Existing legacy C25/B03 reviewed
recipe not relaxed; distinguish experimental Arena wrapper from legacy Studio.


## Experimental Arena EXE wrapper — build and native probe evidence (2026-12-22)
Distinct Arena-only entry 388b70af20ca79122c82ae9cd3df07c367a835a0, explicit
externally supplied manifest digest, fixed separate known-folder roots, no
legacy CLI dispatch. Source a6c6aa0200637cc68aa3c8bba6a5dac8eb0e3b81, run
51039503691/job 157583771235, Windows-2022 standard public, first attempt,
25-minute cap. Actual overall workflow FAILURE exit 1 despite end-of-script
report WRAPPER_EXE_INTERNAL_PASS_PAYLOAD_RELEASE_HOLD with all 9 steps PASS.
Observed negative case argparse refused install-candidate as intended; report
saved legacy_refusal PASS, but outer PowerShell exit remained nonzero after the
expected native failure (precise shell cause not independently demonstrated).
Preserve workflow failure; do not replay solely to turn it green. Future
package run must explicitly exit zero only after asserted negative exit and
successful report write. All seven exact wheel hashes downloaded, offline
installed, pip check PASS; CPython 3.12.10 / PyInstaller 6.16.0.
Freeze 11.921s, observed PE x64 PASS, actual mapped Arena GUI PASS 2.147s,
help PASS, legacy command refused. EXE 12106300 bytes, runner-reported SHA256
c43aecc8d38f574f8abcc02bb69e9fe8e9ac3f86e5a1499dd81e30faa3f43c4c.
Binary intentionally not uploaded pending distribution review; binary custody
NOT_RUN, still not deliverable. Warning api-ms-win-core-path-l1-1-0.dll not
resolved by analysis; observed startup passed, clean physical Windows
compatibility not proven. Evidence artifact 17538079559, 1626 bytes,
downloaded SHA256 95650fb362447fa141cc29c553d2adc555f36d6eebf4e4f86bf7a9032af81611,
ZIP CRC verified; report and actual logs reconciled. WQ04 installed core and
WQ05 remain PASS unchanged. Next distinct product task: assemble offline
Arena runtime+wrapper+manifest and One-Click setup, collect exact third-party
notices/provenance and separate review; qualify frozen wrapper actual setup,
launch, verify and uninstall in clean Windows. No full diagnostic replay;
new packaging bytes need scoped checks. No paid runner, model download,
release, Stable or merge. Account billing not observed.
Graphify next source update: run 51039503568/job 157583819757 SUCCESS, earlier
run 51039333800 cancelled by newer push as intended; readback
39bcdc235bd448b30370b4828c6ab12b636ea734, 738 files, 2 parsed/736 reused,
5585/5681 Python AST matches, 508 cross-links. Graph-only publication
did not recurse. Independent HOLD_REFERENCE/O2/O3/R2 and physical remain.

## One-Click offline Arena package (2026-12-22)
Owner base 5041a772b2e872a6f575e6723643d6ce2aa22080, Free First / Paid Fallback
actual cumulative paid cap USD 5, no Stable/merge/models/WSL/Hyper-V. Reuse 29/29
installed E2E and historical wrapper 9/9 internal phase results; independent
O2/O3/R2, HOLD_REFERENCE and physical obligations unchanged. AEGIS/UPI guided.
Wrapper lifecycle commands (verify, center, center-probe, uninstall) scoped to
fixed Arena known-folder roots, independent manifest SHA required, frozen child
DLL search reset; commit e063123f23db1d8ae3011d77b5549c2182dbad96. Package driver
7879ecf395ba67a2b8f0b564acdd32b29701551d builds exact pinned runtime and Arena
payload, wrapper, 5 CMD commands, notice inventory, package receipt, ZIP CRC and
per-file extraction checks, and scoped wrapper lifecycle. Historical notice
text refers to different Python distribution; package documents that mismatch.
No claim of rights or release qualification; archive stays on ephemeral runner.
Run 51040995307/job 157588839592, source 29cac2c64d8d74526411a36312668a1c84a5231b,
FAIL at Arena source pin mismatch after all six build controls PASS including
PE x64, 7 pinned wheels, Python 3.12.10 freeze and private runtime acquisition
70.344s. Wrapper 12105877 bytes SHA256
72c38ce1b85a29db85a67285b0048b0d32f309901e4526c9cdca1b762356eb61.
Evidence artifact 17540305268, 2095 bytes, archive SHA256
8dc6cfddfc477d5567cd2681a88e8e58a691d0ee33cfd1d51d1eeba7ebadd2f6,
download and ZIP CRC PASS. Missing core.autocrlf=false in checkout compared
with successful 109ffc9 workflow is plausible cause; exact rejected file was
not logged. No pin changes. Material correction c757e95b0202d911c5e8a16f7b9b9d0649e3781b:
source integrity checked before dependency acquisition, actual build receipt
included in package. New one-shot checkout config disables autocrlf and clean,
run 51041574767/job 157590791143, source 5b165b13ee75d64b7635b32e77f3dcf61f0e007f,
currently in progress. Both standard public Windows jobs capped at 30 min each
and no paid runner; standard compute expected $0, invoice/storage not observed.
Graphify run 51041574759/job 157590828164 PASS, graph-only head 413db457f9e461f066287dcb9652a40ecd03aef5, 741 files,
2 parsed/739 reused, 5593/5689 matched AST, 510 cross-layer links; G01/G02 FRESH.
No recursive refresh or source E2E replay.

## One-Click Windows — internal package qualification PASS (2026-12-22)
Corrected run 51041574767/job 157590791143, exact source
5b165b13ee75d64b7635b32e77f3dcf61f0e007f, parent c757e95b0202d911c5e8a16f7b9b9d0649e3781b.
Windows-2022 standard public, first attempt, overall SUCCESS. Byte-preserving
checkout fixed source pin admission (exact former mismatch file unknown).
Six build phases PASS: hash-pinned seven-wheel closure, offline install,
pip check, freeze and PE x64. Twelve new package phases PASS: Arena layout,
private runtime acquisition 58.469s, runtime receipt 7.531s, manifest 7.110s,
legacy negative exit2 1.656s (outer workflow exit0 only after all steps), actual
wrapper Tk UI 2.578s, notice collection 4.500s, archive ZIP CRC and per-file
roundtrip 9.969s, Install.cmd invoking real EXE 87.344s, Verify.cmd 5.640s,
Diagnose.cmd actual installed Center readiness 9.047s, Uninstall.cmd 13.438s.
Owned COM shortcut removed, active version absent, workspace bytes preserved.
Test extracted path contains spaces; no real model or full 29-check replay.
Launch.cmd persistent interactive session not exercised; mapped installed
Center readiness PASS and historical 29/29 installed E2E retained.
Payload 4440 files, SHA256 manifest
264e7241d8846166e317734dcd8a144c9b714146fb0d0310fc11c9d226feac11;
wrapper PE x64 12106861 bytes SHA256
b3d3c2a70de6556e280dd08751366f9cfc574d6093b2ebba7cfc3bcc0e5478d9;
package receipt 4580 listed files SHA256
b0ba79624076f360b6917a105ac20864384f1f401554fd1fd6d7fd062b1ef923;
49,497,562 byte internal ZIP SHA256
5482ca9828667a1c6fea3edcc3b38a75af0212ebab5bb97ec537b772e0a468b7.
128 exact notice/metadata files (66 runtime,57 build-site,5 build Python),
actual runtime and wrapper build receipts carried; no independent rights
approval. Warning unresolved api-ms-win-core-path-l1-1-0.dll in freeze analysis
retained; native execution passed but physical compatibility NOT_RUN.
Artifact 17539309527 evidence only 447661 bytes, downloaded archive SHA256
93e76e93f6f80197ec133fbad695ac538eda8c93b0f30ae69ecd11fe266d6a5e,
ZIP CRC verified; actual report reconciled with logs, all 4440 manifest entries
and 128 notice hashes checked against package receipt, EXE and receipt digests
matched. Saved evidence BCE-OneClick-Windows-evidence.zip in owner's Library.
Package stored only on ephemeral runner, not uploaded; archive SHA observed
on runner, actual binary custody outside runner NOT_RUN. No installer download
until independent distribution/rights gate is satisfied; no public binary,
no Stable, no merge. Independent HOLD_REFERENCE/O2/O3/R2 and physical remain.
Next distinct work: have independent reviewer assess actual runtime/build
provenance and notices inventory, rights, toolchain/API-set warning and owner-only
experimental distribution admission; then build custody/delivery only if admitted,
without replaying prior WQ, 12 package controls or Graphify unnecessarily.
Budget Free First: public standard compute expected $0, no paid runner used;
two 30 minute capped jobs, small one-day evidence, billing/storage actual not observed.
Graphify latest 413db457f9e461f066287dcb9652a40ecd03aef5, source
5b165b13ee75d64b7635b32e77f3dcf61f0e007f, 741 files 2 parsed/739 reused;
no docs-only loop. AEGIS/UPI/AI-Psychiatry GUIDED, executable framework checks
not run; no independent QA self-attestation.
