"""DEV007 prospective replay campaign on unchanged DEV006 native runtime.
Synthetic snapshots only. No background replay, rule admission, or answer cache."""
import argparse
import json
import math
import statistics
import subprocess
import sys
import time
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch
import qualify_native as Q
import qualify_executable as D
import structural as R
import dream_policy as P
import coordinator
import mb6_native

CAP=20000
SEED=20261214
LANES=('hot','shift','sparse','conflict')
ARMS=P.ARMS

def need(ok,msg):
    if not ok: raise ValueError(msg)

def bound(lab,sha):
    return {**Q.binding(lab)[0],'engine_sha256':sha,'policy':'raca-executable-v1'}

def case(root,entity,value,unsafe=False):
    return {'goal':[root,entity,'?v'],'status':None if unsafe else 'UNKNOWN' if value is None else 'OK',
            'matches':[] if value is None else [[root,entity,str(value)]]}

def fixture(lane,ep):
    reverse=ep>=2 and lane in ('shift','sparse')
    roots=('voltage','power') if reverse else ('current','power')
    leaf='current' if reverse else 'voltage'
    facts=[]; cases={root:[] for root in roots}
    for i in range(10):
        entity=f'd7_{lane}_{ep}_{i}'
        x=Fraction((ep+2+i)*(-1 if i%2 else 1),i%4+1)
        if i==3:x=Fraction(0)
        res=Fraction(i%5+1,i%3+1)
        if i==9:
            x=Fraction(10**62)
            res=Fraction(10**62) if reverse else Fraction(1,10**60)
        if i!=8:facts.append([leaf,entity,str(x)])
        if i!=7:facts.append(['resistance',entity,str(res)])
        intermediate=x*res if reverse else x/res
        out=x*intermediate
        for root,value in ((roots[0],intermediate),('power',out)):
            if i in (7,8) or len(str(value))>128:value=None
            cases[root].append(case(root,entity,value,lane=='conflict'))
    if lane=='hot':order=['power']*4
    elif lane=='shift':order=[roots[ep%2]]*3+[roots[(ep+1)%2]]
    elif lane=='sparse':order=list(roots)
    else:order=['power',roots[0],'power',roots[0]]
    # Each group has disjoint entity IDs in an episode. Only prior episode
    # group statistics are passed to selection, never this future order.
    tasks=[(root,cases[root][2+2*j:4+2*j]) for j,root in enumerate(order)]
    probes={root:[cases[root][0]] for root in roots}
    return reverse,roots,facts,tasks,probes

def seed_lab(lab,lane,ep,reverse,facts):
    D.seed(lab,facts,('electrical-power',) if reverse else ('ohm-current','electrical-power'))
    if reverse:
        Q.fixture_body(lab,Q.C.rule(['voltage','?c','?u'],
            [['current','?c','?i'],['resistance','?c','?r']],[['calc','mul','U','?i','?r','?u']]))
    clean=Q.binding(lab)[0]
    if lane=='conflict':
        if ep==0:Q.seed(lab,[['power','d7_stored','7']])
        elif ep==1:Q.seed(lab,[['voltage','d7_conflict_1_0','99']])
        elif ep==2:Q.fixture_body(lab,Q.C.fact('!power','d7_conflict_2_0','1'))
        else:Q.fixture_body(lab,Q.C.rule(['power','?c','?p'],
            [['current','?c','?i'],['voltage','?c','?u']],[['calc','mul','P','?u','?i','?p']]))
    return clean

def execute(lab,exe,sha,cases,mode,remaining,descriptor=None):
    start=time.perf_counter_ns()
    need(0<len(cases)<=24 and 0<remaining<=CAP,'Shared episode budget')
    snap=Q.binding(lab)[0]
    goals=[c['goal'] for c in cases]
    if mode=='direct':
        need(len(goals)*800<=remaining,'Insufficient residual direct allocation')
        req=[Q.query(g) for g in goals]
    else:
        req=[{'op':'raca_plan_batch','goals':goals,'budget':remaining,
              'per_goal':800,'mode':mode}]
        if descriptor is not None:req[0]['expected']=descriptor
    run,identity,manifest,cells,_=Q.session(lab,exe,sha,req,snap)
    binding={**identity,'engine_sha256':sha,'policy':'raca-executable-v1'}
    if mode=='direct':
        raw=run['values']
        env={'compiled':False,'descriptor':None,'fallback_reason':None,'compile_work':0,'complete':True}
    else:
        need(len(run['values'])==1,'Plan envelope count')
        env=run['values'][0]
        need(env['complete'] is True and env['work']<=remaining,'Plan envelope budget')
        raw=env['results']
    rows=[]
    for c,v in zip(cases,raw,strict=True):
        row=Q.receipt(c['goal'],v,800,binding,manifest,cells)
        if c['status'] is not None:
            need(Q.status_matches(row)==(c['status'],sorted(c['matches'])),'Oracle mismatch '+str(c))
        need(row['charged_work'] is not None,'HOLD/unknown work not accepted')
        rows.append({k:row[k] for k in ('goal','status','matches','verified','charged_work',
                 'proof_sha256','proof_sources_sha256','cache_hit','solver')})
    work=sum(r['charged_work'] for r in rows)+env['compile_work']
    need(work<=remaining and (mode=='direct' or work==env['work']),'Residual budget escape')
    return {'mode':mode,'binding':binding,'complete':True,'compiled':env['compiled'],
            'descriptor':env['descriptor'],'fallback_reason':env['fallback_reason'],
            'compile_work':env['compile_work'],'work':work,'wall_ms':(time.perf_counter_ns()-start)/1e6,
            'rows':rows}

