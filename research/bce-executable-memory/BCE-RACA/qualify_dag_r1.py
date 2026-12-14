"""DEV010R1 trusted campaign. Windows native proof after learner freeze.
No historical replay or rule insertion; run only after separate authorization."""
import json,sys,time,hashlib,subprocess,shutil,threading,queue,re
from pathlib import Path
from collections import Counter
import dag_worker as W
import dag_r1_worker as R
import dag_r1_library as L
import qualify_dag as D
import qualify_induction as I
import qualify_native as Q

HERE=Path(__file__).resolve().parent
FIXTURE=HERE/'DEV010R1_FIXTURES.json'
def need(x,msg):
    if not x:raise ValueError(msg)
def native_id(task_id):
    return 'r1_'+hashlib.sha256(task_id.encode()).hexdigest()[:16]
def adapted(task):
    return dict(task,id=native_id(task['id']))
def read():
    d=json.loads(FIXTURE.read_bytes());need(d['limits']==W.CAPS and len(d['tasks'])==81 and d['work_caps']==list(R.WORK_CAPS),'frozen corpus')
    tasks=d['tasks'];need(len({t['id'] for t in tasks})==81 and len({native_id(t['id']) for t in tasks})==81,'identity collision')
    for t in tasks:
        for i in range(6):need(Q.S.ID.fullmatch('d8_d9_'+native_id(t['id'])+'_'+str(i)) is not None,'native ID')
    def typed(t):return tuple(d['schema'][p][1] for p in t['roles'])
    def vectors(t):return {W.key(s['x']) for k in ('initial','pool','holdout') for s in t[k]}
    seen={}
    for phase in ('train','test','retention'):
        current={}
        for t in tasks:
            if t['split']!=phase or t['kind']!='normal':continue
            k=typed(t);v=vectors(t)
            need(not seen.get(k,set())&v,'cross-phase value overlap')
            current.setdefault(k,set()).update(v)
        for k,v in current.items():seen.setdefault(k,set()).update(v)
    return d
