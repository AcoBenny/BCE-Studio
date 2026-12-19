# BCE Studio

Binary Cognitive Engine: research and standalone offline Windows application candidate.

**Canonical repository:** AcoBenny/BCE-Studio, branch main, from 2026-12-11. The original JARVIS research branch is retained as a private historical archive, not the active development source.

## Continuity
- [Master checkpoint](research/bce-executable-memory/CHECKPOINT.md)
- [Windows delivery 1.0.0](research/bce-executable-memory/BCE-024/README.md)
- [Release notes and local test guide](docs/RELEASE_1.0.0.md)
- [Installer architecture](installer/README.md)
- [Standalone portability R2](research/bce-executable-memory/BCE-023-B/PORTABILITY_R2.md)
- [Smart Dependency Manager plan](research/bce-executable-memory/BCE-SDM-001/IMPLEMENTATION_PLAN.md)

The exact imported history at 65c7936e3eb83d5ae4a862626e7ed500ab8f9492 contains 86 BCE-only commits and 487 files, verified against the source path, mode and Git blob identities. The project costs were retained as expressly authorized by the owner. Original history was path-filtered, so commit IDs changed; original file bytes, including historical manifests, are unchanged at the import commit. Private original history and old-to-new commit mapping are retained by the owner. Historical links into the private JARVIS repository may require access.

## Current status
BCE Studio 1.0.0 is a per-user, offline Windows x64 package built from this tree.

- The `0.7` candidate and its R2/R2.1 evidence remain unchanged and are retained as
  history. The R1 distribution blocker (a VCRUNTIME140 dependency) is closed: the
  setup executable and the Rust engine are built against a static CRT.
- `app/`, `tools/` and `installer/` contain the product layer: pinned application
  sources, the launcher, the payload builder, and a native Win32 setup with a
  portable core. `docs/RELEASE_1.0.0.md` is the local install/test guide.
- The authoritative build is a dispatch-only Windows workflow with a single job
  under a 15 minute cap. It compiles the engine, runs the regression suites,
  assembles the payload from the official CPython embeddable archive, qualifies
  the real artifact end to end and publishes it to a build branch for the owner.
- Released artifact: `BCEStudio-1.0.0-Setup.exe`, 28,108,063 bytes, SHA-256
  `5d50266e48805ec527ed5c3685a1b7d8cf21ba8a708c1cca1fb4e24842997399`, produced by the
  dispatches Windows job (run 50527827587). The setup executable is 105,472 bytes
  and imports only shipped Windows DLLs; the Rust engine is static-CRT with no
  VCRUNTIME140 dependency.
- Verification in scope: container and per-file SHA-256, CRC-32, tamper refusal,
  install/verify/uninstall/reinstall with workspace preservation, native and
  reference engine self-tests with a verified `48 W` answer over loopback, and the
  BCE-017/019/020/021/022 regression suites on the same Windows runner.
- Still open and not claimed: physical Windows desktop interaction, Defender and
  SmartScreen behaviour, independent review, code signing, full license clearance,
  soak/concurrency boundaries and any performance or intelligence claim.

No binary distribution or license grant is implied by source publication. The
artifact exists for the owner's local testing; publishing it publicly remains the
owner's decision.
