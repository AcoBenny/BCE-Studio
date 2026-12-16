"""BCE practical symbolic pilot. Local trusted structured sources, no model."""
import argparse,collections,contextlib,hashlib,json,os,pathlib,sqlite3,sys,time,types,zipfile
P=pathlib.Path
# The upstream bench modules import POSIX resource even though the direct
# source lift/learning functions do not use it. On Windows fail closed if any
# POSIX worker/limit API is actually requested; no emulated sandbox or metric.
if os.name=='nt':
    try:import resource
    except ImportError:
        resource=types.ModuleType('resource')
        def unavailable(name):raise AttributeError('POSIX resource unavailable: '+name)
        resource.__getattr__=unavailable;sys.modules['resource']=resource
sys.path.insert(0,str(P(os.environ.get('FCR012_DIR',P(__file__).resolve().parent.parent/'BCE-FCR012'))))
import prototype as core
MAX_INPUT=4*1024*1024
MAX_SNAPSHOT=64*1024*1024
MAX_NODES=10000
MAX_FACTS=100000
MAX_EDGES=100000
VERSION='BCE-FCR013-1'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def named(v):
    require(type(v) is str and 0<len(v)<=128 and not any(ord(c)<32 for c in v),'invalid name')
    return v
def jsonfile(path):
    with open(path,'rb') as f:raw=f.read(MAX_INPUT+1)
    require(len(raw)<=MAX_INPUT,'input limit')
    def pairs(xs):
        d={}
        for k,v in xs:
            require(k not in d,'duplicate JSON field');d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def hashfile(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(65536),b''):h.update(b)
    return h.hexdigest()
def fsync(path):
    with open(path,'rb') as f:os.fsync(f.fileno())
def syncdir(path):
    if os.name=='posix':
        fd=os.open(str(path.parent),os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)
@contextlib.contextmanager
def lock(path):
    # All product commands participate. Direct external SQLite writers unsupported.
    with open(str(path)+'.lock','a+b') as f:
        if os.name=='nt':
            import msvcrt
            f.seek(0,2)
            if not f.tell():f.write(b'0');f.flush()
            f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:yield
        finally:
            if os.name=='nt':f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(f,fcntl.LOCK_UN)
def stagepath(path):return P(str(path)+'.fcr013-stage')
def cleanup(path):
    for suffix in ('','-journal','-wal','-shm'):
        p=P(str(path)+suffix)
        if p.exists():p.unlink()
def readonly(path):return sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
def identity(path,deep=False):
    require(path.is_file() and path.stat().st_size<=MAX_SNAPSHOT,'missing or oversized database')
    with contextlib.closing(readonly(path)) as db:
        db.execute('pragma trusted_schema=OFF')
        meta=dict(db.execute('select k,v from meta'))
        require(meta.get('format')==b'FCR012-1' and meta.get('product')==VERSION.encode(),'not a V0.2 database')
        mode=meta.get('mode');require(mode in (b'unified',b'classic'),'invalid mode')
        if deep:
            require(db.execute('pragma integrity_check').fetchall()==[('ok',)],'integrity failure')
            require(not db.execute('pragma foreign_key_check').fetchone(),'foreign key failure')
            require(db.execute('select count(*) from nodes').fetchone()==db.execute('select count(*) from names').fetchone(),'name map mismatch')
            require(not db.execute('select id from nodes except select id from names').fetchone(),'unmapped node')
            for k,h,b in db.execute('select kind,body_hash,body from events'):
                require(core.digest(json.loads(b))==h,'event digest mismatch')
            for h,b in db.execute('select source_hash,source from machines'):
                require(core.f.sha(json.loads(b))==h,'source digest mismatch')
            for h,b in db.execute('select evidence_hash,evidence from hypotheses'):
                require(core.digest(json.loads(b))==h,'evidence digest mismatch')
        return mode.decode()
def clone(src,dst):
    if src.exists():
        with contextlib.closing(readonly(src)) as a,contextlib.closing(sqlite3.connect(dst)) as b:a.backup(b,pages=32)
def names(db):return dict(db.sql('select name,id from names'))
def translate(book,node):
    node=named(node);require(node in book,'unknown node: '+node);return book[node]
