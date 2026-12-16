# BCE FCR-013 — Practical Cognitive Prototype V0.2
Anchor 2acf1020b1c6af801c3c91dcec6de564432772b1. Experimental local symbolic product candidate, not an LLM converter, native executable, or runtime sandbox. The existing FCR012 engine and original FCR006/FCR008 are imported unchanged. No historical replay, CI, models, package installation or Stable changes.

## Start here (product first)
From this repository directory (`research/bce-executable-memory/BCE-FCR013`) with Python 3 and the sibling FCR directories present:

Windows: double-click **Demo-Windows.cmd** for the complete synthetic example and retained local files in a unique TEMP directory (requires already installed Python 3). **Start-BCE.cmd** forwards product CLI arguments from the project directory. Native Windows execution remains unqualified. On Linux or in an existing terminal:

```sh
python demo.py demo-data
python product.py --db demo-data/memory.db import demo-data/initial.json
python product.py --db demo-data/memory.db ask --seed building --fact power_available --word 1 2 3
python product.py --db demo-data/memory.db consolidate --seed building --fact power_available
python product.py --db demo-data/memory.db import demo-data/counterexample.json
python product.py --db demo-data/memory.db consolidate --seed building --fact power_available
python product.py --db demo-data/memory.db import demo-data/correction.json
python product.py --db demo-data/memory.db consolidate --seed building --fact power_available
python product.py --db demo-data/memory.db export demo-data/backup.zip
python product.py --db demo-data/restored.db restore demo-data/backup.zip
python product.py --db demo-data/restored.db hypotheses --seed building --fact power_available
```

Use a fresh directory or DB name for this example. No overwrite of an existing restore destination. On Windows the inherited Linux-only resource module is absent; the adapter permits import only and raises on any attempted POSIX resource call (no simulated sandbox or metric). The original direct lift is used, not its Linux-seccomp worker. No Windows-native claim.

### Real user-facing interface
Structured UTF-8 JSON packet example (directed edges and signed revisioned evidence, no LLM):
```json
{"nodes":["building","panel-a"],"edges":[["building","panel-a"]],"facts":[{"node":"panel-a","source":"inspection-a","fact":"power_available","revision":0,"sign":1}]}
```
Import named entities, edges/removals, facts, optional machines carrying original FCR supported source IR (`node`, `revision`, `source`). A newer revision from the same source replaces the current sign, not archived evidence. Distinct contradictory sources remain contradictory. Ask with multiple --seed options, fact, optional word (0–3 symbols, max 5) and limit. Output: supported/refuted/contradicted/unknown/incomplete, signed sources/revisions, actual directed witness paths within reached set, and optional original FCR program state and source hash. The witness is a path, not a proof of causal real-world truth. Consolidation is finite-scope; hypotheses and history preserve prior revisions. Use `history panel-a`, `stats`, `ask-many queries.json` (array of at most 256 requests with seeds/fact/optional word/limit) for repeat queries. No natural language understanding or automatic fact discovery claimed.

### Persistence and limits
Single cooperating product writer/process at a time; OS advisory lock, staged copy of SQLite database, mutate stage, verify integrity/FKs/name map/source/event/hypothesis hashes, fsync, atomic replace, POSIX directory fsync. Stage is discarded on next product command under lock if process dies before publication. This avoids partial multi-step import but intentionally adds full-copy cost. If a failure occurs after replace (e.g. directory fsync), success may be ambiguous: inspect authoritative DB, do not blindly retry. External SQLite writers, concurrent external file changes and untrusted snapshots are unsupported. Export ZIP contains SQLite database plus checksum/size/mode manifest, streamed bounded restore, exact bytes and semantic checks. Checksum is integrity not authenticity; use only trusted local product-generated content. Snapshot may contain all source information; keep private. No encrypted export. Export destination overwrite forbidden for cooperating caller; no adversarial filesystem guarantees.

4 MiB JSON input, 10k nodes, 100k historical fact rows, 100k edge rows (conservative per-packet admission), 64 MiB snapshot, 256 batch requests, upstream 128 source-learning horizon. Output and explanation structures can still grow with graph size; use ask limits and short batches. Payload governor is not hard total RAM; SQLite/Python/source lift and outputs remain additional. Snapshot limit is checked before publication, not hard temporary-disk control. DB mode locked; V0.1 DB is not silently migrated. Paths, source/input and snapshot are locally trusted; not a security sandbox. Windows RSS unavailable; Linux process peak RSS sampled via getrusage; no actual physical SSD, OS page cache, hard RAM, power-loss, Windows durability or independent qualification. Stage + observed SQLite journal size modeled; filesystem allocation, native cache, CPU energy and actual disk writes not fully observed.

