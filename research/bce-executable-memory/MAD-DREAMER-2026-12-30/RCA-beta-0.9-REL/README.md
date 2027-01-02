# RCA Beta 0.9-REL — guarded private release and refresh

Parent: e0d98725cf6689d21b8e42998ff951371060ae18. Date: 2027-01-02.
Authorized change: update the existing personal private RCA Experimental plugin only, 0.1.1 -> 0.9.0-rc.1. No new plugin, no Stable/CI changes, no merge, no model invocation or paid action.

## Release evidence

- The current plugin inventory and release source were read before mutation. The exact owned identity and original release matched the ACT pin; 8/8 catalog source files matched the installed 0.1.1 cache. USER scope and PRIVATE discoverability confirmed. All 17 ACT, 18 Beta and 11 Alpha local source files matched their parent GitHub blobs.
- Rebuilt the complete reviewed 16-file archive with build_candidate.py. Package receipt exactly matched the ACT receipt; SHA-256 bfda6c4a032d74389a35cebe0e3e99ca2cca53e2226fe75f26d9274e9c7e41a1. Archive integrity, portable root manifest, compatibility manifest, version and explicit-only invocation policy checked. No source modification.
- Called Plugin Creator update_plugin once with the exact existing plugin identity and exact observed expected_release_id; no deletions or sharing calls. Backend reported updated, current/latest release 0.9.0-rc.1. No replay. Readback confirmed exact identity, USER and PRIVATE remained unchanged.
- Complete catalog inventory/readback: 16/16 accounted for, 15/16 byte-identical to submitted text and one explained platform-generated difference in .codex-plugin/plugin.json: added "skills": "./skills". Root portable manifest, skill, policy, legacy, Alpha, Beta and fixture source exact. The added path names the same existing skill directory; no unexplained delta. No missing/size-limited files. Full audience enumeration endpoint returned HTTP 400 before and after, so full sharing membership is NOT_VERIFIED, not asserted unchanged. No sharing alteration performed; personal scope and private discoverability ARE verified.
- Release identifiers and owner details are not public repository contents. Redacted hashes and observed state in release-receipt.json; file statuses in catalog-readback.json. The private archive remains private. Do not copy the full catalog manifest or private upload record to GitHub.
- 209 prior technical PASS and 35 ACT/installed regression PASS retained, not rerun. No claim of new cognitive accuracy or fresh benchmark tests.

## Refresh and admission boundary

Cloud skill read after update returned the exact new published skill body, heading RCA 0.9.0-rc.1 and RCA-AUTO selector. This is a genuine cloud **source refresh**, not proof of automatic skill activation. The executor installation locator and filesystem still indicated 0.1.1 only; no 0.9.0-rc.1 cache. No supported host-refresh or fresh isolated ChatGPT session/authoritative model telemetry control was exposed in the available tools. No manual cache edit, forced restart, external API or synthetic model receipt.

- Cloud skill refresh: PASS.
- Executor cache refresh: HOLD_STALE_CACHE.
- Current host-loaded runtime version, actual model identity, real cycle/budget telemetry, and cross-session isolation: UNKNOWN/NOT_VERIFIED.
- Two live non-P03 probes: 0/2 executed, since isolation and actual runtime observation were not demonstrated. Previous local candidate probes remain valid solely as local fixtures, never substituted as host observations.
- P03: 0/24 sessions executed. Actual unchanged ACT admission_gate.py applied to host-observations.json. Result HOLD, EXACT_RELEASE_AND_HOST_LOADING and TWO_FRESH_HOST_ACTIVATION_PROBES missing; neither P03 execution nor causal claim authorized.
- Graphify local unavailable (command absent, graphify and graphifyy distributions absent), no CI fallback. HOLD dependent only.

## Next

GO private release publication and cloud source refresh. HOLD executor refresh, full audience membership enumeration, native runtime activation/isolation and P03. In a fresh ChatGPT conversation explicitly invoke the exact newly published private skill; do not republish or overwrite cache. Observe release identity and actual local executor/module source. Run exactly two non-P03 probes only if fresh host session isolation, exact Instant model, real counters/budget, one AEGIS coordinator and one AI-Psychiatry control can be independently observed. Otherwise stop these dependent obligations with explicit evidence, preserve existing GO. Future proof requires a supported host instrumentation channel or independently observed session evidence, not another local simulation. No promotion or benchmark until admission and separate authorization.
