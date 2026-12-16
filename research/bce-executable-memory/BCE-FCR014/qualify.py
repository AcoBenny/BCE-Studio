"""Frozen real-source pilot + matched classical/staged/atomic experiments.
No old qualification replay, no model, no network. Run: python qualify.py > receipt.json."""
import collections,contextlib,hashlib,json,os,pathlib,platform,random,shutil,sqlite3,subprocess,sys,sysconfig,tempfile,time
from corpus import read
from import_corpus import packet,fact,source_id
import pilot
p=pilot.p
P=pathlib.Path
HERE=P(__file__).resolve().parent
COUNTS=collections.Counter()
def check(condition,label):
    if not condition:raise AssertionError(label)
    COUNTS[label]+=1
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),default=str).encode()).hexdigest()
def save(path,x):path.write_text(json.dumps(x,separators=(',',':')),encoding='utf-8');return path
def call(path,op,*args,mode='unified',strategy='atomic',engine='bce',good=True):
    cmd=[sys.executable,str(HERE/'pilot.py'),'--db',str(path),'--mode',mode,'--transaction',strategy,'--query-engine',engine,op,*map(str,args)]
    t=time.perf_counter_ns()
    run=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
    wall=time.perf_counter_ns()-t
    check((run.returncode==0)==good,'CLI expected status')
    if not good:return dict(op=op,returncode=run.returncode,error=run.stderr.strip(),outer_wall_ns=wall)
    out=json.loads(run.stdout);out['op']=op;out['outer_wall_ns']=wall;out['response_bytes']=len(run.stdout.encode())
    return out
def reduced(out):
    return {k:v for k,v in out.items() if k not in ('results','evidence','reachable','predictions','history')}
def result(out):
    return {k:out[k] for k in ('status','complete','evidence','predictions','reachable')}
def semantic_digest(out):
    return digest([result(x) for x in out] if isinstance(out,list) else result(out))
def db_digest(path):
    with contextlib.closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as c:
        tables=[z[0] for z in c.execute("select name from sqlite_master where type='table' order by name")]
        out={}
        for table in tables:
            rows=c.execute('select * from "'+table+'"').fetchall()
            out[table]=sorted([list(x) for x in rows],key=repr)
        # Mode is a protected identity, not different knowledge.
        out['meta']=[x for x in out['meta'] if x[0]!='mode']
        return digest(out)
class Oracle:
    """Independent fixed-point set scan over archived packet content, no BCE calls."""
    def __init__(self):self.nodes=set();self.edges=set();self.facts=[]
    def add(self,x):
        self.nodes.update(x.get('nodes',[]))
        self.edges.update(map(tuple,x.get('edges',[])))
        self.edges.difference_update(map(tuple,x.get('remove_edges',[])))
        self.facts.extend(x.get('facts',[]))
    def expected(self,q):
        reach=set(q['seeds'])
        while True:
            new=reach|{b for a,b in self.edges if a in reach}
            if new==reach:break
            reach=new
        latest=collections.defaultdict(list)
        for f in self.facts:
            if f['node'] not in reach or f['fact']!=q['fact']:continue
            k=(f['node'],f['source'])
            if not latest[k] or f['revision']>latest[k][0]['revision']:latest[k]=[f]
            elif f['revision']==latest[k][0]['revision']:latest[k].append(f)
        ev={(f['node'],f['source'],f['revision'],f['sign']) for group in latest.values() for f in group}
        signs={x[-1] for x in ev}
        status='contradicted' if len(signs)==2 else 'supported' if signs=={1} else 'refuted' if signs=={-1} else 'unknown'
        return reach,ev,status
    def judge(self,q,out):
        reach,ev,status=self.expected(q)
        seen={(f['node'],f['source'],f['revision'],f['sign']) for f in out['evidence']}
        check(out['complete'] and set(out['reachable'])==reach,'complete reach')
        check(seen==ev and len(out['evidence'])==len(ev),'exact signed latest evidence')
        check(out['status']==status and out['predictions']==[],'status/abstention')
        for e in out['evidence']:
            path=e['path']
            check(e['fact']==q['fact'] and path[0] in q['seeds'] and path[-1]==e['node'] and all(z in self.edges for z in zip(path,path[1:])),'directed evidence witness')
def q(seeds,key):return dict(seeds=seeds,fact=key)

