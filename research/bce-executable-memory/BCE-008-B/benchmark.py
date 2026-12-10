"""Equal-workload, exact-output baselines. Peak traced allocations exclude SQLite native heap."""
from core import Core,tags,Index
from test_core import S
from collections import defaultdict,deque
from pathlib import Path
import random,time,tempfile,statistics,json,tracemalloc,sys
rng=random.Random(80083)
def timed(fn):
    start=time.perf_counter();v=fn();return v,(time.perf_counter()-start)*1000

def median(fn,expected,rounds=5):
    times=[]
    for _ in range(rounds):
        x,t=timed(fn);assert x==expected;times.append(round(t,4))
    return {'median_ms':round(statistics.median(times),4),'rounds_ms':times}

def peak(fn):
    tracemalloc.start();v=fn();_,p=tracemalloc.get_traced_memory();tracemalloc.stop();return v,p
with tempfile.TemporaryDirectory() as d:
    db=Path(d)/'bench.db';e=Core(db,S)
    t=time.perf_counter()
    for i in range(2048):e.fact('tag',f'object{i}',i%128)
    ingestion_ms=(time.perf_counter()-t)*1000;cells=list(e.idx.cells.values());e.close()
    e,open_ms=timed(lambda:Core(db,S));e.close()
    e,open_peak=peak(lambda:Core(db,S));
    def baseline_build():
        p=defaultdict(set)
        for rid,_,b in cells:
            for k in tags(b):p[k].add(rid)
        return p
    posting,post_build_ms=timed(baseline_build);_,post_peak=peak(baseline_build)
    def combined_build():
        ix=Index()
        for c in cells:ix.change(c,True)
        return ix
    _,combined_build_ms=timed(combined_build);_,combined_peak=peak(combined_build)
    queries=[{'out:tag','value:'+str(rng.randrange(150))} for _ in range(120)]+[{'out:tag','value:object'+str(rng.randrange(2048))} for _ in range(40)]+[{'out:tag'} for _ in range(20)]
    rng.shuffle(queries)
    flat=lambda:[sorted(r for r,_,b in cells if q<=tags(b)) for q in queries]
    def inv(q):
        sets=sorted((posting.get(k,set()) for k in q),key=len);return sorted(set.intersection(*sets))
    expected=flat();report={'python':sys.version.split()[0],'sqlite':__import__('sqlite3').sqlite_version,'cells':len(cells),'queries':len(queries),'ingestion_ms':round(ingestion_ms,3),'reopen_ms':round(open_ms,3),'reopen_python_peak_bytes':open_peak,'sqlite_file_bytes':db.stat().st_size,'posting_build_ms':round(post_build_ms,3),'posting_python_peak_bytes':post_peak,'combined_build_ms':round(combined_build_ms,3),'combined_python_peak_bytes':combined_peak,'search':{}}
    for name,fn in [('flat',flat),('inverted',lambda:[inv(q) for q in queries]),('tree',lambda:[e.idx.find(q,'tree') for q in queries])]:
        report['search'][name]=median(fn,expected);_,p=peak(fn);report['search'][name]['query_python_peak_bytes']=p
    e.close()
    # Strong indexed BFS comparator for graph reachability, same complete answer set.
    e=Core(Path(d)/'graph.db',S);nodes=[str(i) for i in range(30)];edges={(a,b) for a in nodes for b in nodes if rng.random()<.055}
    for a,b in sorted(edges):e.fact('parent',a,b)
    e.rule(['reach','?a','?b'],[['parent','?a','?b']]);e.rule(['reach','?a','?c'],[['reach','?a','?b'],['parent','?b','?c']]);adj=defaultdict(set)
    for a,b in edges:adj[a].add(b)
    qs=[(rng.choice(nodes),rng.choice(nodes)) for _ in range(80)]
    def bfs(a,b):
        queue=deque(adj[a]);seen=set()
        while queue:
            x=queue.popleft()
            if x==b:return True
            if x not in seen:seen.add(x);queue.extend(adj[x]-seen)
        return False
    baseline=lambda:[bfs(a,b) for a,b in qs];expected=baseline()
    def core():
        xs=[e.query(['reach',a,b],budget=1000000,trace=False) for a,b in qs];assert all(x['status'] in ('OK','UNKNOWN') for x in xs);return [x['status']=='OK' for x in xs]
    report['graph']={'nodes':len(nodes),'edges':len(edges),'queries':len(qs),'bfs':median(baseline,expected,3),'core':median(core,expected,3)};e.close()
print(json.dumps(report,indent=2))
