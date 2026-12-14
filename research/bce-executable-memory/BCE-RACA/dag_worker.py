"""DEV010 bounded typed DAG learner. Observation-only stdin/stdout, no authority."""
import sys,json,time,itertools,hashlib
from fractions import Fraction
from collections import Counter,defaultdict
from functools import lru_cache

DIM={'U':(1,0,0),'R':(1,-1,0),'I':(0,1,0),'P':(1,1,0),'L':(0,0,1),'W':(0,0,1),'H':(0,0,1),'X':(0,0,1),'Y':(0,0,1),'Z':(0,0,1),'AREA':(0,0,2),'VOL':(0,0,3)}
POS={'R','L','W','H'}
OPS=('add','mul','div')
ARMS=('tree','dag','class','active','frequency','subtree','raca')
CAPS={'generation':100000,'candidates':4096,'evaluations':16384,'labels':4,'distinct_ops':4,'unfolded_ops':8,'input_count':4,'wall_seconds':10,'state_bytes':1048576}
def key(x):return json.dumps(x,sort_keys=True,separators=(',',':'))
def digest(x):return hashlib.sha256(key(x).encode()).hexdigest()
def tup(x):return tuple(tup(y) if isinstance(y,list) else y for y in x)
def need(x,msg):
    if not x:raise ValueError(msg)
def node(t,o,a,b):
    if o in ('add','mul') and a>b:a,b=b,a
    return (t,o,a,b)
@lru_cache(maxsize=16384)
def nodes(e):
    return frozenset() if e[1]=='input' else nodes(e[2])|nodes(e[3])|{e}
@lru_cache(maxsize=16384)
def unfolded(e):
    return 0 if e[1]=='input' else 1+unfolded(e[2])+unfolded(e[3])
@lru_cache(maxsize=1024)
def legal_outputs(a,b,o):
    x,y=DIM[a],DIM[b]
    if o=='add':
        if x!=y:return ()
        d=x
    elif o=='mul':d=tuple(i+j for i,j in zip(x,y))
    else:d=tuple(i-j for i,j in zip(x,y))
    return tuple(t for t,v in DIM.items() if v==d)
def validate(e,types):
    need(e[0] in DIM,'type')
    if e[1]=='input':
        need(len(e)==3 and type(e[2]) is int and 0<=e[2]<len(types) and types[e[2]]==e[0],'role')
    else:
        need(len(e)==4 and e[1] in OPS,'op')
        validate(e[2],types);validate(e[3],types)
        need(e[0] in legal_outputs(e[2][0],e[3][0],e[1]) and e==node(*e),'type/canonical')
    need(len(nodes(e))<=4 and unfolded(e)<=8,'DAG cap')
def parse(v,t):
    if v is None:return ('MISSING',None)
    try:
        if not isinstance(v,str) or len(v)>128:return ('SIZE',None)
        x=Fraction(v)
        if str(x)!=v:return ('INVALID',None)
        if max(x.numerator.bit_length(),x.denominator.bit_length())>4096:return ('SIZE',None)
        return ('GUARD',None) if t in POS and x<=0 else ('OK',x)
    except (ValueError,ZeroDivisionError):return ('INVALID',None)
def operate(t,o,a,b):
    if a[0]!='OK' or b[0]!='OK':
        # deterministic status priority, independent of commutative operand order
        return (sorted([v[0] for v in (a,b) if v[0]!='OK'])[0],None)
    x,y=a[1],b[1]
    if o=='div' and not y:return ('ZERO',None)
    v=x+y if o=='add' else x*y if o=='mul' else x/y
    if max(v.numerator.bit_length(),v.denominator.bit_length())>4096 or len(str(v))>128:return ('SIZE',None)
    if t in POS and v<=0:return ('GUARD',None)
    return ('OK',v)
def evaluate(e,x):
    if e[1]=='input':return parse(x[e[2]],e[0])
    return operate(e[0],e[1],evaluate(e[2],x),evaluate(e[3],x))
