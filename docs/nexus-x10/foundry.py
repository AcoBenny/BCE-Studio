import sqlite3,tempfile,time,json,subprocess,sys,os,tracemalloc
from pathlib import Path

def run():
 checks=[]
 def check(name,bad,good,want):
  assert bad!=want and good==want,name
  checks.append(dict(name=name,before=bad,after=good,expected=want))
 with tempfile.TemporaryDirectory() as d:
  path=str(Path(d)/'graph.db'); c=sqlite3.connect(path); c.execute('create table nodes(k text primary key,v integer)'); calls=0
  def node(op,x,fn):
   nonlocal calls
   k=json.dumps([op,x]); row=c.execute('select v from nodes where k=?',(k,)).fetchone()
   if row:return row[0]
   calls+=1;v=fn(x);c.execute('insert into nodes values(?,?)',(k,v));c.commit();return v
  node('square:v1',3,lambda x:x*x);node('double:v1',4,lambda x:2*x);before=calls
  node('square:v1',3,lambda x:x*x);node('double:v1',5,lambda x:2*x)
  check('selective recomputation',2,calls-before,1)
  check('revision identity',node('square:v1',3,lambda x:99),node('square:v2',3,lambda x:99),99)
  c.close(); c=sqlite3.connect(path);check('reopen',None,c.execute('select v from nodes where k=?',(json.dumps(['square:v1',3]),)).fetchone()[0],9)
  c.close();subprocess.run([sys.executable,'-c','import sqlite3,os,sys;c=sqlite3.connect(sys.argv[1]);c.execute("insert into nodes values(?,?)",("uncommitted",42));os._exit(7)',path],check=False)
  c=sqlite3.connect(path);check('interrupted transaction',42,c.execute('select v from nodes where k="uncommitted"').fetchone(),None);c.close()
  size=os.path.getsize(path)
 # bounded two-hit admission, serialized payload budget
 class Cache:
  def __init__(self):self.data={};self.seen={};self.used=0
  def call(self,k):
   if k in self.data:return self.data[k][0]
   v=k*k;n=len(json.dumps([k,v]).encode()); count=self.seen.pop(k,0)+1
   if count<2:
    if len(self.seen)>=16:self.seen.pop(next(iter(self.seen)))
    self.seen[k]=count
   elif n<=64:
    while self.used+n>64:
     _,(_,old)=self.data.popitem();self.used-=old
    self.data[k]=(v,n);self.used+=n
   return v
 c=Cache();[c.call(i) for i in range(100)];check('one-hit pollution',100,len(c.data),0)
 for i in range(10):c.call(i);c.call(i)
 check('payload cap',False,c.used<=64,True)
 k=10**100;c.call(k);c.call(k);check('oversize',True,k in c.data,False)
 # compile trusted fixed expression, not arbitrary generated code
 t=time.perf_counter_ns();code=compile('((2*x+3)**2)%5','<genome>','eval');compile_ns=time.perf_counter_ns()-t
 f=lambda x:eval(code,{'__builtins__':{}},{'x':x});g=lambda x:((2*x+3)**2)%5
 assert all(f(x)==g(x) for x in range(-1000,1000))
 samples=[];tracemalloc.start()
 for _ in range(5):
  row={}
  for name,fn in [('compiled_eval',f),('direct',g)]:
   t=time.perf_counter_ns();a=[fn(x) for x in range(10000)];row[name]=time.perf_counter_ns()-t
  samples.append(row)
 _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
 return dict(checks=checks,db_bytes=size,compile_ns=compile_ns,samples_ns=samples,python_traced_peak_bytes=peak,parity=2000,scope='local filesystem SQLite, not verified physical SSD; Python bytecode not native; fixed expression; payload cap not heap cap')
if __name__=='__main__':print(json.dumps(run(),indent=2))
