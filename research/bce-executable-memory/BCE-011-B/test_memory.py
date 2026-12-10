"""Differential and negative tests of native memory; uses the immutable BCE-009 Core."""
import argparse, hashlib, json, os, platform, random, sqlite3, statistics, subprocess, sys, tempfile, time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'BCE-009'))
from core import Core, Hold, tags, unfold, canon, digest
SC={'edge':['obj','obj'],'reach':['obj','obj'],'link':['obj','obj'],'great':['obj','obj'],'mark':['obj','int'],'voltage':['obj','U'],'current':['obj','I'],'power':['obj','P']}
SEED=11002
checks={}
def ck(name,a,b=True):
    if a!=b:raise AssertionError((name,str(a)[:1000],str(b)[:1000]))
    checks[name]=checks.get(name,0)+1

def fact(*a):return {'kind':'fact','atom':list(a)}
def rule(h,body,guards=[]):return {'kind':'rule','head':h,'body':body,'guards':guards}
def snap(c):
    seq=c.db.execute("select seq from sqlite_sequence where name='cell'").fetchone()
    return {'schema':SC,'sequence':seq[0] if seq else 0,'cells':[{'slot':n,'id':r,'body':json.loads(v),'active':bool(on)} for n,r,v,on in c.db.execute('select slot,id,body,active from cell order by slot')]}
