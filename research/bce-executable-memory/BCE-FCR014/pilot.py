"""BCE FCR014: V0.2-compatible local product, experimental atomic updates.
Python standard library; trusted local DBs only. No model or new dependency."""
import argparse,collections,contextlib,json,os,pathlib,sqlite3,sys,time,zipfile
P=pathlib.Path
sys.path.insert(0,str(P(__file__).resolve().parent.parent/'BCE-FCR013'))
import product as p
STAGED=p.mutation
IDENTITY=p.identity
OPEN_CORE=p.open_core

class OuterTransaction:
    """Narrow connection facade for the pinned FCR012/013 call sites.
    Internal BEGIN/commit are logical boundaries, one real outer commit.
    No generic connection delegation or automatic savepoint translation."""
    def __init__(self,raw):
        self.raw=raw
        self.deferred_commits=0
        self.deferred_begins=0
        raw.execute('BEGIN IMMEDIATE')
    def execute(self,sql,args=()):
        p.require(self.raw.in_transaction,'outer transaction lost')
        token=sql.strip().lower()
        if token=='begin immediate':
            p.require(not args,'unexpected begin args')
            self.deferred_begins+=1
            return None
        p.require(token.split()[0] in ('select','insert','update','delete','pragma'),
                  'unsupported SQL in outer transaction')
        # Pinned core reads PRAGMA only via peak/stat instrumentation; writes not allowed.
        if token.startswith('pragma'):
            p.require(token in ('pragma page_count','pragma freelist_count','pragma page_size'),
                      'unexpected pragma')
        return self.raw.execute(sql,args)
    def commit(self):
        p.require(self.raw.in_transaction,'outer transaction lost')
        self.deferred_commits+=1
    def rollback(self):
        self.raw.rollback()

def recover_identity(path,deep=False):
    # Called under V0.2's cooperative file lock. A hot DELETE journal
    # requires a read-write opener before a read-only identity check.
    if P(str(path)+'-journal').exists():
        with contextlib.closing(sqlite3.connect(path.resolve().as_uri()+'?mode=rw',uri=True)) as raw:
            raw.execute('select count(*) from sqlite_master').fetchone()
    return IDENTITY(path,deep)

def validate_transaction(raw,mode):
    p.require(raw.in_transaction,'missing outer transaction')
    p.require(raw.execute('pragma integrity_check').fetchall()==[('ok',)],'integrity failure')
    p.require(not raw.execute('pragma foreign_key_check').fetchone(),'foreign key failure')
    meta=dict(raw.execute('select k,v from meta'))
    p.require(meta.get('format')==b'FCR012-1' and meta.get('product')==p.VERSION.encode() and meta.get('mode')==mode.encode(),'identity mismatch')
    p.require(raw.execute('select count(*) from nodes').fetchone()==raw.execute('select count(*) from names').fetchone(),'name map mismatch')
    p.require(not raw.execute('select id from nodes except select id from names').fetchone(),'unmapped node')
    for h,b in raw.execute('select body_hash,body from events'):
        p.require(p.core.digest(json.loads(b))==h,'event digest mismatch')
    for h,b in raw.execute('select source_hash,source from machines'):
        p.require(p.core.f.sha(json.loads(b))==h,'source digest mismatch')
    for h,b in raw.execute('select evidence_hash,evidence from hypotheses'):
        p.require(p.core.digest(json.loads(b))==h,'evidence digest mismatch')
    pages=raw.execute('pragma page_count').fetchone()[0]
    size=raw.execute('pragma page_size').fetchone()[0]
    p.require(pages*size<=p.MAX_SNAPSHOT,'snapshot cap')
    return pages*size

