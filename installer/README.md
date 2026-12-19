# Installer architecture

```
BCEStudio-1.0.0-Setup.exe
├── PE image ................ installer/src/bce_setup.c + bce_win.c + bce_core.c
├── payload ZIP (stored) .... app/, runtime/, manifest.bce, notices, provenance
└── 64-byte footer .......... magic, version, flags, offset, length, SHA-256(zip)
```

## Source map

| File | Role |
|---|---|
| `src/bce_core.c` | portable ZIP reader (stored entries), CRC-32, SHA-256, manifest verification, recursive delete, package container parsing |
| `src/bce_core.h` | shared API and the `bce_platform` vtable |
| `src/bce_win.c` | Win32 filesystem primitives (UTF-8 ↔ UTF-16, `FindFirstFileW`, `_wfopen`) |
| `src/bce_posix.c` | POSIX primitives, used only by the local test harness |
| `src/bce_setup.c` | Windows entry point: install / uninstall / verify / launch, registry, shortcuts, process start |
| `src/bce_harness.c` | local lifecycle harness (not shipped) that runs the same install semantics on POSIX |
| `tests/test_core.c` | known-answer tests: SHA-256 vectors, CRC-32 vectors, path safety, fail-closed manifest |

The Windows binary and the POSIX harness link the **same** `bce_core.c`, so the
extraction, digest, manifest and deletion logic is exercised on the build host
before the Windows qualification runs it again on a real runner.

## Design rules

* Fail closed: a missing, unlisted, resized or re-hashed file stops the install or
  the uninstall; nothing is deleted on a mismatch without `--force`.
* No elevation: everything lives under `%LOCALAPPDATA%` plus `HKCU` values and the
  per-user Start Menu/Desktop folders.
* No network: the payload is inside the executable.
* No silent downgrade: if the Rust engine cannot start, the launcher says so and
  labels the engine it actually uses.
* Deterministic packaging: fixed ZIP timestamps, stored entries, sorted manifest,
  fixed footer layout — the build script prints the artifact digest.

## Build locally (Linux)

```sh
pip download ziglang==0.17.1 --no-deps -d /tmp/zig && unzip -q /tmp/zig/*.whl -d /tmp/zigpkg
/tmp/zigpkg/ziglang/zig cc -target x86_64-windows-gnu -std=c11 -O2 -s \
  installer/src/bce_setup.c installer/src/bce_core.c installer/src/bce_win.c \
  -o dist/setup-template.exe -lole32 -luuid -lshell32 -ladvapi32
python3 -B tools/build_payload.py --out payload --engine <engine.exe> \
  --runtime-zip <python-3.14.11-embed-amd64.zip> --runtime-sha256 <digest>
python3 -B tools/make_setup.py --payload payload --setup dist/setup-template.exe \
  --out dist/BCEStudio-1.0.0-Setup.exe
```

The authoritative build is `.github/workflows/windows-release.yml` (dispatch
only, one Windows x64 job, 15 minute cap): it compiles the Rust engine, runs the
regression suites, assembles the payload from the official CPython archive,
compiles the setup executable, qualifies the real artifact end to end and
publishes the result to a build branch.
