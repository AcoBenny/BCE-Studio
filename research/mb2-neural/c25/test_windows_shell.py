"""New B01.6 contract fixtures. Fake handle backend; not Windows qualification."""
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import install_core as core
import windows_shell as shell
import installer_cli as cli


def identity(path):
    st = core.no_link(path)
    return {"volume": st.st_dev, "file_id": st.st_ino,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def change(path, expected, destination=None):
    core.require(identity(path) == expected, "changed identity")
    if destination is None:
        path.unlink()
    else:
        core.require(not destination.exists(), "publication collision")
        path.rename(destination)


class ShellTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.root = core.init(base / "app")
        self.workspace = base / "workspace"
        self.workspace.mkdir()
        (self.workspace / "keep").write_text("user")
        self.programs = base / "programs"
        self.programs.mkdir()
        self.link = self.programs / shell.LINK
        self.pending = self.programs / shell.PENDING
        self.digest = "a" * 64

    def install(self, publish=change):
        return shell.install(self.root, self.workspace, self.programs, "1",
                             self.digest, self.root / "python.exe",
                             self.root / "installer_cli.py", "python.exe",
                             "launch.py", "native",
                             make_link=lambda p, t, a: core.write_new(p, (str(t) + a).encode()),
                             identity=identity, change=publish)

    def remove(self, version="1", remove=change):
        return shell.remove(self.root, self.workspace, self.programs, version,
                            self.digest, identity=identity, change=remove)

    def test_publish_idempotent_remove_and_workspace(self):
        self.assertEqual(self.install(), self.link)
        self.assertEqual(self.install(), self.link)
        self.assertFalse(self.remove("2"))
        self.assertTrue(self.link.exists())
        self.assertTrue(self.remove())
        self.assertFalse(self.link.exists())
        self.assertEqual((self.workspace / "keep").read_text(), "user")

    def test_foreign_target_and_pending_preserved(self):
        self.link.write_bytes(b"foreign")
        with self.assertRaises(ValueError):
            self.install()
        self.assertFalse(self.remove())
        self.assertEqual(self.link.read_bytes(), b"foreign")
        self.link.unlink()
        self.pending.write_bytes(b"unknown")
        with self.assertRaises(ValueError):
            self.install()
        self.assertEqual(self.pending.read_bytes(), b"unknown")

    def test_same_bytes_different_file_preserved(self):
        self.install()
        old = self.link.with_suffix(".old")
        self.link.rename(old)
        self.link.write_bytes(old.read_bytes())
        with self.assertRaises(ValueError):
            self.remove()
        self.assertTrue(self.link.exists())

    def test_modified_bytes_preserved(self):
        self.install()
        self.link.write_bytes(b"modified")
        with self.assertRaises(ValueError):
            self.remove()
        self.assertEqual(self.link.read_bytes(), b"modified")

    def test_recover_publication_and_removal(self):
        def interrupt(*args):
            raise OSError("interrupted")
        with self.assertRaises(OSError):
            self.install(interrupt)
        self.assertTrue(self.pending.exists())
        self.install()
        def remove_then_interrupt(path, expected):
            change(path, expected)
            raise OSError("interrupted")
        with self.assertRaises(OSError):
            self.remove(remove=remove_then_interrupt)
        self.assertTrue((self.root / shell.RECEIPT).exists())
        self.assertTrue(self.remove())
        self.assertFalse((self.root / shell.RECEIPT).exists())

    def test_destination_created_during_publication(self):
        def collision(path, expected, destination):
            destination.write_bytes(b"foreign")
            change(path, expected, destination)
        with self.assertRaises(ValueError):
            self.install(collision)
        self.assertEqual(self.link.read_bytes(), b"foreign")
        with self.assertRaises(ValueError):
            self.remove()
        self.assertTrue(self.pending.exists())


class ServiceTest(unittest.TestCase):
    def test_supervise_after_http_ready(self):
        import io
        with tempfile.TemporaryDirectory() as d:
            payload = Path(d)
            for name in ("python.exe", "launch.py"):
                (payload / name).write_bytes(b"fixture")
            proc = mock.Mock()
            proc.stdout = io.StringIO("BCE READY http://127.0.0.1:12345/\n")
            proc.poll.side_effect = [None, None, 0]
            proc.wait.return_value = 0
            conn = mock.Mock()
            conn.getresponse.return_value.status = 200
            with mock.patch.object(cli.subprocess, "Popen", return_value=proc), \
                 mock.patch.object(cli.http.client, "HTTPConnection", return_value=conn), \
                 mock.patch.object(cli.webbrowser, "open") as browser:
                self.assertTrue(cli._service(payload, "python.exe", "launch.py",
                                             "native", payload, persistent=True))
                browser.assert_called_once_with("http://127.0.0.1:12345/")
                proc.wait.assert_called_once()
                proc.terminate.assert_not_called()


@unittest.skipUnless(os.name == "nt", "NOT_RUN: Windows required")
class NativeShellTest(unittest.TestCase):
    def test_native_handle_rename_collision_and_delete(self):
        with tempfile.TemporaryDirectory() as d:
            src, dst = Path(d) / "pending.lnk", Path(d) / "final.lnk"
            src.write_bytes(b"fixture")
            owned = shell.native_identity(src)
            dst.write_bytes(b"foreign")
            with self.assertRaises(OSError):
                shell.native_change(src, owned, dst)
            self.assertEqual(dst.read_bytes(), b"foreign")
            dst.unlink()
            shell.native_change(src, owned, dst)
            self.assertEqual(shell.native_identity(dst), owned)
            shell.native_change(dst, owned)
            self.assertFalse(dst.exists())

    def test_com_readback_and_owned_removal(self):
        import sys
        import windows_installer as win
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            pending, final = root / "pending.lnk", root / "final.lnk"
            system32 = Path(os.environ["SystemRoot"]) / "System32"
            win.native_link(pending, Path(sys.executable), system32, "-B --version")
            owned = shell.native_identity(pending)
            shell.native_change(pending, owned, final)
            self.assertEqual(shell.native_identity(final), owned)
            shell.native_change(final, owned)
            self.assertFalse(final.exists())


if __name__ == "__main__":
    unittest.main()