def open_core(path,mode,budget):return core.Prototype(path,mode,budget)
def ingest(db,packet,hook=None):
    require(type(packet) is dict and set(packet)<={'nodes','edges','remove_edges','facts','machines'},'packet fields')
    for k in packet:require(type(packet[k]) is list,'array required: '+k)
    book=names(db);new=[]
    for label in packet.get('nodes',[]):
        label=named(label)
        if label not in book:
            require(len(book)<MAX_NODES,'node limit')
            book[label]=len(book);new.append(book[label])
            db.sql('insert into names values(?,?)',(label,book[label]))
    db.db.commit()
    edges=[[translate(book,a),translate(book,b)] for a,b in packet.get('edges',[])]
    remove=[[translate(book,a),translate(book,b)] for a,b in packet.get('remove_edges',[])]
    facts=[]
    for row in packet.get('facts',[]):
        require(type(row) is dict and set(row)=={'node','source','fact','revision','sign'},'fact fields')
        facts.append([translate(book,row['node']),named(row['source']),named(row['fact']),row['revision'],row['sign']])
    require(db.sql('select count(*) from facts').fetchone()[0]+len(facts)<=MAX_FACTS,'fact history admission limit')
    require(db.sql('select count(*) from edges').fetchone()[0]+len(edges)<=MAX_EDGES,'edge admission limit')
    db.graph(dict(op='graph',nodes=new,edges=edges,remove_edges=remove,facts=facts))
    if hook:hook()
    learned=[]
    for m in packet.get('machines',[]):
        require(type(m) is dict and set(m)=={'node','revision','source'},'machine fields')
        learned.append(db.learn(dict(op='learn',node=translate(book,m['node']),revision=m['revision'],source=m['source'])))
    return dict(imported_nodes=len(new),fact_inputs=len(facts),machine_results=learned)
def mutation(path,mode,budget,packet=None,scope=None,hook=None):
    tmp=stagepath(path);cleanup(tmp);start=time.perf_counter_ns()
    oldbytes=path.stat().st_size if path.exists() else 0
    if path.exists():require(identity(path)==mode,'mode locked to database')
    try:
        clone(path,tmp);db=open_core(tmp,mode,budget)
        try:
            if not oldbytes:
                db.sql('create table names(name text primary key,id integer unique not null)')
                db.sql('insert into meta values(?,?)',('product',VERSION.encode()))
                db.sql('insert into meta values(?,?)',('mode',mode.encode()));db.db.commit()
            if packet is not None:out=ingest(db,packet,hook)
            else:
                book=names(db);out=db.consolidate(dict(op='consolidate',seeds=[translate(book,x) for x in scope[0]],fact=scope[1]))
            metrics=dict(db.m)
        finally:db.close()
        identity(tmp,deep=True);fsync(tmp)
        stagebytes=tmp.stat().st_size
        require(stagebytes<=MAX_SNAPSHOT,'snapshot cap')
        os.replace(tmp,path);syncdir(path)
        out.update(metrics=metrics,stage_bytes=stagebytes,modeled_peak_db_bytes=oldbytes+max(stagebytes,metrics.get('peak_durable_bytes',0)),wall_ns=time.perf_counter_ns()-start)
        return out
    finally:cleanup(tmp)
def explain(db,seeds,fact,word=None,limit=MAX_NODES):
    st=time.perf_counter_ns();book=names(db);labels={v:k for k,v in book.items()}
    roots=sorted(set(translate(book,x) for x in seeds))
    args=dict(op='query',seeds=roots,fact=named(fact),limit=limit)
    if word is not None:args['word']=word
    q=db.query(args);reach=set(q['reachable'])
    # Explanation witness BFS only within actually explored nodes; stable shortest paths.
    parent={n:None for n in roots if n in reach};queue=collections.deque(parent);edges=0
    targets={x[0] for x in q['evidence']}|{x[0] for x in q['predictions']}
    while queue and not targets<=parent.keys():
        a=queue.popleft()
        for b, in db.sql('select b from edges where a=? order by b',(a,)):
            edges+=1
            if b in reach and b not in parent:parent[b]=a;queue.append(b)
    def path(n):
        require(n in parent,'missing proof path');out=[]
        while n is not None:out.append(labels[n]);n=parent[n]
        return out[::-1]
    ev=[dict(node=labels[n],source=s,fact=k,revision=r,sign=v,path=path(n)) for n,s,k,r,v in q['evidence']]
    signs={v['sign'] for v in ev}
    state='incomplete' if not q['complete'] else 'contradicted' if len(signs)>1 else 'supported' if signs=={1} else 'refuted' if signs=={-1} else 'unknown'
    pred=[dict(node=labels[n],revision=r,source_hash=h,state=v,path=path(n)) for n,r,h,v in q['predictions']]
    return dict(status=state,complete=q['complete'],evidence=ev,predictions=pred,reachable=sorted(labels[n] for n in reach),
                proof_edges=edges,explain_wall_ns=time.perf_counter_ns()-st)
