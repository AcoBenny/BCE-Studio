"""Deterministic assertions, independent flat relational oracle for a finite fixture."""
from core import Core,Hold,tags,canon,address
from pathlib import Path
from collections import Counter
import tempfile,random,json,time,statistics,tracemalloc,sys
S={'parent':['obj','obj'],'grand':['obj','obj'],'great':['obj','obj'],'age':['obj','int'],'adult':['obj'],'reach':['obj','obj'],'other':['obj'],'tag':['obj','int'],'long':['obj','obj'],'registered':['obj'],'vote':['obj'],'voltage':['obj','U'],'resistance':['obj','R'],'current':['obj','I'],'power':['obj','P']}
G=['great','a','d']

def fixture(e):
    p=[e.fact('parent',a,b) for a,b in [('a','b'),('b','c'),('c','d'),('x','y'),('y','z'),('z','w')]]
    g=e.rule(['grand','?x','?z'],[['parent','?x','?y'],['parent','?y','?z']])
    h=e.rule(['great','?x','?w'],[['grand','?x','?z'],['parent','?z','?w']])
    adult=e.rule(['adult','?x'],[['age','?x','?n']],[['ge','?n',18]])
    e.fact('age','a',17);e.fact('age','b',18)
    reach1=e.rule(['reach','?x','?y'],[['parent','?x','?y']]);reach2=e.rule(['reach','?x','?z'],[['reach','?x','?y'],['parent','?y','?z']])
    return p,g,h,adult,reach1,reach2

