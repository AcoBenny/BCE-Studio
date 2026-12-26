# BCE Adaptive Neural Navigator — research checkpoint
Date: 2026-12-26
Base converter commit: e1ce2560950a6a346970044131f37798bcef229a
Scope: separate research branch; no converter changes, merge, paid CI or model downloads.
## Product hypothesis
BCE becomes a local adaptive interface for three selectable AI models (fast, medium, complex), with automatic, manual and hybrid controls, Hermes integration, hardware-aware scheduling and persistent learning without mandatory GGUF conversion. Original weights remain unchanged initially.
Target: Windows native, RTX 3070 8 GiB, i7-12700H, 16 GiB RAM; target overhead below 1 GiB excluding model memory, not measured.
## Architecture
Structural map: GGUF metadata, tensor identities, operators and dependencies; behavioral map: measured activation/use patterns and task outcomes; hardware map: CPU/GPU/SSD placement, latency, memory and context limits. Separate model fingerprint, runtime version and hardware identity. Rust coordinator, existing inference backend first. Cells, Carrier, Ripple, SPARK, ELRAM, Second Brain and Main Brain are candidate reuse, not verified compatibility. Learn from telemetry, validate changes against baseline, persist successful policies and rollback failures. Dense transformer operations cannot be skipped arbitrarily.
## ANS research
ANS-01 original engine recovery: incomplete; inspect Rust Native, Python Reference/Hybrid and original contracts.
ANS-02 initial literature leads (not independently revalidated in this checkpoint):
- https://github.com/arya51-ai/ignis : GGUF graph/IR and memory planning; ARM kernels not direct Windows CUDA solution.
- https://github.com/garrytan/gbrain : persistent typed graph, Rust direction; verify maturity.
- https://docs.rs/crate/gbrain/latest : separate Rust memory candidate; verify identity.
- https://github.com/huggingface/candle : Rust tensor/CUDA backend.
- https://github.com/FMInference/FlexGen : heterogeneous placement, batch throughput caveat.
- https://arxiv.org/abs/2312.12456 : PowerInfer hot/cold neurons and predictors; model-dependent sparsity, no universal speedup.
- https://github.com/EricLBuehler/mistral.rs : Rust inference candidate.
- https://github.com/ggml-org/llama.cpp : baseline, offload and cache; verify exact features.
ANS-03 next: compare actual algorithms and BCE source; distinguish exact scheduling from approximate neural execution.
ANS-04 persistent adaptive memory; ANS-05 hardware governor; ANS-06 three-model routing; ANS-07 manual/auto/hybrid interface; ANS-08 Hermes and benchmarks.
## Project memory GMM + GBrain-inspired proposal
Keep Graphify G01/G02 as code graph (macro modules/dependencies, micro symbols/calls). Add a separate compact decision/evidence ledger, not another full code index. Store research decisions, rejected hypotheses, evidence URLs, source commit, next action, blockers and benchmark status. Retrieval: checkpoint first, macro impact next, micro only on demand; invalidate stale source references. Runtime model maps are separate from project memory. Evaluate existing UPI before adding dependencies. Compare Graphify-only vs hybrid on retrieval accuracy, bytes/tokens, latency, update cost and stale evidence detection. No claim of installed GBrain or refreshed Graphify until actual execution and receipt. After each code batch require G01/G02 freshness or explicit NOT_RUN; documentation-only checkpoint does not certify inherited graph freshness.
## Recovery
Read this file first, then original converter checkpoint at pinned base only as needed. Next action ANS-03 read-only. No tests or benchmarks executed. No runtime implementation yet.
