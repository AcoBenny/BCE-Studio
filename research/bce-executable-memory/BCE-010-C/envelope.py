"""Bounded trusted worker transport, no shell. One child; Linux AS/file, Windows
Job Object commit/user CPU candidate. Windows per-file cap not equivalent.
"""
import json,sys,subprocess,threading,time
from pathlib import Path

MAX_REQUEST=65536

def run(payload,*,memory=768*1024**2,cpu=5,wall=10,output=1024**2,file_limit=8*1024**2):
    hold=lambda why,**kw:{'status':'HOLD','reason':why,**kw}
    if not(type(memory)==int and 64*1024**2<=memory<=1024**3 and type(cpu)==int and 1<=cpu<=30 and type(wall) in (int,float) and 0<wall<=30 and type(output)==int and 1024<=output<=2*1024**2 and type(file_limit)==int and output<=file_limit<=16*1024**2):return hold('invalid envelope')
    if sys.platform not in ('linux','win32'):return hold('unsupported host')
    try: raw=json.dumps(payload,allow_nan=False,separators=(',',':')).encode()
    except (ValueError,TypeError,RecursionError):return hold('request encoding')
    if len(raw)>MAX_REQUEST:return hold('request bytes')
    p=None;release=None;observed={};accounting=None;chunks=bytearray();overflow=threading.Event();fault=threading.Event();start=time.monotonic()
    def reader():
        try:
            while True:
                x=p.stdout.read1(65536)
                if not x:break
                remaining=output+1-len(chunks);chunks.extend(x[:max(0,remaining)])
                if len(chunks)>output:
                    overflow.set();p.kill();break
        except (OSError,ValueError):fault.set()
    def writer():
        try:p.stdin.write(raw);p.stdin.close()
        except (OSError,ValueError):fault.set()
    try:
        p=subprocess.Popen([sys.executable,'-B',str(Path(__file__).with_name('packet_worker.py')),str(memory),str(cpu),str(file_limit),str(output)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        if sys.platform=='win32':
            from winjob import assign
            release,observed,accounting=assign(p.pid,memory,cpu)
        # On Windows no request is released until Job Object assignment + readback.
        a=threading.Thread(target=reader,daemon=True);b=threading.Thread(target=writer,daemon=True);a.start();b.start()
        stop_reason=None
        # Kernel Job Object checks CPU periodically, not at an exact deadline.
        # Poll observed user CPU in the parent and terminate proactively. This
        # is a sampled guard, not a mathematically exact time bound.
        while p.poll() is None:
            remaining=wall-(time.monotonic()-start)
            if remaining<=0:
                stop_reason='wall timeout';break
            if accounting:
                stats=accounting()
                if 'job_user_cpu_s' not in stats:
                    stop_reason='CPU accounting unavailable';break
                if stats['job_user_cpu_s']>=cpu:
                    stop_reason='cpu budget';break
            try:p.wait(timeout=min(.025,remaining) if accounting else remaining)
            except subprocess.TimeoutExpired:continue
        if stop_reason and p.poll() is None:p.kill();p.wait()
        a.join(1);b.join(1)
        stats=accounting() if accounting else {}
        if stop_reason:return hold(stop_reason,returncode=p.returncode,**stats)
        if accounting and ('job_user_cpu_s' not in stats or stats.get('job_active_processes')!=0):
            return hold('CPU accounting unavailable or incomplete',**stats)
        if accounting and stats['job_user_cpu_s']>=cpu:
            return hold('cpu budget',returncode=p.returncode,**stats)
        if overflow.is_set():return hold('output limit',returncode=p.returncode,**stats)
        # A kernel-terminated worker can close a pipe before reader/writer finish.
        # Never accept the result; retain the exit and distinguish it from timeout.
        if p.returncode:return hold('worker exit',returncode=p.returncode,transport_fault=fault.is_set(),**stats)
        if a.is_alive() or b.is_alive() or fault.is_set():return hold('transport failure',**stats)
        r=json.loads(chunks)
        if not isinstance(r,dict) or r.get('status') not in ('OK','HOLD','UNKNOWN','REFUTED','CONFLICT','CANDIDATES'):return hold('invalid worker envelope')
        if observed:r['limits']=observed;r['file_cap']='not OS-enforced on Windows';r.update(stats)
        r['elapsed_ms']=round((time.monotonic()-start)*1000,3);return r
    except (OSError,ValueError,TypeError,ImportError,RuntimeError) as exc:return hold('envelope setup/output',detail=type(exc).__name__)
    finally:
        if p is not None:
            if p.poll() is None:p.kill();p.wait()
            for f in (p.stdin,p.stdout):
                if f and not f.closed:f.close()
        if release:release()
