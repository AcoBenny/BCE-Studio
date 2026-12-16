from env6 import ARMS,HERE,worker,check,sha,dump,Path
import time,resource,tempfile,subprocess,sys,secrets,os,json


def save(name,data):
    with Path(name+'.json').open('xb') as f:
        f.write(dump(data))
        f.flush()
        os.fsync(f.fileno())


def child(role,p,log):
    b = dump(p)
    check(len(b)<=4194304,'IPC')
    t = time.perf_counter_ns()
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([sys.executable,'-BS',str(HERE/(role+'.py'))],cwd=d,env={},
                           timeout=25,check=True,input=b,stdout=subprocess.PIPE)
    v,m = json.loads(r.stdout)
    log.append([time.perf_counter_ns()-t,m['ns'],m['peak_KiB'],m['cpu_s'],len(b),len(r.stdout)])
    return v


def campaign():
    start = time.perf_counter()
    salt,seed = secrets.token_hex(32),secrets.token_hex(32)
    logs = {k:[] for k in ('common',*ARMS)}
    tasks = child('source6',seed,logs['common'])
    seal = sha(['FCR006',salt,seed,tasks])
    save('seal',dict(commitment=seal,code={p.name:sha(p.read_text()) for p in HERE.glob('*.py')}))
    states = {a:dict(n=0,library='',pending={}) for a in ARMS}
    reports = {a:[] for a in ARMS}
    bindings = []
    for i,task in enumerate(tasks):
        s = task['source']
        r = child('lift6',dict(source=s,digest=sha(s)),logs['common'])
        check(sha(s)==r['source'],'binding')
        machine = dict(q=r['q'],cols=r['cols'])
        bindings.append([r['source'],r['proof'],sha(machine)])
        k = i%len(ARMS)
        for a in ARMS[k:]+ARMS[:k]:
            prev = states[a]
            ret = child('learn6',dict(arm=a,machine=machine,state=prev,revision=sha(prev)),logs[a])
            state = ret['state']
            check(state['library'].startswith(prev['library']) and state['n']==i+1,'append')
            states[a] = state
            reports[a].append([ret['code'],len(prev['library'])//6,len(state['library'])//6,
                               len(dump(state)),ret['nodes'],ret['hypotheses']])
    check(len(set(x[0] for x in bindings))==128,'unique')
    hashes = {}
    for a in ARMS:
        item = dict(rows=reports[a],library=states[a]['library'],pending=states[a]['pending'])
        hashes[a] = sha(item)
        save(a,item)
    save('bindings',bindings)
    save('freeze',dict(arms=hashes,bindings=sha(bindings),seal=seal))
    check(sha(['FCR006',salt,seed,tasks])==seal,'opening')
    save('opening',dict(seed=seed,salt=salt))
    for a in ARMS:
        item = json.loads(Path(a+'.json').read_bytes())
        check(sha(item)==hashes[a],'changed')
        archive = dict(arm=a,library=item['library'],codes=[row[0] for row in item['rows']])
        replay = child('replay6',dict(archive=archive,revision=sha(archive)),logs[a])
        causal = a=='recursive'
        gold = child('score6',dict(tasks=tasks,commit=sha(tasks),rows=replay['results'],causal=causal),logs['common'])
        save('score_'+a,dict(setup=replay['setup'],timing=[v[-2:] for v in replay['results']],
                             truth=sha([v[0] for v in gold]),controls=sha([v[1] for v in gold]) if causal else None))
    usage = [resource.getrusage(k) for k in (resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN)]
    save('cost',dict(roles=logs,wall=time.perf_counter()-start,
                      cpu=[u.ru_utime+u.ru_stime for u in usage],rss=[u.ru_maxrss for u in usage],
                      blocks=[[u.ru_inblock,u.ru_oublock] for u in usage]))

if __name__=='__main__':
    campaign()
