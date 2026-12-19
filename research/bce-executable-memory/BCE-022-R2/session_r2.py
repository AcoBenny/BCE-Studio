"""Finite BCE/1 process sessions, trusted staged DB only. No fallback or replay.
Adapted from frozen supervisor and BCE-013-R1 settle; no native acceptance before exit.
"""
import json, sys, subprocess, threading, time, os, re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'BCE-011-D'))
from supervisor import BOOT

MAX_FRAMES=32

def pack(requests):
    if type(requests) is not list or not 1<=len(requests)<=MAX_FRAMES or any(type(x) is not dict for x in requests):raise ValueError('frame count/type')
    raw=b'G'+b''.join(json.dumps(x,separators=(',',':'),allow_nan=False).encode()+b'\n' for x in requests)
    if len(raw)>65536:raise ValueError('request cap')
    return raw

def settle(first,read,exited,cpu,deadline,clock=time.monotonic,sleep=time.sleep):
    # Wait only for accounting after proven exit, not for successful replay.
    if not exited or first.get('job_active_processes')!=1:return first,[]
    stop=min(deadline,clock()+.1);sample=first;samples=[first]
    for _ in range(20):
        if sample.get('job_active_processes')!=1 or 'job_user_cpu_s' not in sample or sample['job_user_cpu_s']>=cpu or clock()>=stop:break
        sleep(min(.005,max(0,stop-clock())));sample=read();samples.append(sample)
    return sample,samples

def accounting_valid(s,cpu):
    return s.get('job_active_processes') in (0,1) and s.get('job_total_processes')==1 and s.get('job_terminated_processes')==0 and type(s.get('job_user_cpu_s')) in (int,float) and 0<=s['job_user_cpu_s']<cpu

def accounting_ok(s,cpu):
    return accounting_valid(s,cpu) and s['job_active_processes']==0

class NativeReject(ValueError):pass

def decode(raw,n):
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError('duplicate key')
            d[k]=v
        return d
    def bad(x):raise ValueError('nonfinite JSON')
    if not raw.endswith(b'\n'):raise ValueError('incomplete response')
    lines=raw.split(b'\n')[:-1]
    if len(lines)!=n:raise ValueError('response count')
    values=[]
    for line in lines:
        x=json.loads(line,object_pairs_hook=pairs,parse_constant=bad)
        if n==1 and type(x) is dict and set(x)=={'status','reason'} and x['status']=='HOLD' and type(x['reason']) is str:raise NativeReject('native rejection')
        if type(x) is not dict or set(x)!={'status','value'} or x['status']!='OK' or type(x['value']) is not dict:raise ValueError('invalid/HOLD frame')
        values.append(x['value'])
    return values

