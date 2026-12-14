"""DEV006 one finite native plan comparison; public synthetic fixtures only."""
import argparse
import json
import subprocess
import sys
import time
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch
import qualify_native as Q
import structural as R
import executable_catalog as E
import coordinator
import mb6_native

def need(ok,msg):
    if not ok: raise ValueError(msg)

def bound(lab,sha):
    return {**Q.binding(lab)[0],'engine_sha256':sha,'policy':'raca-executable-v1'}

def case(pred,entity,value):
    goal=[pred,entity,'?v']
    return {'goal':goal,'status':'UNKNOWN' if value is None else 'OK',
            'matches':[] if value is None else [[pred,entity,str(value)]]}

def group(lab,exe,sha,cases,mode,descriptor=None):
    start=time.perf_counter_ns()
    snap=Q.binding(lab)[0]
    goals=[c['goal'] for c in cases]
    need(0<len(goals)<=24 and len(goals)*800<=19200,'Group size')
    if mode=='direct':
        requests=[Q.query(g) for g in goals]
    else:
        request={'op':'raca_plan_batch','goals':goals,'budget':20000,'per_goal':800,'mode':mode}
        if descriptor is not None: request['expected']=descriptor
        requests=[request]
    run,identity,manifest,cells,_=Q.session(lab,exe,sha,requests,snap)
    binding={**identity,'engine_sha256':sha,'policy':'raca-executable-v1'}
    if mode=='direct':
        responses=run['values']
        env={'compiled':False,'descriptor':None,'fallback_reason':None,'compile_work':0,'complete':True}
    else:
        env=run['values'][0]
        need(env['complete'] is True and env['work']<=20000,'Shared work receipt')
        responses=env['results']
    rows=[]
    for c,v in zip(cases,responses,strict=True):
        row=Q.receipt(c['goal'],v,800,binding,manifest,cells)
        if c.get('status') is not None:
            need(Q.status_matches(row)==(c['status'],sorted(c['matches'])),'Oracle '+str(c))
        need(row['charged_work'] is not None,'Unknown charge')
        rows.append({**{k:row[k] for k in ('goal','status','matches','verified','charged_work','proof_sha256','proof_sources_sha256','cache_hit','solver')},
                     'proof_cells':sorted({x['cell'] for x in v['proof']})})
    work=sum(r['charged_work'] for r in rows)+env['compile_work']
    if mode!='direct':need(work==env['work'],'Charge mismatch')
    return {'mode':mode,'binding':binding,'descriptor':env['descriptor'],'compiled':env['compiled'],
            'fallback_reason':env['fallback_reason'],'complete':True,'compile_work':env['compile_work'],
            'work':work,'wall_ms':(time.perf_counter_ns()-start)/1e6,'rows':rows}

def equal(a,b):
    keys=('goal','status','matches','verified')
    need([[r[k] for k in keys] for r in a['rows']]==[[r[k] for k in keys] for r in b['rows']],
         'Semantic comparison mismatch')

def seed(lab,facts,rules=()):
    if rules:Q.seed(lab,[],rules)
    for i in range(0,len(facts),24):Q.seed(lab,facts[i:i+24])

def fixture():
    facts=[]; train=[]; test=[]
    # Distinct signed/fractional values; missing inputs and an exact guard
    # rejection for >128-character output. Inputs must pass the Studio 64-character admission cap.
    # The intermediate current remains representable. All labels frozen by rational oracle.
    for i in range(16):
        e=f'd6_power_{i}'
        v=Fraction((-1 if i%2 else 1)*(i+1),i%4+1)
        if i==4:v=Fraction(0)
        if i==15:v=Fraction(10**62)
        r=Fraction(i%5+1,i%3+1)
        if i==15:
            r=Fraction(1,10**60)
            need(len(str(v))<=64 and len(str(r))<=64
                 and len(str(v/r))<=128 and len(str(v*v/r))>128,
                 'Guard rejection fixture must pass fact admission and reject only final output')
        if i!=13:facts.append(['voltage',e,str(v)])
        if i!=14:facts.append(['resistance',e,str(r)])
        value=v*v/r if i not in (13,14,15) else None
        (train if i<4 else test).append(case('power',e,value))
    return facts,train,test

