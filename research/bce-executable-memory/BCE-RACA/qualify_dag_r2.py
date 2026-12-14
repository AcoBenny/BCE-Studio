"""DEV010R2 trusted campaign; separate autonomous and supervised tracks.
No historical replay or rule insertion; run only after separate authorization."""
import json,sys,time,hashlib,subprocess,shutil,threading,queue,re
from pathlib import Path
from collections import Counter
import dag_worker as W
import dag_r2_worker as R
import dag_r2_rational as P
import dag_r2_search as G
import dag_r1_library as L
import qualify_dag as D
import qualify_induction as I
import qualify_native as Q

HERE=Path(__file__).resolve().parent
FIXTURE=HERE/'DEV010R2_FIXTURES.json'
TRACKS=('auto','supervised')
LIBS=('literal_auto','raca_auto','literal_supervised','raca_supervised')
def need(x,msg):
    if not x:raise ValueError(msg)
def native_id(task_id):
    return 'r2_'+hashlib.sha256(task_id.encode()).hexdigest()[:16]
def adapted(task):
    return dict(task,id=native_id(task['id']))
def read():
    d=json.loads(FIXTURE.read_bytes());need(d['limits']==W.CAPS and len(d['tasks'])==90 and d['work_caps']==list(R.WORK_CAPS),'frozen corpus')
    tasks=d['tasks'];need(len({t['id'] for t in tasks})==90 and len({native_id(t['id']) for t in tasks})==90,'identity collision')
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
    # Structural split uses canonical typed alpha-renamed expression, not task ID.
    for family in {t['family'] for t in tasks}:
        shapes={phase:{W.key(W.pattern(D.authority(t,d['schema']))) for t in tasks if t['family']==family and t['split']==phase and t['kind']=='normal'} for phase in ('train','test','retention')}
        need([len(shapes[k]) for k in ('train','test','retention')]==[5,2,1],'structural support')
        need(not shapes['train']&shapes['test'] and not shapes['train']&shapes['retention'] and not shapes['test']&shapes['retention'],'structural overlap')
    return d
def worker_call(path,task,schema,arm,prior,macros,cap):
    req={'types':[schema[p][1] for p in task['roles']],'out':schema[task['root']][1],
         'observations':task['initial'],'pool':[r['x'] for r in task['pool']],
         'arm':arm,'prior':prior,'macros':[{'body':m['body'],'mode':m['mode']} for m in macros],'work_cap':cap}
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
                'complete_minimal_stratum':False,'guided':False,'macro_used':[],'peak_rss_bytes':None,'peak_python_bytes':None,'work_cap':cap}
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
    need(result['authority'] is False and result['labels']<=4 and result['work_cap']==cap,'authority/labels/work')
    need(bool(result['macro_used'])==result['guided'] and set(result['macro_used'])<={W.digest(m) for m in req['macros']},'actual macro lineage')
    need(result['observations']==task['initial']+selected,'observation provenance')
    if result['counts'] is not None:need(result['counts'].get('work',0)<=cap,'work cap')
    for raw in result['survivors']:
        e=W.tup(raw);W.validate(e,req['types'])
        need(e[0]==req['out'] and all(W.rendered(W.evaluate(e,r['x']))==r['y'] for r in result['observations']),'survivor consistency')
    if result['candidate'] is not None:
        if arm!='no_index':need(result['index']['policy']=='lossless-demand-buckets' and result['index']['global_index_complete'] is False,'index scope')
        need(result['candidate'] in result['survivors'],'candidate provenance')
        need(result['status'] in ('PROVISIONAL_GUIDED','PROVISIONAL_MINIMAL','PROVISIONAL_CLASS'),'candidate status')
        need(result['guided'] != result['complete_minimal_stratum'],'guided vs complete')
        if result['status']=='PROVISIONAL_MINIMAL':need(len(result['survivors'])==1,'false uniqueness')
        else:
            domain=P.box([r['x'] for r in result['observations']]+req['pool'],req['types'])
            need(all(P.equivalent(W.tup(result['candidate']),W.tup(e),req['types'],domain) for e in result['survivors']),'semantic proof')
    result.update({'task':task['id'],'split':task['split'],'seed':task['seed'],'family':task['family'],'kind':task['kind'],'arm':arm,
                   'request_sha256':W.digest(req),'process_wall_ms':(time.perf_counter()-start)*1000})
    result['frozen_sha256']=W.digest(result)
    return result
