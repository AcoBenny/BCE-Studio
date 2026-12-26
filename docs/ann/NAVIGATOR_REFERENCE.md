# ANS-04 — Integrated Adaptive Neural Navigator (reference CLI)

The three earlier reference modules are connected; this is **synthetic-only**, not a local
neural inference runtime. No external package/model or GPU API is used.

## Reproduce locally
From a complete checkout with the existing C13 and COG004 source:
```sh
# Create a NEW private runtime directory outside the repository on a local SSD.
mkdir /path/to/private-ann-demo
python -B docs/ann/navigator.py demo --synthetic --store-dir /path/to/private-ann-demo
# Same directory, NEW process: select using persistent fixture observations.
python -B docs/ann/navigator.py run --synthetic --store-dir /path/to/private-ann-demo --mode auto --complexity simple
python -B docs/ann/navigator.py run --synthetic --store-dir /path/to/private-ann-demo --mode manual --role Mediu --route Mediu-CPU
python -B -m unittest discover -s docs/ann -p test_navigator.py -v
```
Complexity simple/medium/complex maps to Rapid/Mediu/Complex; explicit manual route
Rapid/Mediu/Complex-CPU or -GPU. CLI must explicitly supply --synthetic. It generates tiny
temporary GGUF fixtures through the existing test_model_map fixture, never accepts a real
model path or prompt, and uses the caller's existing private runtime directory for the
bounded policy snapshot. Demo refuses a nonempty committed or staged store (does not clear
data); run uses existing memory. All JSON receipts clearly label synthetic origin, zero real
dispatches and NOT_RUN neural inference/physical qualification. Error/HOLD exit 2.
In-process Navigator is trusted fixture interface only, not a live adapter entry point.

## Exact selection flow
1. Build full-fingerprint struct maps with prior Model Map for the three synthetic sources.
   Governor.preview samples only eligible routes in the explicit role/workload/runtime;
   returns CANDIDATE_PLAN_ONLY (lease null, zero dispatch, no residency reservation).
2. PolicyMemory.lookup/recommend may use preview identities. Observe strictly requires a
   RESERVED_PLAN_ONLY lease and separate completed equivalent receipt. Shared SCOPE_FIELDS and
   ROUTE_FIELDS bind exact plan identity. If every comparable candidate has at least two
   synthetic completed observations, advice picks observed strategy; when insufficient history,
   use the disclosed declared-estimate baseline, not a cross-role or runtime fallback.
   Corrupt/incomparable memory HOLD. Manual selection bypasses advice exactly.
3. Re-hash/re-map selected source; mismatch HOLD. Revalidate exact named choice through
   Governor.reserve (manual exact primitive even for an outer auto decision), with
   expected_plan_sha256 pre-reservation guard inside the lock after fresh resource recheck.
   No lease on mismatch, no alternate route attempted. Verify final binding again before
   synthetic adapter invocation. No physical allocator or global process lock.
4. SyntheticAdapter walks all macro IDs and returns a deterministic structural visitation
   digest; compare coverage and reference trace, not neural outputs. Only matching complete
   result becomes a synthetic policy receipt. Fixed fixture metrics intentionally favor CPU
   despite initial declared GPU estimate; NOT measured time, physical read/peak or speedup.
   Release logical reservation even on synthetic failure; no retry/fallback. Later real
   adapter needs verified source-handle, actual engine capability/admission, measured exactness,
   physical one-residency enforcement and resource recheck at actual execution boundary.

## Observed local demonstration, Python 3.12.16
Two separate CLI processes, separate runtime directory created for fixture; no data committed.
Initial declared Rapid-GPU, four explicit/auto synthetic observations (two per route); subsequent
advice Rapid-CPU, cold STORAGE 2327 logical bytes, warm RAM 0 bytes, fresh object STORAGE
2327 bytes. New process reopened same store, selected Rapid-CPU via PERSISTENT_ADVICE,
visited 7 macro operators, real_dispatches=0. This demonstrates persistent strategy selection,
not hardware speedup or physical SSD I/O. 17/17 new focused integration tests PASS and 20/20
Governor + 19/19 policy-memory regressions PASS. Windows real environment NOT_RUN.
Context7 PARK. No new index/database, real model, Rust build, CI, merge or converter edits.
