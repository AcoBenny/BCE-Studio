# BCE FCR-014 — Real-World Cognitive Pilot V0.3

**Experimental structured-domain product; not Stable, not an LLM converter.**
Frozen anchor: `48113d235b3e9756462555ae1d38b2c822b062b3`, exclusively `development/bce-llm-converter`. Owner-authorized product-first batch. FCR012/013 and original grammar sources unchanged. No model download, LLM inference, package installation, requested CI, release or merge. MCC009 suspended and actual converted neural cells remain zero.

## Use it now

In this directory with the existing sibling FCR directories and Python 3 installed (no new dependency):

```sh
python import_corpus.py corpus.jsonl packet.json
python pilot.py --db memory.db import packet.json
python pilot.py --db memory.db ask --seed asyncio --fact import:collections
python pilot.py --db memory.db export backup.zip
python pilot.py --db restored.db restore backup.zip
python pilot.py --db restored.db stats
```

Use new paths, not existing packet/export/restore destinations. On Windows, double-click **Demo-Windows.cmd** (creates a unique TEMP directory, retains files, requires Python already installed); **Start-BCE.cmd** forwards regular CLI arguments. Windows-native execution, packaging and Windows durability remain NOT_RUN; the complete equivalent source workflow actually passed on Linux ([demo receipt](demo-receipt.json)): 317 nodes, 1395 edges, 1887 facts, 32 signed evidence rows for asyncio/collections, 966656-byte DB, 194415-byte backup, byte-exact restore. Native launchers are preparation, not a native executable. Source-level product only.

To inspect a real witness returned by the product:

```sh
python import_corpus.py corpus.jsonl locate asyncio.base_events import:collections cpython:53b71bbbd79e7fb2251460119afc379ebd71bbc599d9018313cc62ef218ae795
```

Actual example: `asyncio -> asyncio.base_events`, source `asyncio/base_events.py:16`, source SHA-256 `53b71bbbd79e7fb2251460119afc379ebd71bbc599d9018313cc62ef218ae795`, CPython 3.12.16 on Linux. A directed witness proves reachability plus recorded source evidence, **not** a runtime execution dependency or a causal event.

## Real corpus, precise bounded meaning

The frozen [corpus.jsonl](corpus.jsonl) is derived from the locally installed independently authored CPython 3.12.16 standard-library source (not neural output, not synthetic graph). 317 Python modules, all available top-level .py files/package entrypoints plus selected asyncio/collections/concurrent/email/http/importlib/json/logging/urllib/xml trees excluding test directories. 1887 distinct module/absolute import-clause relations, 2265 source line occurrences, 1395 directed edges between modules actually in the inventory. No source code execution or network; AST extraction only, hashes and relative file/line locators retained, no full third-party code copied. Source provenance: locally installed CPython distribution, upstream https://github.com/python/cpython (PSF license); distribution build is identified by its individual file hashes, not asserted to match a specific upstream commit.

An edge A->B means A contains a statically visible import clause whose resolved module is B and B is present in the selected inventory. Imports inside functions, conditionals and try blocks count; `from ... import ...` records the resolved source module, not inferred imports of individual attributes or submodules. Dynamic imports, extensions, absent files, conditional execution, runtime dependency and platform universality are outside scope. Out-of-inventory targets can appear as facts but not edges. No evidence is UNKNOWN, not implicit negative. Corpus data and reporting format intentionally stay finite and inspectable. Recreate with `python corpus.py my-corpus.jsonl`; different builds/platforms may produce different source hashes. The archived corpus is the reproduction input.

Verified all 317 local source hashes match the frozen snapshot and all 2265 line occurrences point at AST import/import-from nodes (1887 relation-level locator assertions). This is author verification, not independent review of target resolution. Initial 1248 real relations, eight updates (50,63,91,53,43,62,66,48 relations), then 163 held back until after restore; all 1887 real relations eventually imported. Source split by hash of module name, not runtime chronology; queries never passed to importer. Eight prospective holdout requests, 40 grouped requests and 32 diverse requests across seeds including HTTP/email/asyncio/json/logging/XML, explicit absent relation control. These are structured unseen-to-engine requests, not cryptographic blind qualification, independent task authoring or natural language learning.

The finite hypothesis on `_aix_support` and `_osx_support` regarding `import:os` transitions positive -> conflicted -> positive. The contradiction is a **deliberately injected synthetic adverse report** and correction (separate source and revisions), not a claim that upstream source changed or was erroneous. Counterexamples/history survived restore. A separate small synthetic two-machine regression checks that the original executable grammar lift remains atomic and gives exact word output; the real corpus exercises symbolic fact learning, not neural conversion or unrestricted automatic executable grammar discovery.

