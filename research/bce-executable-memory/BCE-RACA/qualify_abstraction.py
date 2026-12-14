"""DEV008 prospective native transfer campaign with frozen synthetic cases."""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch
import qualify_native as Q
import qualify_executable as D
import structural as R
import executable_catalog as E
import abstraction as A
import coordinator
import mb6_native

HERE=Path(__file__).resolve().parent
FIXTURE=HERE/'DEV008_FIXTURES.json'
CAP=20000
ARMS=('direct','indexed','ondemand','canonical','anti','composed_anti','raca','no_refine','no_transfer')
LEARNERS=ARMS[3:]

def need(ok,msg):
    if not ok:raise ValueError(msg)

def bound(lab,sha):
    return {**Q.binding(lab)[0],'engine_sha256':sha,'policy':'raca-executable-v1'}

def rules_for(spec,schema):
    rules=[]
    for i,(out,op,left,right) in enumerate(spec['rules']):
        entity,x,y,z=('?entity','?a','?b','?z') if spec.get('rename') else ('?c','?x','?y','?v')
        if spec.get('alias'):y=x
        body=[[left,entity,x],[right,entity,y]]
        if spec.get('reorder'):body.reverse()
        rules.append(Q.C.rule([out,entity,z],body,[['calc',op,schema[out][1],x,y,z]]))
    return rules

def fixture(lab,spec,schema):
    # All data are authorized fixture insertions via existing native/reference
    # snapshot checks, including geometry. No learner can invoke this writer.
    entities=[f"d8_{spec['id']}_{i}" for i in range(6)]
    for p,values in spec['inputs'].items():
        for i,v in enumerate(values):
            if i==5 and p==next(iter(spec['inputs'])):continue
            fact=Q.S.clean_fact([p,entities[i],v])
            Q.fixture_body(lab,fact)
    for rule in rules_for(spec,schema):Q.fixture_body(lab,rule)
    clean=Q.binding(lab)[0]
    if spec.get('mutation')=='duplicate':
        Q.fixture_body(lab,Q.C.fact('voltage',entities[0],'99'))
    if spec.get('mutation')=='contrary':
        Q.fixture_body(lab,Q.C.fact('!power',entities[0],'12'))
    cases=[]
    for i,e in enumerate(entities):
        val=spec.get('expected',[None]*6)[i]
        cases.append({'goal':[spec['root'],e,'?v'],
                      'status':None if 'expected' not in spec else 'UNKNOWN' if val is None else 'OK',
                      'matches':[] if val is None else [[spec['root'],e,val]]})
    return cases,clean

def execute(lab,exe,sha,cases,mode,remaining=CAP,descriptor=None):
    start=time.perf_counter_ns()
    need(0<len(cases)<=24 and 0<remaining<=CAP,'Shared work limit')
    snap=Q.binding(lab)[0];goals=[c['goal'] for c in cases]
    if mode=='direct':
        need(len(goals)*800<=remaining,'Insufficient residual allocation')
        req=[Q.query(g) for g in goals]
    else:
        req=[{'op':'raca_plan_batch','goals':goals,'budget':remaining,'per_goal':800,'mode':mode}]
        if descriptor is not None:req[0]['expected']=descriptor
    run,identity,manifest,cells,_=Q.session(lab,exe,sha,req,snap)
    binding={**identity,'engine_sha256':sha,'policy':'raca-executable-v1'}
    if mode=='direct':
        env={'compiled':False,'descriptor':None,'fallback_reason':None,'compile_work':0,'complete':True}
        responses=run['values']
    else:
        need(len(run['values'])==1,'Envelope count')
        env=run['values'][0];need(env['complete'] and env['work']<=remaining,'Envelope budget')
        responses=env['results']
    rows=[]
    for c,v in zip(cases,responses,strict=True):
        row=Q.receipt(c['goal'],v,800,binding,manifest,cells)
        if c['status'] is not None:need(Q.status_matches(row)==(c['status'],sorted(c['matches'])),'Oracle '+str(c))
        need(row['charged_work'] is not None,'HOLD is not an answer')
        rows.append({**{k:row[k] for k in ('goal','status','matches','verified','charged_work','proof_sha256','proof_sources_sha256','cache_hit','solver')},
                     'proof_cells':sorted({x['cell'] for x in v['proof']})})
    work=sum(r['charged_work'] for r in rows)+env['compile_work']
    need(work<=remaining and (mode=='direct' or work==env['work']),'Shared charge')
    return {'mode':mode,'binding':binding,'complete':True,'compiled':env['compiled'],
            'descriptor':env['descriptor'],'fallback_reason':env['fallback_reason'],'compile_work':env['compile_work'],
            'work':work,'wall_ms':(time.perf_counter_ns()-start)/1e6,'rows':rows}

