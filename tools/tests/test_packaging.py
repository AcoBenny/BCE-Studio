"""Packaging integrity tests: payload assembly, container footer, manifest and
the portable installer core (install/verify/uninstall lifecycle)."""
import hashlib
import json
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))


def sha256(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def read_manifest(payload):
    rows = {}
    lines = (Path(payload) / "manifest.bce").read_text(encoding="ascii").splitlines()
    magic, version, count = lines[0].split()
    assert magic == "BCEPKG1"
    assert int(count) == len(lines) - 1
    for line in lines[1:]:
        digest, size, rel = line.split()
        rows[rel] = (digest, int(size))
    return version, rows


def verify_tree(payload):
    version, rows = read_manifest(payload)
    actual = {}
    for path in sorted(Path(payload).rglob("*")):
        if path.is_file():
            rel = path.relative_to(payload).as_posix()
            if rel == "manifest.bce":
                continue
            actual[rel] = (sha256(path), path.stat().st_size)
    if actual != rows:
        missing = sorted(set(rows) - set(actual))
        extra = sorted(set(actual) - set(rows))
        bad = sorted(k for k in set(rows) & set(actual) if rows[k] != actual[k])
        raise AssertionError("manifest mismatch missing=%s extra=%s bad=%s" % (missing, extra, bad))
    return version, rows


class PackagingTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.runtime = self.base / "runtime"
        self.runtime.mkdir()
        (self.runtime / "python.exe").write_bytes(b"MZ-development-runtime")
        (self.runtime / "LICENSE.txt").write_text("PSF license placeholder for tests\n")

    def build(self, out):
        return subprocess.run(
            [sys.executable, "-B", str(TOOLS / "build_payload.py"), "--out", str(out),
             "--runtime-dir", str(self.runtime), "--allow-native-mismatch"],
            capture_output=True, text=True, timeout=300)

    def test_payload_manifest_and_pins(self):
        out = self.base / "payload"
        result = self.build(out)
        self.assertEqual(result.returncode, 0, result.stderr)
        version, rows = verify_tree(out)
        self.assertEqual(version, "1.0.0")
        self.assertIn("app/launch.py", rows)
        self.assertIn("app/BCE-022-R2/plasticity_r2.py", rows)
        self.assertIn("app/BCE-017/studio.html", rows)
        self.assertNotIn("app/BCE-023/theme.js", rows)
        # Theme overlay is appended to delivery copies only.
        self.assertIn(b"theme-switch", (out / "app/BCE-017/studio.js").read_bytes())
        self.assertIn(b"data-theme=black", (out / "app/BCE-017/studio.css").read_bytes())
        provenance = json.loads((out / "PROVENANCE.json").read_text())
        self.assertEqual(len(provenance["sources"]), 29)

    def test_tampered_payload_is_rejected(self):
        out = self.base / "payload"
        self.assertEqual(self.build(out).returncode, 0)
        target = out / "app" / "BCE-017" / "studio.py"
        target.write_bytes(target.read_bytes() + b"\n# mutation\n")
        with self.assertRaises(AssertionError):
            verify_tree(out)

    def test_container_footer_and_zip(self):
        out = self.base / "payload"
        self.assertEqual(self.build(out).returncode, 0)
        package = self.base / "package.bin"
        result = subprocess.run(
            [sys.executable, "-B", str(TOOLS / "make_setup.py"), "--payload", str(out),
             "--out", str(package)],
            capture_output=True, text=True, timeout=300)
        self.assertEqual(result.returncode, 0, result.stderr)
        raw = package.read_bytes()
        footer = raw[-64:]
        self.assertEqual(footer[:8], b"BCEPKG01")
        version, flags = struct.unpack("<II", footer[8:16])
        offset, length = struct.unpack("<QQ", footer[16:32])
        self.assertEqual(version, 1)
        self.assertEqual(offset, 0)
        self.assertEqual(offset + length, len(raw) - 64)
        payload_zip = raw[offset:offset + length]
        self.assertEqual(hashlib.sha256(payload_zip).digest(), footer[32:64])
        with zipfile.ZipFile(package.parent / "package.payload.zip") as archive:
            names = archive.namelist()
            self.assertIn("manifest.bce", names)
            self.assertIn("app/launch.py", names)
            self.assertEqual(len(names), len(set(names)))
            for info in archive.infolist():
                self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
                self.assertNotIn("..", info.filename.split("/"))
        receipt = json.loads(result.stdout)
        self.assertEqual(receipt["sha256"], sha256(package))
        self.assertEqual(receipt["payload_zip_sha256"], hashlib.sha256(payload_zip).hexdigest())

    def test_setup_prefix_is_preserved(self):
        out = self.base / "payload"
        self.assertEqual(self.build(out).returncode, 0)
        setup = self.base / "setup.exe"
        setup.write_bytes(b"MZ" + b"\x00" * 4094)
        package = self.base / "setup-full.exe"
        result = subprocess.run(
            [sys.executable, "-B", str(TOOLS / "make_setup.py"), "--payload", str(out),
             "--setup", str(setup), "--out", str(package)],
            capture_output=True, text=True, timeout=300)
        self.assertEqual(result.returncode, 0, result.stderr)
        raw = package.read_bytes()
        self.assertTrue(raw.startswith(setup.read_bytes()))
        self.assertEqual(raw[-64:-56], b"BCEPKG01")
        offset, length = struct.unpack("<QQ", raw[-64 + 16:-64 + 32])
        self.assertEqual(offset, len(setup.read_bytes()))
        self.assertEqual(offset + length, len(raw) - 64)
        self.assertEqual(hashlib.sha256(raw[offset:offset + length]).digest(), raw[-32:])

    @unittest.skipUnless(shutil.which("gcc"), "gcc is required for the portable core test")
    def test_posix_lifecycle_matches_windows_semantics(self):
        out = self.base / "payload"
        self.assertEqual(self.build(out).returncode, 0)
        package = self.base / "package.bin"
        self.assertEqual(subprocess.run(
            [sys.executable, "-B", str(TOOLS / "make_setup.py"), "--payload", str(out),
             "--out", str(package)], capture_output=True).returncode, 0)
        harness = self.base / "harness"
        build = subprocess.run(
            ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
             str(ROOT / "installer/src/bce_core.c"), str(ROOT / "installer/src/bce_posix.c"),
             str(ROOT / "installer/src/bce_harness.c"), "-o", str(harness)],
            capture_output=True, text=True)
        self.assertEqual(build.returncode, 0, build.stderr)
        root = self.base / "profile"
        root.mkdir()
        install = subprocess.run([str(harness), str(package), "install", str(root)],
                                 capture_output=True, text=True)
        self.assertEqual(install.returncode, 0, install.stderr)
        app = root / "app-1.0.0"
        self.assertTrue((app / "manifest.bce").is_file())
        verify_tree(app)
        self.assertEqual(subprocess.run([str(harness), str(package), "verify", str(root)],
                                        capture_output=True, text=True).returncode, 0)
        again = subprocess.run([str(harness), str(package), "install", str(root)],
                               capture_output=True, text=True)
        self.assertEqual(again.returncode, 0)
        self.assertIn("ALREADY_INSTALLED", again.stdout)
        # Tamper: verify and uninstall must both refuse.
        victim = app / "app" / "BCE-017" / "studio.py"
        original = victim.read_bytes()
        victim.write_bytes(original + b"\n# mutation\n")
        self.assertEqual(subprocess.run([str(harness), str(package), "verify", str(root)],
                                        capture_output=True, text=True).returncode, 3)
        self.assertEqual(subprocess.run([str(harness), str(package), "uninstall", str(root)],
                                        capture_output=True, text=True).returncode, 3)
        self.assertTrue(app.is_dir())
        victim.write_bytes(original)
        # Workspace must survive uninstall.
        workspace = root / "workspace"
        workspace.mkdir()
        (workspace / "CURRENT").write_text("deadbeef\n")
        done = subprocess.run([str(harness), str(package), "uninstall", str(root)],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertFalse(app.exists())
        self.assertTrue((workspace / "CURRENT").is_file())


class FooterSafetyTest(unittest.TestCase):
    def test_truncated_or_corrupt_container(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        payload = base / "payload"
        (payload / "app").mkdir(parents=True)
        (payload / "app" / "x.txt").write_text("x")
        (payload / "manifest.bce").write_text("BCEPKG1 1.0.0 1\n%s 1 app/x.txt\n" % ("0" * 64))
        package = base / "p.bin"
        result = subprocess.run([sys.executable, "-B", str(TOOLS / "make_setup.py"),
                                 "--payload", str(payload), "--out", str(package)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        raw = package.read_bytes()
        corrupt = base / "corrupt.bin"
        corrupt.write_bytes(raw[:-70] + b"\x00" + raw[-69:])
        harness = base / "harness"
        if shutil.which("gcc"):
            subprocess.run(["gcc", "-std=c11", "-O1", str(ROOT / "installer/src/bce_core.c"),
                            str(ROOT / "installer/src/bce_posix.c"),
                            str(ROOT / "installer/src/bce_harness.c"), "-o", str(harness)],
                           check=True)
            root = base / "root"
            root.mkdir()
            failed = subprocess.run([str(harness), str(corrupt), "install", str(root)],
                                    capture_output=True, text=True)
            self.assertEqual(failed.returncode, 3)
            self.assertIn("HOLD", failed.stderr + failed.stdout)
            self.assertFalse((root / "app-1.0.0").exists())


if __name__ == "__main__":
    unittest.main()