def run_session(argv,requests,*,memory=256*1024**2,cpu=5,wall=10,output=1024**2,file_limit=8*1024**2):
    def hold(reason,**kw):return {'status':'HOLD','reason':reason,**kw}
    if sys.platform not in ('linux','win32'):return hold('unsupported host')
    if not(type(memory)==int and 64*1024**2<=memory<=256*1024**2 and type(cpu)==int and 1<=cpu<=5 and type(wall) in (float,int) and 0<wall<=10 and type(output)==int and 1024<=output<=1024**2 and type(file_limit)==int and 65536<=file_limit<=8*1024**2):return hold('invalid envelope')
    try:raw=pack(requests);argv=[str(Path(argv[0]).resolve()),*map(str,argv[1:])]
    except (ValueError,TypeError,IndexError,RecursionError):return hold('request encoding/cap')
    p=None;release=None;account=None;threads=[];out=bytearray();overflow=threading.Event();fault=threading.Event();start=time.monotonic();deadline=start+wall;observed={};samples=[];rc=None;diag_events=[];diag_bytes=0;diag_cap=65536;io={};phase_re=re.compile(rb"BCE_R2_PHASE ([a-z_]{1,48})")
    def diagnostic(pipe):
        nonlocal diag_bytes
        pending=b''
        try:
            while True:
                x=pipe.read1(4096)
                if not x:break
                diag_bytes+=len(x)
                if diag_bytes>diag_cap:overflow.set();break
                pending+=x
                lines=pending.split(b'\n');pending=lines.pop()
                for line in lines:
                    m=phase_re.fullmatch(line.rstrip(b'\r'))
                    if m and m.group(1).decode('ascii') in ('handle_begin','handle_end','open_begin','open_end','read_begin','read_end','flush_begin','flush_end','exit','single_begin_wait','single_begin_done','single_commit_begin','single_commit_end','single_refresh_begin','single_refresh_end','bulk_validate_begin','bulk_validate_end','bulk_begin_wait','bulk_begin_done','bulk_rows_written','bulk_commit_begin','bulk_commit_end','bulk_refresh_begin','bulk_refresh_end') and len(diag_events)<2048:diag_events.append({'phase':m.group(1).decode('ascii'),'arrival_ms':(time.monotonic()-start)*1000})
            io['stderr_eof_ms']=(time.monotonic()-start)*1000
        except (OSError,ValueError):fault.set()
    def reader(pipe):
        try:
            while True:
                x=pipe.read1(65536)
                if not x:break
                out.extend(x[:max(0,output+1-len(out))]);io["stdout_bytes"]=len(out);io["stdout_frames"]=out.count(b"\n")
                if len(out)>output:overflow.set();break
        except (OSError,ValueError):fault.set()
        finally:io["stdout_done_ms"]=(time.monotonic()-start)*1000
    def writer(pipe):
        try:
            io["write_begin_ms"]=(time.monotonic()-start)*1000
            pipe.write(raw);pipe.close();io["write_done_ms"]=(time.monotonic()-start)*1000
        except (OSError,ValueError):fault.set()
    try:
        cmd=argv if sys.platform=='win32' else [sys.executable,'-I','-c',BOOT,str(memory),str(cpu),str(file_limit),*argv]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={**os.environ,"BCE_R2_DIAG":"1"})
        io["spawn_done_ms"]=(time.monotonic()-start)*1000
        if sys.platform=='win32':
            from winjob import assign
            release,observed,account=assign(p.pid,memory,cpu)
        else:observed={'as_bytes':memory,'cpu_s':cpu,'file_bytes':file_limit,'platform':'linux','enforcement':'rlimit bootstrap before exec'}
        for fn,pipe in ((reader,p.stdout),(writer,p.stdin),(diagnostic,p.stderr)):
            t=threading.Thread(target=fn,args=(pipe,),daemon=True);t.start();threads.append(t)
        why=None
        while p.poll() is None:
            left=deadline-time.monotonic()
            if left<=0:why='wall timeout';break
            if overflow.is_set():why='output cap';break
            if fault.is_set():why='transport failure';break
            if account:
                s=account()
                if 'job_user_cpu_s' not in s:why='accounting unavailable';break
                if s['job_user_cpu_s']>=cpu:why='cpu budget';break
            try:p.wait(timeout=min(.025,left))
            except subprocess.TimeoutExpired:pass
        if p.poll() is None:p.kill();p.wait(timeout=1)
        rc=p.returncode;io["exit_seen_ms"]=(time.monotonic()-start)*1000
        for t in threads:t.join(max(0,min(1,deadline-time.monotonic())))
        if any(t.is_alive() for t in threads):return hold(why or 'transport incomplete',returncode=rc,limits=observed,io=dict(io),diagnostic=list(diag_events),diagnostic_bytes=diag_bytes)
        # Release local process references only after verified exit and joined I/O.
        first=account() if account else {};samples.append({'phase':'exited_handle_open','account':first}) if account else None
        for pipe in (p.stdin,p.stdout,p.stderr):
            if not pipe.closed:pipe.close()
        p=None
        stats=account() if account else {}
        if account:
            samples.append({'phase':'local_handle_released','account':stats})
            stats,more=settle(stats,account,rc is not None,cpu,deadline)
            samples.extend({'phase':'settle','account':x} for x in more)
        receipt={'returncode':rc,'limits':observed,'elapsed_ms':(time.monotonic()-start)*1000,'frames':len(requests),'accounting_samples':samples,'io':dict(io),'diagnostic':list(diag_events),'diagnostic_bytes':diag_bytes,**stats}
        if why:return hold(why,**receipt)
        if overflow.is_set():return hold('output cap',**receipt)
        if fault.is_set():return hold('transport failure',**receipt)
        if time.monotonic()>deadline:return hold('wall timeout',**receipt)
        if account and (not accounting_ok(stats,cpu) or not all(accounting_valid(x['account'],cpu) for x in samples) or any(a['account']['job_user_cpu_s']>b['account']['job_user_cpu_s'] or a['account']['job_active_processes']<b['account']['job_active_processes'] for a,b in zip(samples,samples[1:]))):return hold('incomplete job accounting',**receipt)
        if rc!=0:return hold('worker exit',**receipt)
        try:values=decode(bytes(out),len(requests))
        except NativeReject:return hold('native rejection',**receipt)
        except (ValueError,UnicodeError,RecursionError):return hold('invalid or incomplete response',**receipt)
        return {'status':'OK','values':values,**receipt}
    except (OSError,ValueError,TypeError,RuntimeError,ImportError,subprocess.TimeoutExpired):return hold('setup/output failed',returncode=rc,limits=observed,accounting_samples=samples,io=dict(io),diagnostic=list(diag_events),diagnostic_bytes=diag_bytes)
    finally:
        if p is not None:
            if p.poll() is None:
                try:p.kill();p.wait(timeout=1)
                except (OSError,subprocess.TimeoutExpired):pass
            for t in threads:t.join(.1)
            for pipe in (p.stdin,p.stdout,p.stderr):
                if pipe and not pipe.closed and not any(t.is_alive() for t in threads):pipe.close()
        if release:release()
