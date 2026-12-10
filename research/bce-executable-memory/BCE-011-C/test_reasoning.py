"""Frozen Python differential oracle and held-out exact proof checker. No real ACL or circuit data."""
import collections, hashlib, itertools, json, os, platform, random, sqlite3, statistics, subprocess, sys, tempfile, time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'BCE-009'))
from runtime import Runtime
from core import canon,digest,var,quantity,unfold
from genesis import F,validate_value,TYPES
from workloads import fixtures,Direct
SEED=11003
counts=collections.Counter();samples={}
def ck(name,a,b=True):
    if a!=b: raise AssertionError((name,str(a)[:1800],str(b)[:1800]))
    counts[name]+=1
def fact(*a):return {'kind':'fact','atom':list(a)}
def rule(h,b,g=()):return {'kind':'rule','head':h,'body':b,'guards':list(g)}
def sig(r):return [r['status'],sorted([list(a) for a in r.get('matches',[])])]
def snapshot(c):
    seq=c.db.execute("select seq from sqlite_sequence where name='cell'").fetchone()
    return {'schema':c.schema,'sequence':seq[0] if seq else 0,'cells':[{'slot':n,'id':r,'body':json.loads(v),'active':bool(on)} for n,r,v,on in c.db.execute('select slot,id,body,active from cell order by slot')]}
