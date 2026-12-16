"""One fixed public development campaign. No blind admission path."""
import json, sys, tempfile, subprocess, time, resource, shutil
from pathlib import Path
from audit import (OLD, sha, data, check, digest, fixtures, reference, continuity,
                   commitment, inspect_freeze, custodian)
from codec import decode, play
from compare_baselines import learn, pred

HERE = Path(__file__).resolve().parent
WORDS = list(custodian.words(range(4)))


def child(script, args, stdin=b''):
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        work = root/'run'
        work.mkdir()
        shutil.copy(HERE/'codec.py', work)
        if script=='lift.py':
            shutil.copy(HERE/script, work)
            (root/OLD.name).mkdir()
            for f in ('wir.py','compiler.py'):
                shutil.copy(OLD/f, root/OLD.name)
        return subprocess.run([sys.executable,'-BS',script,*args], cwd=work, input=stdin,
                              stdout=subprocess.PIPE,check=True,timeout=10,env={}).stdout


def publish(store, report, machine, source):
    c = source['core']
    rev = sha(['v1',c['alphabet'],c['outputs'],*machine])
    check(rev==report['semantic'] and sha(source)==report['source'],'binding')
    raw = bytes.fromhex(report['programs'][report['selected']])
    check(decode(raw)==machine,'false program')
    path = store/rev
    hit = path.exists()
    if hit:
        check(path.read_bytes()==raw,'stale payload')
    else:
        with path.open('xb') as f:
            f.write(raw)
    return hit


def prefix(machine):
    # A complete breadth-first frontier. One edge per nonempty word.
    q,t = machine
    out = bytearray([q])
    for i in range(341):
        out.extend(t[out[i]])
    return bytes(out)


def evaluate(n,s,o,r,store):
    machine, controls = reference(s,o)
    q,t = machine
    reached = {q}
    for _ in range(8):
        reached |= {x for i in reached for x in t[i]}
    check(len(reached)==8,'closure')
    gold = bytes(o['outputs'].index(custodian.oracle_eval(o,w)) for w in custodian.words(o['alphabet']))
    check(len(gold)==1365,'domain')
    sizes, timings = {}, {}
    for key,h in r['programs'].items():
        raw = bytes.fromhex(h)
        check(decode(raw)==machine and key==chr(raw[0]), 'candidate')
        start = time.perf_counter_ns()
        actual = child('codec.py',[h,digest(raw)])
        timings[key] = time.perf_counter_ns()-start
        check(actual==gold,'replay')
        sizes[key] = len(raw)
    check(sizes[r['selected']]==min(sizes.values()),'selection')
    hit = publish(store,r,machine,s)
    prefix_times = []
    for arm in ('direct','store'):
        start = time.perf_counter_ns()
        active = machine if arm=='direct' else decode((store/r['semantic']).read_bytes())
        replay = prefix(active)
        prefix_times.append(time.perf_counter_ns()-start)
        check(replay==gold,'prefix')
    # Independent from compact decoder. Direct array and observation-only B.
    def direct(w):
        i = q
        for a in w:
            i = t[i][a]
        return i
    start = time.perf_counter_ns()
    full = bytes(map(direct,WORDS))
    dt = time.perf_counter_ns()-start
    check(full==gold,'direct')
    start = time.perf_counter_ns()
    observations = [(w,direct(w)) for w in WORDS[:85]]
    init,tr,conflict = learn(observations)
    check(not conflict,'obs conflict')
    out = [pred(init,tr,w) for w in WORDS]
    bt = time.perf_counter_ns()-start
    # Matched warm evaluation for all codecs including P and T.
    warm = {}
    for key,h in r['programs'].items():
        start = time.perf_counter_ns()
        prog = decode(bytes.fromhex(h))
        result = bytes(play(prog,w) for w in WORDS)
        warm[key] = time.perf_counter_ns()-start
        check(result==gold,'warm')
    return dict(name=n,source_bytes=len(data(s)),reused=hit,bytes=sizes,controls=sha(controls),
                controls_pass=len(controls),gold=digest(gold),words=len(gold),long=len(gold[85:]),
                prefix_ns=prefix_times,direct_ns=dt,child_ns=timings,warm_ns=warm,B_total_ns=bt,
                B_correct=sum(x==y for x,y in zip(out,gold)),B_unknown=out.count(None),
                B_long=sum(x==y for x,y in zip(out[85:],gold[85:]))), (t,gold)


def main():
    start = time.perf_counter()
    inherited = continuity()
    cases = list(fixtures())
    check(len({sha(s) for _,s,_ in cases})==24,'duplicates')
    salt = bytes(range(32))  # deliberately public rehearsal
    packet = [[n,sha(s),sha(o)] for n,s,o in cases]
    seal = commitment(packet,salt)
    reports = {}
    t0 = time.perf_counter()
    for n,s,_ in cases:
        reports[n] = json.loads(child('lift.py',[sha(s)],data(s)))
    extraction = time.perf_counter()-t0
    frozen = sha(reports)
    with Path('frozen.json').open('xb') as f:
        f.write(data(reports))
    status = inspect_freeze(packet,salt,seal,frozen,json.loads(Path('frozen.json').read_bytes()))
    results, base, pairs = [], {}, {}
    with tempfile.TemporaryDirectory() as d:
        store = Path(d)
        for n,s,o in cases:
            row, ref = evaluate(n,s,o,reports[n],store)
            results.append(row)
            key = n.split('_')[0]
            check(base.setdefault(key,ref)==ref,'symmetry')
        unique = sum(p.stat().st_size for p in store.iterdir())
        blocks = sum(p.stat().st_blocks*512 for p in store.iterdir())
    for family in ('LUT','STRUCT','CYCLE'):
        a,x = base[family+'A']
        b,y = base[family+'B']
        transitions = sum(i!=j for u,v in zip(a,b) for i,j in zip(u,v))
        words = sum(i!=j for i,j in zip(x[85:],y[85:]))
        check(transitions>=8 and words>=256,'pair diversity')
        pairs[family] = [transitions, words]
    own, kids = [resource.getrusage(k) for k in (resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN)]
    summary = dict(inherited=inherited,public_seal=seal,frozen=frozen,status=status,
                   pairs=pairs,unique_bytes=unique,allocated_payload_blocks_bytes=blocks,
                   extraction_s=extraction,wall_s=time.perf_counter()-start,
                   cpu_s=[v.ru_utime+v.ru_stime for v in (own,kids)],
                   peak_KiB_separate=[v.ru_maxrss for v in (own,kids)],results=results)
    with Path('receipt.json').open('xb') as f:
        f.write(data(summary))


if __name__=='__main__':
    main()
