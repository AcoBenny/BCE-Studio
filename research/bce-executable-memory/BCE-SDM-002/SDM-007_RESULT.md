# BCE-SDM-007 FINAL | Core hosted qualification PASS / final negative signature HOLD
2026-12-11. AEGIS Unified 0.3.3 AGF GUIDED, mixed host, no independent certification. Canonical AcoBenny/BCE-Studio. Tested commit a04c1e45f59dd0271812f7eb7886aa24ede4d6c2; activation receipt parent 500b5bd24e9342f5d09afab2d6d68a307e76ee49. Run [48804210720](https://github.com/AcoBenny/BCE-Studio/actions/runs/48804210720), job [150050035149](https://github.com/AcoBenny/BCE-Studio/actions/runs/48804210720/job/150050035149), attempt 1, completed FAILURE, created 2026-12-11T14:36:42Z, updated 2026-12-11T14:41:46Z (304 seconds wall interval). One previously authorized standard public windows-2022 job; expected USD 0 compute, invoice unavailable; zero retained artifacts. No additional CI, retries, local execution, release, publication or promotion.

## Observed gates
- Frozen source checkout 105 verified, zero restored; Rust toolchain 1.100.1, installed notice preflight PASS. Actual Python test groups: R2 16+4+3=23/23, SDM builder 3/3, Defender policy 12/12, release gate 22/22, package 5 pass/1 skip; total 65 passed, 1 skipped across 66 Python cases. Node DOM theme 4/4 (not browser). PS5.1 parser and derived-source checks reached and passed. 
- Official Python ZIP SHA256 52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964; 33 native PE entries. Rust CRT static offline build PASS in 54.18s. Exact engine 2,997,248 bytes, SHA256 59c018bc32674bdfe5c0e74c277aa89b3028b84a70fe12bdbbdef27cf4f313b2; normal imports only api-ms-win-core-synch-l1-2-0.dll, kernel32.dll, ntdll.dll; no delay imports/forwarders, no external VC CRT engine import. Build/pack PE receipts equal. Assembly and byte recheck passed.
- Hosted SDM 7/7: intact payload, missing Python without recovery, wrong ZIP SHA, exact local ZIP recovery without overwrite, extra DLL, hardlink, wrong manifest pin. CMD binding inspected, interactive install/browser NOT_RUN.
- Installed lifecycle PASS_IN_SCOPE, exact engine matches PE. Manifest SHA256 64dea34d55cf6c9d5378bd3b0b981c73c5bc513202829030904005de6364f8ed. Native engine, five pages via HTTP smoke, verified query 48, export/import four items, restart/isolation and rights/origin rejection; workspace five files preserved across uninstall/reinstall. Hosted isolated profile; no actual user workspace. Packaged QA 1024/1024 import capacity and 11 controls (invalid_tail, raw_macro, empty, count_cap, read_only, fixture_authority, revoked_tail, sql_abort, normal_duplicate, precommit, postcommit). Recovery log records precommit and postcommit checks. Live browser and interactive client install NOT_RUN.
- Core qualification digest rehashed and emitted after step 9: 285946b97699f393dd33127a16d5a46156fc0f819085ecdd8ceabaf5262b6222. This is the exact CI-reported core-qualified ZIP, not the final delivery digest. Binary not retained or independently rehashed by this chat.
- Real Defender positive evidence: all three successful runtime receipts (healthy, recovered, installed) observed 70 modules each, same MpOAV.dll SHA256 f4bf2fbdfef5fd081dfcc92cac458832040888c0c1c0e1905f38e0e3ca864c9b, Authenticode status 0, Microsoft production/application-root policy true, organization Microsoft Corporation, publisher Microsoft Windows, cache-only true; current revocation not checked. Exact 64-bit machine registration matched, 32-bit view PATH_SHAPE no match, diagnostic only. Each runtime receipt shows socket.bind=2, socket.connect=27, socket.getaddrinfo=27, socket.gethostbyaddr=2. This is native positive evidence for the observed process/module bytes, not universal antivirus compatibility or network sandbox.
- Step 10 terminal HOLD: native unsigned temporary-file negative test stopped at defender_trust.py _verify_file line 165, "DEFENDER_TRUST_HOLD resolved handle path mismatch", before WinVerifyTrust. Test explicitly requires reaching signature rejection and correctly failed with "Signature rejection was not reached". No unsigned-signature rejection observed; changed signed-file test and final repeated signature/hash qualification NOT_RUN. The original signed module passed verification in all three actual probes; do not conflate negative fixture path failure with Defender signature failure. Exact temporary requested/final path values not logged, so root cause (for example short/long path alias) is unconfirmed. Final BCE023_DELIVERY_SHA256 not emitted. Artifact upload skipped; list empty.
## Targeted next step
Read exact path comparison and Windows final-path API semantics; distinguish lexical aliases from actual file identity. Prefer a fixture whose canonical local path is obtained before verification, with diagnostic reason codes and strict same-handle/reparse protection retained. Do not remove the production path check, broaden allowlist, disable Defender, or count early rejection as cryptographic negative PASS. Keep native unsigned and modified signed .text negative controls. Historical positive/native core evidence remains scoped to this exact build. A future candidate must be rebuilt because bytes were not retained, and new CI requires explicit authorization. Independent review and physical Windows 11 standard-user offline/client/browser proof remain HOLD. No code change in this reporting turn. Main unchanged.

## Selected actual log lines
```text
2026-12-11T14:37:15.5903393Z BCE023_R1_RUST {"cargo_version": "cargo 1.100.1 (3acc79c0c 2026-11-05)", "commit-hash": "20ddd01716a87c0fcf06ae4752d85a4abc15bcdf", "host": "x86_64-pc-windows-msvc", "release": "1.100.1", "rustc_verbose": "rustc 1.100.1 (20ddd0171 2026-11-25)\nbinary: rustc\ncommit-hash: 20ddd01716a87c0fcf06ae4752d85a4abc15bcdf\ncommit-date: 2026-11-25\nhost: x86_64-pc-windows-msvc\nrelease: 1.100.1\nLLVM version: 23.1.5"}
2026-12-11T14:37:18.8603299Z BCE_CHECKOUT_BYTES {"restored": [], "verified": 105}
2026-12-11T14:37:20.0119683Z Ran 16 tests in 0.078s
2026-12-11T14:37:20.0120207Z OK
2026-12-11T14:37:20.1395818Z Ran 4 tests in 0.001s
2026-12-11T14:37:20.1397565Z OK
2026-12-11T14:37:20.2513438Z Ran 3 tests in 0.005s
2026-12-11T14:37:20.2514080Z OK
2026-12-11T14:37:29.9058876Z Ran 3 tests in 0.039s
2026-12-11T14:37:29.9059194Z OK
2026-12-11T14:37:29.9699042Z BCE_SDM_DERIVED_BUILDER d81ae48e296fc3f64da26a3bfce6c03d15dd677d138f16274171f44995f33d61
2026-12-11T14:37:29.9699971Z BCE_SDM_DERIVED_PROBE a7f40e94cdec6466b31cb9fb4776da50f63c95b46d64765aef8069ac87c8bf16
2026-12-11T14:37:29.9700760Z BCE_SDM_DERIVED_QUALIFIER f9422b85fe48380f9c102374d59d324f425f5dfcc20ac0c7e0a366a31864ee64
2026-12-11T14:37:30.1424540Z Ran 12 tests in 0.036s
2026-12-11T14:37:30.1424738Z OK
2026-12-11T14:37:30.3713062Z BCE_SDM_AMSI_DISCOVERY {"complete": true, "matches": 1, "reasons": {"MATCH": 1}, "status": "MATCH", "view": 64}
2026-12-11T14:37:30.3716906Z BCE_SDM_AMSI_DISCOVERY {"complete": true, "matches": 0, "reasons": {"PATH_SHAPE": 1}, "status": "NO_MATCH_OBSERVED", "view": 32}
2026-12-11T14:37:31.0555845Z Ran 22 tests in 0.416s
2026-12-11T14:37:31.0556081Z OK
2026-12-11T14:37:31.5813481Z Ran 6 tests in 0.146s
2026-12-11T14:37:31.5813764Z OK (skipped=1)
2026-12-11T14:37:37.7765881Z PASS 4/4 theme state checks (Node DOM fixture, not browser)
2026-12-11T14:37:41.6739200Z BCE023_R2_CRT_STATIC requested and compiler cfg observed; final PE required
2026-12-11T14:38:35.8864273Z     Finished `release` profile [optimized] target(s) in 54.18s
2026-12-11T14:38:49.5495359Z BCE_SDM_AMSI_DISCOVERY {"complete": true, "matches": 1, "reasons": {"MATCH": 1}, "status": "MATCH", "view": 64}
2026-12-11T14:38:49.5545199Z BCE_SDM_PREFLIGHT_PASS recovered=False hosted=True
2026-12-11T14:38:50.7845993Z BCE_SDM_HOLD phase=integrity reason=TRUSTED_LOCAL_KIT_REQUIRED
2026-12-11T14:38:51.8998736Z BCE_SDM_HOLD phase=local-recovery reason=RECOVERY_ZIP_HASH
2026-12-11T14:38:57.6182396Z BCE_SDM_AMSI_DISCOVERY {"complete": true, "matches": 1, "reasons": {"MATCH": 1}, "status": "MATCH", "view": 64}
2026-12-11T14:38:57.6247693Z BCE_SDM_PREFLIGHT_PASS recovered=True hosted=True
2026-12-11T14:38:58.2674348Z BCE_SDM_HOLD phase=integrity reason=TRUSTED_LOCAL_KIT_REQUIRED
2026-12-11T14:38:58.9107329Z BCE_SDM_HOLD phase=integrity reason=TRUSTED_LOCAL_KIT_REQUIRED
2026-12-11T14:38:59.3436770Z BCE_SDM_HOLD phase=integrity reason=TRUSTED_LOCAL_KIT_REQUIRED
2026-12-11T14:38:59.3637733Z BCE_SDM_QA PASS 7/7 hosted preflight cases; CMD binding inspected, interactive install/browser NOT_RUN
2026-12-11T14:39:00.3503606Z PACKAGE INTEGRITY OK
2026-12-11T14:39:02.4531296Z BCE_SDM_AMSI_DISCOVERY {"complete": true, "matches": 1, "reasons": {"MATCH": 1}, "status": "MATCH", "view": 64}
2026-12-11T14:39:03.2196707Z {"interactive_launch": "NOT_RUN", "manifest_sha256": "64dea34d55cf6c9d5378bd3b0b981c73c5bc513202829030904005de6364f8ed", "native_sha256": "59c018bc32674bdfe5c0e74c277aa89b3028b84a70fe12bdbbdef27cf4f313b2", "smoke": {"browser": "NOT_RUN", "engine": "Rust native", "exported": 4, "imported": 4, "pages": 5, "restart_and_isolation": true, "rights_and_origin_rejected": true, "verified_query": "48"}, "status": "PASS_IN_SCOPE", "uninstall_reinstall_isolation": true, "workspace_files": 5}
2026-12-11T14:41:41.1081380Z BCE022_R21_CRASH_PASS {"cells": 8, "phase": "precommit", "sequence": 8}
2026-12-11T14:41:41.2791605Z BCE022_R21_CRASH_PASS {"cells": 12, "phase": "postcommit", "sequence": 12}
2026-12-11T14:41:41.3660120Z BCE023_PACKAGED {"capacity": 1024, "controls": ["invalid_tail", "raw_macro", "empty", "count_cap", "read_only", "fixture_authority", "revoked_tail", "sql_abort", "normal_duplicate", "precommit", "postcommit"], "engine_sha256": "59c018bc32674bdfe5c0e74c277aa89b3028b84a70fe12bdbbdef27cf4f313b2", "imported": 1024, "live_browser": "NOT_RUN", "module_origin": true, "python": "3.14.11 (tags/v3.14.11:28de0e3, Dec  8 2026, 12:52:58) [MSC v.1944 64 bit (AMD64)]", "scope": "PASS_IN_SCOPE"}
2026-12-11T14:41:41.5265760Z PACKAGE INTEGRITY OK
2026-12-11T14:41:41.5942779Z BCE_SDM_CORE_QUALIFICATION_PASS_SHA256 285946b97699f393dd33127a16d5a46156fc0f819085ecdd8ceabaf5262b6222
2026-12-11T14:41:42.0603122Z BCE_SDM_AMSI_DISCOVERY {"complete": true, "matches": 1, "reasons": {"MATCH": 1}, "status": "MATCH", "view": 64}
2026-12-11T14:41:42.0606478Z BCE_SDM_AMSI_DISCOVERY {"complete": true, "matches": 0, "reasons": {"PATH_SHAPE": 1}, "status": "NO_MATCH_OBSERVED", "view": 32}
2026-12-11T14:41:42.0679199Z ValueError: DEFENDER_TRUST_HOLD resolved handle path mismatch
2026-12-11T14:41:42.0692278Z AssertionError: Signature rejection was not reached
2026-12-11T14:41:42.1260895Z ##[error]Process completed with exit code 1.
```

## Additional exact parity evidence (reconciled AGD review)
12 parity cases passed with the same inspected native engine, 1024/1024 import. Actual log:
```text
2026-12-11T14:41:40.6140797Z BCE023_PARITY {"status": "PASS", "capacity": 1024, "imported": 1024, "cases": 12, "engine_sha256": "59c018bc32674bdfe5c0e74c277aa89b3028b84a70fe12bdbbdef27cf4f313b2"}
```
