import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"BCE-022-R2"))
"""Local transport and adapter tests, not Rust or native Windows evidence."""
import json,sys,tempfile,unittest,sqlite3
from pathlib import Path
from unittest.mock import patch
from contextlib import closing
from prepare_r2 import build
build()
from session_r2 import run_session
from adapter_r2 import NativeRuntime,S,Hold,choose_limit
FIXTURE=r'''import sys,json,time
assert sys.stdin.buffer.read(1)==b'G'
for line in sys.stdin.buffer:
 v=json.loads(line);print('BCE_R2_PHASE handle_begin',file=sys.stderr,flush=True)
 if v.get('mode')=='sleep':time.sleep(4)
 if v.get('mode')=='overflow':print('x'*70000,file=sys.stderr,flush=True)
 if v.get('mode')=='reject':print(json.dumps({'status':'HOLD','reason':'PRIVATE_PAYLOAD_TEST'}),flush=True);continue
 if v.get('mode')=='secret':print('PRIVATE_PAYLOAD_TEST',file=sys.stderr,flush=True)
 if v.get('mode')=='partial':sys.stdout.write('{');sys.stdout.flush();sys.exit(0)
 if v.get('mode')=='exit':sys.exit(23)
 print('BCE_R2_PHASE handle_end',file=sys.stderr,flush=True)
 print(json.dumps({'status':'OK','value':{'n':v.get('n')}}),flush=True)
'''
class Transport(unittest.TestCase):
 def call(self,rows,**kw):return run_session([sys.executable,'-I','-S','-c',FIXTURE],rows,**kw)
 def test_valid(self):
  r=self.call([{'n':i} for i in range(32)]);self.assertEqual(r['status'],'OK',r);self.assertEqual([x['n'] for x in r['values']],list(range(32)));self.assertEqual(r['io']['stdout_frames'],32);self.assertEqual(len(r['diagnostic']),64);self.assertTrue(all(x['arrival_ms']>=0 for x in r['diagnostic']))
 def test_timeout(self):
  r=self.call([{'mode':'sleep'}],wall=1.5);self.assertEqual(r['status'],'HOLD');self.assertEqual(r['reason'],'wall timeout');self.assertNotIn('values',r);self.assertEqual([x['phase'] for x in r['diagnostic']],['handle_begin'])
 def test_stderr_cap(self):
  r=self.call([{'mode':'overflow'}]);self.assertEqual(r['status'],'HOLD');self.assertNotIn('values',r);self.assertGreater(r['diagnostic_bytes'],65536)
 def test_no_private_payload(self):
  r=self.call([{'mode':'secret'}]);self.assertEqual(r['status'],'OK');self.assertNotIn('PRIVATE_PAYLOAD_TEST',json.dumps(r))
 def test_explicit_rejection(self):
  r=self.call([{'mode':'reject'}]);self.assertEqual(r['reason'],'native rejection');self.assertEqual(r['returncode'],0);self.assertNotIn('PRIVATE_PAYLOAD_TEST',json.dumps(r));self.assertNotIn('values',r)
 def test_partial_and_exit(self):
  for mode in ('partial','exit'):
   r=self.call([{'n':0},{'mode':mode}]);self.assertEqual(r['status'],'HOLD');self.assertNotIn('values',r)
class Adapter(unittest.TestCase):
 def items(self,n):return [(b,S.digest(b)) for b in [S.clean_fact(['edge',f'n{i}','end']) for i in range(n)]]
 def response(self,argv,reqs,**kw):
  return {'status':'OK','elapsed_ms':1,'values':[{'ids':[S.digest(b) for b in r['bodies']],'inserted':len(r['bodies'])} for r in reqs]}
 def test_group_and_logical_cap(self):
  with tempfile.TemporaryDirectory() as td:
   r=NativeRuntime('fixture',Path(td)/'stage.db',S.SC)
   with patch('adapter_r2.run_session',side_effect=self.response) as m:
    r.add_many(self.items(65));self.assertEqual([len(x.args[1][0]['bodies']) for x in m.call_args_list],[32,32,1]);self.assertEqual(r.calls,65);self.assertEqual(r.sessions,3)
    r.calls=1099
    with self.assertRaises(Hold):r.add_many(self.items(2))
    self.assertEqual(m.call_count,3)
 def test_size_and_elapsed(self):
  self.assertEqual([choose_limit(n) for n in (0,255,256,767,768,1024)],[32,32,16,16,8,8]);self.assertEqual(choose_limit(0,2500,32),16);self.assertEqual(choose_limit(800,5000,8),4)
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'stage.db'
   with closing(sqlite3.connect(p)) as c:
    with c:c.execute('create table cell(n)');c.executemany('insert into cell values(?)',[(i,) for i in range(768)])
   r=NativeRuntime('fixture',p,S.SC)
   with patch('adapter_r2.run_session',side_effect=self.response) as m:
    r.add_many(self.items(17));self.assertEqual([len(x.args[1][0]['bodies']) for x in m.call_args_list],[8,8,1])
 def test_no_replay(self):
  with tempfile.TemporaryDirectory() as td:
   r=NativeRuntime('fixture',Path(td)/'stage.db',S.SC)
   with patch('adapter_r2.run_session',return_value={'status':'HOLD','reason':'wall timeout'}) as m:
    with self.assertRaises(Hold):r.add_many(self.items(65))
    self.assertEqual(m.call_count,1)
 def test_bad_receipt(self):
  with tempfile.TemporaryDirectory() as td:
   r=NativeRuntime('fixture',Path(td)/'stage.db',S.SC)
   with patch('adapter_r2.run_session',return_value={'status':'OK','values':[{'ids':['wrong'],'inserted':1}]}) as m:
    with self.assertRaises(Hold):r.add_many(self.items(1))
    self.assertEqual(m.call_count,1)
 def test_macro_gate(self):
  with tempfile.TemporaryDirectory() as td:
   r=NativeRuntime('fixture',Path(td)/'stage.db',S.SC);m={'kind':'macro'}
   with patch('adapter_r2.run_session') as f:
    with self.assertRaises(Hold):r.add_many(self.items(1)+[(m,S.digest(m))])
    self.assertFalse(f.called)
if __name__=='__main__':unittest.main(verbosity=2)
