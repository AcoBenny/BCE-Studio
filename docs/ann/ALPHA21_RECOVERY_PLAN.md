# Alpha 2.1 — One-Click runtime and usability recovery (AGP)
Base: 45263cc6bf3851f0ce334c917cd6d67335f09d8d; ANN branch only.
Owner report: Alpha 2 opens, detects an existing 4B GGUF and NVIDIA RTX 3070,
but asks for a llama.cpp CPU ZIP. No owner inference receipt. Keep 9/9 Windows
focused and 9/9 clean model-free smoke evidence within original scope.

## Confirmed causes and priority
- P0: package_alpha.py ships CPython but omits inference runtime. ann_ui.html
  requires archive and product_controller.py requires existing ZIP; discovery
  accepts only pinned name as candidate, actual hash checked by native probe.
  Current package is app-portable, not inference-self-contained.
- P0: ann_ui.js hardcodes CPU, controller rejects other devices. GPU visible
  through OS telemetry is not admission. Existing GPU allocation/residency/release
  and adaptive operator controls remain HOLD, not completed features.
- P1: discovery assigns scan root as private workspace; model directory and
  app data must be distinct. Example paths appear in optional role fields.
  Scan, assign, configure and verify actions are unnecessarily fragmented.
  Storage UNKNOWN is visible; actual cause on owner volume not yet proven.
- P1: no model admission or genuine generation demonstrated by opening UI;
  current cold chat and streaming contract, policy observations and Hermes
  subset must be retained, not recertified via repeated synthetic preflights.

## Ordered implementation
### A21-01 — trusted runtime custody and automatic bootstrap (P0)
Reuse pinned CPU b13667 archive and server digest from ggml_native_probe.py /
real_model_probe.py. Search existing project custody first, no arbitrary
executables or whole-disk scans. If absent, require owner authorization for
one exact upstream engine-only acquisition, NOT a model; verify existing pin,
license/redistribution terms, archive safe extraction, DLL/server identity and
manifest. Bundle verified runtime (archive initially to reuse existing held
extraction path) in portable package; resolve relative to trusted app root,
not CWD. Manual import only advanced recovery. No runtime network on launch.
Tests: clean package without manual ZIP input; tampered/missing/moved runtime
fails with exact diagnostic; model-free launch must not dispatch.

### A21-02 — configuration and Web-First UX (P0/P1, parallel-safe)
Default private local app workspace and policy subdirectory, not model folder;
create only app-owned paths, preserve existing data, migrate settings explicitly
and validate ownership. Model scan rooted in user-selected directory, safe
folder picker or clearly labeled absolute path fallback; one-click role
assignment, one model sufficient, other roles clearly unconfigured. Show
separate found/compatible/admitted status, real runtime identity, precise
actionable errors and persistent settings after restart. Storage detection
against actual workspace/policy volume; UNKNOWN only holds SSD-specific policy,
not independent chat. Tests: one-model configuration, empty optional roles,
restart, unsafe paths, no writes into models, storage unavailable, real UI.

### A21-03 — real provider admission and local chat (P0/P1)
Retain exact CPU route; add trusted concrete GPU provider only when available
and provenance/ABI/allocator budget/actual residency/release validated. Device
selection explicit AUTO/CPU/GPU, never silently change requested device;
GPU-first AUTO only after real admission, CPU available independently.
Use measured RAM/VRAM with context/KV/allocator overhead, not model file size
alone. Existing model only: one bounded real local generation, native template/
stream if supported, stop/cancel/release and diagnostic; no fake answers. Hold
only unavailable routes and expose reason. Preserve existing exact policy and
Hermes contract; test localhost with owner model when admitted. No claim of
residency reuse, Carrier/SPARK control or speed without separate evidence.

### A21-04 — portable Alpha 2.1 release
Build versioned Windows x64 EXE/ZIP with trusted CPU runtime and all required
deps, SHA256, licenses, automatic diagnostics; optional GPU runtime package
only if verified. Clean extraction with no manual ZIP or Python requirement,
model absent, genuine UI interaction, configuration restart, shutdown/release,
tamper check. Preserve prior release. Physical owner model qualification remains
separate, but model-free smoke alone cannot claim inference qualification.
One standard public Windows job max 30 minutes only after separate authorization
and budget verification; Free First cumulative USD 5 ceiling. Durable verified
release and exact receipt, BUILD_HOLD if missing mandatory runtime custody.

## Scope / risks
No new research, replay, model downloads, Rust rebuild, converter edits,
merge, Stable, hidden runtime downloads or paid jobs without approval.
Use Product First / Anti-Loop / PARK-SKIP-CONTINUE; local Graphify G01/G02
sync after code batches, Brain/Mission Control/checkpoint and GitHub readback.
Independent GPU absence does not block CPU release; mandatory CPU runtime
absence does block claim of self-contained inference package. Actual owner
hardware tests require owner access or exact automated local diagnostic.
