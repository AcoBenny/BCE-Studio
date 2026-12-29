# G10 hosted qualification — PASS_IN_SCOPE / NO_CHANGE

Exact source `bfb91061fe489b360946108322e108a07e31f48c`. [Actions run 52460342892](https://github.com/AcoBenny/BCE-Studio/actions/runs/52460342892). Both public standard hosted jobs succeeded. 14/14 methods each OS, 28/28 new; cumulative 365/365 scoped final hosted method executions; 300/300 workers and 600/600 exact byte restores with persisted readback and original source digest/revision. Across hosts, deterministic source, revision, archive/payload sizes and selected route matched. G00–G09 (337/337, G09 216/216) retained, not replayed. Local 14/14 and 300/300 restores separate.

G05 DEFAULT_DISABLED; G07 restricted declared subset / FCR reusable invalidation HOLD; G08 and G09 NO_CHANGE. **G10 NO_CHANGE**: no named distribution/representation passes frozen gate on both hosts. Linux repeat/RLE passes all, Windows repeat/RLE fails full lifecycle and second restore. Actual lossless storage savings are retained as evidence, not product promotion.

## 1024 records — three-trial medians per host

Full lifecycle includes startup, input integrity, encode/selection and archive fsync, two verified restores+write/fsync/readback, source recheck and cleanup. Cold includes first restore. Warm is second from reopened archive. RAM MiB: one worker RSS/WS lifetime max. Archive logical bytes include header; charged = archive + common probe + full original requested route source dependencies. Allocated and peak sampled disk + process I/O available in raw receipts. Fallback means attempted encoding paid, then raw prior to persistence/dispatch.

| Host | Shape | Request → stored | Archive B | Charged B | Total ms | Cold ms | Warm ms | RAM MiB |
|---|---|---|---:|---:|---:|---:|---:|---:|
| linux | random | raw → raw | 33906 | 50721 | 51.71 | 49.06 | 1.57 | 19.92 |
| linux | random | compact → compact | 14450 | 33960 | 113.65 | 95.08 | 17.34 | 20.15 |
| linux | random | rle → raw | 33906 | 50721 | 74.91 | 72.03 | 1.63 | 19.92 |
| linux | random | delta → raw | 33906 | 50721 | 56.11 | 53.30 | 1.62 | 19.92 |
| linux | random | recipe → raw | 33906 | 77317 | 98.58 | 95.77 | 1.58 | 21.83 |
| linux | structured | raw → raw | 33906 | 50721 | 52.09 | 49.20 | 1.59 | 20.05 |
| linux | structured | compact → compact | 10354 | 29864 | 141.71 | 118.14 | 22.29 | 20.23 |
| linux | structured | rle → raw | 33906 | 50721 | 75.94 | 73.16 | 1.61 | 20.05 |
| linux | structured | delta → raw | 33906 | 50721 | 55.37 | 52.45 | 1.74 | 20.05 |
| linux | structured | recipe → recipe | 5234 | 48645 | 247.11 | 220.01 | 25.82 | 21.90 |
| linux | unique | raw → raw | 33906 | 50721 | 51.16 | 48.37 | 1.62 | 20.05 |
| linux | unique | compact → compact | 10354 | 29864 | 139.11 | 116.57 | 21.43 | 20.27 |
| linux | unique | rle → raw | 33906 | 50721 | 75.03 | 72.16 | 1.69 | 20.05 |
| linux | unique | delta → raw | 33906 | 50721 | 55.75 | 52.84 | 1.71 | 20.05 |
| linux | unique | recipe → raw | 33906 | 77317 | 130.64 | 127.56 | 1.76 | 21.87 |
| linux | shift | raw → raw | 33906 | 50721 | 51.61 | 48.75 | 1.66 | 20.17 |
| linux | shift | compact → compact | 14450 | 33960 | 112.73 | 94.85 | 16.85 | 20.17 |
| linux | shift | rle → raw | 33906 | 50721 | 74.98 | 72.23 | 1.70 | 20.17 |
| linux | shift | delta → delta | 6285 | 23100 | 58.45 | 53.14 | 4.15 | 20.17 |
| linux | shift | recipe → raw | 33906 | 77317 | 96.99 | 93.89 | 1.67 | 21.79 |
| linux | repeat | raw → raw | 33906 | 50721 | 51.91 | 48.97 | 1.63 | 20.30 |
| linux | repeat | compact → compact | 14450 | 33960 | 114.74 | 96.57 | 16.93 | 20.30 |
| linux | repeat | rle → rle | 498 | 17313 | 53.08 | 50.22 | 1.72 | 20.30 |
| linux | repeat | delta → delta | 7341 | 24156 | 58.93 | 53.38 | 4.16 | 20.30 |
| linux | repeat | recipe → raw | 33906 | 77317 | 102.17 | 98.92 | 1.79 | 21.78 |
| windows | random | raw → raw | 33906 | 50721 | 118.70 | 104.02 | 12.83 | 19.37 |
| windows | random | compact → compact | 14450 | 33960 | 186.69 | 152.71 | 29.89 | 20.41 |
| windows | random | rle → raw | 33906 | 50721 | 141.09 | 126.49 | 12.70 | 19.62 |
| windows | random | delta → raw | 33906 | 50721 | 129.71 | 114.91 | 12.87 | 19.50 |
| windows | random | recipe → raw | 33906 | 77317 | 170.82 | 155.65 | 12.90 | 21.64 |
| windows | structured | raw → raw | 33906 | 50721 | 119.54 | 104.57 | 12.50 | 19.67 |
| windows | structured | compact → compact | 10354 | 29864 | 200.14 | 165.43 | 31.78 | 20.37 |
| windows | structured | rle → raw | 33906 | 50721 | 140.39 | 124.73 | 14.16 | 19.65 |
| windows | structured | delta → raw | 33906 | 50721 | 123.51 | 108.78 | 12.97 | 19.45 |
| windows | structured | recipe → recipe | 5234 | 48645 | 305.99 | 270.02 | 34.64 | 21.46 |
| windows | unique | raw → raw | 33906 | 50721 | 121.18 | 104.00 | 15.33 | 19.62 |
| windows | unique | compact → compact | 10354 | 29864 | 203.26 | 167.97 | 31.90 | 20.19 |
| windows | unique | rle → raw | 33906 | 50721 | 140.46 | 125.10 | 13.40 | 19.52 |
| windows | unique | delta → raw | 33906 | 50721 | 129.61 | 111.03 | 16.44 | 19.54 |
| windows | unique | recipe → raw | 33906 | 77317 | 202.97 | 188.23 | 12.71 | 21.69 |
| windows | shift | raw → raw | 33906 | 50721 | 118.73 | 104.38 | 12.45 | 19.52 |
| windows | shift | compact → compact | 14450 | 33960 | 180.40 | 147.81 | 30.60 | 20.38 |
| windows | shift | rle → raw | 33906 | 50721 | 135.68 | 121.08 | 12.79 | 19.68 |
| windows | shift | delta → delta | 6285 | 23100 | 134.78 | 108.92 | 26.31 | 19.54 |
| windows | shift | recipe → raw | 33906 | 77317 | 170.45 | 154.84 | 13.45 | 21.68 |
| windows | repeat | raw → raw | 33906 | 50721 | 118.84 | 104.85 | 12.09 | 19.44 |
| windows | repeat | compact → compact | 14450 | 33960 | 183.50 | 152.90 | 28.72 | 20.42 |
| windows | repeat | rle → rle | 498 | 17313 | 129.04 | 106.92 | 20.22 | 19.53 |
| windows | repeat | delta → delta | 7341 | 24156 | 132.82 | 114.73 | 16.21 | 19.41 |
| windows | repeat | recipe → raw | 33906 | 77317 | 177.29 | 162.57 | 13.28 | 21.42 |

## Frozen gate

Both hosts for same 1024-record distribution: no fallback, at least 20% full charged footprint and archive savings, no allocated archive or peak allocated disk increase, full/cold <=105% raw, warm <=110%, RSS/WS + Windows commit <=110%, logical process reads/writes <=110%. 1/40 per-host candidates passed (Linux repeat/RLE only); 0/20 paired candidates across hosts. On Windows RLE repeat: archive 498 vs 33906 B (98.53% smaller), full charged 17313 vs 50721 B, full lifecycle 129.04 vs 118.84 ms, second restore 20.22 vs 12.09 ms. Compact P saves 69.46% archive for permutation/structured but loses latency; original C/F recipe structured 5234 B archive, charged 48645 vs raw 50721 B and full lifecycle 305.99 vs 119.54 ms Windows. Delta sparse shift 6285 B vs 33906 B and 134.78 vs 118.73 ms. No posthoc gate adjustment or production promotion. Exact proof of byte restoration only.

## Boundaries

- Author-generated synthetic test data independent of owner private data, not independent review or real neural tensors.
- Finite 8-state 4-symbol machine records only, 128/1024, 3 repeats; fixed ordered interface; no arbitrary graph/GGUF reconstruction.
- Full byte parity + trusted revision and readback; not durable production migration, concurrency, crash-atomicity or untrusted filesystem boundary.
- Fresh worker, unflushed OS cache, two reopened restores, fixture generation excluded.
- Files' logical/allocated high-water samples and process I/O counters, not actual physical SSD I/O/page cache or whole-system RAM; no hard OS cap or physical qualification.
- Common probe source and full original route dependency source sizes charged unamortized; request and decoder dependency cost conservatively identical for recipe even though decoder uses only codec; not measured executable distribution size.
- No Rust rebuild, model, original source, product routing or storage authority change, no merge.

Budget: expected USD0 public standard compute; actual cumulative billing inaccessible, no paid fallback. Graphify receipt separately.
