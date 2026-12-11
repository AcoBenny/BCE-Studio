"""Exercise the packaged application over real loopback HTTP, no browser automation."""
import argparse,http.client,json,re,sys,tempfile,threading
from contextlib import contextmanager
from pathlib import Path

def need(ok,msg):
    if not ok:raise AssertionError(msg)

@contextmanager
def running(Store,server,path,exe):
    with Store(path,exe) as s,server(s,0) as h:
        t=threading.Thread(target=h.serve_forever);t.start()
        try:yield s,h.server_port
        finally:h.shutdown();t.join(5);need(not t.is_alive(),'Server did not close')

def call(port,path,token=None,data=None,origin=None,expect=200):
    c=http.client.HTTPConnection('127.0.0.1',port,timeout=60)
    headers={}
    if token:headers['X-BCE-Session']=token
    if data is not None:headers.update({'Content-Type':'application/json','Origin':origin or f'http://127.0.0.1:{port}'})
    try:
        c.request('GET' if data is None else 'POST',path,None if data is None else json.dumps(data),headers);r=c.getresponse();raw=r.read();need(r.status==expect,f'{path}: {r.status} != {expect}');return raw,dict(r.getheaders())
    finally:c.close()

def obj(*args,**kw):return json.loads(call(*args,**kw)[0])
def token(raw):return re.search(rb'name="bce-session" content="([A-Za-z0-9_-]{43})"',raw).group(1).decode()

def smoke(app,native):
    app=Path(app).resolve();sys.path.insert(0,str(app/'BCE-022-R2'))
    from plasticity_r2 import Store,server,B,S
    exe=app/'engine.exe' if native else None
    if native:need(exe.is_file(),'Exact installed executable missing')
    data={'source':'owned deterministic package smoke','facts':[['voltage','c','12'],['resistance','c','3']],'rules':['ohm-current','electrical-power']};goal=['power','c','?v']
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        with running(Store,server,root/'source',exe) as (s,port):
            tokens={}
            for path,asset in [('/','/studio.js'),('/evolution','/evolution.js'),('/cognition','/cognition.js'),('/imagination','/imagination.js'),('/plasticity','/plasticity.js')]:
                raw,headers=call(port,path);tokens[path]=token(raw);need(b'__SESSION_TOKEN__' not in raw,'Unresolved token');need("default-src 'none'" in headers['Content-Security-Policy'],'CSP lost');need(b'Pure Black' in call(port,asset)[0],'Theme missing')
            need(b'data-theme=black' in call(port,'/studio.css')[0],'Theme CSS missing')
            a=tokens['/'];b=tokens['/plasticity'];state=obj(port,'/state',a);need(state['engine']==('Rust native' if native else 'Python reference'),'Wrong engine')
            call(port,'/state',expect=404);p=obj(port,'/preview',a,data);call(port,'/commit',a,{'data':data,'digest':p['digest'],'rights':False},expect=400);need(obj(port,'/state',a)['total']==0,'Unauthorized import')
            call(port,'/commit',a,{'data':data,'digest':p['digest'],'rights':True},origin='https://invalid.example',expect=403)
            rid=obj(port,'/commit',a,{'data':data,'digest':p['digest'],'rights':True})['revision'];q=obj(port,'/query',a,goal);need(q['verified'] and q['matches']==[['power','c','48']],'Query mismatch')
            packet=obj(port,'/plasticity-export',b);need(len(packet['payload']['cells'])==4,'Export count');before=B.file_state(s.open()[1]);need(s.open()[0]==rid,'Revision changed')
        with running(Store,server,root/'target',exe) as (s,port):
            b=token(call(port,'/plasticity')[0]);a=token(call(port,'/')[0]);p=obj(port,'/bundle-preview',b,{'packet':packet});call(port,'/bundle-import',b,{'packet':packet,'digest':p['digest'],'confirm':False},expect=400);need(obj(port,'/state',a)['total']==0,'Unauthorized bundle import')
            obj(port,'/bundle-import',b,{'packet':packet,'digest':p['digest'],'confirm':True});q=obj(port,'/query',a,goal);need(q['verified'] and q['matches']==[['power','c','48']],'Imported query mismatch');need(len(s.state()['cells'])==4,'Imported count')
        with Store(root/'source',exe) as s:need(s.open()[0]==rid and B.file_state(s.open()[1])==before,'Original changed');need(s.query(goal)['matches']==[['power','c','48']],'Restart mismatch')
    return {'engine':'Rust native' if native else 'Python reference','pages':5,'verified_query':'48','exported':4,'imported':4,'rights_and_origin_rejected':True,'restart_and_isolation':True,'browser':'NOT_RUN'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--app',type=Path,required=True);p.add_argument('--reference',action='store_true');p.add_argument('--native',action='store_true');a=p.parse_args();need(a.reference!=a.native,'Select exactly one engine');print(json.dumps(smoke(a.app,a.native),sort_keys=True))
