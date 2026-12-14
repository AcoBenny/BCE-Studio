"""DEV010 trusted evaluator; only bounded observations delivered to worker."""
import json,sys,time,hashlib,subprocess,shutil,threading,queue,os
from pathlib import Path
from collections import Counter,defaultdict
from fractions import Fraction
import dag_worker as W
import qualify_induction as D
import qualify_native as Q
import structural as R

HERE=Path(__file__).resolve().parent
FIXTURE=HERE/'DEV010_FIXTURES.json'
def need(x,msg):
    if not x:raise ValueError(msg)
def read():
    data=json.loads(FIXTURE.read_bytes());need(data['limits']==W.CAPS and len(data['tasks'])==54,'frozen fixture')
    return data
def authority(task,schema):
    env={p:(schema[p][1],'input',i) for i,p in enumerate(task['roles'])}
    for p,o,a,b in task['rules']:env[p]=W.node(schema[p][1],o,env[a],env[b])
    return env[task['root']]
def separate_oracle(task,schema):
    # independent arithmetic implementation reused from DEV009 controller.
    def label(x):
        env={p:Fraction(v) for p,v in zip(task['roles'],x)}
        for p,o,a,b in task['rules']:
            env[p]=D.calc(schema[p][1],o,env.get(a),env.get(b))
        v=env.get(task['root']);return None if v is None else str(v)
    if task['kind']=='invalid':return 0
    checked=0
    for name in ('initial','pool','holdout'):
        for i,row in enumerate(task[name]):
            if task['kind']=='conflicting' and name=='initial' and i==1:continue
            need(label(row['x'])==row['y'],'fixture arithmetic '+task['id']);checked+=1
    if task['kind']!='conflicting':
        need(not {W.key(s['x']) for s in task['initial']+task['pool']}&{W.key(s['x']) for s in task['holdout']},'value split')
    return checked
