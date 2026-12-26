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
