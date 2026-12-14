"""DEV009 trusted controller. Worker receives types, observations, unlabeled pool and prior only."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch
import qualify_native as Q
import qualify_executable as D
import qualify_abstraction as V
import abstraction as A
import structural as R
import executable_catalog as E

HERE=Path(__file__).resolve().parent
FIXTURE=HERE/'DEV009_FIXTURES.json'
ARMS=('mdl','fixed','frequency','frequency_active','raca','no_meta','no_active')
ADAPT=('frequency','frequency_active','raca','no_active')
CAP=20000
LIMITS={'max_ops':2,'max_candidates':4096,'max_generation':100000,'shortlist':32,
        'max_evaluations_per_round':4096,'max_labels':4,'rounds':3}

def need(ok,msg):
    if not ok:raise ValueError(msg)
def empty():return {'ops':{},'roots':{},'motifs':{}}
def key(x):return json.dumps(x,separators=(',',':'),sort_keys=True)
def expr(t,op,a,b):
    if op in ('add','mul') and key(a)>key(b):a,b=b,a
    return [t,op,a,b]
def shape(e):
    if e[1]=='input':return 'x'
    a,b=shape(e[2]),shape(e[3])
    if e[1] in ('add','mul'):a,b=sorted((a,b))
    return e[1]+'('+a+','+b+')'
def add_prior(prior,e):
    def inc(table,k):table[k]=table.get(k,0)+1
    inc(prior['roots'],e[1])
    def walk(x):
        if x[1]=='input':return
        inc(prior['ops'],x[1]);inc(prior['motifs'],shape(x));walk(x[2]);walk(x[3])
    walk(e)
def validate_expr(e,types):
    need(type(e) is list and len(e) in (3,4) and e[0] in A.DIM,'Expression shape')
    if e[1]=='input':
        need(len(e)==3 and type(e[2]) is int and 0<=e[2]<len(types) and types[e[2]]==e[0],'Input role')
        return 0
    need(len(e)==4 and e[1] in ('mul','div','add'),'Expression op')
    n=1+validate_expr(e[2],types)+validate_expr(e[3],types)
    A.dimensions(e[0],e[2][0],e[3][0],e[1])
    need(n<=2 and e==expr(e[0],e[1],e[2],e[3]),'Bound/canonical expression')
    return n
def calc(t,op,a,b):
    if a is None or b is None:return None
    if op=='div' and b==0:return None
    v={'add':lambda:a+b,'mul':lambda:a*b,'div':lambda:a/b}[op]()
    if (t in A.POS and v<=0) or len(str(v))>128 or max(v.numerator.bit_length(),v.denominator.bit_length())>4096:return None
    return v
def predict(e,x):
    if e[1]=='input':return Fraction(x[e[2]]) if x[e[2]] is not None else None
    return calc(e[0],e[1],predict(e[2],x),predict(e[3],x))
def label(e,x):
    v=predict(e,x);return None if v is None else str(v)
def verify_fixture(data):
    need(data['limits']==LIMITS and len(data['tasks'])==17,'Frozen campaign shape')
    schema=data['schema'];checked=0
    for task in data['tasks']:
        for block in ('initial','pool','holdout'):
            for i,sample in enumerate(task[block]):
                if task['kind']=='invalid' or (task['kind']=='conflicting' and block=='initial' and i==1):continue
                vals={p:Fraction(v) for p,v in zip(task['roles'],sample['x'],strict=True)}
                for out,op,left,right in task['rules']:
                    A.dimensions(schema[out][1],schema[left][1],schema[right][1],op)
                    vals[out]=calc(schema[out][1],op,vals.get(left),vals.get(right))
                v=vals.get(task['root']);need(sample['y']==(None if v is None else str(v)),'Frozen arithmetic '+task['id'])
                checked+=1
        if task['kind'] not in ('conflicting',):
            a={key(s['x']) for s in task['initial']+task['pool']}
            b={key(s['x']) for s in task['holdout']};need(not a&b,'Split leakage')
    return checked
def worker_call(worker,request):
    # Separate script copied into a directory containing no target files. -I
    # disables PYTHONPATH/user site. Not an OS sandbox or independent blindness.
    raw=key(request).encode();need(len(raw)<=65536,'Worker request cap')
    start=time.perf_counter_ns()
    run=subprocess.run([sys.executable,'-I','-B',str(worker)],input=raw,
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=worker.parent,timeout=10)
    need(run.returncode==0 and len(run.stdout)<=65536,'Worker failed '+run.stderr[-2000:].decode(errors='replace'))
    result=json.loads(run.stdout);wall=(time.perf_counter_ns()-start)/1e6
    need(result.get('authority') is False and result['evaluated']<=32 and result['generation']<=100000
         and result['evaluations']<=4096 and result['universe']<=4096,'Worker cap/authority')
    need(len(result['survivors'])<=32,'Survivor cap')
    # Independently validate grammar and consistency of every reported survivor.
    for e in result['survivors']:
        validate_expr(e,request['types']);need(e[0]==request['out'],'Output type')
        need(all(label(e,row['x'])==row['y'] for row in request['observations']),'Inconsistent survivor')
    candidate=result['candidate']
    if candidate is not None:
        need(candidate in result['survivors'] and result['status']=='PROVISIONAL_MINIMAL','Candidate consistency')
        counts=[validate_expr(e,request['types']) for e in result['survivors']]
        need(counts.count(min(counts))==1 and validate_expr(candidate,request['types'])==min(counts),'Ambiguous minimum')
    return result,wall
def discover(worker,task,schema,arm,prior):
    started=time.perf_counter_ns()
    types=[schema[p][1] for p in task['roles']];out=schema[task['root']][1]
    obs=list(task['initial']);pool=list(task['pool']);chosen=[];rounds=[]
    for step in range(3):
        request={'types':types,'out':out,'observations':obs,'pool':[r['x'] for r in pool],
                 'arm':arm,'prior':prior if arm in ADAPT else empty()}
        result,wall=worker_call(worker,request)
        # Input digests bind exact messages without exposing target bodies to worker.
        rounds.append({'request_sha256':R.identity(request),'response':result,
                       'worker_process_wall_ms':wall,'observations':len(obs)})
        j=result['next']
        if j is None:break
        need(step<2 and type(j) is int and 0<=j<len(pool) and len(obs)<4,'Label budget')
        row=pool.pop(j);obs=obs+[row];chosen.append(row)
    result=rounds[-1]['response']
    # No heldout values or target source passed to worker, including later rounds.
    return {'arm':arm,'task':task['id'],'types':types,'out':out,'authority':False,
            'observations':obs,'selected':chosen,'rounds':rounds,'candidate':result['candidate'],
            'status':result['status'],'scope':result['scope'],'survivors':result['survivors'],
            'labels':len(obs),'generation':sum(r['response']['generation'] for r in rounds),
            'evaluations':sum(r['response']['evaluations'] for r in rounds),
            'wall_ms':(time.perf_counter_ns()-started)/1e6,
            'prior_sha256':R.identity(prior if arm in ADAPT else empty())}
def score(record,task):
    e=record['candidate'];start=time.perf_counter_ns()
    if e is None:return {'coverage':0,'correct':0,'predictions':[],'wall_ms':(time.perf_counter_ns()-start)/1e6}
    predictions=[label(e,s['x']) for s in task['holdout']]
    return {'coverage':len(predictions),'correct':sum(v==s['y'] for v,s in zip(predictions,task['holdout'],strict=True)),
            'predictions':predictions,'wall_ms':(time.perf_counter_ns()-start)/1e6}
def graph_expr(graph,roles):
    def walk(i):
        n=graph['nodes'][i]
        if n['op']=='input':
            p=graph['roles'][str(i)];need(p in roles,'Unknown leaf')
            return [n['type'],'input',roles.index(p)]
        return expr(n['type'],n['op'],walk(n['args'][0]),walk(n['args'][1]))
    return walk(graph['root'])
def native_validate(exe,sha,work,task,schema,records,emit):
    # Only after all candidate records for this task are frozen.
    if task['kind']=='invalid':
        return {'status':'HOLD_NO_SOURCE_AUTHORITY','source_expression':None,'native_work':0,
                'wall_ms':0,'authority':False,'admitted_arms':[]}
    start=time.perf_counter_ns()
    spec={'id':'d9_'+task['id'],'root':task['root'],'rules':task['rules'],
          'inputs':{p:[row['x'][i] for row in task['holdout']] for i,p in enumerate(task['roles'])},
          'expected':[row['y'] for row in task['holdout']]}
    # V.fixture intentionally drops one input in last entity. Compute that
    # separate native missing-input expectation from original source, not learner.
    values={p:Fraction(task['holdout'][-1]['x'][i]) for i,p in enumerate(task['roles']) if i!=0}
    for out,op,left,right in task['rules']:
        values[out]=calc(schema[out][1],op,values.get(left),values.get(right))
    v=values.get(task['root']);spec['expected'][-1]=None if v is None else str(v)
    with Q.Lab(Q.initialize(work/('native-'+task['id'])),exe) as lab:
        cases,_=V.fixture(lab,spec,schema)
        direct=V.execute(lab,exe,sha,cases,'direct')
        plan=V.execute(lab,exe,sha,cases,'plan',CAP-direct['work'])
        D.equal(direct,plan)
        _,_,manifest,cells=Q.binding(lab)
        graph=A.extract(task['root'],cells,schema)
        authority=graph_expr(graph,task['roles'])
        need(all(manifest['sources'].get(cid) for cid in graph['rule_ids']),'Unbound rule source')
        if plan['compiled']:
            need(sorted(x['rule'] for x in plan['descriptor']['steps'] if x['rule'] is not None)==graph['rule_ids'],
                 'Plan identity')
        matches=[r['arm'] for r in records if r['candidate']==authority and r['holdout']['correct']==6
                 and r['status']=='PROVISIONAL_MINIMAL' and plan['compiled']]
        # The exact source graph, not the learned expression, is the verified plan.
        # Structural equality permits a reference, never a new canonical rule.
        binding=plan['binding'];descriptor=E.capture(binding,plan) if plan['compiled'] else None
        return {'status':'EXACT_SOURCE_COMPARISON','source_expression':authority,'graph':graph,
                'binding':binding,'descriptor':descriptor,'direct':direct,'plan':plan,
                'admitted_arms':matches,'native_work':direct['work']+plan['work'],
                'wall_ms':(time.perf_counter_ns()-start)/1e6,'authority':False}
def rebuild(records):
    priors={a:empty() for a in ARMS}
    for row in records:
        need(row['arm'] in ARMS and row['authority'] is False,'Derived record authority')
        if row['source_matched']:
            need(row['candidate'] is not None,'Missing matched expression')
            validate_expr(row['candidate'],row['types'])
            add_prior(priors[row['arm']],row['candidate'])
    return priors
def reload_state(path,binding,expected):
    payload=R.read_catalog(path,binding)
    need(R.identity(payload)==expected and payload['kind']=='induction-priors','State hash/binding')
    need(rebuild(payload['training'])==payload['priors'],'Prior reconstruction')
    return payload
def controls(exe,sha,work,task,schema,emit):
    # Focused changed dependency: native descriptor bound to real revision.
    spec={'id':'d9_control','root':task['root'],'rules':task['rules'],
          'inputs':{p:[row['x'][i] for row in task['holdout']] for i,p in enumerate(task['roles'])},
          'expected':[row['y'] for row in task['holdout']]}
    spec['expected'][-1]=None
    with Q.Lab(Q.initialize(work/'control-native'),exe) as lab:
        cases,_=V.fixture(lab,spec,schema)
        g=V.execute(lab,exe,sha,cases[:1],'plan');need(g['compiled'],'Control compile')
        folder=work/'control-derived';folder.mkdir()
        record=E.capture(g['binding'],g);path=R.persist(folder,record)
        original=Q.binding(lab)[0]
        _,_,_,cells=Q.binding(lab);cid=next(k for k,b in cells.items() if b['kind']=='fact')
        Q.revoke(lab,cid);D.deny(lambda:E.load(path,V.bound(lab,sha)),'Stale')
        Q.restore(lab,original['revision']);D.deny(lambda:E.load(path,V.bound(lab,sha)),'Stale')
        need(Q.binding(lab)[0]['db_sha256']==original['db_sha256'],'Restore bytes')
        forged=json.loads(R.canonical(record['descriptor']));forged['steps'][-1]['rule']='0'*64
        req={'op':'raca_plan_batch','goals':[cases[0]['goal']],'budget':800,'per_goal':800,'mode':'plan','expected':forged}
        rejected,*_=Q.session(lab,exe,sha,[req],Q.binding(lab)[0],True)
        need(rejected['status']=='HOLD','Forged plan accepted')
        D.deny(lambda:V.execute(lab,exe,sha,cases[:1],'direct',1),'Insufficient residual allocation')
        emit('RACA_INDUCTION_CONTROL',{'name':'source-revocation-restoration-forgery-budget','status':'PASS',
              'native_work':g['work'],'negative_rejection_reason':rejected.get('reason')})
def run(exe,sha,work,emit):
    start=time.perf_counter_ns();work.mkdir()
    data=json.loads(FIXTURE.read_bytes());schema=data['schema']
    arithmetic=verify_fixture(data)
    worker_dir=work/'isolated-learner';worker_dir.mkdir()
    worker=worker_dir/'learner.py';shutil.copyfile(HERE/'induction_worker.py',worker)
    worker_sha=Q.file_sha(worker)
    binding={'fixture_sha256':Q.file_sha(FIXTURE),'worker_sha256':worker_sha,'engine_sha256':sha,
             'split':'train-only-prior-v1'}
    folder=work/'derived';folder.mkdir()
    priors={a:empty() for a in ARMS};training=[];results=[];native=[]
    for split in ('train','test'):
        if split=='test':
            payload={'format':R.FORMAT,'kind':'induction-priors','binding':binding,'authority':False,
                     'training':training,'priors':priors}
            t=time.perf_counter_ns();path=R.persist(folder,payload);expected=R.identity(payload)
            persist_ms=(time.perf_counter_ns()-t)/1e6
            t=time.perf_counter_ns()
            child=subprocess.run([sys.executable,'-B',__file__,'--reload-state',str(path),
                 '--binding',key(binding),'--expected',expected],capture_output=True,encoding='utf-8',timeout=60)
            need(child.returncode==0,'Prior restart failure '+child.stderr[-2000:])
            restored=json.loads(child.stdout)
            need(restored==priors,'Reloaded prior drift');priors=restored
            restart_ms=(time.perf_counter_ns()-t)/1e6
            forged=json.loads(R.canonical(payload));forged['priors']['raca']['ops']['mul']=999
            forged_path=R.persist(folder,forged)
            D.deny(lambda:reload_state(forged_path,binding,expected),'State hash/binding')
            D.deny(lambda:R.read_catalog(path,{**binding,'split':'changed'}),'Stale')
            # Retain exact prior observations from source-matched earlier tasks.
            retention={a:{'matched':0,'retained':0,'evaluations':0} for a in ARMS}
            t=time.perf_counter_ns()
            for row in training:
                if not row['source_matched']:continue
                rec=retention[row['arm']];rec['matched']+=1
                rec['evaluations']+=len(row['observations'])
                rec['retained']+=int(all(label(row['candidate'],o['x'])==o['y'] for o in row['observations']))
            retention_ms=(time.perf_counter_ns()-t)/1e6
            frozen_prior=R.identity(priors)
            emit('RACA_INDUCTION_STATE',{'binding':binding,'state_sha256':expected,'bytes':path.stat().st_size,
                'persist_ms':persist_ms,'restart_ms':restart_ms,'retention_ms':retention_ms,'retention':retention,
                'priors':priors,'restart':'PASS','forged':'PASS','stale':'PASS'})
        for j,task in enumerate(t for t in data['tasks'] if t['split']==split):
            arms=[]
            for arm in ARMS[j%len(ARMS):]+ARMS[:j%len(ARMS)]:
                record=discover(worker,task,schema,arm,priors[arm])
                record['frozen_sha256']=R.identity(record)
                # Record candidate freeze before any access to target rule body
                # by the validation stage. Parent has fixture; worker does not.
                record['holdout']=score(record,task)
                arms.append(record)
            validation=native_validate(exe,sha,work,task,schema,arms,emit)
            native.append({'task':task['id'],'split':split,**validation})
            emit('RACA_INDUCTION_NATIVE',native[-1])
            for record in arms:
                record['source_matched']=record['arm'] in validation['admitted_arms']
                record['split']=split
                record['kind']=task['kind']
                if split=='train':
                    training.append({'arm':record['arm'],'task':record['task'],'types':record['types'],
                        'candidate':record['candidate'],'observations':record['observations'],
                        'source_matched':record['source_matched'],'authority':False,
                        'freeze':record['frozen_sha256'],'binding':validation.get('binding')})
                    if record['source_matched']:add_prior(priors[record['arm']],record['candidate'])
                results.append(record);emit('RACA_INDUCTION_TASK',record)
            if split=='test':need(R.identity(priors)==frozen_prior,'Holdout prior update')
    controls(exe,sha,work,data['tasks'][0],schema,emit)
    metrics={}
    for arm in ARMS:
        metrics[arm]={}
        for split in ('train','test'):
            rows=[r for r in results if r['arm']==arm and r['split']==split]
            metrics[arm][split]={'tasks':len(rows),'source_matches':sum(r['source_matched'] for r in rows),
                'proposals':sum(r['candidate'] is not None for r in rows),
                'holdout_correct':sum(r['holdout']['correct'] for r in rows),
                'holdout_coverage':sum(r['holdout']['coverage'] for r in rows),'holdout_total':6*len(rows),
                'labels':sum(r['labels'] for r in rows),'generation':sum(r['generation'] for r in rows),
                'evaluations':sum(r['evaluations'] for r in rows),'learner_wall_ms':sum(r['wall_ms'] for r in rows),
                'scoring_wall_ms':sum(r['holdout']['wall_ms'] for r in rows)}
    return {'status':'PASS_DEVELOPMENT','independent_acceptance':'HOLD','metrics':metrics,'binding':binding,
            'fixture_arithmetic_checks':arithmetic,'worker_processes':sum(len(r['rounds']) for r in results),
            'task_records':len(results),'native_shared_work':sum(r['native_work'] for r in native),
            'native_shared_wall_ms':sum(r['wall_ms'] for r in native),'persistence_ms':persist_ms,
            'restart_ms':restart_ms,'retention_ms':retention_ms,'retention':retention,
            'elapsed_ms':(time.perf_counter_ns()-start)/1e6,
            'scope':'bounded candidate shortlist; provisional only; native validation shared across arms, not seven distinct runs'}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--reload-state',type=Path,required=True)
    p.add_argument('--binding',required=True);p.add_argument('--expected',required=True)
    a=p.parse_args()
    print(json.dumps(reload_state(a.reload_state,json.loads(a.binding),a.expected)['priors'],sort_keys=True))
