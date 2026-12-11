import json,tempfile,unittest
from pathlib import Path
from evolution import Store, server
import http.client,threading,re,random
from evolution import address, Index, tags, digest

class Test(unittest.TestCase):
 def test_workflow(self):
  with tempfile.TemporaryDirectory() as td, Store(Path(td),None) as s:
   zero=s.state()['revision']; data={'source':'owned QA fixture','facts':[['edge','a','b'],['edge','b','c'],['voltage','x','12'],['resistance','x','3']], 'rules':['reach-direct','reach-recursive','ohm-current','electrical-power']}
   first=s.commit(data,s.preview(data)['digest']); n=s.navigate([],['out:edge'])
   self.assertEqual(len(n['matches']),2);self.assertEqual(n['matches'],n['inverted']);self.assertEqual(n['matches'],n['scan']);self.assertEqual(n['revision'],first)
   self.assertEqual(sum(c['active'] for c in n['children']),8)
   for p in ([0],[0,0],[0,0,0],[0,0,0,0],[0,0,0,0,0]):
    z=s.navigate(p,[]);self.assertTrue(z['matches']);self.assertEqual(z['matches'],z['scan'])
   cid=n['matches'][0]; detail=s.inspect_cell(cid,first);self.assertEqual(detail['cell']['id'],cid);self.assertTrue(detail['consumers']);self.assertFalse(detail['links_are_proof'])
   before=s.query(['reach','a','c']);self.assertTrue(before['verified'])
   after=s.revoke(cid,first);self.assertNotIn(cid,s.navigate([],['out:edge'])['matches']);self.assertEqual(s.query(['reach','a','c'])['status'],'UNKNOWN')
   with self.assertRaises(ValueError):s.inspect_cell(cid,first)
   self.assertEqual(s.inspect_cell(cid,after)['cell']['active'],False)
   self.assertEqual([x['revision'] for x in s.history()],[after,first,zero]);p=s.restore_preview(first);self.assertEqual(p['current'],after)
   with self.assertRaises(ValueError):s.restore(first,'0'*64)
   restored=s.restore(first,p['digest']);self.assertNotEqual(restored,first);self.assertEqual(s.state()['parent'],after);self.assertTrue(s.query(['reach','a','c'])['verified'])
   self.assertEqual(s.export_data()['packages'],[data]);self.assertEqual(s.history()[0]['revision'],restored)
   with self.assertRaises(ValueError):s.restore(first,p['digest'])
   with self.assertRaises(ValueError):s.navigate([64],[])
   with self.assertRaises(ValueError):s.navigate([],['x'*200])
   with self.assertRaises(ValueError):s.restore_preview('0'*64)
   with self.assertRaises(ValueError):s.inspect_cell('0'*64,restored)
 def test_differential_and_export(self):
  rng=random.Random(18018); checks=0
  with tempfile.TemporaryDirectory() as td:
   root=Path(td)/'source'
   with Store(root,None) as s:
    for i in range(3):
     d={'source':f'owned QA source {i}','facts':[['edge',f'n{i}_{j}',f'm{j%5}'] for j in range(32)]}
     s.commit(d,s.preview(d)['digest'])
    s.revoke(s.state()['cells'][0]['id'],s.state()['revision']); state=s.state();saved=state['revision']
    for _ in range(96):
     c=rng.choice(state['cells']);p=list(address(c['slot'])[:rng.randrange(6)]);cl=rng.choice([[],['out:edge'],['out:voltage'],['kind:fact','value:m0'],['value:n0_0'],['kind:rule']]);r=s.navigate(p,cl)
     expected=sorted(x['id'] for x in state['cells'] if x['active'] and list(address(x['slot'])[:len(p)])==p and set(cl)<=tags(x['body']))
     self.assertEqual(r['matches'],expected);self.assertEqual(r['inverted'],expected);self.assertEqual(r['scan'],expected);checks+=1
    export=s.export_data(); self.assertEqual(export['inactive_excluded'],1);self.assertEqual(sum(len(x['facts']) for x in export['packages']),95)
    with Store(Path(td)/'imported',None) as other:
     for package in export['packages']:other.commit(package,other.preview(package)['digest'])
     self.assertEqual({(c['id'],c['source']) for c in state['cells'] if c['active']},{(c['id'],c['source']) for c in other.state()['cells']})
    past=s.history()[-1]['revision'];db,_=s.revision(past);raw=db.read_bytes();db.write_bytes(raw+b'tamper')
    with self.assertRaises(ValueError):s.restore_preview(past)
    self.assertEqual(s.state()['revision'],saved);db.write_bytes(raw)
   with Store(root,None) as s:self.assertEqual(s.state()['revision'],saved);self.assertEqual(len(s.navigate([],[])['matches']),95)
  ix=Index();rows=[]
  for slot in rng.sample(range(1,16385),512):
   body={'kind':'fact','atom':['edge',f'n{slot}',f'm{slot%7}']};rid=digest(body);row=(rid,slot,body);rows.append(row);ix.change(row,True)
  self.assertEqual(len({address(slot) for _,slot,_ in rows}),512)
  for i in range(7):
   cl=['out:edge',f'value:m{i}'];expected=sorted(r for r,_,b in rows if set(cl)<=tags(b));self.assertEqual(ix.find(cl,'tree'),expected);self.assertEqual(ix.find(cl,'inverted'),expected)
  print('DIFFERENTIAL',checks,'workspace cases; 512 synthetic sparse addresses; 7 global clue sets',flush=True)
 def test_http(self):
  with tempfile.TemporaryDirectory() as td, Store(Path(td),None) as s, server(s,0) as h:
   t=threading.Thread(target=h.serve_forever);t.start()
   try:
    host=f'127.0.0.1:{h.server_port}'; origin='http://'+host
    def req(method,path,data=None,headers=None):
     c=http.client.HTTPConnection(host,timeout=5)
     try:
      c.request(method,path,body=json.dumps(data).encode() if data is not None else None,headers=headers or {});r=c.getresponse();return r.status,r.read()
     finally:c.close()
    status,page=req('GET','/evolution');self.assertEqual(status,200);token=re.search(rb'content="([A-Za-z0-9_-]{43})"',page)[1].decode();hdr={'Content-Type':'application/json','Origin':origin,'X-BCE-Session':token}
    self.assertEqual(req('GET','/evolution.js')[0],200);self.assertEqual(req('GET','/history')[0],403);self.assertEqual(req('GET','/history',headers=hdr)[0],200)
    self.assertEqual(req('POST','/navigate',{'path':[],'tags':[]},hdr)[0],200);self.assertEqual(req('POST','/navigate',{'path':[],'tags':[]},hdr|{'Origin':'https://foreign.example'})[0],403)
    self.assertEqual(req('GET','/export',headers=hdr)[0],200);self.assertEqual(req('GET','/',headers={})[0],200);self.assertEqual(req('POST','/restore',{},hdr)[0],400)
   finally:h.shutdown();t.join()
if __name__=='__main__':unittest.main(verbosity=2)
