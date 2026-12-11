"""Deterministic paired Studio lifecycle qualification. Real Rust only with --exe.
No model, CI, installer or online access. All workspaces disposable.
"""
import argparse, hashlib, json, platform, statistics, sys, tempfile, time
from pathlib import Path
from fractions import Fraction
from unittest.mock import patch
from prepare_port import build
GENERATED=build()
from plasticity22 import Store, S, B, digest, Hold
from native_adapter import NativeRuntime

def require(ok,msg):
    if not ok:raise AssertionError(msg)

def add(s, facts, rules=()):
    data={'source':'owned deterministic QA fixture','facts':facts,'rules':list(rules)}
    return s.commit(data,s.preview(data)['digest'])

def answer(r):
    return {'status':r['status'],'matches':r['matches'],'verified':r['verified']}

def rows(s):
    return [{k:c[k] for k in ('slot','id','body','active')} for c in s.state()['cells']]

def reject(fn):
    try:fn()
    except (ValueError,Hold):return True
    raise AssertionError('Expected rejection')

def lifecycle(root,exe=None,full=False):
    out={}; start=time.perf_counter(); root=Path(root)
    goal=['power','c','?v']; facts=[['voltage','c','12'],['resistance','c','3'],['edge','a','b'],['edge','b','z']]
    with Store(root/'work',exe) as s:
        rid=add(s,facts,['ohm-current','electrical-power','reach-direct','reach-recursive']); orig=B.file_state(s.open()[1]);cid=s.clues(rid,'power')['candidates'][0]['id'];p=s.consolidate_preview(rid,cid,goal)
        require(p['matches']==[['power','c','48']],'original witness')
        reject(lambda:s.consolidate(rid,cid,goal,p['digest'],False));reject(lambda:s.consolidate(rid,cid,goal,'0'*64,True));require(s.open()[0]==rid and B.file_state(s.open()[1])==orig,'approval isolation')
        admitted=s.consolidate(rid,cid,goal,p['digest'],True);require(admitted!=rid,'admission revision');out['macro']=cid;out['admission']=rows(s)
        reject(lambda:s.consolidate(rid,cid,goal,p['digest'],True));out['stale_approval_rejected']=True
    with Store(root/'work',exe) as s:
        require(s.open()[0]==admitted,'reopen');q=s.reuse(admitted,cid,goal);require(q['verified'] and q['matches']==[['power','c','48']],'persisted reuse');out['reuse']=answer(q)
        vals=[('0','7'),('-3','4'),('5/2','2/3'),('7','3'),('1/2','3/5'),('11','7'),('-2/3','5/8'),('13','8'),('4','1'),('25','2'),('1/7','3/2'),('23','5')]
        rid=add(s,[a for j,(u,r) in enumerate(vals) for a in [['voltage',f'fresh{j}',u],['resistance',f'fresh{j}',r]]]);out['transfer']=[];times=[]
        for j,(u,r) in enumerate(vals):
            g=['power',f'fresh{j}','?v'];gold=[['power',f'fresh{j}',str(Fraction(u)**2/Fraction(r))]];t=time.perf_counter();a=s.query(g);times.append((time.perf_counter()-t)*1000);b=s.reuse(rid,cid,g)
            require(a['verified'] and b['verified'] and a['matches']==b['matches']==gold,'new entity exactness');out['transfer'].append(answer(a))
        out['benchmark']={'cold_verified_query_ms':times,'median_ms':statistics.median(times),'queries':len(times),'definition':'one end-to-end Store.query, fresh copy, proof checked; includes native process startup where applicable'}
        before=B.file_state(s.open()[1]);v={'revision':rid,'goal':goal,'scenarios':[{'name':'double','steps':[{'old':['voltage','c','12'],'new':['voltage','c','24'],'requires':[]}]},{'name':'missing','steps':[{'old':['resistance','c','3'],'new':None,'requires':[]} ]},{'name':'conflict','steps':[{'old':None,'new':['voltage','c','6'],'requires':[]}]},{'name':'guard','steps':[{'old':None,'new':['voltage','c','6'],'requires':[['edge','x','y']]}]}]}
        sim=s.imagine(v);out['scenarios']=[{'name':r['name'],'result':answer(r['result']),'comparison':r['comparison']} for r in sim['scenarios']]
        require([r['result']['status'] for r in out['scenarios']]==['OK','UNKNOWN','CONFLICT','HOLD'],'scenario statuses');require(out['scenarios'][0]['result']['matches']==[['power','c','192']],'scenario value');require(sim['base_unchanged'] and B.file_state(s.open()[1])==before and s.open()[0]==rid,'hypothesis isolation');out['base_unchanged']=True
        reject(lambda:s.bundle_preview(sim))
        dep=p['macro']['deps'][1];cp=s.cascade_preview(rid,dep);require(set(cp['removed'])=={dep,cid},'cascade closure');reject(lambda:s.revoke(dep,rid));reject(lambda:s.cascade(rid,dep,cp['digest'],False));after=s.cascade(rid,dep,cp['digest'],True);out['revoked']=cp['removed'];require(s.query(goal)['status']=='UNKNOWN','dependency invalidation');reject(lambda:s.reuse(after,cid,goal));rp=s.restore_preview(rid);rest=s.restore(rid,rp['digest']);require(s.query(goal)['matches']==[['power','c','48']],'restore');out['restored']=rows(s)
        # Failure injection is a wrapper test, never a native crash claim.
        original=s.open()[0];original_bytes=B.file_state(s.open()[1]);d={'source':'owned QA failure injection','facts':[['edge','x','y']]};pv=s.preview(d)
        with patch.object(s,'publish',side_effect=ValueError('fixture publication failure')):reject(lambda:s.commit(d,pv['digest']))
        require(s.open()[0]==original and B.file_state(s.open()[1])==original_bytes,'publication failure isolation');out['publication_failure_isolated']=True
        if full:
            count=1024-s.state()['total']
            for i in range(0,count,32):add(s,[['edge',f'n{j}','end'] for j in range(i,min(i+32,count))])
            require(s.state()['total']==1024 and s.state()['capacity_max']==1024,'capacity');reject(lambda:s.preview(d));out['capacity']=1024
        packet=s.export_bundle();source_rows=rows(s);out['bundle_count']=len(packet['payload']['cells'])
        with Store(root/'import',exe) as dest:
            preview=dest.bundle_preview(packet);new=dest.bundle_import(packet,preview['digest'],True)
            require(B.read_cells(dest.open()[1],S.SC)==B.read_cells(s.open()[1],S.SC),'transfer equality');require(dest.reuse(new,cid,goal)['matches']==[['power','c','48']],'macro transfer');out['imported']=len(dest.state()['cells'])
        out['final_rows']=source_rows
    out['lifecycle_ms']=(time.perf_counter()-start)*1000
    return out