## Qualification (fresh only)
Reproduction on Linux (standard library):
```sh
python product_qualification.py > main-raw.json
python continuation.py > continuation-raw.json
```
Default repository-relative dependencies; isolated local copies may set FCR012_DIR, FCR008_DIR, FCR_DEPS (parent containing BCE-FCR006/003/004/005). Published main receipt index and four per-run rows split from raw JSON; continuation receipt separate. Initial continuation setup imported the identically named upstream qualification module; zero accepted assertions from failed setup, resolved by unique product_qualification module name, no historical replay.

1317 main assertions (29 fault assertions, 6 cross-mode parity assertions) + 90 continuation = 1407 new successful author checks; 103628 historical retained, total 105035 (not independent or unique). Two fresh scenarios (512 sparse cyclic nodes, 40 frequent updates), 4 matched CLI runs, then 2 matched continuation runs. 12 fresh synthetic source presentations across main fixtures + 4 prospective distinct source revisions for continuation. Source-only learner, separate author oracle uses simple reach fixed point and original truth transition table; queries not available during learning; exact signed evidence, reachable set, explicit unknown/incomplete, directed witness validity, output state/source provenance, macro history/counterexamples and byte-exact archive restore. Cross modes first/final results and hypothesis history exact. Continuation learns 2 further source revisions after restore, ends 4 learned, 24 pending, 2 definitions both; unified at 128 B payload picks packed twice then SQL twice. This is finite grammar not arbitrary generalization.

HARD RED TEAM focused: stale rev, malformed learning after valid graph stage, duplicate JSON field, oversized packet, mode mismatch, unknown node, competing cooperating lock, corrupted archive, extra/traversal archive member, existing restore refusal. Actual child exits 77 after graph commit on stage (before replace); previous DB SHA unchanged, orphan discarded, query works. Not process kill during replacement or physical power failure. No independent reviewer. AEGIS/DRP/ARA/ARD used as guided route, product first and bounded fault correction; no independent approval or runtime enforcement implied.

### Comparison — same product interface, classical vs unified
Baseline = original canonical grammar / shared BFS / per-node SQLite / SQL pending. Shared product staging, explanation BFS and scoped hypotheses. New repeated-query batch has same 32 requests; user queries processed in order with no lookahead. Single measured observations, no distribution statistics. CLI outer wall includes Python process startup, inner command wall includes JSON load, product operations but excludes response serialization; core query times exclude explanation path construction. All times ms.

| Scenario | Classic / Unified |
|---|---:|
| 512 nodes query core ms | 172 / 9 |
| 512 nodes batch command ms | 187 / 21 |
| 512 nodes batch outer wall ms | 333 / 77 |
| 512 nodes visited | 16352 / 1022 |
| 512 nodes recorded operation outer wall ms | 992 / 661 |
| 512 nodes peak RSS bytes | 19267584 / 19267584 |
| 512 nodes final DB bytes | 225280 / 225280 |
| 512 nodes ZIP bytes | 52656 / 52658 |
| 40 nodes query core ms | 13 / 2 |
| 40 nodes batch outer wall ms | 66 / 70 |
| 40 nodes recorded operation outer wall ms | 1581 / 1788 |
| 40 nodes peak RSS bytes | 19398656 / 19529728 |
| 40 nodes final DB bytes | 110592 / 110592 |

Recorded operation wall = sum of receipt results (import, batch, consolidation/update queries, export, restore); separate verification-only history/final query and parent fixture overhead excluded, not total campaign wall. Per-command product records query, lift, grammar, selector, commit, stage bytes, modeled simultaneous DB bytes, process RSS and outer wall. 512 scenario stage output sum 1351680 B, peak model 483904 B both; 40 scenario stage output sum 1949696 B, peak model 250424 B both. Stage output sum is not bytes physically written. Final ZIP compression is portable archive, not runtime memory savings. Repeated queries benefit, one-shot CLI loses cache between invocations; frequent updates + startup and staging costs can outweigh gains (40-node negative); no overall RAM, write-amplification or persistence-size superiority. Earlier negative results intact.

## Admission status and next practical milestone
Experimental source-level pilot usable with installed Python and structured data, no actual Windows-host run, no packaged one-click executable, no natural language, no arbitrary original LLM conversion. Real admitted cells still zero; MCC009 suspended. Preserve all prior independent/native/physical gates. Next: use-case with independently authored structured domain corpus, native Windows local execution and resource measurements, incremental transaction design reducing stage copies without weakening isolation, and hard RAM/I/O qualification. Do not promote Stable.
