"""Cloud-only integration checks for cleanup receipts. No server, inference or Windows ACL writes."""
import io
import json
from pathlib import Path
from queue import Queue
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import g21_1r_cleanup as run
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"docs/nexus-x10/genesis"))
import portable_service as service


class FixtureACL(service.WindowsACL):
    def __init__(self):
        pass

    def verify(self, path, directory):
        # Exercise only the observer's Python boundaries on empty fixture files.
        if not (path.is_dir() if directory else path.is_file()):
            raise ValueError()


class Integration(unittest.TestCase):
    def exercise(self, residue=False, mismatch=False):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            session = state/("BCE-Genesis-Harness-"+"a"*32)
            work = session/"workspace"
            (work/"work").mkdir(parents=True)
            policy = work/"policy"
            policy.mkdir()
            created = {}
            acl = FixtureACL()
            for name in ("session.json","owner.json"):
                path = session/name
                path.touch()
                created[name] = acl.identity(path)
            if mismatch:
                created["session.json"] = ()
            if residue:
                (policy/"ann-policy.lock").touch()
                (policy/("bce-ann-preflight-"+"b"*32+".json")).touch()
            # Match the fixture's verify code object without changing the product module.
            view = SimpleNamespace(WindowsACL=FixtureACL, cleanup=service.cleanup,
                                   safe_chain=service.safe_chain, SESSION_NAME=service.SESSION_NAME)
            watcher = run.observer.CleanupObserver(view, state)
            self.assertIsNone(sys.gettrace())
            try:
                sys.settrace(watcher)
                clean = service.cleanup(acl, session, created, work)
            finally:
                sys.settrace(None)
            watcher.finish()
            trace = watcher.data
            parent = run.probe.owner_checks("PASS" if clean else "HOLD_RESIDUAL",
                                            ROOT, state, session/"session.json", session/"owner.json")
            self.assertEqual(trace["errors"], 0)
            self.assertIs(clean, trace["cleanup"])
            self.assertEqual(parent["credentials"], trace["credentials"])
            self.assertNotIn(str(session), json.dumps(trace))
            return trace, parent

    def test_unmodified_cleanup_sequence(self):
        trace, parent = self.exercise()
        self.assertEqual(run.observation(run.bounded_trace(trace)), ("NONE", True))
        self.assertTrue(parent["cleanup_confirmed"])

    def test_policy_failure_precedes_parent_directories(self):
        trace, parent = self.exercise(residue=True)
        self.assertEqual(run.observation(run.bounded_trace(trace)), ("policy.rmdir", False))
        self.assertTrue(parent["absence_confirmed"])
        self.assertFalse(parent["cleanup_confirmed"])
        self.assertEqual(trace["directories"]["policy"], dict(state="PRESENT", lock=1, report=1, other=0))

    def test_identity_precedes_remove_and_other_residue(self):
        trace, parent = self.exercise(residue=True, mismatch=True)
        self.assertEqual(run.observation(run.bounded_trace(trace)), ("api.identity", False))
        self.assertEqual(parent["credentials"], {"api":"PRESENT","owner":"ABSENT"})

    def test_missing_binding_or_witness(self):
        self.assertFalse(run.probe.owner_checks("PASS", ROOT, ROOT, None, None)["absence_confirmed"])
        self.assertEqual(run.observation({}), ("UNCONFIRMED", False))

    def test_no_extra_payload(self):
        for extra in (dict(path="private"), dict(operations={"owner.unlink":"private"}),
                      dict(directories={"policy":{"state":"PRESENT","file":"private"}})):
            data = dict(calls=1, errors=0, cleanup=False, operations={})
            data.update(extra)
            with self.assertRaises(ValueError):
                run.bounded_trace(data)

    def test_capture_only_known_prefixes(self):
        records, ready = {}, Queue()
        run.collect(io.BytesIO(b'private\nBCE_HARNESS_EXIT {}\r\nG211R_CLEANUP_OBSERVER {}\r\n'), records, ready)
        self.assertEqual(records, {"BCE_HARNESS_EXIT": {}, "G211R_CLEANUP_OBSERVER": {}})


if __name__ == "__main__":
    unittest.main()
