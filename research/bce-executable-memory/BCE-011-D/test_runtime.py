"""Native differential/recovery/transport tests. Synthetic fixtures only.
Frozen C proof checker and graph/mutation suites reused without editing source.
"""
import collections,hashlib,json,os,platform,random,statistics,subprocess,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'BCE-011-C'))
import test_reasoning as C
from supervisor import bounded
from serve import seed,SC, FIX
checks=collections.Counter();details={}
def ck(k,a,b=True):
    if a!=b:raise AssertionError((k,str(a)[:1200],str(b)[:1200]))
    checks[k]+=1
class Child(C.Child):
    def __init__(self,exe,p,sc,write=True,fixture=False):
        flags=(['--write'] if write else [])+(['--fixture'] if fixture else [])
        self.p=subprocess.Popen([str(exe),str(p),C.canon(sc),*flags],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',bufsize=1)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tree_batch(exe,root):
    for dom in ('software','access','circuits'):
        sc,fs,rs,goals,add,drop=C.fixtures(dom);db=root/(dom+'.db');py=C.Runtime(db,sc)
        for a in fs:py.fact(*a)
        for h,b,g in rs:py.rule(h,b,g)
        py.close();before=digest(db);py=C.Runtime(db,sc);arms={};answer=None
        # All arms are exact, no timing threshold. Separate native processes for each arm.
        expected=[C.sig(py.query(g,budget=1_000_000,trace=False)) for g in goals]
        direct=C.Direct(dom,fs);ck('direct_oracle',expected,[direct.query(g) for g in goals]);py.close()
        for mode in ('single','batch','tree'):
            with Child(exe,db,sc,write=False) as n:
                ms=[];answers=[];trace_receipt=None
                for _ in range(3):
                    t=time.perf_counter();rows=[]
                    if mode=='batch':
                        for i in range(0,len(goals),16):
                            batch=n.ok('batch',goals=goals[i:i+16],budget=1_000_000,trace=False);ck('batch_complete',batch['complete']);ck('batch_work',0<batch['work']<=1_000_000);rows+=batch['results']
                    else:rows=[n.query(g,budget=1_000_000,trace=False,route='tree' if mode=='tree' else 'auto') for g in goals]
                    ms.append((time.perf_counter()-t)*1000);a=[C.sig(r) for r in rows];ck('matched_answers',a,expected);answers.append(a)
                # Separate proof/trace inspection, not part of timed loop.
                py=C.Runtime(db,sc)
                if mode=='tree':
                    for g in goals[:min(8,len(goals))]:
                        r=n.query(g,route='tree',budget=1_000_000,trace=True);ck('tree_route',r['route'],'tree');ck('tree_no_cache',r['cache_hit'],False);ck('tree_actual_clue',any(x['event']=='clue' for x in r['events']));ck('tree_proof',C.proof_check(py,r));ck('tree_parity',C.sig(r),C.sig(py.query(g,budget=1_000_000,route='tree')))
                else:
                    r=n.query(goals[0],trace=True);ck('proof_valid',C.proof_check(py,r))
                py.close();mem=C.peak(n.p.pid);ck('peak_observed',isinstance(mem,int) and mem>0)
                arms[mode]={'ms':ms,'median_ms':statistics.median(ms),'peak_process_bytes':mem,'answer_sha256':hashlib.sha256(C.canon(answers[0]).encode()).hexdigest()}
            ck('read_db_unchanged',digest(db),before)
        py=C.Runtime(db,sc);ms=[];dd=[]
        for _ in range(3):
            t=time.perf_counter();a=[C.sig(py.query(g,budget=1_000_000,trace=False)) for g in goals];ms.append((time.perf_counter()-t)*1000);ck('python_answers',a,expected)
            t=time.perf_counter();a=[direct.query(g) for g in goals];dd.append((time.perf_counter()-t)*1000);ck('direct_answers',a,expected)
        py.close();details[dom]={'goals':len(goals),'native':arms,'python_inprocess_ms':ms,'direct_ms':dd,'note':'native times include IPC; no aggregate or equal OS memory claim'}

def protocol(exe,root):
    db=root/'protocol.db';snap=seed(exe,db);before=digest(db)
    with Child(exe,db,SC,write=False) as n:
        h=n.ok('hello');ck('api_version',h['protocol'],'BCE/1');ck('read_only',h['write'],False);ck('snapshot',n.ok('snapshot'),snap)
        for request in [{'op':'query','goal':['reach','a','c'],'learn':True},{'op':'query','goal':['reach','a','c'],'trace':1},{'op':'query','goal':['reach','a','c'],'route':'hdc'},{'op':'add','body':C.fact('edge','c','d')},{'op':'revoke','id':snap['cells'][0]['id']},{'op':'batch','goals':[]},{'op':'batch','goals':[['reach','a','c']]*65},{'op':'batch','goals':[['reach','a','c']], 'learn':True},{'op':'batch','goals':[['reach','a','c']], 'budget':0},{'op':'query','goal':['reach','a','c'],'unknown':1},{'op':'batch','goals':[['reach','a','c'],['bad','a']]}]:
            r=n.req(request.pop('op'),**request);ck('invalid_or_mutation_rejected',r['status'],'HOLD');ck('no_partial','value' not in r)
        a=n.ok('batch',goals=[['reach','a','?v'],['reach','a','c'],['power','c1','?p']],trace=True);ck('batch_results',[r['matches'] for r in a['results']],[[['reach','a','b'],['reach','a','c']],[['reach','a','c']],[['power','c1','180']]])
        ck('budget_abort',n.req('batch',goals=[['reach','a','c'],['power','c1','?p']],budget=1,route='tree')['status'],'HOLD')
        ext=C.Runtime(db,SC);ext.fact('edge','c','z');ext.close();r=n.req('batch',goals=[['reach','a','c']]);ck('external_batch_hold',r['status'],'HOLD')
    # Separate fresh fixture: native bounded query must leave closed original bytes unchanged.
    db=root/'bounded.db';seed(exe,db);before=digest(db);r=bounded([exe,db,C.canon(SC),'--gate'],{'op':'batch','goals':[['reach','a','c'],['power','c1','?p']],'trace':True});ck('bounded_ok',r['status'],'OK');ck('bounded_answer',r['response']['value']['results'][1]['matches'],[['power','c1','180']]);ck('bounded_source_unchanged',digest(db),before);details['bounded']=r

def recovery(exe,root):
    for op in ('add','revoke'):
        for phase,code in [('precommit',17),('postcommit',23)]:
            db=root/f'{op}-{phase}.db';snap=seed(exe,db);body=C.fact('edge','c','d');rid=C.digest(body)
            if op=='revoke':
                with Child(exe,db,SC) as n:n.ok('add',body=body)
            request={'op':op,'crash':phase,**({'body':body} if op=='add' else {'id':rid})}
            p=subprocess.run([str(exe),str(db),C.canon(SC),'--write','--fixture'],input=C.canon(request)+'\n',text=True,capture_output=True,timeout=10);ck('actual_crash_exit',p.returncode,code);ck('no_crash_reply',p.stdout,'')
            with Child(exe,db,SC,write=False) as n:
                expected=(op=='add' and phase=='postcommit') or (op=='revoke' and phase=='precommit');ck('recovered_truth',n.query(['reach','a','d'])['status'],'OK' if expected else 'UNKNOWN');s=n.ok('snapshot');ck('stable_slots',s['cells'][:len(snap['cells'])],snap['cells'])
            py=C.Runtime(db,SC);ck('python_recovery',py.query(['reach','a','d'])['status'],'OK' if expected else 'UNKNOWN');py.close()

def limits(probe,root):
    p={}
    for k,kw in [('cpu',{'cpu':1,'wall':8}),('memory',{'memory':128*1024**2}),('wall',{'wall':.25}),('output',{'output':4096})]:
        r=bounded([probe,k],**kw);p[k]=r;print('BCE_PROBE',k,json.dumps(r),flush=True);ck('probe_hold',r['status'],'HOLD');ck('probe_no_response','response' not in r)
        if k=='cpu':
            ck('cpu_not_wall',r['reason']!='wall timeout');ck('cpu_nonzero',r['returncode']!=0)
            if os.name=='nt':ck('cpu_observed',.9<=r.get('job_user_cpu_s',0)<=1.5);ck('cpu_no_children',r.get('job_active_processes'),0)
            else:ck('cpu_signal',r['returncode']<0)
        elif k=='memory':ck('memory_denied_exit',r['returncode']!=0)
        elif k=='wall':ck('wall_reason',r['reason'],'wall timeout')
        else:ck('output_reason',r['reason'],'output cap')
    if sys.platform=='linux':
        f=root/'probe.bin';r=bounded([probe,'file',f],file_limit=65536);p['file']=r;ck('file_denied',r['status'],'HOLD');ck('file_exit',r['returncode']!=0);ck('file_size',f.stat().st_size<=65536)
    else:p['file']={'status':'NOT_RUN','reason':'Windows OS per-file cap not equivalent'}
    details['probes']=p

def main(exe,probe):
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);C.Child=Child;C.graph_tests(exe,root);C.learning_tests(exe,root);C.access_mutations(exe,root);C.heldout_tests(exe,root);print('BCE_REGRESSION',json.dumps({'checks':dict(C.counts),'total':sum(C.counts.values())}),flush=True)
        protocol(exe,root);recovery(exe,root);limits(probe,root);tree_batch(exe,root)
    print('BCE_RUNTIME_RESULTS',json.dumps({'host':platform.platform(),'checks':dict(checks),'total':sum(checks.values()),'prior_solver_checks':dict(C.counts),'prior_total':sum(C.counts.values()),'details':details},sort_keys=True),flush=True)
if __name__=='__main__':main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
