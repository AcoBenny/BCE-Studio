"""Fresh workload, isolated process accounting and fail-closed fault probes."""
import experiment as e
import subprocess, sys, json, os, resource, time, tempfile, pathlib, random
def io():
    return {k:int(v) for k,v in (line.split(':') for line in pathlib.Path('/proc/self/io').read_text().splitlines())}
def child():
    x=json.load(sys.stdin);before=io();rss0=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;start=time.perf_counter_ns()
    row=e.trial(x['tasks'],x['ref'],'recursive',x['mode'],16,'late-recurrence')
    after=io();rss1=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return dict(row=row,checks=e.checks,io_delta={k:after[k]-before[k] for k in before},start_peak_rss_KiB=rss0,end_peak_rss_KiB=rss1,wall_ns=time.perf_counter_ns()-start)
def make_tasks():
    rng=random.Random(784);bases=[rng.sample(range(8),8) for _ in range(8)]
    tasks=[]
    for n in range(112):
        cols=[rng.sample(range(8),8)]
        for j in range(3):
            if 24<=n<76:cols.append(rng.sample(range(8),8))
            else:
                k=(n+j)%8;a=rng.randrange(8);cols.append([v^a if k%2==0 else (v+a)%8 for v in bases[k]])
        tasks.append(dict(q=rng.randrange(8),cols=cols))
    return tasks
def faults():
    rows=[]
    for mode in ('json','raw','zlib','adaptive'):
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            p=pathlib.Path(tmp);s=e.JournalStore(p,mode,e.Counter(),16)
            for task in make_tasks()[:5]:s.step(task,'recursive')
            s.compact();s.step(make_tasks()[5],'recursive')
            original=s.log.read_bytes()
            for label,damaged in [('partial_tail',original+b'\x08\x00'),('crc_corruption',original[:-1]+bytes([original[-1]^1]))]:
                s.log.write_bytes(damaged)
                try:e.JournalStore(p,mode,e.Counter(),16);rejected=False
                except ValueError:rejected=True
                e.ok(rejected);rows.append(dict(mode=mode,fault=label,rejected=rejected))
            s.log.write_bytes(original);r=e.JournalStore(p,mode,e.Counter(),16)
            e.ok(e.sha(r.state())==e.sha(s.state()));rows.append(dict(mode=mode,restored_after_original_tail=True))
    return rows
def main():
    tasks=make_tasks();ref=e.ref_results(tasks,'recursive');rows=[]
    for mode in ('json','raw','zlib','adaptive','sqlite'):
        r=subprocess.run([sys.executable,__file__,'--child'],input=json.dumps(dict(tasks=tasks,ref=ref,mode=mode)),text=True,capture_output=True,check=True)
        rows.append(json.loads(r.stdout))
    f=faults()
    return dict(checks=sum(r['checks'] for r in rows)+e.checks,rows=rows,faults=f,limitations='Fresh late-recurrence authored flow. Per-process RSS includes interpreter and imported modules/input, not kernel page cache; /proc/self/io task counters include qualification scans and measurement overhead and are not physical SSD telemetry. Concurrent processes not measured. Faults deliberately fail closed, do not salvage partial journal. Timing descriptive.')
if __name__=='__main__':print(json.dumps(child() if '--child' in sys.argv else main(),separators=(',',':')))
