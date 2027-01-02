"""Local parser/binding contract fixtures; never native host/model evidence."""
import copy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

from correlator import CorrelationRun
from transport import load_observer, TransportHold

OBS = Path(os.environ.get("RCA_OBSERVER", Path(__file__).resolve().parent.parent /
                          "RCA-beta-0.9-OBS" / "observer.py"))


def h(x):
    return hashlib.sha256(x.encode()).hexdigest()


def st(n, pending=(), checkpoint="before", cap=3):
    return {"assurance": "LOCAL_GUIDED_METADATA_ONLY", "final_acceptance": False,
            "decision": "HOLD_RECONCILE" if pending else "CONTINUE",
            "ace": {"owner_lock": "fixture-owner", "plan_id": "fixture-plan",
                    "reserved_units": n, "remaining_units": 4-n, "pending": list(pending)},
            "rca": {"status": "PENDING" if pending else "CONTINUE", "spent": n, "cap": cap},
            "checkpoint": h(checkpoint)}


def sample(n=0):
    attempt = h("fixture-attempt-" + str(n))
    ticket = n+1
    b = st(n, checkpoint="finished-" + str(n))
    p = st(n+1, [attempt], checkpoint="reserved-" + str(n))
    f = st(n+1, checkpoint="finished-" + str(n+1))
    receipt = {"reservation": {"attempt": attempt, "ticket": ticket, "question": "fixture-q",
               "route": "fixture-route", "authorization_ref": "fixture-auth"},
               "ace_remaining": 3-n, "rca_spent": n+1, "checkpoint": p["checkpoint"],
               "dispatch": "CALLER_ONLY", "host_activation": "NOT_VERIFIED"}
    auth = {"owner_lock": "fixture-owner", "plan_id": "fixture-plan", "question": "fixture-q",
            "strategy": "fixture-route", "action": "research", "receipt": "fixture-auth",
            "cognitive_control": {"provider": "AI-Psychiatry", "decision": "CONTINUE",
                                   "control": "fixture-control", "ref": "fixture-control-ref"}}
    t, u = "fixture-thread", "fixture-turn-" + str(n)
    request = {"method": "turn/start", "id": n+1,
               "params": {"threadId": t, "model": "fixture-alias",
                          "input": [{"text": "PRIVATE_FIXTURE_INPUT"}]}}
    response = {"id": n+1, "result": {"turn": {"id": u, "items": ["PRIVATE_FIXTURE_OUTPUT"]}}}
    events = [
        {"method": "thread/started", "params": {"thread": {"id": t, "sessionId": "fixture-session",
         "ephemeral": True, "model": "fixture-alias", "modelProvider": "fixture-provider"}}},
        {"method": "turn/started", "params": {"threadId": t, "turn": {"id": u}}},
        {"method": "thread/tokenUsage/updated", "params": {"threadId": t, "turnId": u,
         "tokenUsage": {"total": {"inputTokens": 12, "outputTokens": 3, "cachedInputTokens": 0,
                                  "reasoningOutputTokens": 0, "totalTokens": 15}}}},
        {"method": "turn/completed", "params": {"threadId": t, "turn": {"id": u,
         "status": "completed", "durationMs": 50}}},
    ]
    pre = dict(before=b, reserve_result=receipt, pending=p, auth=auth, rpc_request=request,
               resource_caps={"token_cap": 100, "action_cap": 10, "time_cap_ms": 1000})
    post = dict(rpc_response=response, native_lines=[json.dumps(e).encode() for e in events], finished=f)
    return pre, post


