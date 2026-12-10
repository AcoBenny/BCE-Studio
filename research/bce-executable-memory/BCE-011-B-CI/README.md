# BCE-011-B | Final hosted evidence (2026-12-10)

Exact tested source 2740a2b897e5f351dfe603ec923bb00b5fbe7a69; frozen parent 02172349fb9cc418db92404b2b531e4dc60be597; initial source ed3e5e9a432ab31465f4ce6cde05bd4bed1b5df9. GitHub run 48584747703 jobs 149287887875 Linux and 149287888626 Windows completed success. Original run 48583705419 and both raw logs remain retained. Rust 1.100.1, Linux Ubuntu 24.04 / Windows Server 2022 x64. Actual binary hashes and exact checkout/lock receipts in results.json. No independent review; GUIDED/MIXED_HOST.

## Qualification observations
- 2849/2849 differential assertion observations per host, 3/3 Rust unit tests per host. 1920 ordered exact route comparisons plus 12 held-out tag comparisons, 318 full cell inspections, 160 add ID/event/duplicate checks each, 23 dynamic revocations, 4 process deaths pre/post actual add/revoke commit (17/23), no accepted result before crash, reopen, exact import/export incl tombstones and verified nested guarded macros. Python reads native DB and native reads original Python DB; source digest unchanged on tested trusted fixture. 21 negative HOLD observations, two corrupted reopen denials, capacity rollback, external update HOLD. Overlapping assertions, not unique tasks.
- Windows checkout changed 55/57 files; every observed difference was CRLF-only; exact Git blobs recovered before unchanged SHA checks. Linux 57/57, 0 restored. Old frozen lock hash mismatch and all original negative evidence retained. The final candidate lock SHA256 4103c1a6503fdae14385e7c8eb2a1b2b67c776f48e2e52bc56af989ee6badf2c matched on both hosts.
- SPARK emits actual committed memory mutations and recursive clue visits. No complete native deduction/learning solver or HDC truth; native macro composition is explicit structural unfolding with provenance validation, not semantic invention.

## Matched benchmarks
1024 cells, 180 bound-tag queries, five rounds, identical ID-output checksum 01f27169e40ca92f42ddae9bb9a0dff5d7da8d6678958fcec1723d25e27aea15. Warm lookup excludes setup and hash construction; includes output ID conversion. Median ms (Python/Rust):
{
  "linux": {
    "tree": [
      22.27139900000452,
      4.555752
    ],
    "inverted": [
      0.34596300000089286,
      0.40447
    ],
    "direct": 0.03316900000527312,
    "timings": {
      "python_db_bytes": 245760,
      "python_ingest_ms": 1577.855077999999,
      "python_open_ms": 23.56625800000245,
      "python_reopen_ms": 19.67775499998936,
      "rust_db_bytes": 245760,
      "rust_ingest_ipc_ms": 1191.8549729999909,
      "rust_open_and_handshake_ms": 2.797426000000769,
      "rust_reopen_ipc_ms": 9.871982000007051
    }
  },
  "windows": {
    "tree": [
      24.4943999998668,
      13.432599999999999
    ],
    "inverted": [
      0.3626000000167551,
      0.5363
    ],
    "direct": 0.0390000000152213,
    "timings": {
      "python_db_bytes": 245760,
      "python_ingest_ms": 33924.91280000013,
      "python_open_ms": 149.3891000000076,
      "python_reopen_ms": 22.34030000022358,
      "rust_db_bytes": 245760,
      "rust_ingest_ipc_ms": 35237.54609999992,
      "rust_open_and_handshake_ms": 25.09110000005421,
      "rust_reopen_ipc_ms": 16.188800000008996
    }
  }
}
Tree speedup Linux 4.89x, Windows 1.82x. Inverted Python remains faster; specialized direct subject index faster than either generic engine. Initial inverted loss 0.44673/2.249121 retained. Fast binary->hex eliminates much relative overhead but separate runner measurements are not a controlled ablation. Windows per-cell durable ingestion remains slower in Rust with IPC. File size equal 245760 bytes both arms. 34-byte ID+slot payload is a representation figure, not full cell size or total RSS; no RAM reduction measured. SQLite versions differ and startup boundaries differ. No universal acceleration or production claim.

## Remaining
BCE-011-C exact goal-oriented solver, complete proof/cache invalidation, inference SPARK and learning parity. Full independent QA, supply-chain audit, aggregate RAM/OS caps, uncooperative writers, hostile-store authentication, physical power loss and Windows 11 device acceptance HOLD. User-authorized per-job ceiling $0.15; 2 Linux 10m × $0.006 and 2 Windows 12m × $0.010 = $0.36 conservative new compute reservation; previous $0.38, cumulative $0.74, remaining estimated $10.26 of $11. Actual billing not observed. No artifact uploads. No promotion or JARVIS main changes.
