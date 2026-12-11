# BCE-SDM-009 FINAL | Consolidated hosted Windows qualification PASS_IN_SCOPE
2026-12-11. AGF / AEGIS Unified 0.3.3 GUIDED, mixed host, no dedicated runtime or independent certification. Canonical AcoBenny/BCE-Studio. Exact tested head c8ffb0e8a1d94d0fac169126d867bc9ff75085a7, source candidate 7bc88c9b90b87860c1e82fb3656e5f604290c220. Parent 5ea91d339061f327ed1d11d7a6472be21c7be917 is documentation-only activation receipt. Run [48807686705](https://github.com/AcoBenny/BCE-Studio/actions/runs/48807686705), job [150062386286](https://github.com/AcoBenny/BCE-Studio/actions/runs/48807686705/job/150062386286), attempt 1, completed SUCCESS. Created 2026-12-11T14:55:38Z, updated 2026-12-11T15:01:01Z (323 seconds wall interval). One previously authorized public standard Windows runner, estimated USD 0 compute, invoice unavailable; zero retained artifacts. No additional CI, retry, local execution, source changes, release, promotion, AV changes or JARVIS integration.

## Observed gates
- Frozen source checkout 105 verified, 0 restored; generated R2.1 equality gate PASS. Rust 1.100.1, notices preflight PASS. Actual fixtures: R2 16+4+3=23/23, SDM builder 3/3, Defender policy and native fixture identity 13/13, release gate 22/22, package suite 5 PASS/1 skip (6 run), Node DOM 4/4. Total Python unittest 66 passed/67 run, one skipped. PS5.1 parser and derived-source checks passed. Not independent proof.
- Official Python 3.14.11 archive SHA256 52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964; 33 native Python PE files, source/notice and dependency gates PASS. Locked offline native Rust static CRT build 50.70s; engine 2,997,248 bytes, exact CI digest 98c59ea37e7330491abd83415ca9354e954c834ef89842d72a3caa2b4c8d1be3, three direct system imports (kernel32.dll, ntdll.dll, api-ms-win-core-synch-l1-2-0.dll), no engine delay/forwarder imports, no external VC CRT. Pre/post-pack PE receipts identical; dumpbin cross-check passed.
- Hosted SDM PowerShell preflight PASS 7/7: healthy, missing Python without recovery refused, bad ZIP digest refused, valid trusted ZIP recovered, unexpected DLL refused, hardlink refused, bad manifest digest refused. Recovered source remained damaged (no in-place overwrite). CMD manifest binding inspected; interactive INSTALL.cmd and browser not run. No claim repair of altered installed version.
- Installed hosted lifecycle PASS_IN_SCOPE, package manifest SHA256 e3df72eef137cbdc61b5c53a07a5ec38cd30577bb0f7dd3b1fadf55a26c49ab7, installed engine matches inspected engine, 5 workspace files preserved over uninstall/reinstall, real isolated workspace query; native smoke 5 pages, export/import 4/4, restart and isolation true, rights/origin rejected, verified query 48. Packaged 1024/1024 import and 12-case parity PASS, 11 named controls passed, crash recovery precommit 8/postcommit 12, package integrity OK. Live browser, real client interactive installation, physical offline machine and independent QA NOT_RUN/HOLD.
- Defender positive native proof PASS in all three actual smoke processes (healthy extracted, locally recovered, installed). Each reports 70 observed module entries and exactly one external trust receipt, MpOAV.dll, Authenticode status 0, Microsoft root true, organization Microsoft Corporation, publisher Microsoft Windows, cache-only true, same file SHA256 f4bf2fbdfef5fd081dfcc92cac458832040888c0c1c0e1905f38e0e3ca864c9b; current revocation not checked. Each reports 2 loopback binds and 27 connects, plus 27 getaddrinfo and 2 gethostbyaddr events. This verifies observed on-disk provider provenance in this runner and bounded process snapshots, not universal antivirus compatibility or OS-wide network/in-memory security.
- SDM-008 negative fixture identity repair qualified: preliminary Windows identity test including hardlink rejection passed; all 5 native path receipts PREFLIGHT, PREFLIGHT_AFTER, UNSIGNED, TAMPER_BEFORE, TAMPER_AFTER reported normalized_match=true, same_file=true, dos_prefix=true, no Win32 error. Real unsigned fixture reached WinVerifyTrust and returned 0x800b0003; tampered signed .text reached WinVerifyTrust and returned expected 0x80096010. Registered genuine provider reverified with exact observed digest and Microsoft signer. BCE_SDM_DEFENDER_PROCESS_COVERAGE PASS. Prior path mismatch resolved for this execution; historical underlying alias cause remains unconfirmed. Production trust unchanged. No altered DLL executed.
- ZIP assembled and rehashed after core QA and after negative signature qualification; both BCE_SDM_CORE_QUALIFICATION_PASS_SHA256 and final BCE023_DELIVERY_SHA256 equal 5407e796895ef00f696ab11250c7b26041ba07c92df1c4ad0690e373922c13c5. All required automated workflow stages passed; artifact step deliberately skipped. No downloadable binary or independent byte rehash by this chat. Engine and ZIP hashes differ from SDM-007, as expected for a newly built candidate; do not identify a future build with these hashes. Native physical client, independent review and binary delivery authorization remain separate gates. No promotion.
- Checkout action reported Node.js 20 deprecation warning (forced to Node.js 24); not a failure. One package fixture skipped. Offline signature verification does not check current revocation.

## Next gate
Hosted automated qualification complete for exact tested revision and CI-reported digest. For physical Windows 11 standard-user offline/client/browser testing, obtain explicit owner approval for a controlled binary delivery route (including any artifact visibility, retention, redistribution and budget). Current no-publication authority does not allow upload. Exact previous bytes were not retained, so any future rebuilt kit needs its own identity and qualification. Do not trigger more CI or imply that a downloadable installer exists. Independent review remains HOLD. Main unchanged.

## Selected actual CI log lines
```text
2026-12-11T14:56:09.9061912Z BCE023_R1_RUST {"cargo_version": "cargo 1.100.1 (3acc79c0c 2026-11-05)", "commit-hash": "20ddd01716a87c0fcf06ae4752d85a4abc15bcdf", "host": "x86_64-pc-windows-msvc", "release": "1.100.1", "rustc_verbose": "rustc 1.100.1 (20ddd0171 2026-11-25)\nbinary: rustc\ncommit-hash: 20ddd01716a87c0fcf06ae4752d85a4abc15bcdf\ncommit-date: 2026-11-25\nhost: x86_64-pc-windows-msvc\nrelease: 1.100.1\nLLVM version: 23.1.5"}
2026-12-11T14:56:13.1817766Z BCE_CHECKOUT_BYTES {"restored": [], "verified": 105}
2026-12-11T14:56:14.4035356Z Ran 16 tests in 0.078s
2026-12-11T14:56:14.4035930Z OK
2026-12-11T14:56:14.5579114Z Ran 4 tests in 0.001s
2026-12-11T14:56:14.5581003Z OK
2026-12-11T14:56:14.6728986Z Ran 3 tests in 0.005s
2026-12-11T14:56:14.6729672Z OK
2026-12-11T14:56:22.7788703Z Ran 3 tests in 0.043s
2026-12-11T14:56:22.7789011Z OK
2026-12-11T14:56:22.8450882Z BCE_SDM_DERIVED_BUILDER d81ae48e296fc3f64da26a3bfce6c03d15dd677d138f16274171f44995f33d61
2026-12-11T14:56:22.8451966Z BCE_SDM_DERIVED_PROBE a7f40e94cdec6466b31cb9fb4776da50f63c95b46d64765aef8069ac87c8bf16
2026-12-11T14:56:22.8452973Z BCE_SDM_DERIVED_QUALIFIER f9422b85fe48380f9c102374d59d324f425f5dfcc20ac0c7e0a366a31864ee64
2026-12-11T14:56:23.1055187Z BCE_SDM_FIXTURE_PATH {"api_length": 54, "capacity": 32768, "dos_prefix": true, "label": "PREFLIGHT", "normalized_match": true, "same_file": true, "spelling_changed": false, "winerror": null}
2026-12-11T14:56:23.1070896Z BCE_SDM_FIXTURE_PATH {"api_length": 54, "capacity": 32768, "dos_prefix": true, "label": "PREFLIGHT_AFTER", "normalized_match": true, "same_file": true, "spelling_changed": false, "winerror": null}
2026-12-11T14:56:23.1074471Z test_native_fixture_identity (__main__.Policy.test_native_fixture_identity) ... ok
2026-12-11T14:56:23.1276452Z Ran 13 tests in 0.114s
2026-12-11T14:56:23.1277014Z OK
2026-12-11T14:56:23.2686233Z BCE_SDM_AMSI_DISCOVERY {"complete": true, "matches": 1, "reasons": {"MATCH": 1}, "status": "MATCH", "view": 64}
2026-12-11T14:56:23.2690141Z BCE_SDM_AMSI_DISCOVERY {"complete": true, "matches": 0, "reasons": {"PATH_SHAPE": 1}, "status": "NO_MATCH_OBSERVED", "view": 32}
2026-12-11T14:56:23.9920792Z Ran 22 tests in 0.446s
2026-12-11T14:56:23.9921060Z OK
2026-12-11T14:56:24.4360045Z Ran 6 tests in 0.150s
2026-12-11T14:56:24.4360301Z OK (skipped=1)
2026-12-11T14:56:29.2979437Z PASS 4/4 theme state checks (Node DOM fixture, not browser)
2026-12-11T14:56:33.1110912Z BCE023_R2_CRT_STATIC requested and compiler cfg observed; final PE required
2026-12-11T14:57:23.8419830Z     Finished `release` profile [optimized] target(s) in 50.70s
2026-12-11T14:57:39.7182664Z BCE_SDM_AMSI_DISCOVERY {"complete": true, "matches": 1, "reasons": {"MATCH": 1}, "status": "MATCH", "view": 64}
2026-12-11T14:57:39.7249615Z BCE_SDM_PREFLIGHT_PASS recovered=False hosted=True
2026-12-11T14:57:41.1169496Z BCE_SDM_HOLD phase=integrity reason=TRUSTED_LOCAL_KIT_REQUIRED
2026-12-11T14:57:42.6716554Z BCE_SDM_HOLD phase=local-recovery reason=RECOVERY_ZIP_HASH
2026-12-11T14:57:48.8970858Z BCE_SDM_AMSI_DISCOVERY {"complete": true, "matches": 1, "reasons": {"MATCH": 1}, "status": "MATCH", "view": 64}
2026-12-11T14:57:48.9031816Z BCE_SDM_PREFLIGHT_PASS recovered=True hosted=True
2026-12-11T14:57:49.5991391Z BCE_SDM_HOLD phase=integrity reason=TRUSTED_LOCAL_KIT_REQUIRED
2026-12-11T14:57:50.3235754Z BCE_SDM_HOLD phase=integrity reason=TRUSTED_LOCAL_KIT_REQUIRED
2026-12-11T14:57:52.7897192Z BCE_SDM_HOLD phase=integrity reason=TRUSTED_LOCAL_KIT_REQUIRED
2026-12-11T14:57:52.8109385Z BCE_SDM_QA PASS 7/7 hosted preflight cases; CMD binding inspected, interactive install/browser NOT_RUN
2026-12-11T14:57:53.9350319Z PACKAGE INTEGRITY OK
2026-12-11T14:57:55.9973104Z BCE_SDM_AMSI_DISCOVERY {"complete": true, "matches": 1, "reasons": {"MATCH": 1}, "status": "MATCH", "view": 64}
2026-12-11T14:57:56.8116398Z {"interactive_launch": "NOT_RUN", "manifest_sha256": "e3df72eef137cbdc61b5c53a07a5ec38cd30577bb0f7dd3b1fadf55a26c49ab7", "native_sha256": "98c59ea37e7330491abd83415ca9354e954c834ef89842d72a3caa2b4c8d1be3", "smoke": {"browser": "NOT_RUN", "engine": "Rust native", "exported": 4, "imported": 4, "pages": 5, "restart_and_isolation": true, "rights_and_origin_rejected": true, "verified_query": "48"}, "status": "PASS_IN_SCOPE", "uninstall_reinstall_isolation": true, "workspace_files": 5}
2026-12-11T15:00:56.1305415Z BCE023_PARITY {"status": "PASS", "capacity": 1024, "imported": 1024, "cases": 12, "engine_sha256": "98c59ea37e7330491abd83415ca9354e954c834ef89842d72a3caa2b4c8d1be3"}
2026-12-11T15:00:56.6729380Z BCE022_R21_CRASH_PASS {"cells": 8, "phase": "precommit", "sequence": 8}
2026-12-11T15:00:56.8559874Z BCE022_R21_CRASH_PASS {"cells": 12, "phase": "postcommit", "sequence": 12}
2026-12-11T15:00:56.9423571Z BCE023_PACKAGED {"capacity": 1024, "controls": ["invalid_tail", "raw_macro", "empty", "count_cap", "read_only", "fixture_authority", "revoked_tail", "sql_abort", "normal_duplicate", "precommit", "postcommit"], "engine_sha256": "98c59ea37e7330491abd83415ca9354e954c834ef89842d72a3caa2b4c8d1be3", "imported": 1024, "live_browser": "NOT_RUN", "module_origin": true, "python": "3.14.11 (tags/v3.14.11:28de0e3, Dec  8 2026, 12:52:58) [MSC v.1944 64 bit (AMD64)]", "scope": "PASS_IN_SCOPE"}
2026-12-11T15:00:57.1092428Z PACKAGE INTEGRITY OK
2026-12-11T15:00:57.1793614Z BCE_SDM_CORE_QUALIFICATION_PASS_SHA256 5407e796895ef00f696ab11250c7b26041ba07c92df1c4ad0690e373922c13c5
2026-12-11T15:00:57.6490212Z BCE_SDM_AMSI_DISCOVERY {"complete": true, "matches": 1, "reasons": {"MATCH": 1}, "status": "MATCH", "view": 64}
2026-12-11T15:00:57.6493588Z BCE_SDM_AMSI_DISCOVERY {"complete": true, "matches": 0, "reasons": {"PATH_SHAPE": 1}, "status": "NO_MATCH_OBSERVED", "view": 32}
2026-12-11T15:00:57.6525715Z BCE_SDM_FIXTURE_PATH {"api_length": 63, "capacity": 32768, "dos_prefix": true, "label": "UNSIGNED", "normalized_match": true, "same_file": true, "spelling_changed": false, "winerror": null}
2026-12-11T15:00:57.7050403Z BCE_SDM_UNSIGNED_REJECTED DEFENDER_TRUST_HOLD WinVerifyTrust 0x800b0003
2026-12-11T15:00:57.7056338Z BCE_SDM_AMSI_DISCOVERY {"complete": true, "matches": 1, "reasons": {"MATCH": 1}, "status": "MATCH", "view": 64}
2026-12-11T15:00:57.7061157Z BCE_SDM_AMSI_DISCOVERY {"complete": true, "matches": 1, "reasons": {"MATCH": 1}, "status": "MATCH", "view": 64}
2026-12-11T15:00:57.7388134Z BCE_SDM_FIXTURE_PATH {"api_length": 120, "capacity": 32768, "dos_prefix": true, "label": "TAMPER_BEFORE", "normalized_match": true, "same_file": true, "spelling_changed": false, "winerror": null}
2026-12-11T15:00:57.7405427Z BCE_SDM_FIXTURE_PATH {"api_length": 120, "capacity": 32768, "dos_prefix": true, "label": "TAMPER_AFTER", "normalized_match": true, "same_file": true, "spelling_changed": false, "winerror": null}
2026-12-11T15:00:57.7454867Z BCE_SDM_TAMPER_REJECTED DEFENDER_TRUST_HOLD WinVerifyTrust 0x80096010
2026-12-11T15:00:57.7458542Z BCE_SDM_DEFENDER_NATIVE {"classification": "Microsoft Defender AMSI (offline Authenticode; current revocation not checked)", "module": "MpOav.dll", "trust": {"authenticode": 0, "cache_only": true, "microsoft_root": true, "organization": "Microsoft Corporation", "publisher": "Microsoft Windows", "revocation": "not checked", "sha256": "f4bf2fbdfef5fd081dfcc92cac458832040888c0c1c0e1905f38e0e3ca864c9b"}}
2026-12-11T15:00:57.7462271Z BCE_SDM_DEFENDER_PROCESS_COVERAGE PASS; exact observed signatures and native negative files
2026-12-11T15:00:57.8274311Z BCE023_DELIVERY_SHA256 5407e796895ef00f696ab11250c7b26041ba07c92df1c4ad0690e373922c13c5
```
