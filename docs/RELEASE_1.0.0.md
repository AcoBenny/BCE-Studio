# BCE Studio 1.0.0 — Windows delivery

Status: **release candidate, qualified inside the measured scope below**. It is
not an independent certification, not a signed publisher build and not a public
distribution grant.

## Released artifact

| Field | Value |
|---|---|
| File | `BCEStudio-1.0.0-Setup.exe` |
| Size | 28,108,063 bytes |
| SHA-256 | `1cb9a2cfab233d4fd1a0522c3c83c7ff7eed54c9ca94542c1042b5e7dbf7276e` |
| Built by | dispatch workflow run 50530091786 on `windows-2022`, job under the 15 minute cap |
| Payload | 71 files + `manifest.bce`, container payload SHA-256 `ef1abcf0d2aa94447653e3bfdede1a2f2a2b0db27ebb337d140e215fdf2327dd` |
| Native engine | `app/engine.exe`, 2,997,248 bytes, imports KERNEL32, ntdll and the shipped synch API set only (static CRT, no VCRUNTIME140) |
| Setup executable | 105,472 bytes, imports KERNEL32, ADVAPI32, SHELL32, ole32 and shipped UCRT API sets only |
| Runtime | official CPython 3.14.11 embeddable, `runtime/python314._pth` present |

The setup executable's own digest is embedded in the container footer, and the
footer digest is what the installer validates before touching the disk, so a
truncated or altered download stops with `HOLD` instead of installing.

Each build has its own digest: the Rust engine binary is not byte-reproducible
across runner invocations (three runs produced three engine digests with an
identical source tree), so always compare against the receipt published with the
same run, never against a digest from this note alone.

## What the artifact is

`BCEStudio-1.0.0-Setup.exe` is a self-contained, per-user, offline Windows x64
installer. It contains:

| Part | Content |
|---|---|
| Setup executable | ~300 KB native Win32 program compiled from `installer/src/*.c` |
| Payload | stored ZIP with `app/`, `runtime/`, `manifest.bce`, notices, provenance |
| `app/` | byte-identical research sources (pinned in `app/pins.json`) + `launch.py` + `engine.exe` |
| `runtime/` | unmodified official CPython 3.14.11 embeddable archive for win64 |
| Integrity | 64-byte container footer (SHA-256 of the payload ZIP) + per-file SHA-256 manifest |

The installer behaviour, in order:

1. reads its own file, validates the footer magic, container version, offsets and
   the payload ZIP digest;
2. parses the ZIP central directory and rejects compression, duplicate names,
   absolute paths, `..`, backslashes, drive letters and oversized entries;
3. extracts into `%LOCALAPPDATA%\BCEStudio\staging`, verifies every file against
   `manifest.bce` (SHA-256 and size) and that no unlisted file exists;
4. renames the staging directory to `%LOCALAPPDATA%\BCEStudio\app-1.0.0` (atomic
   publish), so a half-written installation is never visible;
5. writes `%LOCALAPPDATA%\BCEStudio\uninstall.exe`, a per-user uninstall entry
   under `HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\BCEStudio`,
   a Start Menu shortcut and a Desktop shortcut;
6. starts `runtime\python.exe -B -I -S app\launch.py --data ...\workspace`, which
   serves the interface on `127.0.0.1` only and opens the default browser.

Uninstall verifies the installation first and **refuses** to delete modified
files (`--force` is explicit). The workspace is never deleted.

## Install and test locally

1. Verify the SHA-256 of the file against `SHA256SUMS.txt` from the same build.
2. Run `BCEStudio-1.0.0-Setup.exe`. No administrator rights, no PATH changes, no
   system Python, no cloud account, no network access is needed.
3. The console window that opens is the local server. `Ctrl+C` stops it; the
   browser keeps showing the last rendered state.
4. Start it again from the Start Menu shortcut. Remove it from *Apps & features*
   or with `"%LOCALAPPDATA%\BCEStudio\uninstall.exe" --uninstall`.
5. Data lives in `%LOCALAPPDATA%\BCEStudio\workspace` and survives uninstall.

Unsigned builds may raise SmartScreen. Do not bypass Defender or SmartScreen;
stop if Windows blocks the file.

## What was verified where

| Check | Where | Result |
|---|---|---|
| SHA-256/CRC-32 known answers, manifest fail-closed, path safety | local C tests (`installer/tests/test_core.c`) | PASS |
| Payload assembly, pins, theme overlay, container footer, tamper rejection | local Python tests (`tools/tests`) | PASS |
| Install → verify → query `48 W` → uninstall → reinstall lifecycle | POSIX harness over the same core (`bce_harness`) | PASS |
| Launcher pages, CSP, session token, 1–32 entry import, verified answer | local launcher selftest | PASS |
| Repo regression suites (017, 019, 020, 021, 022, 012, 011-B, SDM-001) | Windows runner | see `qualification.json` |
| Real installer on Windows x64: install, verify, native + reference selftest, tamper refusal, uninstall/reinstall, workspace preserved | Windows runner | see `qualification.json` |
| Physical Windows 11 desktop, interactive browser, Defender/SmartScreen | not run | open |
| Independent review, code signing, license clearance | not run | open |

## Engine selection

`launch.py` picks the engine explicitly and never hides a failure:

* `--engine auto` (default): uses `app/engine.exe` (Rust native) when present and
  healthy, otherwise logs the exact failure and starts the Python reference
  engine, which is labelled in the interface.
* `--engine native` / `--engine reference`: no fallback at all.

Both engines answer the packaged self-test with the same verified result
(`power c = 48 W`, `reach a z`, revision-scoped proof) inside the measured scope.

## Known limits that are not bugs

* The interface is a local symbolic workspace. It reasons over explicit facts and
  four rule templates (`ohm-current`, `electrical-power`, `reach-direct`,
  `reach-recursive`). It is not a language model and does not learn documents.
* Capacity is 1024 cells in the reference/native stores.
* The browser is an external component: extensions and browser background traffic
  are outside the application's control. The server binds to loopback only and
  requires a per-session token plus strict Host/Origin checks.
* The embedded Python is the official embeddable distribution: standard library
  only, no pip, no site-packages, no compilation of third-party wheels.