class HarnessTests(unittest.TestCase):
    def run_fixture(self, pre, post):
        run = CorrelationRun(OBS)
        r = run.prepare(**pre)
        return run, r, run.complete(**post)

    def test_pinned_observer_rejects_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "observer.py"; p.write_text("raise SystemExit(99)")
            with self.assertRaises(TransportHold):
                load_observer(p)

    def test_prebound_correlation_is_partial_and_redacted(self):
        pre, post = sample()
        run, prep, out = self.run_fixture(pre, post)
        self.assertEqual(prep["decision"], "BOUND_PENDING_METADATA_ONLY")
        self.assertEqual(out["decision"], "PARTIAL_CORRELATION_ONLY")
        self.assertEqual((out["ace_reserved_before"], out["ace_reserved_after"]), (0, 1))
        self.assertEqual((out["rca_spent_before"], out["rca_spent_after"]), (0, 1))
        self.assertEqual(out["resource_comparison"]["reported_thread_input_plus_output"], 15)
        self.assertEqual(out["exact_model_build"], "UNKNOWN")
        self.assertEqual(out["memory_isolation"], "NOT_VERIFIED")
        self.assertEqual(out["rca_host_intervention"], "NOT_VERIFIED")
        self.assertFalse(out["p03_execution_authorized"])
        self.assertNotIn("PRIVATE_FIXTURE", json.dumps(out))
        self.assertNotIn("HOST_TOOL_OBSERVATION", json.dumps(out))

    def test_without_prebind_hold(self):
        _, post = sample()
        self.assertEqual(CorrelationRun(OBS).complete(**post)["decision"], "HOLD_CORRELATION")

    def test_mismatched_counter_hold(self):
        pre, post = sample()
        pre["pending"]["ace"]["reserved_units"] = 2
        self.assertEqual(CorrelationRun(OBS).prepare(**pre)["decision"], "HOLD_CORRELATION")

    def test_rebound_owner_hold(self):
        pre, _ = sample()
        pre["pending"]["ace"]["owner_lock"] = "foreign"
        self.assertEqual(CorrelationRun(OBS).prepare(**pre)["decision"], "HOLD_CORRELATION")

    def test_ai_psychiatry_veto_hold(self):
        pre, _ = sample()
        pre["auth"]["cognitive_control"]["decision"] = "HOLD"
        self.assertEqual(CorrelationRun(OBS).prepare(**pre)["decision"], "HOLD_CORRELATION")

    def test_reservation_receipt_mismatch_hold(self):
        pre, _ = sample()
        pre["reserve_result"]["checkpoint"] = h("wrong")
        self.assertEqual(CorrelationRun(OBS).prepare(**pre)["decision"], "HOLD_CORRELATION")

    def test_native_rpc_id_mismatch_hold(self):
        pre, post = sample(); post["rpc_response"]["id"] = 7
        run, _, out = self.run_fixture(pre, post)
        self.assertEqual(out["decision"], "HOLD_CORRELATION")
        self.assertTrue(run.closed)

    def test_native_turn_mismatch_hold(self):
        pre, post = sample(); post["rpc_response"]["result"]["turn"]["id"] = "wrong"
        self.assertEqual(self.run_fixture(pre, post)[2]["decision"], "HOLD_CORRELATION")

    def test_missing_native_events_hold(self):
        pre, post = sample(); post["native_lines"] = []
        self.assertEqual(self.run_fixture(pre, post)[2]["decision"], "HOLD_CORRELATION")

    def test_pending_finish_no_replay(self):
        pre, post = sample(); post["finished"] = pre["pending"]
        run, _, out = self.run_fixture(pre, post)
        self.assertEqual(out["decision"], "HOLD_CORRELATION")
        self.assertEqual(run.prepare(**pre)["decision"], "HOLD_CORRELATION")

    def test_finish_refund_hold(self):
        pre, post = sample(); post["finished"]["rca"]["spent"] = 0
        self.assertEqual(self.run_fixture(pre, post)[2]["decision"], "HOLD_CORRELATION")

    def test_reported_budget_threshold_not_enforcement(self):
        pre, post = sample(); pre["resource_caps"]["token_cap"] = 10
        run, _, out = self.run_fixture(pre, post)
        self.assertEqual(out["decision"], "HOLD_REPORTED_THRESHOLD")
        self.assertEqual(out["resource_comparison"]["hard_resource_caps"], "NOT_VERIFIED")
        self.assertTrue(run.closed)

    def test_chain_preserves_budget_and_rejects_reset(self):
        pre, post = sample()
        run, _, out = self.run_fixture(pre, post)
        self.assertEqual(out["decision"], "PARTIAL_CORRELATION_ONLY")
        pre2, post2 = sample(1)
        self.assertEqual(run.prepare(**pre2)["decision"], "BOUND_PENDING_METADATA_ONLY")
        out2 = run.complete(**post2)
        self.assertEqual((out2["rca_spent_before"], out2["rca_spent_after"]), (1, 2))
        self.assertEqual(run.prepare(**pre)["decision"], "HOLD_CORRELATION")

    def test_second_pending_rejected(self):
        pre, post = sample()
        run = CorrelationRun(OBS)
        self.assertEqual(run.prepare(**pre)["decision"], "BOUND_PENDING_METADATA_ONLY")
        self.assertEqual(run.prepare(**pre)["decision"], "HOLD_CORRELATION")
        self.assertEqual(run.complete(**post)["decision"], "HOLD_CORRELATION")


if __name__ == "__main__":
    unittest.main()