def rendered(v):return str(v[1]) if v[0]=='OK' else None
def poly(e):
    """Sufficient proof on declared bounded rational input box, NOT global algebra.
    Only add/mul; bound numerator/denominator bit sizes conservatively; positivity
    at every positive intermediate must follow from positive leaves.
    """
    if e[1]=='input':return { (e[2],):1 },e[0] in POS,5,5
    if e[1]=='div':return None
    a,b=poly(e[2]),poly(e[3])
    if a is None or b is None:return None
    p,q=Counter(a[0]),Counter(b[0]);positive=a[1] and b[1]
    if e[0] in POS and not positive:return None
    if e[1]=='add':
        z=p+q;n=max(a[2]+b[3],b[2]+a[3])+1;d=a[3]+b[3]
    else:
        z=Counter()
        for x,i in p.items():
            for y,j in q.items():z[tuple(sorted(x+y))]+=i*j
        n=a[2]+b[2];d=a[3]+b[3]
    if n+d>400:return None
    return dict(z),positive,n,d
def signature(e,domain_ok=True):
    p=poly(e) if domain_ok else None
    return ('poly-box16',e[0],tuple(sorted(p[0].items()))) if p is not None else ('struct',e)
def pattern(e):
    """Typed argument placeholders; keep repeated role identity."""
    roles={}
    def walk(x):
        if x[1]=='input':
            if x not in roles:roles[x]=len(roles)
            return (x[0],'input',roles[x])
        return node(x[0],x[1],walk(x[2]),walk(x[3]))
    return walk(e)
def instantiate(p,types):
    leaves=sorted({x for x in leaf_nodes(p)},key=lambda x:x[2])
    if not leaves:return
    opts=[[i for i,t in enumerate(types) if t==x[0]] for x in leaves]
    for indices in itertools.product(*opts):
        if len(set(indices))!=len(indices):continue
        mapping=dict(zip(leaves,indices))
        def walk(x):
            if x[1]=='input':return (x[0],'input',mapping[x])
            return node(x[0],x[1],walk(x[2]),walk(x[3]))
        yield walk(p)
def leaf_nodes(e):
    if e[1]=='input':return {e}
    return leaf_nodes(e[2])|leaf_nodes(e[3])
