"""Deterministic self-executed differential, provenance and resource tests."""
from collections import Counter,defaultdict,deque
from tempfile import TemporaryDirectory
from pathlib import Path
from hashlib import sha256
import json,random,subprocess,sys,sqlite3
from runtime import Runtime
from adaptive import AdaptiveCore
from limits import bounded_query,launch
from core import var
SEED=90091

def signature(r):return r['status'],sorted(tuple(x) for x in r.get('matches',[]))

def proof_check(e,r):
    if r['status']!='OK':return not r['proof'] and not r['matches']
    rows={tuple(x['atom']):x for x in r['proof']};done=set();active=set()
    def visit(a):
        if a in done:return True
        if a in active or a not in rows:return False
        active.add(a);row=rows[a];rid=row['cell']
        if rid not in e.idx.cells:return False
        b=e.idx.cells[rid][2];ps=[tuple(p) for p in row['parents']]
        if b['kind']=='fact':ok=tuple(b['atom'])==a and not ps
        elif b['guards']:return False # This checker is scoped to the guard-free graph fixture.
        else:
            env={}
            def bind(p,v):
                if p[0]!=v[0] or len(p)!=len(v):return False
                for x,y in zip(p[1:],v[1:]):
                    if var(x):
                        if env.setdefault(x,y)!=y:return False
                    elif x!=y:return False
                return True
            ok=bind(b['head'],a) and len(ps)==len(b['body']) and all(bind(p,v) for p,v in zip(b['body'],ps)) and all(visit(p) for p in ps)
        active.remove(a);done.add(a);return ok
    return all(visit(tuple(a)) for a in r['matches'])

