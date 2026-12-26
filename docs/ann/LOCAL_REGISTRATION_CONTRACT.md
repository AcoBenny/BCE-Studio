# ANS-09 — local model registration / admission preflight

Registration is an owner-initiated read-only snapshot, not an installed-model
database or a backend permit. No filesystem discovery scan, downloading,
model copying, tensor materialization, provider launch or inference. Explicit
Rapid/Mediu/Complex slots can point to the same GGUF; repeated identical paths
share a held descriptor and stream hash within that invocation. Different paths
are independently verified. An unknown architecture or invalid file remains HOLD.
No automatic fallback to another role or backend.

Use Python 3.12+ from the ANN branch (existing source dependencies). Example:

```powershell
python docs/ann/local_registration.py --rapid "C:\models\rapid.gguf" --mediu "C:\models\medium.gguf" --complex "C:\models\complex.gguf" --runtime "C:\runtime\llama.dll" --runtime-sha256 EXPECTED_SHA256 --workload-id PROFILE_SHA256 --prompt-tokens 512 --output-tokens 128 --mode auto --complexity medium
```

Replace both SHA256 placeholders with 64 lowercase hex characters from a trusted
runtime source and a caller-defined workload profile respectively. A runtime
header match is not ABI or provenance verification. Optional per-role
`--rapid-sha256`, `--mediu-sha256`, `--complex-sha256` compare expected bytes;
without them the model is identified, not provenance-qualified. Manual mode
uses `--mode manual --role Mediu --route cpu`; hybrid uses
`--mode hybrid --complexity medium --allow-route cpu` (repeat allow-route).
Names are requests, not evidence that these routes exist. AUTO uses explicit
caller complexity, not an unqualified classifier. A single explicit runtime
artifact is used for the roster; a multi-runtime observer is future work.

- Backend Bridge held files + corrected ANS-08 Model Map bind canonical full
  source SHA256, full map SHA256 and complete macro operator topology. Held-file
  identities are rechecked before emitting the snapshot. No tensor index replica.
- Hardware Discovery supplies actual visible host and model volume identities;
  OS RAM is not engine budget. Missing identity is not synthesized. Governor
  previews an empty qualified route roster when prerequisites are complete.
- Optional existing private `--policy-dir` enables prospective PolicyMemory
  scope identity only with coherent host and verified same SSD volume for
  model and policy store. Cross-volume or unknown storage stays HOLD for memory;
  this is not a hardware restriction on registration. Changed model/map/runtime/
  hardware/volume/workload/role or token limits changes the exact scope. The
  origin MEASURED denotes future eligible scope, not measured data. No store
  reads, writes, observations, recommendations or stale-policy deletion happen
  absent a qualified candidate. Existing policy strategy key additionally binds
  exact route, schedule, budgets; never use the scope alone for dispatch.
- Stdout JSON (owner may redirect locally) contains no owner paths or raw prompts;
  exit 2 means HOLD. Receipts cannot grant authority, prove availability or be
  reused after restart as permits. A new invocation hashes the existing files
  anew; avoid expensive full scan by selecting only the explicit roster.

ANS-07c historical CPU load/release receipt remains valid solely in its original
pinned runner scope. ANS-08 metadata-only receipt remains structural. A local
backend observer must qualify ABI, engine budgets, runtime/model/live instance
identities and empty residency before real admission, followed by immediate
freshness/revalidation, exact schedule coverage and single-resident lifecycle.
No owner runtime or inference qualification was attempted in ANS-09.
