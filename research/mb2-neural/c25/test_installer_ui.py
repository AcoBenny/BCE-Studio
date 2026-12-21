"""New B01.7 UI dispatcher integration fixtures, no native GUI or build."""
import contextlib
import hashlib
import io
from pathlib import Path
import tempfile
import threading
import unittest
from unittest import mock

import assembly
import install_core as core
import installer_cli as cli
import installer_ui as ui
import windows_shell as shell
import windows_installer as win


def identity(path):
    st = core.no_link(path)
    return {"volume": st.st_dev, "file_id": st.st_ino,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def change(path, expected, destination=None):
    core.require(identity(path) == expected, "changed link")
    if destination is None:
        path.unlink()
    else:
        core.require(not destination.exists(), "publication collision")
        path.rename(destination)


class ProductFlowTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root = base / "application"
        self.workspace = base / "workspace"
        self.workspace.mkdir()
        (self.workspace / "keep").write_text("owner data")
        self.programs = base / "programs"
        self.programs.mkdir()
        self.source = base / "payload"
        self.source.mkdir()
        for rel in ("runtime/python.exe", "app/launch.py"):
            p = self.source / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"inert fixture")
        roles = assembly.attach_arena_installer(self.source)
        roles.update({"runtime/python.exe": "runtime", "app/launch.py": "launcher"})
        self.manifest = base / "manifest.json"
        raw = core.make_manifest(self.source, "1.0", roles)
        self.manifest.write_bytes(raw)
        self.values = {"source": str(self.source), "manifest": str(self.manifest),
                       "digest": core.digest(raw), "version": "1.0",
                       "workspace": str(self.workspace), "python-rel": "runtime/python.exe",
                       "launcher-rel": "app/launch.py", "cli-rel": "installer/installer_cli.py",
                       "engine": "reference"}

    def call(self, action, **kwargs):
        return cli.main(ui.command_for(action, self.values, self.root), **kwargs)

    def fake_shell(self, publish=change):
        original_install, original_remove = shell.install, shell.remove
        stack = contextlib.ExitStack()
        stack.enter_context(mock.patch.object(cli, "shell_paths", return_value=(
            self.programs, lambda p, t, a: core.write_new(p, (str(t) + a).encode()))))
        stack.enter_context(mock.patch.object(shell, "install", side_effect=lambda *a, **kw:
            original_install(*a, **kw, identity=identity, change=publish)))
        stack.enter_context(mock.patch.object(shell, "remove", side_effect=lambda *a, **kw:
            original_remove(*a, **kw, identity=identity, change=change)))
        stack.enter_context(mock.patch.object(cli, "readiness", return_value=True))
        return stack

    def test_ui_install_verify_start_uninstall(self):
        messages = []
        with self.fake_shell():
            self.assertEqual(self.call("setup", report=lambda *m: messages.append(m)), 0)
            self.assertTrue((self.programs / shell.LINK).exists())
            self.assertEqual(self.call("verify"), 0)
            self.assertEqual(self.call("probe"), 0)
            def service(payload, py, launcher, engine, workspace, **kw):
                self.assertEqual(workspace, self.workspace)
                self.assertEqual(engine, "reference")
                self.assertTrue(kw["persistent"])
                kw["report"]("ready", "http://127.0.0.1:12345/")
                return True
            with mock.patch.object(cli, "_service", side_effect=service):
                self.assertEqual(self.call("start", report=lambda *m: messages.append(m)), 0)
            self.assertIn(("ready", "http://127.0.0.1:12345/"), messages)
            self.assertEqual(self.call("uninstall"), 0)
            self.assertFalse((self.programs / shell.LINK).exists())
            self.assertFalse((self.root / "versions" / "1.0").exists())
            self.assertEqual((self.workspace / "keep").read_text(), "owner data")

    def test_recover_after_shortcut_interruption(self):
        def interrupted(*args):
            raise OSError("interrupted publication")
        with self.fake_shell(interrupted):
            with self.assertRaisesRegex(RuntimeError, "Payload active; shortcut incomplete"):
                self.call("setup")
        self.assertTrue((self.root / shell.RECEIPT).exists())
        self.assertTrue((self.programs / shell.PENDING).exists())
        with self.fake_shell():
            self.assertEqual(self.call("recover"), 0)
            self.assertTrue((self.programs / shell.LINK).exists())
            self.assertFalse((self.programs / shell.PENDING).exists())
            self.call("uninstall")

    def test_foreign_shortcut_refused_before_root_creation(self):
        target = self.programs / shell.LINK
        target.write_bytes(b"foreign")
        with self.fake_shell():
            with self.assertRaisesRegex(ValueError, "unowned shortcut"):
                self.call("setup")
        self.assertFalse(self.root.exists())
        self.assertEqual(target.read_bytes(), b"foreign")

    def test_wrong_version_refused_before_root_creation(self):
        self.values["version"] = "2"
        with self.assertRaisesRegex(ValueError, "requested version"):
            self.call("setup")
        self.assertFalse(self.root.exists())

    def test_missing_manifest_owned_cli_dependency_refused(self):
        raw = self.manifest.read_bytes()
        manifest = core.parse_manifest(raw, self.values["digest"])
        manifest["files"] = [f for f in manifest["files"]
                             if f["path"] != "installer/windows_shell.py"]
        changed = core.canonical(manifest)
        self.manifest.write_bytes(changed)
        self.values["digest"] = core.digest(changed)
        with self.assertRaisesRegex(ValueError, "not manifest-owned"):
            self.call("setup")
        self.assertFalse(self.root.exists())

    def test_attach_refuses_existing_installer(self):
        original = (self.source / "installer" / "installer_cli.py").read_bytes()
        with self.assertRaisesRegex(ValueError, "already exists"):
            assembly.attach_arena_installer(self.source)
        self.assertEqual((self.source / "installer" / "installer_cli.py").read_bytes(), original)

    def test_ui_requires_explicit_digest(self):
        self.values["digest"] = ""
        with self.assertRaisesRegex(ValueError, "externally approved"):
            ui.command_for("setup", self.values, self.root)


