"""New C25A/B adapter checks only; synthetic files and native API doubles."""
import ast
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

import install_core as core
import package_inventory as inv
import windows_installer as win


class Integration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.local = self.base / "local"
        self.programs = self.base / "Start Menu Programs"
        self.local.mkdir()
        self.programs.mkdir()
        self.root, self.data, self.link = win.paths(self.local, self.programs)
        self.data.mkdir()
        (self.data / "old-profile").write_bytes(b"keep")
        self.wrapper = self.base / "wrapper.exe"
        self.wrapper.write_bytes(b"test wrapper")
        self.wrapper_sha = core.file_hash(self.wrapper)[1]

    def package(self, ver):
        source = self.base / ("package-" + ver)
        source.mkdir()
        files = {
            "BCE-Studio.exe": ("studio", "runtime"),
            "python312.dll": ("python", "runtime"),
            "multiarray.pyd": ("numpy", "runtime"),
            "OpenBLAS.dll": ("blas", "runtime"),
            "VCRuntime140.dll": ("vcruntime", "runtime"),
            "tcl86t.dll": ("tk", "runtime"),
            "tk86t.dll": ("tk", "runtime"),
            "NOTICE.txt": ("notices", "notice"),
        }
        for name in files:
            (source / name).write_bytes((ver + name).encode())
        inner = {name: core.file_hash(source / name)[1] for name in files}
        (source / "studio-manifest.json").write_text(json.dumps(inner))
        files["studio-manifest.json"] = ("studio", "runtime")
        components = {component: {"version": {"python": "3.12.10", "numpy": "2.2.6"}.get(component, "fixture"),
                                  "license_sha256": core.digest(b"fixture license"),
                                  "origin_sha256": core.digest(b"fixture origin")}
                      for component in inv.REQUIRED}
        obj = {"schema": inv.SCHEMA, "build": {"platform": "windows-x64", "python": "3.12.10",
                                                "numpy": "2.2.6", "pyinstaller": "6.16.0"},
               "components": components, "files": [
                   {"path": name, "component": component, "role": role,
                    "bytes": core.file_hash(source / name)[0],
                    "sha256": core.file_hash(source / name)[1]}
                   for name, (component, role) in sorted(files.items())]}
        raw = core.canonical(obj)
        manifest = inv.prepare(source, raw, core.digest(raw), ver)
        return source, obj, manifest

    def fake_link(self, path, target):
        path.write_bytes(("fixture shortcut:" + str(target) + ":launch").encode())

    def install(self, ver, probe=lambda p: True):
        s, _, manifest = self.package(ver)
        d = core.digest(manifest)
        win.install(self.root, self.link, s, manifest, d,
                    self.wrapper, self.wrapper_sha, probe, self.fake_link)
        return d

    def test_inventory_and_inner_manifest_exact(self):
        source, obj, raw = self.package("1.0")
        expected = core.digest(core.canonical(obj))
        self.assertEqual(inv.prepare(source, core.canonical(obj), expected, "1.0"), raw)
        with self.assertRaisesRegex(ValueError, "identity"):
            inv.prepare(source, core.canonical(obj), "0"*64, "1.0")
        # Even with a new outer inventory hash, mismatch in inner manifest refuses.
        (source / "studio-manifest.json").write_text("{}")
        f = next(f for f in obj["files"] if f["path"] == "studio-manifest.json")
        f["bytes"], f["sha256"] = core.file_hash(source / f["path"])
        revised = core.canonical(obj)
        with self.assertRaisesRegex(ValueError, "inner/outer"):
            inv.prepare(source, revised, core.digest(revised), "1.0")

    def test_missing_dependency_license_pin_and_changed_file(self):
        source, obj, _ = self.package("1.0")
        for change in ("license", "pin", "missing-tk", "changed"):
            with self.subTest(change=change):
                x = json.loads(core.canonical(obj))
                if change == "license":
                    x["components"]["blas"]["license_sha256"] = ""
                elif change == "pin":
                    x["build"]["numpy"] = "9"
                elif change == "missing-tk":
                    x["files"] = [f for f in x["files"] if f["path"] != "tk86t.dll"]
                else:
                    (source / "OpenBLAS.dll").write_bytes(b"tamper")
                raw = core.canonical(x)
                with self.assertRaises(ValueError):
                    inv.prepare(source, raw, core.digest(raw), "1.0")

    def test_wrapper_stable_shortcut_upgrade_rollback_and_launch(self):
        one = self.install("1.0")
        shortcut = self.link.read_bytes()
        two = self.install("2.0")
        self.assertEqual(self.link.read_bytes(), shortcut)
        self.assertEqual(core.active(self.root)["version"], "2.0")
        core.activate(self.root, "1.0", one, lambda p: True)
        observed = {}
        def popen(args, **kw):
            observed.update(args=args, **kw)
        win.launch(self.root, self.local, self.base, popen=popen)
        self.assertEqual(observed["args"], [str(self.root / "versions/1.0/payload/BCE-Studio.exe")])
        self.assertEqual(observed["env"]["LOCALAPPDATA"], str(self.local))
        win.uninstall(self.root, self.link, "2.0", two)
        self.assertEqual(self.link.read_bytes(), shortcut)
        win.uninstall(self.root, self.link, "1.0", one)
        self.assertFalse(self.link.exists())
        self.assertEqual((self.data / "old-profile").read_bytes(), b"keep")

    def test_failed_upgrade_keeps_active_and_shortcut(self):
        self.install("1.0")
        saved = self.link.read_bytes()
        with self.assertRaisesRegex(ValueError, "launch check"):
            self.install("2.0", lambda p: False)
        self.assertEqual(core.active(self.root)["version"], "1.0")
        self.assertEqual(self.link.read_bytes(), saved)
        self.assertEqual((self.data / "old-profile").read_bytes(), b"keep")

    def test_failed_first_install_no_visible_shortcut(self):
        with self.assertRaisesRegex(ValueError, "launch check"):
            self.install("1.0", lambda p: False)
        self.assertFalse(self.link.exists())
        self.assertIsNone(core.active(self.root))
        self.assertTrue((self.root / "versions/1.0").is_dir())

    def test_unowned_or_changed_shortcut_refused(self):
        self.link.write_bytes(b"user shortcut")
        with self.assertRaisesRegex(ValueError, "unowned"):
            self.install("1.0")
        self.assertEqual(self.link.read_bytes(), b"user shortcut")
        self.link.unlink()
        one = self.install("2.0")
        self.link.write_bytes(b"user changed")
        with self.assertRaisesRegex(ValueError, "ownership"):
            win.uninstall(self.root, self.link, "2.0", one)
        self.assertEqual(core.active(self.root)["version"], "2.0")
        self.assertEqual(self.link.read_bytes(), b"user changed")

    def test_startup_receipt_and_isolated_profile(self):
        payload, _, _ = self.package("1.0")
        def run(args, **kw):
            self.assertEqual(args[1], "--c25-startup-probe")
            self.assertNotEqual(kw["env"]["LOCALAPPDATA"], str(self.local))
            self.assertEqual(kw["timeout"], 30)
            self.assertEqual(kw["cwd"], payload)
            Path(args[2]).write_bytes(win.PROBE)
            return SimpleNamespace(returncode=0)
        self.assertTrue(win.startup_check(payload, self.base, run=run))
        self.assertFalse(win.startup_check(payload, self.base,
                         run=lambda *a, **k: SimpleNamespace(returncode=0)))
        self.assertFalse(win.startup_check(payload, self.base,
                         run=lambda *a, **k: SimpleNamespace(returncode=1)))
        self.assertEqual((self.data / "old-profile").read_bytes(), b"keep")

    def test_startup_hook_source_contract(self):
        root = Path(__file__).resolve().parents[2] / "bce-executable-memory/BCE-FCR015/studio.py"
        if not root.is_file():
            root = Path(__file__).with_name("studio.py")  # exact fetched copy in scratch
        source = root.read_text()
        ast.parse(source)
        self.assertIn("main(startup_probe=True)", source)
        self.assertIn("if startup_probe:", source)
        self.assertIn("nav.select()!=str(home_page)", source)
        self.assertIn("report.open('xb')", source)
        self.assertIn(win.PROBE.decode().strip(), source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
