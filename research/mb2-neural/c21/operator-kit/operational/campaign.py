"""Private, separately authorized Linux O3 campaign. Never retries or certifies.
Whole campaign monotonic deadline; one deadline per paired case incl comparator.
"""
import argparse, hashlib, json, os, shutil, signal, stat, subprocess, sys, time
from pathlib import Path
import authority as a
sys.dont_write_bytecode=True
MAX_OUTPUT=96*1024*1024
MEMORY=512*1024*1024
class Deadline:
    def __init__(self,total=1800,per=300,clock=time.monotonic):
        a.need(0<total<=1800 and 0<per<=300,'deadline bounds')
        self.clock=clock;self.end=clock()+total;self.per=per;self.case_end=self.end
    def begin(self):self.case_end=min(self.end,self.clock()+self.per);self.remaining()
    def remaining(self):
        n=min(self.end,self.case_end)-self.clock();a.need(n>0,'deadline exhausted');return n
def hidden_cases(manifest):
    a.need(isinstance(manifest,dict) and set(manifest)=={'schema','valid','invalid','teacher'} and manifest['schema']=='BCE_O3_HIDDEN_V1','hidden schema')
    valid,invalid,teacher=(manifest[k] for k in ('valid','invalid','teacher'))
    a.need(all(isinstance(x,list) for x in (valid,invalid,teacher)) and (len(valid),len(invalid),len(teacher))==(12,8,4),'mandatory hidden counts')
    cats={'ordinary':0,'rare':0,'context':0};lengths=set();rare=set();rows=[];seen=set()
    for kind,items in [('V',valid),('N',invalid)]:
        for i,x in enumerate(items,1):
            a.need(isinstance(x,dict) and set(x)=={'input_hex','cap','category','encoded_length','fallback_ids'},'hidden prompt schema')
            prompt=x['input_hex'];cap=x['cap'];cat=x['category'];length=x['encoded_length'];fallback=x['fallback_ids']
            a.need(type(length)is int and 0<=length<=2048 and isinstance(fallback,list) and all(type(v)is int and 0<=v<512 for v in fallback),'signed tokenizer evidence schema')
            a.need(prompt not in seen,'duplicate hidden prompt');seen.add(prompt)
            if kind=='V':
                a.need(cat in cats and 1<=length<=128,'valid category');cats[cat]+=1
                if cat=='context':lengths.add(length)
                if cat=='rare':rare.update(fallback)
            else:a.need(cat=='invalid','invalid category')
            for suffix,case in [('T',dict(mode='tokenizer',input_hex=prompt)),('G',dict(mode='generate',input_hex=prompt,cap=cap,cancel_at=-1))]:
                a.request(case);rows.append((f'H-{kind}{i:02}-{suffix}',case))
    a.need(set(cats.values())=={4} and {127,128}.issubset(lengths) and len(rare)>=2,'hidden category coverage')
    schedules=set()
    for i,ids in enumerate(teacher,1):
        a.need(isinstance(ids,list) and 4<=len(ids)<=128,'teacher length')
        for mode in ('trace','trace-off','prefix'):
            case=dict(mode=mode,ids=ids);a.request(case);rows.append((f'H-TEACH{i:02}-{mode}',case))
        a.need(tuple(ids) not in schedules,'duplicate teacher');schedules.add(tuple(ids))
    return rows
def plan(root,auth):
    public=a.read(a.ROOT/'evaluator-freeze/PUBLIC-SUITE.json')
    a.need(a.sha(public)==a.PUBLIC,'public suite identity')
    pub=a.parse(public)['cases'];rows=[(r['id'],r['case']) for r in pub]
    a.need(len(rows)==38 and all(a.sha(a.canonical(r['case']))==r['case_sha256'] for r in pub),'public case identities')
    raw=a.bound(root,auth,'hidden-manifest.json');hidden=a.parse(raw)
    a.need(raw==a.canonical(hidden),'canonical hidden bytes')
    salt=a.bound(root,auth,'hidden-salt.bin',4096);a.need(len(salt)>=16 and a.sha(salt+raw)==auth.get('held_out_commitment'),'salted hidden commitment')
    # The independently reviewed tokenizer receipt must bind the same manifest.
    token_evidence=a.parse(a.bound(root,auth,'hidden-tokenizer-evidence.json'))
    a.need(token_evidence.get('manifest_sha256')==a.sha(raw) and token_evidence.get('categories_verified') is True and token_evidence.get('teacher_coverage_reviewed') is True and token_evidence.get('evaluator_id')==auth['evaluator_id'],'hidden tokenizer/teacher review binding')
    rows+=hidden_cases(hidden);a.need(len(rows)==90 and len({n for n,_ in rows})==90,'entire campaign coverage')
    return rows