def fit_tracks(training):
    libraries={};cost={}
    for track in TRACKS:
        for mode,arm in (('literal','literal_'+track),('anti','raca_'+track)):
            t=time.perf_counter();cpu=time.process_time()
            lib,receipt=L.fit(training[track],mode)
            receipt.update(wall_ms=(time.perf_counter()-t)*1000,cpu_ms=(time.process_time()-cpu)*1000)
            libraries[arm]=lib;cost[arm]=receipt
    return libraries,cost
def load_state(path,expected,binding):
    s=json.loads(path.read_bytes())
    need(W.digest(s)==expected and s['binding']==binding and s['authority'] is False,'state binding/hash')
    need(set(s['training'])==set(TRACKS) and set(s['libraries'])==set(LIBS),'track schema')
    for track in TRACKS:
        for row in s['training'][track]:
            need(row['track']==track and row['split']=='train' and row['authority'] is False and row['origin']==('strict-autonomous-match' if track=='auto' else 'native-source-evaluator') and row['proofs'],'track provenance')
    libraries,_=fit_tracks(s['training'])
    need(W.key(libraries)==W.key(s['libraries']),'state reconstruction')
    return s
def controls():
    # New rational guard controls: same algebraic form with different domain.
    a=('L','input',0);b=('W','input',1)
    p=W.node('AREA','mul',a,b);d=W.node('L','div',p,b)
    need(P.equivalent(a,d,['L','W'],True),'positive cancellation')
    x=('X','input',0);y=('Y','input',1)
    q=W.node('AREA','mul',x,y);z=W.node('Y','div',q,x)
    need(not P.equivalent(y,z,['X','Y'],True),'signed cancellation unsafe')
    need(W.evaluate(z,['0','1'])[0]=='ZERO' and W.evaluate(y,['0','1'])[0]=='OK','zero witness')
    need(not P.equivalent(a,d,['L','W'],False),'outside proof box')
    # Guard from an intermediate positive type must not disappear.
    signed=W.node('L','add',x,y)
    need(not P.equivalent(signed,W.node('L','add',x,x),['X','Y'],True),'guard erasure')
    # New exhaustive-vs-goal set check only on a fresh small grammar.
    # Shared subnode counts are exact, not unfolded tree cost.
    types=['U','R'];seen=set();charge=lambda k:None
    g=G.Goal(types,charge,lambda es:seen.update(es),W.evaluate)
    levels=[{(t,'input',i) for i,t in enumerate(types)}]
    for n in (1,2):
        prior=set().union(*levels);found=set()
        for a in prior:
            for b in prior:
                if 1+len(W.nodes(a)|W.nodes(b))!=n:continue
                for op in W.OPS:
                    for t in W.legal_outputs(a[0],b[0],op):
                        e=W.node(t,op,a,b)
                        if W.unfolded(e)<=8:found.add(e)
        levels.append(found)
        for t in W.DIM:
            need(set(g.terms(t,n))=={e for e in found if e[0]==t},'goal completeness')
    obs=[{'x':['6','2'],'y':'3'},{'x':['9','3'],'y':'3'}]
    plain=set(g.root('I',1,obs,False));lazy=set(g.root('I',1,obs,True))
    need(lazy=={e for e in plain if all(W.rendered(W.evaluate(e,r['x']))==r['y'] for r in obs)},'lossless root filter')
    obs.append({'x':['8','2'],'y':'4'})
    need(set(g.root('I',1,obs,True))=={e for e in plain if all(W.rendered(W.evaluate(e,r['x']))==r['y'] for r in obs)},'refined root filter')
    # A same-value observation class must split when a new label distinguishes its members.
    a=('U','input',0);b=('U','input',1)
    gg=G.Goal(['U','U'],charge,lambda es:None,W.evaluate)
    oo=[{'x':['2','2'],'y':'2'}];bucket=gg.terms('U',0)
    need(len(gg.partition(('U',0),bucket,oo))==1,'lazy split initial')
    oo.append({'x':['2','3'],'y':'2'})
    need(len(gg.partition(('U',0),bucket,oo))==2,'lazy split refined')
    return ['positive-denominator-cancellation','signed-zero-refusal','domain-box-refusal','intermediate-guard-refusal','goal-vs-exhaustive-small-grammar','lazy-root-match','lazy-refinement','lazy-distinguishing-split']
