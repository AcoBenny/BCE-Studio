# BCE SDM 0.1 | Offline-first bootstrapper design

Status: PREPARATION / local policy prototype only. No operational download catalog, native installer, CI or external effects.
Base: AcoBenny/JARVIS `research/bce-013-candidate`, checkpoint `bf0748a1e69fc93e6b06e7d98fe8610bb96f2acf` (R2 portability preparation). Reuse static Rust CRT, frozen engine, official embedded Python 3.14.11, R2 PE dependency gate, runtime probe and existing per-user install/manifest/lifecycle code. Do not waive their checks.

## Decision and comparison

- WiX Burn: established detect/plan/apply, embedded or cached EXE packages, download and elevation orchestration. Strong eventual option for a multi-package signed release; new compiler, packaging and qualification burden now.
- Inno Setup: per-user `PrivilegesRequired=lowest`, prerequisite download with SHA256, native installer UI. Strong eventual single-EXE route; evaluate exact tool license and runtime/privilege behavior before adopting.
- R2 plus minimal Windows-native bootstrapper: selected for 0.7 preparation. No new bundled installer framework or reliance on BCE Python for first-stage detection. Initial implementation candidate: Windows PowerShell 5.1 using existing OS APIs, CMD entry; obey execution policy and WDAC/AppLocker, no bypass. If blocked, report and stop or use a separately qualified signed native bootstrapper. Do not claim a compiled Setup.exe now.

## Dependency table

| Dependency | Normal profile R2 | Failure response |
|---|---|---|
| Windows 11 native AMD64, OS DLL/API sets | Existing system | Explicit supported OS repair, no downloaded individual system DLLs |
| Rust/SQLite | Qualified engine with static CRT/bundled SQLite | Exact verified BCE package repair, not Rust toolchain or VC installer |
| Python/SQLite/VC DLLs | Exact official Python embedded archive, app-local only | Re-extract trusted exact kit to staging and verify complete manifest; never patch from System32 |
| Local browser | Existing user-selected browser | Explain missing browser, no automatic browser installation |
| Central VC v14 x64 | NOT_REQUIRED in R2; no automatic fallback | Only separately qualified dynamic-CRT profile with exact diagnosed requirement and admitted package |

A successful R2 smoke means no network, no admin prompt, no machine-wide runtime install. The current R2 does not yet have native proof. A central VC install cannot satisfy R2's app-local Python origin requirement. Do not change R2 to allow that silently.

## Flow and boundaries

1. User verifies trusted outer ZIP digest against independent delivery receipt before extraction or execution; a self-contained manifest is not publisher authentication. Check release identity, native architecture, Windows version, disk space, ordinary local paths, protected workspace separation and policy. Do not trust an unsigned bootstrapper because it is self-verifying. No Defender/SmartScreen bypass.
2. Bootstrap uses OS-native facilities independent of embedded Python. Check full payload manifest from the trusted package; reject path traversal, duplicate case-insensitive names, junction/reparse points, hardlinks, invalid size, unknown extra files. Use R2 PE inventory generated at release, system dependency probes and isolated smoke subprocesses with explicit trusted CWD, restricted PATH and timeout. Capture real loader error and distinguish corruption, access denial, architecture, absent Windows component and exact VC dependency. Do not infer missing VC from arbitrary nonzero exit. Browser association detection and actual launch are separate checks. No outbound traffic or privilege prompt for normal install.
3. Missing/corrupt app-local component: prefer exact trusted original ZIP or locally verified recovery media. Stage entire release, verify manifest and hashes, probe staged copy, then use existing guarded lifecycle. Never patch live install in place, overwrite a different version or delete the workspace; refuse modified existing install unless owner explicitly authorizes a separately designed version-directory quarantine and rollback transaction. Existing package.py refuses changed installation; preserve that behavior until a repair transaction is implemented and qualified. Recovery source absent: HOLD and request trusted original kit; do not download guessed BCE artifacts or globally install Python.
4. Optional central VC profile is not admitted for BCE R2. If separately qualified later, detect installed x64 VC runtime registry version in explicit registry views; correlate with actual loader probe and minimum from exact build. Newer sufficient runtime: never downgrade. Inspect approved local cache first. Require catalog pin (release-specific URL, exact SHA256/size/version/architecture, expected publisher, licensing decision and applicable OS), no mutable latest URL at execution, no wildcard mirror or DLL sites. Missing package pin => HOLD.
5. If no verified local dependency package, show exact package, publisher, origin, size, purpose and potential machine-wide effect. Fresh explicit consent before any network, including network-enabled signature revocation checks. Offline cache verification must not silently contact network; if signature trust cannot be established within approved offline policy, hold or ask permission separately. Download only after consent with HTTPS, allowed redirect destinations bound to catalog, no downgrade, limits and private non-reparse staging. Verify exact bytes, trusted Authenticode chain and expected publisher identity, version/architecture. Avoid relying on subject string alone. Network timeout/cancel => hold; no automatic retry. Hash and signature trust rechecked immediately before use; mitigate file substitution through protected staging and reviewed handle/effect strategy. No arbitrary command lines, scripts or package-manager search results.
6. Separate fresh consent before installation; use normal UAC for machine-wide official installer if required. Do not elevate BCE, pass arbitrary arguments, bypass policy or force restart. Approved fixed vendor arguments and log handling are pinned by adapter. Recheck installed version and run exact smoke. Exit 0 alone is insufficient; 3010/1641 requires controlled restart/resume, with no automatic reboot initiated by BCE (vendor command suppresses reboot; unexpected initiated reboot is an incident). Cancellation/error/uncertain effect => reconcile, no replay. Never uninstall shared VC runtime during BCE uninstall. No telemetry or automatic checking after install.
7. Delegate successful normal path to existing install lifecycle. Verify installed manifest, launch readiness and smoke, then mark READY. Data stays in `%LOCALAPPDATA%\\BCEStudio\\workspace`; private receipts outside immutable program directory; avoid exposing absolute user paths or secrets. Normal browser background traffic is outside BCE control. Physical offline qualification remains mandatory.

