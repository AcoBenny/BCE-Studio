# Alpha 2.4 | Windows x64 experimental

Extract the entire ZIP into a new local directory. Run BCE-ANN-Alpha24.exe there. The separate EXE is an identical launcher and requires its adjacent files. Both llama.cpp b13667 archives are bundled. No runtime or model download at launch.

1. In Modele select an existing GGUF and save. In Chat select the desired role. AUTO in this package requests Vulkan first. A failed GPU check stops the request. Select CPU explicitly to use CPU. Persistent residency is opt-in. The adaptive budget and actual process counters are separate.
2. In Performanță choose Testează CPU și GPU. This explicitly releases any existing session and authorizes up to four local completions with the same short fixed raw prompt, 32 output limit, selected thread count and fixed context (AUTO means 256 here). CPU and Vulkan are independent trials. Each uses one cold and one resident turn with prompt caching disabled. Stop in Chat to cancel. Unconfirmed release quarantines execution. Missing measurements or blocked trials are not speed results.
3. The displayed REPORT_SHARE.json path is a fresh subdirectory under the workspace work directory. No upload. Contains Job memory including lifetime peaks, OS free VRAM snapshots, estimated KV/placement, backend-reported layers, and Job exit status. TTFT is end-to-end to the first nonempty text chunk including verification and cold load. Rate is predicted tokens divided by completion request wall time including prefill. These are not kernel timings, VRAM high-water marks or proof of numerical parity. No prompt, response, private paths or GGUF content in this export.

Vulkan requires the A24-03 prerequisites below. Windows build smoke does not qualify physical inference. Hermes remains CPU. Earlier release instructions follow.

# BCE Adaptive Neural Navigator — experimental Alpha

Start BCE-ANN-Alpha23.exe for Alpha 2.3, BCE-ANN-Alpha22.exe for Alpha 2.2, BCE-ANN-Alpha21.exe for Alpha 2.1, BCE-ANN-Alpha2.exe for Alpha 2 (BCE-ANN-Alpha.exe for historical Alpha 1), or Start_BCE_ANN.cmd, from the extracted portable folder. The source-only fallback requires existing Python 3.12; Windows package includes a private Python runtime. The app opens a private localhost browser session; use its Close button for controlled shutdown.

1. Alpha 2.2 and 2.1 include the exact CPU engine and verifies package-relative runtime identity automatically. Select one or more existing GGUF paths; no model download. Manual pinned ZIP import is advanced recovery only. Older Alpha 2 packages still require the owner archive. Incompatible archives/models remain HOLD.
2. Select manual Rapid/Mediu/Complex, automatic bounded UTF-8 length heuristic, or hybrid with allowed roles. No silent fallback. Submit local prompt (max 12000 UTF-8 bytes, actual token limit verified by native tokenizer; Alpha 2.2 profiles 256–4096 context, max completion 2048 and at most half the selected context). One selected model per cold execution; contextual chat is described below. Each completion or failure is followed by controlled release; Stop requests termination of only the owned job. During hashing/load, stop may wait for a bounded phase or file verification. If release is uncertain, controller refuses more requests.
3. Actual CPU inference on Windows, GPU and performance are not certified by source/mock tests or a no-model Windows smoke. GPU remains explicitly HOLD until actual engine-level admission. The OS Job cap is not an engine allocator budget. Optional same-scope SSD Policy Memory lookup and bounded measured observations, no policy promotion without independent equivalent evidence. No raw prompt/response, paths or model payload exported by observation.
4. Opt-in Hermes-compatible subset: run the launcher with --api-token-file ABSOLUTE_NEW_PRIVATE_FILE (and optionally --port PORT --no-browser). The file contains localhost base_url and bearer token; keep private. GET /v1/models lists configured roles, not admitted models. POST /v1/chat/completions supports the bounded text subset described below. No tools. Actual Hermes integration on owner remains untested. Native service APIs: GET /api/status, POST /api/config, /api/generate, /api/stop, /api/shutdown. All mutation/API routes require same-loopback Host and session bearer; no public binding.
5. On missing/unsupported runtime, model, resources, or identity, the app returns HOLD, not a fabricated answer. App can open without model. UI diagnostics distinguish configuration from physical admission. No model conversion or modification.

Source/build package provenance in manifest. Alpha 2.2 and 2.1 ship pinned llama.cpp b13667 CPU archive and MIT/LLVM notices; no network on launch. Historical packages do not ship the engine. Python's included license applies to bundled CPython; original repository source remains under its existing terms. Experimental personal test, no Stable promotion.

