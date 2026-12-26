# ANS-06 — Universal Hardware Adaptive / metadata-only pilot preflight

Owner decision: zero laptop-specific hardware ceilings or model/vendor/OS lock-in. Windows
Native is the first *qualification target*, not a product restriction. Preserve the existing
BCE model map, COG004 admission and PolicyMemory, not a new index or runtime.

## Portable discovery contract
`hardware_discovery.py` selects an injectable platform probe. The report distinguishes
visible OS observations from unknown engine budgets. No automatic provider execution,
downloads, drivers, model loading or inference. Only existing local metadata commands,
bounded timeouts and roster size; no shell. No raw machine IDs, device UUIDs, model paths
or prompts are exported; identity digests are local pseudonyms, not anonymization.
Do not publish actual host reports without owner approval.

| Host | Metadata path | Qualification |
|---|---|---|
| Windows | COG004 GlobalMemoryStatusEx; fixed PowerShell CIM CPU/video; volume-to-disk/physical-media association | fixture-tested; physical NOT_RUN |
| Linux | COG004 proc-meminfo and visible cgroup-v2 root cap; PCI display/accelerator classes, CPU info; local block rotational/UUID | executor metadata smoke; physical GPU NOT_RUN |
| macOS | sysctl CPU/total memory, system_profiler display metadata, diskutil volume info | fixture-tested partial, available RAM/full host/GPU identity HOLD |
| NVIDIA on hosts with local nvidia-smi | UUID hash, bus, driver, observed total/free VRAM | OS_ONLY, never engine budget |
| Other GPU/accelerator APIs | detected OS devices where visible; CUDA/ROCm/Vulkan/Metal/DirectML/CPU backend capabilities NOT_QUALIFIED | adapter qualification pending |

Windows storage association requires unambiguous exact disk/physical media IDs; Linux
nonrotating local block metadata is SSD-class evidence, not NVMe bandwidth proof;
layered/virtual/missing volume media UNKNOWN. HDD can be planned if a qualified backend
provides an exact route; SSD-only persistent learning is intentionally held on HDD/unknown.
No unverified assumption that integrated/Apple/SoC GPU memory is independent VRAM.
Linux PCI and Windows video inventories are not comprehensive NPU/SoC enumeration.
Unknown identity yields HOLD; no guessed GPU API or available VRAM. Visible metadata
fingerprint binds host pseudonym, OS/arch, CPU inventory/process CPU visibility, visible RAM
total and visible accelerator/driver descriptors. Free RAM/VRAM fluctuations do not
change it. Static identity changes produce a new digest; volume identity independent.
This is not physical hardware attestation or proof of complete physical inventory.
A qualified backend must independently bind its device/engine/session and exact allocator
budget before constructing a trusted Route. Metadata reports cannot authorize a route.

## Selection / memory
AUTO uses explicit caller complexity and comparable same-runtime routes. MANUAL exact
role+route. HYBRID caller complexity + nonempty allowlist of exact routes, selective
persistent advice inside allowlist only, mandatory revalidation and no fallback.
Separate from CPU/GPU HYBRID placement. Model/map identity survives hardware changes;
strategy/admission scope does not. New hardware or volume causes a distinct PolicyMemory
key; lookup/observe/recommend reject plans inconsistent with current sample. Old bounded
records are retained until exact invalidation/eviction; no bulk destructive reset.
Shared/unknown GPU memory remains HOLD (joint-memory accounting deferred). No real
backend dispatch, source or neural operator skipping.

## Local preflight
From repository root, using an existing local folder and optional existing artifacts:
```sh
python -B docs/ann/hardware_discovery.py --folder /existing/local/folder --output preflight.json
python -B docs/ann/hardware_discovery.py --folder /existing/local/folder --model /existing/model.gguf
python -B docs/ann/hardware_discovery.py --folder /existing/local/folder --runtime /existing/runtime --runtime-sha256 EXPECTED_SHA256 --provider LOCAL_GGUF
```
Header-only GGUF default; --full-hash explicitly authorized for exact fingerprint.
The existing ANS-05 runtime metadata probe checks expected SHA, not provider ABI, capabilities
or executable availability. Runtime artifact bound by ANS-05 64 MiB limit; larger real runtime
artifacts need a separately qualified identity contract. Output is create-only local JSON
(or stdout); interrupted export may be incomplete, never considered admission authority.
Exit 2 intentionally indicates execution HOLD even when report is generated.
Synthetic selection example:
```sh
python -B docs/ann/navigator.py run --synthetic --store-dir /existing/private/ssd --mode hybrid --complexity simple --allow-route Rapid-CPU
```
No conversion, CI, new model, Rust build, costs or real inference. Context7 PARK.