def open_existing(path,mode,budget):
    """Reuse pinned core methods without its schema/metadata creation side effects.
    Existing V0.2 databases must already be initialized; never repair implicitly."""
    t=time.perf_counter_ns()
    db=p.core.Prototype.__new__(p.core.Prototype)
    db.path=path;db.mode=mode;db.arm='recursive' if mode=='unified' else 'canonical';db.budget=budget
    db.m=collections.Counter();db.cache=None;db.last=None
    raw=sqlite3.connect(path.resolve().as_uri()+'?mode=rw',uri=True)
    db.db=raw
    try:
        raw.execute('pragma foreign_keys=ON')
        raw.execute('pragma synchronous=FULL')
        raw.execute('pragma cache_size=-64')
        tables={x[0] for x in raw.execute("select name from sqlite_master where type='table'")}
        p.require(tables=={'meta','nodes','edges','facts','pending','machines','hypotheses','events','names'},'existing schema incomplete or unsupported')
        keys=dict(raw.execute('select k,v from meta'))
        p.require(set(keys)=={'n','library','topology','format','product','mode'},'existing metadata incomplete or unsupported')
        p.require(keys['format']==b'FCR012-1' and keys['product']==p.VERSION.encode() and keys['mode']==mode.encode(),'existing identity mismatch')
        p.require(0<=int(keys['n'])<=128 and int(keys['topology'])>=0 and len(keys['library'])<=48 and len(keys['library'])%3==0,'existing metadata invalid')
        db.m['open_ns']+=time.perf_counter_ns()-t;db.peak()
        return db
    except BaseException:
        raw.close();raise

def atomic_mutation(path,mode,budget,packet=None,scope=None,hook=None):
    if not path.exists():
        # New files use the already-qualified staged creation path: no partially
        # initialized destination on error. Existing DB mutations never clone.
        out=STAGED(path,mode,budget,packet,scope,hook)
        out['transaction_strategy']='staged-create'
        return out
    start=time.perf_counter_ns()
    p.require(recover_identity(path)==mode,'mode locked to database')
    p.require(not P(str(path)+'-wal').exists() and not P(str(path)+'-shm').exists(),'unsupported WAL sidecars')
    db=open_existing(path,mode,budget)
    raw=db.db
    try:
        p.require(raw.execute('pragma journal_mode').fetchone()[0]=='delete','journal mode')
        p.require(raw.execute('pragma synchronous').fetchone()[0]==2,'synchronous mode')
        tx=OuterTransaction(raw)
        db.db=tx
        if packet is not None:
            out=p.ingest(db,packet,hook)
        else:
            book=p.names(db)
            out=db.consolidate(dict(op='consolidate',seeds=[p.translate(book,x) for x in scope[0]],fact=scope[1]))
        t=time.perf_counter_ns()
        logical=validate_transaction(raw,mode)
        db.m['precommit_validate_ns']+=time.perf_counter_ns()-t
        db.peak()
        t=time.perf_counter_ns()
        raw.commit()
        db.m['outer_commit_ns']+=time.perf_counter_ns()-t
        db.m['outer_commits']+=1
        db.peak()
        out.update(metrics=dict(db.m),stage_bytes=0,
                   modeled_peak_db_bytes=db.m['peak_durable_bytes'],
                   transaction_strategy='single-sqlite-transaction',
                   deferred_commits=tx.deferred_commits,deferred_begins=tx.deferred_begins,
                   logical_page_bytes=logical,wall_ns=time.perf_counter_ns()-start)
        return out
    except BaseException:
        raw.rollback()
        raise
    finally:
        db.db=raw
        db.close()

def cte_explain(db,seeds,fact,word=None,limit=p.MAX_NODES):
    """Strong independent classical query operator, same exact evidence API.
    Full-scope static-fact requests only; no grammar/partial benchmark claim."""
    p.require(word is None and limit==p.MAX_NODES,'CTE comparison supports full fact scope')
    import collections
    start=time.perf_counter_ns()
    book=p.names(db);labels={v:k for k,v in book.items()}
    roots=sorted(set(p.translate(book,x) for x in seeds))
    p.require(bool(roots),'empty seeds');p.named(fact)
    initial=' UNION '.join('SELECT ?' for _ in roots)
    cte='WITH RECURSIVE r(id) AS ('+initial+' UNION SELECT e.b FROM edges e JOIN r ON e.a=r.id) '
    ids={x[0] for x in db.sql(cte+'SELECT id FROM r',roots)}
    rows=list(db.sql(cte+'SELECT x.node,x.source,x.fact,x.rev,x.sign FROM facts x JOIN r ON r.id=x.node WHERE x.fact=? AND NOT EXISTS (SELECT 1 FROM facts y WHERE y.node=x.node AND y.source=x.source AND y.fact=x.fact AND y.rev>x.rev) ORDER BY x.node,x.source,x.fact,x.rev,x.sign',roots+[fact]))
    db.m['cte_queries']+=1
    db.m['cte_reached_rows']+=len(ids)
    db.m['query_ns']+=time.perf_counter_ns()-start
    # Match the product's directed proof path contract, not just reachability.
    parents={n:None for n in roots};queue=collections.deque(roots)
    targets={x[0] for x in rows};edges=0
    while queue and not targets<=parents.keys():
        n=queue.popleft()
        for b, in db.sql('select b from edges where a=? order by b',(n,)):
            edges+=1
            if b in ids and b not in parents:parents[b]=n;queue.append(b)
    def path(n):
        out=[]
        while n is not None:out.append(labels[n]);n=parents[n]
        return out[::-1]
    ev=[dict(node=labels[n],source=s,fact=k,revision=r,sign=v,path=path(n)) for n,s,k,r,v in rows]
    signs={v for _,_,_,_,v in rows}
    return dict(status='contradicted' if len(signs)>1 else 'supported' if signs=={1} else 'refuted' if signs=={-1} else 'unknown',
                complete=True,evidence=ev,predictions=[],reachable=sorted(labels[n] for n in ids),
                proof_edges=edges,explain_wall_ns=time.perf_counter_ns()-start)