class Child:
    def __init__(self,exe,p,sc):self.p=subprocess.Popen(([str(exe)] if not isinstance(exe,list) else exe)+[str(p),canon(sc)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',bufsize=1)
    def __enter__(self):return self
    def __exit__(self,*a):
        if self.p.poll() is None:
            self.p.stdin.close()
            try:self.p.wait(timeout=10)
            except subprocess.TimeoutExpired:self.p.kill();self.p.wait()
        if self.p.returncode and not a[0]:raise AssertionError(('child exit',self.p.returncode,self.p.stderr.read()))
        for f in (self.p.stdin,self.p.stdout,self.p.stderr):f.close()
    def req(self,op,**kw):
        self.p.stdin.write(canon(dict(op=op,**kw))+'\n');self.p.stdin.flush();s=self.p.stdout.readline()
        if not s:raise AssertionError(('EOF',self.p.poll(),self.p.stderr.read()))
        return json.loads(s)
    def ok(self,op,**kw):
        r=self.req(op,**kw);assert r['status']=='OK',(op,r);return r['value']
    def query(self,g,**kw):return self.ok('query',goal=g,**kw)
def proof_check(c,r):
    if r['status']!='OK': return not r.get('proof') and not r.get('matches')
    rows={tuple(x['atom']):x for x in r['proof']};done=set();active=set()
    if len(rows)!=len(r['proof']):return False
    def visit(a):
        if a in done:return True
        if a in active or a not in rows:return False
        active.add(a);row=rows[a];rid=row['cell']
        if rid not in c.idx.cells:return False
        b=c.idx.cells[rid][2];ps=[tuple(p) for p in row['parents']]
        if b['kind']=='fact':ok=tuple(b['atom'])==a and not ps
        else:
            def bind(p,v,e):
                if p[0]!=v[0] or len(p)!=len(v):return False
                for x,y in zip(p[1:],v[1:]):
                    if var(x):
                        if e.setdefault(x,y)!=y:return False
                    elif x!=y:return False
                return True
            def guards(e):
                def val(x):return e[x] if var(x) else x
                try:
                    for g in b['guards']:
                        if g[0]=='calc':
                            _,op,t,x,y,z=g;x,y=F(val(x)),F(val(y));v=str(validate_value(t,{'mul':lambda:x*y,'div':lambda:x/y,'add':lambda:x+y}[op]()));quantity(t,v)
                            if e.setdefault(z,v)!=v:return False
                        else:
                            op,x,y=g;x,y=val(x),val(y)
                            if not {'eq':lambda:x==y,'neq':lambda:x!=y,'gt':lambda:x>y,'ge':lambda:x>=y}[op]():return False
                    return True
                except Exception:return False
            def search(i,e,left):
                if i==len(b['body']):return not left and guards(e) and bind(b['head'],a,e)
                for j,v in enumerate(left):
                    z=e.copy()
                    if bind(b['body'][i],v,z) and search(i+1,z,left[:j]+left[j+1:]):return True
                return False
            ok=len(ps)==len(b['body']) and search(0,{},ps) and all(visit(x) for x in ps)
        active.remove(a);done.add(a);return ok
    return all(visit(tuple(a)) for a in r['matches']) and done==set(rows)
def both_add(c,n,b):
    r=c.add(b);ck('id',n.ok('add',body=b)['id'],r);return r
def both_revoke(c,n,r):ck('revocation',n.ok('revoke',id=r)['revoked'],c.revoke(r))
def compare(c,n,g,**kw):
    a=n.query(g,**kw);b=c.query(g,trace=kw.get('trace',True));ck('differential',sig(a),sig(b));ck('proof_valid',proof_check(c,a));return a
S={'edge':['obj','obj'],'reach':['obj','obj'],'extra':['obj','obj'],'mark':['obj','int']}
G=[rule(['reach','?a','?b'],[['edge','?a','?b']]),rule(['reach','?a','?c'],[['reach','?a','?b'],['edge','?b','?c']])]
def graph_tests(exe,root):
    rng=random.Random(SEED)
    for i in range(10):
        c=Runtime(root/f'pyg{i}.db',S);nodes=[f'n{n}' for n in range(8)];edges={(x,y) for x in nodes for y in nodes if rng.random()<.2};adj=collections.defaultdict(set)
        with Child(exe,root/f'ng{i}.db',S) as n:
            for x,y in sorted(edges):both_add(c,n,fact('edge',x,y));adj[x].add(y)
            for r in G:both_add(c,n,r)
            for x in nodes:
                pending=list(adj[x]);seen=set()
                while pending:
                    y=pending.pop()
                    if y not in seen:seen.add(y);pending.extend(adj[y]-seen)
                a=compare(c,n,['reach',x,'?v']);ck('bfs_route',a['solver'],'indexed_bfs');ck('bfs_oracle',{r[2] for r in a['matches']},seen)
                for y in nodes:
                    a=compare(c,n,['reach',x,y]);ck('subsumption',a['solver'],'table_subsumption');ck('bfs_oracle',a['status'],'OK' if y in seen else 'UNKNOWN')
                a=compare(c,n,['reach',x,'?v'],route='horn');ck('horn_route',a['solver'],'horn')
            g=['reach',nodes[0],'?v'];a=n.query(g,budget=1);ref=c.query(g,budget=1);ck('small_budget_cached_parity',a['status'],ref['status']);ck('small_budget_no_answer',a['proof']+a['matches'],[]);ck('forced_uncached_budget_hold',n.query(g,budget=1,route='horn')['status'],'HOLD')
            neg=both_add(c,n,fact('!edge',nodes[0],nodes[1]));a=compare(c,n,['reach',nodes[0],'?v']);ck('signed_fallback',a['solver'],'horn');both_revoke(c,n,neg)
            both_add(c,n,fact('extra',nodes[0],nodes[-1]));r=both_add(c,n,rule(['reach','?x','?y'],[['extra','?x','?y']]));a=compare(c,n,['reach',nodes[0],nodes[-1]]);ck('third_producer_fallback',a['solver'],'horn');both_revoke(c,n,r)
            ck('same_snapshot',n.ok('snapshot'),snapshot(c))
        c.close()
def learning_tests(exe,root):
    sc={'edge':['obj','obj'],'link':['obj','obj'],'great':['obj','obj'],'mark':['obj','int']}
    db=root/'learn.db';c=Runtime(root/'learnpy.db',sc)
    with Child(exe,db,sc) as n:
        a=both_add(c,n,rule(['link','?a','?b'],[['edge','?a','?b']],[['neq','?a','?b']]))
        b=both_add(c,n,rule(['great','?a','?b'],[['link','?a','?b']]))
        both_add(c,n,fact('edge','a','b'));r=n.query(['great','a','b'],learn=True);ck('learn_ok',r['status'],'OK');ck('learn_proof',proof_check(c,r));m=r['learned'];ck('learned_id',m,c.add(unfold(b,c.idx.cells[b][2],a,c.idx.cells[a][2],0),True));ck('native_macro',n.ok('inspect',id=m)['body'],c.idx.cells[m][2]);ck('snapshot_learn',n.ok('snapshot'),snapshot(c))
    with Child(exe,db,sc) as n:
        both_add(c,n,fact('edge','x','y'));a1=compare(c,n,['great','x','y']);ck('restart_learned_active',n.ok('inspect',id=m)['id'],m);both_add(c,n,fact('edge','q','q'));ck('guard_preserved',compare(c,n,['great','q','q'])['status'],'UNKNOWN');both_revoke(c,n,a);ck('macro_inactive',n.req('inspect',id=m)['status'],'HOLD');ck('no_stale',compare(c,n,['great','x','y'])['status'],'UNKNOWN')
        # External commit to native file must fail closed even for a cached result.
        ext=Runtime(db,sc);ext.fact('mark','external',1);ext.close();ck('external_cache_hold',n.query(['great','x','y'])['status'],'HOLD')
    c.close()
def access_mutations(exe,root):
    sc,fs,rs,_,_,_=fixtures('access');c=Runtime(root/'accessmutpy.db',sc)
    with Child(exe,root/'accessmut.db',sc) as n:
        for h,b,g in rs:both_add(c,n,rule(h,b,g))
        for x in [fact('member','alice','team'),fact('level','alice',4),fact('right','team','file')]:both_add(c,n,x)
        ga=['allow','alice','file'];gb=['allow','bob','file'];compare(c,n,ga);compare(c,n,gb)
        a=both_add(c,n,fact('member','bob','team'));ck('disjoint_hit',compare(c,n,ga)['cache_hit']);ck('unknown_invalidated',compare(c,n,gb)['cache_hit'],False)
        both_add(c,n,fact('level','bob',5));ck('unknown_repaired',compare(c,n,gb)['status'],'OK');both_revoke(c,n,a);ck('revoke_repair',compare(c,n,gb)['status'],'UNKNOWN')
        neg=both_add(c,n,fact('!member','alice','team'));ck('remote_conflict',compare(c,n,gb)['status'],'CONFLICT');both_revoke(c,n,neg)
        rng=random.Random(SEED);active=[];users=['alice','bob']+[f'u{i}' for i in range(6)]
        for u in users[2:]:both_add(c,n,fact('level',u,4))
        for i in range(24):
            if active and rng.random()<.4:both_revoke(c,n,active.pop(rng.randrange(len(active))))
            else:
                u=rng.choice(users);role=f'r{i}';active.append(both_add(c,n,fact('member',u,role)));both_add(c,n,fact('right',role,'file'))
            for u in users:compare(c,n,['allow',u,'file'])
        samples['cache_metrics']=n.ok('metrics');ck('granular_retained_nonzero',samples['cache_metrics']['granular_retained']>0)
    c.close()
def heldout_tests(exe,root):
    sc={'edge':['obj','obj'],'extra':['obj','obj'],'reach':['obj','obj']}
    c=Runtime(root/'heldoutpy.db',sc)
    with Child(exe,root/'heldout.db',sc) as n:
        a=both_add(c,n,rule(['reach','?x','?y'],[['edge','?x','?y']]))
        b=both_add(c,n,rule(['reach','?x','?y'],[['extra','?x','?y']]))
        f1=both_add(c,n,fact('edge','a','b'));f2=both_add(c,n,fact('extra','a','b'))
        g=['reach','a','b'];ck('alternate_initial',compare(c,n,g)['status'],'OK');both_revoke(c,n,f1);ck('alternate_survives',compare(c,n,g)['status'],'OK');both_revoke(c,n,b);ck('no_alternate',compare(c,n,g)['status'],'UNKNOWN')
        neg=both_add(c,n,fact('!reach','a','b'));ck('explicit_refutation',compare(c,n,g)['status'],'REFUTED');both_revoke(c,n,neg);ck('refutation_invalidated',compare(c,n,g)['status'],'UNKNOWN')
        ck('fresh_unknown_low_budget',n.query(['reach','z','never'],budget=1,route='horn')['status'],'HOLD')
    c.close()
    sc,_,rs,_,_,_=fixtures('circuits');c=Runtime(root/'heldout_qpy.db',sc)
    with Child(exe,root/'heldout_q.db',sc) as n:
        for h,b,g in rs:both_add(c,n,rule(h,b,g))
        for a in [('voltage','a','24'),('resistance','a','6'),('voltage','z','1'),('resistance','z','2')]:both_add(c,n,fact(*a))
        g=['power','a','?v'];ck('quantity_clean',compare(c,n,g)['matches'],[['power','a','96']]);rr=both_add(c,n,fact('voltage','z','2'));ck('quantity_conflict',compare(c,n,g)['status'],'CONFLICT');both_revoke(c,n,rr);ck('quantity_conflict_resolved',compare(c,n,g)['matches'],[['power','a','96']])
    c.close()

def peak(pid):
    """Observed process peak working set / high-water RSS, not aggregate memory."""
    if sys.platform.startswith('linux'):
        try:return int(next(l for l in Path(f'/proc/{pid}/status').read_text().splitlines() if l.startswith('VmHWM:')).split()[1])*1024
        except (OSError,StopIteration):return None
    if os.name=='nt':
        import ctypes as c
        from ctypes import wintypes as w
        class Counters(c.Structure):_fields_=[('cb',w.DWORD),('PageFaultCount',w.DWORD)]+[(s,c.c_size_t) for s in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
        k=c.WinDLL('kernel32',use_last_error=True);ps=c.WinDLL('psapi',use_last_error=True);k.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD];k.OpenProcess.restype=w.HANDLE;k.CloseHandle.argtypes=[w.HANDLE];ps.GetProcessMemoryInfo.argtypes=[w.HANDLE,c.POINTER(Counters),w.DWORD];ps.GetProcessMemoryInfo.restype=w.BOOL;h=k.OpenProcess(0x1000|0x10,False,pid)
        if not h:return None
        try:
            x=Counters();x.cb=c.sizeof(x);return int(x.PeakWorkingSetSize) if ps.GetProcessMemoryInfo(h,c.byref(x),x.cb) else None
        finally:k.CloseHandle(h)
    return None
def benchmark(exe,root):
    out={}
    for dom in ('software','access','circuits'):
        sc,fs,rs,goals,add,drop=fixtures(dom);p=root/(dom+'py.db');r=root/(dom+'native.db');t=time.perf_counter();c=Runtime(p,sc);direct=Direct(dom,fs)
        for a in fs:c.fact(*a)
        for h,b,g in rs:c.rule(h,b,g)
        py_ingest=(time.perf_counter()-t)*1000;snap=snapshot(c);c.close();t=time.perf_counter()
        with Child(exe,r,sc) as n:
            n.ok('import',snapshot=snap);rust_ingest=(time.perf_counter()-t)*1000;t=time.perf_counter();c=Runtime(p,sc);py_open=(time.perf_counter()-t)*1000
            def phase():
                tm={};rslt={}
                for name in ('python','rust','direct'):
                    ms=[];answers=[]
                    for _ in range(3):
                        t=time.perf_counter()
                        if name=='python':a=[sig(c.query(g,budget=1_000_000,trace=False)) for g in goals]
                        elif name=='rust':a=[sig(n.query(g,budget=1_000_000,trace=False)) for g in goals]
                        else:a=[direct.query(g) for g in goals]
                        ms.append((time.perf_counter()-t)*1000);answers.append(a)
                    tm[name]=ms;rslt[name]=answers
                for a,b,d in zip(rslt['python'],rslt['rust'],rslt['direct']):ck('benchmark_exact',a,b);ck('benchmark_direct',a,d)
                return {'ms':tm,'median_ms':{k:statistics.median(v) for k,v in tm.items()},'answer_sha256':hashlib.sha256(canon(rslt['python'][0]).encode()).hexdigest()}
            # Cold batch per arm: each cache initially empty; warm repeated batch. Rust times include JSON IPC, Python in-process.
            for g in goals:compare(c,n,g,trace=False)
            n.ok('cache',enabled=False);n.ok('cache',enabled=True)
            # Clear Python cache through its actual eviction path, not immutable source edits.
            for k in list(c.cache):c._drop(k)
            before=phase();t=time.perf_counter();rid=c.fact(*add);c.revoke(digest(fact(*drop)));py_mut=(time.perf_counter()-t)*1000;t=time.perf_counter();ck('bench_add',n.ok('add',body=fact(*add))['id'],rid);n.ok('revoke',id=digest(fact(*drop)));rust_mut=(time.perf_counter()-t)*1000;direct.add(add);direct.revoke(drop);after=phase()
            out[dom]={'facts':len(fs),'goals':len(goals),'before':before,'after':after,'python_ingest_ms':py_ingest,'rust_import_ms':rust_ingest,'python_reopen_ms':py_open,'python_mutation_ms':py_mut,'rust_mutation_ipc_ms':rust_mut,'rust_peak_process_bytes':peak(n.p.pid),'python_driver_peak_process_bytes':peak(os.getpid()),'note':'Python driver peak is cumulative across tests and includes harness. Rust peak is child process. Not matched isolated memory.'};c.close()
    return out
def python_worker(path,schema):
    c=Runtime(Path(path),json.loads(schema))
    try:
        for line in sys.stdin:
            v=json.loads(line);op=v['op']
            if op=='snapshot':r=snapshot(c)
            elif op=='bench':
                times=[];answers=[]
                for _ in range(3):
                    t=time.perf_counter();a=[sig(c.query(g,budget=1_000_000,trace=False)) for g in v['goals']];times.append((time.perf_counter()-t)*1000);answers.append(a)
                r={'ms':times,'results':answers}
            elif op=='query':r=c.query(v['goal'],budget=v.get('budget',1_000_000),trace=v.get('trace',False))
            else:raise ValueError(op)
            print(canon({'status':'OK','value':r}),flush=True)
    finally:c.close()

def matched_process(exe,root):
    """Fresh separate native and Python workers, same populated DB bytes, queries, no trace.
    Peak RSS / working set includes process startup + engine, not parent or total machine.
    No equal OS cap claim; identical input and work ceilings, proof-producing queries.
    """
    out={};worker=[sys.executable,'-B',str(Path(__file__).resolve()),'--python-worker']
    for dom in ('software','access','circuits'):
        sc,fs,rs,goals,_,_=fixtures(dom);p=root/(dom+'matched.db');c=Runtime(p,sc)
        for a in fs:c.fact(*a)
        for h,b,g in rs:c.rule(h,b,g)
        snap=snapshot(c);c.close();before=hashlib.sha256(p.read_bytes()).hexdigest();arms={};answers={}
        for name,bin in [('python',worker),('rust',exe)]:
            t=time.perf_counter()
            with Child(bin,p,sc) as n:
                ck('matched_same_snapshot',n.ok('snapshot'),snap);startup=(time.perf_counter()-t)*1000
                t=time.perf_counter();r=n.ok('bench',goals=goals);elapsed=(time.perf_counter()-t)*1000;answers[name]=r['results'];mem=peak(n.p.pid)
                arms[name]={'batch_ms':r['ms'],'cold_ms':r['ms'][0],'warm_median_ms':statistics.median(r['ms'][1:]),'open_snapshot_ipc_ms':startup,'total_bench_request_ms':elapsed,'peak_process_bytes':mem,'memory_kind':'VmHWM bytes' if os.name!='nt' else 'PeakWorkingSetSize bytes'}
                ck('matched_peak_observed',isinstance(mem,int) and mem>0)
            ck('matched_db_unchanged',hashlib.sha256(p.read_bytes()).hexdigest(),before)
        ck('matched_all_answers',answers['python'],answers['rust']);ck('matched_direct',answers['rust'][0],[Direct(dom,fs).query(g) for g in goals]);out[dom]=arms
    return out

def oracle():
    # Exercise exact guard proof checker against known Python output, with seed and frozen fixture.
    with tempfile.TemporaryDirectory() as td:
        sc,fs,rs,goals,_,_=fixtures('circuits');c=Runtime(Path(td)/'p.db',sc)
        for a in fs:c.fact(*a)
        for h,b,g in rs:c.rule(h,b,g)
        for g in goals:
            a=c.query(g,trace=False);ck('oracle_guard_proofs',proof_check(c,a));ck('oracle_direct',sig(a),Direct('circuits',fs).query(g))
        c.close()
    print('BCE_ORACLE',json.dumps({'seed':SEED,'checks':dict(counts),'total':sum(counts.values())}),flush=True)
def main(exe):
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);graph_tests(exe,root);learning_tests(exe,root);access_mutations(exe,root);heldout_tests(exe,root);bench=benchmark(exe,root);matched=matched_process(exe,root)
    print('BCE_REASONING_RESULTS',json.dumps({'seed':SEED,'checks':dict(counts),'total':sum(counts.values()),'samples':samples,'benchmarks':bench,'matched_process_benchmarks':matched,'host':platform.platform(),'python':sys.version},sort_keys=True),flush=True)
if __name__=='__main__':
    if len(sys.argv)==1:oracle()
    elif sys.argv[1]=='--python-worker':python_worker(*sys.argv[2:])
    else:main(Path(sys.argv[1]).resolve())
