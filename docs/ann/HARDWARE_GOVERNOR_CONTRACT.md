# ANS-03b — BCE-ANN-HARDWARE-1

Offline reference planner; **no dispatch**, model loading, real device sampling, or allocation.
Reuse COG004 Backend/Router.fit/margins/estimate and canonical identity without modifying them.
ELRAM direct-slice/prefetch and SPARK metadata-cache budget contracts are represented; existing
C17 numeric scheduler is not imported or executed. Model.from_map consumes only the trusted
in-process full-fingerprint BCE-ANN-MAP-1 result, verifies its canonical digest, dependency order
and tensor coverage, stores model/map identities and ordered operator IDs, not another tensor index.
No import of untrusted route/map JSON as authority. Trusted backend admission is independent of
the model map; a structural template is never a runtime admission. Synthetic fixture-admitted
routes are not physical backend qualifications.

## Universal Hardware Adaptive (ANS-06 supersedes ANS-03b target caps)
No target-machine RAM/VRAM maxima or vendor restriction: actual visible positive totals, free
bytes within those totals, and trusted exact hardware/runtime/volume/workload identities.
Windows is the first physical pilot, not a product restriction. See UNIVERSAL_HARDWARE_CONTRACT.md
for metadata discovery. Fresh engine sample <=2 seconds per COG004, exact engine/process/session
scope, actual engine GPU budget plus explicit DEDICATED VRAM accounting for GPU/HYBRID.
Shared/unknown GPU memory HOLD until a joint-memory allocator contract prevents double counting.
CPU can omit VRAM. Known SSD or HDD and volume binding, free storage and engine commit margin
are required for route planning. Persistent policy storage remains verified SSD-only.
COG004 floors: RAM max(3 GiB, ceil(20% of visible total)), commit 2 GiB, VRAM 1 GiB for GPU,
storage 256 MiB, even when incremental need is zero. Floors are safety policy, not hardware limits or guaranteed usable capacity. Incremental allocation is a trusted
worst-case backend declaration: cold resident RAM/VRAM accounted, RAM covered by commit,
existing source file size included in SSD resident accounting (not charged twice to free space),
new storage separate. RESIDENT route conservatively covers source size in RAM+VRAM; DIRECT_SLICES
needs bounded buffers. Metadata cache <=16 MiB and prefetch <=8 MiB, included in incremental RAM
above resident RAM. These are policy maxima, not measured RSS caps or guarantees.
Placement schedule is exactly all admitted macro node IDs in order, CPU/GPU assignments explicit;
HYBRID requires both. No operator omission, cross-model state reuse or approximation. Runtime
arithmetic and tensor residency are still backend responsibilities.

## Selection and lifecycle
Caller maps exact model identities to Rapid/Mediu/Complex; auto requires explicit workload
complexity simple/medium/complex (caller classification, no hidden AI classifier). Manual requires
exact role + route and same prompt/output token counts and workload identifier. Auto compares
eligible routes only for the same role/model/workload/runtime; known declared compute+verification+
transfer cost wins, unknown estimates cannot rank against each other, ties by route name.
Different runtime versions HOLD, no cross-role fallback. Returned rejection reasons and candidate
estimates make within-role selection explicit; estimates are not measured performance.
Recheck selected route once immediately before reservation; if stale or insufficient HOLD with
zero dispatch, no retry/fallback. At most one logical reservation per Governor instance protected
by a lock; release requires exact lease and explicit trusted confirmed_unloaded=True.
No physical process/allocator/OS lease or persistence, no reload of models, no automatic eviction,
no claim of global enforcement across instances. Actual backend dispatch must later revalidate
source/handle, admission, scope, current resources and physical residency at boundary. Unknown
hardware, capability, runtime, volume or topology fails closed.

## Minimal interface
`Model.from_map(build_map(path))` -> trusted structural binding;
`Workload(id, prompt_tokens, output_tokens)`, immutable `Route` descriptors;
`Governor({role: model}, routes, hardware_sha256)`;
`reserve(mode="manual", role="Rapid", route_name="...", workload=workload)` or
`reserve(mode="auto", complexity="simple", workload=workload)`;
`release(lease, confirmed_unloaded=True)` with trusted host acknowledgment.
See test_hardware_governor.py for fully synthetic executable usage:
```sh
python -B -m unittest discover -s docs/ann -p test_hardware_governor.py -v
```
ANS-03c may persist measured policy receipts keyed to exact identities; do not persist a logical
reservation as proof of physical residency. No new database or index. Context7 PARK.

ANS-04 additive contract: preview(complexity, workload) returns CANDIDATES_ONLY with candidate
plans (CANDIDATE_PLAN_ONLY, null lease, no residency reservation). Same candidate fit and
declared estimate selection primitives. reserve(..., expected_plan_sha256=...) on exact
manual route compares shared execution-relevant binding inside lock after fresh fit and before
lease allocation; mismatch HOLD_STRATEGY_CHANGED. Navigator outer auto mode delegates selected
exact route to manual primitive, with explicit provenance and no fallback. No change to physical
qualification boundary. See NAVIGATOR_REFERENCE.md.

ANS-05 additive contract: revalidate_active(plan,workload) binds current logical lease to
the saved execution-plan SHA, checks matching exact route/workload and fresh COG004 engine
fit before simulated load. Returns ACTIVE_FIT_ONLY (no dispatch), not physical admission.
Held source/runtime and unknown-effect lifecycle handled by backend_bridge.py; see
BACKEND_BRIDGE_CONTRACT.md.

ANS-06: preview(..., allowed_routes=[exact route names]) filters candidates before ranking;
Navigator/LocalBridge hybrid mode requires this explicit nonempty constraint and exact caller
complexity, never switches to a route outside the allowlist. CPU/GPU HYBRID placement is
independent from selection mode. Governor still reserves exact manual route with expected
plan binding; no alternate engine or real dispatch.
