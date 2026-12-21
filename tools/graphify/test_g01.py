"""Focused G01 tests; no BCE product tests or source execution."""
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import g01


class Freshness(unittest.TestCase):
    def setUp(self):
        self.repo = g01.ROOT
        self.head,self.rows = g01.inventory(self.repo)

    def test_actual_snapshot_verified(self):
        r,_ = g01.check(self.repo)
        self.assertEqual(r["files_admitted"],len(self.rows))
        self.assertEqual(r["input_tokens"],0)
        self.assertEqual(r["output_tokens"],0)

    def test_graph_only_commit_does_not_invalidate_source_fingerprint(self):
        with mock.patch.object(g01,"inventory",return_value=("0"*40,self.rows)):
            g01.check(self.repo)

    def test_changed_source_is_stale(self):
        rows = [dict(x) for x in self.rows]
        rows[0]["blob"] = "0"*40
        with mock.patch.object(g01,"inventory",return_value=(self.head,rows)):
            with self.assertRaisesRegex(ValueError,"STALE"):
                g01.check(self.repo)

    def test_dirty_source_is_stale(self):
        with mock.patch.object(g01,"dirty",return_value=["app/launch.py"]):
            with self.assertRaisesRegex(ValueError,"STALE"):
                g01.check(self.repo)

    def test_tampered_graph_refused(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            out = repo/g01.OUTPUT
            out.mkdir(parents=True)
            for p in (self.repo/g01.OUTPUT).iterdir():
                if p.is_file():
                    (out/p.name).write_bytes(p.read_bytes())
            with (out/"graph.json.gz").open("ab") as f:
                f.write(b"changed")
            with mock.patch.object(g01,"inventory",return_value=(self.head,self.rows)), \
                 mock.patch.object(g01,"dirty",return_value=[]):
                with self.assertRaisesRegex(ValueError,"artifact"):
                    g01.check(repo)

    def test_materialize_committed_blob(self):
        selected = [next(x for x in self.rows if x["path"]=="app/launch.py")]
        with tempfile.TemporaryDirectory() as d:
            g01.materialize(self.repo,selected,Path(d))
            self.assertEqual((Path(d)/"app/launch.py").read_bytes(),
                             g01.git(self.repo,"show",self.head+":app/launch.py"))

    def test_scope_and_nonrecursive_refresh_rules(self):
        p=g01.policy()
        for path in ("docs/converter/CHECKPOINT.md","tools/graphify/g01.py",
                     "research/model.gguf","research/receipt.json","app/page.html",
                     "research/../../secret.py","research/..\\secret.py"):
            self.assertFalse(g01.eligible(path,p),path)
        self.assertTrue(g01.eligible("app/launch.py",p))
        with mock.patch.object(g01,"version_check",side_effect=AssertionError("re-extract")):
            g01.refresh(self.repo)


if __name__=="__main__":
    unittest.main()
