"""Read-only loopback demo. Temporary seeded fixture; no real user data, no remote access."""
import argparse,json,tempfile
from pathlib import Path
from http.server import HTTPServer,BaseHTTPRequestHandler
from adaptive import AdaptiveCore as Core
from core import Hold
from test_core import S,fixture,G

def serve(port):
    with tempfile.TemporaryDirectory() as d:
        core=Core(Path(d)/'demo.db',S);fixture(core);first=core.query(G,learn=True,route='tree')
        core.rule(['current','?c','?i'],[['voltage','?c','?u'],['resistance','?c','?r']],[['calc','div','I','?u','?r','?i']])
        core.rule(['power','?c','?p'],[['voltage','?c','?u'],['current','?c','?i']],[['calc','mul','P','?u','?i','?p']])
        core.fact('voltage','c0','24');core.fact('resistance','c0','6');core.query(['power','c0','?p'],learn=True);core.fact('voltage','c1','30');core.fact('resistance','c1','5');first=core.query(G,route='tree')
        def packet(run):return {'format':'BCE-008-C-reader-1','run':run,'cache':{'entries':len(core.cache),'logical_bytes':core.cache_bytes,'metrics':dict(core.metrics)},'cells':[core.inspect(k) for k in sorted(core.idx.cells)]}
        class Handler(BaseHTTPRequestHandler):
            def allowed(self):
                host=self.headers.get('Host');expected=f'127.0.0.1:{self.server.server_port}';origin=self.headers.get('Origin')
                return host==expected and (origin is None or origin=='http://'+expected)
            def send(self,data,typ='application/json',status=200):
                if not isinstance(data,bytes):data=json.dumps(data).encode()
                self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'");self.end_headers();self.wfile.write(data)
            def do_GET(self):
                if not self.allowed():self.send({},status=403);return
                if self.path=='/':self.send(Path(__file__).with_name('reader.html').read_bytes(),'text/html; charset=utf-8')
                elif self.path=='/snapshot':self.send(packet(first))
                else:self.send({},status=404)
            def do_POST(self):
                if not self.allowed():self.send({},status=403);return
                if self.path!='/query' or self.headers.get('Content-Type')!='application/json':self.send({},status=415);return
                try:
                    n=int(self.headers.get('Content-Length','0'))
                    if not 1<=n<=4096:raise ValueError()
                    body=json.loads(self.rfile.read(n))
                    if not isinstance(body,dict) or not {'goal'}<=set(body)<= {'goal','mode'}:raise ValueError()
                    g=body['goal'];mode=body.get('mode','auto')
                    if mode in ('auto','tree'):run=core.query(g,budget=20000,route=mode)
                    elif mode in ('hdc','jaccard','context'):
                        if mode=='context':
                            if not isinstance(g,list) or len(g)!=2 or g[0]!='context':raise ValueError()
                            hint=core.context_suggest(g[1],budget=16384)
                        else:hint=core.suggest(g,method=mode,budget=16384)
                        run={'status':hint['status'],'goal':g,'reason':'Asocieri, nu dovezi','work':hint['examined'],'route':mode,'proof':[],'matches':[],'cache_hit':False,'suggestions':hint['candidates'],'events':[{'event':'association_candidate','cell':r['id'],'similarity':r['similarity'],'authoritative':False} for r in hint['candidates']]}
                    else:raise ValueError()
                    self.send(packet(run))
                except (Hold,ValueError,TypeError):self.send({},status=400)
            def log_message(self,*args):pass
        http=HTTPServer(('127.0.0.1',port),Handler);print(f'http://127.0.0.1:{http.server_port}',flush=True)
        try:http.serve_forever()
        finally:http.server_close();core.close()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8765);serve(p.parse_args().port)