def inspect(lab,root,schema):
    _,_,manifest,cells=Q.binding(lab)
    try:graph=A.extract(root,cells,schema)
    except ValueError as exc:return None,str(exc)
    need(all(manifest['sources'].get(cid) for cid in graph['rule_ids']),'Unbound rule')
    return graph,None

def train(exe,sha,work,specs,schema,emit):
    observations=[];work_total=0;wall_total=0
    for spec in specs:
        start=time.perf_counter_ns()
        with Q.Lab(Q.initialize(work/spec['id']),exe) as lab:
            cases,_=fixture(lab,spec,schema)
            graph,reason=inspect(lab,spec['root'],schema)
            need(graph is not None,'Training graph '+str(reason))
            direct=execute(lab,exe,sha,cases,'direct')
            plan=execute(lab,exe,sha,cases,'plan',CAP-direct['work'])
            D.equal(direct,plan)
            need(plan['compiled'],'Training compiler fallback')
            witness=next(r for r in plan['rows'] if r['verified'])
            need(set(graph['rule_ids'])<=set(witness['proof_cells']),'Training graph not witnessed')
            native_ids=sorted(s['rule'] for s in plan['descriptor']['steps'] if s['rule'] is not None)
            need(native_ids==graph['rule_ids'],'Native descriptor/source divergence')
            observation={'graph':graph,'binding':plan['binding'],'proof_sha256':witness['proof_sha256'],
                         'proof_sources_sha256':witness['proof_sources_sha256'],'witness':witness['goal']}
            preview={}
            if spec['id']=='t_chain':
                preview['fold']=D.fold_preview(lab,exe,sha)
                need(set(preview['fold']['dependencies'])<=set(graph['rule_ids']),'FOLD source binding')
                _,_,manifest,cells=Q.binding(lab)
                ids=sorted(cid for cid,b in cells.items() if b['kind']=='fact' and b['atom'][0]=='voltage')
                run,*_=Q.session(lab,exe,sha,[{'op':'raca_refine','left':ids[0],'right':ids[1]}],Q.binding(lab)[0])
                ref=run['values'][0]
                need(ref['status']=='PROVISIONAL' and ref['authority'] is False
                     and ref['sources']==ids[:2] and all(manifest['sources'].get(i) for i in ids[:2]),'REFINE binding')
                preview['refine']=ref
            observations.append(observation)
            work_total+=direct['work']+plan['work']
            duration=(time.perf_counter_ns()-start)/1e6;wall_total+=duration
            emit('RACA_ABSTRACT_TRAIN',{'id':spec['id'],'observation':observation,'direct':direct,'plan':plan,
                                      'previews':preview,'wall_ms':duration})
    return observations,work_total,wall_total

def fit(obs,arm):
    # All learned comparators use the same verified observations. Canonical and
    # whole anti-unification do not pay for unused compositional induction.
    if arm not in LEARNERS:return None
    if arm in ('raca','composed_anti','no_refine'):
        return A.learn(obs)
    full=[A.concrete(o['graph']) for o in obs]
    canonical=A.unique(full)
    if arm in ('canonical','no_transfer'):
        return {'canonical':canonical,'whole':canonical,'parts':[],'interned':{},'pair_checks':0}
    whole,w=A.patterns(full)
    return {'canonical':canonical,'whole':whole,'parts':[],'interned':{},'pair_checks':w}

def choice(model,graph,arm):
    if arm in ('direct','indexed','ondemand'):
        return {'transfer':None,'reason':'native baseline','checks':0}
    return A.classify(model,graph,arm)

def route(arm,prediction,record=None):
    if arm=='direct':return 'direct',None
    if arm=='indexed':return 'indexed',None
    if arm!='ondemand' and not prediction['transfer']:return 'direct',None
    if record and record['kind']=='plan-exception' and arm!='no_refine':return 'direct',None
    if record and record['kind']=='executable-plan':return 'plan',record['descriptor']
    return 'plan',None

def remember(group):
    if group['compiled']:return E.capture(group['binding'],group)
    if group['fallback_reason'] is not None:
        return {'format':R.FORMAT,'kind':'plan-exception','authority':False,'binding':group['binding'],
                'root':group['rows'][0]['goal'][0],'reason':group['fallback_reason']}
    return None

