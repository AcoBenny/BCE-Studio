"""Compile and run the portable C core known-answer tests on the build host."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent


@unittest.skipUnless(shutil.which("gcc"), "gcc is required to run the C core tests")
class CoreCTest(unittest.TestCase):
    def test_known_answers(self):
        with tempfile.TemporaryDirectory() as temp:
            binary = Path(temp) / "test_core"
            build = subprocess.run(
                ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                 str(ROOT / "installer/src/bce_core.c"),
                 str(ROOT / "installer/src/bce_posix.c"),
                 str(ROOT / "installer/tests/test_core.c"), "-o", str(binary)],
                capture_output=True, text=True)
            self.assertEqual(build.returncode, 0, build.stderr)
            run = subprocess.run([str(binary)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertIn("core tests passed", run.stdout)


if __name__ == "__main__":
    unittest.main()