def export_snapshot(path,target):
    require(path.resolve()!=target.resolve() and not target.exists(),'export destination exists or aliases input')
    mode=identity(path,True);start=time.perf_counter_ns();temp=P(str(target)+'.fcr013-export-stage')
    require(not temp.exists(),'export staging exists')
    # No external writers supported, product lock held by caller.
    manifest=dict(format=VERSION,mode=mode,bytes=path.stat().st_size,sha256=hashfile(path))
    try:
        with zipfile.ZipFile(temp,'x',compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr('manifest.json',json.dumps(manifest));z.write(path,'memory.db')
        fsync(temp);os.replace(temp,target);syncdir(target)
    finally:
        if temp.exists():temp.unlink()
    return dict(manifest=manifest,archive_bytes=target.stat().st_size,wall_ns=time.perf_counter_ns()-start)
def restore_snapshot(path,archive):
    require(not path.exists() and path.resolve()!=archive.resolve(),'restore requires new database')
    start=time.perf_counter_ns();tmp=stagepath(path);cleanup(tmp)
    try:
        require(archive.stat().st_size<=MAX_SNAPSHOT+1024*1024,'archive cap')
        with zipfile.ZipFile(archive) as z:
            require(sorted(z.namelist())==['manifest.json','memory.db'],'snapshot members')
            require(z.getinfo('manifest.json').file_size<=4096,'manifest cap')
            m=json.loads(z.read('manifest.json'))
            require(m['format']==VERSION and type(m['bytes']) is int and 0<m['bytes']<=MAX_SNAPSHOT,'snapshot manifest')
            require(z.getinfo('memory.db').file_size==m['bytes'],'size mismatch')
            h=hashlib.sha256();n=0
            with z.open('memory.db') as a,open(tmp,'xb') as b:
                for block in iter(lambda:a.read(65536),b''):
                    n+=len(block);require(n<=MAX_SNAPSHOT,'restore cap');h.update(block);b.write(block)
            require(n==m['bytes'] and h.hexdigest()==m['sha256'],'snapshot digest mismatch')
        require(identity(tmp,True)==m['mode'],'mode mismatch');fsync(tmp);os.replace(tmp,path);syncdir(path)
        return dict(restored_bytes=n,mode=m['mode'],wall_ns=time.perf_counter_ns()-start)
    finally:cleanup(tmp)
def rss_bytes():
    if sys.platform.startswith('linux'):
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    return None
def run(a):
    path=P(a.db).resolve();require(path.parent.is_dir(),'database directory missing')
    require(not path.name.endswith(('.lock','.fcr013-stage','.fcr013-export-stage','-journal','-wal','-shm')),'reserved database suffix')
    if a.op in ('export','restore'):
        archive=P(a.archive).resolve();require(not archive.name.endswith(('.lock','.fcr013-stage','.fcr013-export-stage','-journal','-wal','-shm')),'reserved archive suffix')
    with lock(path):
        # Recover an orphan staging file only under the product lock. Destination
        # is authoritative; never replay an uncommitted stage.
        orphan=stagepath(path).exists();cleanup(stagepath(path))
        if a.op=='restore':out=restore_snapshot(path,P(a.archive))
        elif a.op=='import':
            mode=identity(path) if path.exists() else a.mode or 'unified'
            require(a.mode is None or a.mode==mode,'mode mismatch')
            out=mutation(path,mode,a.budget,packet=jsonfile(a.packet))
        else:
            mode=identity(path)
            require(a.mode is None or a.mode==mode,'mode mismatch')
            if a.op=='export':out=export_snapshot(path,P(a.archive))
            elif a.op=='consolidate':out=mutation(path,mode,a.budget,scope=(a.seed,a.fact))
            else:
                db=open_core(path,mode,a.budget)
                try:
                    if a.op=='ask':out=explain(db,a.seed,a.fact,a.word,a.limit)
                    elif a.op=='ask-many':
                        requests=jsonfile(a.packet);require(type(requests) is list and len(requests)<=256,'query batch limit')
                        results=[]
                        for req in requests:
                            require(type(req) is dict and set(req)<={'seeds','fact','word','limit'},'query fields')
                            results.append(explain(db,req['seeds'],req['fact'],req.get('word'),req.get('limit',MAX_NODES)))
                        out=dict(results=results)
                    elif a.op=='history':out=db.history(dict(op='history',node=translate(names(db),a.node)))
                    elif a.op=='hypotheses':out=db.hypotheses(dict(op='hypotheses',seeds=[translate(names(db),x) for x in a.seed],fact=a.fact))
                    else:out=db.stats()
                    out['metrics']=dict(db.m)
                finally:db.close()
        out['orphan_stage_discarded']=orphan;return out
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',required=True);p.add_argument('--mode',choices=['unified','classic']);p.add_argument('--budget',type=int,default=2048)
    s=p.add_subparsers(dest='op',required=True)
    s.add_parser('import').add_argument('packet')
    s.add_parser('ask-many').add_argument('packet')
    for k in ('ask','consolidate','hypotheses'):
        x=s.add_parser(k);x.add_argument('--seed',action='append',required=True);x.add_argument('--fact',required=True)
        if k=='ask':x.add_argument('--word',type=int,nargs='*');x.add_argument('--limit',type=int,default=MAX_NODES)
    s.add_parser('history').add_argument('node');s.add_parser('stats')
    for k in ('export','restore'):s.add_parser(k).add_argument('archive')
    a=p.parse_args()
    try:
        require(0<=a.budget<=1048576,'budget range');start=time.perf_counter_ns();out=run(a);out['command_wall_ns']=time.perf_counter_ns()-start;out['process_peak_rss_bytes']=rss_bytes();print(json.dumps(out,ensure_ascii=True));return 0
    except (ValueError,TypeError,KeyError,OSError,sqlite3.Error,zipfile.BadZipFile,RuntimeError) as e:
        print(json.dumps(dict(error=str(e))),file=sys.stderr);return 1
if __name__=='__main__':raise SystemExit(main())