def reload_child(args):
    with Q.Lab(args.lab,args.engine) as lab:
        b=bound(lab,args.sha)
        record=R.read_catalog(args.record,b)
        need(record['kind']=='abstract-transfer-state','Record shape')
        req=json.loads(args.request);arm=req['arm'];root=req['cases'][0]['goal'][0]
        learned=record['model']
        if arm in LEARNERS:need(learned==fit(record['observations'],arm),'Model reconstruction drift')
        graph,_=inspect(lab,root,Q.S.SC)
        prediction=choice(learned,graph,arm)
        need(prediction==record['prediction'],'Transfer prediction changed')
        rec=record['local']
        if rec is not None:
            need(rec['binding']==b and rec['authority'] is False,'Stale local reference')
            if rec['kind']=='executable-plan':
                need(rec['symbol']==R.identity(rec['descriptor']),'Forged symbol')
        mode,desc=route(arm,prediction,rec)
        result=execute(lab,args.engine,args.sha,req['cases'],mode,req['remaining'],desc)
        print(json.dumps({'group':result,'prediction':prediction},sort_keys=True))

def run_arm(exe,sha,labpath,folder,spec,cases,schema,obs,model,arm,restart):
    start=time.perf_counter_ns()
    with Q.Lab(labpath,exe) as lab:
        graph,reason=inspect(lab,spec['root'],schema)
        prediction=choice(model,graph,arm)
        mode,desc=route(arm,prediction)
        first=execute(lab,exe,sha,cases[:2],mode,CAP,desc)
        local=remember(first) if mode=='plan' else None
        if local and local['kind']=='executable-plan' and graph is not None:
            need(sorted(x['rule'] for x in local['descriptor']['steps'] if x['rule'] is not None)==graph['rule_ids'],
                 'Mapped operator differs from certified rule identities')
        payload={'format':R.FORMAT,'kind':'abstract-transfer-state','authority':False,'binding':first['binding'],
                 'model':model,'observations':obs if arm in LEARNERS else [],
                 'prediction':prediction,'local':local}
        persist_ms=0;size=0
        if restart:
            t=time.perf_counter_ns();path=R.persist(folder,payload)
            persist_ms=(time.perf_counter_ns()-t)/1e6;size=path.stat().st_size
        else:
            mode,desc=route(arm,prediction,local)
            second=execute(lab,exe,sha,cases[2:],mode,CAP-first['work'],desc)
    restart_ms=0
    if restart:
        t=time.perf_counter_ns()
        request={'arm':arm,'cases':cases[2:],'remaining':CAP-first['work']}
        child=subprocess.run([sys.executable,'-B',__file__,'--reload','--engine',str(exe),'--sha',sha,
            '--lab',str(labpath),'--record',str(path),'--request',json.dumps(request)],
            capture_output=True,encoding='utf-8',timeout=60)
        need(child.returncode==0,'Reload failure '+child.stderr[-3000:])
        value=json.loads(child.stdout);second=value['group']
        need(value['prediction']==prediction,'Reload prediction drift')
        restart_ms=(time.perf_counter_ns()-t)/1e6
    need(first['work']+second['work']<=CAP,'Total arm budget')
    return {'arm':arm,'id':spec['id'],'target':spec['target'],'prediction':prediction,'graph':graph,'graph_rejection':reason,
            'groups':[first,second],'local':local,'work':first['work']+second['work'],
            'wall_ms':(time.perf_counter_ns()-start)/1e6,'persist_ms':persist_ms,'restart_ms':restart_ms,
            'restart':restart,'record_bytes':size}

def controls(exe,sha,labpath,folder,cases,schema,observations,model,emit):
    with Q.Lab(labpath,exe) as lab:
        graph,_=inspect(lab,cases[0]['goal'][0],schema)
        prediction=choice(model,graph,'raca')
        g=execute(lab,exe,sha,cases[:1],'plan');need(g['compiled'],'Control requires positive plan')
        rec=E.capture(g['binding'],g)
        path=R.persist(folder,rec)
        forged=json.loads(R.canonical(rec['descriptor']));forged['steps'][-1]['rule']='0'*64
        req={'op':'raca_plan_batch','goals':[cases[0]['goal']],'budget':800,'per_goal':800,
             'mode':'plan','expected':forged}
        rejected,*_=Q.session(lab,exe,sha,[req],Q.binding(lab)[0],True)
        need(rejected['status']=='HOLD','Forged plan accepted')
        D.deny(lambda:execute(lab,exe,sha,cases[:1],'direct',1),'Insufficient residual allocation')
        _,_,_,cells=Q.binding(lab);cid=next(k for k,b in cells.items() if b['kind']=='fact')
        original=Q.binding(lab)[0]
        Q.revoke(lab,cid);D.deny(lambda:E.load(path,bound(lab,sha)),'Stale')
        Q.restore(lab,original['revision']);D.deny(lambda:E.load(path,bound(lab,sha)),'Stale')
        need(Q.binding(lab)[0]['db_sha256']==original['db_sha256'],'Restore bytes')
        emit('RACA_ABSTRACT_CONTROL',{'name':'forged-descriptor-budget-revocation-restoration','status':'PASS',
              'control_native_work':g['work'],'negative_rejection_reason':rejected.get('reason')})

