"""DEV009 isolated stdlib learner. No repository imports, source rules or target files.
Reads only bounded JSON observation request from stdin. Output is provisional.
"""
import json
import sys
import time
from collections import Counter
from fractions import Fraction

DIM={'U':(1,0,0),'R':(1,-1,0),'I':(0,1,0),'P':(1,1,0),
     'L':(0,0,1),'W':(0,0,1),'H':(0,0,1),'AREA':(0,0,2),'VOL':(0,0,3),
     'X':(0,0,1),'Y':(0,0,1),'Z':(0,0,1)}
POS={'R','L','W','H'}
OPS=('add','mul','div')
ARMS=('mdl','fixed','frequency','frequency_active','raca','no_meta','no_active')
MAX_GEN=100000
MAX_CAND=4096
SHORTLIST=32
EVAL_CAP=4096
def need(ok,msg):
    if not ok:raise ValueError(msg)
def key(x):return json.dumps(x,separators=(',',':'),sort_keys=True)
def expr(t,op,a,b):
    if op in ('add','mul') and key(a)>key(b):a,b=b,a
    return (t,op,a,b)
def size(e):return 0 if e[1]=='input' else 1+size(e[2])+size(e[3])
def shape(e):
    if e[1]=='input':return 'x'
    a,b=shape(e[2]),shape(e[3])
    if e[1] in ('mul','add'):a,b=sorted((a,b))
    return e[1]+'('+a+','+b+')'
def motifs(e):
    if e[1]=='input':return []
    return [shape(e)]+motifs(e[2])+motifs(e[3])
def opfeatures(e):
    if e[1]=='input':return []
    return [e[1]]+opfeatures(e[2])+opfeatures(e[3])
def domain(t,v):
    return v is not None and (t not in POS or v>0) and v.numerator.bit_length()<=4096 and v.denominator.bit_length()<=4096 and len(str(v))<=128
def parse(x,t):
    need(type(x) is str and len(x)<=64,'input value')
    v=Fraction(x);need(str(v)==x and domain(t,v),'input domain')
    return v
def value(e,x):
    if e[1]=='input':return x[e[2]]
    a,b=value(e[2],x),value(e[3],x)
    if a is None or b is None:return None
    if e[1]=='add':v=a+b
    elif e[1]=='mul':v=a*b
    elif b!=0:v=a/b
    else:return None
    return v if domain(e[0],v) else None
def legal(t,op,a,b):
    x,y=DIM[a[0]],DIM[b[0]]
    if op=='add':
        if x!=y:return False
        d=x
    elif op=='mul':d=tuple(i+j for i,j in zip(x,y))
    else:d=tuple(i-j for i,j in zip(x,y))
    return DIM[t]==d
def enumerate_candidates(types,out):
    leaves=[(t,'input',i) for i,t in enumerate(types)]
    levels=[leaves,[],[]];attempts=0
    for n in (1,2):
        found=set()
        for k in range(n):
            for a in levels[k]:
                for b in levels[n-1-k]:
                    for op in OPS:
                        for t in (sorted(DIM) if n==1 else [out]):
                            attempts+=1
                            need(attempts<=MAX_GEN,'generation cap')
                            if legal(t,op,a,b):found.add(expr(t,op,a,b))
        levels[n]=sorted(found,key=key)
        need(sum(map(len,levels))<=MAX_CAND,'candidate cap')
    return [e for level in levels for e in level if e[0]==out],attempts
def rank(e,arm,prior):
    # Same grammar and shortlist for all methods. MDL favors shorter terms.
    # Classical learned-frequency prior uses op counts and root frequencies.
    ops=opfeatures(e)
    freq=sum(prior['ops'].get(o,0) for o in ops)+prior['roots'].get(e[1],0)
    motif=sum(prior['motifs'].get(m,0) for m in motifs(e))
    if arm in ('raca','no_active'):return (size(e),-motif,-freq,key(e))
    if arm in ('frequency','frequency_active'):return (size(e),-freq,key(e))
    if arm in ('fixed','no_meta'):
        return (size(e),tuple(OPS.index(o) for o in ops),key(e))
    return (size(e),key(e))