def witnessed(n):
    if not n['plan']['compiled']:return None
    ids=set(n['graph']['rule_ids'])
    rows=[r for r in n['plan']['rows'] if r['verified'] and r['status']=='OK']
    # Five complete fixture entities; sixth intentionally missing one input.
    if len(rows)<5:return None
    if not all(ids<=set(r['proof_cells']) and r['proof_sha256'] and r['proof_sources_sha256'] for r in rows):return None
    return [{'proof_sha256':r['proof_sha256'],'proof_sources_sha256':r['proof_sources_sha256'],'goal':r['goal']} for r in rows]
def run(exe,sha,work,emit):
    start=time.perf_counter();work.mkdir();data=read();schema=data['schema']
    arithmetic=sum(D.separate_oracle(t,schema) for t in data['tasks'])
    emit('RACA_D10R2_CONTROLS',{'passed':controls(),'native_id_count':len(data['tasks'])})
    path=work/'worker';path.mkdir()
    names=('dag_worker.py','dag_r1_library.py','dag_r2_worker.py','dag_r2_search.py','dag_r2_rational.py')
    for name in names:shutil.copyfile(HERE/name,path/name)
    worker=path/'dag_r2_worker.py'
    binding={'fixture_sha256':Q.file_sha(FIXTURE),'sources':{n:Q.file_sha(path/n) for n in names},
             'engine_sha256':sha,'split':'r2-separate-tracks-v1'}
    records=[];training={k:[] for k in TRACKS};state=None;native_work=0;native_ms=0;native_success=0;native_hold=0;fit_receipt=None;native_train_work=0;native_train_ms=0;reloads=[]
    def campaign_limit():
        if time.perf_counter()-start>700:raise RuntimeError('campaign wall ceiling; partial evidence only')
    for phase in ('train','test','retention'):
        campaign_limit()
        if phase=='test':
            t0=time.perf_counter();cpu=time.process_time()
            libraries,cost=fit_tracks(training)
            fit_receipt={'arms':cost,'wall_ms':(time.perf_counter()-t0)*1000,'cpu_ms':(time.process_time()-cpu)*1000,'controller_peak_rss_bytes':R.peak_rss()}
            state={'binding':binding,'authority':False,'training':training,'libraries':libraries}
            expected=W.digest(state);state_path=work/'state.json';state_path.write_text(W.key(state),encoding='utf-8')
            need(state_path.stat().st_size<=W.CAPS['state_bytes'],'state cap')
            forged=dict(state,training={'auto':training['supervised'],'supervised':training['auto']});bad=work/'forged.json';bad.write_text(W.key(forged),encoding='utf-8')
            # If tracks happen to be empty/equal, force a real mutation.
            if W.digest(forged)==expected:
                forged['authority']=True;bad.write_text(W.key(forged),encoding='utf-8')
            for pp,bb in ((bad,binding),(state_path,dict(binding,split='stale'))):
                try:load_state(pp,expected,bb)
                except ValueError:pass
                else:raise ValueError('forgery accepted')
            emit('RACA_D10R2_STATE',{'state_sha256':expected,'bytes':state_path.stat().st_size,'fit':fit_receipt,
                   'training_counts':{k:len(v) for k,v in training.items()},'libraries':libraries,'forged':'PASS','stale':'PASS'})
        if phase in ('test','retention'):
            t0=time.perf_counter()
            child=subprocess.run([sys.executable,'-B',__file__,'--reload',str(state_path),expected,W.key(binding)],capture_output=True,text=True,timeout=30)
            need(child.returncode==0,'state restart')
            restored=json.loads(child.stdout)
            need(restored['state']==json.loads(W.key(state)),'state reconstruction mismatch')
            state=restored['state']
            receipt={'phase':phase,'state_sha256':expected,'wall_ms':(time.perf_counter()-t0)*1000,'reload_cpu_ms':restored['cpu_ms'],'reload_peak_rss_bytes':restored['peak_rss_bytes'],'status':'PASS'}
            reloads.append(receipt);emit('RACA_D10R2_RELOAD',receipt)
        for task in (t for t in data['tasks'] if t['split']==phase):
            arms=[]
            choices=[('goal_lazy',100000)] if phase=='train' else [(a,c) for c in R.WORK_CAPS for a in R.ARMS]
            for arm,cap in choices:
                campaign_limit()
                m=state['libraries'][arm] if state is not None and arm in LIBS else []
                r=worker_call(worker,task,schema,arm,{},m,cap);arms.append(r)
            target=None if task['kind']=='invalid' else D.authority(task,schema)
            types=[schema[p][1] for p in task['roles']]
            domain=P.box([r['x'] for k in ('initial','pool','holdout') for r in task[k]],types)
            for r in arms:
                ev_start=time.perf_counter();ev_cpu=time.process_time()
                e=W.tup(r['candidate']) if r['candidate'] is not None else None
                eval_nodes=Counter()
                def independent_eval(z,x):
                    eval_nodes['holdout_node']+=1
                    return W.parse(x[z[2]],z[0]) if z[1]=='input' else W.operate(z[0],z[1],independent_eval(z[2],x),independent_eval(z[3],x))
                preds=[] if e is None else [W.rendered(independent_eval(e,s['x'])) for s in task['holdout']]
                r['holdout_work']=dict(eval_nodes);r['holdout_wall_ms']=(time.perf_counter()-ev_start)*1000;r['holdout_cpu_ms']=(time.process_time()-ev_cpu)*1000
                r['holdout']={'coverage':len(preds),'correct':sum(v==s['y'] for v,s in zip(preds,task['holdout'])),'predictions':preds}
                verification=Counter();t0=time.perf_counter()
                r['semantic_match']=bool(e is not None and target is not None and P.equivalent(e,target,types,domain,lambda k:verification.update([k])) and r['holdout']['correct']==6)
                r['verification_work']=dict(verification);r['verification_ms']=(time.perf_counter()-t0)*1000
                r['source_matched']=False;r['exact_graph_candidate']=False;r['source_witnessed']=False
            if task['kind']=='normal':
                t0=time.perf_counter()
                try:
                    n=I.native_validate(exe,sha,work,adapted(task),schema,[],emit)
                    native_success+=1;native_work+=n['native_work'];native_ms+=n['wall_ms']
                    if phase=='train':native_train_work+=n['native_work'];native_train_ms+=n['wall_ms']
                    proof=witnessed(n)
                    for r in arms:
                        exact=r['candidate']==n['source_expression'] and r['holdout']['correct']==6 and proof is not None
                        r['exact_graph_candidate']=bool(exact)
                        r['source_matched']=bool(exact and r['complete_minimal_stratum'] and r['status']=='PROVISIONAL_MINIMAL')
                        r['source_witnessed']=proof is not None
                    emit('RACA_D10R2_NATIVE',{'task':task['id'],'adapter_id':native_id(task['id']),'status':n['status'],'binding':n['binding'],
                         'source_expression':n['source_expression'],'native_work':n['native_work'],'wall_ms':n['wall_ms'],'witnessed':proof is not None,
                         'rule_ids':n['graph']['rule_ids'],'proofs':proof})
                    if phase=='train' and proof is not None:
                        common={'task':task['id'],'split':'train','expression':n['source_expression'],'binding':n['binding'],
                                'rule_ids':n['graph']['rule_ids'],'proofs':proof,'source_matched':True,'authority':False}
                        # Supervised source extraction is deliberate, not learner induction.
                        training['supervised'].append(dict(common,track='supervised',origin='native-source-evaluator'))
                        if any(r['source_matched'] for r in arms):
                            training['auto'].append(dict(common,track='auto',origin='strict-autonomous-match'))
                except (ValueError,RuntimeError,AssertionError) as exc:
                    native_hold+=1;native_ms+=(time.perf_counter()-t0)*1000
                    if phase=='train':native_train_ms+=(time.perf_counter()-t0)*1000
                    emit('RACA_D10R2_NATIVE',{'task':task['id'],'adapter_id':native_id(task['id']),'status':'HOLD','reason':str(exc)[:300]})
            for r in arms:
                records.append(r);emit('RACA_D10R2_TASK',{k:v for k,v in r.items() if k not in ('survivors','observations')})
            if phase!='train':need(W.digest(state)==expected,'holdout state update')
    # New native witness controls only on new corpus.
    try:I.controls(exe,sha,work,adapted(data['tasks'][0]),schema,emit);native_control='PASS'
    except (ValueError,RuntimeError,AssertionError) as exc:native_control='HOLD';emit('RACA_D10R2_NATIVE_CONTROL_HOLD',{'reason':str(exc)[:300]})
    metrics={}
    for phase in ('test','retention'):
        for cap in R.WORK_CAPS:
            for arm in R.ARMS:
                for seed in data['seeds']:
                    rr=[r for r in records if r['split']==phase and r['work_cap']==cap and r['arm']==arm and r['seed']==seed]
                    normal=[r for r in rr if r['kind']=='normal'];neg=[r for r in rr if r['kind'] in ('invalid','conflicting')]
                    metrics[W.key([phase,cap,arm,seed])]={'normal':len(normal),'semantic':sum(r['semantic_match'] for r in normal),'source':sum(r['source_matched'] for r in normal),
                      'exact_graph_candidate':sum(r['exact_graph_candidate'] for r in normal),'guided':sum(r['guided'] for r in normal),
                      'correct':sum(r['holdout']['correct'] for r in normal),'coverage':sum(r['holdout']['coverage'] for r in normal),
                      'negative_abstain':sum(r['candidate'] is None for r in neg),'negative_total':len(neg),
                      'work':sum((r['counts'] or {}).get('work',0) for r in rr),'unknown_work':sum(r['counts'] is None for r in rr),
                      'normal_work':sum((r['counts'] or {}).get('work',0) for r in normal),'labels':sum(r['labels'] for r in rr),
                      'wall_ms':sum(r['process_wall_ms'] for r in rr),'cpu_ms':sum(r.get('cpu_ms',0) for r in rr),
                      'verification_ms':sum(r['verification_ms'] for r in rr),'verification_work':sum(sum(r['verification_work'].values()) for r in rr),
                      'holdout_work':sum(sum(r['holdout_work'].values()) for r in rr),'holdout_wall_ms':sum(r['holdout_wall_ms'] for r in rr),'holdout_cpu_ms':sum(r['holdout_cpu_ms'] for r in rr),
                      'peak_rss_bytes':max((r.get('peak_rss_bytes') or 0 for r in rr),default=0),'missing_rss':sum(r.get('peak_rss_bytes') is None for r in rr),
                      'peak_python_bytes':max((r.get('peak_python_bytes') or 0 for r in rr),default=0),
                      'macro_expansions':sum((r['counts'] or {}).get('macro_expansion',0) for r in rr),
                      'macro_used_tasks':sum(bool(r['macro_used']) for r in rr),'semantic_macro_used_tasks':sum(bool(r['macro_used']) and r['semantic_match'] for r in normal),
                      'index_skipped_products':sum((r.get('index') or {}).get('skipped_root_products',0) for r in rr),
                      'holds':sum(r['status'].startswith('BUDGET_HOLD') for r in rr)}
    train=[r for r in records if r['split']=='train']
    return {'status':'DEVELOPMENT_OBSERVED','independent_acceptance':'HOLD','G3':'REVIEW_TRACKS_SEPARATELY',
       'records':len(records),'arithmetic_checks':arithmetic,'binding':binding,'native_success':native_success,'native_hold':native_hold,
       'native_work':native_work,'native_ms':native_ms,'native_train_work':native_train_work,'native_train_ms':native_train_ms,'native_control':native_control,
       'training_counts':{k:len(v) for k,v in training.items()},'training_work':sum((r['counts'] or {}).get('work',0) for r in train),
       'training_unknown_work':sum(r['counts'] is None for r in train),'training_wall_ms':sum(r['process_wall_ms'] for r in train),
       'fit':fit_receipt,'reloads':reloads,'library_sizes':{k:len(state['libraries'][k]) for k in LIBS},
       'metrics':metrics,'elapsed_ms':(time.perf_counter()-start)*1000,
       'limits':['same-author fixed families','supervised source extraction not autonomous learning','guided proposals not complete','lossless demanded buckets only','primitive work proxy, fit/native/reload separately charged','no independent qualification']}
if __name__=='__main__':
    need(len(sys.argv)==5 and sys.argv[1]=='--reload','reload args')
    t0=time.process_time()
    s=load_state(Path(sys.argv[2]),sys.argv[3],json.loads(sys.argv[4]))
    print(W.key({'state':s,'cpu_ms':(time.process_time()-t0)*1000,'peak_rss_bytes':R.peak_rss()}))
