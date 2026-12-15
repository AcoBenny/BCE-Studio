"""MCC-001 author-run comparative fixture and exploratory archived-logit analysis."""
import collections, hashlib, itertools, json, math, random, resource, sys, time, tracemalloc, zipfile
from pathlib import Path

SEED=31051
CODES=list(itertools.product(range(4),repeat=4))
FEATURES=lambda c: (*c,(c[0]+c[1])%4,(c[2]+c[3])%4,(c[0]+c[2])%4,(c[1]+c[3])%4)
BOOK=[FEATURES(c) for c in CODES]
METHODS=('direct','hard','naive','grouped','mcc')
SCENARIOS=('clean','noise','duplicate','conflict','missing','unseen')

def cases(ids,scenario,n,seed):
    rng=random.Random(seed); out=[]
    for i in range(n):
        target=rng.choice(ids); truth=BOOK[target]; obs=[]
        for g,v in enumerate(truth):
            if scenario=='missing' and g>=3: continue
            error=0 if scenario=='clean' else (.10 if g<4 else .18)
            if rng.random()<error: v=rng.choice([x for x in range(4) if x!=v])
            if scenario in ('duplicate','conflict') and g==0: v=(truth[g]+1)%4
            obs.append((g,v))
            if scenario=='duplicate' and g==0: obs.extend([(g,v)]*7)
            if scenario=='conflict' and g==0: obs.append((g,truth[g]))
        out.append((target,obs))
    return out

def learn(rows):
    counts=[[1,4] for _ in range(8)] # modest symmetric smoothing
    for y,obs in rows:
        for g,v in obs:
            counts[g][0]+=v==BOOK[y][g]; counts[g][1]+=1
    return [max(.250001,min(.99,k/n)) for k,n in counts]

def weights(probs): return [math.log(3*p/(1-p)) for p in probs]
def choose(scores,margin):
    best=sorted(range(len(scores)),key=lambda i:(-scores[i],i))[:2]
    return best[0] if scores[best[0]]-scores[best[1]]>margin else None

def solve(method,obs,probs,lookup,margin=1.0):
    if method=='direct': return lookup.get(tuple(obs)),1,0,0
    if not obs: return None,0,0,0
    if method=='hard':
        active=list(range(len(BOOK))); work=0; used=0
        for g,v in obs:
            used+=1;work+=len(active);active=[i for i in active if BOOK[i][g]==v]
            if not active: break
        return active[0] if len(active)==1 else None,work,used,len(active)
    w=weights(probs); groups=collections.defaultdict(set)
    for g,v in obs: groups[g].add(v)
    if method!='naive' and any(len(v)>1 for v in groups.values()): return None,0,0,len(BOOK)
    cells=list(obs) if method=='naive' else [(g,next(iter(v))) for g,v in groups.items()]
    cells.sort(key=lambda t:(-w[t[0]],t[0],t[1]))
    active=list(range(len(BOOK))); scores=[0.0]*len(BOOK); work=0; used=0
    remaining=sum(w[g] for g,v in cells)
    for g,v in cells:
        used+=1;remaining-=w[g];work+=len(active)
        for i in active: scores[i]+=w[g]*(BOOK[i][g]==v)
    return choose(scores,margin),work,used,len(active)

# Margin-safe version: scores of pruned candidates upper bounded below final winner-margin.
def mcc(obs,probs,margin=1.0):
    if not obs:return None,0,0,0
    groups=collections.defaultdict(set)
    for g,v in obs: groups[g].add(v)
    if any(len(v)>1 for v in groups.values()):return None,0,0,len(BOOK)
    w=weights(probs);cells=sorted([(g,next(iter(v))) for g,v in groups.items()],key=lambda t:(-w[t[0]],t[0]))
    active=list(range(len(BOOK)));scores=[0.0]*len(BOOK);remaining=sum(w[g] for g,v in cells);work=0;used=0
    for g,v in cells:
        used+=1;remaining-=w[g];work+=len(active)
        for i in active:scores[i]+=w[g]*(BOOK[i][g]==v)
        best=max(scores[i] for i in active)
        active=[i for i in active if scores[i]+remaining+margin>=best-1e-10]
        order=sorted(active,key=lambda i:(-scores[i],i))
        if len(order)==1 or scores[order[0]]-scores[order[1]]>remaining+margin+1e-10:return order[0],work,used,len(active)
    order=sorted(active,key=lambda i:(-scores[i],i));result=order[0] if len(order)==1 or scores[order[0]]-scores[order[1]]>margin else None
    return result,work,used,len(active)

