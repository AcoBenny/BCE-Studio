"""Bounded one-shot native Rust transport. Trusted executable/local fixture only.
No network sandbox; Windows committed bytes differ from Linux AS. No parent RAM cap.
"""
import json,sys,subprocess,threading,time,os
from pathlib import Path
# Set limits before exec, without preexec_fn in a potentially multithreaded parent.
BOOT='''import os,sys,resource
m,c,f=map(int,sys.argv[1:4])
for k,v in [(resource.RLIMIT_AS,m),(resource.RLIMIT_CPU,c),(resource.RLIMIT_FSIZE,f),(resource.RLIMIT_CORE,0)]:
 resource.setrlimit(k,(v,v)); assert resource.getrlimit(k)==(v,v)
os.execv(sys.argv[4],sys.argv[4:])
'''
def bounded(argv,request=None,*,memory=256*1024**2,cpu=5,wall=10,output=1024**2,file_limit=8*1024**2):
    hold=lambda why,**kw:{'status':'HOLD','reason':why,**kw}
    if sys.platform not in ('linux','win32'):return hold('unsupported host')
    if not(type(memory)==int and 64*1024**2<=memory<=1024**3 and type(cpu)==int and 1<=cpu<=30 and type(wall) in (float,int) and 0<wall<=30 and type(output)==int and 1024<=output<=4*1024**2 and type(file_limit)==int and 65536<=file_limit<=16*1024**2):return hold('invalid envelope')
    try:
        raw=b'G'+(json.dumps(request,separators=(',',':'),allow_nan=False).encode()+b'\n' if request is not None else b'')
        if len(raw)>65536:return hold('request cap')
        argv=[str(Path(argv[0]).resolve()),*map(str,argv[1:])]
    except (ValueError,TypeError,RecursionError):return hold('request encoding')
    p=None;release=None;accounting=None;out=bytearray();overflow=threading.Event();fault=threading.Event();start=time.monotonic();observed={}
    def reader():
        try:
            while True:
                x=p.stdout.read1(65536)
                if not x:break
                out.extend(x[:max(0,output+1-len(out))])
                if len(out)>output:
                    overflow.set();p.kill();break
        except (OSError,ValueError):fault.set()
    def writer():
        try:p.stdin.write(raw);p.stdin.close()
        except (OSError,ValueError):fault.set()
    try:
        command=argv if sys.platform=='win32' else [sys.executable,'-I','-c',BOOT,str(memory),str(cpu),str(file_limit),*argv]
        p=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        if sys.platform=='win32':
            from winjob import assign
            release,observed,accounting=assign(p.pid,memory,cpu)
        else:observed={'as_bytes':memory,'cpu_s':cpu,'file_bytes':file_limit,'platform':'linux','enforcement':'rlimit bootstrap before exec'}
        a=threading.Thread(target=reader,daemon=True);b=threading.Thread(target=writer,daemon=True);a.start();b.start();why=None
        while p.poll() is None:
            left=wall-(time.monotonic()-start)
            if left<=0:why='wall timeout';break
            if accounting:
                stats=accounting()
                if 'job_user_cpu_s' not in stats:why='accounting unavailable';break
                if stats['job_user_cpu_s']>=cpu:why='cpu budget';break
            try:p.wait(timeout=min(.025,left) if accounting else left)
            except subprocess.TimeoutExpired:pass
        if why and p.poll() is None:p.kill();p.wait()
        a.join(1);b.join(1);stats=accounting() if accounting else {};receipt={'returncode':p.returncode,'limits':observed,'elapsed_ms':round((time.monotonic()-start)*1000,3),**stats}
        if why:return hold(why,**receipt)
        if overflow.is_set():return hold('output cap',**receipt)
        if accounting and (stats.get('job_active_processes')!=0 or 'job_user_cpu_s' not in stats):return hold('incomplete job accounting',**receipt)
        if p.returncode:return hold('worker exit',**receipt)
        if accounting and stats['job_user_cpu_s']>=cpu:return hold('cpu budget',**receipt)
        if a.is_alive() or b.is_alive() or fault.is_set():return hold('transport failure',**receipt)
        answer=json.loads(out)
        if not isinstance(answer,dict) or answer.get('status') not in ('OK','HOLD'):return hold('invalid response',**receipt)
        return {'status':answer['status'],'response':answer,**receipt}
    except (OSError,ValueError,TypeError,RuntimeError,ImportError):return hold('setup/output failed')
    finally:
        if p is not None:
            if p.poll() is None:p.kill();p.wait()
            for f in (p.stdin,p.stdout):
                if f and not f.closed:f.close()
        if release:release()
