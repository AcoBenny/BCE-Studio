import http.client,json,random,re,tempfile,threading,unittest
from fractions import Fraction
from pathlib import Path
from cognition import Store,server,S,B,address,tags,MAX_REFERENCE,digest

class Test(unittest.TestCase):
 def test_capacity(self):
  rng=random.Random(19019)
  with tempfile.TemporaryDirectory() as td:
   with Store(Path(td),None) as s:
    self.assertEqual(s.page([],[],None,0,32)['total'],0)
    old=s.state()['revision'];marks={}
    for i in range(32):
     d={'source':'owned QA inventory','facts':[['edge',f'n{i*32+j}',f'm{j%7}'] for j in range(32)]}
     p=s.preview(d);rid=s.commit(d,p['digest'])
     if (i+1)*32 in (256,288,512,544,1024):marks[(i+1)*32]=(p['capacity_after'],s.state()['capacity'])
    self.assertEqual(marks,{256:(256,256),288:(512,512),512:(512,512),544:(1024,1024),1024:(1024,1024)})
    state=s.state();self.assertEqual(state['total'],MAX_REFERENCE);self.assertEqual(len({c['slot'] for c in state['cells']}),1024)
    self.assertEqual(sum(x>0 for x in state['roots']),4)
    with self.assertRaises(ValueError):s.preview({'source':'owned QA','facts':[['edge','over','cap']]})
    self.assertEqual(s.state()['revision'],rid)
    seen=[];after=0;pages=0
    while True:
     p=s.page([],[],rid,after,31);seen.extend(x['id'] for x in p['cells']);pages+=1
     if p['next'] is None:break
     after=p['next']
    self.assertEqual(seen,[c['id'] for c in state['cells']]);self.assertEqual(pages,34)
    for _ in range(128):
     c=rng.choice(state['cells']);path=list(address(c['slot'])[:rng.randrange(6)]);clue=rng.choice([[],['out:edge'],['out:power'],['value:m0'],['kind:fact','value:m4']]);p=s.page(path,clue,rid,0,64)
     gold=[c['id'] for c in state['cells'] if c['active'] and list(address(c['slot'])[:len(path)])==path and set(clue)<=tags(c['body'])]
     self.assertEqual(p['total'],len(gold));self.assertEqual([x['id'] for x in p['cells']],gold[:64])
    for params in [([],[],old,0,32),([],[],None,1,32),([],[],rid,0,65),([64],[],rid,0,32)]:
     with self.assertRaises(ValueError):s.page(*params)
    self.assertEqual(sum(len(x['facts']) for x in s.export_data()['packages']),1024)
    self.assertTrue(s.query(['edge','n1023','m3'])['verified'])
    rev=s.revoke(seen[0],rid);self.assertEqual(s.page([],[],rev,0,64)['total'],1023)
    with self.assertRaises(ValueError):s.page([],[],rid,0,32)
    with self.assertRaises(ValueError):s.preview({'source':'owned QA','facts':[['edge','over','cap']]})
   with Store(Path(td),None) as s:self.assertEqual(s.state()['revision'],rev);self.assertEqual(s.page([],[],rev,0,32)['total'],1023)
  print('CAPACITY',json.dumps({'cells':1024,'roots':4,'page_count':pages,'differential':128,'growth':marks}),flush=True)
 def test_composition(self):
  with tempfile.TemporaryDirectory() as td, Store(Path(td),None) as s:
   data={'source':'owned explicit rules','facts':[],'rules':['ohm-current','electrical-power','reach-direct','reach-recursive']};initial=s.commit(data,s.preview(data)['digest'])
   power=s.clues(initial,'power')['candidates'][0];reach=s.clues(initial,'reach')['candidates'][0]
   cases=[(str(u),str(r)) for u,r in [(12,3),(100,7),(0,5),(-3,4),(25,2),(11,3),(7,8),(18,9)]]+[('1/2','3/5'),('-7/3','2/7'),('3/8','1/4'),('5','3/2')]
   facts=[]
   for i,(u,r) in enumerate(cases):facts.extend([['voltage',f'c{i}',u],['resistance',f'c{i}',r],['edge',f'a{i}',f'b{i}'],['edge',f'b{i}',f'z{i}']])
   facts.extend([['voltage','missing','12'],['edge','direct','end']])
   for i in range(0,len(facts),32):
    d={'source':'owned explicit records','facts':facts[i:i+32]};rid=s.commit(d,s.preview(d)['digest'])
   self.assertEqual(s.clues(rid,'power')['candidates'][0]['id'],power['id']);self.assertEqual(s.clues(rid,'reach')['candidates'][0]['id'],reach['id'])
   rows=[]
   for i,(u,r) in enumerate(cases):
    for candidate,goal,gold in [(power,['power',f'c{i}','?v'],[['power',f'c{i}',str(Fraction(u)**2/Fraction(r))]]),(reach,['reach',f'a{i}',f'z{i}'],[['reach',f'a{i}',f'z{i}']])]:
     result=s.execute(rid,candidate['id'],goal);self.assertTrue(result['verified'],result);self.assertEqual(result['matches'],gold);self.assertEqual(result['dependencies'],candidate['macro']['deps']);self.assertIn(candidate['id'],[x['cell'] for x in result['proof']]);self.assertEqual(set(result['fact_sources']),{x['cell'] for x in result['proof'] if x['cell']!=candidate['id']});rows.append(result)
   negative=[]
   for candidate,goal in [(power,['power','missing','?v']),(reach,['reach','direct','end']),(reach,['reach','a0','?v'])]:
    result=s.execute(rid,candidate['id'],goal);self.assertEqual(result['status'],'HOLD');self.assertFalse(result['verified']);self.assertEqual(result['matches'],[]);negative.append(result['reason'])
   with self.assertRaises(ValueError):s.execute(initial,power['id'],['power','c0','?v'])
   with self.assertRaises(ValueError):s.execute(rid,'0'*64,['power','c0','?v'])
   with self.assertRaises(ValueError):s.clues(rid,'unsupported')
   self.assertEqual(s.state()['revision'],rid);self.assertFalse(any(c['body']['kind']=='macro' for c in s.state()['cells']))
   # Corrupt an actual proof; the unchanged verifier must reject it.
   _,db,_=s.open();cells=B.read_cells(db,S.SC);r=rows[0];goal=['power','c0','?v'];proof=json.loads(json.dumps(r['proof']));proof[0]['atom'][-1]='999'
   with self.assertRaises(ValueError):B.verify({'status':'OK','goal':goal,'learned':None,'matches':r['matches'],'proof':proof},goal,{**cells,r['candidate']:r['macro']})
   d={'source':'owned contradiction fixture','facts':[['voltage','conflict','12'],['voltage','conflict','6'],['resistance','conflict','3']]};rid=s.commit(d,s.preview(d)['digest'])
   for entity in ('conflict','c0'):
    result=s.execute(rid,power['id'],['power',entity,'?v']);self.assertEqual(result['status'],'HOLD');self.assertEqual(result['baseline_status'],'CONFLICT');self.assertFalse(result['verified']);negative.append(result['reason'])
   after=s.revoke(power['macro']['deps'][1],rid);self.assertEqual(s.clues(after,'power')['candidates'],[])
   with self.assertRaises(ValueError):s.execute(after,power['id'],goal)
   print('COMPOSITION',json.dumps({'positive':len(rows),'negative':negative,'tamper_rejected':True,'revoked_rejected':True,'candidate_ids':[power['id'],reach['id']],'rows':rows}),flush=True)
 def test_http(self):
  with tempfile.TemporaryDirectory() as td, Store(Path(td),None) as s, server(s,0) as h:
   t=threading.Thread(target=h.serve_forever);t.start()
   try:
    host=f'127.0.0.1:{h.server_port}'
    def req(method,path,data=None,hdr=None):
     c=http.client.HTTPConnection(host,timeout=10)
     try:c.request(method,path,body=json.dumps(data).encode() if data is not None else None,headers=hdr or {});r=c.getresponse();return r.status,r.read()
     finally:c.close()
    status,html=req('GET','/cognition');self.assertEqual(status,200);self.assertIn(b'Cognition 0.3',html);token=re.search(rb'content="([A-Za-z0-9_-]{43})"',html)[1].decode();hdr={'Content-Type':'application/json','Origin':'http://'+host,'X-BCE-Session':token}
    self.assertEqual(req('GET','/cognition.js')[0],200);self.assertEqual(req('GET','/evolution')[0],200);self.assertEqual(req('GET','/')[0],200)
    body={'path':[],'tags':[],'revision':None,'after':0,'limit':32};status,raw=req('POST','/page',body,hdr);self.assertEqual(status,200);rid=json.loads(raw)['revision']
    self.assertEqual(req('POST','/page',body,{})[0],403);self.assertEqual(req('POST','/page',body,hdr|{'Origin':'https://foreign.example'})[0],403)
    self.assertEqual(req('POST','/page',body|{'limit':65},hdr)[0],400);self.assertEqual(req('POST','/clues',{'revision':rid,'predicate':'power'},hdr)[0],200);self.assertEqual(req('POST','/execute',{'revision':rid,'candidate':'0'*64,'goal':['power','x','?v']},hdr)[0],400)
    d={'source':'owned QA','facts':[['voltage','x','12'],['resistance','x','3']],'rules':['ohm-current','electrical-power']};st,r=req('POST','/preview',d,{'Content-Type':'application/json','Origin':'http://'+host});self.assertEqual(st,403) # distinct Studio token
    rid=s.commit(d,s.preview(d)['digest']);st,r=req('POST','/clues',{'revision':rid,'predicate':'power'},hdr);self.assertEqual(st,200);cid=json.loads(r)['candidates'][0]['id'];st,r=req('POST','/execute',{'revision':rid,'candidate':cid,'goal':['power','x','?v']},hdr);self.assertEqual(st,200);self.assertTrue(json.loads(r)['verified'])
   finally:h.shutdown();t.join()
if __name__=='__main__':unittest.main(verbosity=2)
