"""Focused M03 operations, generated view and Git provenance guards."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import brain
import test_brain


class MissionTests(unittest.TestCase):
    def setUp(self):
        fixture = test_brain.BrainTests()
        fixture.setUp()
        self.d = fixture.d
        self.source = self.d["records"][0]["source"]

    def test_queue_dependency_transition(self):
        lanes = brain.queue(self.d)
        self.assertEqual([x["id"] for x in lanes["waiting"]], ["ANS-M02b"])
        self.assertEqual(lanes["waiting"][0]["waiting_for"], ["ANS-M02a"])
        changed = brain.set_status(self.d, "ANS-M02a", "done")
        self.assertEqual([x["id"] for x in brain.queue(changed)["ready"]], ["ANS-M02b"])
        self.assertEqual(brain.queue(self.d)["in_progress"][0]["id"], "ANS-M02a")

    def test_add_types_and_no_mutation(self):
        initial = copy.deepcopy(self.d)
        updated = self.d
        for ident, kind, status in (("T-001", "task", "planned"), ("I-001", "idea", "parked"),
                                    ("N-001", "note", "active"), ("D-002", "decision", "approved"),
                                    ("E-001", "evidence", "active")):
            updated = brain.add_record(updated, dict(id=ident, type=kind, status=status,
                                       summary="fixture", links=["ANS-M02a"], source=self.source))
            self.assertEqual(brain.find_record(updated, ident)["type"], kind)
        self.assertEqual(self.d, initial)
        with self.assertRaises(ValueError):
            brain.add_record(updated, updated["records"][-1])

    def test_link_unlink_and_association(self):
        linked = brain.change_link(self.d, "ANS-M02a", "D-001")
        self.assertIn("D-001", brain.find_record(linked, "ANS-M02a")["links"])
        self.assertEqual(brain.change_link(linked, "ANS-M02a", "D-001", remove=True), self.d)
        with self.assertRaises(ValueError):
            brain.change_link(linked, "ANS-M02a", "D-001")
        with self.assertRaises(ValueError):
            brain.change_link(self.d, "ANS-M02a", "missing")

    def test_cycle_and_completed_guard(self):
        before = copy.deepcopy(self.d)
        with self.assertRaisesRegex(ValueError, "Cyclic"):
            brain.change_link(self.d, "ANS-M02a", "ANS-M02b")
        with self.assertRaisesRegex(ValueError, "Unfinished"):
            brain.change_link(self.d, "ANS-M01", "ANS-M02b")
        self.assertEqual(self.d, before)

    def test_render_sections_and_escaping(self):
        d = brain.add_record(self.d, dict(id="N-001", type="note", status="active",
                             summary="<tag> | [x] *y*\nnext", links=[], source=self.source))
        view = brain.render(d)
        for label in ("## In Progress", "## Ready", "## Waiting", "## Ideas",
                      "## Notes", "## Decisions", "## Evidence"):
            self.assertIn(label, view)
        self.assertIn("&lt;tag&gt; &#124;", view)
        self.assertIn("https://github.com/AcoBenny/BCE-Studio/blob/" + "a"*40, view)
        self.assertEqual(view.count("| N-001 |"), 1)

    def test_cli_add_source_and_view_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git","init","-q","-b",brain.BRANCH,tmp],check=True)
            ledger = root/"brain.json"
            ledger.write_text(json.dumps(self.d),encoding="utf-8")
            (root/"anchor.md").write_text("source")
            subprocess.run(["git","add","anchor.md"],cwd=root,check=True)
            subprocess.run(["git","-c","user.name=Test","-c","user.email=test@example.invalid",
                            "commit","-qm","fixture"],cwd=root,check=True)
            sha = subprocess.check_output(["git","rev-parse","HEAD"],cwd=root,text=True).strip()
            def cmd(*args):
                return subprocess.run([sys.executable,brain.__file__,"--ledger",str(ledger),*args],
                                      capture_output=True,text=True)
            args = ("add","N-001","note","active","new note","--source-commit",sha)
            before = ledger.read_bytes()
            self.assertNotEqual(cmd(*args,"--source-path","missing.md").returncode,0)
            self.assertEqual(before,ledger.read_bytes())
            self.assertEqual(cmd(*args,"--source-path","anchor.md","--link","ANS-M02a").returncode,0)
            self.assertEqual(json.loads(cmd("show","N-001").stdout)["summary"],"new note")
            self.assertEqual(cmd("link","N-001","ANS-M02b").returncode,0)
            self.assertEqual(cmd("unlink","N-001","ANS-M02b").returncode,0)
            self.assertEqual(cmd("mission","--check").returncode,0)
            self.assertEqual(json.loads(cmd("queue").stdout)["waiting"][0]["id"],"ANS-M02b")
            (root/"MISSION_CONTROL.md").write_text("interrupted")
            self.assertNotEqual(cmd("mission","--check").returncode,0)
            self.assertEqual(cmd("mission","--write").returncode,0)
            self.assertEqual(cmd("mission","--check").returncode,0)

    def test_invalid_source_syntax(self):
        for path in ("../x", "a//b", "a:HEAD", "a\\b", "a\n.md"):
            with self.assertRaises(ValueError):
                brain.add_record(self.d, dict(id="N-001", type="note", status="active", summary="x",
                    links=[], source=dict(commit="a"*40,path=path)))


if __name__ == "__main__":
    unittest.main()
