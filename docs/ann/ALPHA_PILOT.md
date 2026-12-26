# ANS-11 — product-first actual pilot

**Target:** first real completion followed by confirmed owned-process release,
not another metadata report. Source-only integration until owner test.
First concrete adapter is the exact previously qualified llama.cpp b13667
Windows x64 CPU release, not a laptop profile or claim of universal backend
support. No runtime/model downloads, package installation, CI, Rust build,
conversion or dependency search. The qualified historical runtime archive/model
were deleted from the historical CI runner; this adapter requires an existing
local copy of the exact archive, plus any existing GGUF supported by the exact
Model Map and the runtime. No fabricated evidence for other builds/formats.

## Owner test (one click)

Open the existing ANN branch checkout on Windows with Python 3.12+ already on
PATH. Double-click `docs/ann/ANS-Alpha-Pilot.cmd` and provide:

- Existing `llama-b13667-bin-win-cpu-x64.zip` (the specific archive,
  verified against ANS-07b/c SHA256 1210d24cd62458225181108ebd71fb80ae58765ff018ebd0865d6577dce6cd91).
- Existing local Rapid GGUF file (not necessarily SmolLM2, but exact supported
  structural mapping and runtime loading are mandatory).
- Existing private work/report directory. Type YES to authorize a **single**
  fixed neutral prompt, CPU, context 256, at most four generated tokens.

Alternative command (replace paths; no downloads):

```powershell
python -B docs/ann/alpha_pilot.py --runtime-archive "D:\existing\llama-b13667-bin-win-cpu-x64.zip" --model "D:\models\rapid.gguf" --work-dir "D:\private\bce-test" --authorize-inference
```

Optional `--max-ram-mib` sets an explicit process cap (never above current
Governor host reserve); default uses 2 x file bytes + 512 MiB, a **conservative
bounded pilot cap**, not measured allocation or universal optimization. A
private same verified SSD volume `--policy-dir` enables exact existing measured
strategy lookup; absence or mismatch HOLD for memory only. Do not copy raw reports
into public GitHub. One new JSON report named bce-ann-preflight-*.json uses
the existing create-only digest envelope. CLI prints status/report path and
the neutral response when present. Exit 0 only for
PILOT_COMPLETION_RELEASE_PASS; HOLD exit 2. If archive missing or incompatible,
host/volume identity unknown, model map unknown, process/resource/response
qualification fails, return exact HOLD; no automatic alternative provider or
download. If absent, tell us the actual installed runtime, not start another
generic preflight. Existing authorizations do not imply arbitrary runtime downloads.

## Integration and limits

- Existing held full model/map identities, exact previously qualified runtime
  archive/exe, no new model index; Navigator's selection contract selects
  only Rapid-CPU. Governor receives one exact bounded pilot route; internal
  logical roster aliases same existing file, no Mediu/Complex availability.
  Full macro schedule declared, no neuronal operator skipped or claimed traced.
- Actual host RAM/commit floors and storage identity, exact OS-enforced Job
  commit cap, one process, kill-on-close; process created suspended, assigned
  to Job and checked before first instruction. Model load uses previously
  qualified no-warmup/offline flags. Existing OS Job guard is a pilot safety
  boundary, **not an authenticated general engine allocator or GPU budget**.
  Reserve and revalidate Governor before resume; actual live Job usage and
  remaining host headroom before one inference. No retry/fallback.
- Loopback only, random key/alias; verify listener PID via Windows owner table,
  existing process image witness and model alias. Bound tokenize length, one
  non-streaming completion, validate actual response counts/stop; unknown
  response after POST is HOLD_UNKNOWN_EFFECT, no replay. Only controlled
  owned process is terminated; release requires process wait and job zero.
- Exact prospective measured strategy key and optional PolicyMemory lookup,
  **no policy writes** before independent exact equivalence evidence. Actual
  completion and process memory/time are reported separately; no fake trace,
  speedup or learning claim. The old synthetic Navigator stays intact;
  alpha_pilot is the concrete real execution path sharing its selection and
  existing Governor and PolicyMemory contracts. ANS-12 connects all three
  roles with real strategy measurement and persistent policy only as qualified.

No local owner desktop online at implementation, no existing GGUF/runtime
archive in selected executor workspace. Windows native process creation,
listener ownership, API response compatibility, actual model load, inference,
release and performance are NOT_RUN until owner test. Focused new tests use
fixtures and mocks for orchestration/guards, not real model evidence. Do not
claim product-ready or actual model dispatch based on those tests.
