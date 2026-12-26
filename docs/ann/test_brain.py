import unittest
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import brain

class BrainTests(unittest.TestCase):
    def setUp(self):
        # Fixed test state, deliberately independent of the live project ledger.
        source = {"commit": "a" * 40, "path": "docs/ann/CHECKPOINT.md"}
        def record(ident, kind, status, summary, links=()):
            return dict(id=ident, type=kind, status=status, summary=summary,
                        links=list(links), source=dict(source))
        self.d = {"version": 1, "namespace": "bce-ann", "branch": brain.BRANCH,
                  "records": [
                      record("ANS-M01", "task", "done", "Memory research"),
                      record("ANS-M02a", "task", "in_progress", "Minimal memory", ["ANS-M01"]),
                      record("ANS-M02b", "task", "planned", "Retrieval", ["ANS-M02a"]),
                      record("D-001", "decision", "approved", "Canonical ledger", ["ANS-M02a"]),
                  ]}
    def test_valid(self):
        self.assertIs(brain.validate(self.d),self.d)
    def test_duplicate(self):
        self.d["records"].append(copy.deepcopy(self.d["records"][0]))
        with self.assertRaises(ValueError): brain.validate(self.d)
    def test_branch(self):
        self.d["branch"]="development/bce-llm-converter"
        with self.assertRaises(ValueError): brain.validate(self.d)
    def test_dangling(self):
        self.d["records"][0]["links"]=["missing"]
        with self.assertRaises(ValueError): brain.validate(self.d)
    def test_search(self):
        self.assertEqual(brain.search(self.d,"ANS-M01")[0]["id"],"ANS-M01")
    def test_traverse(self):
        rows=brain.traverse(self.d,"ANS-M02a")
        self.assertIn("D-001",[r["id"] for r in rows])
        self.assertEqual(len(rows),len({r["id"] for r in rows}))
    def test_status(self):
        changed=brain.set_status(self.d,"ANS-M02a","blocked")
        self.assertEqual(brain.search(changed,"ANS-M02a")[0]["status"],"blocked")
        self.assertNotEqual(brain.search(self.d,"ANS-M02a")[0]["status"],"blocked")
    def test_dependency(self):
        with self.assertRaises(ValueError): brain.set_status(self.d,"ANS-M02b","done")
    def test_render(self):
        self.assertIn("ANS-M02a",brain.render(self.d))
        self.assertEqual(brain.render(self.d),brain.render(self.d))

    def test_reopen_dependency(self):
        changed=brain.set_status(self.d,"ANS-M02a","done")
        with self.assertRaises(ValueError):
            brain.set_status(changed,"ANS-M01","in_progress")
    def test_locator(self):
        loc=brain.locator()
        self.assertEqual(loc["branch"],brain.BRANCH)
        self.assertEqual(loc["graph_freshness"],"UNKNOWN")
        self.assertEqual(loc["ledger"],"docs/ann/brain.json")
    def test_cli_mission_sync_and_branch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            subprocess.run(["git","init","-q","-b",brain.BRANCH,tmp],check=True)
            ledger=root/"brain.json"
            ledger.write_text(json.dumps(self.d),encoding="utf-8")
            mission=root/"MISSION_CONTROL.md"
            def cmd(*args):
                return subprocess.run([sys.executable,brain.__file__,"--ledger",str(ledger),*args],
                                      capture_output=True,text=True)
            self.assertNotEqual(cmd("mission","--check").returncode,0)
            self.assertEqual(cmd("status","ANS-M02a","blocked").returncode,0)
            self.assertEqual(cmd("mission","--check").returncode,0)
            self.assertIn("| ANS-M02a | task | blocked |",mission.read_text())
            mission.write_text("stale")
            self.assertNotEqual(cmd("mission","--check").returncode,0)
            self.assertEqual(cmd("mission","--write").returncode,0)
            self.assertEqual(cmd("mission","--check").returncode,0)
            subprocess.run(["git","symbolic-ref","HEAD","refs/heads/wrong"],cwd=tmp,check=True)
            before=ledger.read_bytes()
            self.assertNotEqual(cmd("status","ANS-M02a","done").returncode,0)
            self.assertEqual(ledger.read_bytes(),before)

if __name__=="__main__": unittest.main()
