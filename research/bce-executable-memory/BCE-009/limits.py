"""Trusted Linux process envelope for a read-only query on a private SQLite copy.
No network/security sandbox claim. Unix limits are per-process/per-file; parent and
aggregate resource consumption are not covered. No Windows hard-cap fallback.
"""
import json,sys,subprocess,tempfile,time
from pathlib import Path

def apply(as_bytes,cpu_s,file_bytes):
    import resource
    caps={'address_space':(resource.RLIMIT_AS,as_bytes),'cpu_seconds':(resource.RLIMIT_CPU,cpu_s),'file_bytes':(resource.RLIMIT_FSIZE,file_bytes),'core_bytes':(resource.RLIMIT_CORE,0)}
    for key,(r,v) in caps.items():resource.setrlimit(r,(v,v))
    return {k:list(resource.getrlimit(r)) for k,(r,v) in caps.items()}

def launch(script,payload,*,as_bytes=768*1024**2,cpu_s=5,file_bytes=8*1024**2,wall_s=10,output_bytes=1024**2):
    """Internal launcher. Script path must be a trusted sibling selected by caller code."""
    if sys.platform!='linux':return {'status':'HOLD','reason':'Linux resource enforcement unavailable'}
    if not (type(as_bytes)==int and 8*1024**2<=as_bytes<=1024**3 and type(cpu_s)==int and 1<=cpu_s<=30 and type(file_bytes)==int and 1024<=file_bytes<=64*1024**2 and type(output_bytes)==int and 1024<=output_bytes<=file_bytes and type(wall_s) in (float,int) and 0<wall_s<=30):return {'status':'HOLD','reason':'invalid envelope'}
    raw=json.dumps(payload,separators=(',',':')).encode()
    if len(raw)>65536:return {'status':'HOLD','reason':'request bytes'}
    t=time.perf_counter()
    with tempfile.TemporaryFile() as out:
        try:
            p=subprocess.run([sys.executable,'-B',str(Path(__file__).with_name(script)),str(as_bytes),str(cpu_s),str(file_bytes),str(output_bytes)],input=raw,stdout=out,stderr=subprocess.DEVNULL,timeout=wall_s,check=False)
        except subprocess.TimeoutExpired:return {'status':'HOLD','reason':'wall timeout','elapsed_ms':round((time.perf_counter()-t)*1000,3)}
        elapsed=round((time.perf_counter()-t)*1000,3)
        if p.returncode!=0:return {'status':'HOLD','reason':'worker exit','returncode':p.returncode,'elapsed_ms':elapsed}
        out.seek(0);data=out.read(output_bytes+1)
        if len(data)>output_bytes:return {'status':'HOLD','reason':'output limit','elapsed_ms':elapsed}
        try:r=json.loads(data)
        except (ValueError,UnicodeError):return {'status':'HOLD','reason':'invalid worker output','elapsed_ms':elapsed}
        if not isinstance(r,dict) or 'status' not in r:return {'status':'HOLD','reason':'invalid worker envelope','elapsed_ms':elapsed}
        r['elapsed_ms']=elapsed;return r

def bounded_query(path,schema,goal,*,budget=100000,**caps):
    """Use a snapshot of a trusted SQLite database, never persist learned rules."""
    p=Path(path).resolve()
    if not p.is_file():return {'status':'HOLD','reason':'database absent'}
    return launch('worker.py',{'path':str(p),'schema':schema,'goal':goal,'budget':budget},**caps)
