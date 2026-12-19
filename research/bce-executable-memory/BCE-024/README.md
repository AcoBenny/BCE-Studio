# BCE-024 | Windows delivery completion (1.0.0 candidate)

Date: 2026-12-19. Base: `ed771ef68af63988c58a8f45103aea4f5c361e4c` (main).
Scope: close the BCE-023 product gate with a real, installable Windows x64
package, without changing any frozen research source or making new research
claims.

## Delivered

* `app/` product layer: `pins.json` (29 pinned sources, SHA-256), the launcher
  `app/launcher/launch.py`, application notice and third-party notices.
* `tools/` build and qualification tools:
  `build_payload.py`, `make_setup.py`, `qualify_windows.py`, plus tests.
* `installer/` native setup executable in C11: portable core (ZIP/SHA-256/CRC-32/
  manifest) with a Win32 platform layer and a POSIX harness used for local
  lifecycle tests.
* `.github/workflows/windows-release.yml`: dispatch-only single Windows x64 job
  (15 minute cap) that builds the Rust engine with a static CRT, runs the
  regression suites, assembles the payload from the official CPython 3.14.11
  embeddable archive, compiles the setup, qualifies the artifact and publishes it
  to a build branch.
* `docs/RELEASE_1.0.0.md`: user-facing install, test and limitation notes.

## Bug fixes in this increment

1. `BCE-023-B/release_gate.py` used `Path.is_junction()`, which exists only from
   Python 3.12; 31 of 61 gate tests errored on 3.11. Replaced with a compatibility
   helper (`os.stat().st_file_attributes` on Windows, `False` elsewhere). All 61
   gate tests now pass; no pin or evidence byte changed.
2. Generated inputs that the gates and the payload need were not in the tree
   (`BCE-022-R1/*.py`, `BCE-022-R2/*.py` and `BCE-022-R2/native/**`,
   `BCE-022-R2.1/native_checks_r21.py`, `test_adapter_r21.py`). Regenerated with
   the existing pinned generators; identities match `generated.json` and the R2.1
   receipt, so the generators are reproducible from the tree alone.
3. Container footer wrote `offset = 0` even when a setup executable prefix was
   present, which the installer correctly rejects. Now the prefix length is
   written and asserted by a test.
4. `bce_mkdirs` tried to create drive roots (`C:`) and UNC prefixes. Guarded, so
   installation does not depend on `CreateDirectory("C:")` behaviour.
5. Shell links were created without `CoInitializeEx`, so every shortcut silently
   fell back to a `.cmd` wrapper. COM is now initialised once and shut down at
   exit; the qualification asserts the `.lnk` files and the removal path.
6. The setup executable imported `strchr`/`strrchr` through
   `api-ms-win-crt-private-l1-1-0.dll` (not a shipped contract) when built with
   zig/mingw. Replaced by local scans; the PE now imports only KERNEL32,
   ADVAPI32, SHELL32, ole32 and shipped UCRT API sets, with no VCRUNTIME140
   dependency at all (the BCE-023 R1 distribution blocker).

## Verification

Local (Linux build host, Python 3.11):

* `tools/tests`: 10 tests PASS — payload pins, theme overlay, manifest, tamper
  rejection, container footer with and without a setup prefix, corrupt container
  refusal, POSIX install/verify/uninstall harness, launcher self-test, C known
  answers.
* Launcher self-test: five pages, CSP header, per-page session token, explicit
  import, verified `power c = 48`, revision published and reopened.
* `BCE-023-B` gate suite: 61/61 PASS after fix 1.

Windows (GitHub Actions, `windows-2022`, one job under the 15 minute cap):
run 50530091786, attempt 1, every step succeeded.

* Artifact `BCEStudio-1.0.0-Setup.exe`, 28,108,063 bytes, SHA-256
  `1cb9a2cfab233d4fd1a0522c3c83c7ff7eed54c9ca94542c1042b5e7dbf7276e`; container payload SHA-256 `ef1abcf0d2aa94447653e3bfdede1a2f2a2b0db27ebb337d140e215fdf2327dd`;
  72 ZIP entries, 71 manifest rows, no digest or size mismatch on re-verification
  from the build host. Three consecutive runs produced three different engine and
  artifact digests from the same source tree, so the Rust build is not
  byte-reproducible on the runner; every digest is per build and recorded in that
  build's receipt.
* Rust engine built with `RUSTFLAGS=-C target-feature=+crt-static`; the resulting
  `engine.exe` imports only KERNEL32, ntdll and `api-ms-win-core-synch-l1-2-0`,
  so no redistributable VC runtime is needed next to it.
* Setup executable imports only KERNEL32, ADVAPI32, SHELL32, ole32 and shipped UCRT
  API sets; machine type x86_64; 105,472 bytes.
* Qualification receipt (`qualification.json`): install, verify, native engine
  self-test (5 pages, verified `power c = 48`, revision
  `13768b6e...`), reference engine self-test (verified `power c = 48`, revision
  `9cf4ff31...`), tamper refusal for both `--verify` and `--uninstall`, uninstall
  with workspace preserved (5 files) and identical files plus identical workspace
  revision after reinstall, final uninstall. A second profile installed with the
  real per-user integration enabled wrote the `HKCU` uninstall entry, created
  `BCE Studio.lnk` in the Start Menu and on the Desktop, and removed all three on
  uninstall (`shell_integration` step).
* Reference lifecycle suites on the same runner: BCE-019, BCE-020, BCE-021 and
  BCE-022 exit 0 (recorded in `reference-suites.json`, non-blocking step because a
  Windows runner with real-time scanning takes about seven minutes for them).
* Fast regression gate on the runner: BCE-017 `test_studio`, BCE-SDM-001 policy
  tests, BCE-017 `test_http` and BCE-012 `test_bridge` as scripts — all exit 0.

## Open gates (unchanged, not claimed)

* Physical Windows 11 desktop interaction, Defender/SmartScreen behaviour.
* Independent review, code signing, full third-party license clearance.
* Long-run/soak, concurrent writers, power-loss at the exact commit boundary.
* Any statement that the native engine is faster or more general: the retained
  evidence stays what it is, including the measured cases where it is slower.

No promotion to Stable, no public binary distribution and no JARVIS integration
is claimed by this increment. The build artifact is produced by an explicitly
dispatched workflow and handed to the owner for local testing.
