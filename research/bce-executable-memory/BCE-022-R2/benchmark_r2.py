"""Paired same-binary comparison at real occupancy levels. No retries or result substitution."""
import argparse,hashlib,json,statistics,tempfile,time
from pathlib import Path
from prepare_r2 import build
build()
from adapter_r2 import NativeRuntime,S,B,Hold,check_snapshot
from native_checks import require,facts,snap

def trial(exe,db,raw,base,mode):
    start=time.perf_counter();db.write_bytes(raw);r=NativeRuntime(exe,db,S.SC)
    new=facts('added',32);items=[(b,S.digest(b)) for b in new];expected={**base,**{k:b for b,k in items}}
    t=time.perf_counter()
    if mode=='single':
        for b,k in items:require(r.add(b)==k,'identity')
    elif mode=='grouped_r1':
        rows=r.request_many([{'op':'add','body':b} for b,k in items],True);require([x['id'] for x in rows]==[k for b,k in items],'identity')
    elif mode=='bulk_fixed':
        v=r.request({'op':'add_batch','bodies':new},True);require(v['ids']==[k for b,k in items] and v['inserted']==32,'bulk identity')
    else:r.add_many(items)
    add_ms=(time.perf_counter()-t)*1000
    t=time.perf_counter();require(B.read_cells(db,S.SC)==expected,'exact cells');check_snapshot(exe,db,S.SC);verified=snap(exe,db)
    readback_ms=(time.perf_counter()-t)*1000
    goals=[['edge',f'added{i}','end'] for i in range(12)];requests=[{'op':'query','goal':g,'budget':20000,'learn':False,'route':'auto','trace':False} for g in goals]
    t=time.perf_counter();rows=r.request_many(requests)
    for row,g in zip(rows,goals):B.verify(row,g,expected);require(row['status']=='OK' and row['matches']==[g],'query correctness')
    return {'status':'PASS','add_ms':add_ms,'readback_ms':readback_ms,'verified_query_ms':(time.perf_counter()-t)*1000,'total_ms':(time.perf_counter()-start)*1000,'commands':r.calls,'adapter_sessions':r.sessions,'additional_snapshot_sessions':2,'rows':len(expected),'snapshot_sha256':hashlib.sha256(B.canon(verified).encode()).hexdigest(),'answers_sha256':hashlib.sha256(B.canon([row['matches'] for row in rows]).encode()).hexdigest()}

def main():
    p=argparse.ArgumentParser();p.add_argument('--exe',type=Path,required=True);p.add_argument('--repeats',type=int,choices=(1,2,3),default=2);p.add_argument('--levels',type=int,nargs='+',default=[0,256,768,992]);a=p.parse_args();exe=a.exe.resolve();require(exe.is_file(),'Native executable missing; no fallback');require(all(n in (0,256,768,992) for n in a.levels) and len(set(a.levels))==len(a.levels),'levels')
    modes=['single','grouped_r1','bulk_fixed','bulk_adaptive'];out=[];fail=[]
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);seed=root/'seed.db';r=NativeRuntime(exe,seed,S.SC);r.request({'op':'hello'},True);count=0
        for n in sorted(a.levels):
            add=facts('seed',n)[count:];r.add_many([(b,S.digest(b)) for b in add]);count=n
            raw=B.file_state(seed);base=B.read_cells(seed,S.SC);require(len(base)==n,'seed capacity');check_snapshot(exe,seed,S.SC)
            for i in range(a.repeats):
                group=[];order=modes[i%4:]+modes[:i%4]
                for mode in order:
                    meta={'occupancy':n,'repeat':i,'mode':mode}
                    try:row={**meta,**trial(exe,root/f'{n}-{i}-{mode}.db',raw,base,mode)}
                    except Exception as exc:row={**meta,'status':'HOLD','reason':str(exc)};fail.append(row)
                    group.append(row);out.append(row);print('BCE022_R2_BENCH_ROW '+json.dumps(row,sort_keys=True),flush=True)
                good=[x for x in group if x['status']=='PASS'];require(len({(x['snapshot_sha256'],x['answers_sha256']) for x in good})<=1,'paired result mismatch');require(B.file_state(seed)==raw,'seed changed')
    summaries=[]
    for n in sorted(a.levels):
        for mode in modes:
            good=[x for x in out if x['occupancy']==n and x['mode']==mode and x['status']=='PASS'];summaries.append({'occupancy':n,'mode':mode,'completed':len(good),'expected':a.repeats,'median_ms':{k:statistics.median(x[k] for x in good) for k in ('add_ms','readback_ms','verified_query_ms','total_ms')} if len(good)==a.repeats else None})
    print('BCE022_R2_BENCH '+json.dumps({'status':'PASS_IN_SCOPE' if not fail else 'HOLD','exe_sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'summaries':summaries,'failures':fail,'scope':'Same instrumented binary, isolated seed copies, 32 adds and 12 exact queries; occupancy up to 1024; no retry or cross-host speed claim'},sort_keys=True),flush=True)
    return int(bool(fail))
if __name__=='__main__':raise SystemExit(main())
