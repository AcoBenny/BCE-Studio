"""DEV010R2 observation-only worker; no fixture/source/target imports."""
import sys,time,json,ctypes,tracemalloc
from collections import Counter,defaultdict
from fractions import Fraction
import dag_worker as W
import dag_r1_library as L
import dag_r2_search as G
import dag_r2_rational as P

ARMS=('no_index','goal_plain','goal_lazy','literal_auto','raca_auto','literal_supervised','raca_supervised')
WORK_CAPS=(4096,16384,100000)
def peak_rss():
    try:
        if sys.platform=='win32':
            from ctypes import wintypes
            class PMC(ctypes.Structure):
                _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
            k=ctypes.WinDLL('kernel32');p=ctypes.WinDLL('psapi');k.GetCurrentProcess.restype=wintypes.HANDLE
            p.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(PMC),wintypes.DWORD]
            m=PMC();m.cb=ctypes.sizeof(m)
            if p.GetProcessMemoryInfo(k.GetCurrentProcess(),ctypes.byref(m),m.cb):return int(m.PeakWorkingSetSize)
            return None
        import resource
        n=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return int(n if sys.platform=='darwin' else n*1024)
    except (OSError,AttributeError,ImportError):return None
class Budget(Exception):pass
def learn(req):
    start=time.perf_counter();cpu=time.process_time();tracemalloc.start()
    W.need(set(req)=={'types','out','observations','pool','arm','prior','macros','work_cap'},'request fields')
    types=req['types'];out=req['out'];arm=req['arm'];cap=req['work_cap']
    W.need(2<=len(types)<=4 and all(t in W.DIM for t in types) and out in W.DIM and arm in ARMS and cap in WORK_CAPS,'contract')
    obs=list(req['observations']);pool=list(req['pool']);W.need(len(obs)==2 and len(pool)<=6 and len(req['macros'])<=16,'caps')
    C=Counter();cache={};leaves=[(t,'input',i) for i,t in enumerate(types)]
    levels=[leaves];universe=set(leaves);selected=[];candidate=None;survivors=[];status='NO_HYPOTHESIS';complete=False;guided=False;first=None;rounds=[]
    def charge(kind):
        if C['work']>=cap or time.perf_counter()-start>9.2:raise Budget('work_or_wall')
        if kind=='generation' and C[kind]>=W.CAPS['generation']:raise Budget('generation')
        if kind=='evaluation' and C[kind]>=W.CAPS['evaluations']:raise Budget('evaluations')
        C[kind]+=1;C['work']+=1
    def val(e,x):
        k=(e,tuple(x));charge('lookup')
        if k in cache:C['cache_hits']+=1;return cache[k]
        charge('evaluation')
        r=W.parse(x[e[2]],e[0]) if e[1]=='input' else W.operate(e[0],e[1],val(e[2],x),val(e[3],x))
        cache[k]=r;return r
    goal=None;macro_lineage=defaultdict(set)
    lazy=arm not in ('no_index','goal_plain')
    def add_terms(terms):
        # Macro expansion can introduce internal nodes not present in the
        # primitive frontier. Index the entire transitive expression DAG.
        closure=set()
        for e in terms:
            charge('closure');closure.add(e);closure.update(W.nodes(e))
        fresh=[]
        for e in sorted(closure):
            if e in universe:continue
            if len(universe)>=W.CAPS['candidates']:raise Budget('candidates')
            W.validate(e,types);universe.add(e);fresh.append(e)
        # Structural universe retains all materialized terms, independent of lazy vector buckets.
    def consistent(e):
        return all(W.rendered(val(e,r['x']))==r['y'] for r in obs)
    def conflict():
        seen={}
        for r in obs:
            k=tuple(r['x'])
            if k in seen and seen[k]!=r['y']:return True
            seen[k]=r['y']
        return False
    def same_class(es):
        domain=P.box([r['x'] for r in obs]+pool,types)
        rep=es[0]
        return all(P.equivalent(rep,e,types,domain,charge) for e in es[1:])
    def query(es,force=False):
        if len(obs)>=4 or not pool:return es,False
        scores=[]
        for j,x in enumerate(pool):
            counts=Counter(val(e,x) for e in es)
            scores.append((len(es)**2-sum(n*n for n in counts.values()),-j))
        score,neg=max(scores)
        if not score and not force:return es,False
        j=-neg;print(W.key({'query':j}),flush=True)
        row=json.loads(sys.stdin.readline())
        W.need(set(row)=={'x','y'} and row['x']==pool[j],'witness response')
        pool.pop(j);obs.append(row);selected.append(row)
        es=[e for e in es if consistent(e)]
        rounds.append({'labels':len(obs),'survivors':len(es),'work':C['work']})
        return es,True
    def finish(es,is_guided=False):
        nonlocal candidate,survivors,status,complete,guided,first
        if not es:return False
        if first is None:first=C['work']
        if is_guided:
            # One additional authorized witness even for a single macro proposal.
            es,asked=query(es,True)
            if not asked or not es:return False
        while len(obs)<4:
            es,asked=query(es)
            if not asked or not es:break
        if not es:return False
        survivors=es
        if same_class(es):
            candidate=min(es);guided=is_guided;complete=not is_guided
            status='PROVISIONAL_GUIDED' if is_guided else 'PROVISIONAL_MINIMAL' if len(es)==1 else 'PROVISIONAL_CLASS'
            return True
        if not is_guided:status='AMBIGUOUS';complete=True;return True
        return False
    def grow(n):
        prior=[e for level in levels for e in level];found=set()
        for a in prior:
            for b in prior:
                charge('pair')
                if 1+len(W.nodes(a)|W.nodes(b))!=n or 1+W.unfolded(a)+W.unfolded(b)>8:continue
                for o in W.OPS:
                    if o in ('add','mul') and a>b:continue
                    charge('generation')
                    for t in W.legal_outputs(a[0],b[0],o):
                        charge('generation');e=W.node(t,o,a,b)
                        if e in found:C['duplicate']+=1;continue
                        if len(found)>=W.CAPS['candidates']:raise Budget('candidates')
                        found.add(e)
        add_terms(sorted(found));levels.append(sorted(found))
    def macro_lane():
        if not arm.startswith(('literal_','raca_')) or not req['macros']:return []
        # Compose library bodies over leaves and one-op terms, then try one
        # primitive wrapper. Unlike DEV010 this is an actual separate proposal
        # route, not a seed inserted into the same exhaustive enumeration.
        terms=leaves+[e for t in sorted(goal.reachable[1]) for e in goal.terms(t,1)];proposals=set()
        for raw in req['macros']:
            p=W.tup(raw['body'])
            W.need(raw['mode']==('literal' if arm.startswith('literal_') else 'anti'),'library mode')
            for e in L.expand(p,terms,arm.startswith('literal_')):
                charge('macro_expansion')
                if len(W.nodes(e))>4 or W.unfolded(e)>8:continue
                W.validate(e,types)
                proposals.add(e);macro_lineage[e].add(W.digest(raw))
                if len(proposals)>512:raise Budget('macro_candidates')
        direct=set(proposals)
        for e in sorted(direct):
            for a in terms:
                for left,right in ((e,a),(a,e)):
                    for o in W.OPS:
                        charge('macro_wrap')
                        if out not in W.legal_outputs(left[0],right[0],o):continue
                        x=W.node(out,o,left,right)
                        if len(W.nodes(x))<=4 and W.unfolded(x)<=8:
                            proposals.add(x);macro_lineage[x].update(macro_lineage[e])
                        if len(proposals)>512:raise Budget('macro_candidates')
        add_terms(sorted(proposals));C['macro_unique']=len(proposals)
        return sorted(e for e in proposals if e[0]==out)
    try:
        if conflict():status='CONFLICTING_OBSERVATIONS'
        else:
            if arm!='no_index':goal=G.Goal(types,charge,add_terms,val)
            for n in range(5):
                if goal is None:
                    if n:grow(n)
                    es=[e for e in levels[n] if e[0]==out]
                else:es=list(goal.root(out,n,obs,lazy))
                es=[e for e in es if consistent(e)]
                if finish(es):break
                if n==1 and len(obs)<4 and goal is not None:
                    m=macro_lane();es=[e for e in m if consistent(e)]
                    if finish(es,True):break
    except (Budget,OverflowError) as exc:
        status='BUDGET_HOLD_'+str(exc);candidate=None;survivors=[];complete=False;guided=False
    index_receipt=goal.receipt(obs) if goal is not None else None
    used=sorted(macro_lineage[candidate]) if guided and candidate is not None else []
    if guided:W.need(bool(used),'macro guided without lineage')
    _,heap=tracemalloc.get_traced_memory();tracemalloc.stop()
    return {'status':status,'candidate':candidate,'survivors':survivors,'complete_minimal_stratum':complete,
            'guided':guided,'macro_used':used,'authority':False,'counts':dict(C),'labels':len(obs),'observations':obs,'selected':selected,
            'rounds':rounds,'first_consistent_work':first,'index':index_receipt,'unique_terms':len(universe),
            'peak_rss_bytes':peak_rss(),'peak_python_bytes':heap,'wall_ms':(time.perf_counter()-start)*1000,
            'cpu_ms':(time.process_time()-cpu)*1000,'work_cap':cap}
def main():
    raw=sys.stdin.readline(1048577);W.need(len(raw.encode())<=1048576,'request cap')
    r=learn(json.loads(raw));out=W.key(r);W.need(len(out.encode())<=1048576,'response cap');print(out,flush=True)
if __name__=='__main__':main()
