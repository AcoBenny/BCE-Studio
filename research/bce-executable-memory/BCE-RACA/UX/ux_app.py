"""BCE Chat First shell: session-only chat, explicit native and local-model routes.
No external HTTP, auto-inference, model launch/download, installer or new solver.
"""
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import os
from pathlib import Path
import platform
import re
import secrets
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import webbrowser
import zipfile
import mb1_bootstrap as B
import mb1_dashboard as D

HERE=Path(__file__).resolve().parent
PINS={'mb1_bootstrap.py':'7b3e2983578bc437497261d5f11580c04d8dca4b6b573b7025b6ce7f624f5d63','mb1_dashboard.py':'aba9cda960c30d3e3101c37bc956100e80ceb5bba481add9f3070986043c0399','mb1_worker.py':'e601d959d2e972633a8302f61f7d272349ac4d115d9e183f5e9258aa59938213'}
PORTS=(8080,11434,1234,9931)
LIMIT=131072
EXAMPLE='Care este puterea circuitului pump?'

def need(ok,msg):
    if not ok: raise ValueError(msg)

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def text_value(v,max_bytes=4096):
    need(type(v) is str and 0<len(v.strip().encode('utf-8'))<=max_bytes and not any(c in v for c in '\x00\r\n'),'Text lipsă sau prea lung.');return v.strip()

def number(v,lo,hi,label):
    need(type(v) is str and re.fullmatch(r'[0-9]{1,10}',v) is not None and lo<=int(v)<=hi,label+': introdu un număr între '+str(lo)+' și '+str(hi)+'.');return v

def validate_prompt(prompt,value,mapping):
    """Validate at server boundary BEFORE old worker sees any response."""
    q=prompt['text']; value=text_value(value) if value!='' else ''
    if prompt['approval']:
        need(value=='' or (mapping and value==mapping.get('approval_sha256')),'Confirmă maparea exactă afișată sau anulează.');return value
    if q.startswith('Existing loopback port'):return number(value,1,65535,'Port local')
    if q.startswith('Listener PID'):return number(value,1,2**32-1,'PID')
    if q.startswith('Incremental RAM planning allowance'):return number(value,1,32768,'RAM MiB')
    if q.startswith('Incremental commit planning allowance'):return number(value,1,32768,'Commit MiB')
    if q.startswith('Context size'):return number(value,1,2**31-1,'Context')
    if q.startswith('Existing GGUF SHA256'):
        need(re.fullmatch('[a-f0-9]{64}',value) is not None,'SHA-256 trebuie să aibă 64 de caractere hexazecimale.');return value
    if q.startswith('Existing CPU-only'):
        need(value=='CPU','Confirmă CPU numai dacă serverul existent rulează pe CPU.');return value
    if q.startswith(('Exact server model alias','Quantization','Server version')):return text_value(value,128)
    raise ValueError('Prompt tehnic nerecunoscut. Anulează operația; nu se trimite text arbitrar.')

class LabJob(D.Job):
    def respond(self,serial,value):
        with self.lock:
            need(self.prompt is not None and self.prompt['id']==serial,'Prompt expirat')
            value=validate_prompt(self.prompt,value,self.mapping)
            return super().respond(serial,value)
    def cancel(self):
        with self.lock:
            need(self.proc is not None and self.prompt is not None,'Poți anula numai o configurare în așteptare.')
            self.prompt=None; self.status='CANCELLING'; self.proc.stdin.close()


def local_json(port,path,body=None,timeout=3):
    """Direct numeric loopback only; no DNS, proxy or redirects; bounded data."""
    need(type(port) is int and port in PORTS,'Port nepermis pentru detectare')
    need(path in ('/v1/models','/api/ps','/v1/chat/completions'),'Rută nepermisă')
    data=None if body is None else json.dumps(body,ensure_ascii=False,allow_nan=False).encode('utf-8')
    need(data is None or len(data)<=LIMIT,'Cerere prea mare')
    conn=http.client.HTTPConnection('127.0.0.1',port,timeout=timeout); start=time.monotonic()
    try:
        conn.request('GET' if data is None else 'POST',path,body=data,headers={'Accept':'application/json','Content-Type':'application/json','Connection':'close'})
        r=conn.getresponse(); need(r.status==200 and r.getheader('Content-Type','').split(';')[0].strip().lower()=='application/json','Serverul local nu a returnat JSON valid.')
        raw=bytearray()
        while True:
            need(time.monotonic()-start<=timeout,'Timp local depășit')
            part=r.read1(min(4096,LIMIT+1-len(raw)))
            if not part:break
            raw.extend(part); need(len(raw)<=LIMIT,'Răspuns prea mare')
        need(time.monotonic()-start<=timeout,'Timp local depășit')
        from cog003_converter import bounded_json
        obj=bounded_json(bytes(raw),LIMIT);need(type(obj) is dict,'Răspuns invalid');return obj
    finally:conn.close()

