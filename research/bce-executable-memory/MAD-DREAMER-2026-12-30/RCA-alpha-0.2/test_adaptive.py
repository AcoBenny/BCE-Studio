"""Deterministic executable tests; grading callbacks are local fixtures."""
import tempfile
import unittest
from pathlib import Path
import json
import subprocess
import sys
from unittest.mock import patch

from adaptive import AdaptiveController, make_contract, normalize_mode, digest, canonical


def contract(mandatory=None, optional=None, mode=5, **kwargs):
    return make_contract("fixture-project", "fixture-revision", "fixture-oracle-v1",
                         mandatory if mandatory is not None else {"a": []},
                         optional, mode=mode, **kwargs)


def oracle(issue, score=0, passed=(), ref="proof-1", verified=True, **extra):
    def grade(candidate):
        return dict(verifier_id="fixture-oracle-v1", candidate_digest=digest(candidate),
                    issue=issue, verified=verified, score=score,
                    passed=list(passed), refs=[ref], resolved=verified and issue != "baseline") | extra
    return grade


def start(c=None, path=None, score=0, passed=(), verified=True):
    g = AdaptiveController(c or contract(), path)
    g.baseline({"value": "baseline"}, oracle("baseline", score, passed, "proof-baseline", verified))
    return g


def finish(g, issue, score, passed=(), ref=None, candidate=None, strategy="initial", verified=True):
    ticket = g.reserve(issue, strategy)
    return g.finish(ticket, {"value": issue + strategy} if candidate is None else candidate,
                    oracle(issue, score, passed, ref or "proof-" + issue + strategy, verified))