## Implementation sequence

A. Add separate read-only bootstrap entry (`INSTALL.cmd` -> vetted OS-native preflight), without changing R2 runtime or historical files. Build a deterministic policy equivalent to `dependency_policy.py`. Test with controlled fixtures, then Windows-native standard-user isolated cases. The Python reference is NOT the bootstrap implementation and may not be used as evidence the bootstrap can run without Python.
B. Add exact local-kit repair staging, existing lifecycle integration, explicit repair consent for modified existing program directories, and rollback tests. No shared or user-data deletion. Ensure the healthy path is one click and offline. No download/elevation reachable by default R2 profile.
C. Only if evidence establishes a need for a dynamic VC profile: freeze a release-specific Microsoft package and verified metadata, rights, signature policy and vendor arguments; qualify adapters for download/cache and normal UAC. Require separate user consent, one-use action-bound nonce, durable attempt journal and crash reconciliation. Do not conflate prototype consent strings or caller-supplied booleans with trusted evidence. No live catalog included in this preparation. Prefer user-managed official installation if adapter qualification is blocked.

## RED TEAM acceptance (future mandatory native proof)

- Healthy fresh standard-user Windows 11 x64 offline machine: no Python/Rust/VC separately required; verify exact ZIP; install/open all five pages; 1024 parity and 11 controls; export/import/restart; uninstall/reinstall with workspace unchanged. Test actual CMD/browser (not merely Python API).
- Missing/corrupt local Python and native DLL, blocked executable, missing browser and unsupported architecture: bootstrap remains available or reports explicit policy block; no false VC diagnosis, no external traffic or data loss. Modified installed payload: refuse until verified repair transaction approved; simulated interruption before and after staging, existing lock, disk full and long/Unicode paths.
- If central profile ever admitted: local cache first, wrong version/arch/hash/signer, certificate trust unknown, redirect, path substitution and race, timeout/cancel, stale/duplicated consent, no network consent, UAC denied, newer installed runtime, exit 0 false success, 3010/1641, crash/unknown effect. No downgrade, implicit retries or auto reboot; final reprobe mandatory.
- Preserve R2 mandatory native evidence and release integrity; independent review and redistribution/legal clearance remain separate. No claim Windows or download/installation behavior was tested here.

## Sources actually consulted

- WiX Burn: https://docs.firegiant.com/wix/schema/wxs/exepackage/ ; https://docs.firegiant.com/wix/api/wixtoolsetextensibilitydata/bundleconditionphase/ ; https://docs.firegiant.com/wix/development/wips/5504-automatically-download-related-bundles-missing-from-cache/
- Inno Setup: https://jrsoftware.org/inno-setup/documentation/topic_isxfunc_downloadtemporaryfile.htm ; https://jrsoftware.org/inno-setup/documentation/topic_setup_privilegesrequired.htm
- Microsoft: https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist/ ; https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files ; https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.security/get-authenticodesignature ; https://learn.microsoft.com/en-us/windows/win32/msi/error-codes
- CPython: https://docs.python.org/3.14/using/windows.html
- Exact BCE R2 GitHub files: PORTABILITY_R2.md, portability_entry.py, runtime_probe.py, windows-build-r2.yml.in, package.py (base above).

## Evidence and limits

39 local Python unittest cases executed, all passed. Synthetic policy observations and catalog only; no actual file repair, network, download, signature checking, Windows process launch, UAC, or installer execution. A policy decision does not confer authority. PowerShell unavailable in the Linux host. No operational catalog admission, no CI, no costs, no repository mutation. AU 0.3.3 GUIDED / MIXED_HOST; no dedicated runtime or independent review.