def task(lab,exe,sha,state,arm,root,cases,remaining):
    mode,desc=P.route(state,arm,root)
    group=execute(lab,exe,sha,cases,mode,remaining,desc)
    if mode=='plan':P.remember(state,root,group)
    return group

def child_main(args):
    with Q.Lab(args.lab,args.engine) as lab:
        state=P.reload(args.record,bound(lab,args.sha))
        request=json.loads(args.request)
        result=task(lab,args.engine,args.sha,state,request['arm'],request['root'],request['cases'],request['remaining'])
        print(json.dumps({'group':result,'state':P.snapshot(state)},sort_keys=True))

def run_arm(exe,sha,labpath,folder,state,arm,lane,ep,roots,tasks,probes,restart):
    started=time.perf_counter_ns()
    remaining=CAP; replay=[]; outputs=[]; observed={}; prediction={}
    restart_ms=0; persist_ms=0; state_bytes=0
    with Q.Lab(labpath,exe) as lab:
        identity=bound(lab,sha)
        P.reset_revision(state,identity)
        for root in roots:
            h=state['history'].get(root)
            if h:prediction[root]=h['negative']*2<h['observations']
        chosen,decision=P.select(state,arm,roots,ep,SEED+LANES.index(lane)*100)
        state['decisions'].append(decision)
        if chosen is not None:
            # One prospective forward/contrast probe plus exact comparison.
            # Both calls charged to same remaining budget. No accepted hypothesis
            # is allowed to bypass native certification.
            direct=execute(lab,exe,sha,probes[chosen],'direct',remaining)
            remaining-=direct['work'];replay.append(direct)
            probe=execute(lab,exe,sha,probes[chosen],'plan',remaining)
            remaining-=probe['work'];replay.append(probe)
            D.equal(direct,probe)
            P.remember(state,chosen,probe)
        first=tasks[:-1] if restart else tasks
        for root,cases in first:
            group=task(lab,exe,sha,state,arm,root,cases,remaining)
            remaining-=group['work'];outputs.append(group);observed.setdefault(root,[]).append(group)
        if restart:
            t=time.perf_counter_ns()
            payload=P.snapshot(state);path=R.persist(folder,payload)
            state_bytes=path.stat().st_size
            persist_ms=(time.perf_counter_ns()-t)/1e6
    if restart:
        # All arms restart for identical final query; lock released above.
        root,cases=tasks[-1]
        request={'arm':arm,'root':root,'cases':cases,'remaining':remaining}
        t=time.perf_counter_ns()
        child=subprocess.run([sys.executable,'-B',__file__,'--reload','--engine',str(exe),'--sha',sha,
            '--lab',str(labpath),'--record',str(path),'--request',json.dumps(request)],
            capture_output=True,encoding='utf-8',timeout=60)
        need(child.returncode==0,'Child reload failed: '+child.stderr[-3000:])
        value=json.loads(child.stdout)
        restart_ms=(time.perf_counter_ns()-t)/1e6
        group=value['group'];restored=value['state']
        need(restored['binding']==identity and restored['history']==state['history'],'Restart history/binding drift')
        need(all(restored['records'].get(k)==v for k,v in state['records'].items()),'Restart lost prior record')
        need(all(restored['prefixes'].get(k)==v for k,v in state['prefixes'].items()),'Restart lost recursive reference')
        state.update(restored)
        remaining-=group['work'];outputs.append(group);observed.setdefault(root,[]).append(group)
    P.update_history(state,observed)
    need(0<=remaining<=CAP and CAP-remaining==sum(g['work'] for g in replay+outputs),'Episode accounting')
    return {'lane':lane,'episode':ep,'arm':arm,'decision':decision,'prediction':prediction,
            'replay':replay,'queries':outputs,'query_work':sum(g['work'] for g in outputs),
            'replay_work':sum(g['work'] for g in replay),'total_work':CAP-remaining,
            'remaining':remaining,'wall_ms':(time.perf_counter_ns()-started)/1e6,
            'restart_ms':restart_ms,'persist_ms':persist_ms,'record_bytes':state_bytes,
            'prefixes':len(state['prefixes']),'records':len(state['records']),
            'history':state['history'],'restart':restart}

