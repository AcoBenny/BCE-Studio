"""Static package differential and model refusal tests. No package execution."""
import ast
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock
import g21_rc_derivation as d
import g21_rc_model as guard


class Delta(unittest.TestCase):
    def test_gateway_library(self):
        for path in (d.COLD,d.RESOURCE):
            raw = (d.old.HERE.parents[1]/path).read_bytes()
            tree = ast.parse(raw)
            self.assertEqual(tree.body[-2 if path == d.COLD else -3].name,"main")
            kept = [ast.dump(t) for t in tree.body[:-1] if getattr(t,"name",None) != "main"]
            self.assertEqual(kept,[ast.dump(t) for t in ast.parse(d.library(raw)).body])

    def test_source_shift(self):
        with self.assertRaises(ValueError):
            d.change(b"old old",b"old",b"new")
        with self.assertRaises(ValueError):
            d.derive({"manifest.json":b"{}"},b"", "x"*40)

    def test_drive_path(self):
        guard.local_name("C:/models/Rapid.gguf")
        for path in ("C:/a:b.gguf","//host/share/file.gguf","C:relative.gguf",
                     "C:/bad./x.gguf","C:/../x.gguf","C:/bad.gguf:ads.gguf"):
            with self.assertRaises(ValueError):
                guard.local_name(path)

    def test_link_change_on_held_file(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root)/"fixture"
            with p.open("xb") as f:
                held = SimpleNamespace(path=p,stream=f,check=Mock())
                guard.single_source(held)
                (p.parent/"alias").hardlink_to(p)
                with self.assertRaises(ValueError):
                    guard.single_source(held)
                held.check.assert_called_once()
