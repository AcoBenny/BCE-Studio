"""Focused C3 tests, not historical replay."""
from pathlib import Path
import copy, hashlib, json, os, sys, tempfile, time, subprocess
ROOT=Path(__file__).resolve().parents[2]/'bce-executable-memory'/'BCE-FCR015'
sys.path.insert(0,str(ROOT))
import adaptive_memory as a
import studio

checks=[]
def check(name,ok):
    if not ok:raise AssertionError(name)
    checks.append(name)
def refused(fn):
    try:fn()
    except (ValueError,TypeError):return True
    return False
def fragment(clues=(),rules=(),operators=None):
    return dict(clues=list(clues),rules=list(rules),operators=operators or {})
def packet(refs=('macro',),goal='area',**kw):
    return dict(fragment(),refs=list(refs),goal=goal,budget=20000,**kw)
def seed(s):
    s.register('a',1,fragment([['a','m','2','survey-a',1]]),[])
    s.register('b',1,fragment([['b','m','3','survey-b',1]]),[])
    s.register('rule',1,fragment(rules=[['multiply','area','m2',['a','b'],['m','m'],'multiply',None]]),[])
    s.consolidate('macro',1,['a','b','rule'])
def semantic(r):
    return {k:r.get(k) for k in ('status','unit','value','origins','proof','witness','revision')}