def worker_call(path,task,schema,arm,prior,macros):
    req={'types':[schema[p][1] for p in task['roles']],'out':schema[task['root']][1],
         'observations':task['initial'],'pool':[r['x'] for r in task['pool']],
         'arm':arm,'prior':prior,'macros':macros}
    pool=list(task['pool']);transcript=[];start=time.perf_counter()
    # Read line protocol with deadline. No source body, task ID, or holdout in messages.
    proc=subprocess.Popen([sys.executable,'-I','-B',str(path)],cwd=path.parent,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',bufsize=1)
    q=queue.Queue()
    def pump():
        for line in proc.stdout:q.put(line)
        q.put(None)
    t=threading.Thread(target=pump,daemon=True);t.start()
    try:
        proc.stdin.write(W.key(req)+'\n');proc.stdin.flush()
        while True:
            left=10-(time.perf_counter()-start)
            if left<=0:raise queue.Empty
            raw=q.get(timeout=left)
            if raw is None:raise ValueError('worker EOF '+proc.stderr.read()[-500:])
            need(len(raw.encode())<=W.CAPS['state_bytes'],'message cap')
            result=json.loads(raw)
            if set(result)=={'query'}:
                j=result['query'];need(type(j) is int and 0<=j<len(pool) and len(transcript)<2,'query cap')
                row=pool.pop(j);transcript.append(row);proc.stdin.write(W.key(row)+'\n');proc.stdin.flush()
            else:break
        proc.stdin.close();need(proc.wait(timeout=2)==0,'worker exit')
    except queue.Empty:
        result={'status':'BUDGET_HOLD_process','candidate':None,'survivors':[],'classes':{},'authority':False,
                'counts':None,'labels':2+len(transcript),'selected':transcript,'observations':task['initial']+transcript,'limit_hit':True}
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
    need(result['authority'] is False and result['labels']<=4,'authority/labels')
    need(result['observations']==task['initial']+transcript,'observation provenance')
    for raw in result['survivors']:
        e=W.tup(raw);W.validate(e,req['types'])
        need(e[0]==req['out'] and all(W.rendered(W.evaluate(e,r['x']))==r['y'] for r in result['observations']),'survivor consistency')
    if result['candidate'] is not None:
        need(result['candidate'] in result['survivors'] and result['complete_minimal_stratum'],'candidate provenance')
        need(result['status'] in ('PROVISIONAL_MINIMAL','PROVISIONAL_CLASS'),'candidate status')
        if result['status']=='PROVISIONAL_MINIMAL':need(len(result['survivors'])==1,'false uniqueness')
        else:
            need(len({W.signature(W.tup(e)) for e in result['survivors']})==1,'semantic proof')
    result.update({'arm':arm,'task':task['id'],'split':task['split'],'seed':task['seed'],'family':task['family'],'kind':task['kind'],'request_sha256':W.digest(req),'process_wall_ms':(time.perf_counter()-start)*1000})
    result['frozen_sha256']=W.digest(result)
    return result
def learn_library(training):
    # Distinct exact-source matched training DAGs only, independent of repeated seed IDs.
    freq=Counter();support=defaultdict(set);prov=defaultdict(list)
    for task_id,e,binding in training:
        root=W.key(e)
        for n in W.nodes(e):
            freq[n[1]]+=1
            if len(W.nodes(n))>=2:
                p=W.pattern(n);support[p].add(root);prov[p].append(task_id)
    lib=[]
    for p,roots in support.items():
        s=len(W.nodes(p));gain=len(roots)*(s-1)-s-1
        if len(roots)>=2 and gain>0:
            lib.append({'body':p,'support':len(roots),'net_op_savings':gain,'provenance':sorted(set(prov[p])),
                        'guard_policy':'typed expanded DAG; no guard erasure'})
    lib.sort(key=lambda x:(-x['net_op_savings'],W.key(x['body'])))
    # Classical repeated-subtree extractor: fixed literal typed subtree patterns;
    # candidate uses same safe body grammar, compression-ranked.
    classical=sorted(lib,key=lambda x:(-x['support'],W.key(x['body'])))[:16]
    return dict(freq),classical,lib[:16]
def state_load(path,expected,binding):
    d=json.loads(path.read_bytes());need(W.digest(d)==expected and d['binding']==binding,'state binding/hash')
    need(d['authority'] is False and len(d['library'])<=16,'state authority/cap')
    return d
def focused_controls():
    # Paired static/actual learner semantics checks (not previous campaign replay).
    a=('L','input',0);b=('W','input',1);c=('H','input',2)
    x=W.node('VOL','mul',W.node('AREA','mul',a,b),c)
    y=W.node('VOL','mul',W.node('AREA','mul',b,c),a)
    need(W.signature(x)==W.signature(y),'positive bounded association')
    sx=('X','input',0);sy=('Y','input',1);sz=('Z','input',2)
    unsafe=W.node('VOL','mul',W.node('AREA','mul',W.node('L','add',sx,sy),sz),sx)
    need(W.poly(unsafe) is None,'unproved intermediate sign')
    need(W.evaluate(('I','div',('U','input',0),('R','input',1)),['1','0'])[0]=='GUARD','positive zero guard')
    need(W.evaluate(('AREA','mul',a,b),[None,'2'])[0]=='MISSING','missing')
    need(W.evaluate(('AREA','mul',a,b),['-2','2'])[0]=='GUARD','negative input')
    need(W.parse('9'*129,'X')[0]=='SIZE','size cap')
    div=W.node('X','div',('AREA','input',0),('X','input',1))
    need(W.evaluate(div,['1','0'])[0]=='ZERO','division zero')
    shared=W.node('AREA','add',W.node('AREA','mul',a,b),W.node('AREA','mul',a,b))
    need(len(W.nodes(shared))==2 and W.unfolded(shared)==3,'DAG shared accounting')
    return ['bounded-association','intermediate-guard-hold','positive-zero','missing','negative','size','zero-division','shared-cost']
def run(exe,sha,work,emit):
    start=time.perf_counter();work.mkdir();data=read();schema=data['schema']
    arithmetic=sum(separate_oracle(t,schema) for t in data['tasks'])
    controls=focused_controls();emit('RACA_D10_CONTROLS',{'passed':controls})
    worker_dir=work/'learner';worker_dir.mkdir();path=worker_dir/'dag_worker.py';shutil.copyfile(HERE/'dag_worker.py',path)
    binding={'fixture_sha256':Q.file_sha(FIXTURE),'worker_sha256':Q.file_sha(path),'engine_sha256':sha,'split':'d10-train-only-v1'}
    records=[];training=[];prior={};classical=[];library=[];native_count=0;native_holds=0;native_work=0;native_ms=0;state=None
    for split in ('train','test'):
        if split=='test':
            t0=time.perf_counter();prior,classical,library=learn_library(training)
            fit_ms=(time.perf_counter()-t0)*1000
            state={'binding':binding,'authority':False,'prior':prior,'classical':classical,'library':library,
                   'training':[{'task':t,'expression':e,'binding':b} for t,e,b in training]}
            expected=W.digest(state);p=work/'state.json';p.write_text(W.key(state),encoding='utf-8')
            need(p.stat().st_size<=W.CAPS['state_bytes'],'state cap')
            t0=time.perf_counter()
            child=subprocess.run([sys.executable,'-B',__file__,'--reload',str(p),expected,W.key(binding)],capture_output=True,text=True,timeout=30)
            need(child.returncode==0 and json.loads(child.stdout)==json.loads(W.key(state)),'restart')
            reload_ms=(time.perf_counter()-t0)*1000
            bad=dict(state,prior={'mul':999});forged=work/'forged.json';forged.write_text(W.key(bad),encoding='utf-8')
            for bad_path,bad_binding in [(forged,binding),(p,dict(binding,split='stale'))]:
                try:state_load(bad_path,expected,bad_binding)
                except ValueError:pass
                else:raise ValueError('forgery accepted')
            emit('RACA_D10_STATE',{'state_sha256':expected,'bytes':p.stat().st_size,'fit_ms':fit_ms,'reload_ms':reload_ms,'restart':'PASS','forged':'PASS','stale':'PASS','library':library,'classical':classical,'training_matches':len(training)})
        for task in (t for t in data['tasks'] if t['split']==split):
            arms=[]
            for arm in W.ARMS:
                m=library if arm=='raca' else classical if arm=='subtree' else []
                r=worker_call(path,task,schema,arm,prior if arm=='frequency' else {},m)
                arms.append(r)
            # Freeze every arm before accessing target or holdout for this task.
            expected_expr=None if task['kind']=='invalid' else authority(task,schema)
            for r in arms:
                e=W.tup(r['candidate']) if r['candidate'] is not None else None
                preds=[] if e is None else [W.rendered(W.evaluate(e,s['x'])) for s in task['holdout']]
                r['holdout']={'coverage':len(preds),'correct':sum(v==s['y'] for v,s in zip(preds,task['holdout'])),'predictions':preds}
                r['source_matched']=False
                r['semantic_match']=bool(e is not None and expected_expr is not None and W.signature(e)==W.signature(expected_expr) and r['holdout']['correct']==6)
            # Native validation uses existing DEV006 exact-source proof only, never
            # substitutes a semantic class representative for original source.
            if task['kind'] in ('normal','different_alias'):
                t0=time.perf_counter()
                try:
                    native=D.native_validate(exe,sha,work,task,schema,arms,emit)
                    native_count+=1;native_work+=native['native_work'];native_ms+=native['wall_ms']
                    for r in arms:r['source_matched']=r['arm'] in native['admitted_arms']
                    emit('RACA_D10_NATIVE',{'task':task['id'],'status':native['status'],'binding':native['binding'],'source_expression':native['source_expression'],'admitted_arms':native['admitted_arms'],'native_work':native['native_work'],'wall_ms':native['wall_ms'],'proofs':[{'status':x['status'],'verified':x['verified'],'proof_sha256':x['proof_sha256'],'proof_sources_sha256':x['proof_sources_sha256']} for x in native['plan']['rows']]})
                    if split=='train' and any(r['source_matched'] for r in arms):training.append((task['id'],expected_expr,native['binding']))
                except (ValueError,RuntimeError,AssertionError) as exc:
                    native_holds+=1;native_ms+=(time.perf_counter()-t0)*1000
                    emit('RACA_D10_NATIVE',{'task':task['id'],'status':'HOLD','reason':str(exc)[:300]})
            for r in arms:
                records.append(r)
                emit('RACA_D10_TASK',{k:v for k,v in r.items() if k not in ('survivors','classes','observations')})
            if split=='test':need(W.digest(state)==expected,'holdout state update')
    # Existing native negative gate on a NEW source fixture, not old suite.
    try:
        D.controls(exe,sha,work,data['tasks'][0],schema,emit);native_control='PASS'
    except (ValueError,RuntimeError,AssertionError) as exc:
        native_control='HOLD';emit('RACA_D10_CONTROL_HOLD',{'reason':str(exc)[:300]})
    metrics={}
    for arm in W.ARMS:
        metrics[arm]={}
        for seed in data['seeds']:
            rows=[r for r in records if r['arm']==arm and r['split']=='test' and r['seed']==seed]
            normal=[r for r in rows if r['kind']=='normal']
            neg=[r for r in rows if r['kind'] in ('alias','invalid','conflicting')]
            metrics[arm][str(seed)]={'normal':len(normal),'semantic':sum(r['semantic_match'] for r in normal),'source':sum(r['source_matched'] for r in normal),
               'coverage':sum(r['holdout']['coverage'] for r in normal),'correct':sum(r['holdout']['correct'] for r in normal),'negative_abstain':sum(r['candidate'] is None for r in neg),'negative_total':len(neg),
               'differentiable_alias_source':sum(r['source_matched'] for r in rows if r['kind']=='different_alias'),
               'generation':sum((r['counts'] or {}).get('generation',0) for r in rows),'evaluations':sum((r['counts'] or {}).get('evaluations',0) for r in rows),
               'unknown_work':sum(r['counts'] is None for r in rows),'wall_ms':sum(r['process_wall_ms'] for r in rows),'labels':sum(r['labels'] for r in rows),'holds':sum(r['status'].startswith('BUDGET_HOLD') for r in rows)}
    return {'status':'DEVELOPMENT_OBSERVED','independent_acceptance':'HOLD','G3':'HOLD_FULL_COST_AND_MATCHED_WORK','records':len(records),'arithmetic_checks':arithmetic,'binding':binding,
            'native_count':native_count,'native_holds':native_holds,'native_work':native_work,'native_ms':native_ms,'native_control':native_control,
            'library_size':len(library),'classical_library_size':len(classical),'metrics':metrics,'elapsed_ms':(time.perf_counter()-start)*1000,
            'limitations':['same-author fixture','no independent family-held-out split','no per-arm peak RSS','no new old-family retention test separate from normal heldout','no formal equivalence outside box16','no complete matched-work curve','classical/RACA macro ordering only differs, no macro compression speed claim']}
if __name__=='__main__':
    need(len(sys.argv)==5 and sys.argv[1]=='--reload','reload args')
    print(W.key(state_load(Path(sys.argv[2]),sys.argv[3],json.loads(sys.argv[4]))))
