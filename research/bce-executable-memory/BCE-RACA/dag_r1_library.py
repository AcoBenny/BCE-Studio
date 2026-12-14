"""DEV010R1: distinct classical leaf-pattern and typed anti-unification libraries.
Only exact source-matched training records supplied by trusted controller. No authority."""
from itertools import combinations,product
from collections import Counter
import dag_worker as W

def holes(p):
    if p[1]=='hole':return {p}
    return holes(p[2])|holes(p[3])
def pnodes(p):
    if p[1]=='hole':return set()
    return pnodes(p[2])|pnodes(p[3])|{p}
def psize(p):return len(pnodes(p))
def literal(e):
    env={}
    def walk(x):
        if x[1]=='input':
            if x not in env:env[x]=len(env)
            return (x[0],'hole',env[x])
        return W.node(x[0],x[1],walk(x[2]),walk(x[3]))
    return walk(e)
def anti(a,b):
    env={}
    def walk(x,y):
        if x[0]!=y[0]:raise ValueError('type mismatch')
        if x[1]==y[1] and x[1] in W.OPS and x[2][0]==y[2][0] and x[3][0]==y[3][0]:
            return W.node(x[0],x[1],walk(x[2],y[2]),walk(x[3],y[3]))
        k=(x,y)
        if k not in env:env[k]=len(env)
        return (x[0],'hole',env[k])
    return walk(a,b)
def match(p,e,leaf_only=False):
    env={}
    def walk(x,y):
        if x[0]!=y[0]:return False
        if x[1]=='hole':
            if leaf_only and y[1]!='input':return False
            if x in env:return env[x]==y
            env[x]=y;return True
        return y[1]==x[1] and walk(x[2],y[2]) and walk(x[3],y[3])
    return env if walk(p,e) else None
def expand(p,terms,leaf_only=False):
    hs=sorted(holes(p),key=lambda h:h[2])
    opts=[[e for e in terms if e[0]==h[0] and (not leaf_only or e[1]=='input')] for h in hs]
    for args in product(*opts):
        # Distinct hole IDs do not assert disequality; aliases remain explicit.
        env=dict(zip(hs,args))
        def walk(x):
            if x[1]=='hole':return env[x]
            return W.node(x[0],x[1],walk(x[2]),walk(x[3]))
        yield walk(p)
def fit(rows,mode):
    """Deduplicate structural support, charge search and greedily avoid overlapping
    support roots across admitted macros. Savings = primitive op count minus
    call and dictionary costs; not claimed CPU savings."""
    roots={}
    for row in rows:
        W.need(row['source_matched'] and row['authority'] is False and row['split']=='train','untrusted training')
        e=W.tup(row['expression']);k=W.key(W.pattern(e))
        if k not in roots:roots[k]={'expr':e,'ids':[]}
        roots[k]['ids'].append(row['task'])
    work=Counter();candidates=set()
    items=list(roots.values())
    if mode=='literal':
        for root in items:
            for n in W.nodes(root['expr']):
                work['extract']+=1
                p=literal(n)
                if psize(p)>=2:candidates.add(p)
    elif mode=='anti':
        for x,y in combinations(items,2):
            for a in W.nodes(x['expr']):
                for b in W.nodes(y['expr']):
                    work['pair']+=1
                    if a[0]!=b[0]:continue
                    p=anti(a,b)
                    if psize(p)>=2:candidates.add(p)
    else:raise ValueError('mode')
    scored=[]
    for p in sorted(candidates):
        support=[]
        for k,r in roots.items():
            for n in W.nodes(r['expr']):
                work['match']+=1
                if match(p,n,mode=='literal') is not None:
                    support.append(k);break
        s=psize(p);gain=len(support)*(s-1)-s-1
        if len(support)>=2 and gain>0:scored.append((gain,p,support))
    used=set();library=[]
    for _,p,support in sorted(scored,key=lambda x:(-x[0],x[1])):
        support=[k for k in support if k not in used]
        s=psize(p);gain=len(support)*(s-1)-s-1
        if len(support)<2 or gain<=0:continue
        used.update(support)
        library.append({'body':p,'mode':mode,'support':len(support),'net_op_savings':gain,
                        'dictionary_cost':s+1,'call_cost':1,'guard_policy':'expanded typed nodes unchanged',
                        'provenance':sorted({i for k in support for i in roots[k]['ids']})})
        if len(library)==16:break
    return library,{'distinct_roots':len(roots),'candidate_patterns':len(candidates),'charged_fit':dict(work)}
