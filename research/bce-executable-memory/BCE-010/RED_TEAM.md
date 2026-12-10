# BCE-010 | Proportional author-executed RED TEAM
Target: SHA256SUMS-pinned BCE-010 sources using exact frozen BCE-009 imports. Disposable fixtures; no real user data. No independent review.

| Case | Expected / observation | Status |
|---|---|---|
| RT01 cooperative simultaneous writes | 4 processes, 24 acknowledgments and 24 actual persisted proofs | PASS fixture |
| RT02 gate contention + holder kill | HOLD during lock, successful query after death | PASS fixture |
| RT03 precommit forced exit | exit 17; original proof persists | PASS fixture |
| RT04 postcommit before index | exit 23; committed new fact found, same content ID and address | PASS fixture |
| RT05 post-revoke before index | exit 23; revoked route UNKNOWN, independent route OK | PASS fixture |
| RT06 corrupt/missing/empty store | stale identity and changed external digest detected; no silent reinit | PASS fixture |
| RT07 over-limit worker | CPU exit, memory error, wall timeout, file EFBIG, output overflow/actual packet and work cap HOLD, no accepted partial packet | PASS Linux |
| RT08 source unchanged | source digest identical on closed trusted fixture before/after queries | PASS fixture |
| RT09 HDC budget bug | initial API test FAIL; fix route limit and rerun 13 checks | FIXED, negative retained |
| RT10 local API safety | foreign Origin, mutation flag, oversized JSON, internal probe mode rejected | PASS fixture |
| RT11 browser live | administrator blocks Chromium navigation; log preserved; no replay | HOLD |
| RT12 Windows native job object | implementation draft; no native proof here | NOT_RUN |
| RT13 uncooperative writers/hostile store/power loss | no authentication or physical disruption test; no claims | HOLD |
| RT14 full server/aggregate resources, independent evaluation | parent not hard capped, identity/separation not demonstrated | HOLD |

Actual raw observations: hardening_results.json, reader_results.json, regression_runtime.json, counterexamples_010.log, reader_live_blocked.log. 4555 frozen-runtime regression counters match; 88 new hardening +13 API assertions. No scope waiver. All prior BCE-009 negative evidence and Grok advisory reconciliation immutable.
