"""New, isolated observer contracts. No launcher, model, credential or Windows API use."""
import errno
import json
from pathlib import Path
import re
import sys
import tempfile
from types import SimpleNamespace
import unittest

import g21_1r_cleanup_observer as witness


class Metadata:
    # Only the Python call boundaries consumed by the observer.
    def verify(self, path, directory):
        if path.name == "owner.json":
            raise ValueError("private diagnostic")

    def identity(self, path):
        return (777777,)

    def remove(self, path, identity):
        self.verify(path.parent, True)
        self.verify(path, False)
        if self.identity(path) != identity:
            raise ValueError("private mismatch")
        raise PermissionError(errno.EACCES, "private failure")


def check_path(path):
    if path.is_symlink():
        raise ValueError("private link")


def exercise(acl, session, created, workspace):
    acl.verify(session, True)
    for name, identity in created.items():
        try:
            acl.remove(session/name, identity)
        except (ValueError, OSError):
            pass
    check_path(workspace/"policy")
    try:
        (workspace/"policy").rmdir()  # Fixture contains a sentinel and cannot be empty.
    except OSError:
        return False
    raise AssertionError("fixture changed")


class Diagnostic(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.parent = Path(tmp.name)
        self.session = self.parent/"fixture"
        self.policy = self.session/"workspace"/"policy"
        self.policy.mkdir(parents=True)
        (self.policy/"private-name").touch()

    def observe(self, expected):
        service = SimpleNamespace(WindowsACL=Metadata, cleanup=exercise,
                                  safe_chain=check_path, SESSION_NAME=re.compile("fixture"))
        trace = witness.CleanupObserver(service, self.parent)
        self.assertIsNone(sys.gettrace())
        try:
            sys.settrace(trace)
            self.assertFalse(exercise(Metadata(), self.session,
                                      {"session.json":expected, "owner.json":(1,)}, self.policy.parent))
        finally:
            sys.settrace(None)
        trace.finish()
        self.assertEqual(trace.data["errors"], 0)
        self.assertNotRegex(json.dumps(trace.data), r"777777|private|fixture|session\.json|owner\.json")
        return trace.data

    def test_exact_failure_scopes(self):
        data = self.observe((1,))
        ops = data["operations"]
        self.assertEqual(ops["api.parent_acl"], "RETURNED")
        self.assertEqual(ops["api.acl"], "RETURNED")
        self.assertEqual(ops["api.identity"], "MISMATCH")
        self.assertEqual(ops["owner.acl"], "CHECK_FAILED")
        self.assertNotIn("owner.identity", ops)
        self.assertEqual(ops["policy.rmdir"], "NOT_EMPTY")
        self.assertFalse(data["cleanup"])

    def test_identity_match_does_not_imply_removal(self):
        ops = self.observe((777777,))["operations"]
        self.assertEqual(ops["api.identity"], "MATCH")
        self.assertEqual(ops["api.remove"], "ACCESS_DENIED")

    def test_residual_does_not_mask_absence(self):
        row = witness.owner_evidence("HOLD_RESIDUAL", self.session, check_path)
        self.assertTrue(row["absence_confirmed"])
        self.assertFalse(row["cleanup_confirmed"])

    def test_unknown_does_not_mask_other_credential(self):
        def guard(path):
            if path.name == "session.json":
                raise PermissionError()
        (self.session/"owner.json").touch()
        row = witness.owner_evidence("PASS", self.session, guard)
        self.assertEqual(row["credentials"], {"api":"UNKNOWN", "owner":"PRESENT"})
        self.assertFalse(row["cleanup_confirmed"])

    def test_counts_only_and_bounded(self):
        (self.policy/"ann-policy.lock").touch()
        (self.policy/("bce-ann-preflight-"+"a"*32+".json")).touch()
        (self.policy/"bce-ann-preflight-corrupt.json").touch()
        row = witness.directory_state(self.policy, True, check_path)
        self.assertEqual(row, dict(state="PRESENT", lock=1, report=1, other=2))
        for i in range(witness.LIMIT):
            (self.policy/str(i)).touch()
        self.assertEqual(witness.directory_state(self.policy, True, check_path)["state"], "TRUNCATED")

    def test_observer_restored_on_exception(self):
        root = Path(__file__).resolve().parents[2]
        sys.path.insert(0, str(root/"docs/nexus-x10/genesis"))
        try:
            import portable_service
            with self.assertRaisesRegex(RuntimeError, "test"):
                with witness.watch(portable_service, root, self.parent) as data:
                    with self.assertRaisesRegex(ValueError, "HOLD_EXISTING_OBSERVER"):
                        with witness.watch(portable_service, root, self.parent):
                            self.fail()
                    raise RuntimeError("test")
            self.assertIsNone(sys.gettrace())
            self.assertEqual(data["cleanup"], "UNOBSERVED")
        finally:
            sys.path.pop(0)


if __name__ == "__main__":
    unittest.main()