class Budget(Exception):pass
def learn(req):
    start=time.perf_counter();cpu=time.process_time()
    need(set(req)=={'types','out','observations','pool','arm','prior','macros'},'request fields')
    types=req['types'];out=req['out'];arm=req['arm'];prior=req['prior']
    need(2<=len(types)<=4 and all(t in DIM for t in types) and out in DIM and arm in ARMS,'contract')
    obs=list(req['observations']);pool=list(req['pool']);need(len(obs)==2 and len(pool)<=6,'label cap')
    need(len(req['macros'])<=16,'macro cap')
    selected=[];rounds=[];cache={};levels=[[(t,'input',i) for i,t in enumerate(types)]]
    count={'generation':0,'evaluations':0,'unique':len(levels[0]),'duplicates':0,'cache_hits':0,'macro_attempts':0,'macro_seeds':0}
    survivors=[];status='NO_HYPOTHESIS';candidate=None;complete=False;size=0;classes={}
    def limit():
        if time.perf_counter()-start>9.5:raise Budget('wall')
    def charge(k):
        count[k]+=1
        if k in ('generation','evaluations') and count[k]>CAPS[k]:raise Budget(k)
        if count['generation']%256==0:limit()
    def val(e,x):
        k=(e,tuple(x))
        if k in cache:count['cache_hits']+=1;return cache[k]
        charge('evaluations')
        if e[1]=='input':r=parse(x[e[2]],e[0])
        else:r=operate(e[0],e[1],val(e[2],x),val(e[3],x))
        cache[k]=r
        return r
    def cost(e):return unfolded(e) if arm=='tree' else len(nodes(e))
    def rank(e):
        return (-sum(prior.get(n[1],0) for n in nodes(e)),e) if arm=='frequency' else (0,e)
    def grow(n):
        found=set();prior_terms=[e for level in levels for e in level]
        # Macro seeds are expansions under the same grammar/caps. No hidden free ops.
        if arm in ('subtree','raca'):
            for raw in req['macros']:
                p=tup(raw['body'])
                for e in instantiate(p,types):
                    charge('generation');count['macro_attempts']+=1
                    validate(e,types)
                    if cost(e)==n:found.add(e);count['macro_seeds']+=1
        for a in prior_terms:
            for b in prior_terms:
                limit()
                # Exact cost of joined DAG (union) or tree; new root cannot occur in its children.
                if (1+unfolded(a)+unfolded(b) if arm=='tree' else 1+len(nodes(a)|nodes(b)))!=n:continue
                if 1+unfolded(a)+unfolded(b)>8:continue
                for o in OPS:
                    if o in ('add','mul') and a>b:continue
                    charge('generation')
                    for t in legal_outputs(a[0],b[0],o):
                        charge('generation');e=node(t,o,a,b)
                        if e in found:count['duplicates']+=1;continue
                        if count['unique']+len(found)>=CAPS['candidates']:raise Budget('candidates')
                        found.add(e)
        if count['unique']+len(found)>CAPS['candidates']:raise Budget('candidates')
        count['unique']+=len(found);levels.append(sorted(found,key=rank))
    def consistent(e):
        return all(rendered(val(e,r['x']))==r['y'] for r in obs)
    def check_conflict():
        seen={}
        for r in obs:
            k=tuple(r['x'])
            if k in seen and seen[k]!=r['y']:return True
            seen[k]=r['y']
        return False
    try:
        if check_conflict():status='CONFLICTING_OBSERVATIONS'
        else:
            for n in range(5):
                size=n
                if n:grow(n)
                candidates=[e for e in levels[n] if e[0]==out]
                survivors=[e for e in candidates if consistent(e)]
                if not survivors:continue
                while len(obs)<4 and pool:
                    active=arm in ('active','frequency','subtree','raca')
                    if active:
                        scores=[]
                        for j,x in enumerate(pool):
                            groups=Counter(val(e,x) for e in survivors)
                            scores.append((len(survivors)**2-sum(k*k for k in groups.values()),-j))
                        score,neg=max(scores)
                        if not score:break
                        j=-neg
                    else:j=0
                    # Controller supplies one label in next request; keep search within
                    # one process through line protocol, no target/holdout in worker.
                    print(key({'query':j}),flush=True)
                    r=json.loads(sys.stdin.readline())
                    need(set(r)=={'x','y'} and r['x']==pool[j],'witness response')
                    pool.pop(j);obs.append(r);selected.append(r)
                    if check_conflict():status='CONFLICTING_OBSERVATIONS';survivors=[];break
                    survivors=[e for e in survivors if consistent(e)]
                    rounds.append({'labels':len(obs),'survivors':len(survivors),'generation':count['generation'],'evaluations':count['evaluations']})
                    if not survivors:break
                if status=='CONFLICTING_OBSERVATIONS':break
                if not survivors:continue
                # Proven polynomial equivalence requires all observed/pool values inside box.
                domain_ok=all(all(parse(v,t)[0]=='OK' and abs(Fraction(v).numerator)<=16 and Fraction(v).denominator<=16 for v,t in zip(x,types)) for x in [r['x'] for r in obs]+pool)
                groups=defaultdict(list)
                for e in survivors:groups[signature(e,domain_ok)].append(e)
                classes={key(k):v for k,v in groups.items()}
                complete=True
                if len(survivors)==1:status='PROVISIONAL_MINIMAL';candidate=survivors[0]
                elif arm in ('class','active','frequency','subtree','raca') and len(groups)==1:
                    status='PROVISIONAL_CLASS';candidate=min(survivors)
                else:status='AMBIGUOUS'
                break
    except Budget as exc:
        status='BUDGET_HOLD_'+str(exc);candidate=None;survivors=[];classes={};complete=False
    limit_hit=status.startswith('BUDGET_HOLD')
    return {'status':status,'candidate':candidate,'survivors':survivors,'classes':classes,'complete_minimal_stratum':complete,'authority':False,'size':size,'counts':count,'labels':len(obs),'observations':obs,'selected':selected,'rounds':rounds,'wall_ms':(time.perf_counter()-start)*1000,'cpu_ms':(time.process_time()-cpu)*1000,'limit_hit':limit_hit}
def main():
    raw=sys.stdin.readline(1048577);need(len(raw.encode())<=1048576,'request bytes')
    result=learn(json.loads(raw))
    out=key(result);need(len(out)<=1048576,'response bytes')
    print(out,flush=True)
if __name__=='__main__':main()
