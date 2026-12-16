from common import check, dump, sha, Path, time, sys, resource
import subprocess, secrets, tempfile, json, os

HERE = Path(__file__).resolve().parent
ROLES = ['generate','discover','runtime','judge']


def call(role,packet,metrics):
    check(role in ROLES)
    b = dump(packet)
    t = time.perf_counter_ns()
    with tempfile.TemporaryDirectory() as d:
        proc = subprocess.run([sys.executable,'-BS',str(HERE/(role+'.py'))],input=b,
            stdout=subprocess.PIPE,cwd=d,env={},timeout=30,check=True)
    data,stat = json.loads(proc.stdout)
    metrics.append(dict(role=role,wall_ns=time.perf_counter_ns()-t,read=len(b),written=len(proc.stdout),**stat))
    return data


def write(path,p):
    with Path(path).open('xb') as f:
        f.write(dump(p))
        f.flush()
        os.fsync(f.fileno())


def campaign(seed,salt):
    start = time.perf_counter()
    metrics = []
    tasks = call('generate',seed,metrics)
    seal = sha(['FCR005',salt,seed,tasks])
    write('seal.json',dict(commitment=seal,code={p.name:sha(p.read_text()) for p in HERE.glob('*.py')}))
    reports = []
    for view in range(3):
        bank = []
        for i,task in enumerate(tasks):
            s = task['views'][view]
            active = bank if i>=2 else []
            packet = dict(source=s,digest=sha(s),bank=active,revision=sha(active))
            r = call('discover',packet,metrics)
            check(r['binding']==sha(s) and r['revision']==sha(active),'identity')
            reports.append(r)
            if i<2:
                # Decode only the donor packed T. No teacher, oracle or judge feedback.
                b = bytes.fromhex(r['programs']['T'])
                check(len(b)==14 and b[:1]==b'T','donor')
                n = int.from_bytes(b[1:],'little')>>3
                bank.extend([[(n>>(3*(4*j+a)))&7 for j in range(8)] for a in range(4)])
        write('bank%d.json'%view,bank)
    check(len({r['binding'] for r in reports})==30,'source collision')
    write('frozen.json',reports)
    root = sha(reports)
    write('lock.json',dict(frozen=root,seal=seal))
    check(sha(json.loads(Path('frozen.json').read_bytes()))==root and sha(['FCR005',salt,seed,tasks])==seal)
    write('opening.json',dict(seed=seed,salt=salt))
    results = []
    for k,r in enumerate(reports):
        view,i = divmod(k,10)
        task = tasks[i]
        bank = json.loads(Path('bank%d.json'%view).read_bytes()) if i>=2 else []
        check(r['programs']==reports[i]['programs'],'topology divergence')
        replay = call('runtime',dict(bank=bank,revision=r['revision'],programs=r['programs'],order=k),metrics)
        result = call('judge',dict(source=task['views'][view],oracle=task['oracle'],
                      report=r,frozen=sha(r),replay=replay),metrics)
        results.append(dict(kind=task['kind'],**result))
    usage = [resource.getrusage(k) for k in (resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN)]
    write('receipt.json',dict(status='NOT_BLIND/INDEPENDENT_HOLD',frozen=root,results=results,
          metrics=metrics,wall_s=time.perf_counter()-start,cpu_s=[u.ru_utime+u.ru_stime for u in usage],
          peak_KiB=[u.ru_maxrss for u in usage],io_blocks=[[u.ru_inblock,u.ru_oublock] for u in usage]))

if __name__=='__main__':
    campaign(secrets.token_hex(32),secrets.token_hex(32))