def listener_inventory():
    """Existing TCP listener owners, same Windows API as COG005. No port scan."""
    f=ctypes.WinDLL('iphlpapi',use_last_error=True).GetExtendedTcpTable
    f.argtypes=[ctypes.c_void_p,ctypes.POINTER(wintypes.DWORD),wintypes.BOOL,wintypes.ULONG,ctypes.c_int,wintypes.ULONG]; f.restype=wintypes.DWORD
    size=wintypes.DWORD(0);need(f(None,ctypes.byref(size),False,2,3,0)==122 and 4<=size.value<=1048576,'Inventar TCP indisponibil')
    buf=ctypes.create_string_buffer(size.value);need(f(buf,ctypes.byref(size),False,2,3,0)==0,'Inventar TCP modificat')
    count=struct.unpack_from('<I',buf.raw)[0];need(count<=(min(len(buf.raw),size.value)-4)//24,'Inventar TCP invalid')
    found={}
    for state,addr,rawport,_,_,pid in struct.iter_unpack('<6I',buf.raw[4:4+24*count]):
        port=socket.ntohs(rawport&65535)
        if state==2 and port in PORTS and socket.inet_ntoa(struct.pack('<I',addr))=='127.0.0.1':
            found.setdefault(port,set()).add(pid)
    return {p:next(iter(ids)) for p,ids in found.items() if len(ids)==1}

def model_id(v):
    return type(v) is str and 0<len(v.encode('utf-8'))<=256 and v.isprintable()

def resident_cpu(r):
    # Ollama's installed model catalog also includes cloud aliases. Only accept
    # locally resident nonempty GGUF records reporting zero VRAM. Still not
    # an independent attestation of the server or its network behavior.
    return (type(r) is dict and model_id(r.get('name')) and 'cloud' not in r['name'].casefold()
            and type(r.get('size')) is int and r['size']>0
            and type(r.get('size_vram')) is int and r['size_vram']==0
            and type(r.get('details')) is dict and r['details'].get('format')=='gguf'
            and not r.get('remote_host') and not r.get('remote_model'))

class Brain:
    def __init__(self):self.found=[];self.active=None;self.history=[]
    def discover(self):
        import cog005_product as P
        found=[]
        for port,pid in listener_inventory().items():
            try:
                token=P.process_token(pid);need(P.listener(port,pid),'Listener schimbat')
                obj=local_json(port,'/v1/models');rows=obj.get('data',[]);need(type(rows) is list and len(rows)<=64,'Catalog modele invalid')
                ids=[r.get('id') for r in rows if type(r) is dict and model_id(r.get('id')) and (not isinstance(r.get('status'),dict) or r['status'].get('value') in ('loaded','ready'))]
                # Ollama lists installed models; only currently resident ones are selectable.
                if port==11434:
                    ps=local_json(port,'/api/ps');running={r.get('name') for r in ps.get('models',[]) if resident_cpu(r)}
                    ids=[x for x in ids if x in running]
                need(P.listener(port,pid) and P.process_token(pid)==token,'Listener schimbat')
                for name in dict.fromkeys(ids):found.append({'id':secrets.token_urlsafe(16),'name':name,'port':port,'pid':pid,'token':token})
            except (OSError,ValueError,TypeError,KeyError,http.client.HTTPException):continue
        self.found=found;self.active=None;self.history=[]
    def select(self,ident,cpu):
        need(cpu is True,'Confirmă că modelul este deja încărcat local pe CPU, offline, și accepți conversația.')
        row=next((r for r in self.found if r['id']==ident),None);need(row is not None,'Modelul nu mai este în lista detectată.')
        self.check(row);self.active=row;self.history=[]
    def check(self,row):
        import cog005_product as P
        need(P.listener(row['port'],row['pid']) and P.process_token(row['pid'])==row['token'],'Serverul a fost oprit sau schimbat. Redetectează modelul.')
        if row['port']==11434:
            obj=local_json(row['port'],'/api/ps')
            need(any(resident_cpu(r) and r['name']==row['name'] for r in obj.get('models',[])),'Modelul CPU nu mai este rezident; fără încărcare automată.')
    def complete(self,q,work):
        import cog005_product as P
        import cog004_resources as R
        row=self.active;need(row is not None,'Alege un model local în Brain Manager.')
        self.check(row)
        sample=P.observed(work,'chat-existing-server',[]);margin,_=R.margins(sample,engine=True)
        need(all(margin[k] is not None and margin[k]>=n for k,n in [('ram',512*R.MIB),('commit',512*R.MIB),('storage',16*R.MIB)]),'Marja de resurse este insuficientă. Nu s-a trimis întrebarea.')
        recent=self.history[-8:]
        while recent and len(json.dumps(recent,ensure_ascii=False).encode('utf-8'))>16384:recent=recent[2:]
        body={'model':row['name'],'messages':[{'role':'system','content':'You are the local conversational model in BCE Cognitive Studio. Reply in the user language. Do not claim BCE native proof, persistent memory, tools or computer access.'},*recent,{'role':'user','content':q}], 'stream':False,'max_tokens':512,'temperature':0.3}
        obj=local_json(row['port'],'/v1/chat/completions',body,60);self.check(row)
        need(obj.get('model')==row['name'],'Identitate model diferită; răspuns neacceptat.')
        choices=obj.get('choices');need(type(choices) is list and len(choices)==1,'Răspuns model invalid')
        c=choices[0];m=c['message'];need(c.get('finish_reason') in ('stop','length') and m.get('role')=='assistant' and not m.get('tool_calls') and not m.get('function_call'),'Răspuns incomplet sau acțiune nepermisă')
        a=text_value_multiline(m.get('content'));self.history=(recent+[{'role':'user','content':q},{'role':'assistant','content':a}])[-8:]
        return a
    def public(self):
        active=self.active
        return {'models':[{'id':r['id'],'name':r['name']} for r in self.found],'active':active['name'] if active else None,'scope':'server existent; CPU declarat de utilizator; greutăți și consum per proces necalificate'}

def text_value_multiline(v,max_bytes=32768):
    need(type(v) is str and 0<len(v.strip().encode('utf-8'))<=max_bytes and '\x00' not in v,'Răspuns text invalid');return v.strip()

def identify(q):
    s=''.join(c for c in unicodedata.normalize('NFKD',q.casefold()) if not unicodedata.combining(c))
    s=' '.join(re.findall(r'[a-z0-9]+',s))
    if s in ('salut','buna','hello','hi','salut cum te numesti','cum te numesti','cine esti','who are you','hello what is your name','what is your name'):
        return 'Salut! Sunt BCE Cognitive Studio. Pot folosi motorul cognitiv pentru răspunsuri verificabile și un model local pentru conversație. Dacă nu ai un model conectat, poți încerca creierul demonstrativ.'
    return None

class App:
    def __init__(self,cog,engine,work,snapshot):
        self.cog,self.engine,self.work,self.snapshot=cog,engine,work,snapshot
        self.lab=LabJob(cog,engine,work,snapshot);self.brain=Brain();self.lock=threading.RLock();self.busy=False;self.messages=[];self.error='';self.demo=None;self.external=None;self.memory=None;self.last_native_report=None
    def idle(self):need(not self.busy and not self.lab.state()['busy'],'O operație este în curs.')
    def append(self,role,value,source):
        self.messages.append({'role':role,'text':value,'source':source});self.messages=self.messages[-40:]
    def state(self):
        with self.lock:return {'busy':self.busy or self.lab.state()['busy'],'messages':list(self.messages),'error':self.error,'brain':self.brain.public(),'native_ready':self.demo is not None or self.external is not None,'memory':self.memory,'native_report':self.last_native_report,'hardware':self.snapshot,'lab':self.lab.state()}
    def task(self,fn):
        with self.lock:
            self.idle();self.error='';self.busy=True
        def run():
            try:fn()
            except (Exception,) as exc:
                with self.lock:self.error=str(exc)[:400] or type(exc).__name__
            finally:
                with self.lock:self.busy=False
        threading.Thread(target=run,daemon=True).start()
    def native_run(self,mode,lab,q=None):
        need(self.snapshot.get('can_run') is True,'Preflight motor indisponibil. Verifică resursele.')
        out=Path(tempfile.mkdtemp(prefix='ux-native-',dir=self.work));args=[sys.executable,'-E','-s','-B','-X','utf8',str(HERE/'ux_native.py'),'--cog',str(self.cog),'--engine',str(self.engine),'--work',str(out),'--lab',str(lab),'--mode',mode]
        with (out/'worker.log').open('xb') as log:
            r=subprocess.run(args,input=json.dumps({'question':q},ensure_ascii=False).encode('utf-8') if q else b'',stdout=log,stderr=subprocess.STDOUT,cwd=self.cog,timeout=90,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        p=out/('seed-result.json' if mode=='seed' else 'product-result.json')
        need(p.is_file() and p.stat().st_size<=4*1024**2,'Motorul nu a produs un rezultat. Vezi Developer Lab; nu se reîncearcă automat.')
        result=json.loads(p.read_bytes());need(type(result) is dict,'Rezultat invalid')
        with self.lock:self.last_native_report=str(out)
        return r.returncode,result
    def seed(self):
        def go():
            lab=self.work/'demo-brain';need(not lab.exists(),'Creierul demo există deja; nu este suprascris.')
            rc,r=self.native_run('seed',lab);need(rc==0 and r.get('status')=='DEMO_READY' and r.get('engine_sha256')==B.ENGINE,'Creierul demo nu a fost validat.')
            with self.lock:self.demo=lab;self.external=None
        self.task(go)
    def attach(self,path):
        with self.lock:
            self.idle();raw=Path(text_value(path)).expanduser();need(raw.is_absolute() and not raw.drive.startswith('\\\\') and all(B.ordinary(x) for x in (raw,*raw.parents)),'Alege un director local existent, absolut, fără linkuri.')
            root=raw.resolve();installed=(Path.home()/'AppData/Local/BCEStudio').resolve()
            need(root.is_dir() and not any(root.is_relative_to(x) or x.is_relative_to(root) for x in (installed,self.cog.parent,self.work)), 'Numai laborator BCL izolat; memoria instalată este exclusă.')
            need((root/'BCL-LAB').is_file() and B.ordinary(root/'BCL-LAB') and (root/'CURRENT').is_file() and B.ordinary(root/'CURRENT'),'Laborator BCL existent obligatoriu')
            need((root/'BCL-LAB').stat().st_size==8 and (root/'BCL-LAB').read_bytes()==b'BCL-MB3\n','Marker laborator invalid');self.external=root
    def chat(self,q,route):
        need(route in ('native','model'),'Rută necunoscută');q=text_value_multiline(q,4096) if route=='model' else text_value(q,512)
        with self.lock:
            self.idle();self.error='';self.append('user',q,'Tu')
            intro=identify(q)
            if intro:self.append('assistant',intro,'BCE · mesaj de interfață');return
            if route=='native' and not (self.demo or self.external):self.append('assistant','Activează un creier cognitiv în Brain Manager. Pentru conversație liberă, conectează un model local.','BCE · ghid');return
            if route=='model' and self.brain.active is None:self.append('assistant','Nu este conectat un model local. Deschide Brain Manager și alege unul deja pornit.','BCE · ghid');return
            def go():
                if route=='model':answer=self.brain.complete(q,self.work);source='LLM local · fără dovadă nativă'
                else:
                    rc,r=self.native_run('query',self.external or self.demo,q)
                    with self.lock:self.memory=r.get('memory')
                    if rc or r.get('status')!='DIRECT_RESULT' or r.get('native')!='COMPLETE' or r.get('engine_sha256')!=B.ENGINE:answer=r.get('reason') or 'Motorul nu a confirmat răspunsul.';source='BCE · fără dovadă nouă'
                    else:
                        answers=r.get('answers',[]);need(type(answers) is list and answers,'Răspuns nativ lipsă')
                        answer='\n'.join((' / '.join(str(v) for v in x['values'])+' (verificat)') if x['status']=='OK' and x['verified'] is True else x['status'] for x in answers);source='BCE · rezultat nativ, revizuire în rapoarte'
                with self.lock:self.append('assistant',answer,source)
            self.task(go)


def handler(app,token,origin):
    Base=D.handler(app.lab,app.snapshot,token,origin)
    class Handler(Base):
        def do_GET(self):
            if not self.host():return self.reply(403,{'error':'Host refused'})
            static={'/':('ux.html','text/html'),'/style.css':('ux.css','text/css'),'/app.js':('ux.js','text/javascript')}
            if self.path in static:
                name,kind=static[self.path];return self.reply(200,(HERE/name).read_bytes(),kind+'; charset=utf-8')
            if self.path=='/state' and self.authorized():return self.reply(200,app.state())
            return self.reply(403,{'error':'Route or token refused'})
        def do_POST(self):
            if not self.authorized() or self.headers.get('Origin')!=origin:return self.reply(403,{'error':'Origin or token refused'})
            try:
                need(self.headers.get('Content-Type')=='application/json','JSON required');n=int(self.headers.get('Content-Length','0'));need(0<n<=D.LIMIT,'Request cap');b=json.loads(self.rfile.read(n));need(type(b) is dict,'Object required')
                path=self.path
                with app.lock:
                    if path=='/chat' and set(b)=={'text','route'}:app.chat(b['text'],b['route'])
                    elif path=='/discover' and not b:app.task(app.brain.discover)
                    elif path=='/select' and set(b)=={'id','cpu'}:app.idle();app.brain.select(b['id'],b['cpu'])
                    elif path=='/seed' and not b:app.seed()
                    elif path=='/attach' and set(b)=={'path'}:app.attach(b['path'])
                    elif path=='/clear' and not b:app.idle();app.messages=[];app.brain.history=[];app.error=''
                    elif path=='/refresh' and not b:app.task(app.lab.refresh)
                    elif path=='/lab/start' and set(b)=={'mode'}:app.idle();need(b['mode'] in ('1','2'),'Test necunoscut');app.lab.start(b['mode'])
                    elif path=='/lab/reply' and set(b)=={'id','value'}:app.lab.respond(b['id'],b['value'])
                    elif path=='/lab/cancel' and not b:app.lab.cancel()
                    elif path=='/close' and not b:
                        app.idle();self.reply(200,{'status':'CLOSED'});threading.Thread(target=self.server.shutdown,daemon=True).start();return
                    else:raise ValueError('Acțiune necunoscută')
                self.reply(200,{'status':'OK'})
            except (ValueError,OSError,TypeError,KeyError,http.client.HTTPException) as e:self.reply(400,{'error':str(e)[:400]})
    return Handler

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path);p.add_argument('--no-browser',action='store_true');a=p.parse_args()
    need(os.name=='nt' and sys.version_info>=(3,12) and struct.calcsize('P')==8 and platform.machine().lower() in ('amd64','x86_64'),'Windows x64 Python 3.12+ necesar')
    for n,h in PINS.items():need(B.ordinary(HERE/n) and sha(HERE/n)==h,'MB1 source changed')
    cog,engine,work=B.prepare(B.source_choice(a.source),HERE/'candidate-raca.exe')
    snapshot=D.probe(cog,work);D.write(work/'hardware-preflight.json',snapshot);app=App(cog,engine,work,snapshot)
    server=ThreadingHTTPServer(('127.0.0.1',0),BaseHTTPRequestHandler);origin='http://127.0.0.1:'+str(server.server_port);token=secrets.token_urlsafe(32);server.RequestHandlerClass=handler(app,token,origin)
    url=origin+'/#'+token;print('BCE Chat:',url,flush=True)
    if not a.no_browser:webbrowser.open(url)
    app.task(app.brain.discover)  # metadata only, never inference or admission
    try:server.serve_forever()
    finally:server.server_close()
    return 0

if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,TypeError,zipfile.BadZipFile,subprocess.SubprocessError) as e:print('HOLD:',str(e)[:500]);raise SystemExit(2)