def memory_metrics():
    # /proc status reflects this exec'd process; getrusage maxrss may retain
    # a fork parent's earlier peak. Retain both, never substitute a guessed peak.
    if not sys.platform.startswith('linux'):return None
    keys={'VmPeak','VmSize','VmRSS','VmHWM','RssAnon','RssFile','RssShmem'}
    try:
        with open('/proc/self/status') as f:
            return {k:int(v.strip().split()[0])*1024 for k,v in (line.split(':',1) for line in f if ':' in line) if k in keys}
    except OSError:return None

def io_metrics():
    if not sys.platform.startswith('linux'):return None
    try:
        with open('/proc/self/io') as f:return {k:int(v) for k,v in (line.split(':') for line in f)}
    except OSError:return None

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--db',required=True)
    a.add_argument('--mode',choices=['unified','classic'])
    a.add_argument('--budget',type=int,default=8192)
    a.add_argument('--transaction',choices=['atomic','staged'],default='atomic')
    a.add_argument('--query-engine',choices=['bce','cte'],default='bce')
    s=a.add_subparsers(dest='op',required=True)
    s.add_parser('import').add_argument('packet')
    s.add_parser('ask-many').add_argument('packet')
    for op in ('ask','consolidate','hypotheses'):
        x=s.add_parser(op);x.add_argument('--seed',action='append',required=True);x.add_argument('--fact',required=True)
        if op=='ask':x.add_argument('--word',type=int,nargs='*');x.add_argument('--limit',type=int,default=p.MAX_NODES)
    s.add_parser('history').add_argument('node');s.add_parser('stats')
    for op in ('export','restore'):s.add_parser(op).add_argument('archive')
    args=a.parse_args()
    # Scoped to this CLI process, reused V0.2 lock, export, restore, query and ingest.
    p.identity=recover_identity
    p.mutation=atomic_mutation if args.transaction=='atomic' else STAGED
    if args.query_engine=='cte':p.explain=cte_explain
    if args.transaction=='atomic':
        p.open_core=lambda path,mode,budget: OPEN_CORE(path,mode,budget) if path.name.endswith('.fcr013-stage') else open_existing(path,mode,budget)
    try:
        p.require(0<=args.budget<=1048576,'budget range')
        before=io_metrics();cpu=time.process_time_ns();start=time.perf_counter_ns()
        out=p.run(args)
        out['command_wall_ns']=time.perf_counter_ns()-start
        out['command_cpu_ns']=time.process_time_ns()-cpu
        out['process_cpu_ns']=time.process_time_ns()
        out['process_peak_rss_bytes']=p.rss_bytes()
        out['process_memory_status_bytes']=memory_metrics()
        after=io_metrics()
        out['process_io_before_response']=after
        out['command_io_delta']=({k:after[k]-before[k] for k in after if k in before} if before is not None and after is not None else None)
        print(json.dumps(out,ensure_ascii=True));return 0
    except (ValueError,TypeError,KeyError,OSError,sqlite3.Error,zipfile.BadZipFile,RuntimeError) as e:
        print(json.dumps(dict(error=str(e))),file=sys.stderr);return 1
if __name__=='__main__':raise SystemExit(main())
