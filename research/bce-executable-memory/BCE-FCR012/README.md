# BCE FCR-012 — Unified Cognitive Prototype v0.1

**Executable symbolic research prototype, not a validated LLM converter or Stable product.** Anchor: `d0267d5dbb5ac2e007184e4f68a9e5f39411f120`. Branch: `development/bce-llm-converter`.

## Run the product

From this repository directory (`research/bce-executable-memory/BCE-FCR012`), use Python 3 with standard library and SQLite; no model, external service, package installation or CI. The original sibling FCR003–006 and FCR008 Python sources are dependencies. Default paths are repository-relative; for an isolated source copy override FCR008_DIR and FCR_DEPS (parent containing BCE-FCR006 and its sibling dependencies).

Use a fresh database filename:

```sh
python demo.py > my-demo.jsonl
python prototype.py --db my-demo.db < my-demo.jsonl
printf '%s\n' '{"op":"query","seeds":[0,2],"fact":"available","word":[0,2,3]}' '{"op":"hypotheses","seeds":[0,2],"fact":"available"}' | python prototype.py --db my-demo.db
```

The supplied demo.jsonl is also directly executable. Expected: symbolic result 2 with source hash, positive → conflicted → positive hypothesis versions, counterexample retained on reopen. demo-output.jsonl and demo-reopen.jsonl are actual CLI output before the final inventory instrumentation was added. Current stats adds inventory. JSONL operations: graph (nodes, directed edges, remove_edges, signed facts), learn (node, revision, original FCR source), query (seeds, optional fact/word/limit), history, consolidate, hypotheses, audit (after/limit), stats, compact. Failures return a nonzero exit; no destructive pending eviction. Fresh files recommended for comparing modes; do not switch grammar modes on an existing store.

Reproduce new qualification in a Linux Python host (resource and /proc counters are host-specific):

```sh
python qualification.py > my-receipt.json
python selective_probe.py > my-selective-receipt.json
```

The CLI is a source prototype, not a packaged Windows executable. The benchmark worker is separate from the CLI demo and exercises the same Prototype API.

## Component selection and actual scope

- Original FCR006 source lift + FCR008 learning/storage adapters are imported, not copied/reinvented; recursive exact grammar normal forms vs canonical classical arm. Finite-state word execution and complete source/proof provenance. Pending rows persist in SQLite. No unrestricted induction of an arbitrary language.
- CRC-inspired shared multi-source ripple uses visited/frontier union, signed provenance and contradiction detection rather than treating contradictory evidence as a score. Adaptive reach cache and inverted postings route from observable metadata, with invalidation on topology edits; no oracle or task answers supplied to selector. Carrier/CRC principles reimplemented in Python, not literal JS module interoperability.
- AHCL/CCC Macro–Micro: versioned finite-scope unanimity hypothesis after at least two node/source observations, explicit opposite-sign counterexamples, corrected hypothesis via newer observations and retained evidence versions. This is scoped generalization, not universal prediction. Exact grammar normal-form promotion is separate from hypothesis correction.
- APM/ELRAM/FCR governance: SQLite authoritative durable state, binary exact grammar + packed pending working view or SQL route, revisioned facts/source/events, and transactional mutation. Reuse scoped reach as eligible. This is an admission heuristic for packed pending and reach payload, *not* an upper bound on process RAM; SQLite page cache, Python containers, source lifting, I/O buffers and results remain additional. No forced COW, redundant snapshot, lossy eviction, or inferior macro compression. No physical SSD claims.
- Both comparator and unified mode use identical SQLite schema, scoped macro logic and source lift; classical mode canonical grammar, shared BFS, node-wise fact lookup and SQL pending. Unified recursively encoded grammar, posting selector, reach cache and adaptive packed pending. No claim to outperform every independent classical competitor.

## Evidence and comparisons

