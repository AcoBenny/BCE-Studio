# AR11.2 — local C17 CLI bridge (source-only)
    
**State:** IMPLEMENTED / INTERNAL FOCUSED PASS / GRAPHIFY FRESH. Not an installed or certified model service. Contract [AR11.1](AR11-LOCAL-BRIDGE-CONTRACT.json) remains historical and unrelaxed.

- Base `11b332e437e0fed1be84468aa94b04e0270e74e2`; source `776290b57c1210376cb4d48baee9383a72dd1ed9`. New `app/local_cli.py` and `app/tests/test_ar11_cli.py` only. Existing Arena, converter, Rust R2.1, package manifests, Llama adapters, and rights authority unchanged. No model acquisition, build, release, merge, or Stable.
- Source CLI `BCE-AR11-CLI-1` uses existing Center command validation and private child supervisor, fresh exact authenticated C17 load only; no arbitrary URL/port, attachment, new listener, public access, browser, automatic activation, creation consent, conversion, or route fallback. Owner selects existing workspace/profile, exact independent Brain/source/plan/profile digests, budget 1–128 MiB, mode c17 and source scope. Token stays in memory; session token is not OS isolation.
- `capabilities` negotiates the actual ready identity and exits; `generate` repeats fresh owner-bound load in a new one-shot session then sends exactly one strict bounded JSON POST, persist=false. No retry on unknown outcome. The existing BrainReader/owner/profile authority still governs actual inference; a load receipt is not a live lease. Cooperative child stop; timeout produces HOLD and requires owner reconciliation, never force-kill or replay. No raw child logs, token, prompt, or filesystem paths are returned; model text is the experimental result, not a truth claim.
- `generate` reads one UTF-8 JSON object at stdin EOF with exactly `prompt` (1–4096 chars) and `limit` (integer 1–512); max 16,384 bytes for input and resulting wire request. CLI produces a single JSON record. Exit 0 only for READY_EXPERIMENTAL / COMPLETED_EXPERIMENTAL, 2 for refusal or HOLD; HTTP 200 UNKNOWN/REFUSED not success. Selected and generated IDs are actual, truth=null. Only verified projection of load receipt returned, no arbitrary backend metadata. Requests serial; startup 120 s, HTTP generation socket timeout 120 s, cooperative shutdown wait 150 s. No streaming, persistent session, API equivalence, or agent integration.

## Owner invocation (trusted source checkout; example, not a qualified Windows run)

Set owner-provided values in PowerShell; paths must be real absolute external paths, existing profile, exact prior independently authenticated identity. Do not copy placeholders as actual values. No creation, rights grant, or GGUF download by this CLI.

```powershell
$owner = @(
  '--mode','c17','--scope','SOURCE_ONLY_HOLD_REFERENCE',
  '--workspace',$Workspace,'--brain',$Brain,
  '--brain-sha',$BrainSHA,'--source-sha',$SourceSHA,
  '--plan-id',$PlanID,'--profile',$Profile,
  '--profile-digest',$ProfileDigest,'--budget-mib',$BudgetMiB
)
python -B app/local_cli.py capabilities @owner
# UTF-8 JSON on stdin (ASCII fixture example); owner supplies actual prompt.
'{"prompt":"Once upon a time","limit":8}' | python -B app/local_cli.py generate @owner
```

## Evidence / limits

[AR11.1 existing 24/24](AR11-LOOPBACK-PROBE-RECEIPT.json) preserved without replay. New **13/13 unittest PASS**, Linux Python 3.12.16; pinned real HTTP server and Adapter.call with synthetic model/state, mocked child lifecycle. Focused command: `python -B -m unittest discover -s app/tests -p test_ar11_cli.py -v`. 72 preexisting local source/asset files matched exact base blobs; no download or general model inference. New cases: strict input; state binding; receipt binding; capabilities no generation; exact projection and no persist; wrong state no POST; HTTP 400 no replay; UNKNOWN not success; wrong route no replay; timeout no replay; child exit before connection; owner policy and cooperative cleanup; truth/persist rejection. Real HTTP 403/404 controls retained from AR11.1, not replayed. Actual CLI launch with real model, Windows lifecycle and external client usage NOT_RUN. Historical Stories260K C17/Hybrid evidence retained, not a current Brain custody claim. Hybrid not exposed, Gemma4 HOLD, AR09 delivery PARK. AR10 physical / O2 O3 independent / HOLD_REFERENCE / R2 / strict KQ EOS / 60 ASTRA unchanged.

Graphify: local unavailable (no exact full checkout, no graphify module). Only standard public Ubuntu-24.04 job [51925987518](https://github.com/AcoBenny/BCE-Studio/actions/runs/51925987518) SUCCESS, one attempt, 20 min cap, no paid fallback; billing not directly visible. Graph-only commit `05e6cf1cb2357877749e56526e0f6419647ab4fe`, parent request `db3831dbf945abab829f5baa5578e88a2428c27f`. Independent remote inventory SHA matches G01 654 files `1ac50e218df463e54c423994a6db14a5c2609e6542a1e8fc7fbef5ba097e2f17`; G02 790 files `f0fffac29fbc0bddd2472fc04d4f90f64adf66b80e1d5d8fd001c676bdb6b4a8`; common graph hash `7ad3f8da66b9ceac81cdb054d605e04051a47915eebf4a69536e0fe2c47f6291`. G02 2 parsed, 788 reused, no removed. Both checks PASS in workflow; canonical remote inventories recomputed independently. Subsequent docs only preserve FRESH.

**NEXT:** AR11.3 qualify the owner-supervised real C17 CLI against the exact available local Stories260K Brain (if unavailable PARK physical qualification, no download/replay); prepare owner-authorized same-host stdio adapter only after explicit CLI capability and refusal gates. Hybrid requires separate contract and owner activation, not automatic. No public endpoints or Stable.
