"""Deterministic differential and adversarial checks; authored locally, not independent review."""
from adaptive import AdaptiveCore, bundle,hv,BITS,atom_features
from legacy_core import Core as Baseline
from core import Hold, tags, unfold
from test_core import S, fixture, G
from tempfile import TemporaryDirectory
from pathlib import Path
from collections import Counter, defaultdict,deque
import random,json,sys

SEED=80084

def main():
    rng=random.Random(SEED); checks=Counter(); samples={}
    def ck(name,v):
        assert v,name; checks[name]+=1
    def compare(e,b,g,**kw):
        a=e.query(g,**kw); c=b.query(g,**kw)
        ck('differential',a['status']==c['status'] and a['matches']==c['matches']);return a
    # HDC majority exact bit reference independent of bit-sliced implementation.
    for n in range(1,20):
        fs=[f'feature{i}' for i in range(n)];v=bundle(fs);vs=[hv(f) for f in fs];tie=hv('tie')
        for i in range(BITS):
            c=sum((x>>i)&1 for x in vs)
            ck('bundle_bits',(v>>i)&1==int(c*2>n or c*2==n and (tie>>i)&1))
    with TemporaryDirectory() as d:
        d=Path(d);e=AdaptiveCore(d/'a.db',S,cache_entries=8);b=Baseline(d/'b.db',S);fixture(e);fixture(b)
        def both(method,*args):
            a=getattr(e,method)(*args);c=getattr(b,method)(*args);assert a==c;return a
        first=compare(e,b,G);ck('demand_emitted',any(x['event']=='demand_plan' for x in first['events']));samples['cold']=first
        hit=compare(e,b,G);ck('proof_reuse',hit['cache_hit'] and hit['proof']==first['proof'] and hit['events'][0]['event']=='proof_cache_hit');samples['warm']=hit
        hit['proof'][0]['cell']='tampered';ck('result_copy',e.query(G)['proof'][0]['cell']==first['proof'][0]['cell'])
        ck('low_budget',e.query(G,budget=1)['status']=='HOLD')
        ck('tree_real',any(x['event']=='clue' for x in e.query(G,route='tree')['events']))
        unknown=['great','p','q'];ck('unknown_initial',compare(e,b,unknown)['status']=='UNKNOWN');ck('unknown_cached',e.query(unknown)['cache_hit'])
        both('fact','other','unrelated');ck('unrelated_retains_cache',e.query(G)['cache_hit'] and e.query(unknown)['cache_hit'])
        neg=both('fact','!parent','x','y');a=compare(e,b,G);ck('broad_conflict_preserved',a['status']=='CONFLICT' and not a['cache_hit'] and not any(x['event']=='demand_plan' for x in a['events']));both('revoke',neg);ck('conflict_recovered',compare(e,b,G)['status']=='OK')
        neg=both('fact','!great','p','q');ck('new_refutation_invalidates',compare(e,b,unknown)['status']=='REFUTED');both('revoke',neg)
        for x,y in [('p','r'),('r','s'),('s','q')]:both('fact','parent',x,y)
        ck('new_positive_invalidates',compare(e,b,unknown)['status']=='OK');ck('negative_cache_not_reused',e.query(unknown)['cache_hit'])
        # Alternate proof with revoked cell: preserve reachability, do not preserve old proof.
        one=both('fact','parent','a','d');a=compare(e,b,['reach','a','d']);ck('reachable',a['status']=='OK');both('revoke',one);a=compare(e,b,['reach','a','d']);ck('alternate_route',a['status']=='OK' and not a['cache_hit'] and all(x['cell']!=one for x in a['proof']))
        # New producer expands dependency graph; negative cache must be invalidated.
        g=['grand','n','m'];ck('unknown_before_producer',compare(e,b,g)['status']=='UNKNOWN');both('fact','other','n');r=both('rule',['grand','?x','m'],[['other','?x']]);ck('new_producer',compare(e,b,g)['status']=='OK');both('revoke',r);ck('producer_revoked',compare(e,b,g)['status']=='UNKNOWN')
        # Active HDC descriptor updates, candidate ranking never asserts truth.
        rid=both('fact','tag','token',12);a=e.suggest(['tag','token',12]);ck('candidate_only',a['status']=='CANDIDATES' and not a['authoritative'] and 'proof' not in a);ck('new_vector',rid in e.vectors and e.inspect(rid)['hdc_bits']==1024);both('revoke',rid);ck('vector_revoke',rid not in e.vectors and all(x['id']!=rid for x in e.suggest(['tag','token',12])['candidates']));ck('candidate_budget',e.suggest(G,budget=1)['status']=='HOLD');ck('association_no_truth',e.query(['tag','token',12])['status']=='UNKNOWN')
        for i in range(20):e.query(['adult',str(i)])
        ck('bounded_lru',len(e.cache)<=8 and e.cache_bytes<=e.byte_limit and e.metrics['evicted']>0);ck('watch_integrity',all(k in e.cache for keys in e.watch.values() for k in keys))
        for g in [['reach','a','d'],['adult','a'],['adult','b'],['grand','?x','?y'],['great','p','q'],['!great','p','q'],['reach','a','?y']]:compare(e,b,g)
        e.close();e=AdaptiveCore(d/'a.db',S);ck('cache_transient',not e.cache);ck('vector_rebuilt',set(e.vectors)==set(e.idx.cells));compare(e,b,G)
        external=Baseline(d/'a.db',S);external.fact('other','external');external.close();ck('external_change_hold',e.query(G)['status']=='HOLD');e.close();b.close()
    # Random recursive graphs, all pairs and bound/wildcard queries; independent BFS oracle.
    with TemporaryDirectory() as d:
        for j in range(25):
            e=AdaptiveCore(Path(d)/f'a{j}',S,cache_entries=32);b=Baseline(Path(d)/f'b{j}',S);nodes=[str(i) for i in range(8)]
            arcs={(x,y) for x in nodes for y in nodes if rng.random()<.19};adj=defaultdict(set)
            for x,y in sorted(arcs):e.fact('parent',x,y);b.fact('parent',x,y);adj[x].add(y)
            for obj in [e,b]:
                obj.rule(['reach','?x','?y'],[['parent','?x','?y']]);obj.rule(['reach','?x','?z'],[['reach','?x','?y'],['parent','?y','?z']])
            for x in nodes:
                todo=list(adj[x]);seen=set()
                while todo:
                    y=todo.pop()
                    if y in seen:continue
                    seen.add(y);todo.extend(adj[y]-seen)
                for y in nodes:
                    a=compare(e,b,['reach',x,y],trace=False);ck('bfs_oracle',a['status']==('OK' if y in seen else 'UNKNOWN'))
                a=compare(e,b,['reach',x,'?v'],trace=False);ck('wildcard_oracle',{r[2] for r in a['matches']}==seen)
            e.close();b.close()
    # Demand widening: a goal's bound argument cannot be propagated through swapped or unrelated variables.
    with TemporaryDirectory() as d:
        schema={k:['obj','obj'] for k in ('edge','p','q','r')};e=AdaptiveCore(Path(d)/'a',schema);b=Baseline(Path(d)/'b',schema)
        for c in [e,b]:
            for a,x in [('a','b'),('b','c'),('c','a'),('d','c')]:c.fact('edge',a,x)
            c.rule(['p','?x','?y'],[['edge','?x','?y']]);c.rule(['p','?x','?y'],[['p','?y','?x']]);c.rule(['q','?x','?z'],[['p','?x','?y'],['p','?y','?z']]);c.rule(['r','a','?z'],[['q','d','?z']])
        for p in ('p','q','r'):
            for x in 'abcd':
                for y in 'abcd':compare(e,b,[p,x,y],trace=False)
        e.close();b.close()
    # Quantity closure and macro learning retain exact BCE-B semantics and domain guards.
    with TemporaryDirectory() as d:
        e=AdaptiveCore(Path(d)/'a',S);b=Baseline(Path(d)/'b',S)
        for c in [e,b]:
            c.rule(['current','?c','?i'],[['voltage','?c','?u'],['resistance','?c','?r']],[['calc','div','I','?u','?r','?i']]);c.rule(['power','?c','?p'],[['voltage','?c','?u'],['current','?c','?i']],[['calc','mul','P','?u','?i','?p']]);c.fact('voltage','c','24');c.fact('resistance','c','6')
        a=compare(e,b,['power','c','?v'],learn=True);ck('macro_learning',a['learned'] is not None and a['matches']==[('power','c','96')]);ck('quantity_fallback',not any(x['event']=='demand_plan' for x in a['events']))
        ck('quantity_cache',compare(e,b,['power','c','?v'])['status']=='OK');ck('quantity_hit',e.query(['power','c','?v'])['cache_hit'])
        for c in [e,b]:c.fact('voltage','other','2');c.fact('voltage','other','3')
        ck('remote_quantity_conflict',compare(e,b,['power','c','?v'])['status']=='CONFLICT');e.close();b.close()
    # Contextual associations: different objects with analogous roles, not identical words.
    with TemporaryDirectory() as d:
        schema={'voltage':['obj','U'],'resistance':['obj','R'],'length':['obj','L'],'width':['obj','W'],'connected':['obj','obj']}
        e=AdaptiveCore(Path(d)/'context.db',schema);rs=[]
        for i in range(12):
            x='c'+str(i);rs.append(e.fact('voltage',x,str(i+1)));e.fact('resistance',x,'2');e.fact('connected',x,'grid')
            y='b'+str(i);e.fact('length',y,str(i+1));e.fact('width',y,'2')
        for i in range(12):
            for method in ('hdc','jaccard'):
                c=e.context_suggest('c'+str(i),method=method,k=5)
                ck('context_group',len(c['candidates'])==5 and all(x['entity'].startswith('c') for x in c['candidates']) and not c['authoritative'])
        before=e.context_suggest('c0',method='jaccard');e.revoke(rs[0]);after=e.context_suggest('c0',method='jaccard')
        ck('context_updates','role:voltage:1' in before['query_clues'] and 'role:voltage:1' not in after['query_clues']);ck('context_unknown',e.context_suggest('missing')['status']=='UNKNOWN');ck('context_budget',e.context_suggest('c0',budget=1)['status']=='HOLD');ck('context_no_new_facts',e.query(['voltage','c0','?u'])['status']=='UNKNOWN');samples['context']=after;e.close()
    print(json.dumps({'seed':SEED,'checks':dict(checks),'total':sum(checks.values()),'samples':samples,'python':sys.version.split()[0]},indent=2))
if __name__=='__main__':main()
