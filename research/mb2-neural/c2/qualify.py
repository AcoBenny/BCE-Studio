"""One MB2-C2 focused qualification; no prior campaign replay."""
import copy, hashlib, json, os, sys, tempfile, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]/'bce-executable-memory'/'BCE-FCR015'
sys.path.insert(0,str(ROOT))
import carrier_spark as c
import cer_foundation as cer

def packet():
    return dict(goal='area',clues=[['a','m','2','survey',1],['b','m','3','survey',1],
            ['b','m','3','survey',1],['a','m','99','survey',0]],operators={},budget=20000,
            rules=[['r','area','m2',['a','b'],['m','m'],'multiply',None]])

checks=[]; trials=[]
def check(name, condition):
    if not condition:raise AssertionError(name)
    checks.append(name)

def run():
    p=packet()
    for route in ('carrier','indexed','adaptive'):
        r=c.solve(p,route);trials.append(r)
        check('conjunctive_'+route,r['status']=='OK' and r['value']=='6' and r['origins']==['survey']
              and r['metrics']['duplicate_clues']==1)
    check('route_parity',all(t['proof']==trials[0]['proof'] for t in trials))
    with tempfile.TemporaryDirectory() as tmp:
        catalog=cer.Catalog(Path(tmp)/'baseline.db',p['rules'])
        try:
            q=cer.Session(catalog,['multiply']).query(dict(goal='area',inputs={'a':['m','2'],'b':['m','3']}))
            t=time.perf_counter_ns();base=q.run();base['elapsed_ns']=time.perf_counter_ns()-t
        finally:catalog.close()
    check('existing_CER_indexed_parity',base['status']=='OK' and base['value']==trials[0]['value'])
    q=copy.deepcopy(p);q['clues']=[x for x in q['clues'] if x[0]!='b']
    check('missing_prerequisite',c.solve(q)['status']=='UNKNOWN')
    q=copy.deepcopy(p);q['clues'].append(['b','m','4','survey',1])
    check('same_origin_conflict',c.solve(q)['status']=='CONFLICT')
    q=copy.deepcopy(p);q['clues'].append(['b','m','4','other',0])
    check('independent_origin_conflict',c.solve(q)['status']=='CONFLICT')
    q=copy.deepcopy(p);q['clues'].append(['irrelevant','m','4','other',0])
    q['clues'].append(['irrelevant','m','5','other',0])
    check('irrelevant_conflict_filtered',c.solve(q)['status']=='OK')
    q=copy.deepcopy(p);q['budget']=1
    r=c.solve(q);check('budget_hold',r['status']=='HOLD' and r['work']<=1 and 'value' not in r)
    q=dict(goal='a',clues=[],rules=[['x','a','m',['b'],['m'],'identity',None],['y','b','m',['a'],['m'],'identity',None]],operators={},budget=20000)
    check('ungrounded_cycle',c.solve(q)['status']=='UNKNOWN')
    q['clues']=[['b','m','2','o',1]]
    r=c.solve(q);check('grounded_cycle',r['status']=='OK' and r['metrics']['sparks']==2 and r['witness']['b']['origin']=='o')
    q=copy.deepcopy(p);q['rules'] += [['x','c','m',['a'],['m'],'identity',None],['y','a','m',['c'],['m'],'identity',None]]
    q['clues'].append(['c','m','2','another',1])
    check('alternate_provenance',c.solve(q)['origins']==['another','survey'])
    q=copy.deepcopy(p);q['clues'].append(['c','m','4','other',1])
    q['rules'].append(['alt','area','m2',['a','c'],['m','m'],'multiply',None])
    check('alternate_conflict',c.solve(q)['status']=='CONFLICT')
    q=copy.deepcopy(p);q['clues'][0][1]='cm'
    check('wrong_units',c.solve(q)['status']=='HOLD')
    q=copy.deepcopy(p)
    for i in range(24):q['rules'].append([f'd{i}',f'd{i}','m',['a'],['m'],'identity',None])
    r=c.solve(q);trials.append(r)
    check('adaptive_indexed',r['route']=='indexed' and r['value']=='6')
    # C1 ordered operator composition occurs during SPARK execution.
    q=dict(goal='end',clues=[['start','state8',0,'seed',0]],budget=20000,
           operators={'a':[i^1 for i in range(8)],'b':[(i+1)%8 for i in range(8)]},
           rules=[['p','end','state8',['start'],['state8'],'permute',['a','b']]])
    r=c.solve(q);check('C1_execution',r['status']=='OK' and r['value']==2 and r['compiled_paths']==1)
    q['rules'][0][-1]=['b','a'];check('C1_order',c.solve(q)['value']==0)
    # Source Studio actual headless API and durable product memory bridge.
    import studio
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp);studio.HOME=tmp/'profile'
        src=tmp/'import.json';src.write_text(json.dumps(dict(nodes=['a','b'],edges=[['a','b']],
           facts=[dict(node='b',source='observation',fact='known',revision=0,sign=1)])))
        studio.operate('import',packet=str(src))
        q['clues']=[];q['rules'][0][-1]=['a','b'];q['memory']=[dict(input='start',seeds=['a'],fact='known')]
        source=tmp/'goal.json';target=tmp/'out.json';source.write_text(json.dumps(q))
        r=studio.operate('goal',path=str(source),target=str(target))
        check('studio_memory_to_execution_export',r['status']=='OK' and r['value']==1 and len(r['memory_evidence'])==1 and json.loads(target.read_text())==r)
        q['memory'][0]['fact']='absent';source.write_text(json.dumps(q))
        r=studio.operate('goal',path=str(source),target=str(tmp/'absent.json'))
        check('navigation_not_proof',r['status']=='UNKNOWN')
    return dict(status='PASS',checks=checks,trial_results=trials,existing_CER_indexed=base,
                qualification_scope='authored finite input; source Studio API, no GUI/Windows/real semantic cells',
                source_sha256={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ('cer_foundation.py','carrier_spark.py','studio.py','cognitive_ops.py')},
                head=os.getenv('GITHUB_SHA'),run=os.getenv('GITHUB_RUN_ID'))

if __name__=='__main__':
    try:out=run()
    except Exception as e:
        print(json.dumps(dict(status='FAIL',checks=checks,error=repr(e),head=os.getenv('GITHUB_SHA'),run=os.getenv('GITHUB_RUN_ID')),indent=2))
        raise
    print(json.dumps(out,indent=2))
