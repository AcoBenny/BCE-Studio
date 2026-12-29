# G09 hosted qualification — PASS_IN_SCOPE / NO_CHANGE

Exact source `16b2960da3e54cd31f8f55273da253f3a9d649c1`. [Actions run 52456320816](https://github.com/AcoBenny/BCE-Studio/actions/runs/52456320816). Both standard public hosted jobs succeeded. 11/11 methods each OS, 22/22 new; cumulative 337/337 scoped final hosted method executions; 108/108 paired workers and 216/216 results with exact status, matches and canonical original-cell proof hashes/source identities. Reused G00–G08 (315/315, G08 390/390), not replayed. Local final 11/11 and 108/108 results are separate.

G05 DEFAULT_DISABLED; G07 restricted declared subset / FCR reusable invalidation HOLD; G08 NO_CHANGE. **G09 NO_CHANGE**: neither host/shape passes all frozen economic thresholds. No route promotion; keep original architecture.

## 1024 cells — medians of 3 independently launched trials

Total ms = process launch through both verified queries and cleanup. Cold = launch through first verified query; warm = distinct second verified query. RAM = worker lifetime RSS/WS in MiB. Disk = sampled peak sum in KiB. Read/write = median process logical transfer bytes (Linux rchar/wchar; Windows transfer bytes), not physical device I/O.

| Host | Shape | Arm | Total ms | Cold ms | Warm ms | RAM MiB | Disk KiB | Read bytes | Write bytes |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| linux | uniform | original_bfs | 130.15 | 128.08 | 1.31 | 29.45 | 248 | 2536730 | 253956 |
| linux | uniform | sqlite_indexed | 110.41 | 107.97 | 1.10 | 25.69 | 356 | 3044698 | 398920 |
| linux | uniform | elram_disk | 124.62 | 119.83 | 3.37 | 25.69 | 368 | 3044698 | 424544 |
| linux | skewed | original_bfs | 127.10 | 123.31 | 3.03 | 29.07 | 244 | 2471098 | 249860 |
| linux | skewed | sqlite_indexed | 111.24 | 106.99 | 2.82 | 25.69 | 348 | 2974314 | 390728 |
| linux | skewed | elram_disk | 121.94 | 111.82 | 8.72 | 25.69 | 468 | 2974315 | 637536 |
| linux | negative | original_bfs | 129.58 | 126.86 | 1.93 | 29.39 | 244 | 2401370 | 249860 |
| linux | negative | sqlite_indexed | 121.88 | 116.82 | 3.58 | 25.82 | 348 | 2925549 | 390728 |
| linux | negative | elram_disk | 130.45 | 121.05 | 8.08 | 25.82 | 464 | 2925550 | 576096 |
| windows | uniform | original_bfs | 203.78 | 198.83 | 2.98 | 29.29 | 248 | 2536188 | 253956 |
| windows | uniform | sqlite_indexed | 240.05 | 234.90 | 2.89 | 25.03 | 356 | 3044108 | 398920 |
| windows | uniform | elram_disk | 269.15 | 245.24 | 21.49 | 25.20 | 368 | 3044108 | 424544 |
| windows | skewed | original_bfs | 203.49 | 196.67 | 4.60 | 29.08 | 244 | 2470556 | 249860 |
| windows | skewed | sqlite_indexed | 240.45 | 226.66 | 11.47 | 25.32 | 348 | 2973724 | 390728 |
| windows | skewed | elram_disk | 293.71 | 252.71 | 37.97 | 25.19 | 468 | 2973724 | 637536 |
| windows | negative | original_bfs | 207.28 | 201.97 | 3.26 | 29.31 | 244 | 2400828 | 249860 |
| windows | negative | sqlite_indexed | 288.82 | 264.78 | 21.44 | 25.27 | 348 | 2924956 | 390728 |
| windows | negative | elram_disk | 343.91 | 292.46 | 47.10 | 25.18 | 464 | 2924956 | 576096 |

## Frozen gate

Every 1024-cell shape on both hosts must satisfy at least 10% lower peak RSS/WS against both comparators, total time <=105% of both, sampled disk and logical reads/writes <=110% of indexed SQLite. All six host/shape gates failed; RSS vs SQLite failed in all six; latency vs SQLite failed in all six. Skewed and negative cases add substantial spool disk and logical writes. Linux RSS was lower vs original, but equal to indexed SQLite; Windows original BFS is fastest at these sizes and indexed RAM is lower than original. No general acceleration or resource claim. Exact zero false positives in the authored negative queries; not general proof of absence. Windows peak commit, per-query I/O, setup, full per-host 128/1024 medians and exact per-trial records included in JSON.

## Boundaries

- Authored positive ground distinct reach only; no FCR015 reuse or general negative proof.
- 128/1024 cells, 3 repeats; hosted physical Lenovo NOT_RUN.
- Single-worker lifetime RSS/WS and Windows peak commit; no whole-system RAM or hard cap.
- Process logical read/write transfer bytes and Linux read_bytes/write_bytes counters are not measured physical SSD I/O.
- Sampled file-size peaks, not hard OS total disk cap; per-sidecar page-count limit.
- OS cache not flushed; private fixture creation excluded; sidecar build, verification and cleanup included; production import, updates and external races not qualified.
- No Rust, original source or authority changes; no activation, no merge.

Budget: public standard runners, expected $0, no paid fallback; actual billing/remaining cumulative balance unavailable. No claim of independent physical qualification. Graphify receipt separately.
