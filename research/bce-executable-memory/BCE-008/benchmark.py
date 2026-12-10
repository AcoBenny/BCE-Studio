"""Matched in-process warm DB benchmark; cold-plan arm disables learning.
Not a measure of native Rust, GPU, or semantic intelligence."""
from genesis import Engine,F
import random,tempfile,time,statistics,tracemalloc,json,sys
from pathlib import Path
rng=random.Random(8009)
cases=[(rng.randrange(-1000,1001),rng.randrange(1,101)) for _ in range(500)]
with tempfile.TemporaryDirectory() as d:
    engines={}
    for name in ('planner','macro'):
        e=Engine(Path(d)/f'{name}.db');e.register('I',['U','R'],'div');e.register('P',['U','I'],'mul');engines[name]=e
    def run(e,learn):
        rows=[e.query('P',{'U':(u,'V'),'R':(r,'ohm')},learn=learn) for u,r in cases]
        assert all(x['status']=='OK' for x in rows)
        return [F(x['value']) for x in rows],sum(x['work'] for x in rows),sum(x['cache_hit'] for x in rows)
    expected=[F(u*u,r) for u,r in cases]
    engines['macro'].query('P',{'U':(24,'V'),'R':(6,'ohm')})
    report={'cases_per_arm':len(cases),'rounds':5,'python':sys.version.split()[0],'setup_excluded':True,'arms':{}}
    for name in ('native','planner','macro'):
        fun=(lambda:([F(u*u,r) for u,r in cases],None,None)) if name=='native' else (lambda:run(engines[name],False))
        times=[]
        for _ in range(5):
            t=time.perf_counter(); vals,work,hits=fun();times.append((time.perf_counter()-t)*1000);assert vals==expected
        tracemalloc.start();vals,work,hits=fun();_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();assert vals==expected
        report['arms'][name]={'median_ms':round(statistics.median(times),4),'all_ms':[round(t,4) for t in times],'work':work,'cache_hits':hits,'python_peak_alloc_bytes':peak}
    for e in engines.values():e.close()
    report['db_bytes']={name:(Path(d)/f'{name}.db').stat().st_size for name in engines}
    print(json.dumps(report,indent=2))
