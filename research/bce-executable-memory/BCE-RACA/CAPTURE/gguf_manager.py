"""BCE managed local GGUF, CPU reference only. No acquisition or GPU admission."""
import ctypes as C
from ctypes import wintypes as W
import hashlib, http.client, json, os, re, secrets, socket, struct, subprocess, sys, time, threading
from pathlib import Path
from itertools import islice
import mb1_bootstrap as B
import ux_app as U
import adaptive_profile as A
import managed_winjob as J
import startup_capture as SC

HERE=Path(__file__).resolve().parent
MIB=1024**2
GIB=1024*MIB

def need(ok,msg):
    if not ok: raise ValueError(msg)

def local(path):
    p=Path(path).expanduser()
    need(p.is_absolute() and not str(p).startswith(('\\\\','//')) and all(B.ordinary(x) for x in (p,*p.parents)), 'Alege un fișier local, fără linkuri sau cale de rețea.')
    if os.name=='nt':
        f=C.WinDLL('kernel32').GetDriveTypeW; f.argtypes=[W.LPCWSTR]; f.restype=W.UINT
        need(f(p.anchor) in (2,3),'Numai disc local.')
    return p.resolve()

def fingerprint(p):
    s=p.stat(); return (s.st_size,s.st_mtime_ns,s.st_dev,s.st_ino)

def gguf(path):
    p=local(path); need(p.is_file() and p.suffix.lower()=='.gguf','Fișier GGUF necesar.')
    need(not re.search(r'-\d{5}-of-\d{5}\.gguf$',p.name,re.I) and not p.name.lower().startswith('mmproj'),'Modelele divizate sau proiectoarele nu sunt admise în acest profil text.')
    with p.open('rb') as f: raw=f.read(24)
    need(len(raw)==24,'Header GGUF incomplet.'); magic,version,tensors,kv=struct.unpack('<4sIQQ',raw)
    need(magic==b'GGUF' and version in (2,3) and 0<tensors<=1000000 and kv<=1000000 and 24<p.stat().st_size<=64*GIB,'Header GGUF nevalid sau model peste limita de 64 GiB.')
    return {'path':p,'name':p.name,'size':p.stat().st_size,'version':version,'stat':fingerprint(p)}

def pe(path):
    with path.open('rb') as f:
        h=f.read(64); need(len(h)==64 and h[:2]==b'MZ','Executabil PE necesar.')
        off=struct.unpack_from('<I',h,60)[0]; need(64<=off<=1048576,'Header PE invalid.')
        f.seek(off); h=f.read(6);need(h==b'PE\x00\x00\x64\x86','Runtime Windows AMD64 necesar.')

def runtime_pins(path):
    p=local(path);need(p.is_file() and p.name.lower()=='llama-server.exe','Selectează llama-server.exe din distribuția CPU oficială.')
    pe(p); entries=list(islice(p.parent.iterdir(),513));need(len(entries)<=512,'Director runtime prea mare; folosește un director dedicat.')
    files=[p]+[x for x in entries if x.suffix.lower()=='.dll'];need(len(files)<=128,'Prea multe biblioteci runtime.')
    pins={}; total=0
    for x in files:
        x=local(x);need(x.is_file() and 0<x.stat().st_size<=512*MIB,'Bibliotecă runtime invalidă.');pe(x);total+=x.stat().st_size;need(total<=2*GIB,'Runtime prea mare.');pins[x.name]=U.sha(x)
    return p,pins