class Child:
    def __init__(self,exe,path,faults=False):
        self.exe,self.path=exe,path
        self.p=subprocess.Popen([str(exe),str(path),canon(SC)]+(['--fixture-faults'] if faults else []),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',bufsize=1)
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
        if not s:raise AssertionError(('unexpected EOF',self.p.poll(),self.p.stderr.read()))
        return json.loads(s)
    def ok(self,op,**kw):
        r=self.req(op,**kw);assert r['status']=='OK',(op,r);return r['value']
    def hold(self,op,**kw):ck('negative_hold',self.req(op,**kw)['status'],'HOLD')

def py_reject(fn):
    try:fn()
    except Hold:return True
    return False

def oracle_fixture(c):
    # Guard-bearing parent, two levels of compositional dependencies, plus signed and typed cells.
    a=c.add(rule(['reach','?x','?y'],[['edge','?x','?y']],[['neq','?x','?y']]))
    b=c.add(rule(['link','?a','?b'],[['reach','?a','?b']]))
    d=c.add(rule(['great','?a','?b'],[['link','?a','?b']]))
    m=c.add(unfold(b,c.idx.cells[b][2],a,c.idx.cells[a][2],0),True)
    mm=c.add(unfold(d,c.idx.cells[d][2],m,c.idx.cells[m][2],0),True)
    for x in [fact('edge','a','b'),fact('edge','b','c'),fact('!edge','a','z'),fact('mark','n',9),fact('voltage','c','24'),fact('current','c','4'),rule(['power','?x','?p'],[['voltage','?x','?v'],['current','?x','?i']],[['calc','mul','P','?v','?i','?p']])]:c.add(x)
    dead=c.fact('mark','gone',3);c.revoke(dead)
    return a,b,d,m,mm,dead

def oracle_only():
    with tempfile.TemporaryDirectory() as td:
        c=Core(Path(td)/'p.db',SC);a,b,d,m,mm,dead=oracle_fixture(c)
        ck('oracle_macro_active',mm in c.idx.cells);ck('oracle_tombstone',dead not in c.idx.cells)
        ck('oracle_tree_exact',c.idx.find({'out:edge'},'tree'),c.idx.find({'out:edge'},'inverted'))
        ck('oracle_cascade',c.revoke(a),sorted([a,m,mm]));ck('oracle_unrelated',b in c.idx.cells);c.close()
    print('BCE_ORACLE',json.dumps({'checks':checks,'total':sum(checks.values())}),flush=True)

def compare(c,n):
    ck('snapshot',n.ok('snapshot'),snap(c))
    for r in sorted(c.idx.cells):ck('inspect',n.ok('inspect',id=r),c.inspect(r))

def crash(exe,p,op,at,**kw):
    q=subprocess.run([str(exe),str(p),canon(SC),'--fixture-faults'],input=canon(dict(op=op,crash=at,**kw))+'\n',text=True,encoding='utf-8',capture_output=True,timeout=10)
    ck('actual_process_exit',q.returncode,17 if at=='precommit' else 23);ck('no_success_before_crash',q.stdout,'');print('BCE_CRASH',json.dumps({'op':op,'boundary':at,'exit':q.returncode}),flush=True)

def run(exe):
 rng=random.Random(SEED);times={};bench={}
 with tempfile.TemporaryDirectory() as td:
    p=Path(td); py=Core(p/'py.db',SC); a,b,d,m,mm,dead=oracle_fixture(py); old=snap(py)
    # Open a database written by frozen Python, without copying or changing it.
    py.close();before=hashlib.sha256((p/'py.db').read_bytes()).hexdigest()
    with Child(exe,p/'py.db') as n:
        ck('direct_python_db_read',n.ok('snapshot'),old)
    ck('read_source_digest',hashlib.sha256((p/'py.db').read_bytes()).hexdigest(),before)
    py=Core(p/'py.db',SC)
    with Child(exe,p/'native.db') as n:
        bad=json.loads(canon(old));bad['cells'][0]['id']='0'*64;n.hold('import',snapshot=bad)
        ck('import_rollback',n.ok('snapshot')['cells'],[])
        bad=json.loads(canon(old));bad['cells'][0]['active']=False;n.hold('import',snapshot=bad)
        bad=json.loads(canon(old));bad['cells'][0]['slot']=0;n.hold('import',snapshot=bad)
        ck('import_rollback',n.ok('snapshot')['cells'],[])
        ck('import_count',n.ok('import',snapshot=old)['cells'],len(old['cells']));compare(py,n)
        for ts0 in ([],['out:edge','value:gone'],['out:edge','out:mark'],['out:!edge','value:a']):
            exp=py.idx.find(set(ts0),'inverted')
            for route in ('tree','inverted','flat'):ck('held_out_exact',n.ok('find',tags=ts0,route=route)['ids'],exp)
        n.hold('import',snapshot=old);n.hold('add',body=old['cells'][3]['body']);n.hold('add',body=fact('mark','gone',3));n.hold('inspect',id=dead)
        n.hold('add',body=fact('mark','bad',True));n.hold('add',body=fact('voltage','n','2/4'));n.hold('add',body=rule(['great','?x','?z'],[['edge','?x','?y']]))
        n.hold('compose',outer=b,inner=b,at=0)
        n.hold('add',body=fact('edge','x','y'),crash='precommit')
        # Revocation must cascade only through actual provenance, not predicate candidates.
        expected=py.revoke(a);v=n.ok('revoke',id=a);ck('cascade',v['revoked'],expected);ck('actual_spark_revoke',sorted(e['cell'] for e in v['events']),expected);compare(py,n)
        for r in (m,mm):n.hold('inspect',id=r)
        # Distinct cells, dynamic exact tree/flat/inverted queries and signed tags.
        for i in range(160):
            v=fact('edge',f'n{i%19}',f'v{i}') if i%3 else fact('mark',f'n{i%19}',i)
            r=py.add(v);o=n.ok('add',body=v);ck('add_id',o['id'],r);ck('add_spark',o['events'][0]['cell'],r);ck('duplicate_no_event',n.ok('add',body=v)['events'],[])
            if i%7==0:
                ck('dynamic_revoke',n.ok('revoke',id=r)['revoked'],py.revoke(r))
            for t in (['out:edge',f'value:n{i%19}'],['kind:fact','out:mark'],['out:!edge'],['out:missing']):
                exp=py.idx.find(set(t),'inverted')
                for route in ('tree','inverted','flat'):
                    o=n.ok('find',tags=t,route=route,trace=(route=='tree' and i%20==0));ck('find_exact',o['ids'],exp)
                    if o['events']:ck('tree_real_trace',o['events'][0],{'event':'clue','path':[],'passed':all(ti in py.idx.count[()] for ti in t)})
        compare(py,n)
        # Add an actual independently computed macro on native and Python.
        x=py.rule(['reach','?x','?y'],[['edge','?x','?y']]);ck('new_rule',n.ok('add',body=py.idx.cells[x][2])['id'],x)
        y=py.add(unfold(b,py.idx.cells[b][2],x,py.idx.cells[x][2],0),True);ck('native_compose',n.ok('compose',outer=b,inner=x,at=0)['id'],y)
        # Guard-free structural hygiene with a pre-existing fresh variable in the consumer.
        outer=py.rule(['link','?x','?y'],[['reach','?x','?y'],['edge','?x','?fresh0']]);inner=py.rule(['reach','?a','?b'],[['edge','?a','?m'],['edge','?m','?b']])
        for rr in (outer,inner):ck('hygiene_rule',n.ok('add',body=py.idx.cells[rr][2])['id'],rr)
        macro=unfold(outer,py.idx.cells[outer][2],inner,py.idx.cells[inner][2],0);native=n.ok('compose',outer=outer,inner=inner,at=0)['id'];ck('hygienic_id',native,py.add(macro,True));ck('hygienic_body',n.ok('inspect',id=native)['body'],macro)
        compare(py,n)
        final=n.ok('snapshot')
    py.close()
    with Child(exe,p/'native.db') as n:ck('restart',n.ok('snapshot'),final)
    # Python can open native DB and inspect actual macro and stable address.
    c=Core(p/'native.db',SC);ck('native_to_python',snap(c),final);ck('native_macro_python',c.inspect(y)['links'],sorted([b,x]));c.close()
    # Outside commit must invalidate the long-lived native index (rather than silently serving stale data).
    with Child(exe,p/'native.db') as n:
        n.ok('snapshot');c=Core(p/'native.db',SC);external=c.fact('mark','external',7);c.close();n.hold('find',tags=['value:external'],route='inverted');n.hold('add',body=fact('mark','denied',5))
    with Child(exe,p/'native.db') as n:ck('external_reopen',n.ok('inspect',id=external)['body'],fact('mark','external',7))
    # Process deaths before and after actual SQL commit. No accepted response until reopen.
    f=fact('mark','crash',11);fr=digest(f);crash(exe,p/'native.db','add','precommit',body=f)
    with Child(exe,p/'native.db') as n:n.hold('inspect',id=fr)
    crash(exe,p/'native.db','add','postcommit',body=f)
    with Child(exe,p/'native.db') as n:ck('postcommit_recover',n.ok('inspect',id=fr)['body'],f)
    crash(exe,p/'native.db','revoke','precommit',id=x)
    with Child(exe,p/'native.db') as n:ck('precommit_revoke_rollback',n.ok('inspect',id=y)['id'],y)
    crash(exe,p/'native.db','revoke','postcommit',id=x)
    with Child(exe,p/'native.db') as n:n.hold('inspect',id=x);n.hold('inspect',id=y);ck('unrelated_survives',n.ok('inspect',id=fr)['id'],fr)
    # Capacity rollback, preserve monotonic sequence and no reuse of tombstones.
    cap=p/'cap.db'
    with Child(exe,cap) as n:ck('sequence_import',n.ok('import',snapshot={'schema':SC,'sequence':16383,'cells':[]})['sequence'],16383);last=n.ok('add',body=fact('mark','last',1))['id'];ck('last_address',n.ok('inspect',id=last)['address'],[63,3,3,3,3]);n.hold('add',body=fact('mark','overflow',2));ck('capacity_rollback',n.ok('snapshot')['sequence'],16384);n.ok('revoke',id=last);n.hold('add',body=fact('mark','overflow',2))
    # Tampered body and missing dependency are rejected on reopen. Work only on a disposable DB.
    for name,sql in [('bad_body',"update cell set body='{}' where slot=1"),('bad_dep','delete from dep')]:
        target=p/(name+'.db');src=sqlite3.connect(p/'native.db');dst=sqlite3.connect(target);src.backup(dst);src.close();dst.execute(sql);dst.commit();dst.close()
        q=subprocess.run([str(exe),str(target),canon(SC)],input='{"op":"snapshot"}\n',capture_output=True,text=True,timeout=10);ck('corrupt_reopen_exit',q.returncode,2);ck('no_corrupt_result',q.stdout,'')
    # Matched durable add and warm lookup, including ID materialization; no memory claim.
    pyp=p/'bench_py.db';rp=p/'bench_rust.db';bodies=[fact('edge',f'n{i%64}',f'v{i}') for i in range(1024)]
    t=time.perf_counter();c=Core(pyp,SC);t0=time.perf_counter();[c.add(v) for v in bodies];times['python_open_ms']=(t0-t)*1000;times['python_ingest_ms']=(time.perf_counter()-t0)*1000
    t=time.perf_counter();n=Child(exe,rp)
    with n:
        n.ok('snapshot');times['rust_open_and_handshake_ms']=(time.perf_counter()-t)*1000;t0=time.perf_counter();[n.ok('add',body=v) for v in bodies];times['rust_ingest_ipc_ms']=(time.perf_counter()-t0)*1000;ck('bench_snapshot',n.ok('snapshot'),snap(c))
        queries=[['out:edge',f'value:n{rng.randrange(64)}'] for _ in range(180)]
        for route in ('inverted','tree'):
            results=[];ms=[]
            for _ in range(5):
                t=time.perf_counter();a=[c.idx.find(set(q),route) for q in queries];ms.append((time.perf_counter()-t)*1000);results.append(digest(a))
            r=n.ok('benchmark',queries=queries,route=route);ck('bench_checksums',r['checksums'],results);bench[route]={'python_ms':ms,'rust_ms':r['ms'],'checksum':results[0],'rust_body_bytes':r['body_bytes'],'identity_slot_payload_bytes':r['header_bytes']}
        # Strong direct specialized baseline: exact inverted subject postings, no persistence/provenance.
        inv={}
        for r,_,v in c.idx.cells.values():inv.setdefault(v['atom'][1],[]).append(r)
        for v in inv.values():v.sort()
        ms=[];sums=[]
        for _ in range(5):
            t=time.perf_counter();ans=[list(inv.get(q[1][6:],[])) for q in queries];ms.append((time.perf_counter()-t)*1000);sums.append(digest(ans))
        ck('direct_checksum',sums,[bench['inverted']['checksum']]*5);bench['direct_subject_index']={'python_ms':ms,'checksum':sums[0]}
    c.close();t=time.perf_counter();c=Core(pyp,SC);times['python_reopen_ms']=(time.perf_counter()-t)*1000;c.close();t=time.perf_counter()
    with Child(exe,rp) as n:n.ok('find',tags=['out:missing'],route='inverted');times['rust_reopen_ipc_ms']=(time.perf_counter()-t)*1000
    times['python_db_bytes']=pyp.stat().st_size;times['rust_db_bytes']=rp.stat().st_size
 print('BCE_MEMORY_RESULT',json.dumps({'seed':SEED,'host':platform.platform(),'python':sys.version,'sqlite_python':sqlite3.sqlite_version,'checks':checks,'total':sum(checks.values()),'timings':times,'benchmark':bench,'workload':{'cells':1024,'queries':180,'rounds':5}},sort_keys=True),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('exe',nargs='?');p.add_argument('--oracle-only',action='store_true');a=p.parse_args();oracle_only() if a.oracle_only else run(Path(a.exe).resolve())
