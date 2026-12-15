"""UCA-002D: typed mathematical bytecode -> ordinary native BCE facts/rules."""
import hashlib,json,random,resource,shutil,subprocess,sys,tempfile
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'BCE-UCA-002B'))
import qualify as B
DIMS={'U':(1,0),'I':(0,1),'R':(1,-1),'P':(1,1)}
REV={v:k for k,v in DIMS.items()}
PINS={
 'power':(['U','I'],'P','65c754df5d761e9fb65b6e8a8190a8e78bf0671c37947e71d53834b9afc56fb0'),
 'current':(['U','R'],'I','dc4ac2a6370fc168a0f42be71816481c03570b07c5f673e87e6033482f25e9a0'),
 'sum_power':(['U','U','I'],'P','25fa9d148ecc70db2ae45096afec5fe3de95ef37e1e20542359618f72b1ba490')}
def parse(raw,n):
 if not 1<=len(raw)<=32:raise ValueError('payload size')
 i=0
 def read(depth=0):
  nonlocal i
  if i>=len(raw) or depth>4:raise ValueError('truncated/depth')
  op=raw[i];i+=1
  if op<n:return op
  if op==3:
   if i+2>len(raw) or not raw[i+1]:raise ValueError('constant')
   a,b=raw[i:i+2];i+=2
   return ('const',str(F(a if a<128 else a-256,b)))
  if op not in (16,17,18):raise ValueError('opcode')
  return ({16:'add',17:'mul',18:'div'}[op],read(depth+1),read(depth+1))
 t=read()
 if i!=len(raw):raise ValueError('trailing')
 return t
def lower(raw,types,out):
 t=parse(raw,len(types))
 sc={f'input{i}':['obj',typ] for i,typ in enumerate(types)}
 sc['answer']=['obj',out]
 body=[[f'input{i}','?id',f'?x{i}'] for i in range(len(types))]
 guards=[];facts=[]
 def constant(v,typ):
  k=f'const{len(facts)}';sc[k]=['obj',typ]
  facts.append(B.C.fact(k,'k',v));var=f'?c{len(facts)-1}'
  body.append([k,'k',var]);return var,typ
 def rec(t):
  if isinstance(t,int):return f'?x{t}',types[t]
  if t[0]=='const':raise ValueError('constant only as additive typed child')
  op,a,b=t;ac=isinstance(a,tuple) and a[0]=='const';bc=isinstance(b,tuple) and b[0]=='const'
  if ac or bc:
   if op!='add' or ac and bc:raise ValueError('constant dimension')
   if ac:
    y,ty=rec(b);x,tx=constant(a[1],ty)
   else:
    x,tx=rec(a);y,ty=constant(b[1],tx)
  else:x,tx=rec(a);y,ty=rec(b)
  dx,dy=DIMS[tx],DIMS[ty]
  if op=='add':
   if dx!=dy:raise ValueError('dimension mismatch')
   d=dx
  else:d=tuple(u+(1 if op=='mul' else -1)*v for u,v in zip(dx,dy))
  if d not in REV:raise ValueError('unsupported dimension')
  typ=REV[d];z=f'?g{len(guards)}';guards.append(['calc',op,typ,x,y,z])
  return z,typ
 v,typ=rec(t)
 if typ!=out or not guards or len(guards)>3:raise ValueError('output type/size')
 return sc,facts+[B.C.rule(['answer','?id',v],body,guards)],t
def exact(t,x):
 if isinstance(t,int):return x[t]
 if t[0]=='const':return F(t[1])
 a,b=exact(t[1],x),exact(t[2],x)
 return {'add':lambda:a+b,'mul':lambda:a*b,'div':lambda:a/b}[t[0]]()
def oracle(task,x):
 a,b=x[:2];return {'power':lambda:a*b+2,'current':lambda:a/b,'sum_power':lambda:(a+b)*x[2]}[task]()
def inputs(x):return [B.C.fact(f'input{i}','v',str(v)) for i,v in enumerate(x)]
def build(exe,db,bodies):
 rows,m=B.run(exe,db,B.additions(bodies)+[B.req('snapshot')],True);snap=rows[-1]
 B.ck('canonical_cells',len(snap['cells'])==len(bodies) and all(r['body']==b and r['id']==B.C.digest(b) and r['active'] for r,b in zip(snap['cells'],bodies)))
 B.ck('add_spark',all(any(e['event']=='spark_memory_add' and e['cell']==r['id'] for e in r['events']) for r in rows[:-1]))
 h=B.digest(db)
 read,_=B.run(exe,db,[B.req('snapshot')]+[B.req('inspect',id=r['id']) for r in rows[:-1]])
 B.ck('restart_snapshot',read[0]==snap and B.digest(db)==h)
 for row,ins in zip(snap['cells'],read[1:]):
  B.ck('rsm_address',ins['address']==B.address(row['slot']))
  B.ck('rsm_id_body',ins['id']==row['id'] and ins['body']==row['body'])
 return snap,m
