import itertools,json,time,subprocess,tempfile,ctypes,sqlite3,tracemalloc,statistics
from pathlib import Path

def run():
 checks=[]
 def check(name,bad,good,want):
  assert bad!=want and good==want,name
  checks.append(dict(name=name,before=bad,after=good,expected=want))
 def solve(dom,edges):
  d=[set(x) for x in dom]
  while True:
   old=[x.copy() for x in d]
   for a,b in edges:
    d[a]={x for x in d[a] if any(x!=y for y in d[b])};d[b]={y for y in d[b] if any(x!=y for x in d[a])}
   if any(not x for x in d):return []
   if old==d:break
  return [x for x in itertools.product(*[sorted(s) for s in d]) if all(x[a]!=x[b] for a,b in edges)]
 check('contradiction',True,bool(solve([{1},{1}],[(0,1)])),False)
 check('arc consistency not satisfiability',True,bool(solve([{1,2}]*3,[(0,1),(1,2),(2,0)])),False)
 check('ambiguity',1,len(solve([{1,2}]*2,[(0,1)])),2)
 with tempfile.TemporaryDirectory() as td:
  p=Path(td);db=p/'g.db';c=sqlite3.connect(db);c.executescript('create table n(id text primary key);create table e(a text,b text);insert into n values ("a"),("b"),("c"),("d");insert into e values ("a","b"),("b","c"),("c","a");');c.commit();c.close();c=sqlite3.connect(db)
  ids=[r[0] for r in c.execute('with recursive reach(x) as (select ? union select e.b from e join reach on e.a=reach.x) select x from reach order by x',('a',))]
  check('transitive invalidation',['a','b'],ids,['a','b','c']);check('cycle duplicate',4,len(ids),3);check('unrelated node deletion',True,'d' in ids,False)
  with c:c.executemany('delete from n where id=?',[(x,) for x in ids])
  c.close();c=sqlite3.connect(db);assert c.execute('select id from n').fetchall()==[('d',)];c.close()
  src=p/'kernel.c';src.write_text('#include <stdint.h>\nvoid kernel(const int32_t *x,int32_t *y,int n){for(int i=0;i<n;i++){int64_t a=2LL*x[i]+3;y[i]=(a*a)%5;}}\n');lib=p/'kernel.so';t=time.perf_counter_ns();subprocess.run(['cc','-O3','-shared','-fPIC',str(src),'-o',str(lib)],check=True);compile_ns=time.perf_counter_ns()-t
  f=ctypes.CDLL(str(lib)).kernel;f.argtypes=[ctypes.POINTER(ctypes.c_int32),ctypes.POINTER(ctypes.c_int32),ctypes.c_int];f.restype=None
  n=100000;xs=list(range(-50000,50000));A=ctypes.c_int32*n;a=A(*xs);b=A();samples=[]
  def native():f(a,b,n);return list(b)
  def ref():return [(2*x+3)**2%5 for x in xs]
  assert native()==ref();check('negative remainder',-1, native()[0],ref()[0]) if ref()[0]!=-1 else None
  for i in range(7):
   row={}
   for name,fn in ([('native',native),('python',ref)] if i%2 else [('python',ref),('native',native)]):
    t=time.perf_counter_ns();out=fn();row[name]=time.perf_counter_ns()-t
   samples.append(row)
  tracemalloc.start();native();_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
  return dict(checks=checks,compile_ns=compile_ns,samples_ns=samples,parity=n,python_traced_native_output_peak=peak,db_bytes=db.stat().st_size,scope='Linux C native fixed kernel, preallocated input, output list included; no GPU; graph invalidation fixture')
if __name__=='__main__':print(json.dumps(run(),indent=2))
