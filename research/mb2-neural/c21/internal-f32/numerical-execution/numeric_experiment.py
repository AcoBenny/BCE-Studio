"""Bounded internal numerical alternatives. No production modification or native re-execution."""
import argparse,hashlib,json,math,os,resource,shutil,subprocess,sys,tempfile,time
from pathlib import Path
import numpy as np
BRAIN='2d11b4f9070fd2ab0093015424e5c745b3988a066e5143ae214509c1d1ac0875'
SOURCE='047bf46455a544931cff6fef14d7910154c56afbc23ab1c5e56a72e69912c04b'
RUNTIME='6b8daf723049d570a7a8c658351a3936d350427d889bf28b2832e6838ef0b2dc'
TOL=2e-5
MODES=('baseline','fixed_f32','wide_f64')
def req(v,msg):
    if not v:raise ValueError(msg)
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def replace_exact(s,old,new,n=1):
    req(s.count(old)==n,'source mismatch '+old);return s.replace(old,new)
# Same bounded shape-based algorithm regardless of model, dimensions or prompt.
# Explicit ordered reductions, no BLAS dispatch or reassociation. Transcendentals retain NumPy.
KERNEL='''
def ordered_dot(a,b):
    if a.ndim==1 and b.ndim==2:return ordered_dot(b.T,a)
    require(a.ndim==2 and b.ndim==1 and a.shape[1]==b.shape[0],"numeric shape")
    accum=np.zeros(a.shape[0],dtype=NUMERIC_ACC)
    for i in range(a.shape[1]):
        prod=np.multiply(a[:,i],b[i],dtype=NUMERIC_ACC)
        np.add(accum,prod,out=accum)
    return finite(accum.astype(np.float32))
def ordered_sum(x):
    out=NUMERIC_ACC(0)
    for v in x.flat:out=NUMERIC_ACC(out+NUMERIC_ACC(v))
    return out
def ordered_softmax(score):
    ex=np.exp(score.astype(NUMERIC_ACC)-NUMERIC_ACC(score.max()))
    return finite((ex/ordered_sum(ex)).astype(np.float32))
'''
def patch_runtime(path,mode):
    if mode=='baseline':return
    p=path/'llama_decoder.py';s=p.read_text()
    s=replace_exact(s,'def rms(x,w,eps,*,unweighted_sink=None):','NUMERIC_ACC=np.'+('float32' if mode=='fixed_f32' else 'float64')+'\n'+KERNEL+'\ndef rms(x,w,eps,*,unweighted_sink=None):')
    s=replace_exact(s,'raw=x/np.sqrt(np.mean(x*x)+eps)','wide=x.astype(NUMERIC_ACC);mean=ordered_sum(wide*wide)/NUMERIC_ACC(x.size)\n    raw=(wide/np.sqrt(mean+NUMERIC_ACC(eps))).astype(np.float32)')
    s=replace_exact(s,'self.rows(name,i,j-i)@x','ordered_dot(self.rows(name,i,j-i),x)')
    s=replace_exact(s,'self.k[l,:pos+1,i]@q[h]','ordered_dot(self.k[l,:pos+1,i],q[h])')
    s=replace_exact(s,'pr=np.exp(score-score.max());pr/=pr.sum()','pr=ordered_softmax(score)')
    s=replace_exact(s,'pr@self.v[l,:pos+1,i]','ordered_dot(pr,self.v[l,:pos+1,i])')
    p.write_text(s)
    p=path/'adaptive_decoder.py';s=p.read_text()
    s=replace_exact(s,'cached@x','ld.ordered_dot(cached,x)')
    s=replace_exact(s,'tile@x','ld.ordered_dot(tile,x)');p.write_text(s)
