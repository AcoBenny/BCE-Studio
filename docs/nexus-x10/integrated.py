import hashlib,json,sqlite3,time,sys,tempfile,subprocess,resource,statistics,importlib.util

def enc(x): return json.dumps(x,separators=(',',':'),allow_nan=False)
def key(x): return hashlib.sha256(enc(x).encode()).hexdigest()
def norm(e):
 if type(e) is int and abs(e)<=1000000:return ['n',e]
 if type(e) is not list or len(e)!=3 or e[0] not in ('add','mul','work'):raise ValueError('domain')
 op,a,b=e[0],norm(e[1]),norm(e[2])
 if op=='add' and a==b:op,a,b='mul',['n',2],a
 if op in ('add','mul'):a,b=sorted([a,b],key=enc)
 return [op,a,b]
def compute(e):
 if e[0]=='n':return e[1]
 a,b=map(compute,e[1:]);return operation(e[0],a,b)
def operation(op,a,b):
 if op=='add':return a+b
 if op=='mul':return a*b
 if not 0<=b<=100000:raise ValueError('work limit')
 for _ in range(b):a=(a*1664525+1013904223)%4294967296
 return a
class Engine:
 def __init__(self,p):
  self.c=sqlite3.connect(p);self.c.executescript('create table if not exists cache(k text primary key,v text);create table if not exists edge(a text,b text,primary key(a,b));');self.hits=0
 def evaluate(self,e):
  with self.c:return self.visit(norm(e))[1]
 def visit(self,e):
  k=key(['v1',e]);r=self.c.execute('select v from cache where k=?',(k,)).fetchone()
  if r:self.hits+=1;return k,int(r[0])
  if e[0]=='n':return k,e[1]
  a,x=self.visit(e[1]);b,y=self.visit(e[2]);t=time.perf_counter_ns();v=operation(e[0],x,y);cost=time.perf_counter_ns()-t
  if cost>=50000 and len(str(v))<=128:
   self.c.execute('insert or replace into cache values (?,?)',(k,str(v)))
  self.c.executemany('insert or ignore into edge values (?,?)',[(a,k),(b,k)])
  return k,v
 def invalidate(self,k):
  with self.c:
   ids=self.c.execute('with recursive r(k) as (select ? union select b from edge join r on a=r.k) select k from r',(k,)).fetchall();self.c.executemany('delete from cache where k=?',ids);self.c.executemany('delete from edge where a=?',ids)
  return len(ids)
def run():
 with tempfile.TemporaryDirectory() as d:
  p=d+'/db';e=['work',['add',7,7],50000];f=['work',['mul',2,7],50000];g=Engine(p);v=g.evaluate(e);assert v==compute(norm(e));assert g.evaluate(f)==v and g.hits==1
  child=json.loads(subprocess.check_output([sys.executable,__file__,'child',p,enc(f)]));assert child==[v,1]
  assert g.invalidate(key(['v1',['n',7]]))>=3;assert g.c.execute('select count(*) from cache').fetchone()==(0,)
  assert key(['ab','c'])!=key(['a','bc']) and key(1)!=key('1');assert key(norm(e))==key(norm(f))
  samples=[]
  for i in range(7):
   t=time.perf_counter_ns();compute(norm(e));base=time.perf_counter_ns()-t;t=time.perf_counter_ns();g.evaluate(e);cached=time.perf_counter_ns()-t;samples.append([base,cached])
  return dict(value=v,child=child,samples_ns=samples,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,graphify=bool(importlib.util.find_spec('graphify')))
if __name__=='__main__':
 if len(sys.argv)>1:
  g=Engine(sys.argv[2]);print(json.dumps([g.evaluate(json.loads(sys.argv[3])),g.hits]))
 else:print(json.dumps(run()))
