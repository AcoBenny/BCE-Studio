# ANS-07 — BCE-ANN-PILOT-1

Universal owner-selected local backend pilot, Windows Native first physical qualification
(no restriction to an RTX/Legion/CPU/vendor). Source anchor 466e1ec. No launch, load,
unload, socket request, model download or inference. No provider is newly admitted.
The existing ANS-05 source catalog rejects original GGUF for BCE C17/Hybrid and symbolic
Rust Native; do not rebrand these as real GGUF backends. LOCAL_GGUF is a candidate, not an
installed-runtime or capability claim. No automatic third-party runtime selection.

## Read-only evidence stages

| Stage | Implementation | What remains HOLD |
|---|---|---|
| Host | ANS-06 hardware discovery / actual OS metadata | Unknown host/volume, shared GPU and real engine budgets |
| File identity | ANS-05/C13 HeldFile, full streamed SHA-256 compared with owner-supplied digest; existing map projection | No trust of caller-claimed digest, no authenticity/loaded-image proof |
| Native header | bounded PE x86/x64/ARM/ARM64, ELF common architectures, thin Mach-O header | Full loader ABI, dependencies, emulation, fat Mach-O, unsupported arch |
| Process witness | explicit existing PID, Linux /proc image inode/start time; Windows limited-information process image/start time | Loaded modules, in-memory image, engine session, residency and allocator |
| Observer contract | exact model/map/runtime/host/volume/workload/adapter/process/session/strategy binding | Trusted provider-specific observer/transport and independent verification |
| Fit/lifecycle | COG004 fit predicate, fresh exact sample, declared EMPTY/single-residency boundary | Actual authenticated budget and empty/native lease proof |
| Execution | no reservation, no launch/no inference | All real execution |

The pilot opt-in runtime path + expected digest allows streaming large existing artifacts
within C13's inherited 64 GiB hash envelope (ANS-05 generic probe retains 64 MiB).
No whole-file allocation, no large download. Runtime artifact may be an executable or
library; native header match proves only the checked container/machine/byte-order metadata,
not ABI compatibility with a model/provider. Header parsing is intentionally bounded, not a
full executable validator. Process witness checks identity twice around held-file rehash;
does not prove immutable executable memory or all loaded dependencies. Windows process
query uses PROCESS_QUERY_LIMITED_INFORMATION only, no privilege escalation or process
control. Linux executor process probe tested on the existing Python executable, not an AI
backend. macOS process witness and Windows physical behavior NOT_RUN.
Raw filesystem paths, IDs and private logs are not exported by the new pilot report;
SHA identities are local pseudonyms, not anonymization. Do not publish actual reports.

## Observer boundary (portable future provider adapters)

BCE-ANN-PILOT-OBSERVER-1 is a proposed in-process observer contract, not an implemented
llama.cpp/LM Studio/Ollama transport or an authenticated provider ABI. A real adapter must
independently prove its exact code identity, protocol/ABI and native loaded dependencies,
runtime executable/process creation identity, model/map identity, current session, device,
validated full route/workload and current hardware/volume before returning observations.
The host must authenticate provider-specific evidence; never infer GPU budget from nvidia-smi
or infer empty model state from a healthy process. No JSON import route to admission.
`assess_engine_observation(binding, route, observation)` is a contract validator only:
requires non-admitted candidate Route, exact existing plan-contract SHA (schedule/needs/
placement/strategy), explicit LIVE_ENGINE budget origin, same session/process/runtime/
model/map/adapter/hardware/volume/workload scope, synchronized <=2s monotonic observations
and explicit EMPTY with zero residents/pending operations and no native lease. It reuses
Governor's extracted fit_route and COG004 budget arithmetic with an ephemeral fit-only
descriptor; it never creates/reserves/registers a route. Even a matching input returns
OBSERVATION_CONTRACT_MATCH_NOT_ADMITTED, authority=false, CALLER_SUPPLIED_NOT_AUTHENTICATED.
Failed/missing/changed/stale or unverifiable data HOLD, no fallback. Shared/unknown VRAM
HOLD, SSD-only persistent learning retained. Physical serialization, session leases,
source handle transfer and unknown-effect recovery remain future provider responsibilities.
Only an independently qualified live adapter and explicit authorization may advance those
stages. This module cannot call model generation.

## Owner local pilot (no inference)

Run on an existing checkout of the ANN branch and a local Python 3 installation. Supply
an existing exact runtime executable, owner-verified SHA-256, optional existing backend
process PID, and existing GGUF path (header only by default).

PowerShell, after substituting actual paths/verified digests:
```powershell
python -B docs/ann/pilot_qualification.py --folder "D:\\Models" --provider LOCAL_GGUF --runtime "D:\\Backend\\backend.exe" --runtime-sha256 OWNER_VERIFIED_SHA256 --model "D:\\Models\\model.gguf" --output pilot-preflight.json
```
If the exact backend process is already running and its PID is known, add `--pid PID`.
Do not start a provider to satisfy the probe without owner authorization. Add
`--full-hash --model-sha256 OWNER_VERIFIED_MODEL_SHA256` for full map/digest comparison;
`--full-hash` alone identifies the exact file but provides no independent expected digest.
Directory-only preflight is supported (`--folder ... --output pilot-preflight.json`).
Report is local, create-only; exit 2 always means real provider execution remains HOLD.
The report is evidence for choosing a concrete existing provider adapter, not authorization
or proof of real load. Do not provide image paths or process details in public GitHub.

## Completion gates

Preparation: exact source, focused tests and Graphify G01/G02 local sync/remote readback.
Real pilot remains HOLD until the owner provides local access or redacted preflight with
provider name/version, actual existing artifact and model identities. Then qualify the
provider-specific read-only ABI/session, engine budget and residency evidence rather than
replay synthetic stages. Real inference/physical load separate owner authorization.
Context7 PARK. No CI, cost, new models, Rust build, merge or converter edits.
