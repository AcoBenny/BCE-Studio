"""Fresh E2E qualification. Referee constructs expectations; child receives
only command stream, never expected answers or oracle labels."""
import prototype as p
import source6,random,collections,subprocess,tempfile,pathlib,os,sys,json,time,tracemalloc,resource,sqlite3
f=p.f;checks=0
def ok(x):
    global checks
    if not x:raise AssertionError(checks)
    checks+=1
def io():
    try:return {k:int(v) for k,v in (line.split(':') for line in pathlib.Path('/proc/self/io').read_text().splitlines())}
    except OSError:return {}
class Oracle:
    def __init__(self):
        self.nodes=set();self.edges=set();self.facts=set();self.machines={};self.hist=[];self.hyp={};self.state=dict(n=0,library='',pending={})
    def graph(self,cmd):
        self.nodes.update(cmd.get('nodes',[]));self.edges.update(map(tuple,cmd.get('edges',[])));self.edges.difference_update(map(tuple,cmd.get('remove_edges',[])));self.facts.update(map(tuple,cmd.get('facts',[])))
    def learn(self,cmd,truth,arm):
        task=dict(q=truth['initial'],cols=list(map(list,zip(*truth['transition']))))
        ans=f.train(dict(arm=arm,machine=task,state=self.state,revision=f.sha(self.state)));self.state=ans['state']
        self.machines[cmd['node']]=(cmd['revision'],f.sha(cmd['source']),truth)
        self.hist.append([cmd['node'],cmd['revision'],f.sha(cmd['source']),ans['code'].upper()])
        return dict(code=ans['code'],state=f.sha(self.state))
    def query(self,cmd):
        # Independent simple scan of edge list; seeds+neighbors ordered to match
        # explicit incomplete traversal contract; no source evaluator reuse.
        queue=list(sorted(set(cmd['seeds'])));seen=set(queue);reach=[];limit=cmd.get('limit',100000)
        while queue and len(reach)<limit:
            a=queue.pop(0);reach.append(a)
            for x,b in sorted(self.edges):
                if x==a and b not in seen:seen.add(b);queue.append(b)
        rr=set(reach);latest={}
        for n,s,k,r,v in self.facts:latest[n,s,k]=max(r,latest.get((n,s,k),-1))
        facts=sorted([list(x) for x in self.facts if x[0] in rr and x[3]==latest[x[:3]] and (cmd.get('fact') is None or x[2]==cmd['fact'])])
        contradictions=sorted(k for k in {v[2] for v in facts} if {v[4] for v in facts if v[2]==k}=={-1,1})
        pred=[]
        if 'word' in cmd:
            for n in sorted(rr):
                if n not in self.machines:continue
                rev,sha,truth=self.machines[n];q=truth['initial']
                for a in cmd['word']:q=truth['transition'][q][a]
                pred.append([n,rev,sha,q])
        return dict(complete=not queue,reachable=sorted(rr),evidence=facts,contradictions=contradictions,predictions=pred)
    def consolidate(self,cmd):
        scope=p.digest(dict(seeds=sorted(set(cmd['seeds'])),fact=cmd['fact']))
        rows=self.query(cmd)['evidence'];h=p.digest(rows);signs={v[4] for v in rows}
        state='conflicted' if signs=={-1,1} else ('positive' if signs=={1} else 'negative') if len({(v[0],v[1]) for v in rows})>=2 else 'unknown'
        hist=self.hyp.setdefault(scope,[]);prev=hist[-1] if hist else None
        if prev and prev['evidence_hash']==h and prev['state']==state:return dict(scope=scope,version=prev['version'],state=state,counterexamples=[],reused=True)
        counter=[v for v in rows if v[4]==(-1 if prev['state']=='positive' else 1)] if prev and prev['state'] in ('positive','negative') else []
        version=len(hist);hist.append(dict(version=version,state=state,evidence_hash=h,evidence=rows,counterexamples=counter))
        return dict(scope=scope,version=version,state=state,counterexamples=counter,reused=False)
    def history(self,cmd):
        n=cmd['node'];return dict(facts=sorted([list(x) for x in self.facts if x[0]==n]),machines=sorted(x for x in self.hist if x[0]==n))
    def hypotheses(self,cmd):return dict(history=self.hyp.get(p.digest(dict(seeds=sorted(set(cmd['seeds'])),fact=cmd['fact'])),[]))
