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

## ANS-M01 — 2026-12-26 — documentary decision / implementation NOT_RUN
Observed inherited converter checkpoint at ANN base: AR11.2 G01 654 files, G02 790 files, 2 parsed/788 reused; graph-only commit 05e6cf1cb2357877749e56526e0f6419647ab4fe, job 51925987518, shared graph digest 7ad3f8da66b9ceac81cdb054d605e04051a47915eebf4a69536e0fe2c47f6291. Historical receipt, not a new ANN freshness verification. Converter custody audit also reports matching inventories. No code change this batch.
Decision: reuse existing GMM and UPI contracts; Git-native compact typed decision ledger, no new dependency or duplicate code index. GBrain inspiration only. UPI implementation/source not independently inspected this batch; adapter compatibility HOLD. Second Brain/Rust Native reuse conditional on source contract review, not mandatory.
Evidence and comparison:
- https://github.com/graphify-labs/graphify : deterministic local AST, extracted/inferred edges, incremental updates; semantic documents may require model calls. Macro/micro are BCE layers; retain pinned existing version, not automatic upgrade. Dynamic calls remain uncertain.
- https://github.com/garrytan/gbrain/blob/master/README.md : local PGLite keyword+typed graph without keys; supported self-host prerequisites macOS/Linux Bun; vector mode optional keys. https://github.com/garrytan/gbrain/blob/master/docs/architecture/rust-roadmap.md : native Rust still under development; no production cutover. PARK full install for Windows and redundant storage.
- https://github.com/rusqlite/rusqlite and https://sqlite.org/lang_with.html : embedded SQLite Rust binding and recursive graph traversal; preferred optional local cache if measured need, FTS5 availability to verify. Git text remains canonical; no committed DB.
- https://docs.rs/redb/latest/redb/ : pure Rust transactional KV, crash-safe design; would require custom search and edge indexing. PARK unless workload warrants.
- https://docs.rs/sqlite-graph/latest/sqlite_graph/struct.Graph.html : candidate graph/FTS wrapper; maturity, licensing and Windows build unverified; PARK.
Plan M02a: inspect exact GMM and UPI schemas/paths; implement minimal Git text ledger and manifest with stable IDs, type (decision/evidence/hypothesis/rejection/blocker), status, summary, source commit/path/line or URL, supersedes, related IDs; one canonical record, checkpoint references IDs only. No secret/private logs. Deterministic read-only retrieval: checkpoint -> relevant ledger -> macro -> micro -> exact source; budget cap, explicit missing/stale state, no silent fallback. Git diff identifies changed/deleted/renamed paths; invalidate affected evidence and reverse dependencies, reconcile global symbol resolution. Compare source inventory digest and graph receipt, not HEAD equality alone. After code batch require actual GMM sync or NOT_RUN; no CI without approval.
M02b: benchmark matched tasks (at least 12, 4 macro/4 micro/4 decision-recovery), fixed expected source refs and required constraints, same model and tokenizer where available. Baselines raw source, GMM only, GMM+ledger/UPI; report actual retrieved bytes, tokenizer count if available (otherwise bytes only), recall, unsupported claims, stale detection, elapsed time and maintenance cost. Proposed acceptance: all protected constraints and stale negatives correct, no regression in required-reference recall vs best baseline, >=30% median context bytes reduction vs GMM-only on decision tasks; no claim of token savings without measurement. Include deletion/rename, contradictory/superseded decision, branch isolation, unavailable graph, interrupted write. If no benefit keep checkpoint+GMM, PARK additional store. M02c optional Rust rusqlite cache only after measured bottleneck; no embeddings, graph DB or new server by default.
Next: M02a bounded implementation or ANS-03 read-only if memory tooling blocked. No tests, installs, CI dispatch, model downloads, merge or runtime changes performed; governance GUIDED, independent review NOT_RUN.
