"""Actual SQLite subprocess crash fixtures; no Rust result claimed."""
import json,os,sqlite3,subprocess,sys,tempfile,unittest
from contextlib import closing
from pathlib import Path
from recovery_fixture import recover_copy,sidecars
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'BCE-022-R2'))
from prepare_r2 import build
build()
from session_r2 import run_session
from adapter_r2 import B
CHILD='''import os,sqlite3,sys
c=sqlite3.connect(sys.argv[1]);c.execute('PRAGMA journal_mode=DELETE');c.execute('PRAGMA synchronous=FULL');c.execute('BEGIN IMMEDIATE');c.executemany('INSERT INTO cell VALUES(?)',[(i,) for i in range(8,12)])
if sys.argv[2]=='postcommit':c.commit();os._exit(23)
os._exit(17)
'''
class Recovery(unittest.TestCase):
 def seed(self,p):
  with closing(sqlite3.connect(p)) as c:
   with c:c.execute('CREATE TABLE cell(n INTEGER PRIMARY KEY)');c.executemany('INSERT INTO cell VALUES(?)',[(i,) for i in range(8)])
 def rows(self,p):
  with closing(sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)) as c:return c.execute('SELECT n FROM cell ORDER BY n').fetchall()
 def call(self,root,phase):return run_session([sys.executable,'-I','-S',HERE/'recovery_fixture.py',root,phase],[{'op':'recover_fixture'}])
 def test_crash_phases(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);base=root/'base.db';self.seed(base);raw=B.file_state(base)
   for phase,code,count in [('precommit',17,8),('postcommit',23,12)]:
    p=root/(phase+'.db');p.write_bytes(raw);r=subprocess.run([sys.executable,'-I','-S','-c',CHILD,str(p),phase],timeout=10);self.assertEqual(r.returncode,code)
    if sidecars(p):
     with self.assertRaises(Exception):B.file_state(p)
    receipt=self.call(root,phase);self.assertEqual(receipt['status'],'OK',receipt);print('LOCAL_R21 '+json.dumps({'phase':phase,'receipt':receipt},sort_keys=True),flush=True)
    target=root/(phase+'-recovered.db');B.file_state(target);self.assertEqual(self.rows(target),[(i,) for i in range(count)]);self.assertEqual(B.file_state(base),raw)
 def test_locked(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p=root/'precommit.db';self.seed(p)
   with closing(sqlite3.connect(p)) as c:
    c.execute('BEGIN EXCLUSIVE');r=self.call(root,'precommit');self.assertEqual(r['status'],'HOLD');self.assertNotIn('values',r)
 def test_unexpected_sidecar(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p=root/'precommit.db';self.seed(p);Path(str(p)+'-wal').write_bytes(b'fixture');r=self.call(root,'precommit');self.assertEqual(r['status'],'HOLD');self.assertFalse((root/'precommit-recovered.db').exists())
 def test_existing_destination(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);self.seed(root/'postcommit.db');q=root/'postcommit-recovered.db';q.write_bytes(b'protected');r=self.call(root,'postcommit');self.assertEqual(r['status'],'HOLD');self.assertEqual(q.read_bytes(),b'protected')
 def test_gate_and_phase(self):
  with tempfile.TemporaryDirectory() as td:
   self.assertEqual(self.call(td,'other')['status'],'HOLD')
if __name__=='__main__':unittest.main(verbosity=2)