def main():
    rng=random.Random(80082);checks=Counter();report={}
    def check(name,condition):assert condition,name;checks[name]+=1
    def reject(name,fn):
        try:fn()
        except Hold:checks[name]+=1
        else:raise AssertionError(name)
    with tempfile.TemporaryDirectory() as d:
        db=Path(d)/'core.db';e=Core(db,S);p,g,h,adult,r1,r2=fixture(e)
        first=e.query(G,learn=True,route='tree');check('learn',first['status']=='OK' and first['learned'] is not None);macro=first['learned'];old=e.inspect(macro);report['first']=first
        check('macro_deps',set(old['links'])=={g,h});check('three_body',len(old['body']['body'])==3)
        check('same_id',e.fact('parent','a','b')==p[0]);addr=e.inspect(p[0])['address'];e.close();e=Core(db,S)
        check('restart',e.inspect(macro)==old and e.inspect(p[0])['address']==addr)
        novel=e.query(['great','x','w']);check('heldout_objects',novel['status']=='OK');check('learned_reused',novel['proof'][0]['cell']==macro);report['novel']=novel
        check('guard_fail',e.query(['adult','a'])['status']=='UNKNOWN');check('guard_pass',e.query(['adult','b'])['status']=='OK')
        check('recursive',e.query(['reach','a','d'])['status']=='OK');check('budget',e.query(G,budget=2)['status']=='HOLD')
        check('unknown',e.query(['great','d','a'])['status']=='UNKNOWN')
        neg=e.fact('!parent','a','b');check('conflict',e.query(G)['status']=='CONFLICT');e.revoke(neg)
        neg=e.fact('!great','d','a');check('refuted',e.query(['great','d','a'])['status']=='REFUTED');e.revoke(neg)
        check('restore_after_conflict',e.query(G)['status']=='OK')
        e.fact('parent','d','a');check('cyclic_closure',e.query(['reach','a','a'])['status']=='OK')
        reject('bad_type',lambda:e.fact('age','a','18'));reject('bool_type',lambda:e.fact('age','a',True));reject('double_negation',lambda:e.fact('!!parent','a','b'));reject('unbound',lambda:e.rule(['adult','?y'],[['age','?x','?n']]))
        reject('guard_type',lambda:e.rule(['adult','?x'],[['age','?x','?n']],[['gt','?x',18]]));reject('bad_op',lambda:e.rule(['adult','?x'],[['age','?x','?n']],[['eval','?n',18]]));reject('macro_injection',lambda:e.add(old['body']))
        # Alternate proof survives source revocation; no cached inferred facts survive incorrectly.
        alt=e.rule(['grand','?x','?z'],[['parent','?x','?y'],['parent','?y','?z']],[['neq','?x','?z']]);removed=e.revoke(g);check('specific_invalidation',set(removed)=={g,macro} and h in e.idx.cells and adult in e.idx.cells and alt in e.idx.cells)
        check('alternate_proof',e.query(G)['status']=='OK');e.revoke(alt);check('no_stale',e.query(G)['status']=='UNKNOWN');check('unrelated',e.query(['adult','b'])['status']=='OK');reject('no_reactivate',lambda:e.add(old['body'],True))
        e.close();e=Core(db,S);check('revoke_persists',macro not in e.idx.cells and e.query(G)['status']=='UNKNOWN');check('address_stable',e.inspect(p[0])['address']==addr)
        # Explicit cross-handle change detection, not a simultaneous-writer qualification.
        other=Core(db,S);other.fact('other','external');other.close();check('external_change_hold',e.query(['adult','b'])['status']=='HOLD');e.close();e=Core(db,S)
        # Add/revoke update sequences, compare every search to exact flat tags.
        live=[]
        for i in range(600):
            rid=e.fact('tag',f'o{i}',i%23);live.append(rid)
            if i%7==0 and len(live)>3:e.revoke(live.pop(rng.randrange(len(live))))
            t={'out:tag','value:'+str(rng.randrange(27))};expected=sorted(k for k,(_,_,b) in e.idx.cells.items() if t<=tags(b))
            check('dynamic_index',e.idx.find(t)==e.idx.find(t,'inverted')==expected)
        allslots=[v[1] for v in e.idx.cells.values()];check('address_unique',len(set(map(address,allslots)))==len(allslots));before={k:e.inspect(k)['address'] for k in e.idx.cells};e.close();e=Core(db,S)
        check('rebuild_equivalence',before=={k:e.inspect(k)['address'] for k in e.idx.cells})
        e.close()
    # Isolated adversarial dependency sequences, rollback and corruption checks.
    with tempfile.TemporaryDirectory() as d:
        db=Path(d)/'adversarial.db';e=Core(db,S);p,g,h,adult,r1,r2=fixture(e)
        first=e.query(G,learn=True);m=first['learned'];e.fact('parent','d','e')
        long=e.rule(['long','?a','?e'],[['great','?a','?d'],['parent','?d','?e']]);second=e.query(['long','a','e'],learn=True);check('second_macro',second['status']=='OK' and second['learned'] is not None)
        m2=second['learned'];deps=set(e.inspect(m2)['links']);check('second_deps',long in deps and (m in deps or h in deps))
        # Force explicit nested macro construction from valid proof-preserving rules.
        from core import unfold
        nested=e.add(unfold(long,e.idx.cells[long][2],m,e.idx.cells[m][2],0),True);check('nested_macro',m in e.inspect(nested)['links'])
        e.fact('registered','a');e.fact('registered','b');v=e.rule(['vote','?x'],[['adult','?x'],['registered','?x']]);good=e.query(['vote','b'],learn=True);check('guard_unfold',good['status']=='OK' and good['learned'] is not None)
        vm=good['learned'];check('guard_preserved',['ge','?fresh0',18] in e.inspect(vm)['body']['guards']);check('guard_after_learning',e.query(['vote','a'])['status']=='UNKNOWN')
        dead=e.revoke(g);check('transitive_invalidation',{m,nested}<=set(dead));check('independent_macro_survives',vm in e.idx.cells and e.query(['vote','b'])['status']=='OK')
        reject('bad_shape',lambda:e.add([]));reject('bad_guard_variable',lambda:e.rule(['adult','?x'],[['age','?x','?n']],[['ge','?missing',18]]))
        before=set(e.idx.cells);withheld=e.db.execute('SELECT count(*) FROM cell').fetchone()[0]
        with e.db:e.db.execute("UPDATE sqlite_sequence SET seq=16384 WHERE name='cell'")
        reject('capacity_rollback',lambda:e.fact('other','overflow'));check('rollback_consistency',set(e.idx.cells)==before and e.db.execute('SELECT count(*) FROM cell').fetchone()[0]==withheld)
        e.close();e=Core(db,S);check('restart_after_rollback',set(e.idx.cells)==before);e.close()
        bad=Path(d)/'bad.db';e=Core(bad,S);rid=e.fact('other','one')
        with e.db:e.db.execute('UPDATE cell SET body=? WHERE id=?',(canon({'kind':'fact','atom':['other','two']}),rid))
        e.close();reject('corrupt_cell_digest',lambda:Core(bad,S))
    # Arithmetic and relation rules share the same authoritative store and proof engine.
    from fractions import Fraction
    with tempfile.TemporaryDirectory() as d:
        db=Path(d)/'circuits.db';e=Core(db,S)
        ohm=e.rule(['current','?c','?i'],[['voltage','?c','?u'],['resistance','?c','?r']],[['calc','div','I','?u','?r','?i']])
        watt=e.rule(['power','?c','?p'],[['voltage','?c','?u'],['current','?c','?i']],[['calc','mul','P','?u','?i','?p']])
        e.fact('voltage','c0','24');e.fact('resistance','c0','6');run=e.query(['power','c0','?p'],learn=True);check('arithmetic_composition',run['status']=='OK' and run['matches']==[('power','c0','96')] and run['learned'] is not None);report['arithmetic']=run
        Path(__file__).with_name('arithmetic_reader_data.json').write_text(json.dumps({'format':'BCE-008-B-reader-1','run':run,'cells':[e.inspect(k) for k in sorted(e.idx.cells)]},indent=2)+'\n')
        learned=run['learned'];e.close();e=Core(db,S)
        for i in range(80):
            c=f'new{i}';u=Fraction(rng.randrange(-50,51),rng.randrange(1,8));r=Fraction(rng.randrange(1,51),rng.randrange(1,8));e.fact('voltage',c,str(u));e.fact('resistance',c,str(r));q=e.query(['power',c,'?p'],budget=1000000,trace=False);check('typed_rational_oracle',q['status']=='OK' and q['matches']==[('power',c,str(u*u/r))])
        reject('zero_resistance',lambda:e.fact('resistance','bad','0'));reject('noncanonical_quantity',lambda:e.fact('voltage','bad','2/2'));reject('invalid_calc_dimension',lambda:e.rule(['power','?c','?p'],[['voltage','?c','?u'],['resistance','?c','?r']],[['calc','mul','P','?u','?r','?p']]))
        clash=e.fact('voltage','c0','30');check('quantity_conflict',e.query(['power','c0','?p'],budget=1000000)['status']=='CONFLICT');e.revoke(clash);check('quantity_conflict_resolved',e.query(['power','c0','?p'],budget=1000000)['matches']==[('power','c0','96')])
        check('arithmetic_dependency_revoke',learned in e.revoke(ohm));check('arithmetic_unknown_after_revoke',e.query(['power','c0','?p'])['status']=='UNKNOWN');e.close()
    # Independent reference: graph BFS, not the rule solver; 40 graphs, all pairs.
    with tempfile.TemporaryDirectory() as d:
        for j in range(40):
            e=Core(Path(d)/f'g{j}.db',S);nodes=[str(i) for i in range(7)];arcs={(a,b) for a in nodes for b in nodes if rng.random()<.17}
            for a,b in sorted(arcs):e.fact('parent',a,b)
            e.rule(['reach','?a','?b'],[['parent','?a','?b']]);e.rule(['reach','?a','?c'],[['reach','?a','?b'],['parent','?b','?c']])
            for a in nodes:
                frontier=[b for x,b in arcs if x==a];visited=set()
                while frontier:
                    b=frontier.pop()
                    if b in visited:continue
                    visited.add(b);frontier.extend(c for x,c in arcs if x==b)
                for b in nodes:check('graph_oracle',e.query(['reach',a,b],trace=False)['status']==('OK' if b in visited else 'UNKNOWN'))
            e.close()
    # Reader packet is actual engine events, snapshot from exact same run (not synthetic animation).
    with tempfile.TemporaryDirectory() as d:
        e=Core(Path(d)/'demo.db',S);fixture(e);run=e.query(G,learn=True,route='tree');packet={'format':'BCE-008-B-reader-1','run':run,'cells':[e.inspect(k) for k in sorted(e.idx.cells)]};e.close()
        Path(__file__).with_name('reader_data.json').write_text(json.dumps(packet,indent=2)+'\n')
    report['checks']=dict(checks);report['total']=sum(checks.values());report['python']=sys.version.split()[0];print(json.dumps(report,indent=2))
if __name__=='__main__':main()
