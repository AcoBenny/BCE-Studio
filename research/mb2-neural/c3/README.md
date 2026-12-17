# MB2-C3 — Adaptive cognitive memory (bounded source product)

Anchor 38b548e2541f6b0a5e00eb346c8326eeb82e7448. AGD GUIDED; Product First, Integrate or Archive, Convergence Gate. No promotion or new neural semantic cells.

## Runtime integration
Studio Cognitive goal tab now supports **Apply knowledge revision**, **Adaptive memory stats**, and **Execute goal and export evidence**. Existing FCR013/014 graph memory remains authoritative for signed facts and its existing snapshot/export format. Added `cognitive-memory.db` beside `memory.db` for explicitly supplied typed C2 fragments only; never duplicate or migrate the graph schema. C3 reads bounded fragments incrementally from actual SQLite, executes C2/C1 without reimplementing operators, and always recovers current graph evidence via the existing FCR012–014 API (graph-bound goals bypass result cache). No graph backup silently includes this separate C3 database; combined backup/restore and Windows packaging remain outstanding.

- Reuse FCR007B/C/C2 exact retention and demotion principles (not JS simulation as production code); FCR008 raw/compressed selection and SQLite transaction pattern, with FCR012–014 existing product APIs actually executed. Prior FCR011 governor and BCE021 dependency revocation contracts examined, not copied as incompatible grammar/page-specific implementations. Immutable version bodies choose raw or zlib if smaller, bounded exact decode and digest verification. No destructive eviction of canonical knowledge; finite capacity refuses further versions. SQLite FULL synchronous transaction; requested 64 KiB cache and disabled mmap, not hard physical RAM guarantee.
- Registered revisions and dependency pins are durable. Consolidation is an exact union by reference without duplicate knowledge bodies; collision refuses. Masks reversible for same revision, stale dependent references HOLD after change, explicit reconsolidation required. Transaction-wide cache invalidation conservative, not selective repair. Existing C2 origin dedup and conflicts govern actual goal acceptance. No unsupported learned truths, verified source authentication, probabilistic neuroplasticity or generalization claimed.
- HOT RAM stores only reusable successful result payloads after observed recurrence; WARM disk result cache remains bounded (128 entries / 512 KiB serialized bytes), COLD immutable knowledge on disk. Configurable 0–256 KiB serialized HOT cap (32 KiB default); demotion retains canonical data, hot cache is disposable; direct/disk alternatives available. Every request revalidates dependencies from disk, including hot hits. No cache when graph bindings present; conflicts/UNKNOWN/HOLD never cached. Epoch and engine source/version hash invalidate reuse. Cache statistics are logical bytes, not RSS/physical SSD I/O. User-specified path may be HDD or temporary filesystem. No guarantee that caching is faster; compare complete same-workload transactions and preserve negative measurements.

## Commands
Select JSON in Studio Apply knowledge revision. Example register:
```json
{"action":"register","name":"survey","revision":1,"depends":[],"fragment":{"clues":[["a","m","2","source-a",1],["b","m","3","source-b",1]],"rules":[["mul","area","m2",["a","b"],["m","m"],"multiply",null]],"operators":{}}}
```
Consolidate exact union: `{"action":"consolidate","name":"area-knowledge","revision":1,"refs":["survey"]}`.
Inhibit and restore: `{"action":"mask","name":"survey","revision":1,"active":false}`; same with true restores prior active version. A knowledge revision change requires a larger revision; dependents must be explicitly reconsolidated. History is preserved, no auto promotion.
Goal JSON (select Execute goal and export evidence):
```json
{"goal":"area","refs":["area-knowledge"],"clues":[],"rules":[],"operators":{},"budget":20000,"cache_mode":"adaptive","ram_budget":32768}
```
Use direct to recompute or disk to reuse without RAM cache; absent refs/cache settings preserve prior C2 behavior. Optional C2 memory bindings read fresh from graph. Existing source GUI callbacks are wired; UI rendering, actual physical SSD/RAM measurement, process-kill/power failure, independent semantics, learned inhibition thresholds, real neural conversion and standalone Windows remain HOLD.

## Qualification
One public Ubuntu job, five-minute timeout, no external models/packages, no historical replay. New C3 qualification contains durable restart in fresh process, revision/dependency/mask/cycle/integrity controls, resource cap/demotion, exact semantic parity of direct/disk/adaptive routes, and Studio C1/C2/C3 execution with changed graph evidence. Local development controls run while building (not independent); CI receipt is permanent and bound to source commit/run. No auto retry; actual billing unverified. AEGIS/AI-Psychiatry/DRP/ARA/ARD applied GUIDED, author adversarial tests not independent review.