## Low-copy atomicity

V0.2 stages a full database copy because names/graph/learning/consolidation issue several internal commits. V0.3 lowers these explicit call boundaries into a single SQLite BEGIN IMMEDIATE transaction for an existing initialized DB, retaining DELETE rollback journal, synchronous FULL, foreign keys, 64 KiB SQLite cache setting and deep integrity/name-map/source/event/hypothesis digest checks before the single real commit. The narrow facade supports only pinned FCR012/013 DML/reads and defers logical begin/commit; a rollback aborts the whole operation. Existing files are opened without implicit schema/metadata creation and missing-schema/metadata cases fail closed. New DB creation still uses V0.2 staging. V0.2 schema is unchanged, so normal trusted local archive/export/restore and old DBs remain compatible. The atomic path is default; `--transaction staged` is the matched alternative. A scope-specific classical recursive SQL query control is selectable with `--query-engine cte` for full fact queries only (no word/partial scope). Do not use external concurrent writers or untrusted SQLite/snapshot files.

Actual adverse tests: valid graph + valid grammar mutation then malformed second machine -> byte-exact rollback; stale revision after newer -> rollback; actual process exit 77 with 42,536-byte journal, next CLI recovered old logical state and discarded journal; actual exit 78 after commit/before response, restart sees committed result. Separate raw read during small transaction sees previous snapshot, after commit new fact; competing cooperating reader and writer rejected by product lock. Missing pending table rejected both import and read without repairing/changing bytes. Final deep integrity passed. This is Linux process-death evidence, not power-loss, storage-controller, hostile-writer, native Windows or independent security qualification. In a post-commit response failure inspect committed state; never blindly retry. Recovery can need read-write access even for a query. Existing V0.2 input/snapshot limits and trust restrictions apply; not a hard total memory or disk cap. No native physical resource admission.

## Matched evaluation, all outcomes

`qualify.py` executes four isolated matched CLI scenarios (classic vs unified graph route, staged vs atomic publication), with fixed-point author oracle over source packets; independent implementation comparator SQL CTE uses same DB and returns identical full evidence/witness semantics for 72 requests per arm. All four final logical database digests (mode identity excluded) and all ten answer-batch digests match. 684 query observations including repeated controls/CTE; 16352 path assertions, not unique tasks. 20545 **final author assertions** passed; 105035 historical retained without redundant replay -> 125580 cumulative recorded assertions. Preliminary tmpfs campaign 20540 checks retained as exploratory evidence, not added a second time; focused rollback/launch smoke checks not added again. No independent reviewer, blind qualification, or model/host security claims.

Final measured on /workspace ext4 filesystem in Linux container, CPython 3.12.16, SQLite version recorded in receipt, one observation per arm (no distribution or physical SSD proof). Each arm 30 CLI operations includes verification queries, CTE comparator queries, import, consolidate, export, restore, etc. Grouped and diverse outer timing includes process startup and JSON serialization; core timing excludes proof-path construction. All values rounded from raw receipt.

| Indicator | Classic staged | BCE staged | Classic atomic | BCE atomic |
|---|---:|---:|---:|---:|
| Grouped 40 query outer ms | 173.0 | 108.2 | 175.6 | 107.4 |
| Grouped core query ms | 76.0 | 14.3 | 81.3 | 14.4 |
| Grouped reach visits | 6420 | 1284 | 6420 | 1284 |
| Diverse 32 query outer ms | 145.9 | 116.1 | 143.5 | 124.2 |
| Diverse visits | 5113 | 5113 | 5113 | 5113 |
| CTE grouped outer ms | 440.5 | 413.2 | 539.1 | 473.4 |
| CTE diverse outer ms | 331.3 | 327.4 | 337.7 | 363.9 |
| Mutation wall ms | 1293.0 | 1274.2 | 1144.9 | 1278.3 |
| All recorded operations outer ms (incl CTE) | 3084.4 | 2894.0 | 3002.1 | 3054.7 |
| Process peak VmHWM bytes (largest CLI) | 19189760 | 19243008 | 19165184 | 19247104 |
| Mutation stage output sum bytes | 12550144 | 12550144 | 671744 | 671744 |
| Observed/model DB+journal(+stage) peak bytes | 2332184 | 2332184 | 1431064 | 1431064 |
| Mutation task write_bytes | 19206144 | 19206144 | 8007680 | 8007680 |
| All recorded task write_bytes | 20324352 | 20324352 | 9125888 | 9125888 |
| Final DB bytes | 1003520 | 1003520 | 1003520 | 1003520 |