Historical 102209 assertions preserved without replay. Fresh: 1155 author checks (including 18 fault/topology assertions) + 264 selective checks = 1419; cumulative ledger 103628. Nine matched runs in three scenarios, 18 worker phases separated by real process reopen, 76 newly generated synthetic source presentations across distinct fixtures (not multiplied by arms). Author-controlled oracle uses separate graph scan and original training reference; worker receives commands only, evaluation words are not training input. Not independently authored/blind. Exact evidence, contradictions, predictions, reach/completion, source/code identifiers, pending/grammar state and version history checked against reference; audit bodies hashed. Invalid stale revision, edge endpoint, malformed source, unknown seed, and invalid word rejected with state preserved; intentional topology removal/addition checked. No real process-kill/power-loss testing.

Single-run measurements on this Linux host (milliseconds rounded; wall = sum of worker phases including measured workload overhead, excludes parent fixture generation):

| Workload / payload budget | Query ms classic / unified | Worker wall ms classic / unified | Node visits classic / unified | RSS peak KiB classic / unified | Final DB bytes both |
|---|---:|---:|---:|---:|---:|
| Read-heavy 2048 B | 342 / 350 | 1369 / 1310 | 6399 / 207 | 19584 / 19584 | 221184 |
| Update-heavy 2048 B | 186 / 177 | 1116 / 1087 | 4127 / 4127 | 19640 / 19896 | 221184 |
| Sparse selective 8192 B | 572 / 44 | 959 / 459 | 27086 / 3068 | 18896 / 18768 | 208896 |

Unified at 128 B payload setting: read-heavy query 400 ms, wall 1319 ms, 6399 visits; update-heavy 179 ms, 1073 ms, 4127 visits; selective 314 ms, 703 ms, 27086 visits. All equal final persisted sizes. Main observed durable peaks 242232 B; selective 229928 B. Reach hit counts 129, 0, 47 at larger budgets respectively; zero at 128 B. Sparse source JSON payload 29244 B vs program 92 B; graph event body history 24068 B; 518 fact history records, 39 pending (156 B packed equivalent), 9 B library, 9 B historical additions, 3 hypothesis versions (269 B body). Thus compressed code is not total storage. Source and audit history are intentionally retained.

Raw receipts contain construction/open, source lift, graph, learning/grammar, consolidation, query, selector, commit, compaction, logical/allocated file peaks, process RSS, Python traced peak, I/O, edge/node and candidate counts, pending load/shift, SQL calls, and cache payload/transfer counts. SQL wrapper calls exclude direct SQLPending adapter calls (separate lookup_probes/sql_updates; packed probes not SQL). Selector row counts and timings included; times are nested, not additive. /proc I/O is process accounting with report/filesystem effects, not physical hardware traffic; VACUUM temporary file peak and OS page cache unavailable. Main task write_bytes 3297280 read-heavy and 4108288 update-heavy, equal between arms; selective 1536000 all arms. No write-amplification or RAM victory demonstrated. Narrow sparse-query gains are workload-specific; mixed read-heavy query latency worsened despite reduced visits; update-heavy topology invalidates cache and no visit savings; packed learning can cost more than SQL (shift/load overhead); 128 B mode loses reach reuse. No total memory superiority or universal compression claim. No repeated timing statistics.

## Admission and product roadmap

Qualified here: experimental symbolic CLI, original synthetic FCR source lift and learning, scoped correction, persistence and clean reopen, synthetic matched parity with classical alternative. Keep all earlier negative and unavailable obligations from the master checkpoint; MCC009 suspended, real admitted cells remain zero. AEGIS/DRP/ARA/ARD used as guided selective integration and falsification, not independent agent or physical qualification. HARD RED TEAM focused on fault rejection and adverse workloads, not independent security review.

1. Product pilot: one-command local Windows source usage, realistic symbolic import adapter, user-readable provenance, automatic durable report/export/import. No new model/inference assumed.
2. Independently authored prospective tasks, longer learning horizon (current FCR record bounds), adversarial failure/crash/recovery, concurrency, source revision semantics, hard end-to-end memory budget and physical native RAM/SSD measurements; separately qualify strong external comparators where available.
3. Only after independent semantic/source admission, consider real conversion and native packaging; no Stable promotion, MCC009 resumption, or real LLM converter claim from this checkpoint.
