"""Cloud-only transport and lifecycle boundaries. No network, runtime, jobs or model."""
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import g21_cpu_plan as plan
import g21_integrated as run
from g21_integrated import cpu

API, OWNER = "private-api-fixture", "private-owner-fixture"


def refusal(status, code):
    return status, {"error": dict(type="bce_hold", code=code, message=code)}


def replies():
    return [refusal(401, "HOLD_AUTH"), refusal(401, "HOLD_AUTH"), refusal(403, "HOLD_ORIGIN"),
            (200, cpu.CATALOG), (200, dict(cpu.PROFILE, context_profiles=[0,256,512], max_output=2048))]


class Session(unittest.TestCase):
    def setUp(self):
        self.store = Mock()
        self.store.inventory.return_value = []

    def check(self, answers):
        self.http = Mock(side_effect=answers)
        row = cpu.preflight(self.http, 8080, API, OWNER, self.store)
        for private in (API, OWNER, "exception-secret", "data-secret"):
            self.assertNotIn(private, json.dumps(row))
        return row

    def test_source_pins(self):
        locked = json.loads((plan.ROOT/"docs/nexus-x10/G21-CPU-SOURCE-PLAN.json").read_bytes())
        self.assertEqual(plan.plan(), locked)
        self.assertEqual((locked["candidate_source"], locked["candidate_manifest_sha256"]),
                         (run.delivery.SOURCE, run.delivery.MANIFEST))
        self.assertEqual(locked["authorized_jobs"], 0)

    def test_source_substitution(self):
        read = plan.source

        def changed(path, ref=None):
            data = read(path, ref)
            return data+b" " if ref is None and path in plan.PAYLOADS else data

        with patch.object(plan, "source", side_effect=changed), self.assertRaisesRegex(ValueError, "HISTORICAL"):
            plan.plan()

    def test_exact_gets_only(self):
        row = self.check(replies())
        self.assertTrue(cpu.matched(row))
        self.assertEqual(self.http.call_count, 5)
        self.store.inventory.assert_called_once_with(0)
        for i, call in enumerate(self.http.call_args_list):
            self.assertEqual(call.args, (8080, "GET", "/v1/models" if i < 4 else "/v1/bce/capabilities",
                                        [None,OWNER,API,API,API][i]))
            self.assertEqual(call.kwargs["timeout"], 10)
            self.assertEqual(call.kwargs.get("extra"), {"Origin":"https://example.invalid"} if i == 2 else None)

    def test_fail_closed_each_boundary(self):
        for i in range(5):
            answers = replies()
            answers[i] = (200, {"private":"data-secret"})
            row = self.check(answers)
            self.assertEqual(row["first_failure"], cpu.STEPS[i])
            self.assertEqual(self.http.call_count, i+1)
            self.assertTrue(all(row["checks"][k] == "NOT_RUN" for k in cpu.STEPS[i+1:]))
        self.store.inventory.assert_not_called()

    def test_transport_error(self):
        self.assertEqual(self.check([TimeoutError("exception-secret")])["first_failure"], "missing_auth")

    def test_profile_drift(self):
        for key, value in (("persistent",True), ("gpu","ON"), ("device","AUTO"), ("stream",1),
                           ("roles",["Rapid","Other"]), ("model_downloads",True), ("max_output",63),
                           ("native_model_admitted",True), ("context_profiles",[256]), ("stopping",True)):
            answers = replies()
            answers[-1][1][key] = value
            self.assertEqual(self.check(answers)["first_failure"], "cpu_profile")

    def test_same_token_refused(self):
        http = Mock()
        row = cpu.preflight(http, 8080, API, API, self.store)
        self.assertFalse(cpu.matched(row))
        http.assert_not_called()

    def test_contamination(self):
        self.store.inventory.side_effect = ValueError("exception-secret")
        self.assertEqual(self.check(replies())["first_failure"], "empty_store")

    def test_strict_recovery(self):
        inputs = dict(released=True, stopped=True, clean=True, retained=True, fault="NONE")
        self.assertEqual(cpu.recovery(**inputs), "REVALIDATE")
        for key in inputs:
            for bad in (False, None, 1, "HOLD"):
                self.assertTrue(cpu.recovery(**dict(inputs, **{key:bad})).startswith("WITHHOLD"))

    def test_refusal_scope(self):
        path = Path(__file__).resolve().parents[2]/"docs/nexus-x10/GENESIS-G21.1R-INSTRUMENTED-SETUP-EVIDENCE.json"
        data = json.loads(path.read_bytes())["results"]
        diagnosis, order = data["SETUP_DIAGNOSTIC"], data["NATIVE_ORDER"]
        owner = dict(cleanup="PASS", release="NOT_STARTED", status="HOLD")
        self.assertEqual(cpu.startup_scope(diagnosis, order, 2, owner), "SCOPED_PRE_CREDENTIAL")
        self.assertEqual(cpu.startup_scope(diagnosis, dict(order, attempts=1), 2, owner), "HOLD")
        diagnosis["startup"]["credentials"]["api"] = "UNKNOWN"
        self.assertEqual(cpu.startup_scope(diagnosis, order, 2, owner), "HOLD")

    def test_refusal_skips_dispatch_and_still_requests_owner_stop(self):
        root = Path("/fixture")
        session = root/"state"/"private"
        ready = dict(session_file=str(session/"session.json"), owner_file=str(session/"owner.json"),
                     base_url="http://127.0.0.1:8080/v1")
        service = Mock()
        service.read_credential.side_effect = [(8080,OWNER,"sid"), (8080,API,"sid")]
        service.call.return_value = (202, dict(status="STOP_REQUESTED",release="PENDING",session_id="sid"))
        sp = SimpleNamespace(ps=Mock(), LOCK_ONLY="LOCK_ONLY")
        child = Mock()
        child.poll.return_value = None
        child.wait.return_value = 2
        records = {}

        def reader(target, args, daemon):
            args[1]["G211R_STORE_SETUP"] = "configured"
            args[2].put(ready)
            return Mock(is_alive=Mock(return_value=False))

        self.enterContext(patch.dict("sys.modules", {"portable_service":service, "g21_stream_policy":sp}))
        self.enterContext(patch.object(run.subprocess, "Popen", return_value=child))
        self.enterContext(patch.object(run.threading, "Thread", side_effect=reader))
        self.enterContext(patch.object(run.probe, "http", return_value=(200,{})))
        self.enterContext(patch.object(run.probe, "receipt", side_effect=records.__setitem__))
        self.enterContext(patch.object(run.probe, "owner_checks", return_value={"cleanup_confirmed":False}))
        stream = self.enterContext(patch.object(run, "stream"))
        self.assertIsNone(run.run_parent(root, run.delivery.SOURCE, run.delivery.MANIFEST))
        stream.assert_not_called()
        service.call.assert_called_once_with(8080,OWNER,"POST","/v1/bce/shutdown",{"session_id":"sid"})
        self.assertEqual(records["CPU_SESSION"]["first_failure"], "missing_auth")
        self.assertNotEqual(records["RECOVERY"], "REVALIDATE")
        self.assertNotIn(OWNER, json.dumps(records))


if __name__ == "__main__":
    unittest.main()
