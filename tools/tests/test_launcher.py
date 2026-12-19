"""Launcher tests against the assembled development payload (POSIX host)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
TOOLS = ROOT / "tools"


class LauncherTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.base = Path(cls.temp.name)
        runtime = cls.base / "runtime"
        runtime.mkdir()
        (runtime / "python.exe").write_bytes(b"MZ-development")
        cls.payload = cls.base / "payload"
        result = subprocess.run(
            [sys.executable, "-B", str(TOOLS / "build_payload.py"), "--out", str(cls.payload),
             "--runtime-dir", str(runtime), "--allow-native-mismatch"],
            capture_output=True, text=True, timeout=300)
        if result.returncode != 0:
            raise AssertionError(result.stderr)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def run_launcher(self, *extra):
        workspace = Path(tempfile.mkdtemp(dir=self.base))
        return subprocess.run(
            [sys.executable, "-B", str(self.payload / "app" / "launch.py"),
             "--data", str(workspace), "--no-browser", "--engine", "reference", *extra],
            capture_output=True, text=True, timeout=300)

    def test_selftest_reports_verified_answer(self):
        result = self.run_launcher("--selftest")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("BCE READY http://127.0.0.1:", result.stdout)
        report = json.loads(result.stdout.split("BCE SELFTEST ", 1)[1].splitlines()[0])
        self.assertEqual(report["answer"], "48")
        self.assertEqual(report["engine"], "Python reference")
        self.assertEqual(report["pages"], ["/", "/evolution", "/cognition", "/imagination", "/plasticity"])
        self.assertGreaterEqual(report["cells"], 4)

    def test_unknown_engine_mode_is_rejected(self):
        result = self.run_launcher("--engine", "bogus")
        self.assertNotEqual(result.returncode, 0)

    def test_native_engine_absence_is_reported_not_silent(self):
        result = subprocess.run(
            [sys.executable, "-B", str(self.payload / "app" / "launch.py"),
             "--data", str(Path(tempfile.mkdtemp(dir=self.base))), "--no-browser",
             "--engine", "native"],
            capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 2)
        self.assertIn("BCE HOLD", result.stderr)


if __name__ == "__main__":
    unittest.main()