def worker_call(path,task,schema,arm,prior,macros,cap):
    req={'types':[schema[p][1] for p in task['roles']],'out':schema[task['root']][1],
         'observations':task['initial'],'pool':[r['x'] for r in task['pool']],
         'arm':arm,'prior':prior,'macros':macros,'work_cap':cap}
    pool=list(task['pool']);selected=[];start=time.perf_counter()
    # -I drops script directory from sys.path, so use explicit isolated copy
    # path via -c; only worker/helper files copied, no target fixture.
    launcher='import sys,runpy;sys.path.insert(0,sys.argv[1]);runpy.run_path(sys.argv[2],run_name="__main__")'
    proc=subprocess.Popen([sys.executable,'-I','-B','-c',launcher,str(path.parent),str(path)],cwd=path.parent,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',bufsize=1)
    q=queue.Queue()
    def pump():
        for line in proc.stdout:q.put(line)
        q.put(None)
    threading.Thread(target=pump,daemon=True).start()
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
                j=result['query'];need(type(j) is int and 0<=j<len(pool) and len(selected)<2,'query cap')
                row=pool.pop(j);selected.append(row);proc.stdin.write(W.key(row)+'\n');proc.stdin.flush()
            else:break
        proc.stdin.close();need(proc.wait(timeout=2)==0,'worker exit')
    except queue.Empty:
        result={'status':'BUDGET_HOLD_process','candidate':None,'survivors':[],'authority':False,
                'counts':None,'labels':2+len(selected),'selected':selected,'observations':task['initial']+selected,
                'complete_minimal_stratum':False,'guided':False,'peak_rss_bytes':None,'peak_python_bytes':None,'work_cap':cap}
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
    need(result['authority'] is False and result['labels']<=4 and result['work_cap']==cap,'authority/labels/work')
    need(result['observations']==task['initial']+selected,'observation provenance')
    if result['counts'] is not None:need(result['counts'].get('work',0)<=cap,'work cap')
    for raw in result['survivors']:
        e=W.tup(raw);W.validate(e,req['types'])
        need(e[0]==req['out'] and all(W.rendered(W.evaluate(e,r['x']))==r['y'] for r in result['observations']),'survivor consistency')
    if result['candidate'] is not None:
        if arm!='no_index':need(result['index']['complete'] and result['index']['members']==result['unique_terms'],'complete index receipt')
        need(result['candidate'] in result['survivors'],'candidate provenance')
        need(result['status'] in ('PROVISIONAL_GUIDED','PROVISIONAL_MINIMAL','PROVISIONAL_CLASS'),'candidate status')
        need(result['guided'] != result['complete_minimal_stratum'],'guided vs complete')
        if result['status']=='PROVISIONAL_MINIMAL':need(len(result['survivors'])==1,'false uniqueness')
        else:need(len({W.signature(W.tup(e)) for e in result['survivors']})==1,'semantic proof')
    result.update({'task':task['id'],'split':task['split'],'seed':task['seed'],'family':task['family'],'kind':task['kind'],'arm':arm,
                   'request_sha256':W.digest(req),'process_wall_ms':(time.perf_counter()-start)*1000})
    result['frozen_sha256']=W.digest(result)
    return result
def load_state(path,expected,binding):
    s=json.loads(path.read_bytes());need(W.digest(s)==expected and s['binding']==binding and s['authority'] is False,'state binding/hash')
    need(all(len(s[k])<=16 for k in ('literal','raca')),'library cap')
    freq=Counter()
    for row in s['training']:
        for n in W.nodes(W.tup(row['expression'])):freq[n[1]]+=1
    lit,_=L.fit(s['training'],'literal');mac,_=L.fit(s['training'],'anti')
    need(W.key(dict(freq))==W.key(s['prior']) and W.key(lit)==W.key(s['literal']) and W.key(mac)==W.key(s['raca']),'state reconstruction')
    return s
def controls(data):
    a=('L','input',0);b=('W','input',1);c=('H','input',2)
    x=W.node('AREA','mul',a,b);y=W.node('AREA','mul',a,a)
    i=R.Index(lambda e,v:W.evaluate(e,v),lambda k:None)
    i.add([x,y],[{'x':['2','2','1']}]);need(len(i.groups)==1 and len(i.members)==2,'index initial')
    i.refine([{'x':['2','2','1']},{'x':['2','3','1']}]);need(len(i.groups)==2 and len(i.members)==2,'index split')
    # Repeated typed hole must not silently match different argument roles.
    h=('L','hole',0);p=W.node('AREA','mul',h,h)
    need(L.match(p,W.node('AREA','mul',a,a)) is not None,'repeat positive')
    # Same type but different roles.
    a2=('L','input',1);need(L.match(p,W.node('AREA','mul',a,a2)) is None,'repeat alias negative')
    signed=('X','input',0);other=('Y','input',1)
    unsafe=W.node('L','add',signed,other);need(W.poly(unsafe) is None,'guard proof')
    need(W.evaluate(unsafe,['-1','-1'])[0]=='GUARD','guard negative')
    # Synthetic positive fit/expansion controls only: not real training receipts.
    # Four distinct typed root structures with the same two-node division motif.
    u=('U','input',0);v=('U','input',1);r=('R','input',2);amp=('I','input',3)
    q=W.node('I','div',W.node('U','add',u,v),r)
    roots=[q,W.node('P','mul',q,u),W.node('I','add',q,amp),W.node('U','mul',q,r)]
    rows=[{'task':'synthetic_'+str(i),'split':'train','expression':e,'source_matched':True,'authority':False} for i,e in enumerate(roots)]
    for mode in ('literal','anti'):
        lib,_=L.fit(rows,mode);need(bool(lib),'synthetic library empty '+mode)
        need(any(e==q for m in lib for e in L.expand(W.tup(m['body']),[u,v,r,amp],mode=='literal')),'synthetic expansion '+mode)
        dup,_=L.fit([dict(rows[0],task='seed_'+str(i)) for i in range(5)],mode)
        need(not dup,'duplicate seed inflation')
        try:L.fit([dict(rows[0],split='test')],mode)
        except ValueError:pass
        else:raise ValueError('holdout contamination accepted')
    return ['intermediate-index-split','repeated-hole-identity','guard-refusal','synthetic-literal-fit-expansion','synthetic-anti-fit-expansion','duplicate-support-refusal','holdout-fit-refusal']+D.focused_controls()
def run(exe,sha,work,emit):
    start=time.perf_counter();work.mkdir();data=read();schema=data['schema']
    arithmetic=sum(D.separate_oracle(t,schema) for t in data['tasks'])
    emit('RACA_D10R1_CONTROLS',{'passed':controls(data),'native_id_count':len(data['tasks'])})
    path=work/'worker';path.mkdir()
    for name in ('dag_worker.py','dag_r1_worker.py','dag_r1_library.py'):shutil.copyfile(HERE/name,path/name)
    worker=path/'dag_r1_worker.py'
    binding={'fixture_sha256':Q.file_sha(FIXTURE),'worker_sha256':Q.file_sha(worker),'library_sha256':Q.file_sha(path/'dag_r1_library.py'),
             'base_worker_sha256':Q.file_sha(path/'dag_worker.py'),'engine_sha256':sha,'split':'r1-train-only-v1'}
    records=[];training=[];prior={};state=None;native_work=0;native_ms=0;native_success=0;native_hold=0;fit_receipt=None
    # Bound entire campaign independently of individual task caps; if exhausted,
    # retain already emitted receipts and fail closed (no retry).
    def campaign_limit():
        if time.perf_counter()-start>700:raise RuntimeError('campaign wall ceiling; partial evidence only')
    for phase in ('train','test','retention'):
        campaign_limit()
        if phase=='test':
            t0=time.perf_counter();cpu=time.process_time()
            freq=Counter()
            for row in training:
                for n in W.nodes(W.tup(row['expression'])):freq[n[1]]+=1
            prior=dict(freq);freq_cost={'wall_ms':(time.perf_counter()-t0)*1000,'cpu_ms':(time.process_time()-cpu)*1000}
            t1=time.perf_counter();c1=time.process_time();lit,lf=L.fit(training,'literal')
            lf.update(wall_ms=(time.perf_counter()-t1)*1000,cpu_ms=(time.process_time()-c1)*1000)
            t1=time.perf_counter();c1=time.process_time();mac,mf=L.fit(training,'anti')
            mf.update(wall_ms=(time.perf_counter()-t1)*1000,cpu_ms=(time.process_time()-c1)*1000)
            fit_receipt={'frequency':freq_cost,'literal':lf,'raca':mf,'wall_ms':(time.perf_counter()-t0)*1000,'cpu_ms':(time.process_time()-cpu)*1000,'controller_peak_rss_bytes':R.peak_rss()}
            state={'binding':binding,'authority':False,'training':training,'prior':prior,'literal':lit,'raca':mac}
            expected=W.digest(state);state_path=work/'state.json';state_path.write_text(W.key(state),encoding='utf-8')
            need(state_path.stat().st_size<=W.CAPS['state_bytes'],'state cap')
            forged=dict(state,prior={'mul':999});bad=work/'forged.json';bad.write_text(W.key(forged),encoding='utf-8')
            for pp,bb in ((bad,binding),(state_path,dict(binding,split='stale'))):
                try:load_state(pp,expected,bb)
                except ValueError:pass
                else:raise ValueError('forgery accepted')
            emit('RACA_D10R1_STATE',{'state_sha256':expected,'bytes':state_path.stat().st_size,'fit':fit_receipt,
                  'training_matches':len(training),'literal':lit,'raca':mac,'forged':'PASS','stale':'PASS'})
        if phase in ('test','retention'):
            t0=time.perf_counter()
            child=subprocess.run([sys.executable,'-B',__file__,'--reload',str(state_path),expected,W.key(binding)],capture_output=True,text=True,timeout=30)
            need(child.returncode==0 and json.loads(child.stdout)==json.loads(W.key(state)),'state restart')
            state=json.loads(child.stdout);prior=state['prior']
            emit('RACA_D10R1_RELOAD',{'phase':phase,'state_sha256':expected,'wall_ms':(time.perf_counter()-t0)*1000,'status':'PASS'})
        for task in (t for t in data['tasks'] if t['split']==phase):
            arms=[]
            # Shared training search once, then evaluate all arms at matched
            # checkpoints. Training cost included separately and amortized.
            choices=[('dag',100000)] if phase=='train' else [(a,c) for c in R.WORK_CAPS for a in R.ARMS]
            for arm,cap in choices:
                campaign_limit()
                m=state[arm] if state is not None and arm in ('literal','raca') else []
                r=worker_call(worker,task,schema,arm,prior if arm=='frequency' else {},m,cap);arms.append(r)
            target=None if task['kind']=='invalid' else D.authority(task,schema)
            for r in arms:
                e=W.tup(r['candidate']) if r['candidate'] is not None else None
                preds=[] if e is None else [W.rendered(W.evaluate(e,s['x'])) for s in task['holdout']]
                r['holdout']={'coverage':len(preds),'correct':sum(v==s['y'] for v,s in zip(preds,task['holdout'])),'predictions':preds}
                r['semantic_match']=bool(e is not None and target is not None and W.signature(e)==W.signature(target) and r['holdout']['correct']==6)
                r['source_matched']=False;r['exact_graph_candidate']=False
            if task['kind'] in ('normal','different_alias'):
                t0=time.perf_counter()
                try:
                    n=I.native_validate(exe,sha,work,adapted(task),schema,[],emit)
                    native_success+=1;native_work+=n['native_work'];native_ms+=n['wall_ms']
                    for r in arms:
                        exact=r['candidate']==n['source_expression'] and r['holdout']['correct']==6 and n['plan']['compiled'] and any(x['verified'] for x in n['plan']['rows'])
                        r['exact_graph_candidate']=bool(exact)
                        r['source_matched']=bool(exact and r['complete_minimal_stratum'] and r['status']=='PROVISIONAL_MINIMAL')
                    emit('RACA_D10R1_NATIVE',{'task':task['id'],'adapter_id':native_id(task['id']),'status':n['status'],'binding':n['binding'],
                         'source_expression':n['source_expression'],'native_work':n['native_work'],'wall_ms':n['wall_ms'],
                         'proofs':[{'status':x['status'],'verified':x['verified'],'proof_sha256':x['proof_sha256'],'proof_sources_sha256':x['proof_sources_sha256']} for x in n['plan']['rows']]})
                    if phase=='train' and any(r['source_matched'] for r in arms):
                        training.append({'task':task['id'],'split':'train','expression':n['source_expression'],'binding':n['binding'],'source_matched':True,'authority':False})
                except (ValueError,RuntimeError,AssertionError) as exc:
                    native_hold+=1;native_ms+=(time.perf_counter()-t0)*1000
                    emit('RACA_D10R1_NATIVE',{'task':task['id'],'adapter_id':native_id(task['id']),'status':'HOLD','reason':str(exc)[:300]})
            for r in arms:
                records.append(r);emit('RACA_D10R1_TASK',{k:v for k,v in r.items() if k not in ('survivors','observations')})
            if phase!='train':need(W.digest(state)==expected,'holdout state update')
    # New native control only, no old suite.
    try:I.controls(exe,sha,work,adapted(data['tasks'][0]),schema,emit);native_control='PASS'
    except (ValueError,RuntimeError,AssertionError) as exc:native_control='HOLD';emit('RACA_D10R1_NATIVE_CONTROL_HOLD',{'reason':str(exc)[:300]})
    metrics={}
    for phase in ('test','retention'):
        for cap in R.WORK_CAPS:
            for arm in R.ARMS:
                for seed in data['seeds']:
                    rr=[r for r in records if r['split']==phase and r['work_cap']==cap and r['arm']==arm and r['seed']==seed]
                    normal=[r for r in rr if r['kind']=='normal'];neg=[r for r in rr if r['kind'] in ('alias','invalid','conflicting')]
                    metrics[W.key([phase,cap,arm,seed])]={'normal':len(normal),'semantic':sum(r['semantic_match'] for r in normal),'source':sum(r['source_matched'] for r in normal),
                      'exact_graph_candidate':sum(r['exact_graph_candidate'] for r in normal),'guided':sum(r['guided'] for r in normal),
                      'correct':sum(r['holdout']['correct'] for r in normal),'coverage':sum(r['holdout']['coverage'] for r in normal),
                      'negative_abstain':sum(r['candidate'] is None for r in neg),'negative_total':len(neg),
                      'normal_work':sum((r['counts'] or {}).get('work',0) for r in normal),'normal_wall_ms':sum(r['process_wall_ms'] for r in normal),
                      'work':sum((r['counts'] or {}).get('work',0) for r in rr),'unknown_work':sum(r['counts'] is None for r in rr),
                      'labels':sum(r['labels'] for r in rr),'wall_ms':sum(r['process_wall_ms'] for r in rr),'cpu_ms':sum(r.get('cpu_ms',0) for r in rr),
                      'peak_rss_bytes':max((r.get('peak_rss_bytes') or 0 for r in rr),default=0),'missing_rss':sum(r.get('peak_rss_bytes') is None for r in rr),
                      'macro_expansions':sum((r['counts'] or {}).get('macro_expansion',0) for r in rr),'holds':sum(r['status'].startswith('BUDGET_HOLD') for r in rr)}
    train=[r for r in records if r['split']=='train']
    return {'status':'DEVELOPMENT_OBSERVED','independent_acceptance':'HOLD','G3':'REVIEW_REQUIRED_MATCHED_WORK_AND_FULL_COST',
       'records':len(records),'arithmetic_checks':arithmetic,'binding':binding,'native_success':native_success,'native_hold':native_hold,
       'native_work':native_work,'native_ms':native_ms,'native_control':native_control,'training_matches':len(training),
       'training_work':sum((r['counts'] or {}).get('work',0) for r in train),'training_unknown_work':sum(r['counts'] is None for r in train),
       'training_wall_ms':sum(r['process_wall_ms'] for r in train),'fit':fit_receipt,'library_sizes':{k:len(state[k]) for k in ('literal','raca')},
       'metrics':metrics,'elapsed_ms':(time.perf_counter()-start)*1000,
       'limits':['same-author fixed families','guided proposals not complete','observational index not general e-graph','primitive work proxy, fit/native/reload separately charged','no independent qualification']}
if __name__=='__main__':
    need(len(sys.argv)==5 and sys.argv[1]=='--reload','reload args')
    print(W.key(load_state(Path(sys.argv[2]),sys.argv[3],json.loads(sys.argv[4]))))