def run(exe,sha,work,emit):
    start=time.perf_counter_ns();work.mkdir()
    fixture_data=json.loads(FIXTURE.read_bytes());schema=fixture_data['schema']
    # Scope only this disposable campaign; existing native schema/type and
    # independent proof verifier remain unchanged. No production schema change.
    with patch.object(Q.S,'SC',schema):
        obs,training_work,training_wall=train(exe,sha,work,fixture_data['train'],schema,emit)
        models={};fits={}
        for arm in ARMS:
            t=time.perf_counter_ns();m=fit(obs,arm);models[arm]=m
            fits[arm]={'fit_ms':(time.perf_counter_ns()-t)/1e6,
                       'pair_checks':0 if m is None else m['pair_checks'],
                       'model_bytes':0 if m is None else len(R.canonical(m))}
        retention={}
        for arm in LEARNERS:
            retention[arm]=sum(choice(models[arm],o['graph'],arm)['transfer'] for o in obs)
            need(retention[arm]==len(obs),'Lost training shape')
        emit('RACA_ABSTRACT_MODEL',{'fits':fits,'retention':retention,'training_work':training_work,
              'training_wall_ms':training_wall,'raca':models['raca']})
        for spec in fixture_data['negative_metadata']:
            bodies=rules_for(spec,schema)
            D.deny(lambda:A.extract(spec['root'],{Q.digest(b):b for b in bodies},schema),spec['reason'])
            emit('RACA_ABSTRACT_CONTROL',{'name':spec['id'],'status':'PASS','scope':'metadata rejection, not admitted native rule'})
        results=[]
        for i,spec in enumerate(fixture_data['test']):
            path=work/spec['id'];folder=work/(spec['id']+'-derived');folder.mkdir()
            with Q.Lab(Q.initialize(path),exe) as lab:cases,_=fixture(lab,spec,schema)
            order=ARMS[i%len(ARMS):]+ARMS[:i%len(ARMS)]
            arms={}
            for arm in order:
                row=run_arm(exe,sha,path,folder,spec,cases,schema,obs,models[arm],arm,
                            spec['id'] in ('rename_chain','geo_volume'))
                arms[arm]=row;results.append(row)
                emit('RACA_ABSTRACT_CASE',row)
            for arm in ARMS[1:]:
                for a,b in zip(arms['direct']['groups'],arms[arm]['groups'],strict=True):D.equal(a,b)
            actual=arms['ondemand']['groups'][0]['compiled']
            emit('RACA_ABSTRACT_TARGET',{'id':spec['id'],'target':spec['target'],'native_eligible':actual,
                  'predictions':{a:arms[a]['prediction'] for a in LEARNERS}})
            if spec['id']=='rename_chain':controls(exe,sha,path,folder,cases,schema,obs,models['raca'],emit)
        totals={}
        for arm in ARMS:
            rows=[r for r in results if r['arm']==arm]
            qwork=sum(r['work'] for r in rows);wall=sum(r['wall_ms'] for r in rows)
            total={'query_work':qwork,'query_wall_ms':wall,'fit':fits[arm],
                   'training_work':training_work if arm in LEARNERS else 0,
                   'training_wall_ms':training_wall if arm in LEARNERS else 0,
                   'restarts':sum(r['restart'] for r in rows),'restart_ms':sum(r['restart_ms'] for r in rows)}
            total['cold_native_work']=qwork+total['training_work']
            total['cold_wall_ms']=wall+total['training_wall_ms']+fits[arm]['fit_ms']
            totals[arm]=total
    return {'status':'PASS_DEVELOPMENT','independent_acceptance':'HOLD','metrics':totals,'retention':retention,
            'training_observations':len(obs),'fixture_cases':len(fixture_data['test']),
            'native_work_scope':'native queries/certification; FOLD/REFINE preview work not exposed; common heldout seeding excluded',
            'elapsed_ms':(time.perf_counter_ns()-start)/1e6}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--reload',action='store_true',required=True)
    for k in ('engine','lab','record'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--sha',required=True);p.add_argument('--request',required=True)
    a=p.parse_args()
    need(Q.file_sha(a.engine)==a.sha,'Reload engine hash')
    schema=json.loads(FIXTURE.read_bytes())['schema']
    with patch.object(Q,'ENGINE_SHA256',a.sha),patch.object(coordinator,'ENGINE_SHA256',a.sha),patch.object(mb6_native,'ENGINE_SHA256',a.sha),patch.object(Q.S,'SC',schema):
        reload_child(a)