def run():
    comparisons=[]
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp);path=tmp/'main.db';s=a.Store(path)
        seed(s)
        r=s.execute(packet());check('durable_exact_consolidation',r['value']=='6' and len(r['c3']['dependencies'])==4)
        check('initial_execution',r['c3']['tier']=='direct')
        r2=s.execute(packet());r3=s.execute(packet())
        check('observed_recurrence_warm_then_hot',r2['c3']['tier']=='warm' and r3['c3']['tier']=='hot' and semantic(r)==semantic(r3))
        check('ram_payload_cap',r3['c3']['hot_bytes']<=32768)
        s.close()
        # Separate Python process: canonical state and warm result survive; RAM cache must not.
        code="import sys,json;sys.path.insert(0,sys.argv[1]);import adaptive_memory as a;s=a.Store(sys.argv[2]);print(json.dumps(s.execute(json.loads(sys.argv[3]))));s.close()"
        reopened=json.loads(subprocess.check_output([sys.executable,'-B','-c',code,str(ROOT),str(path),json.dumps(packet())],text=True))
        check('fresh_process_recovery',semantic(reopened)==semantic(r) and reopened['c3']['tier']=='warm')
        s=a.Store(path)
        s.mask('a',1,False)
        check('reversible_inhibition_transitive',s.execute(packet())['status']=='HOLD' and s.stats()['warm_bytes']==0)
        s.mask('a',1,True)
        check('restoration_same_revision',s.execute(packet())['value']=='6')
        s.register('a',2,fragment([['a','m','4','survey-a',2]]),[])
        check('revision_invalidates_dependents',s.execute(packet())['status']=='HOLD')
        check('stale_mask_refused',refused(lambda:s.mask('a',1,False)))
        check('old_version_retained',s.stats()['versions']==5)
        s.consolidate('macro',2,['a','b','rule'])
        check('explicit_reconsolidation',s.execute(packet())['value']=='12')
        check('cycle_refused',refused(lambda:s.consolidate('a',3,['macro'])))
        check('failed_change_atomic',s.execute(packet())['value']=='12')
        s.consolidate('diamond',1,['macro','a'])
        r=s.execute(packet(['diamond']))
        check('diamond_dedup',r['value']=='12' and len(r['origins'])==2 and len(r['c3']['dependencies'])==5)
        s.register('conflict',1,fragment([['a','m','9','other',1]]),[])
        check('conflict_not_cached',s.execute(packet(['macro','conflict']))['status']=='CONFLICT')
        check('unknown_not_cached',s.execute(packet(['macro'],goal='absent'))['status']=='UNKNOWN')
        # Cross-instance revision must invalidate earlier hot entries.
        for _ in range(3):s.execute(packet())
        t=a.Store(path);t.mask('b',1,False);t.close()
        check('cross_instance_invalidation',s.execute(packet())['status']=='HOLD')
        s.mask('b',1,True)
        # Tight budget: knowledge retained on disk, no forced admission.
        for _ in range(3):z=s.execute(packet(),ram_budget=0)
        check('zero_ram_cache',z['value']=='12' and z['c3']['tier']=='warm' and z['c3']['hot_bytes']==0)
        check('integrity_detection',refused(lambda:a.unpack('raw',b'{}','0'*64,2)))
        check('bounded_decode',refused(lambda:a.unpack('zlib',a.zlib.compress(b'x'*100),'0'*64,1)))
        # Hot demotion retains both warm results and canonical knowledge.
        for goal in ('a','b','area'):
            for _ in range(3):w=s.execute(packet(goal=goal),ram_budget=700)
        check('demotion_retains_disk',s.stats()['metrics'].get('demotions',0)>0 and s.stats()['hot_bytes']<=700 and s.stats()['warm_bytes']>700)
        check('demoted_goal_recoverable',s.execute(packet(goal='a'),ram_budget=700)['value']=='4')
        # Corrupt an actual durable cache record; refuse rather than return content.
        s.g.clear()
        s.db.execute("update c3_warm set body=zeroblob(n)")
        check('corrupt_warm_refuses',s.execute(packet(),mode='disk')['status']=='HOLD')
        s.mask('rule',1,False);s.mask('rule',1,True)
        check('cache_invalidation_recovers',s.execute(packet())['value']=='12')
        s.close()
        # Compare actual identical workload, including complete transaction path.
        baseline=None
        for mode in ('direct','disk','adaptive'):
            ss=a.Store(tmp/(mode+'.db'));seed(ss)
            start=time.perf_counter_ns();results=[]
            for _ in range(12):results.append(semantic(ss.execute(packet(),mode=mode,ram_budget=4096)))
            ns=time.perf_counter_ns()-start
            if baseline is None:baseline=results
            check('same_workload_'+mode,results==baseline)
            stats=ss.stats();ss.close()
            comparisons.append(dict(mode=mode,elapsed_ns=ns,database_bytes=(tmp/(mode+'.db')).stat().st_size,**stats))
        check('adaptive_hot_reuse',comparisons[2]['metrics']['hot_hits']>0 and comparisons[2]['metrics']['warm_reads']<comparisons[1]['metrics']['warm_reads'])
        check('direct_baseline_executes',comparisons[0]['metrics']['executions']==12 and comparisons[2]['metrics']['executions']==1)
        # Actual source Studio API: register, consolidate, query with C1, export, graph changes.
        studio.HOME=tmp/'studio'
        def change(cmd):
            p=tmp/'change.json';p.write_text(json.dumps(cmd));return studio.operate('c3-change',path=str(p))
        fr=fragment(rules=[['op','end','state8',['start'],['state8'],'permute',['inc']]],operators={'inc':[(i+1)%8 for i in range(8)]})
        change(dict(action='register',name='operator',revision=1,fragment=fr,depends=[]))
        change(dict(action='consolidate',name='learned',revision=1,refs=['operator']))
        src=tmp/'graph.json';src.write_text(json.dumps(dict(nodes=['a','b'],edges=[['a','b']],facts=[dict(node='b',source='observation',fact='known',revision=0,sign=1)])))
        studio.operate('import',packet=str(src))
        goal=packet(['learned'],goal='end',memory=[dict(input='start',seeds=['a'],fact='known')])
        def solve_goal(i):
            p=tmp/'goal.json';o=tmp/f'out{i}.json';p.write_text(json.dumps(goal))
            r=studio.operate('goal',path=str(p),target=str(o))
            check('studio_export_'+str(i),json.loads(o.read_text())==r)
            return r
        r=solve_goal(1)
        check('studio_C1_C2_C3_end_to_end',r['status']=='OK' and r['value']==2 and r['c3']['tier']=='direct')
        src.write_text(json.dumps(dict(nodes=['a','b'],edges=[],facts=[dict(node='b',source='observation',fact='known',revision=1,sign=-1)])))
        studio.operate('import',packet=str(src));r=solve_goal(2)
        check('fresh_graph_evidence_never_cached',r['status']=='OK' and r['value']==1 and r['c3']['tier']=='direct')
        change(dict(action='mask',name='operator',revision=1,active=False))
        check('studio_inhibition',solve_goal(3)['status']=='HOLD')
    return dict(status='PASS',checks=checks,comparisons=comparisons,scope='bounded authored typed knowledge, actual SQLite and source Studio API; no physical SSD/Windows/RSS/semantic extraction',
                source_sha256={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ('adaptive_memory.py','studio.py','carrier_spark.py','cognitive_ops.py')},
                head=os.getenv('GITHUB_SHA'),run=os.getenv('GITHUB_RUN_ID'))

if __name__=='__main__':
    try:result=run()
    except Exception as e:
        print(json.dumps(dict(status='FAIL',checks=checks,error=repr(e),head=os.getenv('GITHUB_SHA'),run=os.getenv('GITHUB_RUN_ID')),indent=2));raise
    print(json.dumps(result,indent=2))
