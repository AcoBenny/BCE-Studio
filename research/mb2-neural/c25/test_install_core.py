import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import install_core as core


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = core.init(self.base / "BCE Studio")
        self.data = self.base / "User Data"
        self.data.mkdir()
        (self.data / "profile.txt").write_bytes(b"keep profile")
        (self.data / "model.gguf").write_bytes(b"keep model")

    def package(self, version):
        source = self.base / ("package-" + version)
        source.mkdir()
        (source / "_internal").mkdir()
        files = {"BCE-Studio.exe": b"synthetic " + version.encode(),
                 "_internal/runtime.dll": b"fixture", "NOTICE.txt": b"test only"}
        for n, b in files.items():
            (source / n).write_bytes(b)
        raw = core.canonical({"schema": core.SCHEMA, "version": version,
            "files": [{"path": n, "bytes": len(b), "sha256": core.digest(b),
                       "role": "notice" if n.endswith(".txt") else "runtime"}
                      for n, b in sorted(files.items())]})
        return source, raw, core.digest(raw)

    def put(self, version):
        args = self.package(version)
        core.stage(self.root, *args)
        return args[-1]

    def snapshot(self):
        return {p.name: p.read_bytes() for p in self.data.iterdir()}

    def test_install_upgrade_rollback_uninstall(self):
        original = self.snapshot()
        one = self.put("1.0")
        self.assertIsNone(core.active(self.root))
        core.activate(self.root, "1.0", one, lambda p: (p / "BCE-Studio.exe").is_file())
        two = self.put("2.0")
        self.assertEqual(core.active(self.root)["version"], "1.0")
        old = core.activate(self.root, "2.0", two, lambda p: True)
        self.assertEqual(old["version"], "1.0")
        core.activate(self.root, "1.0", one, lambda p: True)
        core.uninstall_inactive(self.root, "2.0", two)
        self.assertFalse((self.root / "versions/2.0").exists())
        self.assertEqual(core.active(self.root)["version"], "1.0")
        self.assertEqual(self.snapshot(), original)
        with self.assertRaisesRegex(ValueError, "active"):
            core.uninstall_inactive(self.root, "1.0", one)
        core.deactivate(self.root, "1.0", one)
        self.assertIsNone(core.active(self.root))
        core.uninstall_inactive(self.root, "1.0", one)
        self.assertEqual(list((self.root / "versions").iterdir()), [])
        self.assertEqual(self.snapshot(), original)

    def test_failed_launch_and_pointer_commit_preserve_previous(self):
        one, two = self.put("1.0"), self.put("2.0")
        core.activate(self.root, "1.0", one, lambda p: True)
        with self.assertRaisesRegex(ValueError, "launch check"):
            core.activate(self.root, "2.0", two, lambda p: False)
        with patch.object(core.os, "replace", side_effect=PermissionError("busy")):
            with self.assertRaises(PermissionError):
                core.activate(self.root, "2.0", two, lambda p: True)
        self.assertEqual(core.active(self.root)["version"], "1.0")

    def test_disk_and_cancel_preserve_previous(self):
        one = self.put("1.0")
        core.activate(self.root, "1.0", one, lambda p: True)
        args = self.package("2.0")
        with patch.object(core.shutil, "disk_usage", return_value=type("D", (), {"free": 1})()):
            with self.assertRaisesRegex(ValueError, "disk"):
                core.stage(self.root, *args)
        calls = iter([False, False, False, True])
        with self.assertRaisesRegex(ValueError, "cancelled"):
            core.stage(self.root, *args, cancelled=lambda: next(calls, True))
        self.assertEqual(core.active(self.root)["version"], "1.0")
        self.assertEqual([x.name for x in (self.root / "versions").iterdir()], ["1.0"])
        self.assertFalse(any(p.name.startswith(".staging-") for p in self.root.iterdir()))

    def test_manifest_digest_missing_and_tamper(self):
        source, raw, expected = self.package("1.0")
        with self.assertRaisesRegex(ValueError, "identity"):
            core.stage(self.root, source, raw, "0"*64)
        (source / "BCE-Studio.exe").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "changed"):
            core.stage(self.root, source, raw, expected)
        (source / "BCE-Studio.exe").unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            core.stage(self.root, source, raw, expected)

    def test_path_and_case_and_model_refusals(self):
        for paths in [["../escape"], ["CON.txt"], ["A.dll", "a.dll"],
                      ["X/a.dll", "x/b.dll"], ["X", "X/a.dll"], ["model.gguf"],
                      ["abc:stream"], ["a\\b"], ["a."], ["."]]:
            with self.subTest(paths=paths):
                raw = core.canonical({"schema": core.SCHEMA, "version": "1.0",
                  "files": [{"path": p, "bytes": 0, "sha256": core.digest(b""),
                             "role": "runtime"} for p in sorted(paths)]})
                with self.assertRaises(ValueError):
                    core.parse_manifest(raw, core.digest(raw))

    def test_unknown_user_file_and_tamper_block_uninstall(self):
        one = self.put("1.0")
        path = self.root / "versions/1.0/payload"
        (path / "user.txt").write_bytes(b"do not delete")
        with self.assertRaisesRegex(ValueError, "unexpected"):
            core.uninstall_inactive(self.root, "1.0", one)
        self.assertEqual((path / "user.txt").read_bytes(), b"do not delete")
        (path / "user.txt").unlink()
        (path / "BCE-Studio.exe").write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError, "changed"):
            core.activate(self.root, "1.0", one, lambda p: True)
        with self.assertRaisesRegex(ValueError, "changed"):
            core.uninstall_inactive(self.root, "1.0", one)

    def test_owned_root_exclusive_version_and_operation(self):
        with self.assertRaises(FileExistsError):
            core.init(self.data)
        args = self.package("1.0")
        core.stage(self.root, *args)
        with self.assertRaisesRegex(ValueError, "version already"):
            core.stage(self.root, *args)
        (self.root / ".operation-lock").write_bytes(b"previous incomplete")
        with self.assertRaises(FileExistsError):
            core.activate(self.root, "1.0", args[-1], lambda p: True)

    def test_manifest_generation_uses_explicit_inventory(self):
        source, raw, expected = self.package("1.0")
        roles = {i["path"]: i["role"] for i in core.parse_manifest(raw, expected)["files"]}
        self.assertEqual(core.make_manifest(source, "1.0", roles), raw)
        (source / "unreviewed.dll").write_bytes(b"unexpected")
        with self.assertRaisesRegex(ValueError, "unexpected"):
            core.make_manifest(source, "1.0", roles)

    def test_link_refusal(self):
        source, raw, expected = self.package("1.0")
        target = source / "BCE-Studio.exe"
        target.unlink()
        os.link(self.data / "profile.txt", target)
        with self.assertRaisesRegex(ValueError, "file type"):
            core.stage(self.root, source, raw, expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)