def query(exe,db,route,status,expected=None,budget=1_000_000):
 h=B.digest(db);(r,),m=B.run(exe,db,[B.req('query',goal=['answer','v','?result'],route=route,trace=True,budget=budget)])
 B.ck('read_unchanged',B.digest(db)==h);B.ck('status',r['status']==status,r)
 if status=='OK':
  B.ck('exact_rational_answer',r['matches']==[['answer','v',str(expected)]],r)
  B.ck('native_calc_spark',any(e['event']=='spark' and e.get('atom')==r['matches'][0] for e in r['events']))
  B.ck('tree_clue',route!='tree' or r['route']=='tree' and any(e['event']=='clue' for e in r['events']))
  cp=db.parent/'proof-copy.db';shutil.copyfile(db,cp);c=B.C.Runtime(cp,B.SC)
  try:B.ck('existing_proof_checker',B.C.proof_check(c,r),r['proof'])
  finally:c.close()
  cp.unlink()
 else:B.ck('non_ok_no_answer',not r['matches'] and not r['proof'])
 m.update({'work':r['work'],'proof_rows':len(r['proof']),'events':len(r['events'])});return r,m
def main():
 exe=Path(sys.argv[1]).resolve();rep={'engine_sha256':B.digest(exe),'tasks':{},'scope':'fresh native BCE-011-D, exact quantities, no teacher'}
 rng=random.Random(191)
 with tempfile.TemporaryDirectory(prefix='uca002d-') as td:
  root=Path(td)
  for task,(types,out,pin) in PINS.items():
   raw=bytes.fromhex((HERE/(task+'.hex')).read_text());B.ck('payload_pin',hashlib.sha256(raw).hexdigest()==pin)
   sc,bodies,t=lower(raw,types,out);B.SC=sc
   d=root/task;d.mkdir();base=d/'base.db';snap,m=build(exe,base,bodies)
   row={'payload_sha256':pin,'payload_bytes':len(raw),'schema':sc,'cells':len(bodies),'bodies':bodies,'body_bytes':sum(len(B.canon(b).encode()) for b in bodies),'db_file_bytes':base.stat().st_size,'import':m,'cases':[]}
   h=B.digest(base);n=len(types)
   cases=[[F(1)]*n,[F(3)]*n,[F(6)]*n,[F(7,3)]*n]+[[F(rng.randint(2,12),2) for _ in types] for _ in range(8)]
   for i,x in enumerate(cases):
    expected=oracle(task,x);B.ck('oracle_vs_bytecode',exact(t,x)==expected)
    q=d/f'case{i}';q.mkdir();db=q/'case.db';shutil.copyfile(base,db)
    _,setup=B.run(exe,db,B.additions(inputs(x)),True)
    a,ma=query(exe,db,'horn','OK',expected);b,mb=query(exe,db,'tree','OK',expected)
    B.ck('route_agreement',a['matches']==b['matches'])
    row['cases'].append({'inputs':list(map(str,x)),'expected':str(expected),'setup':setup,'horn':ma,'tree':mb,'db_file_bytes':db.stat().st_size})
   B.ck('base_unchanged',B.digest(base)==h)
   q=d/'missing';q.mkdir();db=q/'case.db';shutil.copyfile(base,db)
   B.run(exe,db,B.additions(inputs(cases[0])[:-1]),True);query(exe,db,'tree','UNKNOWN')
   q=d/'conflict';q.mkdir();db=q/'case.db';shutil.copyfile(base,db)
   B.run(exe,db,B.additions(inputs(cases[0])+[B.C.fact('input0','v','2')]),True);query(exe,db,'horn','CONFLICT')
   query(exe,db,'tree','HOLD',budget=1)
   for bad in (b'',raw+b'\x00',b'\xff',b'\x10\x00',b'\x10\x00\x03\x02\x00',b'\x10\x00\x01'):
    try:lower(bad,types,out)
    except ValueError:B.COUNTS['malformed_or_wrong_dimension']+=1
    else:raise AssertionError(('invalid payload accepted',bad))
   # Native typed validator rejects dimension mismatch, independent of adapter.
   q=d/'invalidrule';q.mkdir();db=q/'case.db';shutil.copyfile(base,db)
   bad=B.C.rule(['answer','?id','?z'],[['input0','?id','?a'],['input1','?id','?b']],[['calc','add','P','?a','?b','?z']])
   cmd=[str(exe),str(db),B.canon(sc),'--write'];before=B.digest(db)
   p=subprocess.run(cmd,input=B.canon(B.req('add',body=bad))+'\n',text=True,capture_output=True,timeout=10)
   B.ck('native_wrong_dimension_rejected',p.returncode==0 and json.loads(p.stdout)['status']!='OK',p.stdout)
   (v,),_=B.run(exe,db,[B.req('snapshot')]);B.ck('invalid_rule_not_persisted',v==snap)
   if task=='current':
    p=subprocess.run(cmd,input=B.canon(B.req('add',body=B.C.fact('input1','v','0')))+'\n',text=True,capture_output=True,timeout=10)
    B.ck('native_zero_resistance_rejected',p.returncode==0 and json.loads(p.stdout)['status']!='OK',p.stdout)
    (v,),_=B.run(exe,db,[B.req('snapshot')]);B.ck('invalid_zero_not_persisted',v==snap)
   rep['tasks'][task]=row
 rep['checks']=dict(B.COUNTS);rep['total']=sum(B.COUNTS.values());rep['harness_peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
 rep['status']='PASS_SCOPED_NATIVE_NUMERIC_BCE'
 print('UCA002D_RECEIPT '+B.canon(rep),flush=True)
if __name__=='__main__':main()
