import hashlib,io,tarfile,tempfile,unittest,sys
from pathlib import Path
import release_gate as R
import packaged_qa as Q
from test_rust_notices import RustNotices
class Gate(unittest.TestCase):
 def test_licenses(self):
  for s in ('MIT','MIT/Apache-2.0','(MIT OR Apache-2.0) AND Unicode-3.0','BSD-3-Clause'):
   R.policy(s)
  for s in ('','GPL-3.0-only','MIT OR GPL-3.0-only','MIT WITH unknown','MIT AND','(MIT','MIT++','MIT|Apache-2.0','MIT Apache-2.0'):
   with self.subTest(s=s),self.assertRaises(ValueError):R.policy(s)
 def fixture(self,root,license='MIT',notice=True):
  p=root/'index';p.mkdir();f=p/'fixture-1.0.0.crate';prefix='fixture-1.0.0/'
  with tarfile.open(f,'w:gz') as t:
   rows={'Cargo.toml':f'[package]\nname="fixture"\nversion="1.0.0"\nlicense="{license}"\n'.encode()}
   if notice:rows['LICENSE']=b'fixture text, not actual license'
   for name,b in rows.items():
    m=tarfile.TarInfo(prefix+name);m.size=len(b);t.addfile(m,io.BytesIO(b))
  return {'name':'fixture','version':'1.0.0','checksum':R.sha(f.read_bytes())},f
 def test_exact_crate(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);e,f=self.fixture(root);r,notices=R.crate(e,root);self.assertEqual(r['declared_license'],'MIT');self.assertEqual(notices,[('LICENSE',b'fixture text, not actual license')]);self.assertEqual(r['notices'][0]['sha256'],R.sha(notices[0][1]));f.write_bytes(f.read_bytes()+b'x')
   with self.assertRaisesRegex(ValueError,'checksum'):R.crate(e,root)
 def test_missing_notice(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);e,_=self.fixture(root,notice=False)
   with self.assertRaisesRegex(ValueError,'Missing license texts'):R.crate(e,root)
 def test_unreviewed(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);e,_=self.fixture(root,license='GPL-3.0-only')
   with self.assertRaisesRegex(ValueError,'Unreviewed'):R.crate(e,root)
 def test_python_wrong_input(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'python.zip';p.write_bytes(b'wrong')
   with self.assertRaisesRegex(ValueError,'SHA-256'):R.python_input(p)
 def test_derivation(self):
  life,checks,recovery=Q.prepare(Path('/delivery/app'));self.assertNotIn('from prepare_r2 import build',life+checks);self.assertIn('/delivery/app',checks.replace('\\\\','/'));self.assertIn('crash atomicity',checks);compile(life,'life','exec');compile(checks,'checks','exec');compile(recovery,'recovery','exec')
if __name__=='__main__':unittest.main(verbosity=2)
