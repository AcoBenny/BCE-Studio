"""Matched native transport benchmark; actual executable required, no fallback."""
import argparse, hashlib, json, statistics, tempfile, time
from pathlib import Path
from prepare_r1 import build
build()
from adapter_r1 import NativeRuntime, check_snapshot, S, B

def trial(exe,db,grouped):
    runtime=NativeRuntime(exe,db,S.SC);facts=[S.clean_fact(['edge',f'n{i}','end']) for i in range(32)]
    items=[(b,S.digest(b)) for b in facts];cells={k:b for b,k in items};goals=[['edge',f'n{i}','end'] for i in range(12)]
    start=time.perf_counter()
    if grouped:runtime.add_many(items)
    else:
        for b,k in items:
            if runtime.add(b)!=k:raise ValueError('identity')
    add_ms=(time.perf_counter()-start)*1000
    if B.read_cells(db,S.SC)!=cells:raise ValueError('readback mismatch')
    check_snapshot(exe,db,S.SC)
    requests=[{'op':'query','goal':g,'budget':20000,'learn':False,'route':'auto','trace':False} for g in goals]
    t=time.perf_counter();rows=runtime.request_many(requests) if grouped else [runtime.request(r) for r in requests]
    for row,g in zip(rows,goals):
        B.verify(row,g,cells)
        if row['status']!='OK' or row['matches']!=[g]:raise ValueError('exact query mismatch')
    query_ms=(time.perf_counter()-t)*1000
    return {'mode':'grouped' if grouped else 'single','add_ms':add_ms,'query_ms':query_ms,'verified_total_ms':(time.perf_counter()-start)*1000,'command_count':runtime.calls,'worker_sessions':3 if grouped else 45,'matches':[row['matches'] for row in rows],'snapshot':cells}

def main():
    p=argparse.ArgumentParser();p.add_argument('--exe',type=Path,required=True);a=p.parse_args();exe=a.exe.resolve()
    if not exe.is_file():raise ValueError('Native executable missing')
    out=[]
    with tempfile.TemporaryDirectory() as td:
        for repeat in range(3):
            pair=[]
            for grouped in ([False,True] if repeat%2==0 else [True,False]):
                row=trial(exe,Path(td)/f'{repeat}-{grouped}.db',grouped);pair.append(row);print('BCE022_R1_BENCH_ROW '+json.dumps({'repeat':repeat,**row},sort_keys=True),flush=True)
            if pair[0]['matches']!=pair[1]['matches'] or pair[0]['snapshot']!=pair[1]['snapshot']:raise ValueError('paired mismatch')
            out.extend(pair)
    summary={m:{k:statistics.median(x[k] for x in out if x['mode']==m) for k in ('add_ms','query_ms','verified_total_ms')} for m in ('single','grouped')}
    print('BCE022_R1_BENCH '+json.dumps({'exe_sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'pairs':3,'parity':'PASS','median_ms':summary,'scope':'Same native binary, 32 adds, 12 verified queries, final snapshot; no cross-host or general speed claim'},sort_keys=True),flush=True)
if __name__=='__main__':main()
