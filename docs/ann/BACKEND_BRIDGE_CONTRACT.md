# ANS-05 — BCE-ANN-BACKEND-1

Metadata-only admission bridge plus synthetic lifecycle. No live provider launch, network listener,
model allocation, model conversion, inference, or Rust rebuild. Real generation is always HOLD.
The explicit provider catalog is **source-derived**, not installed-runtime discovery or live
capability evidence.

## Source reuse and compatibility
At exact ANS-05 parent ffd5923806a6672dc024d02837e60b773e076f46:
- app/local_cli.py AR11.2 identity/transport checks bind C17 CPU, SOURCE_ONLY_HOLD_REFERENCE,
  exact source/brain/plan/profile and state, no fallback. Its receipt is LAST_AUTHENTICATED_LOAD_NOT_LIVE_LEASE.
- docs/converter/mission/AR11-LOCAL-BRIDGE-CONTRACT.json routes C17/Hybrid are exact-bound BCE
  Brain; Hybrid needs owner activation. No original GGUF direct execution implied. No launching
  or connecting to these services here.
- app/native_runtime.py verifies public experimental Rust PE inventory/digest and fixture
  qualification; symbolic engine is not an admitted neural backend.
- C13 gguf_inspector.py regular-file identity/open/hash/parse reused on one kept read-only handle;
  model_map._from_inspection is the same canonical projection, not a second map/parser.
- Existing Navigator roster and advice, Governor/COG004 fit/freshness/reserves, PolicyMemory
  exact scope reused. Governor.revalidate_active checks matching logical lease/contract and
  fresh same-route engine-budget fit before simulated load.
Catalog explicitly holds BCE_C17/BCE_HYBRID for original GGUF, BCE_RUST_NATIVE for neural
execution, LOCAL_GGUF until a real local provider is separately qualified. No implicit routing
or conversion. A real provider descriptor, even a claimed ACTUAL_ENGINE_BUDGET, cannot enable
execution through this bridge. Synthetic adapter explicitly labels its engine budget and outcome.

## Try locally (no real inference)
```sh
python -B docs/ann/backend_bridge.py catalog
python -B docs/ann/backend_bridge.py probe --model /path/to/owner-local.gguf
python -B docs/ann/backend_bridge.py probe --model /path/to/owner-local.gguf --full-hash
python -B docs/ann/backend_bridge.py probe-runtime --provider LOCAL_GGUF --runtime-artifact /path/to/local-artifact --expected-runtime-sha256 OWNER_VERIFIED_SHA256
# Existing private directory, synthetic fixtures only:
python -B docs/ann/backend_bridge.py demo --synthetic --provider SYNTHETIC_GGUF --store-dir /path/to/private-ann
python -B -m unittest discover -s docs/ann -p test_backend_bridge.py -v
```
Header-only source probe is provisional; full hash streams source bytes but does not execute.
Runtime artifact probe compares an explicitly supplied expected digest (<=64 MiB artifact),
never runs it. Match is content identity only, not capability approval or authenticating the
expected digest. CLI demo rejects real provider or missing explicit --synthetic.
No model download. No live backend metadata probe; catalog is source-level metadata only.

## Negotiation and lifecycle
Trusted in-process SyntheticBackend only, exact protocol/provider/input format/architecture/
devices/operations/runtime digest/budget origin/session. Session pinned for bridge lifetime.
Route-specific budget sample must bind exact model/map/runtime/session, synthetic origin;
COG004 enforces hardware/volume/engine scope freshness and actual-engine-budget field on
GPU (simulated values). OS-only telemetry, unknown commit/VRAM, stale or mismatched scope HOLD.
No real allocator telemetry measured. Real provider adapter would have to attest actual engine
budgets and verified capabilities separately, not substitute OS nominal VRAM.

IDLE -> RESERVED_SIMULATED -> LOADED_SIMULATED -> RELEASED_SIMULATED (IDLE).
Prepare rejects any existing adapter residency, opens runtime and source with C13 verified
handles, verifies expected full runtime digest and exact prior map binding, and checks handles
before Governor reservation. Auto only through Navigator advice, exact selected route and
expected plan hash; no fallback. Before simulated load rehash both held handles, re-negotiate,
check exact lease/strategy and fresh engine scope with Governor.revalidate_active. A changed
file, plan, session or declined budget prevents load. Hold handles through unload/cancel.
Simulated adapter state protected by per-adapter RLock, exact lease/source/map/runtime/
strategy/session receipt; a second loaded instance on same adapter is refused, one lease per
bridge. No persistent policy observation because no equivalent inference completed.
Request effect with unknown outcome -> UNKNOWN_HOLD, refuse another reservation/load/unload;
reconcile_empty is explicit metadata state check only, releases the exact logical lease when
same pinned synthetic session/runtime proves EMPTY. No retry or force release. In-process
trusted cooperating objects only; not global process/driver/host isolation, not a physical
Windows lifecycle or allocator lock, not a cross-restart recovery journal.
Actual real inference must remain HOLD until separately authorized, locally verified runtime
provider/model and source-handle transfer contract, owner-controlled process/allocator residency,
actual engine-budget evidence, baseline equivalence and physical deployment qualification exist.
POSIX held descriptor not immutable against hostile in-place writes; rehash and identity check
is not continuous immutable custody, no actual handle transfer in this batch. Windows handle
behavior not newly qualified. No raw prompts, tensors or backend credentials persisted.
Context7 PARK.

ANS-07 adds pilot_qualification.py / PILOT_QUALIFICATION_CONTRACT.md for owner-selected
native artifact identification and explicit existing process witness, optional full model
identity and a contract-only live observer gate. Existing LocalBridge remains synthetic-only.
Generic runtime probe retains 64 MiB limit; explicit pilot may stream to C13 inherited
64 GiB envelope, no execution. Format match is not ABI proof; no authentic live observer
or actual engine telemetry/residency admitted.