def prepare(rows):
    names=[r['module'] for r in rows]
    ordered=sorted(rows,key=lambda r:hashlib.sha256(r['module'].encode()).hexdigest())
    initial=ordered[:len(rows)*2//3];rest=ordered[len(initial):]
    update,tail=rest[:len(rest)*3//4],rest[len(rest)*3//4:]
    pieces=[update[i::8] for i in range(8)]
    initial_packet=packet(initial,names,True)
    updates=[packet(x,names) for x in pieces]
    continuation=packet(tail,names)
    # Fixed workload definitions, no query/answer passed to import.
    seeds=['http.client','urllib.request','asyncio','email.message','json','logging','xml.etree.ElementTree']
    assert all(x in names for x in seeds)
    targets=['os','sys','socket','datetime','re','collections','email','ssl','io','sqlite3','__fcr014_absent__']
    sparse=[q([root],'import:'+t) for root in seeds[:4] for t in targets[:10]]
    rng=random.Random(1414)
    diverse=[q(rng.sample(seeds,1+(i%5==0)),'import:'+targets[i%len(targets)]) for i in range(32)]
    holdout=[q([root],'import:'+t) for root,t in zip(seeds,targets[3:])]+[q(['urllib.request'],'import:__fcr014_absent__')]
    # Finite-scope real positive claims, followed by a labeled synthetic adverse report.
    chosen=sorted(r['module'] for r in initial if 'os' in r['imports'])[:2]
    assert len(chosen)==2
    scope=q(chosen,'import:os')
    report='pilot-adverse-report:not-source'
    bad=dict(facts=[fact(chosen[0],report,scope['fact'],0,-1)])
    correction=dict(facts=[fact(chosen[0],report,scope['fact'],1,1)])
    return initial_packet,updates,continuation,sparse,diverse,holdout,scope,bad,correction

def experiment(folder,prepared,mode,strategy):
    folder.mkdir();db=folder/'memory.db';oracle=Oracle();ops=[];answer_hashes={};sample=None
    before=COUNTS.copy()
    initial,updates,tail,sparse,diverse,holdout,scope,bad,correction=prepared
    def invoke(path,op,*a,**kw):
        out=call(path,op,*a,mode=mode,strategy=strategy,**kw)
        ops.append(reduced(out));return out
    def load(path,packet_data,label):
        out=invoke(path,'import',save(folder/(label+'.json'),packet_data));ops[-1]['label']=label;oracle.add(packet_data)
        return out
    def ask(path,queries,label,engine='bce'):
        nonlocal sample
        out=invoke(path,'ask-many',save(folder/(label+'.json'),queries),engine=engine);ops[-1]['label']=label;ops[-1]['engine']=engine
        check(len(queries)==len(out['results']),'batch cardinality')
        for a,b in zip(queries,out['results']):oracle.judge(a,b)
        answer_hashes[label]=semantic_digest(out['results'])
        if sample is None:
            for a,b in zip(queries,out['results']):
                if b['evidence'] and any(len(e['path'])>1 for e in b['evidence']):
                    sample=dict(query=a,evidence=next(e for e in b['evidence'] if len(e['path'])>1));break
        return out
    def consolidate(path,label,expected):
        a=[]
        for seed in scope['seeds']:a.extend(['--seed',seed])
        out=invoke(path,'consolidate',*a,'--fact',scope['fact']);ops[-1]['label']=label
        check(out['state']==expected,'finite hypothesis state')
        return out
    load(db,initial,'initial')
    ask(db,holdout,'early')
    consolidate(db,'macro0','positive')
    for i,chunk in enumerate(updates):load(db,chunk,'update'+str(i))
    ask(db,[scope],'pre_conflict')
    load(db,bad,'adverse')
    ask(db,[scope],'conflict')
    con=consolidate(db,'macro1','conflicted')
    check(bool(con['counterexamples']),'counterexample retained')
    load(db,correction,'correction')
    ask(db,[scope],'corrected')
    consolidate(db,'macro2','positive')
    archive=folder/'backup.zip';invoke(db,'export',archive)
    restored=folder/'restored.db';invoke(restored,'restore',archive)
    check(p.hashfile(db)==p.hashfile(restored),'byte-exact restored checkpoint')
    ask(restored,holdout,'restored')
    check(answer_hashes['restored']!=answer_hashes['early'],'new real evidence/edges after updates')
    load(restored,tail,'continued')
    ask(restored,holdout,'continued')
    # Separate held-out query batches after all real data committed; no answers loaded.
    ask(restored,sparse,'grouped')
    ask(restored,diverse,'diverse')
    # Same DB, same query outputs, recursive SQL competitor, same CLI instrumentation.
    ask(restored,sparse,'cte_grouped','cte')
    ask(restored,diverse,'cte_diverse','cte')
    check(answer_hashes['grouped']==answer_hashes['cte_grouped'],'BCE/CTE same grouped output')
    check(answer_hashes['diverse']==answer_hashes['cte_diverse'],'BCE/CTE same diverse output')
    args=[]
    for seed in scope['seeds']:args+=['--seed',seed]
    h=invoke(restored,'hypotheses',*args,'--fact',scope['fact'])
    check([x['state'] for x in h['history']]==['positive','conflicted','positive'],'restored macro history')
    check(bool(h['history'][1]['counterexamples']),'restored counterexample')
    partial=invoke(restored,'ask','--seed','urllib.request','--fact','import:os','--limit','1')
    check(partial['status']=='incomplete' and not partial['complete'],'explicit truncated scope')
    stats=invoke(restored,'stats')
    check(stats['inventory']['graph_nodes']==len(oracle.nodes),'full corpus node count')
    check(stats['inventory']['graph_edges']==len(oracle.edges),'full corpus edge count')
    check(stats['inventory']['fact_history_rows']==len(oracle.facts),'full corpus fact history count')
    check(p.identity(restored,True)==mode,'deep final integrity')
    return dict(mode=mode,strategy=strategy,counts=dict(COUNTS-before),operations=ops,answer_hashes=answer_hashes,
                final_logical_sha256=db_digest(restored),db_bytes=restored.stat().st_size,archive_bytes=archive.stat().st_size,
                sample=sample,inventory=stats['inventory'],hypothesis_history=h['history'])

def faults(folder):
    folder.mkdir();db=folder/'fault.db'
    before=COUNTS.copy()
    call(db,'import',save(folder/'initial.json',dict(nodes=['root','leaf'],edges=[['root','leaf']],facts=[fact('leaf','source','ready')])))
    original=db_digest(db);old_hash=p.hashfile(db)
    # First graph and first valid machine succeed logically before second fails.
    import source6
    m=source6.draw('1414')[:2]
    bad=dict(nodes=['extra'],edges=[['leaf','extra']],machines=[dict(node='extra',revision=0,source=m[0]['source']),dict(node='extra',revision=1,source={})])
    call(db,'import',save(folder/'bad.json',bad),good=False)
    check(db_digest(db)==original and p.hashfile(db)==old_hash,'multi-operation rollback including grammar')
    # Stale revision in same packet rolls back the newer revision too.
    call(db,'import',save(folder/'stale.json',dict(facts=[fact('leaf','source','ready',2),fact('leaf','source','ready',1,-1)])),good=False)
    check(db_digest(db)==original,'stale rollback')
    # A real exit during a transaction after graph mutation; enough rows for spill.
    crash=dict(nodes=['n'+str(i) for i in range(750)],facts=[fact('n'+str(i),'source','item') for i in range(750)])
    file=save(folder/'crash.json',crash)
    proc=subprocess.run([sys.executable,str(HERE/'qualify.py'),'--crash',str(db),str(file),'before'],capture_output=True,timeout=60)
    check(proc.returncode==77,'actual precommit child exit')
    journal=P(str(db)+'-journal')
    journal_bytes=journal.stat().st_size if journal.exists() else 0
    check(journal_bytes>0,'hot rollback journal observed')
    recovered=call(db,'ask','--seed','root','--fact','ready')
    check(recovered['status']=='supported' and db_digest(db)==original and not journal.exists(),'rollback recovery on next command')
    # Post-commit exit before response: must observe new state, never blind retry.
    proc=subprocess.run([sys.executable,str(HERE/'qualify.py'),'--crash',str(db),str(file),'after'],capture_output=True,timeout=60)
    check(proc.returncode==78,'actual postcommit child exit')
    post=call(db,'ask','--seed','n749','--fact','item')
    check(post['status']=='supported' and db_digest(db)!=original,'committed result survives exit')
    with p.lock(db):
        call(db,'stats',good=False)
        call(db,'import',save(folder/'locked.json',dict(nodes=['locked'])),good=False)
        check(True,'competing cooperative writer/reader rejected')
    # Successful grammar continuation: genuine old FCR lift path on a small synthetic
    # regression only, NOT real-domain machine conversion.
    g=dict(machines=[dict(node='leaf',revision=0,source=m[0]['source']),dict(node='leaf',revision=1,source=m[1]['source'])])
    out=call(db,'import',save(folder/'machines.json',g))
    check(len(out['machine_results'])==2 and out['deferred_commits']>=3 and out['metrics']['outer_commits']==1,'two grammar mutations one outer commit')
    pred=call(db,'ask','--seed','root','--fact','ready','--word','1','2','3')
    state=m[1]['oracle']['initial']
    for symbol in (1,2,3):state=m[1]['oracle']['transition'][state][symbol]
    check(len(pred['predictions'])==1 and pred['predictions'][0]['state']==state,'exact grammar continuation prediction')
    # Raw read connection sees pre-commit state during a small transaction.
    observed=[]
    def reader():
        with contextlib.closing(p.readonly(db)) as c:
            observed.append(c.execute("select count(*) from facts where fact='unpublished'").fetchone()[0])
    with p.lock(db):
        pilot.atomic_mutation(db,'unified',8192,packet=dict(facts=[fact('leaf','source','unpublished')]),hook=reader)
    check(observed==[0],'concurrent raw reader separate snapshot before publication')
    check(call(db,'ask','--seed','leaf','--fact','unpublished')['status']=='supported','reader after publication')
    check(p.identity(db,True)=='unified','fault final integrity')
    corrupted=folder/'missing-table.db';shutil.copyfile(db,corrupted)
    with contextlib.closing(sqlite3.connect(corrupted)) as c:c.execute('drop table pending');c.commit()
    unchanged=p.hashfile(corrupted)
    call(corrupted,'import',save(folder/'corrupt-packet.json',dict(nodes=['must-not-publish'])),good=False)
    check(p.hashfile(corrupted)==unchanged,'missing schema rejected without implicit repair')
    call(corrupted,'stats',good=False)
    check(p.hashfile(corrupted)==unchanged,'read rejected without implicit repair')
    return dict(counts=dict(COUNTS-before),hot_journal_bytes=journal_bytes,precommit_exit=77,postcommit_exit=78)

def source_check(header,rows):
    root=P(sysconfig.get_path('stdlib'));start=time.perf_counter_ns();cpu=time.process_time_ns()
    matched=0;locators=0
    import ast,tokenize
    for r in rows:
        path=root/r['path']
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=r['sha256']:continue
        matched+=1
        with tokenize.open(path) as f:tree=ast.parse(f.read())
        lines={n.lineno for n in ast.walk(tree) if isinstance(n,(ast.Import,ast.ImportFrom))}
        for line_list in r['imports'].values():
            check(all(x in lines for x in line_list),'source import line locator')
            locators+=len(line_list)
    check(matched==len(rows) or header['python']!=platform.python_version(),'source hashes match same-version host')
    return dict(matched=matched,total=len(rows),occurrences=locators,wall_ns=time.perf_counter_ns()-start,cpu_ns=time.process_time_ns()-cpu,peak_process_rss_bytes=p.rss_bytes())

def main():
    header,rows=read(HERE/'corpus.jsonl')
    source=source_check(header,rows);prepared=prepare(rows)
    with tempfile.TemporaryDirectory(prefix='bce-fcr014-') as d:
        path=P(d);arms=[]
        for mode,strategy in [('classic','staged'),('unified','staged'),('classic','atomic'),('unified','atomic')]:
            arms.append(experiment(path/(mode+'-'+strategy),prepared,mode,strategy))
        for arm in arms[1:]:
            check(arm['final_logical_sha256']==arms[0]['final_logical_sha256'],'matched durable logical state')
            check(arm['answer_hashes']==arms[0]['answer_hashes'],'matched task answers')
        adverse=faults(path/'faults')
    return dict(schema='FCR014-1',temp_root=str(P(tempfile.gettempdir()).name),python=platform.python_version(),sqlite=sqlite3.sqlite_version,platform=platform.platform(),
        corpus=dict(header=header,sha256=p.hashfile(HERE/'corpus.jsonl'),modules=len(rows),facts=sum(len(r['imports']) for r in rows),
                    edges=sum(t in {x['module'] for x in rows} for r in rows for t in r['imports']),source_verification=source),
        workload=dict(initial_facts=len(prepared[0]['facts']),updates=[len(x['facts']) for x in prepared[1]],continuation_facts=len(prepared[2]['facts']),
                      grouped_queries=len(prepared[3]),diverse_queries=len(prepared[4]),holdout_queries=len(prepared[5]),scope=prepared[6]),
        checks=sum(COUNTS.values()),check_categories=dict(COUNTS),arms=arms,faults=adverse,
        harness_peak_process_rss_bytes=p.rss_bytes(),harness_cpu_ns=time.process_time_ns())
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--crash':
        path=P(sys.argv[2]);payload=p.jsonfile(sys.argv[3])
        with p.lock(path):
            pilot.atomic_mutation(path,'unified',8192,packet=payload,hook=(lambda:os._exit(77)) if sys.argv[4]=='before' else None)
            os._exit(78)
    else:print(json.dumps(main(),separators=(',',':')))
