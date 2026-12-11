# BCE-SDM-003 FINAL | R2 native build and package PASS / SDM qualification HOLD
2026-12-11. AU 0.3.3 AGF GUIDED, mixed host, no dedicated runtime or independent certification. Canonical AcoBenny/BCE-Studio. Exact tested head c1e2bf931cbfebe1b8bb933862ea681682af3027. Run [48794186812](https://github.com/AcoBenny/BCE-Studio/actions/runs/48794186812), job [150014875447](https://github.com/AcoBenny/BCE-Studio/actions/runs/48794186812/job/150014875447), attempt 1, completed FAILURE. Run created 13:39:31Z, updated 13:41:18Z, 107s wall interval. One standard public windows-2022 job only, expected compute USD 0 under public standard-runner pricing, actual invoice not visible; zero retained artifacts. No additional CI, retries, release, promotion, JARVIS integration or local execution.

## Evidence by gate
1. Rust preflight PASS: rustc 1.100.1, commit 20ddd01716a87c0fcf06ae4752d85a4abc15bcdf, cargo 1.100.1, AMD64 MSVC, LLVM 23.1.5; 14 Rust notices.
2. Frozen and fixture gate PASS: R2 portability 16/16, runtime policy 4/4, entry 3/3; SDM builder 2/2; PS5.1 parser and derived builder checks passed; release gate 22/22; package fixture suite ran 6 cases, 5 passed and 1 skipped (not 6 passed); theme Node DOM fixture 4/4. These are fixture/policy tests, not independent review or real browser QA.
3. Official Python ZIP SHA256 52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964 matched; 33 native EXE/DLL/PYD PE entries inspected; 39 registry crates and 14 Rust notices passed automated gate, combined notice digest 1ce8fbc48239d51e267d324df50133cda2ffdcce94add7973ed39c279d0b59bd. No legal certification.
4. Locked offline static CRT build PASS, 43.60s. Actual engine 2,997,248 bytes, CI-reported SHA256 303a31a584ffc08f44d47fae09c92f4d2f3c21477c72fabe89dafa59ad5ee2cc. PE/dumpbin cross-check passed: only api-ms-win-core-synch-l1-2-0.dll, kernel32.dll and ntdll.dll normal imports, zero delay/forwarder module imports, no vcruntime140.dll engine dependency. Python app-local runtime bytes preserved. Pre/post-pack PE receipts identical; exact final receipt extracted from CI log in SDM-003_PE_RECEIPT.json. Scope static imports/delay/forwarders and package identity only, not universal dynamic loader proof.
5. ZIP assembly PASS, builder-emitted SHA256 14e136b8f161434fd95edd621c3483a3b318f2cfb32a905ba4e640c907e7a926. This is a prequalification digest, not final BCE023_DELIVERY_SHA256 (not reached). No retained artifact and no independent byte rehash. Do not claim downloadable candidate or reuse hash as identity of future build.
6. SDM hosted healthy case first of seven attempted: launcher pin assertion and payload integrity passed far enough to reach native-probe. Exact runtime_probe.py calls SQLite/module imports and five-page smoke before modules(runtime); traceback at modules/origin shows smoke returned and engine/pages assertion passed, but no complete runtime receipt and loopback counter gate not reached. Do not mark the healthy case PASS. Other six SDM cases NOT_RUN. Failure: RUNTIME_PROBE_EXIT_1 due to unexpected loaded module C:\ProgramData\Microsoft\Windows Defender\Platform\4.18.26100.4-0\MpOAV.dll. Exact policy accepts packaged modules only at runtime path and Windows system modules only System32/WinSxS; Defender path outside those roots. Observed path/name does not independently authenticate signer or prove benign content. Existing fail-closed gate worked as written; likely missing legitimate security-product classification, not a missing Rust/Python dependency. No antivirus changes, no broad ProgramData allowlist, no filename-only exception. 
7. Final installed lifecycle, parity/native controls and final delivery digest SKIPPED. Public artifact upload SKIPPED and artifacts list empty. Physical offline Windows 11 standard-user install/browser/recovery and independent QA remain HOLD. 
## Targeted recovery
Retain exact R2 build, source and PE evidence; investigate official Defender/AMSI provenance, trusted system-managed path, signer validation and offline verification, with strict negative cases (same-name spoof, other path, unknown signer, external VC, unknown DLL). Prefer minimal bounded change and exact source pin updates; do not disable Defender/AMSI or permit unverified injection. No fix applied in this reporting turn. Separate owner-approved qualification required. Main stays ed771ef68af63988c58a8f45103aea4f5c361e4c.
## Selected CI log lines (observed, no reconstructed test results)
```text
2026-12-11T13:40:03.4856555Z Ran 16 tests in 0.064s
2026-12-11T13:40:03.4858677Z OK
2026-12-11T13:40:03.5845934Z Ran 4 tests in 0.001s
2026-12-11T13:40:03.5846106Z OK
2026-12-11T13:40:03.6713852Z Ran 3 tests in 0.003s
2026-12-11T13:40:03.6714022Z OK
2026-12-11T13:40:11.3260740Z Ran 2 tests in 0.019s
2026-12-11T13:40:11.3260911Z OK
2026-12-11T13:40:11.3687293Z BCE_SDM_DERIVED_BUILDER d81ae48e296fc3f64da26a3bfce6c03d15dd677d138f16274171f44995f33d61
2026-12-11T13:40:11.8868018Z Ran 22 tests in 0.315s
2026-12-11T13:40:11.8868196Z OK
2026-12-11T13:40:12.2603324Z Ran 6 tests in 0.129s
2026-12-11T13:40:12.2603704Z OK (skipped=1)
2026-12-11T13:40:16.6764660Z PASS 4/4 theme state checks (Node DOM fixture, not browser)
2026-12-11T13:40:20.0221088Z BCE023_R2_CRT_STATIC requested and compiler cfg observed; final PE required
2026-12-11T13:41:03.6484460Z     Finished `release` profile [optimized] target(s) in 43.60s
2026-12-11T13:41:06.6888303Z 14e136b8f161434fd95edd621c3483a3b318f2cfb32a905ba4e640c907e7a926 D:\a\_temp\bce023-delivery\BCE-Studio-0.7-Windows-x64.zip
2026-12-11T13:41:15.1514775Z BCE_SDM_HOLD phase=native-probe reason=RUNTIME_PROBE_EXIT_1
2026-12-11T13:41:15.1524391Z ValueError: Unexpected loaded module: C:\ProgramData\Microsoft\Windows Defender\Platform\4.18.26100.4-0\MpOAV.dll
2026-12-11T13:41:15.1529937Z AssertionError: Unexpected SDM exit 1
2026-12-11T13:41:15.1931369Z ##[error]Process completed with exit code 1.
```