def fold_preview(lab,exe,sha):
    _,_,manifest,cells=Q.binding(lab)
    rules=[(cid,b) for cid,b in cells.items() if b['kind']=='rule']
    outer=next((cid,b) for cid,b in rules if b['head'][0]=='power')
    inner=next((cid,b) for cid,b in rules if b['head'][0]=='current')
    at=next(i for i,a in enumerate(outer[1]['body']) if a[0]=='current')
    run,*_=Q.session(lab,exe,sha,[{'op':'raca_fold','outer':outer[0],'inner':inner[0],'at':at}],Q.binding(lab)[0])
    fold=run['values'][0]
    need(fold['candidate_id']==Q.digest(fold['candidate']) and
         fold['dependencies']==[outer[0],inner[0]] and all(manifest['sources'].get(cid) for cid in fold['dependencies']),
         'FOLD binding')
    Q.P.macro_check({**fold['candidate'],'kind':'macro','deps':fold['dependencies'],'at':at},cells)
    return fold

def deny(fn,msg):
    try:fn()
    except ValueError as err:
        need(msg in str(err),'Wrong rejection '+str(err))
        return str(err)
    raise ValueError('Expected rejection '+msg)

def reload_child(exe,sha,labpath,recordpath):
    _,_,test=fixture()
    with Q.Lab(labpath,exe) as lab:
        record=E.load(recordpath,bound(lab,sha))
        result=group(lab,exe,sha,test,'plan',record['descriptor'])
        need(result['compiled'] and E.capture(result['binding'],result)['symbol']==record['symbol'],'Recompiled symbol differs')
        return result

