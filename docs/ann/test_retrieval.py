import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import brain
import retrieval as r
import test_brain


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        fixture = test_brain.BrainTests()
        fixture.setUp()
        self.ledger = fixture.d

    def test_exact_and_related(self):
        items = r.decision_items(self.ledger, "ANS-M02a", lambda _: "SAME_BLOB")
        self.assertEqual([x["id"] for x in items], ["ANS-M02a", "ANS-M01"])
        self.assertEqual(items[0]["applicability"], "SAME_BLOB")

    def test_inactive_and_conflicting(self):
        old = copy.deepcopy(self.ledger["records"][-1])
        old.update(id="D-002", status="superseded")
        self.ledger["records"].append(old)
        self.assertEqual([x["id"] for x in r.decision_items(
            self.ledger, "canonical ledger", lambda _: "HISTORICAL_CHANGED")
            if x["kind"] == "memory"], ["D-001"])
        self.assertTrue(r.decision_items(self.ledger, "D-002", lambda _: "HISTORICAL_CHANGED")[0]["inactive"])

    def test_budget_utf8_and_partial(self):
        result = r.pack({"status": "OK"}, [{"text": "ă"*1000}, {"id": "small"}], 512)
        self.assertLessEqual(len(r.encode(result)), 512)
        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["omitted"], 1)

    def test_safe_paths(self):
        for p in ("../x", "/x", "a\\b", "a:HEAD", "a//b"):
            with self.assertRaises(ValueError):
                r.safe_path(p)

    def test_history_dirty_rename_and_branch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git","init","-q","-b",brain.BRANCH,tmp],check=True)
            folder = root/"docs/ann"
            folder.mkdir(parents=True)
            ledger = folder/"brain.json"
            ledger.write_text(json.dumps(self.ledger))
            src = folder/"old.py"
            src.write_text("x=1\n")
            def commit():
                subprocess.run(["git","add","-A"],cwd=root,check=True)
                subprocess.run(["git","-c","user.name=Test","-c","user.email=test@example.invalid",
                                "commit","-qm","fixture"],cwd=root,check=True)
                return r.git(root,"rev-parse","HEAD").decode().strip()
            old = commit()
            s = r.Session(root)
            self.assertEqual(s.historical_state(dict(commit=old,path="docs/ann/old.py")), "SAME_BLOB")
            src.write_text("x=2\n")
            commit()
            with self.assertRaises(ValueError):
                s.ensure_head()
            s = r.Session(root)
            self.assertEqual(s.historical_state(dict(commit=old,path="docs/ann/old.py")), "HISTORICAL_CHANGED")
            src.rename(folder/"new.py")
            commit()
            s = r.Session(root)
            self.assertEqual(s.historical_state(dict(commit=old,path="docs/ann/old.py")), "HISTORICAL_PATH_MISSING")
            ledger.write_text("{}")
            with self.assertRaises(ValueError):
                s.ensure_head()
            subprocess.run(["git","symbolic-ref","HEAD","refs/heads/wrong"],cwd=root,check=True)
            with self.assertRaises(ValueError):
                r.Session(root)

    def test_no_graph_fallback(self):
        session = object.__new__(r.Session)
        session.head = "a"*40
        session.locator = brain.locator()
        with patch.object(session,"ensure_head"), patch.object(session,"load_graph",side_effect=ValueError("STALE")):
            result = session.retrieve("micro", "docs/ann/brain.py", "validate")
        self.assertEqual(result["status"],"HOLD")
        self.assertEqual(result["graph_freshness"],"UNAVAILABLE_OR_STALE")
        self.assertEqual(result["items"],[])

    def test_git_local_only_default(self):
        with patch.object(r.subprocess, "check_output", return_value=b"ok") as run:
            self.assertEqual(r.git(Path("."), "rev-parse", "HEAD"), b"ok")
            env = run.call_args.kwargs["env"]
            self.assertEqual(env["GIT_NO_LAZY_FETCH"], "1")
            self.assertEqual(env["GIT_TERMINAL_PROMPT"], "0")

    def test_exact_micro_fixture(self):
        session = object.__new__(r.Session)
        session.head = "a"*40
        session.repo = Path(".")
        oid = "b"*40
        graph = ({}, {"x.py":{"input":{"blob":oid},"facts":{"status":"PYTHON_AST",
                   "symbols":[{"qualified":"f","line":2,"end":3}]}}},
                 {"native_dependencies":[],"cross":[]})
        with patch.object(r,"blob_id",return_value=oid), patch.object(r,"source_bytes",return_value=b"# hi\ndef f():\n    pass\n"):
            items = session.graph_items("micro","x.py","f",graph)
            self.assertEqual(items[1]["text"],"def f():\n    pass")
            with self.assertRaises(ValueError):
                session.graph_items("micro","x.py","missing",graph)


if __name__ == "__main__":
    unittest.main()
