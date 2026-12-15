"""UCA-002F: shared typed AST lowering; no neural inference or oracle during lowering."""
import hashlib,json,random,resource,shutil,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'BCE-UCA-002B'))
import qualify as B
PIN='43d1af3b348b2007b5230f112ace68acb5eaedb1d24c5fb7a8073b8196f483fd'
def lower(raw):
 if len(raw)>1024:raise ValueError('size')
 d=json.loads(raw)
 if set(d)!= {'keys','heads'} or type(d['keys'])!=int or d['keys']!=4 or len(d['heads'])!=4:raise ValueError('contract')
 sc={'lookup':['obj']*2,'record':['obj']*4,'bxor':['obj']*3,'answer':['obj']*3}
 bodies=[B.C.fact('bxor',f'b{a}',f'b{b}',f'b{a^b}') for a in range(2) for b in range(2)]
 memo={}
 def emit(a,depth=0):
  if depth>6 or not isinstance(a,list) or not a:raise ValueError('node')
  code=B.canon(a)
  if code in memo:return memo[code]
  op=a[0]
  if op=='q' and len(a)==1:out='key';body=[['lookup','?r','?v']]
  elif op in ('ptr','val') and len(a)==2:
   prev,typ=emit(a[1],depth+1)
   if typ!='key':raise ValueError('selector type')
   out='key' if op=='ptr' else 'bit'
   body=[[prev,'?r','?k'],['record','?r','?k','?v' if op=='ptr' else '?unused','?v' if op=='val' else '?unused']]
  elif op=='xor' and len(a)==3:
   l,lt=emit(a[1],depth+1);r,rt=emit(a[2],depth+1)
   if lt!='bit' or rt!='bit':raise ValueError('xor type')
   out='bit';body=[[l,'?r','?a'],[r,'?r','?b'],['bxor','?a','?b','?v']]
  elif op=='parity' and len(a)==1:
   out='bit'
   body=[['record','?r',f'k{i}',f'?p{i}',f'?b{i}'] for i in range(4)]
   body += [['bxor','?b0','?b1','?s1'],['bxor','?s1','?b2','?s2'],['bxor','?s2','?b3','?v']]
  else:raise ValueError('unsupported node')
  name='expr'+str(len(memo));sc[name]=['obj']*2
  bodies.append(B.C.rule([name,'?r','?v'],body))
  memo[code]=(name,out);return name,out
 for i,a in enumerate(d['heads']):
  if a is None:continue
  name,typ=emit(a)
  if typ!='bit':raise ValueError('output type')
  bodies.append(B.C.rule(['answer','?r',f'h{i}','?v'],[[name,'?r','?v']]))
 return sc,bodies,memo
def inputs(p,v,q,order):
 if type(q)!=int or not 0<=q<4 or len(p)!=4 or len(v)!=4 or sorted(order)!=list(range(4)) or any(type(a)!=int or not 0<=a<4 for a in p) or any(type(a)!=int or a not in (0,1) for a in v):raise ValueError('input contract')
 return [B.C.fact('lookup','req',f'k{q}')]+[B.C.fact('record','req',f'k{k}',f'k{p[k]}',f'b{v[k]}') for k in order]
def oracle(p,v,q):return [v[p[q]],v[q]^v[p[q]],sum(v)%2]
def query(exe,db,head,route,expected=None,status='OK',budget=1_000_000):
 h=B.digest(db);(r,),m=B.run(exe,db,[B.req('query',goal=['answer','req',f'h{head}','?v'],route=route,trace=True,budget=budget)])
 B.ck('read_unchanged',B.digest(db)==h);B.ck('status',r['status']==status,r)
 if status=='OK':
  B.ck('exact_answer',r['matches']==[['answer','req',f'h{head}',f'b{expected}']],r)
  B.ck('spark',any(e['event']=='spark' and e.get('atom')==r['matches'][0] for e in r['events']))
  B.ck('tree_clue',route!='tree' or r['route']=='tree' and any(e['event']=='clue' for e in r['events']))
  cp=db.parent/'proof-copy.db';shutil.copyfile(db,cp);c=B.C.Runtime(cp,B.SC)
  try:B.ck('proof_checker',B.C.proof_check(c,r),r['proof'])
  finally:c.close()
  cp.unlink()
 else:B.ck('no_invented_answer',not r['matches'] and not r['proof'])
 m.update({'work':r['work'],'proof_rows':len(r['proof'])});return r,m
