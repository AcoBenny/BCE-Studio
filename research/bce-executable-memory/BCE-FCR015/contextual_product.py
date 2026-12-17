"""C11 packaged Studio contextual route and bounded offline Lenovo report.
No automatic fallback on refusal; no teacher, downloads, truth or graph writes.
"""
import hashlib, json, math, os, platform, shutil, subprocess, sys, tempfile, time
from pathlib import Path

SHA='ed993f4bc67aa3dd8131ac7c3e5f03296fc622da01dabe20703d4b215cb91d20'
SIZE=60186815
NAME='BCE-C9-contextual-int8.zip'
MODEL_DIR='contextual'
NUMPY='2.2.6'

def require(ok,reason):
    if not ok:raise ValueError(reason)
def hashfile(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def artifact(root):
    p=Path(root)/MODEL_DIR/NAME
    require(p.is_file() and p.stat().st_size==SIZE,'bundled C9 artifact missing or size mismatch')
    return p
def verify_artifact(root):
    p=artifact(root);require(hashfile(p)==SHA,'bundled C9 checksum mismatch');return p
def engine_version():
    import numpy as np
    # Build uses the C10-qualified version, not an arbitrary NumPy.
    if getattr(sys,'frozen',False):require(np.__version__==NUMPY,'packaged NumPy version')
    return np.__version__
def execute(root,route,packets,stage_root=None):
    require(route in ('C10','C9'),'explicit route required')
    require(type(packets) is list and 1<=len(packets)<=128,'packet count')
    require(all(type(p) is dict and set(p)=={'text'} and type(p['text']) is str for p in packets),'packet fields')
    p=artifact(root);version=engine_version()
    if route=='C10':
        import adaptive_contextual as ac
        result=ac.run(p,packets,SHA,stage_root=stage_root)
    else:
        import contextual_operator as rt
        a=rt.Archive(p,SHA)
        try:result=dict(results=[rt.execute(a,x) for x in packets])
        finally:a.close()
    require(len(result['results'])==len(packets) and all(x['truth'] is None and x['artifact_sha256']==SHA for x in result['results']),'context result custody')
    return dict(result,route=route,numpy=version,semantic_status='HOLD_C9_UNCHANGED')

def fixture(root):
    p=Path(root)/MODEL_DIR/'qualification.json'
    require(p.is_file() and p.stat().st_size<=16384,'fixture missing or oversized')
    data=json.loads(p.read_bytes())
    require(data['schema']=='C11-PACKAGE-1' and data['artifact_sha256']==SHA and len(data['packets'])==len(data['expected'])==4,'fixture identity')
    return data
def compare(actual,expected):
    require(len(actual)==len(expected),'result count')
    maximum=0.
    for a,b in zip(actual,expected):
        for k in ('status','classification','truth','artifact_sha256','token_ids'):
            require(a.get(k)==b.get(k),'C9 parity: '+k)
        if 'logits' in b:
            x=a.get('logits');y=b['logits']
            require(isinstance(x,list) and len(x)==len(y)==2 and all(math.isfinite(z) for z in x),'logits shape/finiteness')
            maximum=max(maximum,*(abs(i-j) for i,j in zip(x,y)))
        else:require('logits' not in a,'unsupported logits')
    require(maximum<=.001,'C9 logit drift')
    return maximum

def process_metrics():
    # Reuse FCR015 native Windows working-set/IO/system counters.
    import legion
    m=legion.metrics()
    if os.name=='nt':
        return {k:m[k] for k in ('peakWorkingSet','workingSet','privateBytes','faults','readOps','writeOps','readTransfer','writeTransfer','totalPhys','availPhys','loadPercent')}
    return {k:m[k] for k in ('VmRSS','VmHWM','RssAnon','RssFile','read_bytes','write_bytes','rchar','wchar') if k in m}

def atomic_json(path,obj):
    path=Path(path);tmp=path.with_suffix('.tmp')
    with tmp.open('x',encoding='utf-8') as f:
        json.dump(obj,f,indent=2,allow_nan=False);f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)

def worker(root,route,out,stage_root):
    # Fresh process for every route; counters include import + verified startup.
    data=fixture(root);pre=process_metrics();wall=time.perf_counter();cpu=time.process_time()
    result=execute(root,route,data['packets'],stage_root=stage_root)
    post=process_metrics()
    delta={k:post[k]-pre[k] for k in ('readOps','writeOps','readTransfer','writeTransfer','read_bytes','write_bytes','rchar','wchar') if k in post and k in pre}
    drift=compare(result['results'],data['expected'])
    receipt=dict(status='PASS',route=route,numpy=result['numpy'],artifact_sha256=SHA,
        max_abs_logit_drift=drift,wall_seconds=time.perf_counter()-wall,cpu_seconds=time.process_time()-cpu,
        process_before=pre,process_after=post,process_io_delta=delta,
        free_disk_bytes=shutil.disk_usage(stage_root).free,metrics=result.get('metrics',{}),
        results=result['results'])
    atomic_json(out,receipt)
    return 0

def qualify(root,entry,report_dir,physical=False):
    """Fixed four-request package gate, optional second C10 fresh process.
    No OS cache flush; first/subsequent labels are observations, not cold SSD.
    """
    root=Path(root);home=Path(report_dir);home.mkdir(parents=True,exist_ok=True)
    # Unique session, no overwrite of user's report or profile.
    folder=Path(tempfile.mkdtemp(prefix='C11-',dir=home));report=folder/'REPORT_SHARE.json'
    out=dict(schema='BCE-C11-REPORT-1',status='RUNNING',artifact_sha256=SHA,
        system=platform.system(),release=platform.release(),arch=platform.machine(),
        processor=platform.processor(),logical_cpu=os.cpu_count(),physical_requested=physical,
        measurement_scope='process working set/CPU/logical IO; not device SSD writes, VRAM or hard RAM cap; OS cache uncontrolled',
        semantic_status='HOLD_C9_UNCHANGED',phases=[])
    atomic_json(report,out)
    try:
        verify_artifact(root);data=fixture(root)
        env=dict(os.environ,OPENBLAS_NUM_THREADS='2',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',
                 HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONNOUSERSITE='1')
        with tempfile.TemporaryDirectory(prefix='staging-',dir=folder) as stage:
            for i,route in enumerate(['C10','C9']+(['C10'] if physical else [])):
                target=folder/f'phase-{i}.json';start=time.perf_counter()
                cmd=[*entry,'--c11-worker',route,str(target),stage]
                r=subprocess.run(cmd,cwd=root,env=env,capture_output=True,timeout=180)
                require(r.returncode==0 and target.is_file(),'worker failed: '+route)
                part=json.loads(target.read_bytes())
                require(part['route']==route and part['status']=='PASS' and part['artifact_sha256']==SHA,'worker receipt')
                compare(part.pop('results'),data['expected'])
                require(not list(Path(stage).iterdir()),'temporary stage not cleaned')
                if route=='C10':
                    require(part['metrics']['reused']==1 and part['metrics']['estimated_scratch_peak']<=part['metrics']['budget'],'C10 reuse/budget')
                part['process_elapsed_seconds']=time.perf_counter()-start;out['phases'].append(part)
                atomic_json(report,out)
        out['status']='PASS'
    except Exception as e:
        out.update(status='FAIL',error=type(e).__name__,reason=str(e)[:200])
    finally:atomic_json(report,out)
    print('C11',out['status'],'Report:',report,flush=True)
    return 0 if out['status']=='PASS' else 1
