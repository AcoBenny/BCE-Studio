# BCE-008-B proportional RED TEAM | self-executed fixtures, not independent review

Target: exact core.py/test_core.py/reader.html/serve.py in SHA256SUMS.txt. Owner scope: private research only, no real production faults. Seed 80082 (core), 80083 (benchmark). Python trusted single-writer fixture. Actual evidence results.json, recheck.json, reader_tests.json, benchmark.json, legacy_recheck.json. Historical baseline BCE-008-A immutable.

| Risk / case | Control and actual observation | Verdict |
|---|---|---|
| RT01 stale or readdressed cell after restart | restart, address_stable, rebuild_equivalence and same_id | PASS fixture |
| RT02 clue false negative after mutation | 600 add/revoke iterations against full exact scan and independent inverted intersection | PASS fixture |
| RT03 cyclic propagation | 40 generated graphs, all 49 ordered pairs vs BFS; reachable cycle, budget HOLD | PASS fixture |
| RT04 unbound / ill-typed / arbitrary opcode | bad_type, bool_type, double_negation, unbound, guard_type, bad_op, bad_guard_variable, malformed shape | PASS fixture |
| RT05 false macro / guard loss | macro_injection rejected, guard_unfold and guard_after_learning, learned_reused across restart | PASS fixture |
| RT06 source revocation and alternate proof | specific_invalidation, transitive_invalidation, alternate_proof, no_stale, unrelated and independent macro survival | PASS fixture |
| RT07 invalid numeric/contradictory inputs | rational oracle, zero resistance, noncanonical quantity, dimension mismatch, explicit signed conflict, quantity conflict and resolved conflict | PASS fixture |
| RT08 rollback / digest tamper | capacity_rollback, rollback_consistency, restart_after_rollback, corrupt_cell_digest, revoke_persists | PASS fixture |
| RT09 external writer | external_change_hold after second connection committed; true concurrent race/power loss not exercised | PARTIAL |
| RT10 local UI mutation/data scope | rejected foreign Origin, mutation flag, oversized body; real API proof and arithmetic; replay reader inspect/zoom/mobile width | PASS listed fixture; native live browser HOLD |
| RT11 resource exhaustion | budget and capacity tests; trace/sort/memory/HTTP timeout limits not fully bounded | PARTIAL |
| RT12 baseline challenge | flat/inverted/tree equality; BFS much faster; no hardware or AI speed claim | PASS measurement; optimization not qualified |
| RT13 malicious DB or unsafe host | digest catches accidental alteration; trusted registration, no eval; no hostile-store authentication or formal threat-proof | HOLD |
| RT14 independent semantic QA | no distinct evaluator with exact revision access | HOLD |

No release decision from this self-test. A separately verified test algorithm is not a separate evaluator. No claim of full ACP mediation, plugin isolation or independent certification.
