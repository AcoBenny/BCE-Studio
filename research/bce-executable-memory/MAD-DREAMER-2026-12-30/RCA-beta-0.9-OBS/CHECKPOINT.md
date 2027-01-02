# RCA Beta 0.9-OBS — real host observability

Parent: d7d531c6c0bf9ef56c46f67d0a66b9c3e4cf8f13. Date: 2027-01-02.
Scope: experimental additive source and receipts only, AcoBenny/BCE-Studio / research/bce-cognitive-lab. No release mutation, installation, model call, P03, CI, merge, or external cost.

## Retained evidence

- LIVE / REL: 244 prior technical checks retained; exact candidate release/catalog/executor source refresh and six AEGIS module pins retained, not requalified.
- Current installed RCA-AUTO selector explicitly called once: version 0.9.0-rc.1, mode AUTO, cap 3, enabled true, EXPLICIT_LOCAL_SELECTION_ONLY, host_activation NOT_VERIFIED. No bridge attach or RCA cycle; existing live owner contract/journal/checkpoint/verifier not demonstrated.
- AEGIS is the sole GUIDED coordinator; AI-Psychiatry evidence-gate applied to withhold unsupported native claims. Neither establishes independently observable runtime control.
- The scoped callable tool inventory has no supported current ChatGPT native session/model-build/token-budget/intervention receipt channel. This is a bounded current-host observation, not a global claim that no host can expose such telemetry. No private chat logs or private model internals inspected.

## Material new result: alternative native telemetry interface

Installed `codex-cli 0.172.0-alpha.2` exposes the documented `codex exec --json` and experimental `codex app-server` interfaces. The stronger alternative is app-server v2 standard JSON-RPC, since its actual locally generated schema includes thread, turn, token, item and reroute notifications. Only --help, --version and local schema generation were executed; no app-server process, authentication change, model/list call or session was started.

Actual reproducible command (no inference):
```sh
codex app-server generate-json-schema --out /path/to/temporary-schema
python observer.py --schema-dir /path/to/temporary-schema
python observer.py </dev/null
python -m unittest -v test_observer
```

Actual schema audit: 7/7 named notification method field contracts present; hashes in schema-audit.json. The installed schema describes the thread model as configured/persisted, explicitly not per-turn execution telemetry; ephemeral describes disk materialization, not memory isolation.

| Requirement | Native app-server candidate | Current ChatGPT P03 evidence |
|---|---|---|
| Distinct thread/session | thread/started id, sessionId, ephemeral, lineage links | No observed host sessions or isolation |
| Model | Configured model/provider; model/rerouted notification | No exact served build/Instant identity |
| Tokens/time | thread/tokenUsage/updated cumulative totals, turn/completed durationMs when emitted | No current native measurements or guaranteed equal caps |
| Actions | item/started and item/completed action-like item instances | No complete action count or pre-action enforcement |
| Intervention | Existing RCA bridge reserve/finish/status and ACE/Alpha counters | Local metadata only; no native dispatch binding |
| Single coordinator/control | Explicit reviewed AEGIS/AI-Psychiatry control receipts required | No independent host evidence |

Subsequent event projection remains UNAUTHENTICATED_EVENT_STREAM unless a separately trusted transport/custodian binds the stream to the actual authorized execution. It does NOT generate HOST_TOOL_OBSERVATION receipts or infer isolation from ephemeral, a matching alias from exact model build, a token total from an enforced cap, or a tool-item count from all host actions.

## Narrow observer, no plugin edits

observer.py is a read-only standard-library projection intended for an externally supplied, bounded app-server notification stream from one thread and one turn. It does not launch/attach a model, dispatch actions, alter ACE/APM/Alpha or AEGIS/AI-Psychiatry, create authorization, read chat logs or persist raw event contents. It hashes identifiers and configured model/provider, emits allowlisted metadata only, does not examine reasoning/message content or tool arguments, rejects malformed/mixed/late/duplicate scoped events and regressing counters. Action-like item instances are explicitly NOT the complete host action count. Any projection remains partial; exact build, model isolation, control, intervention and resource caps are unverified. It cannot admit P03.

- 13/13 local software unit tests PASS (synthetic *parser inputs* only; not host/session probes or evidence of cognitive effects). Prior 244/244 unchanged, not pooled as a new live benchmark result.
- Actual generated-schema audit PASS and empty-input invocation HOLD_INCOMPLETE. No real native event stream provided; transport NOT_RUN.
- Unchanged ACT admission_gate.py fetched at parent and verified against Git blob efac84f0057f4870711c68e8780f6238c8172b24. Executed against host-observations.json: HOLD / EXACT_RELEASE_AND_HOST_LOADING / TWO_FRESH_HOST_ACTIVATION_PROBES.
- Graphify unavailable locally (command and graphify/graphifyy distributions absent); dependent graph qualification HOLD. No CI fallback.

## Decision and next route (no repeat loop)

1. **Current original P03: HOLD**; 0/24 sessions, 0/2 activation probes. Do not retry publication, refresh, local fixture qualification, or listener discovery without materially new evidence.
2. **Alternative app-server interface: GO for isolated experimental preparation only.** An owner-authorized driver could observe separate ephemeral processes/workspaces with no shared memory, independent canaries, a pinned verifiable model identity, externally enforced validated resource caps, and a single AEGIS coordinator/AI-Psychiatry veto. Bind actual model-facing tool dispatch/return to existing RCA bridge reservations and immutable ACE/Alpha checkpoint digests; custody must be independent of the model, with no new production journal or budget reset. Existing bridge status is the local half of this chain, not proof of dispatch. The observer is only the native event projection half; capture/correlation, authentic provenance, cost/account/model availability, true context isolation and enforcement remain unqualified. Interrupt support is cancellation, not proof of a strict budget.
3. Reopen original admission only if a supported independently reviewable host channel can prove exact original Instant build/configuration, context isolation, real interventions, and comparable resource envelope. If the alternate harness is the only feasible execution path, require explicit separate scope/authorization and no-cost/model eligibility before any model call; its results cannot substitute for P03. Keep exact gate and independent review requirements unchanged. No API billing, new tokens or alternate model assumed/authorized. No further work until one of these material prerequisites changes.

Official interface context (local generated schema is the primary version-specific evidence):
- https://developers.openai.com/blog/eval-skills
- https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server
