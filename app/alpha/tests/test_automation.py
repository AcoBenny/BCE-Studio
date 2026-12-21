import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import zipfile

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
import diagnostic as d
import telemetry as t

class Automation(unittest.TestCase):
    def test_exact_pins_and_private_commands(self):
        lock=json.loads((HERE/"bootstrap-lock.json").read_text())
        for key in ("uv_sha256","numpy_sha256"):
            self.assertRegex(lock[key],r"^[a-f0-9]{64}$")
        source=(HERE/"bootstrap.ps1").read_text()
        for arg in ("--no-bin","--no-registry","--no-index","--offline","--no-deps","[IO.Directory]::Move","[IO.FileShare]::None"):
            self.assertIn(arg,source)
        self.assertNotIn("Remove-Item -Recurse",source)

    def test_sampler_measured_or_explicitly_unavailable(self):
        s=t.Sampler(os.getpid(),interval=.05,max_samples=3).start()
        time.sleep(.18);r=s.stop()
        self.assertLessEqual(r["samples"],3)
        self.assertIn("rss_bytes",r["columns"])
        if sys.platform in ("linux","win32"):
            self.assertGreater(r["columns"]["rss_bytes"]["max"],0)
        self.assertEqual(r["physical_ssd_io"],"UNAVAILABLE")
        self.assertIn("UNAVAILABLE",r["ttft"])

    def test_failure_report_readback_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"report.zip"
            with patch.object(d.Diagnostic,"e2e",side_effect=RuntimeError("user secret path")):
                self.assertEqual(d.run(p,skip_regression=True),2)
            with zipfile.ZipFile(p) as z:
                r=json.loads(z.read("report.json"))
                self.assertEqual(r["status"],"FAIL")
                self.assertNotIn("user secret path",str(r))
            before=p.read_bytes()
            with patch.object(d.Diagnostic,"e2e",side_effect=RuntimeError("fixture")):
                with self.assertRaises(FileExistsError):d.run(p,skip_regression=True)
            self.assertEqual(p.read_bytes(),before)

if __name__=="__main__":unittest.main()
