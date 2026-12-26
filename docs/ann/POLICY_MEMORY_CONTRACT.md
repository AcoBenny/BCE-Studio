# ANS-03c — BCE-ANN-POLICY-1 (bounded SSD-first observations)

Use a private pre-existing owner-managed local directory on a trusted SSD volume, **outside
the repository**. One canonical ann-policy.json snapshot, one cooperating-writer lock sidecar
ann-policy.lock (0/1 byte), one transient ann-policy.stage during atomic publication.
No new database or index, no duplicated weights, activations, raw prompts, raw backend names,
raw scope identifiers or leases. Runtime evidence is separate from the Git-native project Brain.
Do not commit this runtime directory.

The COG004 DerivedMemory immutable per-content-file reader is not used as a second index:
reuse its 128 KiB record cap, canonical identity, RAM-margin guard, file-signature and digest
validation and non-authoritative hot metadata pattern. This bounded mutable snapshot needs an
atomic writer, not a second content-addressed catalog. ELRAM direct-slice and SPARK exact-cache
policy metadata are represented in the existing Governor descriptor; no model data cached here.
Governor now exposes planned_moves, so transfer-policy changes participate in the strategy hash.

## Exact identity, observation and advice
Use trusted in-process Governor plan output only. Key = SHA-256 of canonical [scope, route_sha256].
Scope contains model, map, runtime, hardware, volume and workload SHA-256 IDs, explicit role,
prompt/output token counts and origin (SYNTHETIC or MEASURED). Caller supplies opaque workload
identity rather than raw prompt text; a digest is identity, not anonymization or authorization.
Route digest covers exact route name/scope, device, full ordered schedule, need/residency,
I/O policy, cache/prefetch and planned moves; raw policy fields are not persisted.
A changed binding misses automatically. Explicit invalidate(plan,origin,snapshot,
whole_scope=False) removes that exact strategy; whole_scope=True removes only the exact old
scope including origin/workload/role. No global pruning on unrelated model changes.
An observation requires separate trusted COMPLETE receipt, exact_equivalent=True, matching
current lease/strategy ID, metric schema (positive integer wall_us; optional measured integer
read_bytes/peak_ram_bytes/peak_vram_bytes or null). A logical reservation alone is not evidence.
Store hash of lease+strategy as bounded deduplication (while in last 8 retained samples); no
all-history replay protection. Origin separation prevents fixture samples automatically becoming
real receipts; host truth/equivalence not independently authenticated. No measured model receipt
was generated in this batch (even origin-isolation tests use synthetic data).

Recommend only for comparable same-scope candidates, at least two equivalent retained observations
for **each** candidate; median-low wall_us and stable digest tie break, explicit HOLD if missing.
This is advisory, not automatic Governor admission or proof of quality, GPU execution, actual
residency or physical SSD I/O. Governor must recheck current admission and full dependencies;
recommendation does not dispatch, reserve, change model weights, skip operators or replace
baseline-equivalence verification. A future host wrapper can use the advisory result for exact
same-scope selection after rechecking permissions/resources; not connected to a live backend now.

## Persistence boundaries
64 strategies maximum; up to 8 samples per strategy; 128 KiB cap for the canonical file and for
the disposable raw RAM cache (configured 0..128 KiB). Evict least recently updated strategy on
write if count or encoded-byte cap exceeded, preserve newly observed strategy. Lookup is read-only
with no persistent LRU churn. Temporary stage + committed file <=256 KiB from implementation
writes, lock sidecar <=1 byte, excluding filesystem allocation granularity. Python decoded objects
and serialization overhead not a measured RSS cap. COG004 margins, fresh sample <=2s, known SSD
volume and RAM headroom >=4*record cap; writes preserve storage floor + 2*record cap.
Cold reads verify regular single-link file identity before/after, length and canonical checksum.
Warm hit reuses raw bytes only for unchanged signature, and revalidates contents; logical bytes
read, not physical storage counters. Signature/cache are not adversarial filesystem authentication.
Corrupt committed file fails closed; never repair or overwrite it automatically. Owner-only private
directory, cooperating instances lock the same stable sidecar; no protection against hostile
directory replacement, external writers or forced rollback. Lock is advisory OS file lock
(flock on Linux; msvcrt byte lock on Windows, NOT_RUN). No lock deletion, no stale-lock reset.
Flush+fsync stage, same-directory os.replace; directory fsync on Linux/POSIX. On restart discard
only leftover ordinary reserved stage while locked, never promote uncertain staged contents;
committed file wins. Before first commit a leftover stage gives EMPTY. Failure after replace can
leave new committed data; verify readback before retry. Windows power-loss persistence unqualified.
Filesystem read/write/lock errors propagate fail-closed to caller; no retry or fallback.

## Usage (synthetic)
`PolicyMemory(private_folder, store_volume_sha256)`; `binding(plan, origin)` returns
(scope, route_sha256, strategy_sha256). `observe(plan, receipt, snapshot)`, `lookup(plan, origin,
snapshot)`, `recommend(plans, origin, snapshot)`, `invalidate(...)`. Receipt must have exactly
lease, strategy_sha256, origin, status, exact_equivalent, metrics. See test_policy_memory.py.
```sh
python -B -m unittest discover -s docs/ann -p test_policy_memory.py -v
python -B -m unittest discover -s docs/ann -p test_hardware_governor.py -q
```
No real models, inference, third-party packages, physical resource qualification or Rust compilation.
Context7 PARK.

ANS-04 additive contract: binding/lookup/recommend also accept trusted CANDIDATE_PLAN_ONLY
preview with null lease; observe still strictly requires RESERVED_PLAN_ONLY plus matching
completed equivalent trusted receipt. Shared SCOPE_FIELDS/ROUTE_FIELDS now defined once in
Governor; stored key schema unchanged. Existing store entries remain comparable on identical
bindings. Navigator rechecks exact plan SHA inside Governor before reservation; see
NAVIGATOR_REFERENCE.md. Only synthetic advice is integrated, no real backend timing.
