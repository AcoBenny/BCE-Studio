import collections, hashlib, itertools, json, math, random, resource, sys, time, tracemalloc

SEED=31052
CODES=list(itertools.product(range(4),repeat=4))
BOOK=[(*c,(c[0]+c[1])%4,(c[2]+c[3])%4,(c[0]+c[2])%4,(c[1]+c[3])%4) for c in CODES]
# Hierarchical and cross-links, with cycles; each edge is scheduling only.
GRAPH=((1,2,4,6),(0,3,4,7),(0,3,5,6),(1,2,5,7),(0,1,6),(2,3,7),(0,2,4,7),(1,3,5,6))
COST=(1,1,2,2,3,3,4,4)
MARGIN=2
METHODS=('exhaustive','factor','hard','spread','flat_adaptive','mcc_graph')
SCENARIOS=('clean','noise','duplicate','conflict','missing','unseen_combo','unseen_alias')

def token(g,v,a):return f'k{g}x{v*7+3}z{a}'
def fit():
    rng=random.Random(SEED); ids=list(range(256));rng.shuffle(ids);fitids=ids[:128];testids=ids[128:]
    # Synthetic teacher recognition labels, no answer label needed for lexicon.
    observations=[(g,token(g,v,a),v) for g in range(8) for v in range(4) for a in range(2)]
    rng.shuffle(observations);lex={}
    for g,t,v in observations:lex.setdefault((g,t),set()).add(v)
    lex={k:next(iter(v)) for k,v in lex.items() if len(v)==1}
    hits=[1]*8;total=[4]*8
    for _ in range(2048):
        y=rng.choice(fitids)
        for g,v in enumerate(BOOK[y]):
            good=rng.random()>=(.025 if g<4 else .18)
            hits[g]+=good;total[g]+=1
    p=[h/n for h,n in zip(hits,total)]
    # Integer log-likelihood approximation, signed evidence. Scale is fixed before test.
    w=[max(1,round(math.log(3*x/(1-x))*2)) for x in p]
    return lex,w,fitids,testids,p

def make(ids,scenario,n,seed):
    rng=random.Random(seed);rows=[]
    for _ in range(n):
        y=rng.choice(ids);words=[]
        for g,v in enumerate(BOOK[y]):
            if scenario=='missing' and g>=3:continue
            if scenario!='clean' and rng.random()<(.025 if g<4 else .18):v=rng.choice([z for z in range(4) if z!=v])
            if scenario=='duplicate' and g==0:v=(BOOK[y][g]+1)%4
            a=2 if scenario=='unseen_alias' and g<4 else rng.randrange(2)
            t=token(g,v,a);words.append((g,t))
            if scenario=='duplicate' and g==0:words.extend([(g,t)]*8)
            if scenario=='conflict' and g==0:words.append((g,token(g,(v+1)%4,a)))
        rng.shuffle(words);rows.append((y,tuple(words)))
    return rows

def observe(words,g,lex):
    values={lex[(g,t)] for k,t in words if k==g and (g,t) in lex}
    return next(iter(values)) if len(values)==1 else None,len(values)>1

def winner(scores,active):
    order=sorted(active,key=lambda i:(-scores[i],i))
    if not order:return None,0
    return order[0],(scores[order[0]]-scores[order[1]] if len(order)>1 else float('inf'))

def solve(method,words,lex,w,budget=8,graph=GRAPH):
    active=list(range(256));scores=[0]*256;seen=set();frontier={0};work=cost=conflicts=0;events=[];scans=0
    while len(seen)<min(8,budget):
        pending=set(range(8))-seen
        if method in ('mcc_graph','spread'):
            pool=frontier & pending
            if not pool:pool=pending # explicit recovery for disconnected graphs
        else:pool=pending
        if method in ('mcc_graph','flat_adaptive'):
            # Feedback: rank groups by remaining candidate diversity per cost.
            def rank(g):
                counts=[0]*4
                for i in active:counts[BOOK[i][g]]+=1
                return (w[g]*(len(active)**2-sum(x*x for x in counts))/COST[g],-g)
            scans+=len(pool)*len(active)
            g=max(pool,key=rank)
        else:g=min(pool)
        seen.add(g);cost+=COST[g];v,conflict=observe(words,g,lex);conflicts+=conflict
        if v is not None:
            frontier.update(graph[g]);work+=len(active)
            if method=='hard':active=[i for i in active if BOOK[i][g]==v]
            else:
                for i in active:scores[i]+=w[g] if BOOK[i][g]==v else -w[g]
        events.append((g,v,len(active)))
        if method=='hard':
            if not active:break
            continue
        if method in ('mcc_graph','flat_adaptive'):
            # Each remaining signed factor can change a pairwise gap by <=2*w.
            bound=2*sum(w[h] for h in range(8) if h not in seen)
            leader=max(scores[i] for i in active)
            active=[i for i in active if scores[i]+bound+MARGIN>=leader]
            best,gap=winner(scores,active)
            if gap>bound+MARGIN:return best,len(seen),cost,work,scans,conflicts,'CERTIFIED',events
        if method=='spread' and len(seen)>=2:
            best,gap=winner(scores,active)
            if gap>MARGIN:return best,len(seen),cost,work,scans,conflicts,'HEURISTIC',events
    if len(seen)<8 and method!='hard':return None,len(seen),cost,work,scans,conflicts,'HOLD',events
    if method=='hard':a=active[0] if len(active)==1 else None
    elif method=='factor':
        # Star factor graph, exact max-product using integer powers of two.
        mass={i:1 << (scores[i]+sum(w)) for i in active};order=sorted(active,key=lambda i:(-mass[i],i));a=order[0] if mass[order[0]]>mass[order[1]]*(1<<MARGIN) else None
    else:
        best,gap=winner(scores,active);a=best if gap>MARGIN else None
    return a,len(seen),cost,work,scans,conflicts,'COMPLETE' if a is not None else 'UNKNOWN',events

