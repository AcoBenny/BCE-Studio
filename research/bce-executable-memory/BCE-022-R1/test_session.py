import json, sys, tempfile, unittest
from pathlib import Path
from session import run_session, settle, pack

FIXTURE=r'''import json,sys,time,os
assert sys.stdin.buffer.read(1)==b'G'
for line in sys.stdin.buffer:
 v=json.loads(line); mode=v.get('mode')
 if mode=='sleep':time.sleep(2)
 if mode=='exit':sys.exit(23)
 if mode=='overflow':print('x'*20000,flush=True);continue
 if mode=='partial':sys.stdout.write('{');sys.stdout.flush();sys.exit(0)
 if mode=='duplicate':print('{"status":"OK","status":"OK","value":{}}',flush=True);continue
 if mode=='hold':print('{"status":"HOLD","reason":"fixture"}',flush=True);continue
 if mode=='extra':print('{"status":"OK","value":{}}',flush=True)
 print(json.dumps({'status':'OK','value':{'n':v.get('n'),'pid':os.getpid()}}),flush=True)
'''

class SessionTests(unittest.TestCase):
 def call(self,rows,**kw):return run_session([sys.executable,'-I','-S','-c',FIXTURE],rows,**kw)
 def test_valid(self):
  r=self.call([{'n':i} for i in range(32)]);self.assertEqual(r['status'],'OK',r);self.assertEqual([x['n'] for x in r['values']],list(range(32)));self.assertEqual(len({x['pid'] for x in r['values']}),1)
 def test_no_partial_results(self):
  for mode in ('exit','partial','duplicate','hold','extra','overflow'):
   with self.subTest(mode=mode):
    r=self.call([{'n':1},{'mode':mode}],output=1024);self.assertEqual(r['status'],'HOLD',r);self.assertNotIn('values',r)
 def test_timeout(self):
  r=self.call([{'mode':'sleep'}],wall=.1);self.assertEqual(r['status'],'HOLD');self.assertNotIn('values',r)
 def test_caps(self):
  for rows in ([],[{}]*33,[{'x':'z'*65536}],[{'x':float('nan')}], [None]):
   with self.subTest(rows=len(rows)): self.assertEqual(self.call(rows)['status'],'HOLD')
 def test_settle(self):
  good={'job_active_processes':0,'job_user_cpu_s':.1,'job_total_processes':1,'job_terminated_processes':0}
  pending={**good,'job_active_processes':1}
  for first,second,signaled,expected in [(pending,good,True,good),(pending,pending,True,pending),(pending,good,False,pending),(pending,{'accounting_error':5},True,{'accounting_error':5}),({**pending,'job_user_cpu_s':5},good,True,{**pending,'job_user_cpu_s':5}),(good,pending,True,good)]:
   result,samples=settle(first,lambda:second,signaled,5,1,clock=lambda:0,sleep=lambda _:None);self.assertEqual(result,expected);self.assertLessEqual(len(samples),21)
 def test_pack(self):self.assertEqual(pack([{'n':1}]),b'G{"n":1}\n')

if __name__=='__main__':unittest.main(verbosity=2)
