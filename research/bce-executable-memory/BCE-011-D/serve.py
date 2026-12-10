"""Read-only HTTP adapter; all deductions from bounded native Rust worker.
Trusted synthetic DB only, no exposed mutation or arbitrary paths.
"""
import argparse,json,sys,tempfile,socket,subprocess
from pathlib import Path
from http.server import HTTPServer,BaseHTTPRequestHandler
from supervisor import bounded
HERE=Path(__file__).resolve().parent
SC={'voltage':['obj','U'],'resistance':['obj','R'],'current':['obj','I'],'power':['obj','P'],'edge':['obj','obj'],'reach':['obj','obj']}
def fact(*a):return {'kind':'fact','atom':list(a)}
def rule(h,b,g=()):return {'kind':'rule','head':h,'body':b,'guards':list(g)}
FIX=[fact('voltage','c1','30'),fact('resistance','c1','5'),rule(['current','?c','?i'],[['voltage','?c','?u'],['resistance','?c','?r']],[['calc','div','I','?u','?r','?i']]),rule(['power','?c','?p'],[['voltage','?c','?u'],['current','?c','?i']],[['calc','mul','P','?u','?i','?p']]),fact('edge','a','b'),fact('edge','b','c'),rule(['reach','?x','?y'],[['edge','?x','?y']]),rule(['reach','?x','?z'],[['reach','?x','?y'],['edge','?y','?z']])]
def seed(exe,db):
    raw=''.join(json.dumps({'op':'add','body':b})+'\n' for b in FIX)+json.dumps({'op':'snapshot'})+'\n'
    p=subprocess.run([str(exe),str(db),json.dumps(SC),'--write'],input=raw,text=True,encoding='utf-8',capture_output=True,check=True,timeout=20)
    rows=[json.loads(x) for x in p.stdout.splitlines()];assert len(rows)==len(FIX)+1 and all(r['status']=='OK' for r in rows),rows
    return rows[-1]['value']
def serve(exe,port):
    with tempfile.TemporaryDirectory() as d:
        db=Path(d)/'fixture.db';snap=seed(exe,db);roots=[0]*64
        for row in snap['cells']:
            if row['active']:roots[(row['slot']-1)>>8]+=1
        class Handler(BaseHTTPRequestHandler):
            protocol_version='HTTP/1.0'
            def setup(self):super().setup();self.connection.settimeout(2)
            def allowed(self):
                h=f'127.0.0.1:{self.server.server_port}';return self.headers.get_all('Host')==[h] and (self.headers.get_all('Origin') or []) in ([],['http://'+h])
            def send(self,value,code=200,typ='application/json'):
                raw=value if isinstance(value,bytes) else json.dumps(value,allow_nan=False).encode();self.send_response(code);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'");self.end_headers();self.wfile.write(raw)
            def do_GET(self):
                if not self.allowed():self.send({},403);return
                if self.path=='/':self.send((HERE/'reader.html').read_bytes(),typ='text/html; charset=utf-8')
                elif self.path=='/matrix':self.send({'roots':roots})
                else:self.send({},404)
            def do_POST(self):
                if not self.allowed():self.send({},403);return
                if self.path!='/query' or self.headers.get('Content-Type')!='application/json' or self.headers.get_all('Transfer-Encoding'):self.send({},415);return
                try:
                    ns=self.headers.get_all('Content-Length') or [];assert len(ns)==1 and ns[0].isdigit();n=int(ns[0]);assert 1<=n<=4096;raw=self.rfile.read(n);assert len(raw)==n;v=json.loads(raw);assert isinstance(v,dict) and {'goal'}<=set(v)<={'goal','route'} and isinstance(v['goal'],list) and v.get('route','auto') in ('auto','tree','horn','inverted')
                except (AssertionError,ValueError,TypeError,RecursionError,socket.timeout):self.send({},400);return
                r=bounded([exe,db,json.dumps(SC),'--gate'],{'op':'query','goal':v['goal'],'route':v.get('route','auto'),'budget':20000,'trace':True});a=r.get('response',{});self.send(a.get('value',{'status':'HOLD','reason':a.get('reason',r.get('reason','worker failed')),'matches':[],'proof':[],'events':[]}))
            def log_message(self,*a):pass
        with HTTPServer(('127.0.0.1',port),Handler) as h:
            print(f'http://127.0.0.1:{h.server_port}',flush=True);h.serve_forever()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('exe',type=Path);p.add_argument('--port',type=int,default=8765);a=p.parse_args();serve(a.exe.resolve(),a.port)
