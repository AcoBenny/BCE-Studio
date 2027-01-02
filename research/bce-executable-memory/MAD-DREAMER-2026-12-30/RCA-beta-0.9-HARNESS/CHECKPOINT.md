# RCA Beta 0.9-HARNESS — instrumented Codex transport and correlation

Parent: a668e04bc0343983976795b56679cdb837ccb5f1. Date: 2027-01-02.
Scope: additive experimental implementation and receipts, AcoBenny/BCE-Studio / research/bce-cognitive-lab. No release mutation, Stable change, P03, CI, merge, external inference or cost.

## Retained and observed

- Reuse REL/LIVE 244 technical checks, OBS 13 software checks and 7 structural notification contracts, not rerun. Local OBS observer Git blob 3b803182f6dd39d5b857536c292fa93ea81bcf8d equals the previously read-back GitHub source; pinned SHA-256 41bbf6e33e33a82530613c85cf940079431d12a0cbc4daeb1e36559d2f67bd9b.
- Installed activate.py explicit RCA-AUTO selection: 0.9.0-rc.1, cap 3, enabled true, EXPLICIT_LOCAL_SELECTION_ONLY, host_activation NOT_VERIFIED. One AEGIS GUIDED coordinator and AI-Psychiatry evidence gate; no runtime-control attestation, journal attach, owner verifier or true cycle executed.
- Actual installed codex-cli 0.172.0-alpha.2 local stdio JSON-RPC handshake: initialize -> validated reply -> initialized -> stdin closed -> process exit 0, reaped, temporary profile removed. Separate empty HOME/CODEX_HOME/workspace, environment allowlist with no inherited auth/API keys, analytics disabled. The reply confirmed the temporary codexHome. No model/list, thread/start, turn/start, resume, daemon attachment, or account/API/auth request was made by the harness. A network namespace isolation attempt was denied by the host; no bypass, no claim of network or model-context isolation.
- Two non-inference handshakes only: original implementation and final version after ensuring the OBS bytes are hashed and executed from the same read. Final exact transport source SHA-256 78e961ab6f5e284b3061233bcd5737df3fe7e3a8637015df03dd695c7d86033d. Actual final receipt transport-result.json: wall 399 ms (local handshake duration, NOT inference latency), process exit 0, no forced termination. Actual response passed through pinned observer: HOLD_INCOMPLETE, zero relevant model notifications, no thread/turn captured. Raw response and identifiers were not persisted.
- Correlator source SHA-256 f70870cc751d07a96ed3c4ae55b7e98e230adfefa8c9e35f153f77331edd253d. 15/15 local software contract tests PASS; synthetic parser/binding fixture inputs only, not host observations or model probes.

## Integration and limits

transport.py permits only initialize/initialized. It is an actually executed non-inference transport qualification, not an unrestricted model launcher. CorrelationRun in correlator.py is a read-only in-memory diagnostic, no production journal; it does not dispatch, reserve, finish, reconcile, refund, reset or authenticate events. The existing AEGIS bridge and owner/verifier remain sole authority.

For the bounded CONTINUE path an external authorized coordinator must:
1. Provide its existing before/reserve/pending status and reviewed AI-Psychiatry CONTINUE authorization. prepare() checks same owner/plan, one ACE unit and one RCA cycle, unchanged cap, exact pending attempt/checkpoint, control receipt and explicit turn/start RPC correlation keys. It binds them before caller dispatch without retaining prompt/tool content.
2. Externally dispatch the prepared RPC only if all independent admission/authorization/cost prerequisites are demonstrated. Provide actual matching response and event stream. complete() uses the pinned OBS projection, matches RPC ID, thread and turn, checks completed native projection, then checks the already independently verified finish snapshot (same counters, no refund/reset, cleared pending, changed checkpoint). A later cycle must begin at the exact previous finished view; duplicates, mixed IDs, veto, missing observations, drift, or uncertain finish close the diagnostic without replay.
3. Compare reported cumulative thread input/output tokens, turn duration and action-like item instances to requested caps. An over-threshold projection holds; being below a threshold does not prove hard enforcement, complete actions, exact served model, memory isolation or actual intervention. Configured model is hashed, not exact runtime build. This design does not yet connect an actual model-facing caller dispatch with production ACE/Alpha stores. The narrow observer accepts a single-turn projection; whole-session multi-turn custody, source authentication and actual runtime control remain separate requirements.

All data passed to the correlator is caller-custodied and unauthenticated; no HOST_TOOL_OBSERVATION receipt is produced. Fixture tests cover positive structural alignment only, veto, counter drift, refund/reset, duplicate reserve, absent binding, mismatched RPC/native turn, absent stream, uncertain finish, over-threshold, chain continuity, and source pin. No simulated evidence was fed to the admission gate.

## Admission

- Transport: PASS (non-inference local handshake and cleanup).
- Correlation code: PASS (15 local software tests), actual live ACE/RCA-to-model correlation: NOT_RUN/HOLD.
- Exact GPT-6.2 Instant build/configuration, externally verified distinct memory isolation, actual host token/action/time envelope, and no-additional-cost entitlement for inference: NOT_VERIFIED. A temporary unauthenticated profile cannot establish these properties. No model probes: OFF/AUTO 0/2; P03 0/24.
- Unchanged ACT admission_gate.py fetched and verified against Git blob efac84f0057f4870711c68e8780f6238c8172b24, executed against host-observations.json: HOLD / EXACT_RELEASE_AND_HOST_LOADING / TWO_FRESH_HOST_ACTIVATION_PROBES.
- Graphify command and graphify/graphifyy distributions absent locally; HOLD dependent, no CI fallback.

## Resume decision

GO local transport and experimental diagnostic source. HOLD live harness and original P03. Do not repeat release, OBS schema, handshake, fixture or model-list discovery absent a material prerequisite. Reopen live path only on supported independent proof of exact eligible model/build, matched fresh context isolation, no incremental charges, actual dispatch-control binding and enforced resource envelope. If such a channel is unavailable, PARK causal qualification and pursue owner-reviewed GUIDED-only candidate maturity without claiming causal improvement or promoting Stable automatically. Alternative scope cannot substitute for P03; separate authorization and independent review remain mandatory.

Reproduction without model inference:
```sh
python transport.py
python -m unittest -v test_harness
```
Both use the exact sibling OBS source. The transport is qualified on the observed Linux executor only; no Windows or other host qualification is claimed.
