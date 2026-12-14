"""Chat First with managed local GGUF. Retains the exact UX and Developer Lab paths."""
import argparse, http.client, json, os, platform, secrets, struct, subprocess, sys, threading, webbrowser, zipfile
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import ux_app as U
import gguf_manager as G
import report_tools as RT

HERE=Path(__file__).resolve().parent
B,D=U.B,U.D

class App(U.App):
    def __init__(self,cog,engine,work,snapshot):
        super().__init__(cog,engine,work,snapshot);self.brain=G.ManagedBrain(cog,work,snapshot)
    def choose(self,kind,path=None,consent=False):
        def go():
            value=path if path else G.pick(kind)
            if not value:return
            if kind=='model':self.brain.add(value)
            else:self.brain.set_runtime(value,consent)
        self.task(go)

def handler(app,token,origin):
    Base=U.handler(app,token,origin)
    class Handler(Base):
        def do_GET(self):
            static={'/':('gguf.html','text/html'),'/app.js':('gguf.js','text/javascript'),'/style.css':('adaptive.css','text/css')}
            if self.path not in static:return super().do_GET()
            if not self.host():return self.reply(403,{'error':'Host refused'})
            name,kind=static[self.path];return self.reply(200,(HERE/name).read_bytes(),kind+'; charset=utf-8')
        def do_POST(self):
            if self.path not in ('/gguf/add','/gguf/runtime','/gguf/start','/gguf/stop','/gguf/cancel','/gguf/scan','/close'):return super().do_POST()
            if not self.authorized() or self.headers.get('Origin')!=origin:return self.reply(403,{'error':'Origin or token refused'})
            try:
                U.need(self.headers.get('Content-Type')=='application/json','JSON required');n=int(self.headers.get('Content-Length','0'));U.need(0<n<=D.LIMIT,'Request cap');b=json.loads(self.rfile.read(n));U.need(type(b) is dict,'Object required')
                with app.lock:
                    p=self.path
                    if p=='/gguf/cancel' and not b:
                        app.brain.cancel();self.reply(200,{'status':'OK'});return
                    app.idle()
                    if p=='/gguf/add' and set(b) in (set(),{'path'}):app.choose('model',U.text_value(b['path']) if 'path' in b else None)
                    elif p=='/gguf/runtime' and set(b) in ({'consent'},{'consent','path'}):
                        U.need(b['consent'] is True,'Confirmă runtime-ul CPU de încredere.');app.choose('runtime',U.text_value(b['path']) if 'path' in b else None,True)
                    elif p=='/gguf/start' and set(b)=={'id','consent'}:
                        U.need(b['consent'] is True,'Confirmă pornirea locală a modelului.');ident=U.text_value(b['id'],64);app.task(lambda:app.brain.start(ident))
                    elif p=='/gguf/stop' and not b:app.task(app.brain.stop)
                    elif p=='/gguf/scan' and not b:app.task(app.brain.scan)
                    elif p=='/close' and not b:
                        app.brain.stop();self.reply(200,{'status':'CLOSED'});threading.Thread(target=self.server.shutdown,daemon=True).start();return
                    else:raise ValueError('Acțiune necunoscută')
                self.reply(200,{'status':'OK'})
            except (ValueError,OSError,TypeError,KeyError,http.client.HTTPException) as e:self.reply(400,{'error':str(e)[:400]})
    return RT.wrap(Handler,app,origin,HERE,D.LIMIT)

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path);p.add_argument('--no-browser',action='store_true');a=p.parse_args()
    U.need(os.name=='nt' and sys.version_info>=(3,12) and struct.calcsize('P')==8 and platform.machine().lower() in ('amd64','x86_64'),'Windows x64 Python 3.12+ necesar')
    for n,h in U.PINS.items():U.need(B.ordinary(HERE/n) and U.sha(HERE/n)==h,'MB1 source changed')
    cog,engine,work=B.prepare(B.source_choice(a.source),HERE/'candidate-raca.exe');snapshot=D.probe(cog,work);D.write(work/'hardware-preflight.json',snapshot);app=App(cog,engine,work,snapshot)
    server=ThreadingHTTPServer(('127.0.0.1',0),BaseHTTPRequestHandler);origin='http://127.0.0.1:'+str(server.server_port);token=secrets.token_urlsafe(32);server.RequestHandlerClass=handler(app,token,origin)
    url=origin+'/#'+token;print('BCE Chat + GGUF:',url,flush=True)
    if not a.no_browser:webbrowser.open(url)
    def initialize():
        app.brain.restore();app.brain.discover()
    app.task(initialize)  # metadata only
    try:server.serve_forever()
    finally:server.server_close();app.brain.stop()
    return 0

if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,TypeError,zipfile.BadZipFile,subprocess.SubprocessError) as e:print('HOLD:',str(e)[:500]);raise SystemExit(2)
