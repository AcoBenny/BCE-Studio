# BCE-008-B | Unified Cognitive Core

Research reference candidate, 2026-12-10. Frozen parent: `b715afd25fec8e1b1714e0ca0379d1dee4ae6173`. Repository AcoBenny/JARVIS, branch research/bce-executable-memory. Protected main at recovery: `9c01d086b5a2265937e5d50fe0fe74a3b5288e9e`. ACP GUIDED (AEGIS Web Entry v0.2.7). Local experimental evidence only, not qualified or promoted. No dispatch of CI or paid jobs. No changes to JARVIS production.

## Contract and architecture

One authoritative SQLite cell/dependency store, immutable content identity (SHA-256 of canonical JSON), persistent monotonic slot, 64 root positions and four 2-bit subdivisions (16,384 allocated slot ceiling; tombstones consume slots). The sparse matrix and inverted/tag/predicate indexes are derived in RAM, rebuilt and checked on restart, updated after committed add/revoke operations. Exact subtree tag counts support safe pruning and exact leaf verification. Allocation is not learned semantic clustering. Indexes are not separate authoritative stores. Cells are FACT, RULE or MACRO; object identity is an explicit typed term, not a vector match. Macro source-version dependencies are persisted with reverse index. Readers expose the actual cell, hex slot, clues and producer/consumer candidates; predicate-level connections are not necessarily proofs.

DSL: bounded arity and body length, typed objects, integers and canonical rational quantities. Positive atoms and explicit opposing predicates `!p`; no negation-as-failure. Range-restricted heads, typed variables and guards `eq`, `neq`, `gt`, `ge` and `calc` with `mul/div/add`. No eval. Existing BCE-008-A canonical/digest, Hold, quantity dimensions, domain checks and Fraction arithmetic are reused directly from the byte-identical frozen genesis.py (included for standalone reproduction). Input rules are trusted and explicitly provided; dimensions do not prove physical laws. Circuits are ideal DC resistive examples with R>0. A variable target yields actual matching tuples.

Query: exact clues select relevant predicates, including explicit opposites; per-predicate and bound-column indexes support event-driven joins until bounded closure. Each new ground tuple emits a SPARK record and first supporting proof. All relevant conflicting signed facts, and differing positive functional quantities for one object, conservatively produce CONFLICT. No match is UNKNOWN; explicit ground opposition alone yields REFUTED. Budget exhaustion is HOLD. No partial proof is returned as an accepted answer. Guarded Horn unfolding substitutes hygienic variables, preserves producer and consumer guards, and stores the resulting executable macro with two source-rule identities. This is deductive composition, not invention of new laws. The macro may be reused across objects. Revocation recursively disables dependent macro cells transactionally; derived facts are recomputed from current active sources per query, so alternate proof routes survive. No persistent inferred-fact materialization.

## DRP / ARD and choices

- Souffle relations, https://souffle-lang.github.io/relations (lines 44–70, read 2026-12-10): typed tuples and relation-specific indexes; adapt principles, no dependency/code import. Initial docs URL could not be opened.
- Hu, Motik, Horrocks, *Optimised Maintenance of Datalog Materialisations*, arXiv:1711.03987v2, https://arxiv.org/abs/1711.03987 (abstract, 2017): deletion/rederivation and alternate derivation challenge. ARD decision: do not claim a full DRed implementation; recompute bounded query closure, persist only rules/macros, revoke exact macro descendants. Later compare incremental materialization on changed-fact workloads.
- SQLite transaction semantics, https://www.sqlite.org/lang_transaction.html (sections 2.1–2.2); partial indexes https://www.sqlite.org/partialindex.html (sections 1–2). Adapt transactional and selective indexing principles. Application crash and concurrent-writer behavior are not proven by library guarantees. No new runtime dependency.
- ARD challenge: one predicate may have several producers; proof caches cannot be trusted after arbitrary updates. Preserve alternate proofs by recomputation. Strong exact inverted lookup and native graph BFS are required baselines. No assumption that hierarchy is intrinsically better.

## Reproduction

Python 3.13.5 / SQLite 3.46.1 Linux sandbox. Runtime stdlib; optional Playwright and installed Chromium for browser checks. Run from a fresh copy to preserve original JSON and screenshots:

