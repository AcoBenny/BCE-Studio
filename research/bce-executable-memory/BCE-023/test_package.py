import json,tempfile,unittest,os,sys,subprocess,threading,http.client,re
from pathlib import Path
import package as P
from build_kit import stage_app
class Lifecycle(unittest.TestCase):
 def seed(self,p):
  p.mkdir();(p/'runtime').mkdir();(p/'app').mkdir()
  for n in ('runtime/python.exe','app/engine.exe','package.py','START.cmd'):(p/n).write_text(n)
  (p/P.MANIFEST).write_text(json.dumps({'version':P.VERSION,'files':P.inventory(p)}))
 def test_install_uninstall_reinstall(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td)/'home';p=Path(td)/'payload';self.seed(p);d=P.install(p,root);self.assertEqual(P.manifest(p),P.manifest(d));self.assertEqual(P.install(p,root),d)
   w=root/'workspace';w.mkdir();f=w/'CURRENT';f.write_bytes(b'fixture memory');self.assertTrue(P.uninstall(p,root));self.assertFalse(d.exists());self.assertEqual(f.read_bytes(),b'fixture memory');self.assertFalse(P.uninstall(p,root));P.install(p,root);self.assertEqual(f.read_bytes(),b'fixture memory')
 def test_tamper_source(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'payload';self.seed(p);(p/'app/engine.exe').write_text('tamper')
   with self.assertRaises(ValueError):P.install(p,Path(td)/'home')
 def test_modified_installed(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'payload';self.seed(p);root=Path(td)/'home';d=P.install(p,root);(d/'unknown.txt').write_text('keep')
   with self.assertRaises(ValueError):P.uninstall(p,root)
   self.assertTrue((d/'unknown.txt').exists())
 def test_busy(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'payload';self.seed(p);root=Path(td)/'home';P.install(p,root)
   with P.exclusive(root):
    with self.assertRaises(OSError):P.uninstall(p,root)
 def test_link(self):
  if os.name=='nt':self.skipTest('Windows symlink privilege varies')
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'payload';self.seed(p);(p/'link').symlink_to(p/'package.py')
   with self.assertRaises(ValueError):P.manifest(p)
 def test_stage_assets(self):
  with tempfile.TemporaryDirectory() as td:
   app=Path(td)/'app';pins=stage_app(app);self.assertEqual(len(pins),27)
   for name in pins:
    b=(app/name).read_bytes()
    if name.endswith('.js'):self.assertIn(b'Pure Black',b)
    elif name.endswith('.css'):self.assertIn(b'data-theme=black',b)
    else:self.assertEqual(b,(Path(__file__).resolve().parent.parent/name).read_bytes())
if __name__=='__main__':unittest.main(verbosity=2)
