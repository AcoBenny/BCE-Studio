"""One-screen local BCE product UI, over the retained COG005 entry point.
No external HTTP or model launch; only explicit existing COG modes are dispatched.
"""
import csv
import ctypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import platform
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser

HERE = Path(__file__).resolve().parent
LIMIT = 16384
MODES = {'1': 'Deterministic', '2': 'Combined pilot', '3': 'Direct query'}


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def write(path, obj):
    with path.open('x', encoding='utf-8') as f:
        json.dump(obj, f, indent=2, allow_nan=False)


def probe(cog, work):
    """Real host observations, never engine-specific GPU admission."""
    sys.path.insert(0, str(cog))
    import cog004_resources as R
    import cog005_product as P
    import sqlite3
    import ssl  # Required standard library extension; not a network request.
    with sqlite3.connect(':memory:') as db:
        need(db.execute('select 48').fetchone() == (48,), 'SQLite dependency HOLD')
    s = P.observed(work, 'mb1-system-preflight', [])
    margin, floors = R.margins(s, engine=True)
    metadata, _ = R.margins(s)
    native = all(margin[k] is not None and margin[k] >= n for k,n in
                 [('ram',512*R.MIB),('commit',512*R.MIB),('storage',16*R.MIB)])
    # Only inventory NVIDIA GPUs via an existing system-installed tool, not an
    # arbitrary executable on PATH and not an inference/driver setup command.
    gpu = {'status':'UNOBSERVED','devices':[], 'engine_budget_bytes':None}
    k = ctypes.WinDLL('kernel32', winmode=0x800)
    system = ctypes.create_unicode_buffer(32768)
    n = k.GetSystemDirectoryW(system,len(system))
    need(0<n<len(system),'Windows system directory unavailable')
    system = Path(system.value)
    paths = [system/'nvidia-smi.exe',
             Path(os.environ.get('ProgramFiles', r'C:\Program Files'))/'NVIDIA Corporation/NVSMI/nvidia-smi.exe']
    tool = next((p for p in paths if p.is_file() and not p.is_symlink()), None)
    if tool is not None:
        try:
            r = subprocess.run([str(tool),'--query-gpu=name,memory.total,memory.free,driver_version','--format=csv,noheader,nounits'],
                               capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=5,check=False,
                               cwd=work,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if r.returncode == 0 and len(r.stdout) <= LIMIT:
                rows = list(csv.reader(r.stdout.splitlines(),skipinitialspace=True))
                need(0<len(rows)<=16 and all(len(row)==4 for row in rows),'GPU inventory format')
                for name,total,free,driver in rows:
                    total,free=int(total),int(free)
                    need(0<=free<=total<=2**30,'GPU inventory values')
                    gpu['devices'].append({'name':name[:128],'total_mib':total,'free_mib':free,'driver':driver[:64]})
                gpu['status']='GLOBAL_TELEMETRY_ONLY'
        except (OSError,ValueError,subprocess.SubprocessError):
            gpu={'status':'UNOBSERVED','devices':[],'engine_budget_bytes':None}
    # The existing candidate imports the central VC CRT. Probe only a system copy;
    # the actual child loader/proof remains a separate physical obligation.
    crt = 'HOLD_SYSTEM_CRT_UNOBSERVED'
    try:
        from ctypes import wintypes
        expected = system/'vcruntime140.dll'
        need(expected.is_file() and not expected.is_symlink(),'System CRT missing')
        dll = ctypes.WinDLL(str(expected), winmode=0x800)
        k.GetModuleFileNameW.argtypes=[wintypes.HMODULE,wintypes.LPWSTR,wintypes.DWORD]
        k.GetModuleFileNameW.restype=wintypes.DWORD
        buf=ctypes.create_unicode_buffer(32768);n=k.GetModuleFileNameW(dll._handle,buf,len(buf))
        need(0<n<len(buf) and Path(buf.value).resolve()==expected.resolve(),'System CRT module mismatch')
        crt = 'SYSTEM_LOAD_OBSERVED'
    except (OSError,AttributeError,ValueError):
        pass
    return {'cpu_logical':os.cpu_count(),'architecture':platform.machine(),'os':platform.system(),
            'python':platform.python_version(),'sqlite':'PASS_IN_MEMORY','crt':crt,
            'sample':s,'planning_margins':margin,'reserve_floors':floors,
            'cache_payload_cap_bytes':min(4*R.MIB,metadata['ram']) if metadata['ram'] is not None else 0,
            'gpu':gpu,'route':'CPU_ONLY; GPU NOT_ADMITTED','physical_ssd':'UNOBSERVED',
            'native_planning_fit':native,'can_run':native and crt=='SYSTEM_LOAD_OBSERVED',
            'scope':'system-level preflight, not physical qualification or peak usage'}


class Job:
    def __init__(self, cog, engine, work, snapshot):
        self.cog,self.engine,self.work,self.snapshot=cog,engine,work,snapshot
        self.lock=threading.RLock();self.proc=None;self.thread=None;self.prompt=None
        self.lines=[];self.mapping=None;self.result=None;self.mode=None;self.status='IDLE';self.path=None
        self.serial=0;self.model_used=False;self.pending_choice=None;self.refreshes=0

    def state(self):
        with self.lock:
            return {'status':self.status,'mode':self.mode,'prompt':self.prompt,'mapping':self.mapping,
                    'lines':list(self.lines[-20:]),'result':self.result,'report':str(self.path) if self.path else None,
                    'busy':self.proc is not None,'model_attempted_this_session':self.model_used}

    def start(self, mode):
        with self.lock:
            need(mode in MODES,'Unknown mode')
            need(self.proc is None,'One active operation only')
            need(self.snapshot['can_run'],'Dependency or resource preflight HOLD; no native launch')
            need(mode!='2' or not self.model_used,'Combined pilot already attempted in this session; no replay')
            self.path=Path(tempfile.mkdtemp(prefix='run-',dir=self.work));self.mode=mode
            self.lines=[];self.mapping=None;self.prompt=None;self.result=None
            self.pending_choice=mode;self.status='RUNNING'
            if mode=='2':self.model_used=True
            cmd=[sys.executable,'-E','-s','-B','-X','utf8','-u',str(HERE/'mb1_worker.py'),
                 '--cog',str(self.cog),'--engine',str(self.engine),'--work',str(self.path)]
            try:
                self.proc=subprocess.Popen(cmd,cwd=self.cog,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',bufsize=1,
                    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            except OSError:
                self.status='HOLD_START';self.pending_choice=None;raise
            self.thread=threading.Thread(target=self.read, args=(self.proc,),daemon=True);self.thread.start()

    def refresh(self):
        with self.lock:
            need(self.proc is None, 'Operation running')
            fresh = probe(self.cog,self.work)
            self.refreshes+=1
            write(self.work/f'hardware-refresh-{self.refreshes}.json',fresh)
            self.snapshot.clear();self.snapshot.update(fresh)

    def send(self, value):
        need(type(value) is str and len(value.encode('utf-8'))<=4096 and '\x00' not in value and '\r' not in value and '\n' not in value,'Invalid response')
        self.proc.stdin.write(json.dumps(value,ensure_ascii=True)+'\n');self.proc.stdin.flush()

    def respond(self, serial, value):
        with self.lock:
            need(self.proc is not None and self.prompt is not None and type(serial) is int and serial==self.prompt['id'],'Stale prompt')
            # Never auto-fill CPU consent or exact mapping approval.
            if self.prompt['approval']:
                need(value=='' or (self.mapping and value==self.mapping.get('approval_sha256')),'Approval must be exact or empty to stop')
            self.send(value);self.prompt=None;self.status='RUNNING'

    def read(self, proc):
        try:
            for line in proc.stdout:
                line=line.rstrip('\r\n')
                with self.lock:
                    if line.startswith('BCE_PROMPT '):
                        question=json.loads(line[11:]);need(type(question) is str and len(question)<=2000,'Prompt protocol')
                        if self.pending_choice is not None:
                            need(question.startswith('BCE: 1 deterministic fixture'), 'Unexpected initial prompt')
                            self.send(self.pending_choice);self.pending_choice=None
                        else:
                            self.serial+=1;self.prompt={'id':self.serial,'text':question,'approval':question.startswith('Confirm the exact mapping')}
                            self.status='WAITING_FOR_USER'
                    else:
                        # Existing COG003 pilot emits the exact mapping and digest before approval.
                        if len(line)<=LIMIT and line.startswith('{'):
                            try:
                                item=json.loads(line)
                                digest=item.get('approval_sha256') if isinstance(item,dict) else None
                                if (type(digest) is str and len(digest)==64 and all(c in '0123456789abcdef' for c in digest)
                                    and type(item.get('goals')) is list):
                                    self.mapping={'goals':item['goals'],'approval_sha256':digest}
                            except (ValueError,TypeError):pass
                        self.lines.append(line[:2000]);self.lines=self.lines[-30:]
            code=proc.wait()
            with self.lock:
                path=self.path/'product-result.json'
                if path.is_file() and path.stat().st_size<=4*1024**2:
                    obj=json.loads(path.read_bytes());self.result={k:obj.get(k) for k in
                        ('status','reason','native','answers','native_cost','model_calls','gpu_vram','physical_ssd','paired_report','memory','dispatch','model_dispatch')}
                    if obj.get('paired_report')=='paired/result.json':
                        pair=self.path/'paired/result.json'
                        if pair.is_file() and pair.stat().st_size<=4*1024**2:
                            p=json.loads(pair.read_bytes());self.result['paired']={k:p.get(k) for k in ('status','cognitive','baseline','model_attempts')}
                self.status='COMPLETE' if code==0 and self.result is not None and self.result.get('status') in ('PASS_DETERMINISTIC_FIXTURE','DIRECT_RESULT','PAIRED_OBSERVATION_COMPLETE') else 'HOLD'
        except (OSError,ValueError,TypeError,KeyError) as e:
            with self.lock:self.status='HOLD_PROTOCOL';self.lines.append(str(e)[:400])
            # Closing the input allows a waiting child to fail closed. No auto retry.
            if proc.stdin:proc.stdin.close()
            proc.wait()
        finally:
            with self.lock:self.prompt=None;self.proc=None;self.pending_choice=None
            for stream in (proc.stdin,proc.stdout):
                if stream:stream.close()


HTML = '''<!doctype html><html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BCE Cognitive Studio</title><link rel="stylesheet" href="/style.css"></head><body><main><header><div class="orb" aria-hidden="true"></div><div><h1>BCE Cognitive Studio</h1><p>MB1 · offline · candidat experimental</p></div><span id="status">IDLE</span></header><section><h2>Resurse și disponibilitate</h2><div id="metrics" class="metrics"></div><p id="gate"></p><button id="refresh">Reverifică resursele</button></section><section><h2>Operație</h2><div class="pillars"><span>Main Brain · motor nativ</span><span>Second Brain · memorie derivată</span><span>Converter · LLM opțional</span></div><div class="actions"><button data-mode="1">Determinist</button><button data-mode="2">Pilot combinat</button><button data-mode="3">Interogare memorie</button></div><p>LLM opțional. Nicio inferență sau activare GPU la pornire. Pilotul necesită acord explicit și un server CPU local existent.</p></section><section id="prompt" hidden><h2>Confirmare / configurare</h2><p id="question"></p><pre id="mapping" hidden></pre><form id="reply"><label for="value">Răspuns</label><input id="value" autocomplete="off" maxlength="4096"><button type="submit">Confirmă răspunsul</button><button type="button" id="decline">Trimite gol / oprește</button></form></section><section><h2>Rezultat și dovezi</h2><div id="summary" class="metrics"></div><pre id="answers">Nicio operație executată.</pre><details><summary>Date tehnice și raport local</summary><pre id="result"></pre><p id="path"></p><pre id="log"></pre></details></section><footer><button id="close">Închide BCE</button><span id="error" role="alert"></span></footer></main><script src="/app.js"></script></body></html>'''
CSS = '''*{box-sizing:border-box}body{margin:0;background:#05070c;color:#e6edf9;font:15px system-ui,sans-serif}main{max-width:1180px;margin:0 auto;padding:18px;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.15fr);gap:12px}header,section:first-of-type,#prompt,footer{grid-column:1/-1}header{display:flex;align-items:center;gap:14px}h1{font-size:24px;margin:0}h2{font-size:16px;margin:0 0 12px}p{color:#a6b8d5;font-size:13px;line-height:1.55}.orb{width:44px;height:44px;border-radius:50%;background:radial-gradient(circle at 30% 25%,#8fe0ff,#1d4de3 48%,#071229 80%);box-shadow:0 0 28px #1657c5}#status{margin-left:auto;border:1px solid #33568d;border-radius:20px;padding:8px 12px;color:#c0dbff}section{margin:0;background:linear-gradient(140deg,#111c30aa,#0b1322);border:1px solid #253b5c;border-radius:14px;padding:18px}.metrics,.actions{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}.metric{border:1px solid #243b60;background:#0a1220;border-radius:9px;padding:10px}.metric b{display:block;color:#a6b8d5;font-size:12px}.metric span{display:block;margin-top:5px;font-size:17px}button,input{font:inherit;border:1px solid #4265aa;border-radius:9px;background:#10254c;color:#eef6ff;padding:11px 14px}.pillars{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px}.pillars span{color:#b6cdf3;font-size:12px;border:1px solid #293e5f;border-radius:20px;padding:6px 10px}button:hover:not(:disabled){background:#1b3c70;cursor:pointer}button:disabled{opacity:.42}input{width:100%;margin:7px 0 10px;background:#080e1a}pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:320px;overflow:auto;color:#c2d6f5;font-size:12px}footer{display:flex;align-items:center;gap:15px}#error{color:#ffb1ab}button:focus-visible,input:focus-visible{outline:2px solid #80b7ff;outline-offset:2px}@media(max-width:750px){main{grid-template-columns:1fr;padding:12px}section{grid-column:1/-1}}'''
JS = '''"use strict";const $=id=>document.getElementById(id);let token=location.hash.slice(1), current=null, snapshot=null;const headers={"X-BCE-Token":token};async function call(path,body){let o={headers};if(body!==undefined)o={method:"POST",headers:{...headers,"Content-Type":"application/json"},body:JSON.stringify(body)};const r=await fetch(path,o);const j=await r.json();if(!r.ok)throw Error(j.error||"HOLD");return j}function showMetric(name,value,area="metrics"){const d=document.createElement("div");d.className="metric";const b=document.createElement("b"),s=document.createElement("span");b.textContent=name;s.textContent=value;d.append(b,s);$(area).append(d)}const gib=x=>Number.isFinite(x)?(x/1073741824).toFixed(2)+" GiB":"Necunoscut";function render(s){current=s.job;snapshot=s.hardware;$("status").textContent=current.status;$("metrics").replaceChildren();showMetric("CPU logic",String(snapshot.cpu_logical??"Necunoscut"));showMetric("RAM disponibil",gib(snapshot.sample.ram));showMetric("Commit disponibil",gib(snapshot.sample.commit));showMetric("Spațiu disponibil",gib(snapshot.sample.storage));showMetric("GPU (inventar)",snapshot.gpu.devices.map(x=>x.name+" / "+x.free_mib+" MiB liberi").join(", ")||"Necunoscut");showMetric("Backend admis","CPU (planificare)");$("gate").textContent=snapshot.can_run?"Preflight de dependențe și resurse: disponibil. Calificarea fizică rămâne deschisă.":"HOLD: dependențe / resurse. CRT: "+snapshot.crt;document.querySelectorAll("[data-mode]").forEach(b=>b.disabled=current.busy||!snapshot.can_run||(b.dataset.mode==="2"&&current.model_attempted_this_session));$("close").disabled=current.busy;$("refresh").disabled=current.busy;$("prompt").hidden=!current.prompt;if(current.prompt){$("question").textContent=current.prompt.text;$("mapping").hidden=!current.prompt.approval;$("mapping").textContent=current.mapping?JSON.stringify(current.mapping,null,2):"Nicio mapare validă afișată";if($("value").dataset.id!==String(current.prompt.id)){$("value").value="";$("value").dataset.id=String(current.prompt.id)}}$("summary").replaceChildren();const r=current.result;if(r){showMetric("Execuție",r.status||"HOLD","summary");showMetric("Motor nativ",r.native||"NOT_RUN","summary");showMetric("Apeluri LLM",String(r.model_calls??"Necunoscut"),"summary");showMetric("Memorie",r.memory?.tier||"NOT_RUN","summary");}const answers=r?.answers||r?.paired?.cognitive?.answers;$("answers").textContent=answers?answers.map(x=>JSON.stringify(x.goal)+" : "+x.status+(x.verified?" | "+x.values.join(", ")+" | verificat":"")).join("\\n"):(r?.reason||"Nicio dovadă nouă de execuție.");$("result").textContent=r?JSON.stringify(r,null,2):"";$("path").textContent=current.report||"";$("log").textContent=current.lines.join("\\n")}async function poll(){try{render(await call("/state"))}catch(e){$("error").textContent=e.message}setTimeout(poll,700)}async function action(path,body){try{$("error").textContent="";await call(path,body);render(await call("/state"))}catch(e){$("error").textContent=e.message}}document.querySelectorAll("[data-mode]").forEach(b=>b.onclick=()=>action("/start",{mode:b.dataset.mode}));$("reply").onsubmit=e=>{e.preventDefault();if(current?.prompt)action("/reply",{id:current.prompt.id,value:$("value").value})};$("decline").onclick=()=>{if(current?.prompt)action("/reply",{id:current.prompt.id,value:""})};$("refresh").onclick=()=>action("/refresh",{});$("close").onclick=async()=>{try{await call("/close",{});$("status").textContent="CLOSED"}catch(e){$("error").textContent=e.message}};poll();'''


def handler(job, snapshot, token, origin):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup();self.connection.settimeout(5)
        def log_message(self,*args):pass
        def reply(self,code,body,kind='application/json; charset=utf-8'):
            data=body if isinstance(body,bytes) else json.dumps(body,ensure_ascii=True,allow_nan=False).encode('utf-8')
            self.send_response(code);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY')
            self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
            self.end_headers();self.wfile.write(data)
        def host(self):return self.headers.get('Host')==origin.removeprefix('http://')
        def authorized(self):
            value=self.headers.get('X-BCE-Token','')
            return self.host() and value.isascii() and len(value)==len(token) and secrets.compare_digest(value,token)
        def do_GET(self):
            if not self.host():return self.reply(403,{'error':'Host refused'})
            static={'/':(HTML,'text/html'),'/style.css':(CSS,'text/css'),'/app.js':(JS,'text/javascript')}
            if self.path in static:
                body,kind=static[self.path];return self.reply(200,body.encode('utf-8'),kind+'; charset=utf-8')
            if self.path=='/state' and self.authorized():
                with job.lock:data={'job':job.state(),'hardware':dict(snapshot)}
                return self.reply(200,data)
            self.reply(403,{'error':'Route or token refused'})
        def do_POST(self):
            if not self.authorized() or self.headers.get('Origin')!=origin:return self.reply(403,{'error':'Origin or token refused'})
            try:
                need(self.headers.get('Content-Type')=='application/json','JSON required')
                n=int(self.headers.get('Content-Length','0'));need(0<n<=LIMIT,'Request cap')
                body=json.loads(self.rfile.read(n));need(type(body) is dict,'Object required')
                if self.path=='/start' and set(body)=={'mode'}:job.start(body['mode'])
                elif self.path=='/reply' and set(body)=={'id','value'}:job.respond(body['id'],body['value'])
                elif self.path=='/refresh' and not body:job.refresh()
                elif self.path=='/close' and not body:
                    need(not job.state()['busy'],'Operation still running')
                    self.reply(200,{'status':'CLOSED'});threading.Thread(target=self.server.shutdown,daemon=True).start();return
                else:raise ValueError('Unknown action')
                self.reply(200,{'status':'OK'})
            except (ValueError,OSError,TypeError,KeyError) as e:self.reply(400,{'error':str(e)[:400]})
    return Handler


def serve(cog, engine, work, no_browser=False):
    snapshot=probe(cog,work);write(work/'hardware-preflight.json',snapshot)
    job=Job(cog,engine,work,snapshot);token=secrets.token_urlsafe(32)
    # Server is created before constructing the final Host/Origin gate.
    server=ThreadingHTTPServer(('127.0.0.1',0),BaseHTTPRequestHandler)
    origin='http://127.0.0.1:'+str(server.server_port)
    server.RequestHandlerClass=handler(job,snapshot,token,origin)
    url=origin+'/#'+token;print('BCE local:',url,flush=True)
    if not no_browser:webbrowser.open(url)
    try:server.serve_forever()
    finally:
        server.server_close()
        # Never kill the user's existing model server. Closing child stdin stops
        # pending confirmations; actual in-flight work has its original bounds.
        with job.lock:
            if job.proc is not None and job.proc.stdin is not None:job.proc.stdin.close()
    return 0