BCE atomic vs classic atomic grouped query 1.64x faster outer, 80% fewer BFS visits; diverse visits unchanged. BCE atomic vs BCE staged: 94.65% less stage output (only new DB creation remains, 100% elimination of full copies for existing-file mutations), 38.64% lower observed/model simultaneous main DB/journal/stage peak, 58.31% fewer Linux process-accounted write_bytes during mutations. NO overall RAM or final DB-size reduction. BCE atomic mutation wall 0.32% worse vs BCE staged; all recorded operations incl CTE 5.55% worse (single measurements; no causal timing conclusion). Actual diversified atomic BCE query slower than staged BCE (124.2 vs 116.1 ms). All historical negatives remain; no forced adoption, no general SQL-vs-BCE claim. Full-copy output and Linux task write_bytes are different quantities. Bytes written to physical NVMe, write amplification, page cache, concurrent system RAM, kernel SSD cache, energy, Windows working set and hard-cap behavior not demonstrated. Per process CPU and wall, /proc I/O before response + command delta, /proc status VmHWM and current memory, logical/allocated file samples and modeled DB/journal peaks, response sizes, corpus check resource usage, ZIP/DB bytes and full per-op core telemetry retained. No continuous native cache or simultaneous systemwide peak. Timings are nested not additive. Source extraction and test harness resources are separate; benchmark CLI peak does not include them.

Preliminary run on /tmp tmpfs [receipt](initial-tmpfs-receipt.json): zero task write_bytes, getrusage.ru_maxrss inherited the qualification harness peak (~36 MB) across exec'd children. No disk-write or CLI-RAM claim from that run. Material changes: read-only existing-schema setup, no implicit initialization; missing-schema and lock-write regressions added; /proc/self/status VmHWM captured, meaningful ext4 filesystem rerun. That earlier candidate implementation was superseded and not counted again; raw observations retained, not an exact final-source benchmark. Final getrusage peak still carries parent value; VmHWM is process-reported post-exec high-water mark, not total machine RAM. Negative latency, no storage-size advantage and physical qualification gap stay visible.

## Reproduction and evidence

From this directory on Linux, put temporary work on an actual filesystem rather than tmpfs for process write-accounting:
```sh
mkdir -p .runs
TMPDIR="$(pwd)/.runs" python qualify.py > my-receipt.json
python atomic_test.py
```
Original dependencies default to sibling FCR dirs from pinned branch, not new modules. The archived input contains source digests and line numbers. Source revalidation expects captured build if Python version matches; other versions may lack the exact files and cannot establish source parity. Reruns vary in time/RSS/writes. For Windows use archived corpus demo; native proof remains open. Initial focused test correctly failed due missing pilot module before implementation, then two assertions passed; full final campaign is the cumulative receipt.

- [Final raw receipt](receipt.json) SHA-256 `ca344ff4a072d8fe3d7c6134a6240d5e5db108b2b626420a6a946cf01218cc45`.
- [Exploratory tmpfs receipt](initial-tmpfs-receipt.json) SHA-256 `ad6ddedf862dd927a6eb4f81bec708aa3b1ef5bf5f82e2633ad289ec2e5d07cb`.
- [Frozen inventory](corpus.jsonl) SHA-256 `f3a85637e57c64963c6e6d71093f76564154af718419bb6135111b7bb08f75ea`.
- Final normalized logical DB SHA-256 `53611eb16936458df09d9fe424b20112a108101a90552d83c0d2e500d20fd455` across all four modes. Demo receipt separate.

AEGIS Unified, AI-Psychiatry, DRP/ARA/ARD and HARD RED TEAM applied as **GUIDED** workflow: recovered exact source, frozen owner scope, discovered real local corpus, challenged staging, SQL alternative, fault/recovery and schema repair, reused historical evidence, held negative results and stopped on bounded evidence. Packaged native control-plane runtime, authenticated proof, independent reviewer and physical hardware acceptance NOT_RUN. No automatic claims about runtime skill interception. Next: native Windows host qualification and deployable offline candidate; external independent blind task selection, hard total resource calibration, physical fault/concurrency/SSD measurement, source-lift/real neural conversion remain HOLD. No Stable promotion.