```sh
python test_core.py > new-results.json
python genesis.py > new-legacy.json
python benchmark.py > new-benchmark.json
python test_reader.py > new-reader-tests.json
python serve.py --port 8765
```

Open http://127.0.0.1:8765 locally. Server seeds a temporary synthetic DB; query-only UI, no remote exposure or user data. Try `["great","x","w"]`, `["power","c1","?p"]`, `["adult","a"]`. Expected 180 W for the second query. Offline: open reader.html and import reader_data.json or arithmetic_reader_data.json. Trace events are recorded by the actual core; not model thought or fabricated animation. Reader tests in this host use actual HTML via set_content and actual engine packet, plus separate loopback HTTP API calls. Initial real Chromium navigation was blocked by host policy (reader_blocked.log); full browser-to-localhost and native Windows remain NOT_RUN. The UI shows a fixture, not user data. Screenshots are actual replay test output.

## Observed evidence

- Core: 2,695 checks in each of two byte-identical deterministic JSON runs. 1,960 reachability comparisons against an independent algorithm (BFS), 600 dynamic exact-tag searches vs flat and inverted, 80 held-out exact rational circuit cases, 55 other assertion cases (including restart, learned reuse, conflict, type guards, macro integrity, rollback, nested invalidation). Not independent evaluator evidence.
- Legacy: 1,019 checks; recheck byte-identical to frozen BCE-008-A results. No rerun of unchanged older BCE-001–007 fixtures; preserve their original evidence.
- Reader/API: 16 checks, including 180 W API response, host-origin/mutation/size rejection, desktop/mobile width, real event inspection, zoom and UNKNOWN display. Full live browser flow, native device testing and crash injection NOT_RUN.
- Benchmark: 2,048 persisted cells, 180 exact queries, five rounds, identical answer sets. Flat median 378.9862 ms, tree 113.6540 ms, inverted 8.3341 ms. Standalone inverted index build 3.379 ms and peak traced allocations 972,796 bytes vs combined index 20.327 ms and 2,730,714 bytes. DB 454,656 B, ingest 8,216.957 ms (individual commits), reopen 84.891 ms, Python traced reopen peak 4,935,055 B. Peak traced allocations exclude native SQLite/OS memory. Timings machine-dependent; search warm, build/reopen measured separately. Graph benchmark: 30 vertices, 41 arcs, 80 queries, identical answers; indexed BFS 0.1603 ms, generic core 223.8384 ms median. No superiority over specialized graph solvers. Full predicate closure rather than goal-bound joins remains expensive. Default search inverted; tree retained for exact navigation/inspection, not justified as speed optimization.

## RED TEAM and remaining gates

See RED_TEAM.md. Core source and fixtures pinned by SHA256SUMS.txt. Test scope single trusted writer; data_version detects observed external changes, not atomic multiwriter isolation. Commit-to-index update has a small process-failure window; reopen rebuilds, but power-loss/crash injection and concurrent writes not qualified. No tamper-resistant DB authentication, no untrusted rule sandbox. Loopback demo binds 127.0.0.1, checks Host/Origin and JSON shape, no remote or mutation route; not a network security certification. Rule semantics cannot establish real-world truth. Budget is an instrumented event/candidate bound, not a hard time or RAM cap. Trace contains actual facts, so do not import private records into the demo or publish them. Capacity, sorting/closure cost, conservative broad conflict policy, no reactivation of revoked identical content, no learned semantic clues/HDC and no multi-domain natural-language encoder remain limitations. No general intelligence claims. Independent exact-revision review, physical Windows/browser, crash/concurrent host tests and resource ceilings are HOLD. No Rust port or production integration.

## Next

BCE-008-C: goal-bound joins and indexed proof reuse; batch ingestion and capacity/identity lifecycle; typed unit metadata and precise conflict scope; tested incremental truth-maintenance or retain bounded recomputation. Measure end-to-end setup, cold/warm, mutations and total RSS against indexed Datalog/BFS/direct arithmetic. Add dynamic learned semantic clues only as ranking, never authority. Independent QA and native Windows before qualification. Preserve research branch and all historical negative results.
