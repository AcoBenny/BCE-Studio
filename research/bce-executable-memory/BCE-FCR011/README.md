# FCR-011 | Adaptive cognitive memory governor — experimental

Anchor 29df2e6b82e5791f214ed9e70706e66e758f9073, exclusively development/bce-llm-converter. Retain 84,157 historical author assertions without replay. Prior FCR006 5,643 vs 1,187 B/281 pending, FCR007B compression, C destructive eviction, C2 WARM overhead, C3 sparse, D noise, FCR008 macro/temporary allocations, FCR009 shift amplification/hit-only selector, FCR010 append-COW peak and exploration loss retained. MCC009 suspended, real admitted cells 0, HOLD_SOURCE_COMPETENCE, independent/native/physical gates unchanged.

## Reproduction and comparability

Python 3.12 stdlib Linux. In this directory run `python3 governor11.py > receipt.json`, `python3 reserve_probe.py > reserve-receipt.json`, `python3 startup_probe.py > startup-receipt.json`. Optional FCR010_DIR/FCR009_DIR/FCR008_DIR/FCR_DEPS override adjacent pinned dependencies. At anchor FCR010 paged10.py blob 17dbe61e1e2dde9547c6c3900c3f7ff0d91a4329 matched local exact contents. Original FCR006 lift and grammar pins documented in FCR009/FCR008. Same cap16, n<128, no protected source modifications.

288 fresh authored source presentations: mixed112, noise112 (fixed cycle + random other columns), local64 (same repeated columns, fresh compiled graphs). Original lift6.extract, exact source digest, oracle initial and full permutation columns; exact per-task emitted code, canonical pending/library/cursor, decoded columns and restart archive vs original reference. No blind or independent source qualification. Main 27 comparative child runs (JSON, SQLite, Packed RAM raw, sorted disk, append-paged bulk, slot-reuse fixed/adaptive, governor 2048/4096). Observed migration overruns justify 6 reserved governor and 6 direct-startup governor runs, same digest-bound tasks; no previous comparator or source extraction replay. Reference recomputed for each new comparator. 12,132 + 2,965 + 2,955 = 18,052 new author assertions; 39 valid comparative runs; historical total 102,209 recorded (not independent/unique checks). Ten new slot-reuse controls include old/new pointer, reuse exact slot, read/delete, live+free file accounting and compaction parity. Earlier receipts reflect initial code before new modes added, prior branches unchanged.

## Architecture

Derived immutable COW page until successor written + directory pointer update; only then retire old slot. 16..8192 B power-of-two size classes, on-file linked freelists (4 B links), 128 u32 offsets/512 B, 128 u16 live counts/256 B, 10 u32 free heads/40 B. Reuse equal-size free slots; charge padding, allocated slots, free-link reads/writes. Slot contents not authoritative; raw CRC snapshot/journal remains recovery authority. Compaction writes live pages into replacement file, charges temp+old peak and rewrites; adaptive trigger dead bytes >= max(256, live/2) at periodic 16-task checkpoints, no future input. Snapshot still periodic full stream + incremental redo, no claim of fully incremental snapshot serialization. Derived freelist not durable independently; no production crash guarantee.

Governor selects Packed RAM or disk based on explicit pending-subsystem model. Model counts 808 B arrays, reserved cache capacity, 3 observed peak live page payloads, 256 B transfer/selector reserve; RAM branch counts 4 B per pending +256 reserve. Budget 2048 or 4096 B, initial threshold 45%, observed migration copy peak and misses recorded. Reserved variant early threshold 24%, streaming projected largest observed bucket (four copies for migration), defers migrations/compactions with excessive projected cost, compaction admission includes extra 512 B directory+page buffer. Cache exploration inherited FCR010 bounded 0/64/256 B, clamp reserve to zero if model exceeds budget; measurements pre/post clamp separate. Direct-startup variant uses snapshot existing count as routing hint, verifies full snapshot CRC on restore, builds disk directly instead of duplicated Packed RAM migration. Hysteresis return threshold 12%, no destructive eviction. Budget model is not actual total RAM, not preemptively enforced against all temporary allocations; additional Python objects, program archive, grammar DAG, OS/native caches excluded. Startup hint reads included; selector time included in restart, not separately timed. No policy optimality proof.