def controls(exe,sha,labpath,folder,state,emit):
    # Focused changed dependency: stored dream state bound to current revision,
    # then real revocation and restoration. Existing native rejection tests are
    # reused; no redundant DEV006 full suite. Separate control budget, no benchmark credit.
    with Q.Lab(labpath,exe) as lab:
        before=bound(lab,sha)
        need(state['binding']==before and state['records'] and state['prefixes'],'Missing actual learned references')
        path=R.persist(folder,P.snapshot(state))
        recovered=P.reload(path,before)
        need(recovered['records']==state['records'],'Persistence retention')
        forged=json.loads(R.canonical(recovered))
        del forged['prefixes'][next(iter(forged['prefixes']))]
        forged_path=R.persist(folder,forged)
        D.deny(lambda:P.reload(forged_path,before),'Broken recursive reference')
        D.deny(lambda:execute(lab,exe,sha,[{'goal':['power','d7_conflict_3_0','?v'],
             'status':None,'matches':[]}],'direct',1),'Insufficient residual direct allocation')
        emit('RACA_DREAM_CONTROL',{'name':'persisted-prefix-forgery-and-residual-budget','status':'PASS'})
        _,_,_,cells=Q.binding(lab)
        cid=next(k for k,b in cells.items() if b['kind']=='fact' and b['atom'][0]=='voltage')
        Q.revoke(lab,cid)
        revoked=bound(lab,sha)
        need(revoked!=before,'Revision not changed')
        D.deny(lambda:P.reload(path,revoked),'Stale')
        Q.restore(lab,before['revision'])
        restored=bound(lab,sha)
        need(restored['db_sha256']==before['db_sha256'] and restored['revision']!=before['revision'],'Restore identity')
        D.deny(lambda:P.reload(path,restored),'Stale')
        emit('RACA_DREAM_CONTROL',{'name':'dream-state-revoke-restore','status':'PASS',
             'before':before['revision'],'revoked':revoked['revision'],'restored':restored['revision']})

def summary(results):
    result={}
    for lane in LANES:
        groups=[x for x in results if x['lane']==lane]
        result[lane]={}
        for arm in ARMS:
            a=[x for x in groups if x['arm']==arm]
            wall=[x['wall_ms'] for x in a]
            result[lane][arm]={'episodes':len(a),'queries':sum(len(g['rows']) for x in a for g in x['queries']),
                'replay_attempts':sum(bool(x['replay']) for x in a),
                'query_work':sum(x['query_work'] for x in a),'replay_work':sum(x['replay_work'] for x in a),
                'total_work':sum(x['total_work'] for x in a),'total_wall_ms':sum(wall),
                'p50_ms':statistics.median(wall),'p95_ms':sorted(wall)[math.ceil(.95*len(wall))-1],
                'restart_ms':sum(x['restart_ms'] for x in a)}
    return result

def run(exe,sha,work,emit):
    started=time.perf_counter_ns();work.mkdir();results=[];predictions=[]
    for lane in LANES:
        states={arm:P.fresh() for arm in ARMS}
        count=4 if lane=='conflict' else 3
        for ep in range(count):
            reverse,roots,facts,tasks,probes=fixture(lane,ep)
            labpath=work/f'{lane}-{ep}';folder=work/f'derived-{lane}-{ep}';folder.mkdir()
            with Q.Lab(Q.initialize(labpath),exe) as lab:
                clean=seed_lab(lab,lane,ep,reverse,facts)
            arms={}
            for arm in ARMS[ep%len(ARMS):]+ARMS[:ep%len(ARMS)]:
                output=run_arm(exe,sha,labpath,folder,states[arm],arm,lane,ep,roots,tasks,probes,ep==count-1)
                arms[arm]=output;results.append(output)
                emit('RACA_DREAM_EPISODE',output)
            for arm in ARMS[1:]:
                for a,b in zip(arms['direct']['queries'],arms[arm]['queries'],strict=True):D.equal(a,b)
            actual={}
            for group in arms['ondemand']['queries']:
                root=group['rows'][0]['goal'][0]
                if group['mode']=='plan':actual[root]=group['compiled']
            forecast=arms['adaptive']['prediction']
            score={'lane':lane,'episode':ep,'roots':actual,'predictions':forecast,
                   'covered':sum(r in forecast for r in actual),
                   'correct':sum(forecast.get(r)==v for r,v in actual.items())}
            predictions.append(score);emit('RACA_DREAM_PREDICTION',score)
            if lane=='conflict' and ep==count-1:controls(exe,sha,labpath,folder,states['ondemand'],emit)
    return {'status':'PASS_DEVELOPMENT','independent_acceptance':'HOLD','seed':SEED,'episode_budget':CAP,
            'metrics':summary(results),'predictions':predictions,
            'native_work_scope':'native query/certification/replay charge; Python policy/setup/IO wall only',
            'reverse_replay':'HOLD: no bounded inverse operator admitted',
            'elapsed_ms':(time.perf_counter_ns()-started)/1e6}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--reload',action='store_true',required=True)
    for k in ('engine','lab','record'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--sha',required=True);p.add_argument('--request',required=True)
    a=p.parse_args()
    need(Q.file_sha(a.engine)==a.sha,'Reload engine hash')
    with patch.object(Q,'ENGINE_SHA256',a.sha),patch.object(coordinator,'ENGINE_SHA256',a.sha),patch.object(mb6_native,'ENGINE_SHA256',a.sha):
        child_main(a)