def plan(size, sample, cpu, gpu):
    """Conservative admission estimate, not actual allocation or VRAM budget."""
    import cog004_resources as R
    margins,_=R.margins(sample,engine=True)
    for context in (2048,1024,512):
        estimate=size+max(2*GIB,size//4)+context*512*1024
        if all(type(margins.get(k)) is int and margins[k]>=estimate for k in ('ram','commit')) and type(margins.get('storage')) is int and margins['storage']>=16*MIB:
            return {'status':'CPU_PLANNED','context':context,'threads':max(1,min(8,(cpu or 2)//2)),'estimate_bytes':estimate,'vram_budget_bytes':None,'gpu':'HOLD_UNADMITTED','global_gpu':gpu}
    raise ValueError('RAM/commit insuficient pentru estimarea conservatoare. Alege un GGUF mai mic. GPU nu este admis automat.')

def pick(kind):
    # Native dialog in separate interpreter, never uploads GGUF to the browser.
    script='import tkinter as t; from tkinter import filedialog as d; import sys; r=t.Tk(); r.withdraw(); r.attributes("-topmost",True); p=d.askopenfilename(title="BCE - selecteaza fisier",filetypes=[("BCE",sys.argv[1])]); print(p); r.destroy()'
    r=subprocess.run([sys.executable,'-E','-s','-B','-X','utf8','-c',script,'*.gguf' if kind=='model' else 'llama-server.exe'],capture_output=True,encoding='utf-8',timeout=180,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    need(r.returncode==0,'Dialog indisponibil. Folosește câmpul de cale locală.');return r.stdout.strip()

def environment(engine):
    # Never inherit model/download/tool/proxy options. CPU package directory + OS only.
    system=os.environ.get('SystemRoot',r'C:\Windows')
    e={k:v for k,v in os.environ.items() if k.upper() in {'SYSTEMROOT','WINDIR','TEMP','TMP','USERPROFILE','LOCALAPPDATA','APPDATA','HOMEDRIVE','HOMEPATH','SYSTEMDRIVE','COMSPEC'}}
    e.update(PATH=str(engine.parent)+os.pathsep+str(Path(system)/'System32'),LLAMA_ARG_OFFLINE='1',HF_HUB_OFFLINE='1',CUDA_VISIBLE_DEVICES='-1')
    return e

def command(engine,model,profile,port,keyfile,alias):
    args = [str(engine),'--model',str(model),'--alias',alias,'--host','127.0.0.1','--port',str(port),'--ctx-size',str(profile['context']),'--threads',str(profile['threads']),'--parallel','1','--batch-size','128','--ubatch-size','128','--n-gpu-layers','0','--device','none','--no-op-offload','--fit','off','--offline','--no-webui','--api-key-file',str(keyfile)]
    if profile.get('planner')=='gguf_mmap_pilot':args += ['--mmap','--no-repack','--cache-type-k','f16','--cache-type-v','f16']
    return args[:1]+['--log-file',str(keyfile.parent/'llama-local.log')]+args[1:]

class Owned:
    """Create suspended, apply exact existing Job policy, resume via Win32.
    No uncontained fallback. Holds process handle and Job until stop/exit.
    """
    def __init__(self,args,env,memory,job_source):
        need(os.name=='nt','Windows native required')
        need(B.ordinary(job_source) and B.blob(job_source.read_bytes())=='4bcbee3c6b3be1f7220b4db90fe8d1ef30187af9','WinJob source identity')
        import importlib.util
        spec=importlib.util.spec_from_file_location('bce_managed_winjob',job_source); mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        class SI(C.Structure):
            _fields_=[('cb',W.DWORD),('lpReserved',W.LPWSTR),('lpDesktop',W.LPWSTR),('lpTitle',W.LPWSTR)]+[(n,W.DWORD) for n in ('dwX','dwY','dwXSize','dwYSize','dwXCountChars','dwYCountChars','dwFillAttribute','dwFlags')]+[('wShowWindow',W.WORD),('cbReserved2',W.WORD),('lpReserved2',C.c_void_p),('hStdInput',W.HANDLE),('hStdOutput',W.HANDLE),('hStdError',W.HANDLE)]
        class PI(C.Structure):_fields_=[('process',W.HANDLE),('thread',W.HANDLE),('pid',W.DWORD),('tid',W.DWORD)]
        k=C.WinDLL('kernel32',use_last_error=True);self.k=k
        def api(n,a,r):f=getattr(k,n);f.argtypes=a;f.restype=r;return f
        create=api('CreateProcessW',[W.LPCWSTR,W.LPWSTR,C.c_void_p,C.c_void_p,W.BOOL,W.DWORD,C.c_void_p,W.LPCWSTR,C.POINTER(SI),C.POINTER(PI)],W.BOOL)
        self.close_handle=api('CloseHandle',[W.HANDLE],W.BOOL);self.wait=api('WaitForSingleObject',[W.HANDLE,W.DWORD],W.DWORD);self.terminate=api('TerminateProcess',[W.HANDLE,W.UINT],W.BOOL);self.exitcode=api('GetExitCodeProcess',[W.HANDLE,C.POINTER(W.DWORD)],W.BOOL)
        resume=api('ResumeThread',[W.HANDLE],W.DWORD)
        pi=PI();cmd=C.create_unicode_buffer(subprocess.list2cmdline(args));block=C.create_unicode_buffer('\0'.join(f'{a}={b}' for a,b in sorted(env.items(),key=lambda x:x[0].upper()))+'\0\0')
        folder=Path(args[args.index('--log-file')+1]).parent
        self.handle=None;self.job_close=None
        try:
            with SC.redirected(k,SI,folder) as si:
                need(create(args[0],cmd,None,None,True,0x4|0x08000000|0x400|0x80000,block,str(Path(args[0]).parent),si,C.byref(pi)),f'CreateProcess HOLD: {C.get_last_error()}')
                self.handle=pi.process;self.pid=pi.pid
            self.job_close,self.limits,self.accounting=J.assign(mod,self.pid,memory,7200)
            need(resume(pi.thread)==1,'ResumeThread HOLD')
        except BaseException:
            if self.handle is not None:self.stop()
            raise
        finally:
            if pi.thread:self.close_handle(pi.thread)
    def alive(self):return self.handle is not None and self.wait(self.handle,0)==258
    def exit_status(self):
        code=W.DWORD();return code.value if self.handle is not None and self.exitcode(self.handle,C.byref(code)) else None
    def stop(self):
        if self.handle is None:return
        if self.job_close:self.job_close();self.job_close=None
        elif self.alive():self.terminate(self.handle,1)
        if self.wait(self.handle,5000)!=0:
            self.terminate(self.handle,1);need(self.wait(self.handle,5000)==0,'Procesul propriu nu s-a oprit; HOLD.')
        self.close_handle(self.handle);self.handle=None
    def metrics(self):
        if not self.alive():return None
        class Counters(C.Structure):_fields_=[('cb',W.DWORD),('faults',W.DWORD)]+[(n,C.c_size_t) for n in ('peak_ws','ws','peak_paged','paged','peak_nonpaged','nonpaged','pagefile','peak_pagefile','private')]
        f=C.WinDLL('psapi').GetProcessMemoryInfo;f.argtypes=[W.HANDLE,C.POINTER(Counters),W.DWORD];f.restype=W.BOOL
        m=Counters();m.cb=C.sizeof(m)
        return {'working_set_bytes':m.ws,'peak_working_set_bytes':m.peak_ws,'private_commit_bytes':m.private,'peak_pagefile_bytes':m.peak_pagefile,'job':self.accounting()} if f(self.handle,C.byref(m),m.cb) else None

def http_json(port,path,key,body=None,timeout=3):
    need(path in ('/health','/v1/models','/v1/chat/completions'),'Route refused'); data=None if body is None else json.dumps(body,ensure_ascii=False,allow_nan=False).encode();need(data is None or len(data)<=U.LIMIT,'Cerere prea mare')
    c=http.client.HTTPConnection('127.0.0.1',port,timeout=timeout);start=time.monotonic()
    try:
        c.request('GET' if data is None else 'POST',path,body=data,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json','Connection':'close'})
        r=c.getresponse();need(r.status==200 and r.getheader('Content-Type','').split(';')[0].strip().lower()=='application/json','Server local indisponibil: '+str(r.status))
        raw=bytearray()
        while True:
            need(time.monotonic()-start<=timeout,'Timp local depășit');chunk=r.read1(min(4096,U.LIMIT+1-len(raw)))
            if not chunk:break
            raw.extend(chunk);need(len(raw)<=U.LIMIT,'Răspuns prea mare')
        from cog003_converter import bounded_json
        obj=bounded_json(bytes(raw),U.LIMIT);need(type(obj) is dict,'Răspuns invalid');return obj
    finally:c.close()

class ManagedBrain(U.Brain):
    def __init__(self,cog,work,snapshot):
        super().__init__();self.cog=cog;self.work=work;self.snapshot=snapshot;self.catalog={};self.engine=None;self.pins=None;self.proc=None;self.managed=None;self.profile=None;self.status='IDLE';self.keyfile=None;self.config_error='';self.cancel_event=threading.Event();self.run_dir=None;self.last_attempt=None;self.last_report=None;self.global_min={};self.chat_count=0;self._runtime_candidates=None
    def config_path(self):
        return Path(os.environ.get('LOCALAPPDATA',str(Path.home()/'AppData'/'Local')))/'BCE-Cognitive-Studio'/'gguf-catalog.json'
    def save(self,path=None):
        if os.name!='nt' and path is None:return
        try:
            p=local(path if path is not None else self.config_path());p.parent.mkdir(parents=True,exist_ok=True);p=local(p);need(not p.exists() or p.is_file(),'Catalog invalid')
            data={'format':'bce-gguf-catalog-v1','models':[str(r['path']) for r in self.catalog.copy().values()],'engine':str(self.engine) if self.engine else None,'pins':self.pins}
            tmp=p.with_name('catalog-'+secrets.token_hex(8)+'.tmp')
            with tmp.open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False);f.flush();os.fsync(f.fileno())
            try:os.replace(tmp,p)
            finally:tmp.unlink(missing_ok=True)
            self.config_error=''
        except (OSError,ValueError) as e:self.config_error='Catalogul nu a putut fi salvat: '+str(e)[:160]
    def restore(self,path=None):
        if os.name!='nt' and path is None:return
        try:
            p=local(path if path is not None else self.config_path());
            if not p.exists():return
            need(p.is_file() and p.stat().st_size<=128*1024,'Catalog invalid');v=json.loads(p.read_bytes());need(type(v) is dict and v.get('format')=='bce-gguf-catalog-v1','Catalog incompatibil')
            models=v.get('models');need(type(models) is list and len(models)<=64,'Catalog modele invalid')
            for name in models:
                try:self.add(name,persist=False)
                except (OSError,ValueError,TypeError):pass
            if v.get('engine'):
                engine=local(v['engine']);pins=v.get('pins');need(engine.is_file() and engine.name.lower()=='llama-server.exe' and type(pins) is dict and 0<len(pins)<=128 and engine.name in pins and all(type(n) is str and Path(n).name==n and type(h) is str and re.fullmatch('[a-f0-9]{64}',h) for n,h in pins.items()),'Runtime salvat invalid');self.engine,self.pins=engine,pins
        except (OSError,ValueError,TypeError,KeyError) as e:self.config_error='Catalog local indisponibil: '+str(e)[:160]
    def add(self,path,persist=True):
        row=gguf(path);ident=hashlib.sha256(str(row['path']).casefold().encode()).hexdigest()[:24];need(ident in self.catalog or len(self.catalog)<64,'Catalog maxim 64 modele.');self.catalog[ident]=row
        if persist:self.save()
    def scan(self):
        self._runtime_candidates=None
        for folder in (HERE/'models',Path.home()/'Documents'/'BCE-Models',Path.home()/'Downloads'):
            try:
                folder=local(folder)
                if folder.is_dir():
                    for p in islice(folder.iterdir(),256):
                        if p.suffix.lower()=='.gguf':
                            try:self.add(p,persist=False)
                            except (OSError,ValueError):pass
            except (OSError,ValueError):pass
    def set_runtime(self,path,consent):
        need(consent is True,'Confirmă distribuția CPU llama.cpp de încredere.');need(self.proc is None,'Oprește modelul gestionat întâi.');self.engine,self.pins=runtime_pins(path);self._runtime_candidates=None;self.save()
    def runtime_candidates(self):
        if self._runtime_candidates is not None:return list(self._runtime_candidates)
        paths=[HERE/'llama-runtime'/'llama-server.exe',HERE/'runtime'/'llama-server.exe']
        for root in (HERE,Path.home()/'Downloads',Path.home()/'Documents'/'BCE-Models'):
            try:
                root=local(root)
                if root.is_dir():
                    for d in islice(root.iterdir(),128):
                        if d.name.lower().startswith(('llama-','llama_','llama.cpp')) and d.is_dir() and B.ordinary(d):paths.append(d/'llama-server.exe')
            except (OSError,ValueError):pass
        found=[]
        for p in paths:
            try:
                if p.is_file() and local(p).name.lower()=='llama-server.exe' and str(p) not in found:found.append(str(p))
            except (OSError,ValueError):pass
        self._runtime_candidates=found[:16];return list(self._runtime_candidates)
    def discover(self):
        # Do not disconnect an already managed model to refresh external inventory.
        active,history=self.active,self.history
        try:super().discover()
        finally:
            self.scan()
            if self.managed is not None:self.active,self.history=active,history
    def select(self,ident,cpu):
        need(self.proc is None,'Oprește mai întâi modelul gestionat.');super().select(ident,cpu)
    def cancel(self):
        need(self.status in ('CHECKING','LOADING'),'Nu există o încărcare în curs.');self.cancel_event.set()
    def cancelled(self):
        need(not self.cancel_event.is_set(),'Încărcare anulată de utilizator.')
    def hash_model(self,path):
        h=hashlib.sha256()
        with path.open('rb') as f:
            for block in iter(lambda:f.read(8*MIB),b''):
                self.cancelled();h.update(block)
        self.cancelled();return h.hexdigest()
    def record_attempt(self,folder,data):
        self.last_attempt=dict(data);self.last_report=str(folder)
        tmp=folder/'admission.tmp';target=folder/'admission.json'
        with tmp.open('w',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,allow_nan=False,indent=2)
        os.replace(tmp,target)
    def check_reserves(self):
        import cog005_product as P
        floors=(self.profile or {}).get('reserve_floors')
        sample=P.observed(self.work,'managed-gguf-reserve-watch',[])
        for k in ('ram','commit','storage'):
            if type(sample.get(k)) is int:self.global_min[k]=min(self.global_min.get(k,sample[k]),sample[k])
        if floors:A.guard(sample,floors)
        if self.run_dir is not None:
            for name in SC.NAMES:
                log=self.run_dir/name
                need(not log.exists() or log.stat().st_size<=16*MIB,'Jurnal local peste 16 MiB; oprire controlată.')
    def start(self,ident):
        import cog005_product as P
        self.cancel_event.clear();folder=self.work/('gguf-'+secrets.token_hex(8));folder.mkdir()
        report={'status':'CHECKING','phase':'identity','model':None,'launch_attempted':False,'native_launch':False,'gpu_admission':'HOLD_UNADMITTED'}
        self.record_attempt(folder,report);started=time.monotonic();switch=False
        try:
            need(self.engine is not None and self.pins is not None,'Alege o singură dată motorul llama.cpp CPU în Brain Manager.')
            row=self.catalog.get(ident);need(row is not None,'Model neînregistrat.');fresh=gguf(row['path']);need(fresh['stat']==row['stat'],'Model modificat; importă din nou.')
            report['model']=row['name'];engine,pins=runtime_pins(self.engine);need(pins==self.pins,'Runtime modificat; selectează din nou.')
            self.stop();switch=True;self.status='CHECKING';self.active=None;self.history=[];self.profile=None;self.run_dir=folder;self.global_min={};self.chat_count=0
            report['phase']='metadata';model=None
            try:model=A.shape(A.metadata(fresh['path']))
            except (ValueError,OSError,UnicodeError,struct.error,OverflowError) as e:report['metadata_hold']=str(e)[:250]
            report['metadata']=model;report['runtime_pins']=pins;report['phase']='admission';self.record_attempt(folder,report)
            def choose():
                sample=P.observed(self.work,'managed-gguf-admission',[]);report['sample']=sample
                report['gpu_candidates']=A.candidates(fresh['size'],model,self.snapshot.get('gpu')) if model else []
                self.record_attempt(folder,report)
                return A.plan(fresh['size'],sample,self.snapshot.get('cpu_logical'),self.snapshot.get('gpu'),model,plan)
            self.profile=choose();report['profile']=self.profile;self.record_attempt(folder,report)
            digest=self.hash_model(fresh['path']);need(fingerprint(fresh['path'])==fresh['stat'],'GGUF schimbat la verificare')
            self.profile=choose();report['profile']=self.profile;report['model_sha256']=digest;report['phase']='launch';self.record_attempt(folder,report)
            with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
            key=secrets.token_urlsafe(32);alias='bce-'+digest[:16];self.keyfile=folder/'session.key';self.keyfile.write_text(key+'\n',encoding='ascii')
            args=command(engine,fresh['path'],self.profile,port,self.keyfile,alias)
            self.cancelled();self.status='LOADING';report['launch_attempted']=True;self.record_attempt(folder,report)
            self.proc=Owned(args,environment(engine),self.profile['job_commit_limit_bytes'],self.cog.parent/'BCE-011-D'/'winjob.py');report['native_launch']=True
            token=P.process_token(self.proc.pid);deadline=time.monotonic()+180;report['phase']='loading';last_sample=0
            while time.monotonic()<deadline:
                self.cancelled();need(self.proc.alive(),'llama.cpp s-a oprit în timpul încărcării; consultă diagnosticul local.')
                if time.monotonic()-last_sample>=1:
                    self.check_reserves();report['process_metrics']=self.proc.metrics();report['global_min_sampled']=dict(self.global_min);self.record_attempt(folder,report);last_sample=time.monotonic()
                if P.listener(port,self.proc.pid) and P.process_token(self.proc.pid)==token:
                    try:
                        if http_json(port,'/health',key).get('status')=='ok':
                            models=http_json(port,'/v1/models',key).get('data',[])
                            need(any(type(x) is dict and x.get('id')==alias for x in models),'Alias model diferit')
                            self.cancelled();self.check_reserves();self.managed={'id':ident,'name':row['name'],'alias':alias,'port':port,'pid':self.proc.pid,'token':token,'key':key,'sha256':digest,'stat':fresh['stat'],'path':fresh['path']};self.active={'name':row['name']};self.status='READY'
                            report.update(status='READY',phase='loaded',process_metrics=self.proc.metrics(),global_min_sampled=dict(self.global_min),job_limits=getattr(self.proc,'limits',None),load_seconds=round(time.monotonic()-started,3));self.record_attempt(folder,report)
                            self.receipt('managed-start.json',{**report,'scope':'CPU pilot; model loaded, no inference or physical qualification implied'});return
                    except (OSError,ValueError,http.client.HTTPException):
                        if self.managed is not None:raise
                time.sleep(.5)
            raise ValueError('Timp de încărcare depășit. Model oprit; fără retry automat.')
        except BaseException as e:
            report.update(status='HOLD',reason=str(e)[:400],elapsed_seconds=round(time.monotonic()-started,3),global_min_sampled=dict(self.global_min) if switch else {})
            if isinstance(e,J.JobReadbackError):report['job_readback']=e.job_readback
            if switch and self.proc is not None:
                try:report['exit_code']=self.proc.exit_status();report['process_metrics']=self.proc.metrics()
                except (OSError,ValueError,TypeError,AttributeError):pass
            try:
                report['startup_logs']=SC.capture_summary(folder)
                self.record_attempt(folder,report)
            finally:
                if switch:self.stop();self.status='HOLD'
            raise
    def receipt(self,name,obj):
        if self.run_dir is not None:
            with (self.run_dir/name).open('x',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,allow_nan=False,indent=2)
    def stop(self):
        if self.proc is not None:
            proc=self.proc;metrics=None
            try:metrics=proc.metrics()
            except (OSError,ValueError,TypeError):pass
            proc.stop();self.proc=None
            try:self.receipt('managed-stop.json',{'status':'STOPPED','process_metrics_before_stop':metrics})
            except (OSError,ValueError):pass
        if self.keyfile is not None:self.keyfile.unlink(missing_ok=True);self.keyfile=None
        if self.managed is not None:self.active=None;self.history=[]
        self.managed=None;self.status='IDLE';self.run_dir=None
    def check_managed(self):
        import cog005_product as P
        r=self.managed;need(r is not None and self.proc is not None and self.proc.alive() and P.listener(r['port'],r['pid']) and P.process_token(r['pid'])==r['token'],'Procesul gestionat nu mai este disponibil. Oprește și activează manual modelul.')
        need(fingerprint(r['path'])==r['stat'],'Fișierul modelului a fost modificat.')
    def chat_failure(self,error):
        folder=self.run_dir
        if folder is not None:
            data=dict(self.last_attempt or {});data.update(status='HOLD',phase='chat',reason=str(error)[:400],global_min_sampled=dict(self.global_min))
            try:
                if self.proc is not None:data['process_metrics']=self.proc.metrics()
                self.record_attempt(folder,data)
            except (OSError,ValueError,TypeError):self.last_attempt=data
        self.stop();self.status='HOLD'
    def complete(self,q,work):
        if self.managed is None:return super().complete(q,work)
        import cog005_product as P
        import cog004_resources as R
        try:self.check_managed();self.check_reserves()
        except (OSError,ValueError) as e:self.chat_failure(e);raise
        r=self.managed
        margin,_=R.margins(P.observed(work,'managed-gguf-chat',[]),engine=True)
        need(all(type(margin.get(k)) is int and margin[k]>=128*MIB for k in ('ram','commit')),'Marja resurselor este insuficientă; conversația nu a fost trimisă.')
        # Conservative UTF-8 byte budget, not tokenizer exact; server can refuse oversized context.
        ctx=self.profile['context'];recent=self.history[-8:];budget=max(128,ctx//2);need(len(q.encode())<=budget,'Mesaj prea lung pentru contextul ales.')
        while recent and len(json.dumps(recent,ensure_ascii=False).encode())+len(q.encode())>budget:recent=recent[2:]
        body={'model':r['alias'],'messages':[{'role':'system','content':'You are the local conversational model in BCE. Reply in the user language. No claim of native proof, persistent memory or tools.'},*recent,{'role':'user','content':q}],'stream':False,'max_tokens':min(256,ctx//4),'temperature':0.3}
        started=time.monotonic()
        try:
            obj=http_json(r['port'],'/v1/chat/completions',r['key'],body,90);self.check_managed();self.check_reserves()
        except Exception as e:
            self.chat_failure(e);raise
        need(obj.get('model')==r['alias'],'Identitate model diferită');choices=obj.get('choices');need(type(choices) is list and len(choices)==1,'Răspuns invalid');c=choices[0];m=c['message'];need(c.get('finish_reason') in ('stop','length') and m.get('role')=='assistant' and not m.get('tool_calls') and not m.get('function_call'),'Răspuns neacceptat');a=U.text_value_multiline(m.get('content'));self.history=(recent+[{'role':'user','content':q},{'role':'assistant','content':a}])[-8:]
        # Record actual observed latency and server usage only; no prompts or answers.
        self.chat_count+=1;usage=obj.get('usage');usage={k:usage[k] for k in ('prompt_tokens','completion_tokens','total_tokens') if type(usage) is dict and type(usage.get(k)) is int and usage[k]>=0}
        if self.run_dir is not None:
            data={'chat_count':self.chat_count,'model_sha256':r['sha256'],'latency_seconds':round(time.monotonic()-started,4),'server_usage':usage or None,'process_metrics':self.proc.metrics(),'global_min_sampled':dict(self.global_min),'scope':'before/after chat system samples; server usage unverified; no physical SSD or GPU budget'}
            try:
                tmp=self.run_dir/'chat-last.tmp';tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf-8');os.replace(tmp,self.run_dir/'chat-last.json')
            except (OSError,ValueError,TypeError):pass
        return a
    def public(self):
        old=super().public();proc=self.proc;managed=self.managed;status=self.status;metrics=None
        try:
            if proc is not None and status=='READY':
                if proc.alive():metrics=proc.metrics()
                else:status='STOPPED'
        except (OSError,ValueError,TypeError):pass
        return {**old,'config_notice':self.config_error,'catalog':[{'id':i,'name':r['name'],'bytes':r['size'],'gguf_version':r['version']} for i,r in self.catalog.copy().items()],'runtime':self.engine.name if self.engine else None,'runtime_candidates':self.runtime_candidates(),'managed':managed['name'] if managed else None,'owned':proc is not None,'managed_status':status,'profile':self.profile,'process_metrics':metrics,'report':str(self.run_dir) if self.run_dir else self.last_report,'last_attempt':self.last_attempt}
