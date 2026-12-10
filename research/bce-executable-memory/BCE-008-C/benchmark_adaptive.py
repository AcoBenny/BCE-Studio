"""Matched query budgets; graph status+path baseline; no hardware claims."""
from adaptive import AdaptiveCore,BITS,atom_features,bundle
from legacy_core import Core as Baseline
from collections import defaultdict,deque,OrderedDict
from pathlib import Path
from tempfile import TemporaryDirectory
from statistics import median
from time import perf_counter
from copy import deepcopy
import random,json,tracemalloc,sys
SEED=80085; LIMIT=1_000_000; ROUNDS=5

def timed(fn,rounds=ROUNDS):
    times=[]
    for _ in range(rounds):
        t=perf_counter();r=fn();times.append((perf_counter()-t)*1000)
    return {'median_ms':round(median(times),4),'all_ms':[round(t,4) for t in times]},r

def main():
    rng=random.Random(SEED);report={'seed':SEED,'budget_per_query':LIMIT,'rounds':ROUNDS,'python':sys.version.split()[0]}
    schema={'edge':['obj','obj'],'reach':['obj','obj'],'other':['obj']};nodes=[str(i) for i in range(45)]
    arcs={(x,y) for x in nodes for y in nodes if rng.random()<.035};queries=[['reach',*rng.sample(nodes,2)] for _ in range(40)];adj=defaultdict(set)
    for x,y in arcs:adj[x].add(y)
    def bfs(g):
        s,t=g[1:];q=deque((v,(s,v)) for v in adj[s]);seen=set()
        while q:
            x,path=q.popleft()
            if x in seen:continue
            seen.add(x)
            if x==t:return 'OK',path
            q.extend((y,path+(y,)) for y in adj[x] if y not in seen)
        return 'UNKNOWN',()
    expected=[bfs(g)[0] for g in queries]
    with TemporaryDirectory() as d:
        d=Path(d);engines={};setup={}
        for name,cls,kwargs in [('B',Baseline,{}),('C',AdaptiveCore,{'cache_entries':0}),('C_cache',AdaptiveCore,{'cache_entries':64})]:
            t=perf_counter();e=cls(d/name,schema,**kwargs)
            for x,y in sorted(arcs):e.fact('edge',x,y)
            e.rule(['reach','?x','?y'],[['edge','?x','?y']]);e.rule(['reach','?x','?z'],[['reach','?x','?y'],['edge','?y','?z']]);setup[name]={'ingest_ms':round((perf_counter()-t)*1000,4)};e.close()
            tracemalloc.start();t=perf_counter();e=cls(d/name,schema,**kwargs);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();setup[name].update(reopen_traced_ms=round((perf_counter()-t)*1000,4),reopen_python_peak_bytes=peak,db_bytes=(d/name).stat().st_size);engines[name]=e
        def run(e):
            res=[e.query(g,budget=LIMIT,trace=False) for g in queries];assert [a['status'] for a in res]==expected
            return {'work':sum(a['work'] for a in res),'cache_hits':sum(a.get('cache_hit',False) for a in res)}
        arms={}
        for name in ('B','C'):
            e=engines[name];stats,r=timed(lambda:run(e));arms[name]=dict(stats,**r)
        warm=engines['C_cache'];t=perf_counter();r=run(warm);setup['C_cache']['prefill_ms']=round((perf_counter()-t)*1000,4);stats,r=timed(lambda:run(warm));arms['C_cache']=dict(stats,**r,serialized_cache_bytes=warm.cache_bytes)
        # Strong static repeated-query baseline: same result objects, same 64-entry and 2MB logical limits.
        memo=OrderedDict();memo_size=0
        from core import canon
        def memo_query(g):
            nonlocal memo_size
            k=canon(g)
            if k in memo:memo.move_to_end(k);return deepcopy(memo[k][0])
            r=engines['B'].query(g,budget=LIMIT,trace=False);size=len(canon(r).encode())
            while memo and (len(memo)>=64 or memo_size+size>2_000_000):memo_size-=memo.popitem(last=False)[1][1]
            if size<=2_000_000:memo[k]=(deepcopy(r),size);memo_size+=size
            return r
        def memo_run():
            rs=[memo_query(g) for g in queries];assert [x['status'] for x in rs]==expected
            return {'serialized_cache_bytes':memo_size}
        t=perf_counter();memo_run();setup['B_static_memo']={'prefill_ms':round((perf_counter()-t)*1000,4)};stats,r=timed(memo_run);arms['B_static_memo']=dict(stats,**r)
        def bfs_run():
            rows=[bfs(g) for g in queries];assert [a[0] for a in rows]==expected
            for g,(status,path) in zip(queries,rows):
                if status=='OK':assert path[0]==g[1] and path[-1]==g[2] and all((a,b) in arcs for a,b in zip(path,path[1:]))
            return {}
        stats,r=timed(bfs_run);arms['BFS_path']=stats
        # Observe warm cache invalidation on unrelated and related changes.
        a=warm.query(queries[0]);assert a['cache_hit'];warm.fact('other','note');assert warm.query(queries[0])['cache_hit'];before=len(warm.cache)
        edge=next((x,y) for x in nodes for y in nodes if (x,y) not in arcs);t=perf_counter();rid=warm.fact('edge',*edge);mutation_ms=(perf_counter()-t)*1000;assert not warm.cache;warm.revoke(rid)
        report['graph']={'vertices':len(nodes),'arcs':len(arcs),'queries':len(queries),'distinct_queries':len(set(map(tuple,queries))),'arms':arms,'setup':setup,'related_insert_ms':round(mutation_ms,4),'cache_entries_invalidated':before,'same_status':True}
        for e in engines.values():e.close()
        # Ranking: identical structural features/candidates/top-k; unique subject identity,
        # one missing or corrupted role. The exact subject index is a stronger known-field baseline.
        e=AdaptiveCore(d/'hdc',{'rel':['obj','obj']},cache_entries=0)
        rows=[('rel',f'entity{i}',f'attribute{i%31}') for i in range(512)];rids=[e.fact(*a) for a in rows];ids=rng.sample(range(512),100)
        hdc={}
        for mode in ('missing','corrupted'):
            gs=[['rel',rows[i][1],'?v' if mode=='missing' else 'attribute'+str((i+1)%31)] for i in ids]
            arm={}
            for method in ('hdc','jaccard'):
                def score():
                    out=[e.suggest(g,k=5,method=method,budget=512) for g in gs];assert all(x['examined']==512 and not x['authoritative'] for x in out)
                    return {'top1':sum(x['candidates'][0]['id']==rids[i] for x,i in zip(out,ids)),'top5':sum(rids[i] in {v['id'] for v in x['candidates']} for x,i in zip(out,ids))}
                stats,res=timed(score);arm[method]=dict(stats,**res)
            def exact_subject():
                out=[sorted(e.first[(g[0],g[1])]) for g in gs];return {'top1':sum(x==[rids[i]] for x,i in zip(out,ids)),'top5':sum(rids[i] in x for x,i in zip(out,ids))}
            stats,res=timed(exact_subject);arm['exact_known_subject']=dict(stats,**res);hdc[mode]=arm
        report['association']={'cells':512,'queries_per_mode':100,'k':5,'candidate_budget':512,'vector_bits':BITS,'raw_vector_bytes':512*BITS//8,'arms':hdc,'scope':'synthetic known subject; not natural-language semantics or truth'};e.close()
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
