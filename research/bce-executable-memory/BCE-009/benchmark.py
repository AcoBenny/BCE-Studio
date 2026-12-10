"""Matched task/OS caps, 3 cold/warm/mutation batches per arm.
BCE arms return cell provenance; direct baseline returns only status/tuples.
Startup/ingest/reopen recorded; peak RSS includes interpreter/native allocations.
"""
import sys,json,time,tempfile,statistics,resource,hashlib
from pathlib import Path
from limits import apply,launch

def child():
    caps=apply(*map(int,sys.argv[1:4]));req=json.load(sys.stdin)
    from workloads import fixtures,Direct
    from runtime import Runtime
    from adaptive import AdaptiveCore
    from core import canon
    arm,domain=req['arm'],req['domain'];schema,facts,rules,goals,add,drop=fixtures(domain);times=[];observations=[]
    for _ in range(3):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'data.db';oracle=Direct(domain,facts);base_t=time.perf_counter()
            if arm=='direct':e=Direct(domain,facts);ids={};ingest=(time.perf_counter()-base_t)*1000;reopen=None
            else:
                cls=Runtime if arm.startswith('runtime') else AdaptiveCore;options={'materialize_subsumed':arm=='runtime_materialized'} if cls is Runtime else {};e=cls(path,schema,cache_entries=128,cache_bytes=2_000_000,**options);ids={a:e.fact(*a) for a in facts}
                for h,b,g in rules:e.rule(h,b,g)
                e.close();ingest=(time.perf_counter()-base_t)*1000;t=time.perf_counter();e=cls(path,schema,cache_entries=128,cache_bytes=2_000_000,**options);reopen=(time.perf_counter()-t)*1000
            batch={};obs={}
            def run(label):
                expected=[oracle.query(g) for g in goals];t=time.perf_counter();rows=[];work=hits=subsumed=proof=0;solvers={}
                for g in goals:
                    if arm=='direct':rows.append(e.query(g));continue
                    r=e.query(g,budget=1_000_000,trace=False);rows.append([r['status'],sorted([list(a) for a in r['matches']])]);work+=r['work'];hits+=int(r['cache_hit']);subsumed+=int(r.get('solver')=='table_subsumption');proof+=len(r['proof']);sol=r.get('solver','horn');solvers[sol]=solvers.get(sol,0)+1
                ms=(time.perf_counter()-t)*1000;assert rows==expected,(arm,domain,label,[(g,a,b) for g,a,b in zip(goals,rows,expected) if a!=b][:3])
                batch[label]=ms;obs[label]={'query_count':len(goals),'result_digest':hashlib.sha256(canon(rows).encode()).hexdigest(),'work':work if arm!='direct' else None,'hits':hits if arm!='direct' else None,'subsumed':subsumed if arm!='direct' else None,'proof_rows':proof if arm!='direct' else None,'solvers':solvers}
            run('cold');run('warm')
            oracle.revoke(drop);oracle.add(add);t=time.perf_counter()
            if arm=='direct':e.revoke(drop);e.add(add)
            else:e.revoke(ids[drop]);e.fact(*add)
            batch['mutation']=(time.perf_counter()-t)*1000;run('after_update')
            batch.update(ingest=ingest,reopen=reopen)
            if arm!='direct':obs['cache_metrics']=dict(e.metrics);obs['db_bytes']=path.stat().st_size;e.close()
            observations.append(obs);times.append(batch)
    assert all(x==observations[0] for x in observations)
    u=resource.getrusage(resource.RUSAGE_SELF)
    return {'status':'OK','arm':arm,'domain':domain,'facts':len(facts),'rules':len(rules),'goals':len(goals),'observations':observations[0],'times_ms':times,'median_ms':{k:round(statistics.median(x[k] for x in times),4) if times[0][k] is not None else None for k in times[0]},'rss_peak_kib':u.ru_maxrss,'cpu_s':u.ru_utime+u.ru_stime,'limits':caps}

def main():
    results=[]
    for domain in ('software','access','circuits'):
        arms=[]
        for arm in ('baseline_c','runtime','direct'):
            r=launch('benchmark.py',{'domain':domain,'arm':arm},as_bytes=768*1024**2,cpu_s=25,wall_s=30,output_bytes=1024**2)
            if r.get('status')!='OK':raise RuntimeError((domain,arm,r))
            arms.append(r)
            print(domain,arm,r['median_ms'],file=sys.stderr,flush=True)
        for phase in ('cold','warm','after_update'):
            assert len({r['observations'][phase]['result_digest'] for r in arms})==1
        results.extend(arms)
    print(json.dumps({'status':'OK','repeats':3,'seed':90092,'equal_os_caps':True,'arms':results},indent=2))
if __name__=='__main__':
    if len(sys.argv)>1:print(json.dumps(child()))
    else:main()
