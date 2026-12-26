# ANS-07b — bounded actual model load/resource/release pilot

Owner authorization 2026-12-26: exactly one open-source small model acquisition, maximum
150,000,000 bytes, no token generation. Reuse Windows x64 CPU ABI/allocator PASS (run
52001515284) and pinned llama.cpp b13667 archive; no ABI/allocator replay. Universal
hardware policy retained; x64 CPU Windows is the first qualified artifact only.
SmolLM2-135M-Instruct Q8_0, Apache-2.0, model card
https://huggingface.co/lmstudio-community/SmolLM2-135M-Instruct-GGUF ;
original https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct .
Exact GGUF revision 91e94c6d3178482531fc34c5532744446f584317, file
SmolLM2-135M-Instruct-Q8_0.gguf, SHA-256
40f7094960b6ede829145d102ca79451b364b27d9d8694d4406e002024cff357 .
Q8_0 geometry is already supported in C13/Model Map. Actual parser/topology status must
be checked; unknown geometry or invalid data fails closed. No alternate model.

One source-bound public standard Windows-2022 job, 12-minute limit; no reruns, larger
runner, model cache, artifacts, paid fallback, converter modifications or Rust build.
Runtime zip bounded and verified by existing native probe. Model download one request
with redirects and byte cap; no retries; exact revision, SHA and size verified.
Only disposable runner storage, deleted after process exit regardless of test outcome.
No model bytes, credentials or logs committed.

Probe: verify C13 full fingerprint and map, exact server PE and held file identity;
verify flags via --help. Measure real Windows free physical/commit memory and apply
existing COG004 engine margins. Use one owned CPU-only llama-server process, bounded
2 GiB Windows Job Object process/job commit cap and one-process limit, immediate job
assignment after launch; 256-token context, mmap/warmup/web UI disabled, offline,
random loopback port and ephemeral API key. Only fixed GET /health, /v1/models,
/metrics metadata; no prompt, embeddings, sampling, decode or inference calls.
Record readiness, exact alias and source/runtime identities, Windows private bytes and
working set/peaks, host memory before/loaded/after, and exposed zero token counters if
available (otherwise NOT_EXPOSED). No invented engine budget. On exit verify owned Job
active process count zero; graceful signal or controlled Job termination, kill-on-close.
Process exit releases process-owned RAM and handles; no claim of explicit llama_model_free,
exact restoration of shared host available memory, GPU release or workload performance.
Cleanup verifies disposable stage absent. No route lease or execution authority.
Separate physical owner host and actual inference workload remain HOLD; no policy learning
from this load-only observation. Context7 PARK.

## First actual acquisition and material correction
Job 52003409055 / 160788716792: runtime archive verified 27,763,086 bytes; exact
GGUF verified 144,811,072 bytes (below 150 MB). Seven local/Windows guard checks PASS;
C13 full fingerprint/map and runtime PE preflight reached successfully, then stopped at
HOLD_RUNTIME_OPTIONS before server launch. Model load/resource/release NOT_RUN;
zero dispatches, cleanup PASS. No model bytes remain. No replay or second model download.

Root cause from exact pinned source, not latest documentation:
https://github.com/ggml-org/llama.cpp/blob/b13667/common/arg.cpp and
https://github.com/ggml-org/llama.cpp/blob/b13667/tools/server/README.md .
The b13667 parser exposes load-mode rather than the old no-mmap option. Correct explicit
load mode = none, lazy mode = off, fit = off, no UI, no warmup, offline; exact option
tokens (not substring matches), named missing option HOLD. Check corrected actual
binary using help and parser-only version exit (pinned source calls exit(0) inside
version argument handler). Eight focused guard tests PASS locally. A separate one-shot
public standard 7 minute diagnostic acquires only same runtime archive, no model,
no allocator or physical load replay. Future authorized model qualification must run
this runtime preflight before model acquisition; original one-shot remains inert.

