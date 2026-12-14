"""DEV010R1 observation-only worker; no fixture/source/target imports.
Shared work caps, lossless intermediate observation classes, separate guided proposals."""
import sys,time,json,ctypes,tracemalloc
from collections import Counter,defaultdict
from fractions import Fraction
import dag_worker as W
import dag_r1_library as L

ARMS=('dag','frequency','literal','raca','no_index')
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
class Index:
    """Observation equivalence ONLY. Keep every generated expression, including
    nonminimal intermediate nodes; refine on a new observed x. No pruning."""
    def __init__(self,val,charge):
        self.val=val;self.charge=charge;self.members=set();self.groups={};self.events=[];self.indexed_labels=0
    def add(self,terms,obs):
        for e in terms:
            if e in self.members:continue
            self.charge('index_member')
            k=(e[0],tuple(self.val(e,r['x']) for r in obs))
            self.groups.setdefault(k,set()).add(e);self.members.add(e)
        self.indexed_labels=len(obs)
    def refine(self,obs):
        new={};splits=0
        for group in self.groups.values():
            sub={}
            for e in group:
                self.charge('index_member')
                k=(e[0],tuple(self.val(e,r['x']) for r in obs))
                sub.setdefault(k,set()).add(e)
            splits+=max(0,len(sub)-1)
            for k,v in sub.items():new.setdefault(k,set()).update(v)
        W.need(sum(map(len,new.values()))==len(self.members),'index member loss')
        self.groups=new;self.indexed_labels=len(obs);self.events.append({'labels':len(obs),'splits':splits,'members':len(self.members),'classes':len(new)})
    def receipt(self):
        return {'members':len(self.members),'classes':len(self.groups),'refinements':self.events,
                'indexed_labels':self.indexed_labels,'membership_sha256':W.digest(sorted(sorted(v) for v in self.groups.values()))}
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
    index=Index(val,charge)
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
        if arm!='no_index':index.add(fresh,obs)
    def consistent(e):
        return all(W.rendered(val(e,r['x']))==r['y'] for r in obs)
    def conflict():
        seen={}
        for r in obs:
            k=tuple(r['x'])
            if k in seen and seen[k]!=r['y']:return True
            seen[k]=r['y']
        return False
    def box():
        return all(all(W.parse(v,t)[0]=='OK' and abs(Fraction(v).numerator)<=16 and Fraction(v).denominator<=16 for v,t in zip(x,types))
                   for x in [r['x'] for r in obs]+pool)
    def groups(es):
        domain=box();out=set()
        for e in es:
            charge('semantic_signature');out.add(W.signature(e,domain))
        return out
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
        if arm!='no_index':index.refine(obs)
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
        if len(groups(es))==1:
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
        if arm not in ('literal','raca') or not req['macros']:return []
        # Compose library bodies over leaves and one-op terms, then try one
        # primitive wrapper. Unlike DEV010 this is an actual separate proposal
        # route, not a seed inserted into the same exhaustive enumeration.
        terms=leaves+levels[1];proposals=set()
        for raw in req['macros']:
            p=W.tup(raw['body'])
            W.need(raw['mode']==('literal' if arm=='literal' else 'anti'),'library mode')
            for e in L.expand(p,terms,arm=='literal'):
                charge('macro_expansion')
                if len(W.nodes(e))>4 or W.unfolded(e)>8:continue
                W.validate(e,types)
                proposals.add(e)
                if len(proposals)>512:raise Budget('macro_candidates')
        direct=set(proposals)
        for e in sorted(direct):
            for a in terms:
                for left,right in ((e,a),(a,e)):
                    for o in W.OPS:
                        charge('macro_wrap')
                        if out not in W.legal_outputs(left[0],right[0],o):continue
                        x=W.node(out,o,left,right)
                        if len(W.nodes(x))<=4 and W.unfolded(x)<=8:proposals.add(x)
                        if len(proposals)>512:raise Budget('macro_candidates')
        add_terms(sorted(proposals));C['macro_unique']=len(proposals)
        return sorted(e for e in proposals if e[0]==out)
    try:
        if conflict():status='CONFLICTING_OBSERVATIONS'
        else:
            if arm!='no_index':index.add(leaves,obs)
            # Same minimal strata 0/1 for all arms, then library lane if applicable.
            for n in range(5):
                if n:grow(n)
                es=[e for e in levels[n] if e[0]==out]
                if arm=='frequency':
                    def rank(e):
                        charge('rank');return (-sum(req['prior'].get(x[1],0) for x in W.nodes(e)),e)
                    es.sort(key=rank)
                es=[e for e in es if consistent(e)]
                if finish(es):break
                if n==1 and len(obs)<4:
                    try:
                        m=macro_lane();es=[e for e in m if consistent(e)]
                        if finish(es,True):break
                    except Budget as exc:
                        # Actual cap exhaustion is HOLD, never hidden fallback.
                        raise exc
    except Budget as exc:
        status='BUDGET_HOLD_'+str(exc);candidate=None;survivors=[];complete=False;guided=False
    # A HOLD can interrupt index construction or refinement. Never mark it complete.
    index_receipt=index.receipt() if arm!='no_index' else None
    if index_receipt is not None:
        index_receipt['complete']=not status.startswith('BUDGET_HOLD') and status!='CONFLICTING_OBSERVATIONS' and index.members==universe and index.indexed_labels==len(obs)
        if candidate is not None:W.need(index_receipt['complete'],'incomplete indexed candidate')
    _,heap=tracemalloc.get_traced_memory();tracemalloc.stop()
    return {'status':status,'candidate':candidate,'survivors':survivors,'complete_minimal_stratum':complete,
            'guided':guided,'authority':False,'counts':dict(C),'labels':len(obs),'observations':obs,'selected':selected,
            'rounds':rounds,'first_consistent_work':first,'index':index_receipt,'unique_terms':len(universe),
            'peak_rss_bytes':peak_rss(),'peak_python_bytes':heap,'wall_ms':(time.perf_counter()-start)*1000,
            'cpu_ms':(time.process_time()-cpu)*1000,'work_cap':cap}
def main():
    raw=sys.stdin.readline(1048577);W.need(len(raw.encode())<=1048576,'request cap')
    r=learn(json.loads(raw));out=W.key(r);W.need(len(out.encode())<=1048576,'response cap');print(out,flush=True)
if __name__=='__main__':main()
