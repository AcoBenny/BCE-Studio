# ANS-07 remediation — actual GGML native ABI/allocator CPU probe

Owner authorized up to USD 5 GitHub Actions if necessary (2026-12-26). Free first: repository
visibility verified public; standard Windows-2022 runner only, one 12-minute job, no paid
larger runner, no artifact/cache purchases, no merge, no converter changes. Desktop client
still offline. This remediation replaces reliance on a synthetic adapter for the CPU ABI/
small allocator witness. It cannot replace the owner GPU/model qualification.

Pinned upstream runtime-only dependency (not a model or code copied into BCE):
ggml-org/llama.cpp tag b13667, Windows x64 CPU archive, SHA-256
1210d24cd62458225181108ebd71fb80ae58765ff018ebd0865d6577dce6cd91
(official release attestation https://github.com/ggml-org/llama.cpp/attestations/86021922).
Reference release https://github.com/ggml-org/llama.cpp/releases/tag/b13667;
API signatures from https://github.com/ggml-org/llama.cpp/blob/master/ggml/include/ggml-backend.h
(current header, exact pinned header retrieval unavailable; actual pinned exports/calls are
the qualification evidence, not this documentation). Public standard runner pricing:
https://docs.github.com/en/actions/concepts/billing-and-usage.
No source build, Rust recompilation, model download or inference. Only one bounded runtime
archive retrieval (128 MiB compressed; 512 MiB extracted cap). No publication of binaries,
no cache/artifacts. The disposable runner deletes the acquired bundle after use.

Probe loads only verified extracted CPU bundle in a disposable Windows x64 process.
PE library metadata, sha256 of ggml.dll and llama.dll; real C entry points for registry
load, device count/kind/free/total memory (if reported), llama backend init/free, CPU backend
init, allocate/clear/free 1 MiB buffer and backend free. No tensors, graph, model, route
lease, inference or server. This is native ABI and *bounded allocator operation* evidence,
not a model/workload or GPU allocation guarantee. Zero/unknown device memory remains UNKNOWN,
reported free bytes are not actual engine per-model budget. No admission change to ANS-05/07.
Windows x64 is a pinned first artifact, not a hardware limit; other releases/architectures
require their own pinned native evidence. Local CLI requires explicit verified archive and
private work directory; caller/runner cleans extracted files after process exit. SHA check
before native loading; no arbitrary DLL path import. No real provider model loading until
separate authorization. Six new local fixture-only custody/shape tests; actual CI evidence
to be recorded independently. Context7 PARK.

First job 52001157906 (job 160781476763) Windows two native identity tests PASS, host RAM
known/identity visible metadata bound, storage UNKNOWN; runtime archive verified 27,763,086
bytes, native probe HOLD AttributeError (missing export not named in initial receipt),
cleanup PASS. Root cause hypothesis supported by upstream ggml CMake build:
https://github.com/ggml-org/llama.cpp/blob/master/ggml/src/CMakeLists.txt — registry
functions are in ggml.dll, device/allocator functions in ggml-base.dll. Corrected explicit
library-specific bindings, pin/verify third DLL, missing export diagnostics. One materially
changed retry on public runner, no prior Windows identity/host witness replay. Reacquire same
pinned archive only because first disposable VM cleaned it; no model, paid runner, artifact
or inference. Two total source-gated attempts maximum; no unchanged retry.

Corrected job 52001515284 / 160782626068 SUCCESS: exact pinned archive SHA verified
(27,763,086 bytes), Windows x64 actual llama/ggml/ggml-base DLL exports and CPU device
registry; real device-report 17,174,360,064 total and 14,572,056,576 free bytes, 1,048,576
bytes allocated/cleared/freed, backend_free and llama_backend_free returned, cleanup PASS.
No model/tensor/inference, no GPU qualification. See native-cpu-pilot-evidence.json for
redacted exact CI receipt. CPU ABI and bounded allocation blockers closed on this runner;
model/workload/actual owner-host admission remains HOLD. No additional CI attempts.