def learn(req):
    start=time.perf_counter_ns()
    need(set(req)=={'types','out','observations','pool','arm','prior'},'request fields')
    types=req['types'];out=req['out'];arm=req['arm'];prior=req['prior']
    need(type(types) is list and 2<=len(types)<=3 and all(t in DIM for t in types) and out in DIM,'type contract')
    need(arm in ARMS and set(prior)=={'ops','roots','motifs'},'arm/prior')
    for table in prior.values():
        need(type(table) is dict and len(table)<=128 and all(type(k) is str and len(k)<=128 and type(v) is int and 0<=v<=128 for k,v in table.items()),'prior cap')
    obs=req['observations'];pool=req['pool']
    need(type(obs) is list and 2<=len(obs)<=4 and type(pool) is list and len(pool)<=6,'observation cap')
    seen={};samples=[]
    def inputs(x):
        need(type(x) is list and len(x)==len(types),'input shape')
        return tuple(parse(v,t) for v,t in zip(x,types))
    def finish(result):
        result.update(authority=False,wall_ms=(time.perf_counter_ns()-start)/1e6)
        return result
    for row in obs:
        need(set(row)=={'x','y'},'observation fields')
        x=inputs(row['x']);y=row['y'];need(y is None or type(y) is str and len(y)<=128,'label shape')
        if y is not None:
            v=Fraction(y);need(str(v)==y and domain(out,v),'label domain')
        if x in seen and seen[x]!=y:
            return finish({'status':'CONFLICTING_OBSERVATIONS','candidate':None,'survivors':[],
                'generation':0,'universe':0,'evaluated':0,'evaluations':0,'next':None,'scope':'none'})
        seen[x]=y;samples.append((x,y))
    candidates,generation=enumerate_candidates(types,out)
    ordered=sorted(candidates,key=lambda e:rank(e,arm,prior))
    selected=ordered[:SHORTLIST];survivors=[];evaluations=0
    def predict(e,x):
        nonlocal evaluations
        evaluations+=1;need(evaluations<=EVAL_CAP,'evaluation cap')
        v=value(e,x);return None if v is None else str(v)
    for e in selected:
        # Count actual short-circuit evaluation; same order of labels per request.
        if all(predict(e,x)==y for x,y in samples):survivors.append(e)
    minimal=[e for e in survivors if size(e)==min(map(size,survivors))] if survivors else []
    choice=None
    if len(obs)<4 and pool:
        active=arm in ('raca','frequency_active','no_meta')
        if active and len(survivors)>1:
            scores=[]
            for j,row in enumerate(pool):
                x=inputs(row)
                counts=Counter(predict(e,x) for e in survivors)
                scores.append((len(survivors)**2-sum(n*n for n in counts.values()),-j))
            choice=-max(scores)[1]
        else:
            # Passive baseline gets same label allowance; no label peek.
            for row in pool:inputs(row)
            choice=0
    status='PROVISIONAL_MINIMAL' if len(minimal)==1 else 'AMBIGUOUS' if minimal else 'NO_HYPOTHESIS'
    return finish({'status':status,'candidate':minimal[0] if len(minimal)==1 else None,
            'survivors':survivors,'minimal_count':len(minimal),'generation':generation,
            'universe':len(candidates),'evaluated':len(selected),'evaluations':evaluations,'next':choice,
            'scope':'complete_finite_grammar' if len(candidates)==len(selected) else 'bounded_shortlist'})
def main():
    raw=sys.stdin.buffer.read(65537);need(len(raw)<=65536,'request byte cap')
    result=learn(json.loads(raw))
    raw=key(result).encode();need(len(raw)<=65536,'result byte cap')
    sys.stdout.buffer.write(raw+b'\n')
if __name__=='__main__':main()
