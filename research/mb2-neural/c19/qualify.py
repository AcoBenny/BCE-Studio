"""New C19 differential workload only; inherited suite is not replayed."""
import json, tempfile, time, resource, sys
from pathlib import Path
from unittest.mock import patch
from test_hybrid import ENGINE,SOURCE,PROGRAM,BRAIN,BSHA,he,pc
def timed(fn):
    w=time.perf_counter();c=time.process_time();result=fn()
    return result,{'wall_seconds':time.perf_counter()-w,'cpu_seconds':time.process_time()-c}
def main():
    report={'scope':'synthetic finite and tiny mixed Brain only','semantic_truth':None,'python':sys.version,'platform':sys.platform}
    with tempfile.TemporaryDirectory() as d:
        db=Path(d)/'reg.sqlite'
        with he.Registry(db) as r:
            _,activation=timed(lambda:r.activate('finite',SOURCE,he.FINITE_SOURCE,PROGRAM,he.FINITE_PROGRAM))
            # New mixed eligible/ineligible workload, not exhaustive C18 requalification.
            points=[(g,x) for g in range(8) for x in (3,17,25,39,61)]+[(8,0),(0,64)]
            def finite_direct():
                s=pc.validate_source(pc.load(SOURCE,he.FINITE_SOURCE))
                return [pc.forward(s,g,x) if pc.in_scope(s['groups'],s['max_x'],g,x) else None for g,x in points]
            base,dt=timed(finite_direct)
            rows,ht=timed(lambda:[r.finite(he.FINITE_SOURCE,g,x) for g,x in points])
            assert base==[x.get('hypothesis') for x in rows]
            report['finite']=dict(tasks=len(points),agreement=len(points),covered=sum(x['route']=='COGNITIVE_C18' for x in rows),unknown=sum(x['route']=='UNKNOWN' for x in rows),direct=dt,hybrid=ht,activation=activation,program_bytes=PROGRAM.stat().st_size,source_bytes=SOURCE.stat().st_size)
            _,activation=timed(lambda:r.activate('text',BRAIN,BSHA))
            requests=[('ab',3),('a',2),('ab',3),('a',2),('ab',3),('a',2),('ab',3),('a',2)]
            reference,dt=timed(lambda:[he.direct_text(BRAIN,BSHA,p,n,he.ad.DEFAULT_BUDGET) for p,n in requests])
            with patch.object(he,'direct_text',wraps=he.direct_text) as direct:
                rows,ht=timed(lambda:[r.text(BSHA,p,n,BRAIN) for p,n in requests]);calls=direct.call_count
            assert reference==[x['result'] for x in rows]
            assert calls==4
            report['text']=dict(tasks=len(requests),agreement=len(requests),direct_calls=8,hybrid_neural_calls=calls,exact_hits=sum(x['route']=='EXACT_NEURAL_REUSE' for x in rows),routes=[x['route'] for x in rows],direct=dt,hybrid=ht,activation=activation,source_bytes=BRAIN.stat().st_size,budget_bytes=he.ad.DEFAULT_BUDGET)
        with he.Registry(db) as r:
            rows,st=timed(lambda:[r.text(BSHA,p,n) for p,n in requests])
            assert reference==[x['result'] for x in rows] and all(x['route']=='EXACT_NEURAL_REUSE' for x in rows)
            report['text']['source_free_after_restart']=st
            report['registry']=r.status()
        report['registry_bytes']=db.stat().st_size
    report['process_peak_rss_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    report['rss_scope']='entire Linux process including NumPy, both baselines, SQLite, tests imported; not per-route'
    report['storage_scope']='final registry file including indexes/evidence; excludes transient rollback journal and OS page cache'
    report['prior_qualification']='C9–C18 unchanged; no exhaustive replay'
    print(json.dumps(report,indent=2,sort_keys=True))
if __name__=='__main__':main()