def synthetic():
    ids=list(range(256));random.Random(SEED).shuffle(ids);fitids=ids[:128];testids=ids[128:];fit=cases(fitids,'noise',2048,SEED+1)
    probs=learn(fit);d=collections.defaultdict(set)
    for y,o in fit:d[tuple(o)].add(y)
    lookup={k:next(iter(v)) for k,v in d.items() if len(v)==1}
    # Direct table cannot generalize to unseen entities; report as weak whole-pattern baseline.
    report={}; parity=0
    for j,s in enumerate(SCENARIOS):
        rows=cases(testids if s=='unseen' else fitids,s,512,SEED+10+j)
        results={};predictions={}
        for method in METHODS:
            t=time.perf_counter();tracemalloc.start(); pred=[];work=used=active=0
            for y,o in rows:
                a,b,c,e=mcc(o,probs) if method=='mcc' else solve(method,o,probs,lookup)
                pred.append(a);work+=b;used+=c;active+=e
            _,peak=tracemalloc.get_traced_memory();tracemalloc.stop();elapsed=time.perf_counter()-t
            ok=sum(a==y for a,(y,o) in zip(pred,rows));covered=sum(a is not None for a in pred)
            results[method]=dict(n=len(rows),correct=ok,covered=covered,wrong=covered-ok,work=work,cells=used,active_end_mean=active/len(rows),seconds=elapsed,peak_python_alloc_bytes=peak)
            predictions[method]=pred
        parity+=sum(a==b for a,b in zip(predictions['mcc'],predictions['grouped']))
        report[s]=results
    assert parity==512*len(SCENARIOS)
    return dict(seed=SEED,fit_rows=len(fit),fit_ids=len(fitids),unseen_ids=len(testids),probabilities=probs,lookup_entries=len(lookup),grouped_mcc_parity=parity,scenarios=report)

def label_groups(labels):
    # Fixed independent-of-observations coding; arbitrary spelling/hash groups are not semantic concepts.
    return [{x:(int(x)%4 if x.isdigit() else ord(x[0].lower())%4) for x in labels},
            {x:(int(x)//4%4 if x.isdigit() else len(x)%4) for x in labels},
            {x:(int(x)//16 if x.isdigit() else hashlib.sha256(x.lower().encode()).digest()[0]%4) for x in labels},
            {x:hashlib.sha256(('mcc:'+x.lower()).encode()).digest()[0]%4 for x in labels}]

def archived(path):
    raw=Path(path).read_bytes();assert hashlib.sha256(raw).hexdigest()=='2ea1c201da3369b8fdecb58019e9fb04ec5da8c052c5ee9b69513c2f0f1c0ad0'
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None; rows=json.loads(z.read('fixtures.json'));acq=json.loads(z.read('acquisition.json'));test=json.loads(z.read('heldout.json'))
    out={};start=time.perf_counter()
    for r in rows:
        obs=(test if r['phase']=='test' else acq)[r['id']];rawscores={k.lower():v for k,v in obs['candidate_scores'].items()}; labels=sorted(rawscores);scores=[rawscores[x] for x in labels];m=max(scores);p=[math.exp(s-m) for s in scores];p=[v/sum(p) for v in p];groups=label_groups(labels);factors=[]
        for g in groups:
            bins=[sum(v for x,v in zip(labels,p) if g[x]==b) for b in range(4)];factors.append(bins)
        rank=sorted(labels,key=lambda x:(-rawscores[x],x));approx=sorted(labels,key=lambda x:(-sum(math.log(max(f[g[x]],1e-300)) for f,g in zip(factors,groups)),x))
        oracle=r['oracle'].lower();top=rank[0];micro=approx[0];key=r['task']+'/'+r['phase'];v=out.setdefault(key,collections.Counter());v.update(n=1,direct_correct=top==oracle,micro_correct=micro==oracle,teacher_agree=micro==top,oracle_top3=oracle in rank[:3],oracle_micro_top3=oracle in approx[:3],oracle_in_top_group=sum(g[oracle]==max(range(4),key=lambda j:f[j]) for f,g in zip(factors,groups)),groups=4)
    return dict(rows=len(rows),archive_sha256=hashlib.sha256(raw).hexdigest(),metrics={k:dict(v) for k,v in sorted(out.items())},seconds=time.perf_counter()-start)

if __name__=='__main__':
    report={'synthetic':synthetic(),'archived':archived(sys.argv[1]),'host':sys.version,'peak_process_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    print(json.dumps(report,sort_keys=True,indent=2))