def adapter_negative():
    # Synthetic transport-only controls; no real native evidence.
    a=NativeRuntime(Path('not-an-executable'),Path('not-a-db'),S.SC)
    fact={'kind':'fact','atom':['edge','x','y']};checks=0
    for response in ({'status':'HOLD','reason':'worker exit'},{'status':'OK','response':{'status':'OK','value':[]}}, {'status':'OK','response':{'status':'OK','value':{'id':'wrong'}}}):
        with patch.object(B,'bounded',return_value=response) as m:
            reject(lambda:a.add(fact));require(m.call_count==1,'no retry/fallback');checks+=1
    with patch.object(B,'bounded') as m:
        reject(lambda:a.query(['edge','x','y'],learn=True));require(not m.called,'no learning call');checks+=1
        a.calls=1100;reject(lambda:a.add(fact));require(not m.called,'stage cap');checks+=1
    return checks

def native_crash(exe,root):
    # Actual process-exit fixtures ONLY on copies; never on the authoritative workspace.
    with Store(Path(root)/'original',exe) as s:
        rid=add(s,[['edge','a','b']]);_,base,_=s.open();raw=B.file_state(base);fact={'kind':'fact','atom':['edge','x','y']};cid=digest(fact);out=[]
        for phase,code,expected in [('precommit',17,False),('postcommit',23,True)]:
            stage=Path(root)/(phase+'.db');stage.write_bytes(raw)
            r=B.bounded([Path(exe),stage,B.canon(S.SC),'--write','--fixture','--gate'],{'op':'add','body':fact,'crash':phase});require(r.get('status')=='HOLD' and r.get('returncode')==code,'crash receipt '+str(r))
            a=NativeRuntime(exe,stage,S.SC);a.request({'op':'hello'},True);cells=B.read_cells(stage,S.SC);require((cid in cells)==expected,'reconciliation '+phase);require(s.open()[0]==rid and B.file_state(base)==raw,'original changed');out.append({'phase':phase,'receipt':r,'committed':expected})
        return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--exe',type=Path);p.add_argument('--reference',action='store_true');p.add_argument('--full',action='store_true');a=p.parse_args();require(bool(a.exe)!=a.reference,'Select exactly one mode');
    if a.exe:require(a.exe.is_file(),'Native executable missing; no fallback')
    out={'host':platform.platform(),'python':sys.version,'generated_git_blobs':GENERATED,'adapter_negative_controls':adapter_negative(),'native':'NOT_RUN','full':a.full}
    stage='reference'
    try:
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);out['reference']=lifecycle(root/'reference',full=a.full)
            if a.exe:
                stage='native';out['exe_sha256']=hashlib.sha256(a.exe.read_bytes()).hexdigest();out['native_status']='RUNNING';out['native']=lifecycle(root/'native',a.exe,full=a.full)
                stage='parity';left={k:v for k,v in out['reference'].items() if k not in ('benchmark','lifecycle_ms')};right={k:v for k,v in out['native'].items() if k not in ('benchmark','lifecycle_ms')};require(left==right,'Differential lifecycle mismatch');out['parity']='PASS'
                stage='crash';out['crash']=native_crash(a.exe,root/'crash');out['native_status']='PASS_IN_SCOPE'
    except Exception as exc:
        out['failure']={'stage':stage,'type':type(exc).__name__,'reason':str(exc)}
        if a.exe:out['native_status']='HOLD'
        print(json.dumps(out,sort_keys=True,allow_nan=False),flush=True);raise
    print(json.dumps(out,sort_keys=True,allow_nan=False),flush=True)
if __name__=='__main__':main()