class SupervisorAndEntryTest(unittest.TestCase):
    def test_ready_event_and_gui_stop(self):
        with tempfile.TemporaryDirectory() as d:
            payload = Path(d)
            for name in ("python.exe", "launch.py"):
                (payload / name).write_bytes(b"fixture")
            proc = mock.Mock()
            proc.stdout = io.StringIO("BCE READY http://127.0.0.1:12345/\n")
            proc.poll.return_value = None
            proc.wait.return_value = 0
            conn = mock.Mock()
            conn.getresponse.return_value.status = 200
            stop = threading.Event()
            seen = []
            def report(kind, msg):
                seen.append((kind, msg))
                stop.set()
            with mock.patch.object(cli.subprocess, "Popen", return_value=proc), \
                 mock.patch.object(cli.http.client, "HTTPConnection", return_value=conn), \
                 mock.patch.object(cli.webbrowser, "open"):
                self.assertTrue(cli._service(payload, "python.exe", "launch.py",
                            "native", payload, persistent=True, report=report, stop=stop))
            self.assertEqual(seen, [("ready", "http://127.0.0.1:12345/")])
            proc.terminate.assert_called_once()

    def test_existing_wrapper_opens_distinct_arena_ui(self):
        with mock.patch.object(win, "native"), \
             mock.patch.object(win, "known_folder", return_value=Path("fixture")), \
             mock.patch.object(ui, "run", return_value=0) as run:
            self.assertEqual(win.main(["arena-ui"]), 0)
            self.assertEqual(win.main([]), 0)
            self.assertEqual(run.call_count, 2)


if __name__ == "__main__":
    unittest.main()
