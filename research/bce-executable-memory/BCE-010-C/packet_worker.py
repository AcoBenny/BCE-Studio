"""Trusted child. Reads gated request before runtime import on Windows."""
import sys,json,time
from pathlib import Path

def main():
    memory,cpu,file_limit,output=map(int,sys.argv[1:]);caps={}
    if sys.platform=='linux':
        from limits import apply
        caps=apply(memory,cpu,file_limit)
    raw=sys.stdin.buffer.read(65537)
    if len(raw)>65536: return
    def emit(r):
        r['limits']=caps
        data=json.dumps(r,separators=(',',':'),allow_nan=False).encode()
        if len(data)>output:data=b'{"status":"HOLD","reason":"output limit"}'
        sys.stdout.buffer.write(data)
    try:
        req=json.loads(raw);mode=req.get('mode','auto')
        # These probes are available only to the local test launcher, never HTTP.
        if mode=='probe_wall':time.sleep(60);return
        if mode=='probe_cpu':
            while True:pass
        if mode=='probe_memory':
            b=bytearray(memory*2);emit({'status':'OK'});return
        if mode=='probe_output':sys.stdout.buffer.write(b'x'*(output+1));return
        if mode=='probe_file':
            import tempfile,errno
            try:
                with tempfile.TemporaryFile() as f:f.write(b'x'*(file_limit+1));f.flush()
            except OSError as exc:
                if exc.errno!=errno.EFBIG:raise
                emit({'status':'HOLD','reason':'EFBIG'});return
            emit({'status':'OK'});return
        import sqlite3,tempfile
        from contextlib import closing
        from gateway import SafeRuntime
        from core import Hold
        p=Path(req['path']).resolve()
        if not p.is_file() or p.stat().st_size>file_limit:raise ValueError('source size')
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/'snapshot.db'
            with closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)) as src,closing(sqlite3.connect(dest)) as dst:
                src.backup(dst);dst.commit()
            if dest.stat().st_size>file_limit:raise ValueError('snapshot size')
            e=SafeRuntime(dest,req['schema'],cache_entries=0)
            try:
                goal=req['goal'];budget=req.get('budget',20000)
                if mode in ('auto','tree'):r=e.query(goal,budget=budget,learn=False,route=mode)
                elif mode in ('hdc','jaccard','context'):
                    if mode=='context':
                        if not isinstance(goal,list) or len(goal)!=2 or goal[0]!='context':raise ValueError('context')
                        h=e.context_suggest(goal[1],budget=budget)
                    else:h=e.suggest(goal,method=mode,budget=budget)
                    r={'status':h['status'],'goal':goal,'reason':'Asocieri, nu dovezi','work':h['examined'],'route':mode,'proof':[],'matches':[],'cache_hit':False,'suggestions':h['candidates'],'events':[{'event':'association_candidate','cell':v['id'],'similarity':v['similarity'],'authoritative':False} for v in h['candidates']]}
                else:raise ValueError('mode')
                packet={'format':'BCE-009-reader-1','run':r,'cache':{'entries':0,'logical_bytes':0,'metrics':dict(e.metrics)},'cells':[e.inspect(k) for k in sorted(e.idx.cells)]}
                emit({'status':r['status'],'packet':packet})
            finally:e.close()
    except (ValueError,KeyError,TypeError,MemoryError,OSError,RuntimeError) as exc:emit({'status':'HOLD','reason':type(exc).__name__})
if __name__=='__main__':main()