class AdaptiveTests(unittest.TestCase):
    def test_selectors(self):
        for n in range(11):
            self.assertEqual(normalize_mode(n), (str(n), n))
            self.assertEqual(normalize_mode("RCA-" + str(n)), (str(n), n))
        self.assertEqual(normalize_mode(), ("3", 3))
        self.assertEqual(normalize_mode("OFF"), ("0", 0))
        self.assertEqual(normalize_mode("RCA-AUTO", 4), ("AUTO", 4))
        for bad in [True, -1, 11, 1.5, "RCA-N", "garbage"]:
            with self.assertRaises(ValueError):
                normalize_mode(bad)

    def test_hard_caps_all_fixed_modes(self):
        for n in range(11):
            g = start(contract({f"a{i:02}": [] for i in range(11)}, mode=n))
            for i in range(n):
                finish(g, f"a{i:02}", i + 1, ref=f"p{i}")
            self.assertEqual(g.spent, n)
            self.assertEqual(g.decision()["status"], "OFF" if n == 0 else "LIMIT")
            with self.assertRaises(RuntimeError):
                g.reserve("a10")

    def test_complexity_and_auto_cap(self):
        for c, expected, initial in [
            (contract(mode="AUTO"), "simple", 1),
            (contract({"a": [], "b": []}, mode="AUTO"), "moderate", 3),
            (contract({"a": [], "b": [], "c": [], "d": []}, mode="AUTO"), "complex", 5),
            (contract(mode="AUTO", uncertainty=True), "complex", 5),
            (contract({"a": [], "b": [], "c": [], "d": []}, mode="AUTO", auto_cap=2), "complex", 2),
        ]:
            self.assertEqual((c["complexity"], c["initial"]), (expected, initial))

    def test_auto_extends_only_for_eligible_work(self):
        g = start(contract(mode="AUTO", auto_cap=3))
        self.assertFalse(finish(g, "a", 0))
        self.assertEqual(g.decision()["status"], "HOLD_UNRESOLVED")
        g.reconsider("a", "new", ["changed-observation"])
        self.assertTrue(g.decision()["extend"])
        self.assertTrue(finish(g, "a", 1, ["a"], strategy="new"))
        self.assertEqual((g.spent, g.decision()["window"], g.decision()["status"]), (2, 2, "COMPLETE"))

    def test_baseline_completion_zero_cycles(self):
        g = start(contract(mode=0), passed=["a"])
        self.assertEqual(g.decision()["status"], "COMPLETE")
        self.assertEqual(g.spent, 0)
        with self.assertRaises(RuntimeError):
            g.reserve("a")

    def test_baseline_required(self):
        g = AdaptiveController(contract())
        self.assertEqual(g.decision()["status"], "BASELINE_REQUIRED")
        with self.assertRaises(RuntimeError):
            g.reserve("a")

    def test_unverified_baseline_no_best(self):
        g = start(verified=False)
        self.assertIsNone(g.best)
        self.assertTrue(finish(g, "a", -10, ["a"]))

    def test_corrupt_contract_or_owner_mismatch(self):
        c = contract()
        c["cap"] = 10
        with self.assertRaises(ValueError):
            AdaptiveController(c)
        with self.assertRaises(ValueError):
            contract({"a": ["b"], "b": ["a"]})
        with self.assertRaises(ValueError):
            contract({"a": ["b"]}, {"b": []})

    def test_regression_in_score(self):
        g = start(contract({"a": [], "b": []}), score=10)
        self.assertFalse(finish(g, "a", 9, ["a"]))
        self.assertEqual(g.best["proof"]["score"], 10)

    def test_regression_in_gate_set(self):
        g = start(contract({"a": [], "b": []}), score=10, passed=["a"])
        self.assertFalse(finish(g, "b", 20, ["b"]))
        self.assertEqual(g.best["proof"]["passed"], ["a"])

    def test_gate_improvement_same_candidate(self):
        g = start(contract({"a": [], "b": []}), score=10)
        self.assertTrue(finish(g, "a", 10, ["a"], candidate={"value": "baseline"}))
        self.assertEqual(g.best["proof"]["passed"], ["a"])

    def test_changed_text_without_objective_progress(self):
        g = start()
        self.assertFalse(finish(g, "a", 0))
        self.assertEqual(g.best["candidate"], {"value": "baseline"})

    def test_same_candidate_score_inflation_rejected(self):
        g = start()
        self.assertFalse(finish(g, "a", 100, candidate={"value": "baseline"}))

    def test_duplicate_evidence_rejected(self):
        g = start()
        self.assertFalse(finish(g, "a", 100, ["a"], ref="proof-baseline"))

    def test_discovery_receipt_can_validate_once(self):
        g = start()
        t = g.reserve("a")
        g.discover(t, ["child"], ["inspected-receipt"])
        self.assertTrue(g.finish(t, {"value": "proved"}, oracle("a", 1, ["a"], "inspected-receipt")))
        self.assertEqual(g.decision()["status"], "COMPLETE")

    def test_retry_receipt_can_validate_once(self):
        g = start()
        finish(g, "a", 0)
        g.reconsider("a", "new", ["changed"])
        self.assertTrue(finish(g, "a", 1, ["a"], ref="changed", strategy="new"))
        self.assertEqual(g.decision()["status"], "COMPLETE")

    def test_unverified_high_score(self):
        g = start()
        self.assertFalse(finish(g, "a", 9999, verified=False))
        self.assertEqual(g.best["proof"]["score"], 0)

    def test_candidate_isolation(self):
        g = start()
        c = {"nested": [1]}
        self.assertTrue(finish(g, "a", 2, ["a"], candidate=c))
        c["nested"].append(2)
        b = g.best
        b["candidate"]["nested"].append(3)
        self.assertEqual(g.best["candidate"], {"nested": [1]})

    def test_binding_bad_issue_digest_verifier(self):
        g = start()
        t = g.reserve("a")
        for bad in [oracle("b"), oracle("a", candidate_digest="bad"),
                    oracle("a", verifier_id="other"), oracle("a", score=True)]:
            with self.assertRaises(ValueError):
                g.finish(t, {}, bad)
        self.assertEqual(g.spent, 1)
        self.assertEqual(g.decision()["status"], "PENDING")

    def test_independent_mandatory_survives_two_stagnant_cycles(self):
        g = start(contract({"a": [], "b": [], "c": []}))
        self.assertFalse(finish(g, "a", 0))
        self.assertFalse(finish(g, "b", 0))
        self.assertEqual(g.decision()["issue"], "c")
        self.assertTrue(finish(g, "c", 1, ["c"]))
        self.assertEqual(g.decision()["status"], "HOLD_UNRESOLVED")

    def test_dependency_gate_and_claim(self):
        g = start(contract({"a": [], "b": ["a"]}))
        with self.assertRaises(RuntimeError):
            g.reserve("b")
        t = g.reserve("a")
        with self.assertRaises(ValueError):
            g.finish(t, {}, oracle("a", 1, ["b"]))
        g.finish(t, {}, oracle("a", 1, ["a"], "valid"))
        self.assertTrue(finish(g, "b", 2, ["a", "b"]))
        self.assertEqual(g.decision()["status"], "COMPLETE")

    def test_block_local_not_global(self):
        g = start(contract({"a": [], "b": ["a"], "c": []}, {"d": []}))
        g.block(g.reserve("a"), ["observed-block"])
        self.assertEqual(g.decision()["issue"], "c")
        self.assertEqual(g.decision()["blocked"], ["a", "b"])
        self.assertTrue(finish(g, "c", 1, ["c"]))
        self.assertEqual(g.decision()["issue"], "d")

    def test_reserve_mandatory_before_optional(self):
        g = start(contract({"a": [], "b": []}, {"opt": []}, mode=2))
        with self.assertRaises(RuntimeError):
            g.reserve("opt")
        finish(g, "a", 1)
        finish(g, "b", 2)
        self.assertEqual(g.decision()["status"], "LIMIT")

    def test_reserve_capacity_after_stagnation(self):
        g = start(contract({"a": []}, {"opt": []}, mode=2))
        finish(g, "a", 0)
        self.assertEqual(g.decision()["status"], "HOLD_UNRESOLVED")
        with self.assertRaises(RuntimeError):
            g.reserve("opt")

    def test_branch_limits_and_shared_budget(self):
        g = start(contract(mode=10))
        t = g.reserve("a")
        with self.assertRaises(ValueError):
            g.discover(t, ["a"], ["new"])
        with self.assertRaises(ValueError):
            g.discover(t, ["b", "c", "d"], ["new"])
        g.discover(t, ["b", "c"], ["new"])
        with self.assertRaises(ValueError):
            g.discover(t, ["d"], ["later"])
        g.finish(t, {}, oracle("a", 1, ref="one"))
        t = g.reserve("b")
        g.discover(t, ["d", "e"], ["branch-two"])
        g.finish(t, {"value": "b"}, oracle("b", 2, ref="two"))
        t = g.reserve("d")
        with self.assertRaises(ValueError):
            g.discover(t, ["f"], ["branch-three"])
        g.finish(t, {"value": "d"}, oracle("d", 3, ref="three"))
        self.assertEqual(g.spent, 3)

    def test_discovery_duplicate_evidence(self):
        g = start()
        t = g.reserve("a")
        with self.assertRaises(ValueError):
            g.discover(t, ["b"], ["proof-baseline"])

    def test_optional_stagnation_scoped_not_global(self):
        g = start(contract({"a": []}, {"z": []}, mode=10))
        t = g.reserve("a")
        g.discover(t, ["b", "c"], ["new-branch"])
        g.finish(t, {}, oracle("a", 0))
        t = g.reserve("b")
        g.discover(t, ["d"], ["new-subbranch"])
        g.finish(t, {}, oracle("b", 0, ref="b-proof"))
        finish(g, "c", 0)
        self.assertEqual(g.decision()["issue"], "z")  # independent owner-declared optional
        with self.assertRaises(RuntimeError):
            g.reserve("d")  # speculative family stalled
        finish(g, "z", 0)
        self.assertEqual(g.decision()["status"], "HOLD_OPTIONAL_STAGNATION")
        g.reconsider("b", "changed", ["material-optional-change"])
        self.assertEqual(g.decision()["issue"], "b")
        self.assertTrue(finish(g, "b", 5, strategy="changed"))
        self.assertEqual(g.decision()["issue"], "d")

    def test_auto_blocked_mandatory_independent_optional(self):
        g = start(contract({"a": []}, {"b": []}, mode="AUTO"))
        g.block(g.reserve("a"), ["observed-block"])
        self.assertEqual(g.decision()["issue"], "b")
        self.assertTrue(g.decision()["extend"])
        finish(g, "b", 1)
        self.assertEqual(g.spent, 2)
        self.assertEqual(g.decision()["status"], "HOLD_UNRESOLVED")

    def test_optional_dependency_requires_resolved_receipt(self):
        g = start(contract({"a": []}, {"b": [], "c": ["b"]}, mode=5))
        g.block(g.reserve("a"), ["block"])
        t = g.reserve("b")
        self.assertTrue(g.finish(t, {"value": "changed"}, oracle("b", 1, resolved=False)))
        self.assertEqual(g.decision()["status"], "HOLD_UNRESOLVED")
        g.reconsider("b", "changed", ["new-proof"])
        self.assertTrue(finish(g, "b", 2, strategy="changed"))
        self.assertEqual(g.decision()["issue"], "c")

    def test_retry_requires_new_material_receipt_and_distinct_strategy(self):
        g = start()
        finish(g, "a", 0)
        for strategy, evidence in [("initial", ["new"]), ("different", ["proof-baseline"])]:
            with self.assertRaises(ValueError):
                g.reconsider("a", strategy, evidence)
        g.reconsider("a", "different", ["changed"])
        with self.assertRaises(RuntimeError):
            g.reserve("a", "wrong")
        finish(g, "a", 0, strategy="different")
        with self.assertRaises(ValueError):
            g.reconsider("a", "third", ["changed-again"])

    def test_cancel_pending_and_no_replay(self):
        g = start()
        t = g.reserve("a")
        g.cancel()
        self.assertEqual(g.decision()["status"], "CANCELLED")
        with self.assertRaises(RuntimeError):
            g.finish(t, {}, oracle("a"))

    def test_owner_authority_precedes_progress(self):
        g = start(contract({"a": [], "b": []}))
        g.owner_hold(["aegis-scope-denied"])
        self.assertEqual(g.decision()["status"], "HOLD_OWNER_AUTHORITY")
        with self.assertRaises(RuntimeError):
            g.reserve("a")

    def test_single_pending_bad_ticket(self):
        g = start()
        t = g.reserve("a")
        self.assertRaises(RuntimeError, g.reserve, "a")
        self.assertRaises(RuntimeError, g.finish, True, {}, oracle("a"))
        self.assertRaises(RuntimeError, g.finish, t + 1, {}, oracle("a"))
        self.assertEqual(g.spent, 1)


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "checkpoint"
        self.c = contract({"a": [], "b": []}, mode="AUTO")

    def test_resume_exact_contract_best_and_count(self):
        g = start(self.c, self.path)
        finish(g, "a", 2, ["a"])
        resumed = AdaptiveController.resume(self.path, self.c, expected_digest=g.checkpoint_digest, min_spent=1)
        self.assertEqual((resumed.spent, resumed.best), (1, g.best))
        finish(resumed, "b", 3, ["a", "b"])
        self.assertEqual((resumed.spent, resumed.decision()["status"]), (2, "COMPLETE"))

    def test_checkpoint_creation_cannot_reset(self):
        start(self.c, self.path)
        with self.assertRaises(FileExistsError):
            AdaptiveController(self.c, self.path)

    def test_contract_mismatch(self):
        start(self.c, self.path)
        with self.assertRaises(ValueError):
            AdaptiveController.resume(self.path, contract())

    def test_pending_resume_no_dispatch_reconciliation(self):
        g = start(self.c, self.path)
        t = g.reserve("a")
        resumed = AdaptiveController.resume(self.path, self.c)
        self.assertEqual(resumed.decision()["status"], "HOLD_PENDING")
        self.assertRaises(RuntimeError, resumed.reserve, "b")
        self.assertRaises(RuntimeError, resumed.finish, t, {}, oracle("a"))
        resumed.reconcile_abandoned(t, ["external-reconciliation"])
        self.assertEqual(resumed.spent, 1)
        self.assertEqual(resumed.decision()["issue"], "b")
        h = AdaptiveController.resume(self.path, self.c)
        self.assertEqual((h.spent, h.decision()["issue"]), (1, "b"))

    def test_cancel_after_pending_resume(self):
        g = start(self.c, self.path)
        g.reserve("a")
        h = AdaptiveController.resume(self.path, self.c)
        h.cancel()
        self.assertEqual(AdaptiveController.resume(self.path, self.c).decision()["status"], "CANCELLED")

    def test_tamper_and_retained_floor(self):
        g = start(self.c, self.path)
        old = self.path.read_bytes()
        finish(g, "a", 1)
        prior_digest = g.checkpoint_digest
        value = json.loads(self.path.read_bytes())
        value["payload"]["spent"] = 0
        self.path.write_bytes(canonical(value))
        with self.assertRaises(ValueError):
            AdaptiveController.resume(self.path, self.c)
        self.path.write_bytes(old)
        with self.assertRaises(ValueError):
            AdaptiveController.resume(self.path, self.c, min_spent=1)
        with self.assertRaises(ValueError):
            AdaptiveController.resume(self.path, self.c, expected_digest=prior_digest)
        self.assertEqual(AdaptiveController.resume(self.path, self.c).spent, 0)  # documented limitation

    def test_recomputed_digest_does_not_bypass_event_consistency(self):
        g = start(self.c, self.path)
        finish(g, "a", 1)
        value = json.loads(self.path.read_bytes())
        value["payload"]["spent"] = 0
        value["digest"] = digest(value["payload"])
        self.path.write_bytes(canonical(value))
        with self.assertRaises(ValueError):
            AdaptiveController.resume(self.path, self.c)

    def test_changed_checkpoint_holds_stale_writer(self):
        g = start(self.c, self.path)
        h = AdaptiveController.resume(self.path, self.c)
        g.reserve("a")
        with self.assertRaises(RuntimeError):
            h.reserve("b")
        self.assertEqual(h.decision()["status"], "HOLD_CHECKPOINT")
        self.assertEqual(AdaptiveController.resume(self.path, self.c).spent, 1)

    def test_interrupted_publication_preserves_pending(self):
        g = start(self.c, self.path)
        t = g.reserve("a")
        prior_digest = g.checkpoint_digest
        with patch("adaptive.os.replace", side_effect=OSError("interrupted publication")):
            with self.assertRaises(OSError):
                g.finish(t, {"value": "new"}, oracle("a", 1, ["a"], "proof"))
        self.assertEqual(g.decision()["status"], "HOLD_CHECKPOINT")
        h = AdaptiveController.resume(self.path, self.c, expected_digest=prior_digest)
        self.assertEqual((h.spent, h.decision()["status"]), (1, "HOLD_PENDING"))

    def test_resume_across_process(self):
        g = start(self.c, self.path)
        finish(g, "a", 2, ["a"])
        code = ("import json,sys; from pathlib import Path; from adaptive import AdaptiveController;"
                "g=AdaptiveController.resume(Path(sys.argv[1]),json.loads(sys.argv[2]),"
                "expected_digest=sys.argv[3],min_spent=1);"
                "print(json.dumps([g.spent,g.best['proof']['passed'],g.decision()['issue']]))")
        result = subprocess.check_output([sys.executable, "-B", "-c", code, str(self.path),
                                          json.dumps(self.c), g.checkpoint_digest], text=True,
                                         cwd=Path(__file__).parent)
        self.assertEqual(json.loads(result), [1, ["a"], "b"])

    def test_resume_preserves_branch_and_retry(self):
        g = start(self.c, self.path)
        t = g.reserve("a")
        g.discover(t, ["child"], ["e"])
        g.finish(t, {}, oracle("a", 1, ref="done"))
        g.reconsider("a", "different", ["changed"])
        h = AdaptiveController.resume(self.path, self.c)
        self.assertEqual(h.spent, 1)
        self.assertRaises(RuntimeError, h.reserve, "a", "initial")
        h.reserve("a", "different")
        self.assertEqual(h.spent, 2)


if __name__ == "__main__":
    unittest.main()
