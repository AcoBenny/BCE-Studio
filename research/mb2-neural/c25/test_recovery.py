"""New C25B delta only: inert files, forced interruption states, no native build."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import install_core as core
import windows_installer as wrapper


class Recovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = core.init(self.base / "app")
        self.data = self.base / "data"
        self.data.mkdir()
        (self.data / "profile.json").write_bytes(b"keep")
        (self.data / "model.gguf").write_bytes(b"keep model")
        self.link = self.base / wrapper.LINK
        self.external = self.base / "candidate.exe"
        self.external.write_bytes(b"wrapper")
        self.ws = core.digest(b"wrapper")
        self.source = self.base / "source"
        self.source.mkdir()
        (self.source / "BCE-Studio.exe").write_bytes(b"fixture studio")
        (self.source / "NOTICE").write_bytes(b"notice")
        self.raw = core.make_manifest(self.source, "1.0", {
            "BCE-Studio.exe": "runtime", "NOTICE": "notice"})
        self.sha = core.digest(self.raw)

    def install(self, **kw):
        return wrapper.install(self.root, self.link, self.source, self.raw, self.sha,
                               self.external, self.ws, lambda p: True,
                               lambda p, t: p.write_bytes(b"link"), **kw)

    def assert_data(self):
        self.assertEqual((self.data / "profile.json").read_bytes(), b"keep")
        self.assertEqual((self.data / "model.gguf").read_bytes(), b"keep model")

    def test_partial_stage_resume_and_unknown_refusal(self):
        candidate = self.root / (".stage-" + self.sha)
        (candidate / "payload").mkdir(parents=True)
        (candidate / "manifest.json").write_bytes(self.raw)
        (candidate / "payload/BCE-Studio.exe").write_bytes(b"fixture")
        unknown = candidate / "payload/user.txt"
        unknown.write_bytes(b"keep")
        with self.assertRaisesRegex(ValueError, "unknown"):
            self.install(resume=True)
        self.assertEqual(unknown.read_bytes(), b"keep")
        unknown.unlink()
        self.install(resume=True)
        self.assertEqual(core.active(self.root)["version"], "1.0")
        self.assertFalse(candidate.exists())
        self.assert_data()

    def test_resume_published_payload_pending_shortcut_and_pointer(self):
        core.stage(self.root, self.source, self.raw, self.sha)
        (self.root / ".wrapper-pending").write_bytes(b"wrap")
        candidate = self.link.parent / (wrapper.LINK + ".pending.lnk")
        candidate.write_bytes(b"link")
        core.write_new(self.root / "shortcut.json", core.canonical({
            "path": str(self.link), "sha256": core.digest(b"link")}))
        (self.root / ".active-pending").write_bytes(b'{"manifest')
        self.install(resume=True)
        self.assertTrue(self.link.exists())
        self.assertFalse(candidate.exists())
        self.assertFalse((self.root / ".active-pending").exists())
        self.assertEqual(core.active(self.root)["manifest_sha256"], self.sha)

    def test_interrupted_removal_resumes_and_preserves_data(self):
        self.install()
        payload = self.root / "versions/1.0/payload"
        real = core.remove_payload
        def interrupted(path):
            (path / "NOTICE").unlink()
            raise OSError("interrupted")
        with patch.object(core, "remove_payload", side_effect=interrupted):
            with self.assertRaises(OSError):
                wrapper.uninstall(self.root, self.link, "1.0", self.sha)
        self.assertFalse((payload / "NOTICE").exists())
        unknown = payload / "user.txt"
        unknown.write_bytes(b"keep")
        with self.assertRaisesRegex(ValueError, "unknown"):
            wrapper.uninstall(self.root, self.link, "1.0", self.sha)
        self.assertEqual(unknown.read_bytes(), b"keep")
        unknown.unlink()
        self.assertIs(core.remove_payload, real)
        wrapper.uninstall(self.root, self.link, "1.0", self.sha)
        self.assertFalse(self.link.exists())
        self.assertFalse(any((self.root / "versions").iterdir()))
        self.assert_data()

    def test_shortcut_removal_interruption(self):
        self.install()
        original = Path.unlink
        def interrupted(path, *a, **kw):
            if path == self.root / "shortcut.json":
                raise OSError("interrupted")
            return original(path, *a, **kw)
        with patch.object(Path, "unlink", interrupted):
            with self.assertRaises(OSError):
                wrapper.uninstall(self.root, self.link, "1.0", self.sha)
        self.assertFalse(self.link.exists())
        wrapper.uninstall(self.root, self.link, "1.0", self.sha)
        self.assertFalse((self.root / ".uninstall.json").exists())
        self.assert_data()

    def test_cleanup_refuses_running_wrong_or_unknown_then_completes(self):
        self.install()
        with self.assertRaises(ValueError):
            wrapper.cleanup(self.root, self.link, self.external, self.ws)
        wrapper.uninstall(self.root, self.link, "1.0", self.sha)
        with self.assertRaises(ValueError):
            wrapper.cleanup(self.root, self.link, self.root / wrapper.WRAPPER, self.ws)
        with self.assertRaises(ValueError):
            wrapper.cleanup(self.root, self.link, self.external, "0" * 64)
        unknown = self.root / "unknown"
        unknown.write_bytes(b"preserve")
        with self.assertRaises(ValueError):
            wrapper.cleanup(self.root, self.link, self.external, self.ws)
        self.assertEqual(unknown.read_bytes(), b"preserve")
        unknown.unlink()
        wrapper.cleanup(self.root, self.link, self.external, self.ws)
        self.assertFalse(self.root.exists())
        self.assert_data()

    def test_lease_releases_after_process_exit(self):
        import subprocess
        import sys
        lease = self.base / "lease"
        code = ("import os; from pathlib import Path; import install_core as c; "
                "p=Path(os.environ['TEST_LEASE']); "
                "m=c.lease(p); m.__enter__(); os._exit(0)")
        subprocess.run([sys.executable, "-c", code], check=True,
                       env={**os.environ, "TEST_LEASE": str(lease)})
        with core.lease(lease):
            with self.assertRaises(OSError):
                with core.lease(lease):
                    self.fail("overlapping lease")
        with core.lease(lease):
            pass

    def test_owned_root_initialization_resume(self):
        (self.root / "versions").rmdir()
        self.install(resume=True)
        self.assertEqual(core.active(self.root)["version"], "1.0")
        self.assert_data()

    def test_modified_partial_refuses(self):
        candidate = self.root / (".stage-" + self.sha)
        (candidate / "payload").mkdir(parents=True)
        (candidate / "manifest.json").write_bytes(self.raw)
        bad = candidate / "payload/BCE-Studio.exe"
        bad.write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "changed"):
            self.install(resume=True)
        self.assertEqual(bad.read_bytes(), b"wrong")
        self.assert_data()


if __name__ == "__main__":
    unittest.main()
