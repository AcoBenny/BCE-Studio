# FCR-008 | Integrated persistent grammatical learning (experimental)

Anchor 21f4f82241bfab686f674df42d187d37db8bfb81, only development/bce-llm-converter. New experiment, no old task replay. Historical 38,325 author assertions retained, including CRC 9,065 and FCR007C3/D/E 22,060. FCR006 5,643 B vs rank 1,187 B resume and 281 pending; FCR007B exact archived 1,180 B binary state / 2,232 B resume; C destructive eviction broke delayed promotions, C2 WARM overhead, C3 sparse direct-address loss and D macro noise loss retained. MCC009 suspended, real admitted cells 0, HOLD_SOURCE_COMPETENCE, FCR002/MBC gates unchanged. No CI, inference or Stable change.

## Contract and reproduction

In this directory run `python3 experiment.py > receipt.json` and (Linux) `python3 cost_probe.py > cost-receipt.json` in a writable location; optionally set FCR_DEPS to the parent containing pinned FCR004/005/006 folders. No external packages. Source pins at anchor: FCR006 learn6.py b9455a2af9bbd58231a6f5d32fae15e5daa00b437e95558b563fd593355a52a1, grammar.py 224c019bfbd4904aad1cda5697a433d77a778c5e0023a26e89956d8841b91fe2, env6.py a167b87389d561a5f4eee3edf4d3b69d93619e108b8ad036a0e22ffc60633520; FCR005 common.py 45feadd6b9ab4928566b4f3c989003f3bf4c40b7bf09e4fe8bd0eef58c92bf98; FCR004 codec.py fc9958bcd62e5ff8ece568550e7baa9a8c8aa984a3de39462d33930cc47c47fe (SHA-256 of locally retrieved exact text). No protected source modified. Run receipts contain volatile wall/CPU/IO values; check counts and logical bytes deterministic.

FCR006 trainer and grammar/codec are imported from their original pinned implementation. Candidate adapter retains code-before-promotion, identical normalization modes, chronological first evidence, 16 definitions max and n<128. Pending reads/upserts/deletions go directly to the chosen store; packed path operates on a sorted bytearray of actual four-byte grammar hypothesis records, not simplified independent hypothesis IDs. The unmodified train() is reference; each task compares actual emitted bytes, canonical full state hash (includes pending, library, cursor), decoded initial state and all four full permutation columns. Exact transducer table parity implies equivalent behavior for all words within that model, not an enumerated replay count. Restart verifies all historical codes and exact state. No source lift/graph isolation or blind qualification this increment. The six baseline reference streams are new deterministic ordered column streams with no future inputs supplied to trainer. No post-score seed selection.

Comparators: classical JSON dict state + JSON journal, binary raw, binary zlib, adaptive binary (raw/zlib/arithmetic macro candidates, all cost charged), SQLite B-tree keyed by mode/rank with transaction per task. Same 112 tasks per scenario, same arm and cadence of 16/32, same promotion semantics and durable commit per task. SQLite already commits per task and does not need snapshot rewrites. All retain executable programs and bank. Rank-only historical arm does not support identical grammar learning state; cannot use as exact state competitor.

## Integrated mechanism and evidence

Append CRC-framed transaction containing cursor, code, new bank entries and pending operations; fsync on each. Periodically snapshot programs, library, active pending and cursor, fsync temp file, atomic replace, directory fsync, then truncate/fsync journal. Recovery skips journal entries already represented by snapshot and selectively replays later transactions. Tested explicit close/reopen mid-journal, duplicate journal after snapshot replace, final reopening, CRC corruption rejection. Cost probe additional partial tail and corrupted transaction rejection (fail closed), original journal reinstatement restores state. No automatic recovery of torn writes/power-loss guarantee or protection against malicious data. Crash interruption simulated with complete records and reopen, not actual process kill or unplugged drive.

60 core runs (3 streams x two grammar arms x two intervals x five stores), 27,792 assertions; 5 additional fresh late-recurrence process runs and 12 fault assertions, 2,328 new cost-probe assertions. Total 30,120 new author assertions, cumulative 68,445 recorded (not independent or unique tests). No previously counted experiment rerun. Main reference held in-process, not filtered child: independent/production isolation unavailable.

### Recursive, interval 16, bytes (final all persistent state incl programs)

| flow | JSON | packed raw | adaptive | SQLite | pending | program+bank |
|---|---:|---:|---:|---:|---:|---:|
| regular | 5613 | 1834 | 1758 | 12288 | 225 | 808 |
| drift | 5045 | 1770 | 1712 | 12288 | 173 | 952 |
| noise | 10916 | 3302 | 3000 | 20480 | 530 | 1056 |

Noise peak persistent bytes (including temp snapshot and old journal): JSON 22,148; raw 6,796; adaptive 6,192; SQLite 35,336. Noise API bytes written: JSON 67,265; raw 20,814; adaptive 19,242; SQLite byte telemetry not measured in core. Longer interval 32 reduces writes but grows journal peak. No macro selected anywhere; adaptive equals final zlib bytes on these flows, and selector overhead not generally justified. Raw modestly larger but much lower temporary Python allocation: noise 27,195 B vs adaptive 311,852 B incremental traced peak (not whole heap). Recursive and canonical equivalent program sizes and pending/library counts on these tasks, no novel grammar superiority. Cap does not delete pending and noise can grow the array. Sorted insert shifts tracked; no universal speed win. Real historical rank and mixed radix negatives maintained.

### Fresh late-recurrence isolated-process cost probe

| store | final B | peak durable B | whole child peak RSS KiB | task write_bytes (Linux) |
|---|---:|---:|---:|---:|
| JSON | 10757 | 21766 | 15104 | 524288 |
| raw | 3188 | 6568 | 14976 | 487424 |
| zlib | 2889 | 5986 | 15104 | 487424 |
| adaptive | 2889 | 5986 | 15104 | 487424 |
| SQLite | 20480 | 35336 | 15744 | 5337088 |

RSS includes interpreter, task+reference arrays, qualification overhead, and input. Linux /proc/self/io task counters include qualification and filesystem effects; read_bytes zero (cached), actual storage-device transfers not proven. Gross active data estimate (dict shared ints counted repeatedly, SQLite native excluded) and incremental allocation are NOT equivalent memory measurements. Native/OS page cache, directory metadata, real hardware power loss, Windows, external evaluator, independent blind source conversion unavailable. No claim of whole-system RAM savings or equal total memory budgets. Single-run time and RSS descriptive, no significance. Receipt includes API read/write, fsync, lookup probes, shift bytes, selector work, recovery and replay operations, allocated and logical bytes, wall durations; SQLite internal I/O reflected only in separate process counters. Code and environment overhead excluded from persisted state bytes, shared source not charged as content.

## Decision and next gate

PASS narrowly for integration into actual FCR006 column grammar learning, exact code/state and lossless incremental checkpoint/recovery in synthetic prototype. Binary journal lifecycle reduces persistent serialized state and task writes vs tested JSON; macro benefit did not transfer from artificial arithmetic streams. Recommend raw binary as memory-first candidate and zlib only when measured persistent saving pays workspace; no unconditional adaptive compression. Whole system economics and BCE admission HOLD. Next distinguish disk-resident indexed pending vs packed RAM array under total RAM budget, original source lift and long-horizon learning (cap changes separately authorized), true fault recovery, independent/native review. No automatic Stable promotion or product integration.
