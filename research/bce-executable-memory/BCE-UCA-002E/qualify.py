"""UCA-002E: lower a selected query-key program to existing BCE Horn semantics."""
import hashlib,random,resource,shutil,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'BCE-UCA-002B'))
import qualify as B
B.SC={'lookup':['obj','obj'],'record':['obj','obj','obj'],'answer':['obj','obj']}
PIN='44602a999abbebedf7de0ae1318e4f57e3cb1d67e482a65f9657f7541f3fe4bb'
def lower(raw):
 if raw!=bytes([1,6]):raise ValueError('unsupported selector contract')
 return [B.C.rule(['answer','?id','?value'],[['lookup','?id','?key'],['record','?id','?key','?value']])]
def input_cells(raw,t):
 lower(raw)
 if not 2<=len(t)<=7 or any(type(x)!=int or not 0<=x<=17 for x in t) or t[-1]<12 or any(x>=12 for x in t[:-1]):raise ValueError('token domain')
 keys=[x//2 for x in t[:-1]];q=t[-1]-12
 if len(set(keys))!=len(keys) or q not in keys:raise ValueError('unique key and query custody')
 return [B.C.fact('lookup','req',f'k{q}')]+[B.C.fact('record','req',f'k{x//2}',f'b{x%2}') for x in t[:-1]]
def build(exe,db,raw):
 bodies=lower(raw)
 a,m=B.run(exe,db,B.additions(bodies)+[B.req('snapshot')],True);snap=a[-1];row=snap['cells'][0]
 B.ck('canonical_body',len(snap['cells'])==1 and row['body']==bodies[0] and row['id']==B.C.digest(bodies[0]) and row['active'])
 B.ck('add_spark',any(e['event']=='spark_memory_add' and e['cell']==row['id'] for e in a[0]['events']))
 h=B.digest(db)
 z,_=B.run(exe,db,[B.req('snapshot'),B.req('inspect',id=row['id'])])
 B.ck('persistent_restart',z[0]==snap and B.digest(db)==h)
 B.ck('rsm_address',z[1]['address']==B.address(row['slot']))
 B.ck('rsm_identity',z[1]['id']==row['id'] and z[1]['body']==row['body'])
 return snap,m
def query(exe,db,route,expected=None,status='OK',budget=1_000_000):
 h=B.digest(db);(r,),m=B.run(exe,db,[B.req('query',goal=['answer','req','?v'],route=route,trace=True,budget=budget)])
 B.ck('read_unchanged',B.digest(db)==h);B.ck('status',r['status']==status,r)
 if status=='OK':
  B.ck('exact_answer',r['matches']==[['answer','req',f'b{expected}']],r)
  B.ck('native_spark',any(e['event']=='spark' and e.get('atom')==r['matches'][0] for e in r['events']))
  B.ck('tree_clue',route!='tree' or r['route']=='tree' and any(e['event']=='clue' for e in r['events']))
  cp=db.parent/'proof-copy.db';shutil.copyfile(db,cp);c=B.C.Runtime(cp,B.SC)
  try:B.ck('existing_proof_checker',B.C.proof_check(c,r),r['proof'])
  finally:c.close()
  cp.unlink()
 else:B.ck('no_invented_answer',not r['matches'] and not r['proof'])
 m.update({'work':r['work'],'events':len(r['events']),'proof_rows':len(r['proof'])});return r,m
def main():
 raw=bytes.fromhex((HERE/'program.hex').read_text());B.ck('payload_pin',hashlib.sha256(raw).hexdigest()==PIN)
 exe=Path(sys.argv[1]).resolve();rep={'scope':'native BCE-011-D, exact query-key selector, no teacher','engine_sha256':B.digest(exe),'cases':[]}
 rng=random.Random(191)
 with tempfile.TemporaryDirectory(prefix='uca002e-') as td:
  root=Path(td);base=root/'base.db';snap,m=build(exe,base,raw)
  rep['seed']={'cells':1,'body_bytes':len(B.canon(snap['cells'][0]['body']).encode()),'db_file_bytes':base.stat().st_size,'import':m,'body':snap['cells'][0]['body']}
  h=B.digest(base)
  # New deterministic stratified fixtures: every length, both labels, varied order and queries.
  cases=[]
  for n in range(1,7):
   for expected in (0,1):
    for j in range(2):
     keys=rng.sample(range(6),n);q=rng.choice(keys);v={k:rng.randrange(2) for k in keys};v[q]=expected
     cases.append(([2*k+v[k] for k in keys]+[12+q],expected))
  for i,(t,expected) in enumerate(cases):
   d=root/f'case{i}';d.mkdir();db=d/'case.db';shutil.copyfile(base,db)
   _,setup=B.run(exe,db,B.additions(input_cells(raw,t)),True)
   a,ma=query(exe,db,'horn',expected);b,mb=query(exe,db,'tree',expected)
   B.ck('route_agreement',a['matches']==b['matches'])
   rep['cases'].append({'tokens':t,'expected':expected,'setup':setup,'horn':ma,'tree':mb,'db_file_bytes':db.stat().st_size})
  B.ck('base_unchanged',B.digest(base)==h)
  for bad in (b'',raw+b'\x00',b'\x02\x06',b'\x01\x07'):
   try:lower(bad)
   except ValueError:B.COUNTS['bad_program_rejected']+=1
   else:raise AssertionError('bad program')
  for bad in ([0,0,12],[0,13],[12,12],[0,18],[0],[0,1,2,3,4,5,6,12],[0,-1,12],[0,True,12]):
   try:input_cells(raw,bad)
   except ValueError:B.COUNTS['bad_input_rejected']+=1
   else:raise AssertionError('bad input')
  # Missing key if guard is bypassed.
  d=root/'missing';d.mkdir();db=d/'case.db';shutil.copyfile(base,db)
  B.run(exe,db,B.additions([B.C.fact('lookup','req','k1'),B.C.fact('record','req','k0','b1')]),True)
  query(exe,db,'tree',status='UNKNOWN')
  # Native general Horn may return both answers, enforce deterministic adapter contract.
  d=root/'ambiguous';d.mkdir();db=d/'case.db';shutil.copyfile(base,db)
  B.run(exe,db,B.additions([B.C.fact('lookup','req','k0'),B.C.fact('record','req','k0','b0'),B.C.fact('record','req','k0','b1')]),True)
  (r,),_=B.run(exe,db,[B.req('query',goal=['answer','req','?v'],route='tree',budget=1_000_000,trace=True)])
  B.ck('ambiguity_observed',r['status']=='CONFLICT' or set(tuple(x) for x in r['matches'])=={('answer','req','b0'),('answer','req','b1')},r)
  B.ck('singleton_gate_refuses',not (r['status']=='OK' and len(r['matches'])==1))
  rep['ambiguity']={'status':r['status'],'matches':r['matches'],'adapter_accepts':False}
  query(exe,db,'tree',status='HOLD',budget=1)
 rep['checks']=dict(B.COUNTS);rep['total']=sum(B.COUNTS.values());rep['harness_peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
 rep['status']='PASS_SCOPED_NATIVE_TRANSFORMER_SELECTOR'
 print('UCA002E_RECEIPT '+B.canon(rep),flush=True)
if __name__=='__main__':main()
