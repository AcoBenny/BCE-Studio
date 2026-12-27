# Alpha 2.2 — owner physical feedback, usable conversation first (AGP)
Base 8561c44f7c9a3bebf735e94b49c7c84c96e4c0b6; ANN branch only.
Owner screenshots 2026-12-27: Alpha 2.1 opens and configured Rapid Gemma 4 E2B
GGUF (2,841,481,184 bytes, 541 tensors, gemma4). CPU archive/server identities
match the existing pin, AUTO selects the sole configured role. Request
"salut, cine esti?" reaches BUSY with max 128, then HOLD_HOST_OR_VOLUME_IDENTITY;
release NOT_STARTED and telemetry empty. No model execution confirmed. No
private paths, raw host identifiers, or screenshots committed. Preserve A21-04
Windows build 5/5 + model-free smoke 13/13 in its actual scope.

## Confirmed defects and evidence boundaries
- P0: alpha_pilot.run_pilot checks the model parent volume, not the work/policy
  volume from the UI. Before WinJob creation it requires a digest of complete
  host inventory, volume identity and SSD/HDD medium simultaneously.
  hardware_discovery.WindowsProbe uses CIM/registry plus Get-Volume,
  Get-Partition/Get-Disk and exact physical disk UniqueId association; full
  identity also requires NVIDIA telemetry if NVIDIA detected. Any missing
  field or UNKNOWN medium can cause the same HOLD. The screenshot does not
  identify which field failed. hardware_governor.fit_route also rejects
  unknown medium, so changing only the first guard is insufficient.
- P0: after identity correction, conservative cold Job cap may still fail.
  job_cap requests 2*model bytes+512 MiB rounded (5932 MiB for observed file)
  plus existing RAM/commit floors; earlier owner screenshot ~6102 MiB free
  is historical, not the current sample. Do not promise fit or lower floors
  arbitrarily. Existing native CPU load uses no mmap, no lazy, 2 threads,
  cold load/release each request. Backend support for exact gemma4 model is
  still unverified; model header/shapes are not evidence of runtime support.
- P1: ann_ui.html max 128 hardcoded; CompletionRequest.workload enforces
  same; real_model_probe.CONTEXT=256 and LOAD_FLAGS bind runtime context.
  Context 256 includes prompt/template/history/output and 16-token reserve.
  product_chat caps 17 messages/12000 bytes, native template 32768 bytes,
  completion text 4096 characters and stream 1 MiB. Increasing only HTML
  would not work. Existing CPU pilot fixtures must retain original bounds.
- P1: static empty-chat hint persists after config/user message; UI presents
  status strings without phase or remedy, device control width clips text.
  Role 'neadmis' and BUSY are not proof of loading; no real inference and no
  metrics. GPU explicit HOLD intentional, missing provider implementation.
- P2: model_map._topology recognizes only dense llama; Gemma 4 header-only
  HOLD_ARCHITECTURE with zero macro nodes. execution_model already constructs
  exact opaque full-model CPU scope for valid single-file unknown topology.
  This is not a GPU/adaptive operator map. Carrier/SPARK no operator control.
  Policy Memory null and Hermes no dispatch are consequences before admission.

## Implementation order and objective gates
### A22-01 — CPU admission and first-response blocker (P0)
1. Split error into host, model volume ID, storage medium, RAM/commit,
   runtime/model support; emit privacy-preserving field presence and measured
   budget diagnostics. Use native Windows volume GUID/serial/path APIs and
   actual resolved model/work/policy volumes; no drive-letter fake hash.
   CPU-scoped identity binds actual immutable host/CPU/volume resources and
   does not require GPU telemetry; separate from full GPU/policy identity.
2. Keep held model/runtime digest and process identity, Job cap, actual RAM/
   commit and storage free/lease/release. Unknown medium alone may permit
   clearly scoped cold CPU execution only when actual volume identity and
   measured resources suffice; adjust Governor/Router contract together,
   no generic bypass. Policy/SSD adaptation remain HOLD until separately
   verified. Reassess conservative cap using backend measured/worst-case
   context and allocator bounds, not file size alone; fail safe if no fit.
3. Reuse existing opaque route for valid single-file Gemma 4, obtain runtime
   compatibility from pinned engine actual model load and health. Owner
   existing small compatible model only, one short bounded dispatch after
   explicit admission, real response, cancel/exit and resource release. If
   no owner environment, provide automated diagnostic/receipt; no fabricated
   test or model download. Test UNKNOWN medium with valid/missing volume,
   NVIDIA telemetry absent CPU vs GPU, separate volumes, headroom and no
   dispatch on missing critical identity. One first genuine reply is goal.

### A22-02 — application context, token budgets and actionable UI (P1)
1. Separate legacy pilot flags from product-configurable context/output/
   threads. Derive offered bounds from model metadata, actual allocator/
   memory budget, OS headroom and provider capability, not a hardcoded 4000
   promise. Start conservative usable profiles (e.g. 512/1024/2048/4096
   context where admitted), explicit prompt+history+template+output reserve;
   no silent truncation. Wire through runtime, request, Governor identity,
   SSE and response byte limits; test boundary and cancel.
2. Browser shows effective context and max output, admission phase,
   model identity and precise reason/next action, progress during verify/
   load/generate/release; error inside chat, remove stale placeholder after
   config/user message, device selector fits, honest labels for candidate
   versus admitted. Use real metrics only and preserve partial stream safety.
3. Test actual UI interaction/HTTP, single-role, history, bounds and
   shutdown; no re-running unrelated past test suite. CPU actual inference
   and performance separately measured, no resident reuse claim.

### A22-03 — independently qualified GPU and adaptive features (P1/P2)
- Reuse existing provider only if trusted concrete GPU runtime exists,
  verify ABI, driver/device, actual dedicated VRAM, allocator budget,
  partial/offload and release. Engine-only acquisition requires separate
  permission if missing; no GPU pretend/fallback. CPU release independent.
- Gemma 4 structural map only with proven architecture metadata/dependency
  contract and verified native operator access; no invented nodes. Keep
  opaque full-model execution independent. Carrier/SPARK and SSD policy
  observations remain HOLD where evidence missing.
- Owner physical qualification with existing models and real telemetry;
  no performance claims until measured and paired equivalence for scaling.

### A22-04 — versioned Windows recovery delivery
A22-01/02 source milestone first, then Windows x64 portable with already
pinned CPU/CPython bundle, exact manifest, checksum, clean folder startup
and model-free smoke with regression for confirmed owner error. One standard
Windows job only after explicit authorization and remaining budget check;
Free First, existing cumulative USD 5 ceiling. Durable prerelease, no Stable.
A22-03 advanced GPU/map/physical gates do not block independently usable
CPU package. Do not call model-free smoke actual inference qualification.

## Exclusions
Planning only now. No model/runtime acquisition, no CI, no Rust rebuild,
converter changes, merge or Stable, no broad research/replay. Product First,
Anti-Loop, PARK-SKIP-CONTINUE, local Graphify G01/G02 sync after code changes;
Brain, Mission Control, checkpoint and GitHub readback each batch.