def run(exe,sha,work):
    start=time.perf_counter_ns()
    work.mkdir()
    folder=work/'derived';folder.mkdir()
    facts,train,test=fixture()
    result={'status':'HOLD','independent_acceptance':'HOLD','lanes':{},'controls':{},'refinements':[]}
    with Q.Lab(Q.initialize(work/'lab'),exe) as lab:
        seed(lab,facts,('ohm-current','electrical-power'))
        original=Q.binding(lab)[0]
        t0=time.perf_counter_ns()
        fold=fold_preview(lab,exe,sha)
        preview_ms=(time.perf_counter_ns()-t0)/1e6
        training=group(lab,exe,sha,train,'plan')
        direct_train=group(lab,exe,sha,train,'direct');equal(training,direct_train)
        need(training['compiled'],'Training plan not executable')
        need(all(set(fold['dependencies'])<=set(r['proof_cells']) for r in training['rows']),'Original FOLD dependencies')
        t0=time.perf_counter_ns()
        record=E.capture(training['binding'],training,fold)
        path=R.persist(folder,record)
        persistence_ms=(time.perf_counter_ns()-t0)/1e6
    t0=time.perf_counter_ns()
    child=subprocess.run([sys.executable,'-B',__file__,'--reload','--engine',str(exe),'--sha',sha,
                         '--lab',str(lab.path),'--record',str(path)],capture_output=True,encoding='utf-8',timeout=60)
    need(child.returncode==0,'Reload child failed: '+child.stderr[-3000:])
    restarted=json.loads(child.stdout)
    restart_ms=(time.perf_counter_ns()-t0)/1e6
    with Q.Lab(work/'lab',exe) as lab:
        need(Q.binding(lab)[0]==original,'Snapshot changed during restart')
        # Same immutable snapshot and new entities, same native proof verifier.
        lanes=[]
        for i in range(3):
            order=('direct','indexed','plan')
            arms={m:group(lab,exe,sha,test,m,record['descriptor'] if m!='direct' else None)
                  for m in order[i:]+order[:i]}
            equal(arms['direct'],arms['plan']);equal(arms['direct'],arms['indexed'])
            need(arms['plan']['compiled'] and arms['indexed']['compiled'],'Held-out plan fallback')
            lanes.append(arms)
        equal(restarted,lanes[0]['direct'])
        need(restarted['compiled'],'Restart plan fallback')
        result['lanes']['power']=lanes
        result['controls']['restart']={'status':'PASS','distinct_python_process':True,'row_count':len(restarted['rows']),
                                     'descriptor':restarted['descriptor'],'wall_ms':restart_ms}
        result['record']=record
        result['record_bytes']=path.stat().st_size
        result['training']={'plan':training,'direct':direct_train,'fold':fold}
        result['restarted']=restarted
        result['lifecycle']={'preview_ms':preview_ms,'persist_ms':persistence_ms,'restart_ms':restart_ms,
                             'plan_train_plus_reload_native_work':training['work']+restarted['work'],
                             'direct_train_plus_test_native_work':direct_train['work']+lanes[0]['direct']['work'],
                             'plan_observed_wall_ms':preview_ms+training['wall_ms']+persistence_ms+restart_ms,
                             'direct_observed_wall_ms':direct_train['wall_ms']+lanes[0]['direct']['wall_ms'],
                             'preview_native_work':'not exposed by existing FOLD API'}
        # Forged descriptor rejected by native recertification; low total budget
        # cannot expose partial results. Transport HOLD is not an accepted answer.
        forged=json.loads(R.canonical(record['descriptor']));forged['steps'][-1]['rule']='0'*64
        for label,request in [('forged_plan',{'op':'raca_plan_batch','goals':[test[0]['goal']],
                      'budget':800,'per_goal':800,'mode':'plan','expected':forged}),
                      ('shared_budget',{'op':'raca_plan_batch','goals':[test[0]['goal'],test[1]['goal']],
                      'budget':1,'per_goal':800,'mode':'plan'})]:
            rejected,*_=Q.session(lab,exe,sha,[request],original,True)
            need(rejected['status']=='HOLD','Expected HOLD '+label)
            result['controls'][label]={'status':'PASS','reason':rejected.get('reason')}
        # Counterexamples to global eligibility. Each is a fresh revision.
        # Baseline oracle for these controls is exact native MATCH (not a learned label).
        goal={'goal':train[0]['goal'],'status':None}
        mutations=[
            ('stored_output',lambda:Q.seed(lab,[['power','d6_unrelated','7']])),
            ('multiple_input',lambda:Q.seed(lab,[['voltage','d6_power_1','99']])),
            ('contrary',lambda:Q.fixture_body(lab,Q.C.fact('!power','d6_power_0','1'))),
            ('alternative_rule',lambda:Q.fixture_body(lab,Q.C.rule(['power','?c','?p'],
                 [['current','?c','?i'],['voltage','?c','?u']],[['calc','mul','P','?u','?i','?p']])))
        ]
        for label,mutate in mutations:
            mutate()
            identity=bound(lab,sha)
            stale=deny(lambda:E.load(path,identity),'Stale')
            direct=group(lab,exe,sha,[goal],'direct')
            fallback=group(lab,exe,sha,[goal],'plan')
            equal(direct,fallback)
            need(not fallback['compiled'],'Unsafe structure admitted '+label)
            exception=E.refine(record,identity,fallback)
            ep=R.persist(folder,exception)
            recovered=R.read_catalog(ep,identity)
            need(E.route(recovered,identity,'power')=='direct','Counterexample not reused')
            routed=group(lab,exe,sha,[goal],'direct')
            equal(direct,routed)
            Q.restore(lab,original['revision'])
            new=bound(lab,sha)
            need(new['db_sha256']==record['binding']['db_sha256'] and new['revision']!=record['binding']['revision'],
                 'Restore identity')
            need(E.route(recovered,new,'power')=='certify','Exception leaked revision')
            deny(lambda:E.load(path,new),'Stale')
            result['refinements'].append({'label':label,'exception':exception,'direct':direct,'fallback':fallback,
                                          'routed':routed,'stale_reason':stale})
        # Fresh shape, not the previously composed power operator.
    with Q.Lab(Q.initialize(work/'second'),exe) as lab:
        values=[(6,2),(-9,-3),(7,0),(0,2),(-4,2),(Fraction(3,2),Fraction(1,2)),(8,None),(None,2)]
        facts=[]; cases=[]
        for i,(v,c) in enumerate(values):
            e=f'd6_resistance_{i}'
            if v is not None:facts.append(['voltage',e,str(v)])
            if c is not None:facts.append(['current',e,str(c)])
            r=Fraction(v)/Fraction(c) if v is not None and c not in (None,0) else None
            cases.append(case('resistance',e,r if r is not None and r>0 else None))
        seed(lab,facts)
        Q.fixture_body(lab,Q.C.rule(['resistance','?c','?r'],
                 [['voltage','?c','?u'],['current','?c','?i']],[['calc','div','R','?u','?i','?r']]))
        arms={m:group(lab,exe,sha,cases,m) for m in ('direct','indexed','plan')}
        equal(arms['direct'],arms['plan']);equal(arms['direct'],arms['indexed'])
        need(arms['plan']['compiled'],'New operator shape not compiled')
        result['lanes']['resistance']=[arms]
    result['status']='PASS_DEVELOPMENT'
    result['elapsed_ms']=(time.perf_counter_ns()-start)/1e6
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--reload',action='store_true',required=True)
    p.add_argument('--engine',type=Path,required=True)
    p.add_argument('--sha',required=True)
    p.add_argument('--lab',type=Path,required=True)
    p.add_argument('--record',type=Path,required=True)
    a=p.parse_args()
    need(Q.file_sha(a.engine)==a.sha,'Reload engine hash')
    with patch.object(Q,'ENGINE_SHA256',a.sha),patch.object(coordinator,'ENGINE_SHA256',a.sha),patch.object(mb6_native,'ENGINE_SHA256',a.sha):
        print(json.dumps(reload_child(a.engine,a.sha,a.lab,a.record),sort_keys=True))