def write(path,data):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:f.write(data)
def digest_file(path,limit=MAX_OUTPUT,allow_empty=False):
    st=path.lstat();a.need(stat.S_ISREG(st.st_mode) and not path.is_symlink() and st.st_size<=limit and (allow_empty or st.st_size>0),'output file bound')
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(args,deadline,out,err,stdin=None,pass_fds=(),cap=MAX_OUTPUT):
    import resource
    seconds=deadline.remaining();started=time.monotonic();before=resource.getrusage(resource.RUSAGE_CHILDREN)
    def limits():
        resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_CPU,(max(1,int(seconds)+1),max(1,int(seconds)+1)))
        resource.setrlimit(resource.RLIMIT_AS,(MEMORY,MEMORY));resource.setrlimit(resource.RLIMIT_FSIZE,(cap,cap))
    env={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','NUMEXPR_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
    with out.open('xb') as stdout,err.open('xb') as stderr:
        p=subprocess.Popen([str(x) for x in args],stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,stdout=stdout,stderr=stderr,env=env,pass_fds=pass_fds,start_new_session=True,preexec_fn=limits)
        try:
            p.communicate(input=stdin,timeout=deadline.remaining());a.need(p.returncode==0,'child refused')
            deadline.remaining()
        except BaseException:
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            p.wait();raise
        finally:
            # No lingering same-group descendants. Trusted reviewed children must not detach.
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:pass
    a.need(out.stat().st_size<=cap and err.stat().st_size<=cap,'output cap')
    after=resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(elapsed_seconds=round(time.monotonic()-started,6),cpu_seconds=round(after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime,6),cumulative_child_peak_rss_kib=after.ru_maxrss,stdout_bytes=out.stat().st_size,stderr_bytes=err.stat().st_size)
def binding(fraw,case,auth_digest,ev,reference,ref_log,candidate,receipt,comparison):
    return dict(status='HOLD_REFERENCE',authority_sha256=auth_digest,freeze_sha256=a.sha(fraw),case_sha256=a.sha(a.canonical(case)),
                evidence_sha256=ev,reference_sha256=reference,reference_log_sha256=ref_log,bce_sha256=candidate,bce_receipt_sha256=receipt,
                comparison_sha256=comparison,independence_certified=False)
def main():
    p=argparse.ArgumentParser(description=__doc__);a.cli(p);args=p.parse_args();deadline=Deadline();attempt=None
    try:
        a.need(sys.platform=='linux','Linux paired campaign only; Windows native route is separate')
        root,auth=a.load_args(args,'O3_ONE_OFFLINE_CPU_CAMPAIGN',deadline.remaining);ev=a.common(root,auth)
        a.need(auth.get('explicit_evaluation_authorized') is True and auth.get('total_seconds')==1800 and auth.get('case_seconds')==300,'exact campaign budget/authority')
        # Import review-bound reference scripts only in the independently reviewed checkout.
        sys.path.insert(0,str(a.ROOT/'reference-capture'));sys.path.insert(0,str(a.ROOT/'canonical-evaluation'));sys.path.insert(0,str(a.ROOT/'operator-kit'))
        import evaluator_launch as gate
        import capture_bce as b
        from operator_kit import available_memory
        ram=available_memory();a.need(ram is not None and ram>=2*MEMORY and shutil.disk_usage(root).free>=256*1024*1024,'host headroom')
        cases=plan(root,auth);freezes=[]
        for i,(name,case) in enumerate(cases):
            fraw=a.bound(root,auth,f'freeze-{i:03}.json',65536);f=a.parse(fraw)
            a.freeze(f,case,auth,ev);b.freeze(f,case);freezes.append((fraw,f))
        # Freeze identity must be constant across the entire campaign.
        identity=lambda f:{k:v for k,v in f.items() if k not in ('case_sha256','mode')}
        a.need(all(identity(f)==identity(freezes[0][1]) for _,f in freezes),'campaign freeze drift')
        f=freezes[0][1]
        git=Path(shutil.which('git') or '').resolve();a.need(a.sha(a.read(git,128*1024*1024))==auth.get('git_sha256'),'Git identity')
        def git_read(*args):
            reply=subprocess.run([str(git),'-C',str(a.ROOT),*args],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=deadline.remaining(),check=False,env={'PATH':'/usr/bin:/bin','LANG':'C','GIT_OPTIONAL_LOCKS':'0'})
            a.need(reply.returncode==0 and len(reply.stdout)<=65536,'checkout identity');return reply.stdout
        a.need(git_read('rev-parse','HEAD').decode().strip()==f['bce_commit'] and not git_read('status','--porcelain','--untracked-files=normal'),'exact clean BCE checkout')
        a.need(f['binary_sha256']==auth['files'].get('reference.bin') and f['bce_brain_sha256']==auth['files'].get('brain.bin') and auth['files'].get('source.gguf')==a.SOURCE,'signed input identities')
        py=Path(sys.executable).resolve();a.need(a.sha(a.read(py,128*1024*1024))==auth.get('python_sha256'),'Python identity')
        # Host dependency manifest must match exact qualified receipt and actual system files.
        build=a.parse(a.bound(root,auth,'build-receipt.json'));deps=a.parse(a.bound(root,auth,'dependency-manifest.json'))
        a.need(set(deps)==set(build['dependencies']),'dependency closure')
        def check_deps():
            for n,path in deps.items():
                path=Path(path).resolve();a.need(any(path.is_relative_to(Path(x)) for x in ('/lib','/lib64','/usr/lib','/usr/lib64')),'system dependency path')
                with path.open('rb') as handle:a.need(hashlib.file_digest(handle,'sha256').hexdigest()==build['dependencies'][n],'dependency drift')
        check_deps()
        for name,expected,size in [('source.gguf',a.SOURCE,1185376),('brain.bin',a.BRAIN,1192523),('reference.bin',f['binary_sha256'],None)]:
            data=a.bound(root,auth,name,128*1024*1024);a.need(a.sha(data)==expected and (size is None or len(data)==size),'input identity')
        # One-shot attempt is created before any computation. No resumption or replacement.
        candidate_attempt=root/'o3-attempt';candidate_attempt.mkdir(mode=0o700,exist_ok=False);attempt=candidate_attempt
        fd,_=gate.open_verified(root/'reference.bin',f['binary_sha256']);model,_=gate.open_verified(root/'source.gguf',a.SOURCE,1185376)
        try:
            # Resolve actual loader closure via the historically pinned ldd tool.
            ldd=Path('/usr/bin/ldd').resolve();a.need(a.sha(a.read(ldd,128*1024*1024))==build['tools']['ldd']['sha256'],'ldd identity')
            sys.path.insert(0,str(a.ROOT/'reference-build'));import build_reference
            def loader(prefix):
                run([ldd,f'/proc/self/fd/{fd}'],deadline,attempt/(prefix+'.txt'),attempt/(prefix+'.err'),pass_fds=(fd,),cap=65536)
                a.need(build_reference.verify_dependencies((attempt/(prefix+'.txt')).read_text())==build['dependencies'],'actual loaded dependencies')
            loader('loader-before')
            group=[];bindings=[]
            for i,((name,case),(fraw,f)) in enumerate(zip(cases,freezes)):
                deadline.begin();a.need(shutil.disk_usage(root).free>=4*MAX_OUTPUT,'per-case disk reserve');d=attempt/f'{i:03}';d.mkdir(mode=0o700)
                a.need(a.bound(root,auth,f'freeze-{i:03}.json')==fraw,'freeze bytes drift')
                write(d/'freeze.json',fraw);write(d/'case.json',a.canonical(case))
                metrics={'native':run([f'/proc/self/fd/{fd}','--evaluator-fd',str(model)],deadline,d/'reference.jsonl',d/'reference.log',stdin=a.request(case),pass_fds=(fd,model))}
                a.need(gate.fd_digest(model)==(a.SOURCE,1185376) and gate.fd_digest(fd)[0]==f['binary_sha256'],'native custody drift')
                ref=digest_file(d/'reference.jsonl');log=digest_file(d/'reference.log',allow_empty=True)
                write(d/'reference-receipt.json',a.canonical(dict(capture_exit=0,capture_sha256=ref,inputs_unchanged=True,host_log_sha256=log,independence_certified=False)))
                metrics['bce']=run([py,a.ROOT/'canonical-evaluation/capture_bce.py','--freeze',d/'freeze.json','--case',d/'case.json','--brain',root/'brain.bin','--out',d/'bce','--execute'],deadline,d/'bce-status.json',d/'bce-host.log')
                candidate=digest_file(d/'bce/capture.jsonl');receipt=digest_file(d/'bce/receipt.json',65536)
                metrics['compare']=run([py,a.ROOT/'canonical-evaluation/canonical_compare.py','--freeze',d/'freeze.json','--case',d/'case.json','--reference',d/'reference.jsonl','--candidate',d/'bce/capture.jsonl','--reference-receipt',d/'reference-receipt.json','--candidate-receipt',d/'bce/receipt.json'],deadline,d/'comparison.json',d/'comparison.log',cap=1024*1024)
                comparison=a.parse(a.read(d/'comparison.json'));a.need(comparison.get('comparison')=='MATCHED_FROZEN_CASE_ONLY' and comparison.get('independence_certified') is False,'comparison not matched')
                # Cross-mode parity must include all three modes; run in its own bounded child,
                # charged to the third case and whole-campaign deadlines.
                if case['mode'] in ('trace','trace-off','prefix'):
                    group.append(d)
                    if len(group)==3:
                        metrics['group_compare']=run([py,Path(__file__).with_name('compare_group.py'),*group],deadline,d/'group-comparison.json',d/'group.log',cap=1024*1024);group.clear()
                else:a.need(not group,'noncontiguous teacher modes')
                check_deps();a.need(a.sha(a.bound(root,auth,'brain.bin',128*1024*1024))==a.BRAIN,'brain drift')
                a.need(a.common(root,auth)==ev and a.read(root/'authority.json',private=True)==a.canonical(auth),'authority drift')
                case_binding=binding(fraw,case,args.authority_sha,ev,ref,log,candidate,receipt,digest_file(d/'comparison.json',1024*1024));case_binding['reference_receipt_sha256']=digest_file(d/'reference-receipt.json',65536)
                if (d/'group-comparison.json').exists():case_binding['group_comparison_sha256']=digest_file(d/'group-comparison.json',1024*1024)
                write(d/'resources.json',a.canonical(metrics));case_binding['resources_sha256']=a.sha(a.canonical(metrics));write(d/'binding.json',a.canonical(case_binding));bindings.append(a.sha(a.canonical(case_binding)));deadline.remaining()
            a.need(not group,'unfinished teacher group');deadline.case_end=deadline.end;loader('loader-after');deadline.remaining()
            write(attempt/'result.json',a.canonical(dict(status='HOLD_REFERENCE',completed=len(cases),case_binding_sha256=bindings,independence_certified=False,authority_sha256=args.authority_sha)))
        finally:os.close(fd);os.close(model)
        print('HOLD_REFERENCE: private campaign complete; independent verdict required');return 0
    except Exception:
        if attempt is not None and attempt.is_dir() and not (attempt/'result.json').exists():
            try:write(attempt/'failure.json',a.canonical({'status':'HOLD_REFERENCE','no_retry':True}))
            except OSError:pass
        print('HOLD_REFERENCE: campaign refused or incomplete; no retry');return 2
if __name__=='__main__':sys.exit(main())
