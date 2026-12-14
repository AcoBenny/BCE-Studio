"""DEV005 native structural-learning campaign. Single disposable fixture."""
import json
import time
from fractions import Fraction
from pathlib import Path
import qualify_native as Q
import structural as R

TRAIN=(0,1,2,3,4,8,10,12,7,11,13,15)
TEST=tuple(range(16))
FEATURES=('voltage','resistance','current','power')

def need(ok,msg):
    if not ok: raise ValueError(msg)

def fixture():
    facts=[]; cases={}
    for cohort,masks in [('train',TRAIN),('test',TEST)]:
        for i,mask in enumerate(masks):
            entity=f'raca5_{cohort}_{i}'
            v=Fraction((i+2)*(-1 if cohort=='test' and i%2 else 1))
            r=Fraction(i%5+1)
            current=v/r
            power=v*current
            values=(v,r,current,power)
            facts.extend([p,entity,str(values[j])] for j,p in enumerate(FEATURES) if mask&(1<<j))
            expected=bool(mask&8 or (mask&1 and mask&6))
            cases[entity]={'entity':entity,'mask':mask,'goal':['power',entity,'?v'],
                           'status':'OK' if expected else 'UNKNOWN',
                           'matches':[['power',entity,str(power)]] if expected else []}
    return facts,cases

def observed_mask(cells,entity):
    p={body['atom'][0] for body in cells.values() if body['kind']=='fact' and body['atom'][1]==entity}
    return sum(1<<j for j,k in enumerate(FEATURES) if k in p)

def read_rows(lab,exe,sha,cases,expected,requests=None):
    started=time.perf_counter_ns()
    req=requests or [Q.query(c['goal']) for c in cases]
    run,bound,manifest,cells,_=Q.session(lab,exe,sha,req,expected)
    identity={**bound,'engine_sha256':sha,'policy':'raca-structural-v1'}
    rows=[]
    for c,value in zip(cases,run['values'],strict=True):
        row=Q.receipt(c['goal'],value,Q.BUDGET,identity,manifest,cells)
        need(Q.status_matches(row)==(c['status'],sorted(c['matches'])),'Oracle mismatch '+c['entity'])
        need(row['verified']==(c['status']=='OK') and row['charged_work'] is not None,'Authority/work')
        mask=observed_mask(cells,c['entity'])
        need(mask==c['mask'],'Feature/source mismatch')
        rows.append({'entity':c['entity'],'mask':mask,'status':row['status'],'matches':row['matches'],
                     'proof_sha256':row['proof_sha256'],'proof_sources_sha256':row['proof_sources_sha256'],
                     'charged_work':row['charged_work'],'verified':row['verified'],
                     'proof_cells':sorted({x['cell'] for x in value['proof']})})
    return rows,(time.perf_counter_ns()-started)/1e6

def previews(lab,exe,sha,bound):
    _,_,manifest,cells=Q.binding(lab)
    voltage=sorted((cid,b) for cid,b in cells.items() if b['kind']=='fact' and b['atom'][0]=='voltage'
                   and b['atom'][1].startswith('raca5_train_'))
    a,b=voltage[:2]
    rules=[(cid,b) for cid,b in cells.items() if b['kind']=='rule']
    outer=next((cid,b) for cid,b in rules if b['head'][0]=='power')
    inner=next((cid,b) for cid,b in rules if b['head'][0]=='current')
    at=next(i for i,atom in enumerate(outer[1]['body']) if atom[0]=='current')
    requests=[{'op':'raca_refine','left':a[0],'right':b[0]},
              {'op':'raca_fold','outer':outer[0],'inner':inner[0],'at':at}]
    run,*_=Q.session(lab,exe,sha,requests,bound)
    refine,fold=run['values']
    need(all(manifest['sources'].get(cid) for cid in refine['sources']+fold['dependencies']),'Source provenance')
    x,y=a[1]['atom'],b[1]['atom']
    need(refine['sources']==[a[0],b[0]] and refine['common']==[{'position':i,'value':x[i]} for i in range(1,len(x)) if x[i]==y[i]]
         and refine['differences']==[{'position':i,'left':x[i],'right':y[i]} for i in range(1,len(x)) if x[i]!=y[i]],'REFINE mismatch')
    macro={**fold['candidate'],'kind':'macro','deps':[outer[0],inner[0]],'at':at}
    Q.P.macro_check(macro,cells)
    need(fold['candidate_id']==Q.digest(fold['candidate']),'FOLD identity')
    return refine,fold

