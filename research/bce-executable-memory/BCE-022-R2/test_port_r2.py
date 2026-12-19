import json, tempfile, unittest, http.client, threading, re, subprocess, sys
from pathlib import Path
from plasticity_r2 import Store, server, S, B, digest

class Test(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)
  self.s=Store(self.path,None);self.addCleanup(lambda:self.s.close())
  d={'source':'owned QA electrical and graph records','facts':[['voltage','c','12'],['resistance','c','3'],['voltage','new','7'],['resistance','new','2'],['edge','a','b'],['edge','b','z']],'rules':['ohm-current','electrical-power','reach-direct','reach-recursive']}
  self.rid=self.s.commit(d,self.s.preview(d)['digest']);self.goal=['power','c','?v']
 def preview(self,goal=None):
  goal=goal or self.goal;rid=self.s.open()[0];cid=self.s.clues(rid,goal[0])['candidates'][0]['id'];return self.s.consolidate_preview(rid,cid,goal)
 def admit(self,goal=None):
  p=self.preview(goal);rid=self.s.consolidate(p['revision'],p['candidate'],p['goal'],p['digest'],True);return rid,p['candidate']
 def test_lifecycle(self):
  p=self.preview();raw=B.file_state(self.s.open()[1]);self.assertEqual(self.s.open()[0],self.rid)
  for confirm,approval in [(False,p['digest']),(True,'0'*64)]:
   with self.assertRaises(ValueError):self.s.consolidate(p['revision'],p['candidate'],p['goal'],approval,confirm)
  self.assertEqual(B.file_state(self.s.open()[1]),raw)
  r,cid=self.admit();self.assertEqual(self.s.state()['total'],11);self.assertEqual(self.s.state()['parent'],self.rid)
  with self.assertRaises(ValueError):self.s.consolidate(p['revision'],p['candidate'],p['goal'],p['digest'],True)
  self.s.close();self.s=Store(self.path,None);self.assertEqual(self.s.open()[0],r)
  # Release the single writer and demonstrate a fresh Python process can reopen.
  self.s.close()
  run=subprocess.run([sys.executable,'-B','-c',"from plasticity_r2 import Store; from pathlib import Path; import sys,json; s=Store(Path(sys.argv[1]),None); print(json.dumps(s.reuse(sys.argv[2],sys.argv[3],['power','new','?v']))); s.close()",str(self.path),r,cid],cwd=Path(__file__).parent,capture_output=True,text=True,timeout=20,check=True)
  self.s=Store(self.path,None);fresh=json.loads(run.stdout);self.assertTrue(fresh['verified']);self.assertEqual(fresh['matches'],[['power','new','49/2']]);print('FRESH_PROCESS',json.dumps({'verified':fresh['verified'],'matches':fresh['matches']}),flush=True)
  q=self.s.reuse(r,cid,['power','new','?v']);self.assertTrue(q['verified']);self.assertEqual(q['matches'],[['power','new','49/2']]);self.assertIn(cid,[x['cell'] for x in q['proof']]);self.assertEqual(q['stored_macro'],True)
  row=self.s.query(['power','new','?v']);self.assertEqual(row['matches'],q['matches']);print('RESTART',json.dumps({'macro':cid,'matches':q['matches'],'normal_query_macro_used':cid in [x['cell'] for x in row['proof']]}),flush=True)
  dep=p['macro']['deps'][1];pr=self.s.cascade_preview(r,dep);self.assertEqual(set(pr['removed']),{cid,dep})
  with self.assertRaises(ValueError):self.s.revoke(dep,r)
  with self.assertRaises(ValueError):self.s.cascade(r,dep,pr['digest'],False)
  with self.assertRaises(ValueError):self.s.cascade(r,dep,'0'*64,True)
  after=self.s.cascade(r,dep,pr['digest'],True);self.assertEqual(self.s.state()['total'],11);self.assertEqual(self.s.query(self.goal)['status'],'UNKNOWN');self.assertEqual(self.s.page([],['kind:macro'],after,0,32)['total'],0)
  with self.assertRaises(ValueError):self.s.reuse(after,cid,self.goal)
  rp=self.s.restore_preview(r);restored=self.s.restore(r,rp['digest']);self.assertEqual(self.s.state()['parent'],after);self.assertEqual(self.s.reuse(restored,cid,self.goal)['matches'],[['power','c','48']]);self.assertIn(after,[x['revision'] for x in self.s.history()]);print('CASCADE',json.dumps({'removed':len(pr['removed']),'restored':True}),flush=True)
 def test_export_import(self):
  r,cid=self.admit();r,graph=self.admit(['reach','a','z']);packet=self.s.export_bundle();self.assertEqual(self.s.export_data(),packet);self.assertEqual(len(packet['payload']['cells']),12)
  with tempfile.TemporaryDirectory() as d, Store(Path(d),None) as other:
   # Changed body, recomputed outer digest still fails exact dependency reconstruction.
   bad=json.loads(json.dumps(packet));m=next(x for x in bad['payload']['cells'] if x['id']==cid);m['body']['guards'][-1][1]='add';m['id']=digest(m['body']);bad['digest']=digest(bad['payload'])
   empty=other.open()[0]
   with self.assertRaises(ValueError):other.bundle_preview(bad)
   self.assertEqual(other.open()[0],empty)
   missing=json.loads(json.dumps(packet));dep=next(x for x in missing['payload']['cells'] if x['id']==cid)['body']['deps'][0];missing['payload']['cells']=[x for x in missing['payload']['cells'] if x['id']!=dep];missing['digest']=digest(missing['payload'])
   with self.assertRaises(ValueError):other.bundle_preview(missing)
   prev=other.bundle_preview(packet)
   with self.assertRaises(ValueError):other.bundle_import(packet,prev['digest'],False)
   with self.assertRaises(ValueError):other.bundle_import(packet,'0'*64,True)
   new=other.bundle_import(packet,prev['digest'],True);self.assertEqual(B.read_cells(other.open()[1],S.SC),B.read_cells(self.s.open()[1],S.SC));self.assertEqual(other.open()[2]['sources'],self.s.open()[2]['sources']);self.assertEqual(other.reuse(new,cid,self.goal)['matches'],[['power','c','48']]);self.assertEqual(other.reuse(new,graph,['reach','a','z'])['matches'],[['reach','a','z']]);self.assertEqual(other.state()['total'],12)
   with self.assertRaises(ValueError):other.bundle_import(packet,prev['digest'],True)
  print('EXPORT',json.dumps({'cells':12,'macros':2,'tamper_rejected':True,'missing_dep_rejected':True}),flush=True)
 def test_negative_and_isolation(self):
  r,cid=self.admit();before=self.s.open();raw=B.file_state(before[1]);scenario={'revision':r,'goal':self.goal,'scenarios':[{'name':'double','steps':[{'old':['voltage','c','12'],'new':['voltage','c','24'],'requires':[]}]}]};q=self.s.imagine(scenario);self.assertEqual(q['scenarios'][0]['result']['matches'],[['power','c','192']]);self.assertTrue(q['base_unchanged']);self.assertEqual(B.file_state(before[1]),raw);self.assertEqual(self.s.open()[0],r)
  with self.assertRaises(ValueError):self.s.bundle_preview(q)
  d={'source':'owned QA conflict','facts':[['voltage','c','6']]};r=self.s.commit(d,self.s.preview(d)['digest']);q=self.s.reuse(r,cid,self.goal);self.assertEqual(q['status'],'HOLD');self.assertFalse(q['verified']);self.assertEqual(q['matches'],[])
  with self.assertRaises(ValueError):self.preview()
  print('ISOLATION',json.dumps({'hypothesis':'192','base':'48','conflict':'HOLD'}),flush=True)
 def test_transfer_and_fact_revision(self):
  from fractions import Fraction
  r,cid=self.admit();cases=[('0','7'),('-3','4'),('5/2','2/3'),('7','3'),('1/2','3/5'),('11','7'),('-2/3','5/8'),('13','8'),('4','1'),('25','2'),('1/7','3/2'),('23','5')]
  d={'source':'owned QA new explicit facts after consolidation','facts':[a for i,(u,v) in enumerate(cases) for a in [['voltage',f'fresh{i}',u],['resistance',f'fresh{i}',v]]]};r=self.s.commit(d,self.s.preview(d)['digest'])
  for i,(u,v) in enumerate(cases):
   goal=['power',f'fresh{i}','?v'];gold=[['power',f'fresh{i}',str(Fraction(u)**2/Fraction(v))]];q=self.s.reuse(r,cid,goal);self.assertTrue(q['verified'],q);self.assertEqual(q['matches'],gold);self.assertEqual(self.s.query(goal)['matches'],gold)
  old=r;fact=digest({'kind':'fact','atom':['voltage','fresh0','0']});r=self.s.revoke(fact,r);self.assertEqual(self.s.query(['power','fresh0','?v'])['status'],'UNKNOWN');self.assertEqual(self.s.reuse(r,cid,['power','fresh0','?v'])['status'],'HOLD');self.assertTrue(self.s.reuse(r,cid,['power','fresh1','?v'])['verified'])
  with self.assertRaises(ValueError):self.s.reuse(old,cid,['power','fresh0','?v'])
  self.assertEqual(self.s.page([],['kind:macro'],r,0,32)['total'],1)
  print('TRANSFER',json.dumps({'new_entities':len(cases),'exact':len(cases),'removed_fact_invalidates_answer':True,'unrelated_entity_verified':True}),flush=True)
 def test_capacity(self):
  for i in range(0,1014,32):
   d={'source':'owned QA capacity','facts':[['edge',f'n{j}','end'] for j in range(i,min(i+32,1014))]};self.s.commit(d,self.s.preview(d)['digest'])
  rid=self.s.open()[0];self.assertEqual(self.s.state()['total'],1024)
  with self.assertRaisesRegex(ValueError,'capacity|budget'):self.preview()
  self.assertEqual(self.s.open()[0],rid)
  packet=self.s.export_bundle();self.assertEqual(len(packet['payload']['cells']),1024)
  with tempfile.TemporaryDirectory() as td, Store(Path(td),None) as other:
   bad=json.loads(json.dumps(packet));body={'kind':'fact','atom':['edge','extra','end']};bad['payload']['cells'].append({'id':digest(body),'body':body,'source':'owned QA extra'});bad['digest']=digest(bad['payload'])
   with self.assertRaisesRegex(ValueError,'capacity'):other.bundle_preview(bad)
   preview=other.bundle_preview(packet);new=other.bundle_import(packet,preview['digest'],True);self.assertEqual(other.state()['total'],1024);self.assertEqual(B.read_cells(other.open()[1],S.SC),B.read_cells(self.s.open()[1],S.SC))
  print('CAPACITY',json.dumps({'cells':1024,'macro_overflow_held':True,'export_import':1024,'over_limit_bundle_rejected':True}),flush=True)
 def test_http(self):
  with server(self.s,0) as h:
   t=threading.Thread(target=h.serve_forever);t.start()
   try:
    host=f'127.0.0.1:{h.server_port}'
    def req(method,path,data=None,hdr=None):
     c=http.client.HTTPConnection(host,timeout=20)
     try:c.request(method,path,body=json.dumps(data).encode() if data is not None else None,headers=hdr or {});r=c.getresponse();return r.status,r.read()
     finally:c.close()
    code,html=req('GET','/plasticity');self.assertEqual(code,200);self.assertIn(b'Plasticity 0.6 candidate',html);token=re.search(rb'content="([A-Za-z0-9_-]{43})"',html)[1].decode();hdr={'Content-Type':'application/json','Origin':'http://'+host,'X-BCE-Session':token};self.assertIn(b'/plasticity',req('GET','/imagination')[1]);self.assertEqual(req('GET','/plasticity.js')[0],200)
    cid=self.s.clues(self.rid,'power')['candidates'][0]['id'];body={'revision':self.rid,'candidate':cid,'goal':self.goal}
    self.assertEqual(req('POST','/consolidate-preview',body,{})[0],403);self.assertEqual(req('POST','/consolidate-preview',body,hdr|{'Origin':'https://foreign.example'})[0],403)
    code,raw=req('POST','/consolidate-preview',body,hdr);self.assertEqual(code,200);p=json.loads(raw);self.assertEqual(req('POST','/consolidate',body|{'digest':p['digest'],'confirm':False},hdr)[0],400);code,raw=req('POST','/consolidate',body|{'digest':p['digest'],'confirm':True},hdr);self.assertEqual(code,200);r=json.loads(raw)['revision'];self.assertEqual(req('POST','/reuse',body|{'revision':r},hdr)[0],200);self.assertEqual(req('GET','/plasticity-export')[0],403);self.assertEqual(req('GET','/plasticity-export',hdr=hdr)[0],200);self.assertEqual(json.loads(req('GET','/export',hdr=hdr)[1]),json.loads(req('GET','/plasticity-export',hdr=hdr)[1]))
   finally:h.shutdown();t.join()
if __name__=='__main__':unittest.main(verbosity=2)