def main():
    rng=random.Random(SEED);checks=Counter();samples={}
    def ck(name,v):
        assert v,name;checks[name]+=1
    S={'edge':['obj','obj'],'reach':['obj','obj'],'other':['obj'],'extra':['obj','obj']}
    with TemporaryDirectory() as d:
        d=Path(d)
        for trial in range(12):
            e=Runtime(d/f'e{trial}',S,cache_entries=64);b=AdaptiveCore(d/f'b{trial}',S,cache_entries=0)
            def both(fn,*args):
                a=getattr(e,fn)(*args);c=getattr(b,fn)(*args);assert a==c;return a
            nodes=[str(i) for i in range(8)];edges={(x,y) for x in nodes for y in nodes if rng.random()<.19};adj=defaultdict(set)
            for x,y in sorted(edges):both('fact','edge',x,y);adj[x].add(y)
            both('rule',['reach','?a','?b'],[['edge','?a','?b']]);both('rule',['reach','?a','?c'],[['reach','?a','?b'],['edge','?b','?c']])
            for x in nodes:
                frontier=list(adj[x]);seen=set()
                while frontier:
                    y=frontier.pop()
                    if y in seen:continue
                    seen.add(y);frontier.extend(adj[y]-seen)
                w=['reach',x,'?target'];r=e.query(w);ref=b.query(w)
                ck('wildcard_differential',signature(r)==signature(ref));ck('wildcard_oracle',{a[2] for a in r['matches']}==seen);ck('wildcard_provenance',proof_check(e,r));ck('dispatch',r['solver']=='indexed_bfs')
                for y in nodes:
                    g=['reach',x,y];a=e.query(g);c=b.query(g)
                    ck('ground_differential',signature(a)==signature(c));ck('ground_oracle',a['status']==('OK' if y in seen else 'UNKNOWN'));ck('ground_provenance',proof_check(e,a));ck('table_subsumption',a['solver']=='table_subsumption')
            # Add then remove an edge that wasn't present, preserving old revoked-identity semantics.
            missing=next(((x,y) for x in nodes for y in nodes if (x,y) not in edges),None)
            if missing:
                rr=both('fact','edge',*missing)
                for q in [['reach',missing[0],missing[1]],['reach',nodes[0],'?v']]:
                    a=e.query(q);ck('mutation_differential',signature(a)==signature(b.query(q)));ck('mutation_provenance',proof_check(e,a))
                both('revoke',rr);ck('mutation_revoke',signature(e.query(['reach',*missing]))==signature(b.query(['reach',*missing])))
            neg=both('fact','!edge','1','2');a=e.query(['reach','0','?v']);ck('opposition_fallback',a['solver']=='horn' and signature(a)==signature(b.query(['reach','0','?v'])));both('revoke',neg)
            # A third producer cannot be silently ignored by the specialist.
            both('fact','extra','0','7');r=both('rule',['reach','?a','?b'],[['extra','?a','?b']]);a=e.query(['reach','0','7']);ck('new_producer_fallback',a['solver']=='horn' and signature(a)==signature(b.query(['reach','0','7'])));both('revoke',r)
            ck('explicit_tree',e.query(['reach','0','7'],route='tree')['solver']=='horn');ck('budget_hold',e.query(['reach','0','7'],budget=1)['status']=='HOLD')
            e.close();b.close()
    with TemporaryDirectory() as d:
        d=Path(d);S2={'member':['obj','obj'],'level':['obj','int'],'allow':['obj','obj'],'right':['obj','obj'],'other':['obj']}
        e=Runtime(d/'r',S2);b=AdaptiveCore(d/'c',S2,cache_entries=0)
        def both(fn,*args):
            a=getattr(e,fn)(*args);c=getattr(b,fn)(*args);assert a==c;return a
        both('rule',['allow','?u','?d'],[['member','?u','?r'],['right','?r','?d'],['level','?u','?n']],[['ge','?n',3]])
        both('fact','right','team','file');both('fact','level','alice',4);both('fact','member','alice','team')
        ga=['allow','alice','file'];gb=['allow','bob','file'];ck('access_initial',e.query(ga)['status']=='OK' and e.query(gb)['status']=='UNKNOWN');e.query(ga);e.query(gb)
        r=both('fact','member','bob','team');ck('granular_positive_retained',e.query(ga)['cache_hit']);ck('granular_missing_invalidated',not e.query(gb)['cache_hit']);ck('granular_counter',e.metrics['granular_retained']>0)
        both('fact','level','bob',5);ck('negative_cache_repaired',e.query(gb)['status']=='OK');ck('same_predicate_positive_preserved',e.query(ga)['cache_hit'])
        both('revoke',r);ck('granular_revoke_retained',e.query(ga)['cache_hit']);ck('revoked_answer',e.query(gb)['status']=='UNKNOWN')
        # Unbound joined roles affect many users; cannot safely skip these changes.
        both('fact','right','team','newfile');ck('unbound_join_invalidates',not e.query(ga)['cache_hit']);ck('new_match',e.query(['allow','alice','newfile'])['status']=='OK')
        neg=both('fact','!member','alice','team');ck('negative_broad_invalidates',e.query(gb)['status']=='CONFLICT');both('revoke',neg);ck('recover_after_negation',e.query(gb)['status']=='UNKNOWN')
        # Fuzz an ordered mutation stream and inspect all prior goals after each update.
        active=[];users=[f'u{i}' for i in range(6)];goals=[['allow',u,f] for u in ['alice','bob']+users for f in ('file','newfile')]
        for u in users:both('fact','level',u,4)
        for i in range(30):
            if active and rng.random()<.4:
                j=rng.randrange(len(active));both('revoke',active.pop(j))
            else:
                u=rng.choice(users);role='role'+str(i);active.append(both('fact','member',u,role));both('fact','right',role,rng.choice(['file','newfile']))
            for g in goals:
                a=e.query(g);ck('mutation_stream',signature(a)==signature(b.query(g)))
                ck('live_proof_cells',all(x['cell'] in e.idx.cells for x in a['proof']))
        ck('watch_integrity',all(k in e.cache for keys in e.watch.values() for k in keys));samples['granular_metrics']=dict(e.metrics);e.close();b.close()
    # Optional materialization ablation: exact derived copy has the same dependency watches.
    with TemporaryDirectory() as d:
        e=Runtime(Path(d)/'ablation.db',S,materialize_subsumed=True);r=e.fact('edge','a','b');e.fact('edge','b','c');e.rule(['reach','?a','?b'],[['edge','?a','?b']]);e.rule(['reach','?a','?c'],[['reach','?a','?b'],['edge','?b','?c']]);g=['reach','a','c'];e.query(['reach','a','?v']);hit=e.query(g);ck('ablation_subsumed',hit['solver']=='table_subsumption');hit['proof'][0]['cell']='tampered';same=e.query(g);ck('ablation_copy_integrity',proof_check(e,same) and same['events'][0]['event']=='proof_cache_hit');e.revoke(r);ck('ablation_invalidation',e.query(g)['status']=='UNKNOWN');e.close()
    # Actual OS envelope + deliberately failing isolated probes, not a production security test.
    with TemporaryDirectory() as d:
        d=Path(d);db=d/'db';e=Runtime(db,S);e.fact('edge','a','b');e.rule(['reach','?a','?b'],[['edge','?a','?b']]);e.rule(['reach','?a','?c'],[['reach','?a','?b'],['edge','?b','?c']]);e.close();before=sha256(db.read_bytes()).hexdigest()
        good=bounded_query(db,S,['reach','a','b']);ck('bounded_success',good['status']=='OK' and good['result']['matches']==[['reach','a','b']]);ck('observed_limits',good['limits']['address_space']==[768*1024**2]*2 and good['limits']['cpu_seconds']==[5,5] and good['limits']['file_bytes']==[8*1024**2]*2);ck('source_unchanged',sha256(db.read_bytes()).hexdigest()==before)
        low=bounded_query(db,S,['reach','a','b'],budget=1);ck('bounded_work_hold',low['status']=='HOLD')
        wall=launch('limit_probe.py',{'mode':'wall'},wall_s=.1);ck('wall_enforced',wall['status']=='HOLD' and wall['reason']=='wall timeout')
        cpu=launch('limit_probe.py',{'mode':'cpu'},cpu_s=3,wall_s=10);ck('cpu_enforced',cpu['status']=='HOLD' and cpu['reason']=='worker exit' and cpu['returncode'] in (-9,-24))
        mem=launch('limit_probe.py',{'mode':'memory'},as_bytes=768*1024**2);ck('address_space_enforced',mem['status']=='HOLD' and mem['reason']=='MemoryError')
        fs=launch('limit_probe.py',{'mode':'file'},file_bytes=65536,output_bytes=4096);ck('file_limit_enforced',fs['status']=='HOLD' and fs['reason']=='EFBIG')
        # Output cap on an actual complete proof packet; no partial match is accepted.
        e=Runtime(db,S);[e.fact('edge','a','node'+str(i)) for i in range(12)];e.close();before_output=sha256(db.read_bytes()).hexdigest()
        output=bounded_query(db,S,['reach','a','?v'],output_bytes=1024);ck('output_cap',output['status']=='HOLD' and output['reason']=='output limit');ck('output_source_unchanged',sha256(db.read_bytes()).hexdigest()==before_output)
        ck('request_cap',launch('limit_probe.py',{'mode':'wall','extra':'x'*66000})['reason']=='request bytes')
        bad=bounded_query(db,S,['reach','a','b'],as_bytes=1);ck('invalid_limit',bad['status']=='HOLD');ck('source_still_unchanged',sha256(db.read_bytes()).hexdigest()==before_output)
        # Kill a disposable writer before commit: SQL rollback evidence, not power-loss proof.
        code="import sqlite3,os,sys;c=sqlite3.connect(sys.argv[1]);c.execute('BEGIN IMMEDIATE');c.execute('UPDATE cell SET active=0');os._exit(17)"
        child=subprocess.run([sys.executable,'-c',code,str(db)],check=False);ck('crash_fixture_exit',child.returncode==17);e=Runtime(db,S);ck('rollback_reopen',e.query(['reach','a','b'])['status']=='OK');e.close()
        samples['limits']={'success':good,'low_budget':low,'wall':wall,'cpu':cpu,'memory':mem,'file':fs,'invalid':bad,'output':output,'crash_exit':child.returncode}
    print(json.dumps({'seed':SEED,'checks':dict(checks),'total':sum(checks.values()),'samples':samples,'python':sys.version.split()[0]},indent=2))
if __name__=='__main__':main()
