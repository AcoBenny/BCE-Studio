"""Fresh locality-positive source stream and fail-closed disk-store controls."""
import experiment9 as d
import custodian,audit
import random,json,sys,subprocess,tempfile,pathlib,time
e=d.e
def make():
    rng=random.Random(90919);cols=[list(range(1,8))+[0]]+[rng.sample(range(8),8) for _ in range(3)]
    tasks=[];start=time.perf_counter_ns()
    for i in range(64):
        o=dict(alphabet=list('uvwx'),outputs=['k'+str(j) for j in range(8)],initial=rng.randrange(8),transition=list(map(list,zip(*cols))),output_map=['k'+str(j) for j in range(8)])
        base=custodian.compile_fixture(o,rng)
        if i%3==2:
            pre=audit.expand(base,'PRE');post=audit.expand(pre['core'],'POST')
            s=dict(schema='BOTH',core=post['core'],left=pre['matrix'],right=post['matrix'])
        else:s=audit.expand(base,('PRE','POST')[i%3])
        digest=e.sha(s);r=d.lift6.extract(dict(source=s,digest=digest))
        e.ok(r['source']==digest);e.ok(r['q']==o['initial']);e.ok(r['cols']==cols)
        tasks.append(dict(q=r['q'],cols=r['cols']))
    return tasks,time.perf_counter_ns()-start
def faults(tasks):
    out=[]
    for mode in ('disk-direct','disk-adaptive'):
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            p=pathlib.Path(tmp);s=d.DiskStore(p,mode,d.Counter(),16)
            for task in tasks[:8]:s.step(task,'recursive')
            s.compact()
            for task in tasks[8:11]:s.step(task,'recursive')
            before=e.sha(s.state());s.close()
            # Derived index is not authoritative, deletion and arbitrary overwrite recover.
            (p/'index').unlink();r=d.DiskStore(p,mode,d.Counter(),16);e.ok(e.sha(r.state())==before);r.close()
            (p/'index').write_bytes(b'bad derived index');r=d.DiskStore(p,mode,d.Counter(),16);e.ok(e.sha(r.state())==before);r.close()
            for name in ('snapshot','journal'):
                path=p/name;b=path.read_bytes()
                for label,bad in [('crc',b[:-1]+bytes([b[-1]^1])),('partial',b[:-1])]:
                    path.write_bytes(bad)
                    try:r=d.DiskStore(p,mode,d.Counter(),16);r.close();reject=False
                    except ValueError:reject=True
                    e.ok(reject);out.append(dict(mode=mode,file=name,fault=label,rejected=reject))
                path.write_bytes(b)
            r=d.DiskStore(p,mode,d.Counter(),16);e.ok(e.sha(r.state())==before);r.close()
            out.append(dict(mode=mode,derived_index_deleted_or_corrupted_rebuilt=True,original_restored=True))
    return out
def run():
    tasks,ns=make();ref=e.ref_results(tasks,'recursive');rows=[]
    for mode in ('disk-direct','disk-adaptive','raw','sqlite','json'):
        r=subprocess.run([sys.executable,d.__file__,'--child'],input=json.dumps(dict(tasks=tasks,ref=ref,mode=mode,scenario='local-repeat')),text=True,capture_output=True,check=True)
        rows.append(json.loads(r.stdout))
    f=faults(tasks)
    return dict(checks=e.checks+sum(r['checks'] for r in rows),source_count=64,lift_ns=ns,task_sha=e.sha(tasks),rows=rows,faults=f,limitations='Designed repeated same-context columns, favorable cache locality but no promotion pressure. Faults simulated by corrupting files after close; fail closed, not power-loss recovery. Source generator same author, not blind.')
if __name__=='__main__':print(json.dumps(run(),separators=(',',':')))
