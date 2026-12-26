# ANS-10 — One-Click owner-local provider preflight

This is an exported **read-only preflight**, not a model launcher or a permit.
It reuses the ANS-09 roster, Model Map, Governor, PolicyMemory, hardware metadata,
and the ANS-07 native artifact and process witness. Real provider ABI, capabilities,
engine budget and lifecycle are HOLD until a concrete trusted live observer exists.

## One-time setup (owner's existing machine)

1. Use this branch with an existing Python 3.12+ installation. No dependencies
   are downloaded. Create a private folder named `.bce-ann` under your home
   directory. Copy `docs/ann/preflight-config.example.json` into that folder
   as `preflight.json` and replace the placeholders using existing absolute
   model/runtime paths and an independently trusted runtime SHA-256. No automated
   search or role inference. The same model file may occupy multiple role slots.
2. Set caller workload SHA-256 and token limits (not raw prompt text). Use
   `{"mode":"auto","complexity":"medium"}`, or
   `{"mode":"manual","role":"Mediu","route":"cpu"}`, or
   `{"mode":"hybrid","complexity":"medium","allowed_routes":["gpu","cpu"]}`.
   These are requests, never evidence of route availability. Optional per-model
   `sha256`, existing private `policy_dir`, and integer `pid` are supported.
   PID must be explicitly selected and already running; do not launch anything
   for this report. PID witness is executable-image matching only, not a loaded
   library/ABI proof; macOS process witness remains unsupported.
3. On Windows double-click `docs/ann/ANS-Preflight.cmd`. It selects only an
   existing Python on PATH (skips the Windows Store alias), does not install
   anything, and leaves the terminal open for the report path. For Windows,
   Linux or macOS with existing Python use the same portable CLI:

```text
python -B docs/ann/local_preflight.py
python -B docs/ann/local_preflight.py --config /absolute/private/preflight.json --report-dir /absolute/private/reports
```

The report directory must already exist and be owner-private. Reports default
to the config's parent. Every call writes a unique create-only
`bce-ann-preflight-<uuid>.json` with a canonical body SHA256, and prints its
location. No overwrite or upload. Exit 2 means HOLD, even when the report was
successfully exported. Interrupted writes are not valid reports unless a complete
envelope with matching digest can be read. Hashes detect corruption, not
authenticity. Configuration is bounded, exact-schema and duplicate-key rejecting;
no imported measurement, backend command, URL, source report, or other unknown
field is accepted as evidence. Actual paths, PID, raw prompts and exception
messages are omitted; hardware details and pseudonymous SHA identities are
local private data, not anonymized. Do not upload these to public GitHub.

## Backend observer seam

`provider_observer.requirements(snapshot)` reports the missing evidence, not
invented values. Existing OS CPU/GPU/RAM/storage metadata are separate from
allocator capacity; a successful process image witness does not attest loaded
modules, session state, ABI, residency or native lease.

`assess_candidate(snapshot, route, binding, observation)` is an in-process
contract validator for future provider adapters, with no executable CLI import.
It requires the selected registered model/map/runtime/host/volume/workload
and process witness, exact MANUAL route or HYBRID allowlist (AUTO explicit
complexity); verifies matching registration identities; delegates all route
strategy, exact adapter/session, ABI, live engine budget, <=2s fresh sample,
empty lifecycle and fit checks to the existing ANS-07 observer contract.
Even complete matching caller-supplied values return
`OBSERVATION_CONTRACT_MATCH_NOT_ADMITTED`, authority=false. No authenticated
adapter is implemented or dynamically loaded; no new model/index, observation,
reservation, runtime invocation, socket request, model launch or inference.
Exported snapshots and their digests are never dispatch authority.
A real adapter must independently verify its code and loaded dependencies,
prove source identity and process/session freshness, authenticate allocator and
residency evidence, hold source custody and revalidate the exact route before
any separately authorized dispatch. ANS-07c historical CPU qualification is
not owner-host or provider evidence.

Windows launcher execution and actual owner hardware/model/provider qualification
remain NOT_RUN unless separately evidenced. First owner preflight is the next
practical step; no repeat of prior Windows runner model-load experiments.
