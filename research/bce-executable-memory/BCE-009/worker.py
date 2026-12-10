"""BCE-009 worker: no write to source, no learned changes, resource caps before imports."""
import sys,json
from limits import apply

def main():
    as_bytes,cpu_s,file_bytes,out_bytes=map(int,sys.argv[1:]);caps=apply(as_bytes,cpu_s,file_bytes)
    import sqlite3,tempfile,resource
    from pathlib import Path
    from runtime import Runtime
    from core import Hold
    req=json.loads(sys.stdin.buffer.read(65537));r=None
    try:
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'snapshot.db'
            with sqlite3.connect(Path(req['path']).as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(path) as dst:src.backup(dst)
            # sqlite context manager commits but does not close. Explicitly close connections.
            src.close();dst.close()
            e=Runtime(path,req['schema'],cache_entries=0)
            try:r=e.query(req['goal'],budget=req['budget'],learn=False,trace=False)
            finally:e.close()
    except (Hold,sqlite3.Error,MemoryError,ValueError,KeyError,OSError) as exc:r={'status':'HOLD','reason':type(exc).__name__}
    u=resource.getrusage(resource.RUSAGE_SELF)
    env={'status':r['status'],'result':r,'limits':caps,'rss_kib':u.ru_maxrss,'cpu_s':u.ru_utime+u.ru_stime}
    data=json.dumps(env,separators=(',',':')).encode()
    if len(data)>out_bytes:data=json.dumps({'status':'HOLD','reason':'output limit','limits':caps}).encode()
    sys.stdout.buffer.write(data)
if __name__=='__main__':main()