## Alpha 2 development: configuration and discovery
Use the explicit local folder scan to select GGUF/runtime candidates; unsupported runtime stays HOLD. OS hardware metadata is separate from engine admission. On Windows configuration is saved in the current user's LOCALAPPDATA/BCE-ANN/settings.json, outside the package. Existing paths are revalidated on startup; no auto load or inference. Use --session-only to disable persistence. Browser reload retains the current tab session token only; new server launch uses a new token. GPU admission and alternative runtime binaries are not yet implemented. Alpha 2.2 and 2.1 use automatic private work/policy folders below the profile app directory (temporary for session-only); legacy custom paths are left untouched, not moved or deleted. AUTO device chooses the CPU candidate and explicitly reports GPU HOLD. A single configured model is used in AUTO role mode.

## Alpha 2 source candidate: chat, provider and map
The five views are Chat, Models, Navigator, Performance and Settings. Settings can
check exact CPU archive identity without loading it. This is not admission; every
execution independently verifies runtime/model, reserves resources and confirms owned Job exit.
A single-file parsed GGUF with unknown structural topology can use a distinct opaque
full-model CPU route: the pinned backend owns all computation, no tensor pruning or
adaptive operator claim. Sharded/invalid GGUF remains HOLD. Runtime compatibility is
determined at actual load, not inferred from architecture.

Chat accepts up to 17 alternating text messages (optional initial system, last user),
12000 aggregate UTF-8 bytes. The browser keeps successful turns in tab memory only.
Clear conversation to reset; no hidden truncation. Native /apply-template requires a
model-declared chat template; its result is tokenized with special-token handling and
the exact tokens are submitted, subject to the admitted context/output limits (legacy API default 256/128).
Raw completion remains explicit and independent. Native SSE is opt-in; incomplete or
invalid streams fail closed, partial text is not retained as a completed turn.
Only a validated completion plus confirmed release is final. No resident model yet.
The UI polls actual accumulated native deltas; no synthetic token splitting.

Hermes opt-in POST /v1/chat/completions now supports the same bounded multi-message
text contract, stream true/false, and sends actual observed deltas as SSE.
No tools, system prompt persistence, external endpoint, or undocumented compatibility
claim. On streaming disconnect only the matching owned task is stopped.
GET /api/provider and POST /api/map (configured role only) return identity/header
diagnostics, not admission. Carrier/SPARK remain HOLD without real backend operator
control; measured SSD observations remain advisory, separate from policy promotion.
The native chat/stream paths require owner physical qualification of the pinned runtime.

SSD observations now feed bounded read-only historical statistics for the exact measured strategy/model/map/runtime/host/volume/role. No equivalence, promotion, adaptive speed or routing authority is inferred from historical medians.

## Alpha 2.2 owner acceptance
Configure the existing GGUF, select AUTO context and send one short message. The app reports VERIFYING, ADMISSION, LOADING, TOKENIZING, GENERATING and RELEASING, or a specific HOLD in the chat and Performance panel. The requested profile is not a guarantee: actual model metadata, OS RAM/commit floors, enforced Job cap and native tokenization gate it. AUTO picks one profile before loading; no retries or truncation. Unknown SSD/HDD classification alone no longer blocks scoped CPU cold execution when real model/work volume identities and all resource limits are verified. Separate SSD policy identity failure cannot block CPU. The smaller trial Job cap is an enforced ceiling, not a measured model allocator estimate. GPU, physical response and backend performance are unqualified until observed on the owner's existing model.

## Alpha 2.3 owner feedback
Startup cap now leaves an additional 256 MiB cushion above the unchanged OS RAM/commit floors; the selected cap is still a trial ceiling, not a measured allocator requirement. A failed reservation/revalidation reports the exact gate and reason (e.g. RAM/commit/storage/identity), latest measured headroom and release. No retry or inference if fit fails. Live activity uses actual bytes hashed, phase and elapsed time, OS CPU/RAM samples, owned process working set where available and OS-only VRAM observed during admission. No real-time token count inferred from text fragments; throughput is reported only after genuine completion. The visible activity pulse means unresolved request, not proof of neural thinking. Optional explicit native reasoning_summary is displayed only if returned, never invented. Model-free tests do not establish physical support for Gemma 4 or GPU.

## A24-01 | Optional persistent CPU session (source only)

