import tempfile,unittest
from pathlib import Path
import portability_entry as P
class Derive(unittest.TestCase):
    def test_launch_commands(self):
        ns={};exec(P.CMD,ns)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'launch.cmd'
            for action,payload in [('install',True),('uninstall',True),('launch',False)]:
                ns['cmd'](p,action,payload);b=p.read_bytes();prefix=b'%~dp0payload\\' if payload else b'%~dp0'
                self.assertIn(b'cd /d "'+prefix+b'" || exit /b 1\r\n',b)
                self.assertIn(b'set "PATH=%SystemRoot%\\System32;%SystemRoot%"',b)
                self.assertIn(b'"'+prefix+b'runtime\\python.exe" -B -I -S "'+prefix+b'package.py" '+action.encode(),b)
    def test_builder_preserves_unchanged(self):
        s='before\ndef cmd(path,action,payload):\n    pass\n\ndef build(a):\n    pass\n';r=P.derive_builder(s)
        self.assertEqual(r,'before\n'+P.CMD+'\ndef build(a):\n    pass\n')
    def test_qualifier(self):
        s="p=subprocess.run(args,capture_output=True,text=True,timeout=180)\nrun(exe,[here/'smoke.py','--app',app,'--native'])\n"
        r=P.derive_qualifier(s);compile(r,'derived','exec');self.assertIn('cwd=exe.parent.parent',r);self.assertIn('runtime_probe.py',r)
        with self.assertRaises(ValueError):P.derive_qualifier(s.replace('timeout=180','timeout=3'))
if __name__=='__main__':unittest.main(verbosity=2)