def fixture(name):
    rng=random.Random(121201 if name=='read-heavy' else 121202)
    # Source generator distinct from prior seeds; choose new related or noisy columns.
    draw=source6.draw(('f012' if name=='read-heavy' else 'a012')*16)
    draw=draw[:32] if name=='read-heavy' else draw[96:]
    cmds=[];truths={}
    edges=[[i,i+1] for i in range(47)]+[[0,2],[1,3],[3,0],[47,0]]+[[i,i+1] for i in range(48,63)]+[[63,48]]
    facts=[[i,'sensor-'+str(i),'availability',0,1] for i in range(48)]
    facts+=[[9,'r1','rare',0,1],[9,'r2','rare',0,-1],[49,'isolated','rare',0,1]]
    cmds.append(dict(op='graph',nodes=list(range(64)),edges=edges,facts=facts))
    cmds.append(dict(op='consolidate',seeds=[0,2],fact='availability'))
    cmds.append(dict(op='consolidate',seeds=[0,2],fact='availability'))
    for i,x in enumerate(draw):
        n=i%24
        cmd=dict(op='learn',node=n,revision=i//24,source=x['source'])
        truths[len(cmds)]=x['oracle'];cmds.append(cmd)
        # Evaluation words separate RNG, not learner inputs. Exact word execution.
        word=[rng.randrange(4) for _ in range(1+i%5)]
        if i==4:
            cmds.append(dict(op='graph',facts=[[2,'sensor-2','availability',1,-1]]))
            cmds.append(dict(op='consolidate',seeds=[0,2],fact='availability'))
        if i==11:
            cmds.append(dict(op='graph',facts=[[2,'sensor-2','availability',2,1]]))
            cmds.append(dict(op='consolidate',seeds=[0,2],fact='availability'))
        if name=='update-heavy' and i%3==0:
            cmds.append(dict(op='graph',edges=[[20,48]] if i%2==0 else [],remove_edges=[[20,48]] if i%2 else [],facts=[[i%40,'revision','dynamic',i,1 if i%2 else -1]]))
        for j in range(4 if name=='read-heavy' else 2):
            q=dict(op='query',seeds=[0,2] if name=='read-heavy' else [i%24,48] if j%2 else [0],word=word)
            if j%2==0:q['fact']='rare'
            cmds.append(q)
        if i%7==0:cmds.append(dict(op='query',seeds=[0,2],limit=3,word=word))
        if i==15:split=len(cmds)
    cmds.extend([dict(op='query',seeds=[0,2],limit=0),dict(op='history',node=2),dict(op='history',node=0),dict(op='hypotheses',seeds=[0,2],fact='availability'),dict(op='compact'),dict(op='query',seeds=[0,2],word=[3,2,1,0,3])])
    return cmds,truths,split
def worker(path,mode,budget):
    # No expectations supplied. Receive one command at a time; no lookahead.
    start=time.perf_counter_ns();io0=io();tracemalloc.start();db=p.Prototype(path,mode,budget)
    outputs=[]
    for line in sys.stdin:
        obj=json.loads(line);outputs.append(db.execute(obj))
    _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    # Readback state separately, outside operational timing/trace.
    work=time.perf_counter_ns()-start;stats=db.stats();state=f.sha(db.state())
    audit=db.execute(dict(op='audit',after=0,limit=100))['events']
    audit_ok=all(p.digest(b)==h for _,_,h,b in audit)
    db.close();io1=io()
    return dict(outputs=outputs,stats=stats,state=state,audit_ok=audit_ok,audit_count=len(audit),wall_ns=work,python_traced_peak=peak,rss_peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,io_delta={k:io1[k]-io0[k] for k in io0})
def qualify(name,mode,budget,cmds,truths,split):
    o=Oracle();expected=[];states={}
    for i,cmd in enumerate(cmds):
        op=cmd['op']
        if op=='graph':o.graph(cmd);expected.append(None)
        elif op=='learn':expected.append(o.learn(cmd,truths[i],'recursive' if mode=='unified' else 'canonical'))
        elif op=='query':expected.append(o.query(cmd))
        elif op=='consolidate':expected.append(o.consolidate(cmd))
        elif op=='history':expected.append(o.history(cmd))
        elif op=='hypotheses':expected.append(o.hypotheses(cmd))
        else:expected.append(None)
        if i+1 in (split,len(cmds)):states[i+1]=f.sha(o.state)
    phases=[];offset=0
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        path=pathlib.Path(tmp)/'knowledge.db'
        for part in (cmds[:split],cmds[split:]):
            result=subprocess.run([sys.executable,__file__,'--child',str(path),mode,str(budget)],input=''.join(json.dumps(x,separators=(',',':'))+'\n' for x in part),text=True,capture_output=True,check=True)
            data=json.loads(result.stdout);ok(len(data['outputs'])==len(part));ok(data['audit_ok'])
            for j,(cmd,actual) in enumerate(zip(part,data['outputs'])):
                exp=expected[offset+j]
                if cmd['op']=='learn':ok(actual['code']==exp['code']);ok(actual['source_hash']==f.sha(cmd['source']))
                elif exp is not None:ok(actual==exp)
                else:ok(actual['ok'])
            offset+=len(part);ok(data['state']==states[offset]);del data['outputs'];phases.append(data)
        # New process already verified phase two. Persistent file bytes include source JSON and provenance.
        final=path.stat().st_size;allocated=path.stat().st_blocks*512
    merged=collections.Counter()
    maxfields={'peak_durable_bytes','peak_allocated_bytes','packed_payload_peak','reach_cache_payload_peak','frontier_peak','visited_peak'}
    for phase in phases:
        for k,v in phase['stats']['metrics'].items():merged[k]=max(merged[k],v) if k in maxfields else merged[k]+v
    return dict(scenario=name,mode=mode,budget=budget,commands=len(cmds),learns=len(truths),query_commands=sum(x['op']=='query' for x in cmds),
                final_disk=final,final_allocated=allocated,phases=phases,metrics=dict(merged),pending=phases[-1]['stats']['pending'],definitions=phases[-1]['stats']['definitions'])
def faults():
    rows=[]
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        db=p.Prototype(pathlib.Path(tmp)/'fault.db')
        db.execute(dict(op='graph',nodes=[0,1,2],edges=[[0,1]],facts=[[1,'s','f',2,1]]))
        before=db.query(dict(seeds=[0]));audit_count=len(db.execute(dict(op='audit'))['events'])
        bad=[dict(op='graph',nodes=[3],facts=[[1,'s','f',1,-1]]),
             dict(op='graph',edges=[[0,99]]),
             dict(op='learn',node=0,revision=0,source={}),
             dict(op='query',seeds=[99]),
             dict(op='query',seeds=[0],word=[4])]
        for cmd in bad:
            try:db.execute(cmd);rejected=False
            except (ValueError,TypeError,KeyError,sqlite3.Error):rejected=True
            ok(rejected);ok(db.query(dict(seeds=[0]))==before)
            ok(len(db.execute(dict(op='audit'))['events'])==audit_count)
            rows.append(dict(op=cmd['op'],rejected=rejected))
        ok(db.sql('select 1 from nodes where id=3').fetchone() is None)
        db.execute(dict(op='graph',edges=[[1,2]]));ok(db.query(dict(seeds=[0]))['reachable']==[0,1,2])
        db.execute(dict(op='graph',remove_edges=[[1,2]]));ok(db.query(dict(seeds=[0]))['reachable']==[0,1])
        db.close()
    return rows
def run():
    rows=[]
    for name in ('read-heavy','update-heavy'):
        cmds,truths,split=fixture(name)
        for mode,budget in [('classic',2048),('unified',2048),('unified',128)]:
            start=checks;r=qualify(name,mode,budget,cmds,truths,split);r['checks']=checks-start;rows.append(r)
    faults_rows=faults()
    return dict(checks=checks,rows=rows,faults=faults_rows,limitations=[
        'Fresh authored sources and graph commands, held evaluation word queries separate from learning commands; worker receives no expected outcomes. Not blind or independent source qualification.',
        'Classical comparator uses same SQLite schema, flat canonical grammar, shared multi-source BFS and node evidence lookup. Unified uses recursive grammar, repeat-scope reach cache and count-based posting route plus packed vs disk pending. Both share scoped hypothesis logic; no proof of algorithmic novelty.',
        'SQLite authoritative transaction, sources and full graph/evidence events retained, reach cache volatile. Hypothesis macro is finite-scope evidence unanimity, not universal prediction. FCR promotes exact normal forms, not unrestricted grammar correction.',
        'Tracemalloc includes outputs and input; RSS process only, /proc I/O includes filesystem and report overhead, SQLite native/OS page cache not covered; VACUUM temporary file peak not measured. No equal total RAM or physical SSD proof. No true interruption, concurrency, native Windows, independent source review, inference or Stable.'])
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--child':print(json.dumps(worker(sys.argv[2],sys.argv[3],int(sys.argv[4])),separators=(',',':')))
    else:print(json.dumps(run(),separators=(',',':')))