def main():
 raw=(HERE/'program.json').read_bytes();B.ck('program_hash',hashlib.sha256(raw).hexdigest()==PIN)
 B.SC,bodies,memo=lower(raw)
 B.ck('shared_subexpression',len(memo)==6 and sum(1 for k in memo if k==B.canon(['val',['ptr',['q']]]))==1)
 exe=Path(sys.argv[1]).resolve();rep={'engine_sha256':B.digest(exe),'cases':[],'scope':'existing BCE-011-D, generic bounded AST, no neural model'}
 rng=random.Random(191)
 with tempfile.TemporaryDirectory(prefix='uca002f-') as td:
  root=Path(td);base=root/'base.db'
  rows,m=B.run(exe,base,B.additions(bodies)+[B.req('snapshot')],True);snap=rows[-1]
  B.ck('canonical_cells',len(snap['cells'])==len(bodies) and all(r['body']==b and r['id']==B.C.digest(b) and r['active'] for r,b in zip(snap['cells'],bodies)))
  B.ck('add_spark',all(any(e['event']=='spark_memory_add' and e['cell']==r['id'] for e in r['events']) for r in rows[:-1]))
  h=B.digest(base);read,_=B.run(exe,base,[B.req('snapshot')]+[B.req('inspect',id=r['id']) for r in rows[:-1]])
  B.ck('restart_snapshot',read[0]==snap and B.digest(base)==h)
  for row,ins in zip(snap['cells'],read[1:]):
   B.ck('rsm_address',ins['address']==B.address(row['slot']));B.ck('rsm_identity',ins['id']==row['id'] and ins['body']==row['body'])
  rep['seed']={'cells':len(bodies),'body_bytes':sum(len(B.canon(b).encode()) for b in bodies),'db_bytes':base.stat().st_size,'import':m,'shared_ast_nodes':len(memo),'bodies':bodies}
  for i in range(16):
   p=[rng.randrange(4) for _ in range(4)];v=[rng.randrange(2) for _ in range(4)];q=i%4;order=rng.sample(range(4),4)
   d=root/f'case{i}';d.mkdir();db=d/'case.db';shutil.copyfile(base,db)
   _,setup=B.run(exe,db,B.additions(inputs(p,v,q,order)),True)
   record={'p':p,'v':v,'q':q,'order':order,'setup':setup,'outputs':[]}
   for head,expected in enumerate(oracle(p,v,q)):
    a,ma=query(exe,db,head,'horn',expected);b,mb=query(exe,db,head,'tree',expected)
    B.ck('route_agreement',a['matches']==b['matches']);record['outputs'].append({'head':head,'expected':expected,'horn':ma,'tree':mb})
   rep['cases'].append(record)
  B.ck('base_unchanged',B.digest(base)==h)
  # Missing selected record => no answer. Unsupported head never acquires an answer.
  d=root/'missing';d.mkdir();db=d/'case.db';shutil.copyfile(base,db)
  B.run(exe,db,B.additions(inputs([1,1,2,3],[0,1,0,0],0,[0,1,2,3])[:2]),True)
  query(exe,db,0,'tree',status='UNKNOWN');query(exe,db,3,'horn',status='UNKNOWN')
  # Contradictory duplicate: adapter denies non-singleton even if general Horn returns OK.
  d=root/'ambiguous';d.mkdir();db=d/'case.db';shutil.copyfile(base,db)
  B.run(exe,db,B.additions(inputs([1,1,2,3],[0,1,0,0],0,[0,1,2,3])+[B.C.fact('record','req','k1','k1','b0')]),True)
  (r,),_=B.run(exe,db,[B.req('query',goal=['answer','req','h0','?v'],route='tree',budget=1_000_000,trace=True)])
  B.ck('ambiguity_observed',r['status']=='CONFLICT' or set(tuple(x) for x in r['matches'])=={('answer','req','h0','b0'),('answer','req','h0','b1')},r)
  B.ck('singleton_gate_refuses',not(r['status']=='OK' and len(r['matches'])==1));rep['ambiguity']={'status':r['status'],'matches':r['matches'],'adapter_accepts':False}
  query(exe,db,0,'tree',status='HOLD',budget=1)
  for bad in (b'{}',b'{"keys":4,"heads":[["val",["parity"]],null,null,null]}',b'{"keys":4,"heads":[["bogus"],null,null,null]}',b'{"keys":4,"heads":[["ptr",["q"]],null,null,null]}'):
   try:lower(bad)
   except ValueError:B.COUNTS['bad_program_rejected']+=1
   else:raise AssertionError('bad program')
  for bad in [([1,1,2,4],[0]*4,0,[0,1,2,3]),([0]*4,[0,0,0,2],0,[0,1,2,3]),([0]*4,[0]*4,4,[0,1,2,3]),([0]*4,[0]*4,0,[0,1,1,3])]:
   try:inputs(*bad)
   except ValueError:B.COUNTS['bad_input_rejected']+=1
   else:raise AssertionError('bad input')
 rep['checks']=dict(B.COUNTS);rep['total']=sum(B.COUNTS.values());rep['harness_peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
 rep['status']='PASS_SCOPED_NATIVE_COMPOSITION';print('UCA002F_RECEIPT '+B.canon(rep),flush=True)
if __name__=='__main__':main()
