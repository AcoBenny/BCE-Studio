# BCE-SDM-005 | Preliminary policy PASS / real provider discovery HOLD
2026-12-11. AGF / AEGIS Unified 0.3.3 GUIDED, mixed host, no dedicated runtime or independent certification. Canonical AcoBenny/BCE-Studio. Owner authorized one free standard Windows job, no retry, no binary publication or promotion, no Defender disablement. Exact tested head d8600e5cd1a9e489c149f4fb855c65481ef665f9, parent a0d3163e5e992b433f0936c118a5ee4fe2d2daea. Run [48800860501](https://github.com/AcoBenny/BCE-Studio/actions/runs/48800860501), job [150038171348](https://github.com/AcoBenny/BCE-Studio/actions/runs/48800860501/job/150038171348), attempt 1, completed FAILURE. Created 14:18:04Z, updated 14:18:39Z (35s wall interval). Standard windows-2022 public runner expected compute USD 0; actual invoice not visible. Zero retained artifacts. No additional CI or retries, no local execution, no release, promotion or JARVIS integration.

## Observed gates
- Setup, checkout, pinned Rust toolchain and installed-notice preflight PASS. Checkout bytes verified 105, restored 0. Generated frozen R2.1 source equality gate passed.
- R2 portability 16/16, existing probe policy 4/4, composition 3/3, SDM expanded builder 3/3, Defender policy 9/9, total 35/35 actual preliminary fixture/policy tests. PS5.1 parser passed; derived sources compiled. Derived builder SHA256 d81ae48e296fc3f64da26a3bfce6c03d15dd677d138f16274171f44995f33d61; derived probe SHA256 724ab29529b68531e2284b790adb2c7e5e0d4e43311d498acc42d11946483c99; qualifier SHA256 f9422b85fe48380f9c102374d59d324f425f5dfcc20ac0c7e0a366a31864ee64.
- Step 4 failed in test_defender_trust.py native() line 52: T._registered(root) returned an empty list and explicit HOLD raised. Native WinVerifyTrust was not invoked by this test; real signer, ABI, certificate chain, unsigned and tampered native negative files NOT_RUN. Do not equate 9 policy fixture tests with real signature verification.
- Exact discovery implementation defender_trust.py Git blob ffde72faf26556f396990d13a0f07bd2c80cb9aa reads 64-bit HKLM AMSI Providers, parses provider CLSID and machine Classes CLSID InprocServer32, accepts only supported registry types and strict path shape. Its per-provider except (OSError,ValueError):continue and silent path/type rejection erase the reason for an empty result. The log does not establish whether the runner had no matching registration, the registry view/type/path differed, or reading/validation failed. Previous run 48794186812 actually observed loaded MpOAV.dll; it was a different ephemeral host. No assumption of identical host state or genuine signature. No evidence that Defender was disabled.
- Remaining release-gate fixture tests, packaging fixtures, official Python dependency verification, build, PE inspection, archive, seven hosted SDM cases, installed lifecycle/parity and final digest were not reached in this run. Preserve SDM-003 build/PE/ZIP evidence scoped to its exact revision, not this new candidate. No downloadable or qualified new candidate exists.
- Targeted next step: instrument read-only provider enumeration to report bounded reason codes (registry view, CLSID parse, key availability, value kind, canonical path pattern; no sensitive registry dumps), distinguish absent provider on runner from an unrecognized registered provider. Compare exact official Microsoft registration variants and actual loaded module with trusted machine registration and signature. Do not add a blanket path/name exception, disable Defender/AMSI or replace mandatory native signature proof with synthetic PASS. Keep native negative tests and fail closed for an external module lacking verified provenance. Consider moving real-module positive check into actual packaged process qualification if absence on unrelated host process is proven legitimate, but do not claim this is already proven. One new job requires fresh authorization. No code change in this reporting turn. Main remains ed771ef68af63988c58a8f45103aea4f5c361e4c.

## Selected actual log lines
```text
2026-12-11T14:18:28.1838720Z BCE023_R1_RUST {"cargo_version": "cargo 1.100.1 (3acc79c0c 2026-11-05)", "commit-hash": "20ddd01716a87c0fcf06ae4752d85a4abc15bcdf", "host": "x86_64-pc-windows-msvc", "release": "1.100.1", "rustc_verbose": "rustc 1.100.1 (20ddd0171 2026-11-25)\nbinary: rustc\ncommit-hash: 20ddd01716a87c0fcf06ae4752d85a4abc15bcdf\ncommit-date: 2026-11-25\nhost: x86_64-pc-windows-msvc\nrelease: 1.100.1\nLLVM version: 23.1.5"}
2026-12-11T14:18:31.4272807Z BCE_CHECKOUT_BYTES {"restored": [], "verified": 105}
2026-12-11T14:18:32.1462113Z test_api_contract (__main__.Portability.test_api_contract) ... ok
2026-12-11T14:18:32.1478316Z test_bad_delay_format (__main__.Portability.test_bad_delay_format) ... ok
2026-12-11T14:18:32.1493580Z test_delay (__main__.Portability.test_delay) ... ok
2026-12-11T14:18:32.1510577Z test_engine_cannot_use_python_crt (__main__.Portability.test_engine_cannot_use_python_crt) ... ok
2026-12-11T14:18:32.1856646Z test_exact_payload_and_no_extra_native (__main__.Portability.test_exact_payload_and_no_extra_native) ... ok
2026-12-11T14:18:32.1872519Z test_forwarder (__main__.Portability.test_forwarder) ... ok
2026-12-11T14:18:32.1888235Z test_import (__main__.Portability.test_import) ... ok
2026-12-11T14:18:32.1904620Z test_missing_system (__main__.Portability.test_missing_system) ... ok
2026-12-11T14:18:32.1919695Z test_missing_terminator (__main__.Portability.test_missing_terminator) ... ok
2026-12-11T14:18:32.1934538Z test_path_import (__main__.Portability.test_path_import) ... ok
2026-12-11T14:18:32.1950459Z test_python_local_crt (__main__.Portability.test_python_local_crt) ... ok
2026-12-11T14:18:32.1981408Z test_system_shadow (__main__.Portability.test_system_shadow) ... ok
2026-12-11T14:18:32.1998087Z test_truncated (__main__.Portability.test_truncated) ... ok
2026-12-11T14:18:32.2012702Z test_wrong_machine (__main__.Portability.test_wrong_machine) ... ok
2026-12-11T14:18:32.2040883Z test_zip_collision (__main__.Portability.test_zip_collision) ... ok
2026-12-11T14:18:32.2066283Z test_zip_digest (__main__.Portability.test_zip_digest) ... ok
2026-12-11T14:18:32.2067675Z Ran 16 tests in 0.064s
2026-12-11T14:18:32.2067897Z OK
2026-12-11T14:18:32.3238667Z test_loopback (__main__.Probe.test_loopback) ... ok
2026-12-11T14:18:32.3242268Z test_module_origin (__main__.Probe.test_module_origin) ... ok
2026-12-11T14:18:32.3244309Z test_socket_block (__main__.Probe.test_socket_block) ... ok
2026-12-11T14:18:32.3245154Z test_socket_permit (__main__.Probe.test_socket_permit) ... ok
2026-12-11T14:18:32.3246377Z Ran 4 tests in 0.001s
2026-12-11T14:18:32.3246689Z OK
2026-12-11T14:18:32.4319364Z test_builder_preserves_unchanged (__main__.Derive.test_builder_preserves_unchanged) ... ok
2026-12-11T14:18:32.4358546Z test_launch_commands (__main__.Derive.test_launch_commands) ... ok
2026-12-11T14:18:32.4360459Z test_qualifier (__main__.Derive.test_qualifier) ... ok
2026-12-11T14:18:32.4361489Z Ran 3 tests in 0.004s
2026-12-11T14:18:32.4361961Z OK
2026-12-11T14:18:36.6866482Z test_attach_and_launcher (__main__.Builder.test_attach_and_launcher) ... ok
2026-12-11T14:18:36.6888466Z test_derivation (__main__.Builder.test_derivation) ... ok
2026-12-11T14:18:36.6946426Z test_probe_and_qualifier (__main__.Builder.test_probe_and_qualifier) ... ok
2026-12-11T14:18:36.6948223Z Ran 3 tests in 0.032s
2026-12-11T14:18:36.6948534Z OK
2026-12-11T14:18:36.7581121Z BCE_SDM_DERIVED_BUILDER d81ae48e296fc3f64da26a3bfce6c03d15dd677d138f16274171f44995f33d61
2026-12-11T14:18:36.7582120Z BCE_SDM_DERIVED_PROBE 724ab29529b68531e2284b790adb2c7e5e0d4e43311d498acc42d11946483c99
2026-12-11T14:18:36.7582945Z BCE_SDM_DERIVED_QUALIFIER f9422b85fe48380f9c102374d59d324f425f5dfcc20ac0c7e0a366a31864ee64
2026-12-11T14:18:36.8938967Z test_automatic_platform_update (__main__.Policy.test_automatic_platform_update) ... ok
2026-12-11T14:18:36.9065139Z test_existing_origin_guards (__main__.Policy.test_existing_origin_guards) ... ok
2026-12-11T14:18:36.9069112Z test_incomplete_receipt (__main__.Policy.test_incomplete_receipt) ... ok
2026-12-11T14:18:36.9072636Z test_registered_signed_provider (__main__.Policy.test_registered_signed_provider) ... ok
2026-12-11T14:18:36.9076915Z test_same_name_wrong_location (__main__.Policy.test_same_name_wrong_location) ... ok
2026-12-11T14:18:36.9082864Z test_signature_failure (__main__.Policy.test_signature_failure) ... ok
2026-12-11T14:18:36.9088759Z test_unknown_root_or_publisher (__main__.Policy.test_unknown_root_or_publisher) ... ok
2026-12-11T14:18:36.9091075Z test_unregistered (__main__.Policy.test_unregistered) ... ok
2026-12-11T14:18:36.9097492Z test_wrong_name_version_ads_traversal (__main__.Policy.test_wrong_name_version_ads_traversal) ... ok
2026-12-11T14:18:36.9098655Z Ran 9 tests in 0.017s
2026-12-11T14:18:36.9098917Z OK
2026-12-11T14:18:37.0701886Z RuntimeError: DEFENDER_TRUST_HOLD real registered provider not observed
2026-12-11T14:18:37.1227540Z ##[error]Process completed with exit code 1.
```