Corrected options-only run 52003731553 / job 160789759627 SUCCESS. Eight focused
Windows checks PASS; exact archive verified, binary SHA-256
9bffa472725bde2de0cf2935dfbef978aa3a49e7f10c68093680f90bdae0dd81;
all required exact option names present and corrected values accepted by parser-only
version exit, cleanup PASS. No model downloads/loads in second job, no inference.
Verified root blocker closed; real model load/resource and process release remain
NOT_RUN, requiring new authorization after first authorized acquisition was deleted.
Actual evidence: real-model-resource-evidence.json. Standard public runner compute
expected free; account billing ledger not verified, no paid fallback or artifact purchases.

## ANS-07c — owner-authorized actual load/release continuation
Anchor 0a7e3ca874b498aa5a679ce0bf274220712a8588. Exactly one new download of unchanged
SmolLM2 Q8_0 (144811072 bytes, same revision and SHA) authorized only after actual
preflight PASS. One source+parent-gated standard public Windows-2022 job, 12-minute
limit, no rerun, no paid fallback/model artifact/cache. Reuse earlier ABI, allocator,
option evidence; no replay. Strengthened actual pre-download guard: pin previously
observed server SHA, require COG004 engine RAM/commit reserve, use existing WinJob to
assign one inert Python child and verify 2 GiB limit and active process count 1 then 0
after owned termination. This checks runner Job Object support, not model residency
or inference. Two newly focused local guard checks PASS. Exact runtime options parser
and host guard must both PASS on actual runner before the single pinned GGUF download.
Existing load probe revalidates runtime/model identity and live host reserve before
actual launch. No change to model architecture, Governor admission, CPU/GPU policy or
converter. No warmup, tokenization requests, inference, prompt/embedding/completion.
No claim of model-free API or host-wide exact memory restoration. Report real readiness,
process private bytes/working set/peaks, host samples and owned process release
if achieved; cleanup always; actual owner-host/workload/GPU remain HOLD. Context7 PARK.

### ANS-07c actual Windows evidence — scoped load-only PASS
Source 8ccd6dc4df36e5379a35ad957c1ddfc9271f6434, run 52004655717 / job 160792702757 SUCCESS.
Pre-acquisition corrected b13667 runtime options PASS (exact same verified archive
and server SHA); real Windows Job Object containment/host reserve PASS with owned
inert child released, 2/2 new focused guards PASS local and Windows.
Only then downloaded one exact GGUF 144811072 bytes, SHA verified. Real CPU server
ready in 547 ms. Model metadata: llama architecture, 134515008 parameters, 576
embedding width, 8192 training context, 49152 vocabulary, 272 tensors; full exact
model/map identity verified, map SHA
2373d0e22e960549867727252c139fd9fc81a5d1b453a3b4ecaad8ff107dce8f.
Runtime process image match. Live private bytes 233754624; working set 189591552;
peak process commit 233762816; peak job commit after release 233811968 (2 GiB
limit); one active process while ready. Host physical available before/loaded/after:
14615814144 / 14430040064 / 14609555456 bytes; system commit used
2376503296 / 2611548160 / 2378739712 bytes. Host figures are shared snapshots,
not exact attributable allocations. Zero prompt and predicted token counters,
no inference requests/dispatches, warmup disabled, no GPU layers. CTRL_BREAK_EXIT,
process exit code 0 and zero active owned Job processes; complete process-scoped
release, no explicit llama_model_free witness. Disposable stage absent PASS,
model/runtime removed. Evidence file real-model-load-release-evidence.json.

Important separation: Model Map fingerprint/tensor inspection PASS, but macro_nodes=0,
HOLD_LLAMA_VARIANT. Current _topology intentionally refuses unknown llama.* fields or
non-llama/general/tokenizer metadata prefixes; exact offending field not retained in
receipt. Do not waive this gate or claim neural macro map or workload admission.
The actual model load pilot was isolated independent evidence, not Governor lease.
ANS-07b/c load-only scope DONE; ANS-07 actual owner-host/engine workload/GPU still HOLD.
Next ANS-08 targeted metadata/variant mapping with no replay, no new model download
without authorization, no inference. Public standard runner cost expected USD 0;
no paid fallback; actual billing dashboard not independently verified. Context7 PARK.
