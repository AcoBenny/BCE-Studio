"""Synthetic read-only Reader; bounded query process per request. No warm cache.
Loopback only; no hard cap for HTTP parent or Windows filesystem claimed.
"""
import argparse,json,tempfile,os,sys,socket
from pathlib import Path
from http.server import HTTPServer,BaseHTTPRequestHandler
from runtime import Runtime
from test_core import S,fixture,G
from envelope import run

FROZEN=Path(__file__).resolve().parent.parent/'BCE-009'
def serve(port):
    with tempfile.TemporaryDirectory() as d:
        db=Path(d)/'demo.db';e=Runtime(db,S);fixture(e)
        e.rule(['current','?c','?i'],[['voltage','?c','?u'],['resistance','?c','?r']],[['calc','div','I','?u','?r','?i']])
        e.rule(['power','?c','?p'],[['voltage','?c','?u'],['current','?c','?i']],[['calc','mul','P','?u','?i','?p']])
        e.fact('voltage','c1','30');e.fact('resistance','c1','5');e.close()
        class Handler(BaseHTTPRequestHandler):
            protocol_version='HTTP/1.0'
            def setup(self):
                super().setup();self.connection.settimeout(2)
            def allowed(self):
                hosts=self.headers.get_all('Host') or [];origins=self.headers.get_all('Origin') or [];expected=f'127.0.0.1:{self.server.server_port}'
                return hosts==[expected] and origins in ([],['http://'+expected])
            def send(self,data,typ='application/json',status=200):
                if not isinstance(data,bytes):data=json.dumps(data,allow_nan=False).encode()
                self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Connection','close');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'");self.end_headers();self.wfile.write(data)
            def packet(self,g,mode):
                r=run({'path':str(db),'schema':S,'goal':g,'mode':mode,'budget':20000 if mode in ('auto','tree') else 16384})
                if 'packet' in r:return r['packet']
                return {'format':'BCE-009-reader-1','run':{'status':'HOLD','goal':g,'reason':r.get('reason','worker failed'),'work':0,'events':[],'proof':[],'matches':[],'cache_hit':False,'route':mode},'cache':{'entries':0,'logical_bytes':0,'metrics':{}},'cells':[]}
            def do_GET(self):
                if not self.allowed():self.send({},status=403);return
                if self.path=='/':self.send((FROZEN/'reader.html').read_bytes(),'text/html; charset=utf-8')
                elif self.path=='/snapshot':self.send(self.packet(G,'tree'))
                else:self.send({},status=404)
            def do_POST(self):
                if not self.allowed():self.send({},status=403);return
                if self.path!='/query' or self.headers.get('Content-Type')!='application/json' or self.headers.get_all('Transfer-Encoding'):self.send({},status=415);return
                try:
                    lengths=self.headers.get_all('Content-Length') or []
                    if len(lengths)!=1 or not lengths[0].isdigit():raise ValueError()
                    n=int(lengths[0]);
                    if not 1<=n<=4096:raise ValueError()
                    raw=self.rfile.read(n)
                    if len(raw)!=n:raise ValueError()
                    body=json.loads(raw)
                    if not isinstance(body,dict) or not {'goal'}<=set(body)<= {'goal','mode'}:raise ValueError()
                    g=body['goal'];mode=body.get('mode','auto')
                    if mode not in ('auto','tree','hdc','jaccard','context') or not isinstance(g,list):raise ValueError()
                    self.send(self.packet(g,mode))
                except (ValueError,TypeError,RecursionError,socket.timeout):self.send({},status=400)
            def log_message(self,*args):pass
        http=HTTPServer(('127.0.0.1',port),Handler);print(f'http://127.0.0.1:{http.server_port}',flush=True)
        try:http.serve_forever()
        finally:http.server_close()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8765);serve(p.parse_args().port)
