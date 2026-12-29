# G16.6R — Windows Native harness-first endpoint
Date 2026-12-29. AcoBenny/BCE-Studio, the-impossible-dreams-about-me only.
Anchor `267e25a580117ab41341c9af7a4e6d98bc1a2719`; source `cc064c746ed787f3a8d678020ff2e18191d225f8`.
Disposition: PASS_SCOPED_WINDOWS_HARNESS_ENDPOINT_CONTRACT; actual named harness interoperability and real model inference NOT_RUN; original product NO_CHANGE.

## Contract
Opt-in source gateway `genesis/harness_endpoint.py` delegates to original ANN controller and native bridge, not conversion/C17. It checks 23 original source pins and keeps existing runtime archive/model identity, tokenizer/template, resource admission, native owned Job, cancellation and release requirements. Explicit roles Rapid/Mediu/Complex (configured aliases, not an automatic selector), CPU-only cold, no persistent session, no automatic fallback. Context 0 for original AUTO admission or 256/512/1024/2048/4096, 1..8 threads. Only qualified original completion + owned exit + witnessed dispatch/counters may authorize final success. Model-free capability metadata does not admit a model.

- Bind IPv4 127.0.0.1 only; strict Host/Origin checks and owner-supplied 32–128-character URL-safe bearer. Token is consumed from environment before original child launch. One trusted local owner boundary, not a multi-tenant service.
- GET /v1/models (configured aliases NOT_ADMITTED), GET /v1/bce/capabilities (explicit supported subset), POST /v1/chat/completions (JSON or SSE, observed text deltas, optional usage), POST /v1/bce/cancel with exact request identity. Client may supply a unique UUID32 in X-BCE-Request-ID. Stop request is not a release receipt; incomplete/error streams never emit [DONE]. Disconnect/deadline handled, no global process kill.
- Finite 8 HTTP workers, 10 s socket timeout, 1000 s turn deadline, 32768-byte body, original message bounds of 17 messages and 12000 UTF-8 bytes, 4096 unique request IDs per gateway lifetime, one active gateway lease, original busy/quarantine guards.
- Text-only original alternating-message contract. Temperature 0, seed 1 and n=1 only; max_tokens or max_completion_tokens. Unknown fields, unsupported sampler/schema, tools/functions/tool roles, unknown model alias fail closed. Native tool support and actual client/model capability not assumed from backend name or header. No tool execution in BCE.
- This is a restricted OpenAI-shaped endpoint, not certification of every OpenAI parameter or real Hermes/Locamaxxer compatibility. Existing UI/Alpha 2.4 package not modified. No new executable.

## Windows evidence and custody
[Hosted source tests](https://github.com/AcoBenny/BCE-Studio/actions/runs/52590479701), job 162730380409, successful standard Windows-2022, 20/20 final methods, 0.892 s test suite, no skips. 18 actual localhost HTTP fixture tests with authored completion evidence (not model inference). Two real original controller refusals: NOT_CONFIGURED and invalid runtime archive digest, before native dispatch (both zero); invalid archive case did not reach actual inference and is not an admission qualification. Original source custody PASS. Historical 721/721 retained, 741/741 total; local Linux developer transport runs not double-counted and Linux production expansion PARK. No model download, model bytes publication, Rust rebuild, merge, or original BCE/ANN/convertor source change. No physical qualification. No performance inference from test duration.
[Graphify hosted sync](https://github.com/AcoBenny/BCE-Studio/actions/runs/52590495644) G01/G02 FRESH, 74/74 scoped files, no parse errors. Exact receipts G166R_GRAPHIFY_EVIDENCE.json; source graph refresh 840fba0b72cd5fd9edbe05c2b51eac927e8eba40; graph publication 4e4790a7fb8d61754ae6681bb69c1b5d66860615.
Public standard Free First (expected USD 0, account-level billing not accessible); no paid fallback. See G166R_HOSTED_EVIDENCE.json.

## Owner-side opt-in trial (not executed here)
On Windows, from a checkout at this state, with Python 3.12 and an existing ANN configuration which already points to owner-controlled eligible runtime archive/model, set a private random bearer and choose a new owner workspace for this endpoint. Stop any previous controller before testing. Do not copy model, prompt, credentials or runtime paths to public logs. No installation or model download implied.
```powershell
$env:BCE_HARNESS_TOKEN = [string](py -3.12 -c "import secrets; print(secrets.token_urlsafe(32))")
$workspace = Join-Path $env:LOCALAPPDATA ("BCE-ANN-Harness-"+[guid]::NewGuid().ToString("N"))
# Replace the settings path with the existing owner ANN settings file.
py -3.12 -B docs/nexus-x10/genesis/harness_endpoint.py --settings "PATH_TO_EXISTING_ANN_SETTINGS.json" --workspace $workspace --port 8765
```
Client base URL http://127.0.0.1:8765/v1, privately provide the same bearer, use one configured alias with supported deterministic text-only parameter subset. The token must be supplied privately to the client by the owner; do not echo it in diagnostics. Original backend/model admission applies independently to each request. Require actual client request/stream/error evidence and real qualified inference before claiming compatibility. If client insists on unsupported fields or native tools, HOLD rather than silently dropping them.

## Next
G16.7R — exact warm-session economics linked to this new endpoint, preserving cold-zero and original G14.1/.2 native protections/counters. Live comparison only if an existing eligible Windows model/backend is available; otherwise HOLD/NO_CHANGE, no synthetic economic proof. Then G16.8R universal resource-first planner. Priority 1 Windows direct GGUF harness, priority 2 converter. Linux PARK. Principal roadmap 15/22 scoped closed, 17/22 reached; no inflated physical qualification.
