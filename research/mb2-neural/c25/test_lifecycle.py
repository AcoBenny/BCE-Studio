import tempfile
import unittest
from pathlib import Path
import install_core as core
from lifecycle import Lifecycle


class LifecycleTest(unittest.TestCase):
    def test_install_resume_launch_remove(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = base / "source"
            source.mkdir()
            (source / "app.exe").write_bytes(b"fixture")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "keep").write_bytes(b"user")
            app = Lifecycle(base / "app", workspace)
            app.initialize()
            raw = core.make_manifest(source, "1", {"app.exe": "launcher"})
            expected = core.digest(raw)
            with self.assertRaises(ValueError):
                app.install(source, raw, expected, lambda _: False)
            app.install(source, raw, expected, lambda _: True)
            app.verify("1", expected)
            app.launch("1", expected, lambda _: True)
            app.uninstall("1", expected)
            self.assertEqual((workspace / "keep").read_bytes(), b"user")
            self.assertIsNone(core.active(app.root))
            self.assertFalse((app.root / "versions" / "1").exists())

    def test_workspace_overlap(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                Lifecycle(Path(tmp) / "app", Path(tmp))
