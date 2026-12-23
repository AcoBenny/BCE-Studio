import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import zipfile
import types

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
import diagnostic as d
import telemetry as t
import install_numpy as n

class Automation(unittest.TestCase):
    def test_canonical_handoff_checks_preserve_negative_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            brain=Path(tmp)/"converted.bcebrain"
            brain.write_bytes(b"fixture")
            modes={v[0]:k for k,v in d.center.MODES.items() if v[0] in ("c17","hybrid")}
            def values(mode):
                return {"mode":modes[mode],"input":str(brain.resolve()),"digest":d.BRAIN_SHA,"create":False}
            c,h=values("c17"),values("hybrid")
            self.assertTrue(all(all(x.values()) for x in d.handoff_checks(brain,c,h).values()))
            for field,value,check in (("input",str(brain.with_name("other.bcebrain")),"path"),
                                      ("digest","0"*64,"digest"),("create",True,"create_refused"),
                                      ("mode",modes["hybrid"],"explicit_mode")):
                changed=dict(c,**{field:value})
                self.assertFalse(d.handoff_checks(brain,changed,h)["c17"][check])
            # An alias or link cannot substitute a different object.
            other=brain.with_name("other.bcebrain");other.write_bytes(b"fixture")
            with patch.object(Path,"resolve",return_value=other):
                with self.assertRaises(ValueError):d.handoff_checks(brain,c,h)

    def test_exact_pins_and_private_commands(self):
        lock=json.loads((HERE/"bootstrap-lock.json").read_text())
        for key in ("uv_sha256","numpy_sha256"):
            self.assertRegex(lock[key],r"^[a-f0-9]{64}$")
        source=(HERE/"bootstrap.ps1").read_text()
        for arg in ("--no-bin","--no-registry","install_numpy.py","--offline","native_output","[IO.Directory]::Move","[IO.FileShare]::None"):
            self.assertIn(arg,source)
        self.assertNotIn("Remove-Item -Recurse",source)

    def test_native_pipe_branch_and_reuse_contract(self):
        import ctypes
        launch=d.center.launch
        calls=[]
        def read_file(*args):
            calls.append(args[0])
            return 0
        with patch.object(launch.os,"name","nt"), patch.dict(sys.modules,{"msvcrt":types.SimpleNamespace(get_osfhandle=lambda fd:123)}), patch.object(ctypes,"WinDLL",return_value=types.SimpleNamespace(ReadFile=read_file),create=True), patch.object(launch.os,"read",side_effect=AssertionError("CRT read forbidden")):
            launch._wait_parent_pipe(types.SimpleNamespace(fileno=lambda:0))
        self.assertEqual(calls,[123])
        source=(HERE/"bootstrap.ps1").read_text()
        self.assertIn("Recovered parent runtime absent; no download attempted",source)
        self.assertIn("$parentLease.Dispose()",source)

    def test_exact_runtime_publication_and_recovery_contract(self):
        source=(HERE/"bootstrap.ps1").read_text()
        self.assertIn("Publish-ExactRuntime (Split-Path -Parent $python)",source)
        self.assertIn("Publish-ExactRuntime $source -PreserveSource",source)
        self.assertIn("[IO.File]::Copy($src,$dst,$false)",source)
        self.assertIn("[IO.Directory]::Move($publication,$runtime)",source)
        self.assertNotIn("Inventory $pydir",source)
        self.assertNotIn("[IO.Directory]::Move($stage,$runtime)",source)
        self.assertIn("Exact runtime copy verification failed",source)

    def test_pinned_wheel_extraction_and_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); wheel=root/"numpy.whl"; target=root/"site-packages"
            target.mkdir()
            entries={"numpy/__init__.py": "VALUE=1", "numpy.libs/a.dll": "fixture",
                "numpy-2.5.5.dist-info/WHEEL": "Tag: cp312-cp312-win_amd64\n",
                "numpy-2.5.5.dist-info/METADATA": "Name: numpy\nVersion: 2.5.5\n"}
            def make(extra=None):
                with zipfile.ZipFile(wheel,"w") as z:
                    for k,v in (entries | (extra or {})).items(): z.writestr(k,v)
                return hashlib.sha256(wheel.read_bytes()).hexdigest()
            digest=make()
            with self.assertRaises(ValueError): n.unpack(wheel,target,"2.5.5","0"*64)
            self.assertEqual(list(target.iterdir()),[])
            n.unpack(wheel,target,"2.5.5",digest)
            self.assertEqual((target/"numpy/__init__.py").read_text(),"VALUE=1")
            with self.assertRaises(FileExistsError): n.unpack(wheel,target,"2.5.5",digest)
            fresh=root/"fresh";fresh.mkdir()
            digest=make({"numpy/../../outside.py":"bad"})
            with self.assertRaises(ValueError): n.unpack(wheel,fresh,"2.5.5",digest)
            self.assertFalse((root/"outside.py").exists())
            self.assertEqual(list(fresh.iterdir()),[])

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
