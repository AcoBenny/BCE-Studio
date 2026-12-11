import json, tempfile, unittest, http.client, threading, re
from pathlib import Path
from imagination import Store, server, S, B, digest

def atom(p,e,v):return [p,e,v]
def change(old,new,requires=None):return {'old':old,'new':new,'requires':requires or []}
def branch(name,*steps):return {'name':name,'steps':list(steps)}
class Test(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.s=Store(Path(self.tmp.name),None);self.addCleanup(self.s.close)
  self.data={'source':'owned synthetic QA','facts':[['voltage','c','12'],['resistance','c','3'],['edge','a','b'],['edge','b','z']],'rules':['ohm-current','electrical-power','reach-direct','reach-recursive']}
  self.rid=self.s.commit(self.data,self.s.preview(self.data)['digest'])
 def run_scenarios(self,goal,branches):return self.s.imagine({'revision':self.rid,'goal':goal,'scenarios':branches})
 def test_arithmetic(self):
  before=self.s.open();raw=B.file_state(before[1]);history=self.s.history()
  r=self.run_scenarios(['power','c','?v'],[branch('double',change(atom('voltage','c','12'),atom('voltage','c','24'))),branch('two_steps',change(atom('voltage','c','12'),atom('voltage','c','6')),change(atom('resistance','c','3'),atom('resistance','c','2'),[atom('voltage','c','6')])),branch('missing',change(atom('resistance','c','3'),None)),branch('unchanged')])
  self.assertEqual(r['base']['matches'],[['power','c','48']]);self.assertEqual([x['result']['status'] for x in r['scenarios']],['OK','OK','UNKNOWN','OK'])
  self.assertEqual([x['result']['matches'] for x in r['scenarios']],[[['power','c','192']],[['power','c','18']],[],[['power','c','48']]])
  self.assertEqual([x['comparison']['delta'] for x in r['scenarios']],['144','-30',None,'0']);self.assertTrue(r['base_unchanged'])
  self.assertEqual(r['scenarios'][0]['result']['verified'],True);self.assertEqual(r['scenarios'][0]['result']['hypothetical'],True)
  self.assertEqual(r['scenarios'][0]['result']['proof'][0]['origin']['kind'] in ('original','hypothesis'),True)
  self.assertTrue(any(x['origin']['kind']=='hypothesis' and x['origin']['step']==1 for x in r['scenarios'][0]['result']['proof']))
  self.assertEqual(r['scenarios'][1]['transitions'][1]['requires'],[digest({'kind':'fact','atom':['voltage','c','6']})]);self.assertEqual(self.s.open()[0],self.rid);self.assertEqual(B.file_state(before[1]),raw);self.assertEqual(self.s.history(),history)
  self.assertEqual(self.run_scenarios(['power','c','?v'],[branch('double',change(atom('voltage','c','12'),atom('voltage','c','24')))])['scenarios'][0],r['scenarios'][0])
  print('ARITHMETIC',json.dumps(r,sort_keys=True),flush=True)
 def test_graph_and_negatives(self):
  r=self.run_scenarios(['reach','a','z'],[branch('remove',change(atom('edge','b','z'),None)),branch('reconnect',change(atom('edge','b','z'),atom('edge','b','q')),change(None,atom('edge','q','z'))),branch('guard_failure',change(None,atom('edge','a','q'),[atom('edge','none','x')])),branch('after_partial',change(None,atom('edge','a','q')),change(atom('edge','missing','z'),None))])
  self.assertEqual([x['result']['status'] for x in r['scenarios']],['UNKNOWN','OK','HOLD','HOLD']);self.assertEqual(r['scenarios'][3]['result']['proof'],[]);self.assertEqual(len(r['scenarios'][3]['transitions']),1)
  self.assertEqual(r['scenarios'][1]['result']['matches'],[['reach','a','z']]);self.assertTrue(r['base_unchanged'])
  q=self.run_scenarios(['reach','a','z'],[branch('four_steps',change(atom('edge','b','z'),atom('edge','b','q')),change(None,atom('edge','q','r')),change(None,atom('edge','r','s')),change(None,atom('edge','s','z'),[atom('edge','r','s')]))]);self.assertEqual(q['scenarios'][0]['result']['matches'],[['reach','a','z']]);self.assertEqual(len(q['scenarios'][0]['transitions']),4);self.assertEqual(q['scenarios'][0]['input']['name'],'four_steps');print('FOUR_STEPS',json.dumps({'status':q['scenarios'][0]['result']['status'],'steps':4,'base_unchanged':q['base_unchanged']}),flush=True)
  r=self.run_scenarios(['power','c','?v'],[branch('conflict',change(None,atom('voltage','c','6'))),branch('duplicate',change(None,atom('voltage','c','12'))),branch('revoked',change(atom('voltage','c','12'),atom('voltage','c','6')),change(atom('voltage','c','6'),atom('voltage','c','12')))])
  self.assertEqual([x['result']['status'] for x in r['scenarios']],['CONFLICT','HOLD','HOLD']);self.assertTrue(all(not x['result']['verified'] and not x['result']['matches'] for x in r['scenarios']));self.assertTrue(r['base_unchanged'])
  print('NEGATIVES',json.dumps(r,sort_keys=True),flush=True)
 def test_contract(self):
  goal=['power','c','?v'];good=branch('a');bad=[{'revision':'0'*64,'goal':goal,'scenarios':[good]}, {'revision':self.rid,'goal':goal,'scenarios':[good]*5}, {'revision':self.rid,'goal':goal,'scenarios':[good,good]}, {'revision':self.rid,'goal':goal,'scenarios':[branch('a',*[change(None,atom('edge','a','b'))]*5)]}, {'revision':self.rid,'goal':goal,'scenarios':[branch('a',change(None,atom('resistance','c','0')))]}, {'revision':self.rid,'goal':goal,'scenarios':[branch('a',change(atom('edge','a','b'),atom('voltage','c','8')))]}, {'revision':self.rid,'goal':goal,'scenarios':[branch('a',change(None,None))]}, {'revision':self.rid,'goal':['bad','c','?v'],'scenarios':[good]}, {'revision':self.rid,'goal':goal,'scenarios':[{'name':'a','steps':[],'command':'no'}]}]
  for x in bad:
   with self.assertRaises(ValueError):self.s.imagine(x)
  self.assertEqual(self.s.open()[0],self.rid)
 def test_capacity(self):
  # The 8 seed cells occupy slots; fill remaining space with explicit facts.
  for start in range(0,1016,32):
   d={'source':'owned synthetic QA inventory','facts':[['edge',f'n{i}','end'] for i in range(start,min(start+32,1016))]};self.rid=self.s.commit(d,self.s.preview(d)['digest'])
  self.assertEqual(self.s.state()['total'],1024)
  r=self.run_scenarios(['edge','n1015','end'],[branch('overflow',change(None,atom('edge','extra','end'))),branch('delete',change(atom('edge','n1015','end'),None)),branch('replace',change(atom('edge','n1015','end'),atom('edge','n1015','new')))])
  self.assertEqual([x['result']['status'] for x in r['scenarios']],['HOLD','UNKNOWN','HOLD']);self.assertEqual(r['scenarios'][0]['result']['reason'],'Scenario slot cap');self.assertEqual(r['scenarios'][2]['result']['reason'],'Scenario slot cap');self.assertEqual(self.s.state()['total'],1024);self.assertEqual(self.s.open()[0],self.rid);self.assertTrue(r['base_unchanged']);print('CAPACITY',json.dumps({'cells':1024,'statuses':[x['result']['status'] for x in r['scenarios']],'base_unchanged':r['base_unchanged']}),flush=True)
 def test_exact_oracle_and_tamper(self):
  from fractions import Fraction
  cases=[('3','2'),('0','7'),('-3','4'),('5/2','2/3'),('7','3'),('1/2','3/5'),('11','7'),('-2/3','5/8')]
  count=0
  for u,res in cases:
   steps=[change(atom('voltage','c','12'),atom('voltage','c',u)),change(atom('resistance','c','3'),atom('resistance','c',res))] if res!='3' else [change(atom('voltage','c','12'),atom('voltage','c',u))]
   r=self.run_scenarios(['power','c','?v'],[branch('oracle',*steps)]);row=r['scenarios'][0]['result'];self.assertTrue(row['verified'],row);self.assertEqual(row['matches'],[['power','c',str(Fraction(u)**2/Fraction(res))]]);count+=1
   # Reconstruct the hypothetical active facts from the exact declared effects.
   _,db,_=self.s.open();cells=B.read_cells(db,S.SC)
   for step in steps:
    del cells[digest(S.clean_fact(step['old']))];new=S.clean_fact(step['new']);cells[digest(new)]=new
   proof=[{k:v for k,v in x.items() if k!='origin'} for x in row['proof']];receipt={'goal':['power','c','?v'],'learned':None,'status':'OK','matches':row['matches'],'proof':proof};B.verify(receipt,receipt['goal'],cells);proof[0]['cell']='0'*64
   with self.assertRaises(ValueError):B.verify(receipt,receipt['goal'],cells)
  print('ORACLE',json.dumps({'exact':count,'tamper_rejected':count}),flush=True)
 def test_http(self):
  with server(self.s,0) as h:
   t=threading.Thread(target=h.serve_forever);t.start()
   try:
    host=f'127.0.0.1:{h.server_port}'
    def req(method,path,data=None,hdr=None):
     c=http.client.HTTPConnection(host,timeout=10)
     try:c.request(method,path,body=json.dumps(data).encode() if data is not None else None,headers=hdr or {});r=c.getresponse();return r.status,r.read()
     finally:c.close()
    code,html=req('GET','/imagination');self.assertEqual(code,200);self.assertIn(b'Imagination 0.4',html);token=re.search(rb'content="([A-Za-z0-9_-]{43})"',html)[1].decode();hdr={'Content-Type':'application/json','Origin':'http://'+host,'X-BCE-Session':token};self.assertEqual(req('GET','/imagination.js')[0],200);self.assertIn(b'/imagination',req('GET','/cognition')[1]);self.assertEqual(req('GET','/')[0],200)
    code,raw=req('GET','/imagination-state',hdr=hdr);self.assertEqual(code,200);self.assertEqual(json.loads(raw)['revision'],self.rid)
    body={'revision':self.rid,'goal':['power','c','?v'],'scenarios':[branch('baseline')]};self.assertEqual(req('POST','/imagine',body,{})[0],403);self.assertEqual(req('POST','/imagine',body,hdr|{'Origin':'https://foreign.example'})[0],403);self.assertEqual(req('POST','/imagine',body|{'revision':'0'*64},hdr)[0],400);code,raw=req('POST','/imagine',body,hdr);self.assertEqual(code,200);self.assertEqual(json.loads(raw)['scenarios'][0]['result']['matches'],[['power','c','48']]);self.assertIn(req('POST','/apply-scenario',body,hdr)[0],(403,404))
   finally:h.shutdown();t.join()
if __name__=='__main__':unittest.main(verbosity=2)