def compare(train,test):
    rows=[]
    for n in (4,8,12):
        data=[(r['mask'],r['status']) for r in train[:n]]
        t0=time.perf_counter_ns();model,w=R.learn(data);fit_ms=(time.perf_counter_ns()-t0)/1e6
        t0=time.perf_counter_ns();tree,tw=R.tree(data);tree_ms=(time.perf_counter_ns()-t0)/1e6
        lookup=dict(data)
        for arm in ('lookup','majority','cart','raca','rule_coverage'):
            t0=time.perf_counter_ns()
            def predict(m):
                if arm=='lookup':return lookup.get(m,'ABSTAIN'),1
                if arm=='majority':return model['default'],1
                if arm=='cart':return R.tree_predict(tree,m)
                if arm=='rule_coverage':return ('OK' if m&8 or (m&1 and m&6) else 'UNKNOWN'),3
                return R.predict(model,m)
            predictions=[predict(r['mask']) for r in test]
            retained=sum(predict(m)[0]==y for m,y in data)
            unseen=[(a,b) for a,b in zip(test,predictions) if a['mask'] not in lookup]
            query_ms=(time.perf_counter_ns()-t0)/1e6
            rows.append({'n':n,'arm':arm,'correct':sum(p[0]==r['status'] for p,r in zip(predictions,test)),
                         'coverage':sum(p[0]!='ABSTAIN' for p in predictions),'test':len(test),
                         'unseen_correct':sum(p[0]==r['status'] for r,p in unseen),'unseen':len(unseen),
                         'retained':retained,'retention_n':n,'fit_work':w if arm=='raca' else tw if arm=='cart' else None,
                         'prediction_work':sum(p[1] for p in predictions),
                         'fit_ms':fit_ms if arm=='raca' else tree_ms if arm=='cart' else None,
                         'evaluation_ms':query_ms,'model':model if arm=='raca' else tree if arm=='cart' else None})
    return rows

def deny(fn,reason):
    try:fn()
    except ValueError as err:
        need(reason in str(err),'Wrong rejection: '+str(err))
        return str(err)
    raise ValueError('Expected rejection: '+reason)