def load_trace(p):
    rows=[json.loads(line) for line in p.read_text().splitlines()]
    req(len(rows)==62 and rows[0]['event']=='header' and rows[0]['status']=='INTERNAL_NOT_CERTIFIED' and rows[-1]=={'event':'end','status':'INTERNAL_NOT_CERTIFIED'},'trace header')
    ids=rows[0]['ids'];req(len(ids)==10 and rows[0]['physical_context']==256,'trace profile')
    kq={};log={};slots={}
    for z in rows[1:-1]:
        t=z['pos'];req(type(t) is int and 0<=t<len(ids),'position')
        v=np.frombuffer(bytes.fromhex(z['f32le']),'<f4');req(np.isfinite(v).all(),'trace finite')
        if z['event']=='kq':
            l=z['layer'];q=z['slots'];req(type(l) is int and 0<=l<5 and (t,l) not in kq and len(v)==8*(t+1),'KQ shape')
            req(len(q)==t+1 and len(set(q))==len(q) and all(0<=j<256 for j in q),'slots')
            if t not in slots:slots[t]=q
            req(slots[t]==q,'slot disagreement');kq[t,l]=v.reshape(8,t+1)
        elif z['event']=='logits':
            req(t not in log and len(v)==512 and z['top3']==np.argsort(-v,kind='stable')[:3].tolist(),'logits shape/rank');log[t]=v
        else:raise ValueError('unknown trace')
    req(len(log)==10 and len(kq)==50 and all(slots[i][:-1]==slots[i-1] for i in range(1,10)),'coverage')
    return ids,kq,log
def error(a,b):return float(np.max(np.abs(np.asarray(a,dtype=np.float64)-np.asarray(b,dtype=np.float64))))
def generic(ld,mode):
    # Fixed independent arithmetic fixtures, not fitted to any trained model.
    rng=np.random.default_rng(20261219)
    fixtures=[]
    for n in (1,7,8,31,64,129,257):
        a=rng.uniform(-1,1,(5,n)).astype(np.float32);b=rng.uniform(-1,1,n).astype(np.float32)
        fixtures.append((a,b,'random'))
        c=np.tile(np.array([1e4,0.125,-1e4,0.25],dtype=np.float32),math.ceil(n/4))[:n]
        fixtures.append((np.stack([c,-c,c[::-1],-c[::-1],np.ones(n,np.float32)]),np.ones(n,np.float32),'cancellation'))
    rows=[]
    for a,b,tag in fixtures:
        ref=np.array([math.fsum(float(x)*float(y) for x,y in zip(row,b)) for row in a],np.float64)
        got=a@b if mode=='baseline' else ld.ordered_dot(a,b)
        rev=b@a.T if mode=='baseline' else ld.ordered_dot(b,a.T)
        req(np.isfinite(got).all(),'finite')
        rows.append(dict(width=len(b),kind=tag,error=error(got,ref),transpose_error=error(rev,ref),round_to_f32_exact=bool(np.array_equal(got,ref.astype(np.float32)))))
    return rows
