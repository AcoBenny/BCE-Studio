import hashlib,json,sqlite3,tempfile,time,statistics

def run():
 def enc(x):return json.dumps(x,separators=(',',':'),sort_keys=True,allow_nan=False)
 def key(x):return hashlib.sha256(enc(x).encode()).hexdigest()
 checks=[]
 def attack(name,bad,good):
  assert not bad and good,name
  checks.append(name)
 attack('ambiguous concatenation','ab'+'c'!='a'+'bc',key(['ab','c'])!=key(['a','bc']))
 attack('type erasure',str(1)!=str('1'),key(1)!=key('1'))
 attack('dependency revision',key(['square'])!=key(['square']),key(['square',key(2)])!=key(['square',key(3)]))
 with tempfile.TemporaryDirectory() as d:
  p=d+'/graph.db';c=sqlite3.connect(p);c.executescript('create table n(k text primary key,v integer);create table e(a text,b text);')
  a,b,z=map(key,['a','b','z']);c.executemany('insert into n values (?,?)',[(a,2),(b,4),(z,9)]);c.executemany('insert into e values (?,?)',[(a,b),(b,a)]);c.commit();c.close();c=sqlite3.connect(p)
  attack('session loss',{} .get(a)==2,c.execute('select v from n where k=?',(a,)).fetchone()==(2,))
  direct=[a];reach=[r[0] for r in c.execute('with recursive r(k) as (select ? union select e.b from e join r on e.a=r.k) select k from r',(a,))]
  attack('transitive invalidation',b in direct,b in reach)
  attack('cycle duplication',len([a,b,a])==2,len(reach)==2)
  with c:c.executemany('delete from n where k=?',[(x,) for x in reach])
  assert c.execute('select k from n').fetchall()==[(z,)];c.close()
 samples=[]
 for _ in range(5):
  t=time.perf_counter_ns()
  for i in range(10000):key(['square',i])
  samples.append(time.perf_counter_ns()-t)
 return dict(checks=checks,hash_10000_ns=samples,median_ns=statistics.median(samples))
if __name__=='__main__':print(json.dumps(run()))