The chat form opts in per request via POST /api/generate with persistent=true.
Omission or false uses the original cold route. The OpenAI-style endpoint remains cold.
A successful session turn returns SESSION_COMPLETION_RESIDENT, not release proof.
The controller owns one local CPU Job and one serial turn at a time. Stop, shutdown,
reconfiguration, incompatible role/context/threads, or 90 seconds idle trigger disposal.
Unconfirmed exit quarantines the controller. Never retry a failed turn automatically.
AUTO reuses the originally admitted context. Select a larger explicit context to switch.
Each turn still tokenizes, validates headroom and the owned process, and fully verifies
the held model and runtime. Model changes are detected on use, not by an idle file watcher.
No prompt cache reuse. No warm policy promotion. Session results report load_kind,
turn, load_ms (zero on reuse), turn_ms (including verification), and completion wall_us.
The historical Alpha 2.3 ZIP does not include this change.

Windows acceptance pending: two authorized short turns on the same local GGUF,
same fixed context and threads. Compare COLD #1 and WARM #2, observe process identity,
RAM and elapsed times, then stop and confirm OWNED_JOB_EXIT. Never modify a live model.

## A24-02 | Adaptive CPU admission (source only)

The product route, including AUTO and A24-01 sessions, uses a numeric GGUF
geometry read from the held model descriptor. No new model format, converter,
or runtime. This estimate applies only to the pinned b13667 CPU route with one
sequence and default FP16 K/V. GPU and hybrid routes need their own estimates.

For llama, qwen2, qwen2moe, qwen3, qwen3moe and gemma4 with usable geometry:
KV bytes = context * block_count * max(KV heads per layer) * (K width + V width) * 2.
Use explicit widths, otherwise embedding / attention heads for uniform non-Gemma
geometry. For Gemma 4 require explicit full and sliding widths, use the larger,
and grant no savings for shared layers or sliding windows. This is a conservative
KV payload estimate, not a bound on total native memory. Incomplete geometry or
other architectures retain the Alpha 2.3 context reserve, with estimated_kv_bytes
null. The fallback is a trial policy, not proof the model will fit.

Minimum trial = model file bytes + 512 MiB runtime allowance + context reserve,
rounded up to MiB. Preferred adds another model file size. The cap remains
bounded by the smaller current RAM and commit margin after OS floors and the
256 MiB startup cushion. Windows Job constraints, admission rechecks, and
remaining live headroom checks still apply. The session keeps its admitted cap.
Warm diagnostics preserve the initial budget separately from fresh live samples.
Private commit is process-wide. It cannot establish the KV allocation alone.

Backend references at ggml-org/llama.cpp tag b13667: common/common.h (cache
types), src/llama-model.cpp (width defaults), src/models/gemma4.cpp and
src/llama-arch.cpp (SWA and sharing metadata). No cache precision override.

## A24-03 | Windows x64 RTX 3070 GPU-first (source only)

Use the source UI after normal model/work/CPU configuration. In Chat select RTX 3070 and enter the absolute local path to [llama-b13667-bin-win-vulkan-x64.zip](https://github.com/ggml-org/llama.cpp/releases/download/b13667/llama-b13667-bin-win-vulkan-x64.zip). The runtime is not bundled or fetched automatically. Equivalent local /api/generate fields in addition to the normal request are "device":"GPU" and "gpu_archive":"C:\\runtime\\llama-b13667-bin-win-vulkan-x64.zip". AUTO with ZIP takes this same path. AUTO without ZIP selects CPU explicitly in telemetry. No CPU retry on a failed GPU request. Hermes and the standalone CPU pilot are unchanged.

Requires one NVIDIA RTX 3070 (desktop or Laptop GPU), 8 GiB class, nvidia-smi reporting compute capability 8.6, Vulkan driver and a matching engine adapter with usable free-memory data. Intel memory is excluded. No CUDA kernel qualification. Pinned ZIP, server and Vulkan DLL identities are checked. The model-free device listing runs separately before the Job-protected model load. Use trusted local scratch storage for temporary server logs.

The cold plan takes the smaller of Vulkan and OS free VRAM, reserves 1 GiB plus 768 MiB workspace, then assigns the largest fitting trailing group of whole transformer blocks including estimated FP16 KV. Input/output stay on CPU. Host admission accounts for remaining weights and KV, 512 MiB staging and 512 MiB workspace under existing RAM/commit floors and Job cap. Unknown KV geometry or no fitting block stops admission. No pruning, KV compression or speculative draft. The layer schedule is a placement request, not per-kernel proof.

Before the first prompt BCE requires engine startup evidence for the selected device, exact layer count and a positive model buffer covering at least 95% of estimated GPU weights. OS free VRAM is sampled across turns, not hard-limited by Windows Job. Release and restart to replan. No mid-turn migration. Verify on Windows with a local GGUF before claiming throughput or capacity. Inspect diagnostics.budget.layout, diagnostics.offload and OS readings separately. Stop the session and verify resource release.
