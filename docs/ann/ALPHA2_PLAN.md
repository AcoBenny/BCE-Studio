# Alpha 2 product recovery — owner-approved 2026-12-27

Base: d4364d7cd78be3f5ccb5caf89d4b495f63005052, ANN research branch only.
Alpha 1 build evidence remains valid in its original scope (213/213 historical,
39/39 focused, 9/9 Windows and 6/6 smoke). The owner screenshot confirms opening,
not inference. No new models, Rust build, converter changes, merge, or Stable.
Free First; cumulative USD 5 ceiling, paid execution requires verified remaining
budget. Source changes require local G01/G02 refresh and remote readback per batch.

## Architectural audit and acceptance
- product_controller.py stores only transient config and last task; chooses AUTO
  by UTF-8 length, explicitly rejects GPU. ann_ui.js hardcodes CPU, drops token
  after launch, has no discovery or restored settings. Configuration checks
  existence before actual admission. alpha_pilot.py extracts pinned archive,
  hashes held model, loads one job per completion, context 256, output <=128,
  uses raw completion (not chat template), nonstreaming. No actual owner inference.
- Model Map provides structural topology for a narrow dense-Llama subset;
  not a measured activation map. ANS-03-RECOVERY.md binds SEARCH to bounded
  plan proposals, Carrier/Ripple to dependency propagation, SPARK/ELRAM to exact
  cache and scheduling, not approximate neuron skipping. Reuse these contracts;
  no false claim that llama.cpp exposes operator control. Rust symbolic engine
  is not a neural decoder. Keep existing backend authoritative.
- PolicyMemory is advisory: current product exports measured observations but
  cannot promote until independently evidenced equivalence, exact identities,
  scope and failure rollback. API is a single-message nonstreaming subset.
- Primary user journey: open -> discover existing runtime/model -> choose role
  -> validate compatibility/admission -> real conversation -> stop/release.
  Independent optional features HOLD with specific remediation.

## Dependency-ordered batches (no new research stages)
A2-01: bounded read-only discovery in explicitly chosen folders, no broad disk
scan or model execution; list actual files, compatibility unknown until validation,
never execute arbitrary binaries. Reuse hardware_discovery OS-only samples.
Tests: empty/inaccessible roots, bounded traversal, reparse exclusion, candidate
selection and no model dispatch. A2-02: private atomic config persistence with
restore/revalidation, explicit runtime identity and provider capabilities; GPU
only with engine allocator budget, actual residency and release. CPU baseline
continues; no unsupported overrides. Tests: stale paths, corrupted config,
no implicit authority, unsupported runtime/device, resource limits.
A2-03: session/history and tokenizer-bounded context using verified chat template,
real incremental stream only if provider supports it; one admitted resident model
with explicit idle timeout, stop/switch/release; cold mode retained until safe.
Tests: context overflow, cancel, disconnect, concurrent requests, state identity.
A2-04: one Navigator execution contract, map identity/progress/diagnostics,
admitted route selection using actual capabilities and measured evidence;
Carrier/SPARK exact bounded traversal/cache only where backend exposes control.
Unknown topology remains HOLD for optimization; no silent approximation.
A2-05: SSD policy store exact scope, measured baseline/adaptive paired trials,
promotion only with independent equivalence and rollback; separate project Brain.
A2-06: five views Chat/Models/Navigator/Performance/Settings; actionable errors,
live actual telemetry (unknown null), authenticated refresh recovery, accessibility
and opt-in Hermes documented subset plus supported multi-message/streaming.
Tests actual UI interaction, API contract/auth, missing dependencies and shutdown.
A2-07: clean source ZIP first; one standard public Windows job only once eligible
(max 30 min, no models, no Rust), EXE/x64 manifest and clean extraction smoke,
durable versioned prerelease and digest readback. Do not overwrite Alpha 1.
Separate ANS-13Q physical gate, owner existing files only; no GPU or performance
claim before actual receipt. No new standalone preflight or repeated prior tests.

Completion: record source/fixture, build/smoke, physical inference, GPU and
adaptive speed as separate states. Report incomplete optional execution paths
without blocking independent work. Roadmap is not a product qualification.
