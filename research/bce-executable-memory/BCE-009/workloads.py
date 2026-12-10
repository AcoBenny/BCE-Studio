"""Frozen synthetic task families inspired by engineering work, seed 90092.
Not production data, ACL authorization or circuit measurements."""
from collections import defaultdict,deque
from fractions import Fraction
import random
SEED=90092

def fixtures(domain):
    rng=random.Random(SEED)
    if domain=='software':
        schema={'dep':['obj','obj'],'affected':['obj','obj']}
        nodes=[f'pkg{i//8}.m{i%8}' for i in range(64)]
        edges={(nodes[i],nodes[i+1]) for i in range(63) if i%8!=7}
        for i in range(64):
            for j in range(i+2,min(64,i+9)):
                if rng.random()<.14:edges.add((nodes[i],nodes[j]))
        edges|={(nodes[i],nodes[i+8]) for i in range(0,56,8)}
        facts=[('dep',x,y) for x,y in sorted(edges)]
        rules=[(['affected','?a','?b'],[['dep','?a','?b']],[]),(['affected','?a','?c'],[['affected','?a','?b'],['dep','?b','?c']],[])]
        goals=[]
        for i in (0,5,16,24,40,56):
            goals.append(['affected',nodes[i],'?target']);goals.extend(['affected',nodes[i],nodes[rng.randrange(64)]] for _ in range(7))
        add=('dep',nodes[63],nodes[0]);drop=facts[len(facts)//2]
    elif domain=='access':
        schema={'member':['obj','obj'],'right':['obj','obj'],'level':['obj','int'],'allow':['obj','obj']}
        facts=[];roles=[f'role{i}' for i in range(8)];users=[f'user{i}' for i in range(80)];docs=[f'doc{i}' for i in range(12)]
        for u in users:
            facts.append(('level',u,rng.randrange(1,6)))
            for r in rng.sample(roles,2):facts.append(('member',u,r))
        for r in roles:
            for f in rng.sample(docs,4):facts.append(('right',r,f))
        facts.append(('right','newrole','doc0'))
        rules=[(['allow','?u','?d'],[['member','?u','?r'],['right','?r','?d'],['level','?u','?n']],[['ge','?n',3]])]
        goals=[]
        for u in users[:24]:goals.extend([['allow',u,'?doc'],['allow',u,docs[rng.randrange(12)]],['allow',u,docs[rng.randrange(12)]]])
        add=('member',users[2],'newrole');drop=next(f for f in facts if f[:2]==('member',users[4]))
    elif domain=='circuits':
        schema={'voltage':['obj','U'],'resistance':['obj','R'],'current':['obj','I'],'power':['obj','P']}
        facts=[];nodes=[f'circuit{i}' for i in range(32)]
        for c in nodes:facts.extend([('voltage',c,str(rng.randrange(1,49))),('resistance',c,str(rng.randrange(1,21)))])
        rules=[(['current','?c','?i'],[['voltage','?c','?u'],['resistance','?c','?r']],[['calc','div','I','?u','?r','?i']]),(['power','?c','?p'],[['voltage','?c','?u'],['current','?c','?i']],[['calc','mul','P','?u','?i','?p']])]
        goals=[['power',c,'?p'] for c in nodes[:24]]+[['current',c,'?i'] for c in nodes[:8]]+[['power','missing','?p']]
        drop=next(f for f in facts if f[:2]==('voltage',nodes[2]));add=('voltage',nodes[2],str(int(drop[2])+1))
    else:raise ValueError(domain)
    return schema,sorted(set(facts)),rules,goals,add,drop

class Direct:
    """Domain-specific dynamic indexed baseline; no generic cell proof or SQLite."""
    def __init__(self,domain,facts):
        self.domain=domain;self.by=defaultdict(set)
        for f in facts:self.add(f)
    def add(self,f):self.by[f[:2]].add(f[2])
    def revoke(self,f):self.by[f[:2]].remove(f[2])
    def query(self,g):
        p,x,y=g
        if self.domain=='software':
            q=deque([x]);seen=set();expanded=set()
            while q:
                a=q.popleft()
                if a in expanded:continue
                expanded.add(a)
                for b in self.by.get(('dep',a),()):
                    if b not in seen:seen.add(b);q.append(b)
                if not y.startswith('?') and y in seen:break
            out=seen
        elif self.domain=='access':
            out=set().union(*(self.by.get(('right',r),set()) for r in self.by.get(('member',x),()))) if any(n>=3 for n in self.by.get(('level',x),())) else set()
        else:
            if any(k[0] in ('voltage','resistance') and len(v)>1 for k,v in self.by.items()):return ['CONFLICT',[]]
            us=self.by.get(('voltage',x),());rs=self.by.get(('resistance',x),());out=set()
            if len(us)==len(rs)==1:
                u=Fraction(next(iter(us)));r=Fraction(next(iter(rs)));out={str(u*u/r if p=='power' else u/r)}
        rows=[[p,x,t] for t in sorted(out) if y.startswith('?') or y==t]
        return ['OK' if rows else 'UNKNOWN',rows]
