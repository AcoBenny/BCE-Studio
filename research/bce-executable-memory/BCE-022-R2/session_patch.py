"""Narrow source transformation of R1's bounded transport; diagnostics are not authority."""
from pathlib import Path
from prepare_port import sub

def transform(s):
    s=sub(s,'def decode(raw,n):','class NativeReject(ValueError):pass\n\ndef decode(raw,n):')
    s=sub(s,"        if type(x) is not dict or set(x)!={'status','value'}","        if n==1 and type(x) is dict and set(x)=={'status','reason'} and x['status']=='HOLD' and type(x['reason']) is str:raise NativeReject('native rejection')\n        if type(x) is not dict or set(x)!={'status','value'}")
    s=sub(s,"        except (ValueError,UnicodeError,RecursionError):return hold('invalid or incomplete response',**receipt)","        except NativeReject:return hold('native rejection',**receipt)\n        except (ValueError,UnicodeError,RecursionError):return hold('invalid or incomplete response',**receipt)")
    s=sub(s,'import json, sys, subprocess, threading, time','import json, sys, subprocess, threading, time, os, re')
    s=sub(s,'observed={};samples=[];rc=None','observed={};samples=[];rc=None;diag_events=[];diag_bytes=0;diag_cap=65536;io={};phase_re=re.compile(rb"BCE_R2_PHASE ([a-z_]{1,48})")')
    s=sub(s,'    def reader(pipe):','''    def diagnostic(pipe):
        nonlocal diag_bytes
        pending=b''
        try:
            while True:
                x=pipe.read1(4096)
                if not x:break
                diag_bytes+=len(x)
                if diag_bytes>diag_cap:overflow.set();break
                pending+=x
                lines=pending.split(b'\\n');pending=lines.pop()
                for line in lines:
                    m=phase_re.fullmatch(line.rstrip(b'\\r'))
                    if m and m.group(1).decode('ascii') in ('handle_begin','handle_end','open_begin','open_end','read_begin','read_end','flush_begin','flush_end','exit','single_begin_wait','single_begin_done','single_commit_begin','single_commit_end','single_refresh_begin','single_refresh_end','bulk_validate_begin','bulk_validate_end','bulk_begin_wait','bulk_begin_done','bulk_rows_written','bulk_commit_begin','bulk_commit_end','bulk_refresh_begin','bulk_refresh_end') and len(diag_events)<2048:diag_events.append({'phase':m.group(1).decode('ascii'),'arrival_ms':(time.monotonic()-start)*1000})
            io['stderr_eof_ms']=(time.monotonic()-start)*1000
        except (OSError,ValueError):fault.set()
    def reader(pipe):''')
    s=sub(s,'                out.extend(x[:max(0,output+1-len(out))])','                out.extend(x[:max(0,output+1-len(out))]);io["stdout_bytes"]=len(out);io["stdout_frames"]=out.count(b"\\n")')
    s=sub(s,'        except (OSError,ValueError):fault.set()\n    def writer(pipe):','        except (OSError,ValueError):fault.set()\n        finally:io["stdout_done_ms"]=(time.monotonic()-start)*1000\n    def writer(pipe):')
    s=sub(s,'        try:pipe.write(raw);pipe.close()','        try:\n            io["write_begin_ms"]=(time.monotonic()-start)*1000\n            pipe.write(raw);pipe.close();io["write_done_ms"]=(time.monotonic()-start)*1000')
    s=sub(s,'stderr=subprocess.DEVNULL)','stderr=subprocess.PIPE,env={**os.environ,"BCE_R2_DIAG":"1"})\n        io["spawn_done_ms"]=(time.monotonic()-start)*1000')
    s=sub(s,'for fn,pipe in ((reader,p.stdout),(writer,p.stdin)):','for fn,pipe in ((reader,p.stdout),(writer,p.stdin),(diagnostic,p.stderr)):')
    s=sub(s,'        rc=p.returncode','        rc=p.returncode;io["exit_seen_ms"]=(time.monotonic()-start)*1000')
    s=sub(s,"return hold(why or 'transport incomplete',returncode=rc,limits=observed)","return hold(why or 'transport incomplete',returncode=rc,limits=observed,io=dict(io),diagnostic=list(diag_events),diagnostic_bytes=diag_bytes)")
    s=sub(s,'for pipe in (p.stdin,p.stdout):','for pipe in (p.stdin,p.stdout,p.stderr):',2)
    s=sub(s,"'accounting_samples':samples,**stats}","'accounting_samples':samples,'io':dict(io),'diagnostic':list(diag_events),'diagnostic_bytes':diag_bytes,**stats}")
    s=sub(s,'limits=observed,accounting_samples=samples)','limits=observed,accounting_samples=samples,io=dict(io),diagnostic=list(diag_events),diagnostic_bytes=diag_bytes)')
    return s
