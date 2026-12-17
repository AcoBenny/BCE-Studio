"""Equal workload, separate fresh processes, one thread; no real-model claim."""
import json,os,platform,resource,subprocess,sys,tempfile,time
from pathlib import Path
import numpy as np
from scale_fixture import build
import neural_generation as ng
import adaptive_decoder as ad
HERE=Path(__file__).resolve().parent
TINY=HERE.parent/'c15/tiny-mixed.bcebrain'
SHA='233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911'
WORK=[('ab',3),('a',8),('ab a',8)]
def proc_io():
    try:return {k:int(v) for k,v in (x.split(':') for x in Path('/proc/self/io').read_text().splitlines())}
    except OSError:return {}
def proc_memory():
    def fields(path):
        try:return {k:int(v.strip().split()[0]) for k,v in (line.split(':',1) for line in Path(path).read_text().splitlines() if ':' in line) if v.strip() and v.strip().split()[0].isdigit()}
        except OSError:return {}
    status=fields('/proc/self/status');smaps=fields('/proc/self/smaps_rollup')
    return dict(vm_hwm_kib=status.get('VmHWM'),vm_rss_end_kib=status.get('VmRSS'),rss_anon_end_kib=status.get('RssAnon'),
                private_end_kib=(smaps.get('Private_Clean',0)+smaps.get('Private_Dirty',0)) if smaps else None)
def worker(path,sha,route):
    start=time.perf_counter();cpu=time.process_time();io=proc_io()
    results=[]
    for prompt,limit in WORK:
        if route=='baseline':r=ng.generate(path,sha,prompt,limit,trace=True)
        else:r=ad.generate(path,sha,prompt,limit,trace=True,cache_bytes=0 if route=='low_memory' else ad.DEFAULT_CACHE if route=='forced_cache' else None)
        results.append(r)
    endio=proc_io()
    print(json.dumps(dict(route=route,results=results,wall_seconds=time.perf_counter()-start,cpu_seconds=time.process_time()-cpu,
        ru_maxrss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,**proc_memory(),
        process_io_delta={k:endio[k]-v for k,v in io.items() if k in endio})))
def main():
    report=dict(status='SYNTHETIC_COMPARISON_PASS',python=sys.version,numpy=np.__version__,platform=platform.platform(),workload=WORK,threshold=2e-5,tiers=[])
    with tempfile.TemporaryDirectory() as t:
        larger,receipt=build(t)
        for label,path,sha in [('tiny',TINY,SHA),('scale',larger,receipt['sha256'])]:
            runs=[]
            for route in ['baseline','low_memory','forced_cache','auto']:
                command=[sys.executable,str(Path(__file__).resolve()),'worker',str(path),sha,route]
                p=subprocess.run(command,capture_output=True,text=True,check=True,timeout=60,env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1'))
                runs.append(json.loads(p.stdout))
            for current in runs[1:]:
                count=0;worst=0.
                for ref,got in zip(runs[0]['results'],current['results']):
                    for key in ['selected_ids','generated_ids','text','stop_reason','kv_positions']:assert ref[key]==got[key],key
                    if ref['logits']:worst=max(worst,float(np.max(abs(np.asarray(ref['logits'])-np.asarray(got['logits'])))))
                    count+=len(ref['selected_ids'])
                    assert got['resources']['estimated_array_envelope_bytes']<=got['resources']['budget_bytes']
                assert worst<=2e-5
                current['comparison']=dict(exact_selected_ids=count,max_abs_logit_delta=worst)
            report['tiers'].append(dict(tier=label,artifact_sha256=sha,artifact_bytes=path.stat().st_size,runs=runs))
        # Low-budget pressure fixture: one-tile read-ahead, no fallback on rejection.
        try:ad.generate(larger,receipt['sha256'],'ab',3,budget=128*1024)
        except ad.ld.DecoderError:report['insufficient_budget_refused']=True
        else:raise AssertionError('budget unexpectedly admitted')
        constrained=ad.generate(larger,receipt['sha256'],'ab',3,budget=384*1024,cache_bytes=0,trace=True)
        reference=report['tiers'][1]['runs'][0]['results'][0]
        assert constrained['selected_ids']==reference['selected_ids']
        assert np.max(abs(np.asarray(constrained['logits'])-np.asarray(reference['logits'])))<=2e-5
        assert constrained['resources']['read_ahead_tiles']==1
        report['constrained']=constrained
        report['scale_receipt']=receipt
    (HERE/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    for tier in report['tiers']:
        print(tier['tier'],tier['artifact_bytes'])
        for r in tier['runs']:
            print(r['route'],r['wall_seconds'],r['cpu_seconds'],r['vm_hwm_kib'],sum(x['resources']['tensor_reads'] for x in r['results']),sum(x['resources']['tensor_bytes_read'] for x in r['results']),r.get('comparison'))
if __name__=='__main__':
    if len(sys.argv)>1:worker(*sys.argv[2:])
    else:main()