def worker(a):
    import llama_decoder as ld,adaptive_decoder as ad
    from operation_report import runtime_digest
    req(sha(a.brain)==BRAIN,'Brain identity')
    ids,kq,log=load_trace(a.trace);mode=a.mode
    rt=runtime_digest()
    if mode=='baseline':req(rt==RUNTIME,'baseline runtime')
    # Baseline timed only for a matched resource comparison, no redundant historical stage replay.
    t=time.perf_counter();cpu=time.process_time();max_kq=0.;max_log=0.;fails=[];logfail=0;top=True;kv=True
    with ld.Decoder(a.brain,BRAIN) as d:
        req(d.tokenizer.encode('A cat @ home')==ids,'case identity')
        for pos,token in enumerate(ids):
            def obs(p,l,name,v):
                nonlocal max_kq
                if not name.startswith('kq:'):return
                h=int(name.split(':')[1]);e=error(v,kq[p,l][h]);max_kq=max(max_kq,e)
                if e>=TOL:fails.append([p,l,h,e])
            got=d.step(token,stage_sink=obs if mode!='baseline' else None)
            e=error(got,log[pos]);max_log=max(max_log,e);logfail+=int(e>=TOL);top &= bool(np.array_equal(np.argsort(-got,kind='stable')[:3],np.argsort(-log[pos],kind='stable')[:3]))
        metrics=d.metrics();kv=d.position==len(ids)
    kv=kv and d.k is None and d.v is None
    wall=time.perf_counter()-t;cput=time.process_time()-cpu
    # Matched no-observer timing separate from trace comparison (three small passes).
    durations=[]
    for _ in range(3):
        start=time.perf_counter()
        with ld.Decoder(a.brain,BRAIN) as d:
            for tok in ids:d.step(tok)
        durations.append(time.perf_counter()-start)
    out=dict(mode=mode,runtime_digest=rt,max_logit_abs=max_log,logit_fail_records=logfail,top3_exact=top,kv_released=kv,metrics=metrics,trace_wall_seconds=wall,trace_cpu_seconds=cput,matched_seconds=durations,median_seconds=float(np.median(durations)),generic=generic(ld,mode),peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    if mode!='baseline':out.update(max_kq_abs=max_kq,kq_head_failures=len(fails),kq_head_records=400,strict_pass=not fails and logfail==0 and top,first_failure=fails[0] if fails else None)
    # Verify C17 shared route only for an actually eligible strict candidate.
    if mode!='baseline' and out['strict_pass']:
        ds=[]
        with ld.Decoder(a.brain,BRAIN) as d,ad.AdaptiveDecoder(a.brain,BRAIN,prompt='A cat @ home',limit=8) as q:
            for tok in ids:ds.append(error(d.step(tok),q.step(tok)))
            out['c17_metrics']=q.metrics()
        out['c15_c17_max_delta']=max(ds);out['c17_equivalent']=max(ds)==0
    req(sha(a.brain)==BRAIN,'Brain modified')
    print(json.dumps(out))
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--worker',action='store_true');p.add_argument('--mode',choices=MODES)
    for n in ('runtime','source','brain','trace','prior'):p.add_argument(n,type=Path)
    a=p.parse_args()
    if a.worker:worker(a);return
    req(sha(a.brain)==BRAIN and sha(a.source)==SOURCE,'identity')
    prior=json.loads(a.prior.read_text());req(prior['runtime_digest']==RUNTIME and prior['tolerance']==TOL and len(prior['kq_over_threshold'])==27,'historic evidence')
    modes=[]
    with tempfile.TemporaryDirectory(prefix='numeric-') as tmp:
        for mode in MODES:
            target=Path(tmp)/mode;shutil.copytree(a.runtime,target,ignore=shutil.ignore_patterns('__pycache__'));patch_runtime(target,mode)
            env=dict(os.environ,PYTHONPATH=str(target),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
            args=[sys.executable,str(Path(__file__).resolve()),'--worker','--mode',mode]+[str(getattr(a,n).resolve()) for n in ('runtime','source','brain','trace','prior')]
            cp=subprocess.run(args,env=env,check=True,capture_output=True,text=True,timeout=120)
            modes.append(json.loads(cp.stdout))
    baseline=modes[0];req(baseline['max_logit_abs']==prior['max_logit_abs'] and baseline['top3_exact'],'baseline logit evidence')
    baseline.update(max_kq_abs=prior['max_kq_abs'],kq_head_failures=len(prior['kq_over_threshold']),kq_head_records=400,strict_pass=False,kq_evidence='REUSED')
    for v in modes:
        v['time_ratio_to_baseline']=v['median_seconds']/baseline['median_seconds']
        v['generic_max_error']=max(z['error'] for z in v['generic'])
    result=dict(scope='INTERNAL_NUMERIC_ALTERNATIVES_NOT_CERTIFIED',tolerance=TOL,source_sha256=SOURCE,brain_sha256=BRAIN,existing_runtime_digest=RUNTIME,numpy=np.__version__,platform=sys.platform,native_trace_sha256=sha(a.trace),native_reexecutions=0,native_positions=10,logit_values=5120,kq_values=2200,variants=modes,original_source_unchanged=sha(a.source)==SOURCE,original_brain_unchanged=sha(a.brain)==BRAIN)
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