def run():
    lex,w,fitids,testids,p=fit();report={};parity=0;rows_by={s:make(testids if s in ('unseen_combo','unseen_alias') else fitids,s,256,SEED+10+j) for j,s in enumerate(SCENARIOS)}
    for s,rows in rows_by.items():
        report[s]={};pred={}
        for m in METHODS:
            t=time.perf_counter();tracemalloc.start();results=[solve(m,words,lex,w) for y,words in rows];_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();elapsed=time.perf_counter()-t
            pred[m]=[r[0] for r in results];correct=sum(r[0]==y for r,(y,_) in zip(results,rows));covered=sum(r[0] is not None for r in results)
            report[s][m]=dict(n=len(rows),correct=correct,covered=covered,wrong=covered-correct,activations=sum(r[1] for r in results),acquisition_cost=sum(r[2] for r in results),candidate_evaluations=sum(r[3] for r in results),scheduler_scans=sum(r[4] for r in results),conflicts_seen=sum(r[5] for r in results),certified_early=sum(r[6]=='CERTIFIED' and r[1]<8 for r in results),seconds=elapsed,peak_python_alloc_bytes=peak)
        assert pred['exhaustive']==pred['factor']==pred['flat_adaptive']==pred['mcc_graph'];parity+=len(rows)
    return dict(seed=SEED,weights=w,reliability=p,lexicon_entries=len(lex),fit_combinations=len(fitids),unseen_combinations=len(testids),parity=parity,scenarios=report,peak_process_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,python=sys.version,fixture_sha256=hashlib.sha256(json.dumps(rows_by,sort_keys=True,separators=(',',':')).encode()).hexdigest())

def redteam():
    lex,w,fitids,testids,p=fit();rng=random.Random(SEED+99);c=collections.Counter();disconnected=tuple(() for _ in range(8))
    for y,words in make(testids,'noise',128,SEED+99):
        ref=solve('exhaustive',words,lex,w)[0];r=solve('mcc_graph',words,lex,w);assert r[0]==ref;c['score_parity']+=1
        perm=list(words);rng.shuffle(perm);assert solve('mcc_graph',perm,lex,w)[0]==ref;c['order_invariance']+=1
        assert solve('mcc_graph',words+words,lex,w)[0]==ref;c['duplicate_invariance']+=1
        assert solve('mcc_graph',words,lex,w,graph=disconnected)[0]==ref;c['disconnected_recovery']+=1
        for budget in (0,1,2,4):
            a=solve('mcc_graph',words,lex,w,budget);assert a[1]<=budget and (a[0] is None or a[0]==ref);c['budget_and_safe_stop']+=1
        assert len({g for g,v,n in r[-1]})==r[1];c['cycle_no_repeat']+=1
    assert solve('mcc_graph',(),lex,w)[0] is None;c['empty_refusal']+=1
    assert observe(((0,token(0,0,0)),(0,token(0,1,0))),0,lex)==(None,True);c['conflict_neutral']+=1
    # Coherent false evidence cannot be rejected from internal consistency alone.
    assert solve('mcc_graph',tuple((g,token(g,v,0)) for g,v in enumerate(BOOK[1])),lex,w)[0]==1;c['false_coherent_limit']+=1
    return dict(checks=dict(c),total=sum(c.values()),independent=False)

if __name__=='__main__':print(json.dumps(redteam() if '--redteam' in sys.argv else run(),sort_keys=True,indent=2))