def run(exe,sha,work):
    start=time.perf_counter_ns()
    work.mkdir()
    facts,cases=fixture()
    train=[c for c in cases.values() if '_train_' in c['entity']]
    test=[c for c in cases.values() if '_test_' in c['entity']]
    with Q.Lab(Q.initialize(work/'lab'),exe) as lab:
        Q.seed(lab,[],('ohm-current','electrical-power'))
        for i in range(0,len(facts),24):Q.seed(lab,facts[i:i+24])
        bound=Q.binding(lab)[0]
        identity={**bound,'engine_sha256':sha,'policy':'raca-structural-v1'}
        train_rows,train_ms=read_rows(lab,exe,sha,train,bound)
        # Baseline direct exact MATCH on unseen entities, no learned structures.
        direct,direct_ms=read_rows(lab,exe,sha,test,bound)
        t0=time.perf_counter_ns()
        refine,fold=previews(lab,exe,sha,bound)
        payload,fit_work=R.build_catalog(identity,train_rows,refine,fold)
        folder=work/'derived';folder.mkdir()
        path=R.persist(folder,payload)
        construct_ms=(time.perf_counter_ns()-t0)/1e6
        # Reload from disk, independently re-run native observation and preview sessions.
        t0=time.perf_counter_ns()
        replay,_=read_rows(lab,exe,sha,train,bound)
        ref2,fold2=previews(lab,exe,sha,bound)
        recovered,rebuild_work=R.restore_catalog(path,identity,replay,ref2,fold2)
        reload_ms=(time.perf_counter_ns()-t0)/1e6
        need(payload==recovered,'Persistence retention')
        t0=time.perf_counter_ns()
        _,_,_,cells=Q.binding(lab)
        plans=[R.instantiate(recovered,recovered['operator'],c['entity'],observed_mask(cells,c['entity'])) for c in test]
        need(all(p['authority'] is False and p['goal']==c['goal'] for p,c in zip(plans,test)),'Symbol instantiation')
        symbolic,match_ms=read_rows(lab,exe,sha,test,bound,[Q.query(p['goal']) for p in plans])
        symbolic_ms=(time.perf_counter_ns()-t0)/1e6
        need(direct==symbolic,'Symbol execution drift')
        need(all(set(fold['dependencies'])<=set(r['proof_cells']) for r in symbolic if r['mask']==3),
             'Composed operator did not use both rules')
        scores=compare(train_rows,direct)
        need(all(r['retained']==r['retention_n'] for r in scores if r['arm'] in ('raca','cart','lookup')),'Retention')
        need(Q.binding(lab)[0]==bound,'Derived operation changed source')
        # A self-consistent forged content address is not authority.
        forged=json.loads(R.canonical(payload));forged['nodes'][forged['root']]['model']['default']='UNKNOWN' if payload['nodes'][payload['root']]['model']['default']=='OK' else 'OK'
        forged_path=R.persist(folder,forged)
        controls={'forged_catalog':deny(lambda:R.restore_catalog(forged_path,identity,replay,ref2,fold2),'verified reconstruction'),
                  'inconsistent_features':deny(lambda:R.learn([(3,'OK'),(3,'UNKNOWN')]),'Inconsistent feature abstraction'),
                  'unknown_symbol':deny(lambda:R.instantiate(recovered,'not-a-symbol','x',3),'Unknown operator symbol')}
        cell=refine['sources'][0]
        Q.revoke(lab,cell)
        newer={**Q.binding(lab)[0],'engine_sha256':sha,'policy':'raca-structural-v1'}
        controls['revocation']=deny(lambda:R.read_catalog(path,newer),'Stale')
        Q.restore(lab,bound['revision'])
        restored={**Q.binding(lab)[0],'engine_sha256':sha,'policy':'raca-structural-v1'}
        need(restored['db_sha256']==identity['db_sha256'] and restored['revision']!=identity['revision'],'Restore identity')
        controls['restoration']=deny(lambda:R.read_catalog(path,restored),'Stale')
        result={'status':'PASS_DEVELOPMENT','classification':'NATIVE_RACA_REBUILT_SOURCE_DEVELOPMENT',
                'train':train_rows,'test':direct,'symbolic':symbolic,'predictions':[p['prediction'] for p in plans],
                'scores':scores,'catalog':payload,'catalog_sha256':R.identity(payload),'catalog_bytes':path.stat().st_size,
                'controls':controls,'native_previews':{'refine':refine,'fold':fold},
                'metrics':{'train_work':sum(r['charged_work'] for r in train_rows),
                           'reload_train_work':sum(r['charged_work'] for r in replay),
                           'direct_work':sum(r['charged_work'] for r in direct),
                           'symbol_work':sum(r['charged_work'] for r in symbolic),
                           'model_fit_work':fit_work,'reload_fit_work':rebuild_work,
                           'train_ms':train_ms,'direct_ms':direct_ms,'construct_ms':construct_ms,
                           'reload_ms':reload_ms,'symbol_ms':symbolic_ms,'native_symbol_match_ms':match_ms,
                           'total_learning_symbol_ms':train_ms+construct_ms+reload_ms+symbolic_ms,
                           'elapsed_ms':(time.perf_counter_ns()-start)/1e6},
                'independent_acceptance':'HOLD'}
        return result