## Results: noisy workload, 590 pending

| store | final durable B | peak durable B | index API write B incl free links | Linux task write_bytes |
|---|---:|---:|---:|---:|
| Packed RAM | 3542 | 7284 | 0 | 487424 |
| sorted disk | 5902 | 9644 | 454260 | 507904 |
| append-paged bulk | 5982 | 27562 | 112624 | 643072 |
| reuse fixed | 7382 | 12502 | 127148 | 565248 |
| reuse adaptive | 7382 | 12404 | 115800 | 536576 |
| direct-startup gov 2048 | 7382 | 12404 | 109932 | 516096 |
| SQLite | 20480 | 35336 | unavailable | 5238784 |

Reuse adaptive peak vs append 27,562 -> 12,404 B (55.0% reduction); 631 slots reused; adaptive vs fixed compaction rewrites 15,200 -> 4,192 B, four skipped. Adaptive total index API writes 115,800 vs append 112,624 B (negative); Linux task writes lower, not physical hardware transfer proof. Direct-startup governor 592 slot reuses on noise; index API 109,932 vs sorted 454,260 B, still task writes 516,096 vs sorted 507,904 (negative). Final slot padding increases size vs append and Packed RAM. Packed RAM best final/peak bytes on all three small flows; no universal speed or memory claim. Whole child RSS main noise 21,632 KiB for all modes; subsequent process batch differences not causal; native OS caches unknown.

## Managed model correction and negative evidence

| noise policy | migration modeled peak B | post-clamp managed peak B | migration misses | modeled post-clamp misses |
|---|---:|---:|---:|---:|
| initial 2048 | 2984 | 2016 | 4 | 0 |
| reserved 2048 | 1884 | 2620 | 0 | 83 |
| direct startup 2048 | 1724 | 2016 | 0 | 0 |
| direct startup 4096 | 2340 | 2124 | 0 | 0 |

Reserved migration avoids migration estimate overruns but restart deferrals leave some state in Packed RAM exceeding model 2048 (83 observed events). Direct startup fixes those post-clamp misses in these flows; **pre-clamp peak 2112 B > 2048 B**, six compaction budget deferrals on noise, admitted compaction peak 1800 B. Thus not a hard 2 KiB cap. Direct startup noise 2048: 4 direct-disk reopen choices vs repeated migration, one RAM-to-disk migration, 15 ms recovery vs ~68 ms reserved-only (single runs, descriptive). Mixed 2048 post-clamp 1740 B, migration 1680 B, three direct-to-disk reopen choices; local remains Packed RAM, peak model 288 B. 4096 direct noise admitted compaction estimate 2664 B, no modeled misses. Slot reuse, earlier migration, direct startup and deferred compaction remain experimental; budget selection not equal-total-RAM comparison. Original reference state and code parity never relaxed.

## Accounting and HOLD

Receipts capture logical and allocated final/peak files, index/page/free list API bytes, page compaction writes/reclaimed, probes and cache, selectors/migration estimates, fsync, replay and restart wall ns, incremental traced Python allocation, gross active estimates, RSS, Linux task I/O. Qualification scans separately counted at index API level; task I/O/RSS contain input/reference and validation, native SQLite page cache and OS cache unmeasured. Program/library bytes included in durable state, ignored by pending model. Compaction second directory modeled only in reserved variants; full Python object allocation and OS effects not bounded. Physical SSD transfers, energy, native Windows, actual crash recovery, concurrency, independent real source conversion and equivalent total RAM budget unavailable. No inference, CI, spend, core changes or Stable promotion.

Decision: PASS experimental for slot reuse, streamed startup, lossless state with managed-budget disclosures. Negative write amplification, final slot padding, budget pre-clamp overshoot and compaction deferrals retained. Next discrimination: total-resource calibrated admission with hard preflight and native isolated RSS, durable/physical qualification, realistic long-horizon learning under fixed budget; avoid endless micro-optimizing synthetic byte counts. No automatic BCE admission.
