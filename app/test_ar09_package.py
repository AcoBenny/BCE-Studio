"""AR09 delta: exact installed source layout, digest refusal and diagnostic dispatch.
Windows executable execution remains AR09b. Linux test explicitly uses Reference.
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"research/mb2-neural/c25"))
import assembly
import install_core as core
import installer_cli as cli
import arena_installer_entry as wrapper

VERSION="1.0.0-ar09d4-experimental"

class AR09(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.payload=self.root/"payload";self.payload.mkdir()
        roles=assembly.attach_arena_application(self.payload,ROOT,converter=True,native=True,diagnostic=True)
        roles.update(assembly.attach_arena_installer(self.payload))
        self.raw=core.make_manifest(self.payload,VERSION,roles)
        self.roles=roles

    def test_exact_manifest_and_native_custody(self):
        self.assertEqual(self.raw,(ROOT/"app/ar09-source-manifest.json").read_bytes())
        self.assertEqual(len(self.roles),82)
        self.assertEqual(core.file_hash(self.payload/"app/native/engine.exe")[1],
                         "af0bb3dceecf854b8abff99b116b60426599608e66f52e4cddb3b8db0bc7cca4")
        self.assertNotIn("app/arena_fcr.py",self.roles)
        self.assertNotIn("app/fcr-pins.json",self.roles)
        self.assertTrue(all(not p.endswith((".gguf",".bcebrain",".sqlite")) for p in self.roles))
        p=self.payload/"app/native/engine.exe"
        with p.open("r+b") as h:
            h.seek(-1,2);b=h.read(1);h.seek(-1,2);h.write(bytes([b[0]^1]))
        with self.assertRaises(ValueError):assembly.check_native_payload(self.payload)

    def test_missing_native_is_refused_without_reference_fallback(self):
        source=ROOT/"app/native/engine.exe"
        # Verify missing dependency in disposable payload, never source.
        (self.payload/"app/native/engine.exe").unlink()
        with self.assertRaises((OSError,ValueError)):assembly.check_native_payload(self.payload)
        self.assertTrue(source.is_file())

    def test_wrapper_native_and_diagnostic_dispatch(self):
        local=self.root/"local";local.mkdir()
        (local/"BCE-Studio-Arena-Workspace").mkdir()
        report=self.root/"report.zip"
        with patch.object(wrapper,"native"),patch.object(wrapper,"known_folder",return_value=local),patch.object(wrapper.cli,"main",return_value=0) as call:
            for action in ("center","diagnose"):
                args=[action,"--version",VERSION,"--digest","1"*64]
                if action=="diagnose":args+=["--report",str(report)]
                self.assertEqual(wrapper.main(args),0)
                actual=call.call_args.args[0]
                self.assertEqual(actual[actual.index("--engine")+1],"native")
                self.assertEqual(actual[0],action)
                if action=="diagnose":self.assertEqual(actual[actual.index("--report")+1],str(report))

    def test_installed_shape_real_diagnostic_reference_on_linux(self):
        if sys.platform=="win32":self.skipTest("AR09b runs exact private Windows Native diagnostic separately")
        program="""import sys,pathlib,tempfile
sys.path.insert(0,sys.argv[1])
import diagnostic as d
assert d.INSTALLED and all(v[0]!='fcr015' for v in d.center.MODES.values())
with tempfile.TemporaryDirectory() as t:
 x=d.Diagnostic();x.e2e(pathlib.Path(t),product=True,primary='reference')
 assert len(x.checks)==34 and all(c['status']=='PASS' for c in x.checks)
"""
        result=subprocess.run([sys.executable,"-I","-B","-c",program,str(self.payload/"app/alpha")],
                              capture_output=True,text=True,timeout=90)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

if __name__=="__main__":unittest.main(verbosity=2)
