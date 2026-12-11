"""BCE Studio: local trusted-owner symbolic data workspace, no model service.
One writer; versioned closed SQLite copies; no arbitrary code or remote access.
"""
import argparse, json, os, platform, re, secrets, shutil, socket, sqlite3, sys, tempfile, time, webbrowser
from fractions import Fraction
from contextlib import closing
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'BCE-012'))
import bridge as B
sys.path.insert(0,str(ROOT/'BCE-009'))
from runtime import Runtime
from core import Hold
sys.path.insert(0,str(ROOT/'BCE-011-D'))
from serve import SC, FIX
RULES=dict(zip(('ohm-current','electrical-power','reach-direct','reach-recursive'),[x for x in FIX if x['kind']=='rule']))
ID=re.compile(r'[a-z0-9_]{1,32}')
HEX=re.compile(r'[0-9a-f]{64}')
CAP=256

def need(ok,msg):
    if not ok:raise ValueError(msg)

def encode(x):return B.canon(x).encode()
def digest(x):return B.sha(encode(x))
def write(path,raw):
    with path.open('wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())

def clean_fact(a):
    need(type(a) is list and len(a)==3 and type(a[0]) is str and a[0] in SC and type(a[1]) is str and ID.fullmatch(a[1]),'Fact: predicate/entity/quantity or entity')
    k=SC[a[0]][1];v=a[2]
    need(type(v) is str and len(v)<=64,'Fact value must be short text')
    if k=='obj':need(ID.fullmatch(v),'Invalid second entity')
    else:
        need(re.fullmatch(r'-?[0-9]+(?:/[1-9][0-9]*)?',v),'Use canonical rational number')
        n=Fraction(v);need(str(n)==v and (k!='R' or n>0),'Noncanonical value or nonpositive resistance')
    return {'kind':'fact','atom':a}

class Store:
    def __init__(self,path,exe):
        self.path=Path(path).resolve();self.path.mkdir(parents=True,exist_ok=True);self.lock=self.path/'writer.lock';self.lock.mkdir()
        self.exe=Path(exe).resolve() if exe else None;self.engine='Rust native' if exe else 'Python reference'
        self.last=None
        try:
            if self.exe:need(self.exe.is_file(),'Native executable missing; no automatic fallback')
            if not (self.path/'CURRENT').exists():
                need(not any(self.path.glob('rev-*')),'Missing CURRENT; manual recovery required')
                with tempfile.TemporaryDirectory(dir=self.path) as td:
                    db=Path(td)/'store.db';self.call(db,{'op':'hello'},True);self.publish(db,{},None)
            self.open()
        except BaseException:self.close();raise
    def __enter__(self):return self
    def __exit__(self,*args):self.close()
    def close(self):self.lock.rmdir()
    def call(self,db,req,write=False):
        t=time.monotonic()
        try:
            if self.exe:
                r=B.bounded([self.exe,db,B.canon(SC),*(['--write'] if write else []),'--gate'],req)
                need(r.get('status')=='OK',r.get('reason') or r.get('response',{}).get('reason','Native HOLD'))
                return r['response']['value']
            r=Runtime(db,SC)
            try:
                op=req['op']
                if op=='hello':return {'engine':'reference'}
                if op=='add' and write:return r.add(req['body'])
                if op=='revoke' and write:return r.revoke(req['id'])
                if op=='query':return B.strict(B.canon(r.query(req['goal'],budget=20000,learn=False,route='auto',trace=True)),1048576)
                raise ValueError('unsupported operation')
            finally:r.close()
        except (Hold,B.Rejected,sqlite3.Error) as e:raise ValueError(str(e)) from e
        finally:self.last={'op':req['op'],'elapsed_ms':round((time.monotonic()-t)*1000,3),'engine':self.engine}
    def open(self):
        rid=(self.path/'CURRENT').read_text(encoding='ascii').strip();need(HEX.fullmatch(rid),'Invalid revision pointer')
        d=self.path/('rev-'+rid);m=B.strict((d/'manifest.json').read_bytes(),524288);db=d/'store.db';raw=B.file_state(db)
        need(digest(m)==rid and m['db_sha256']==B.sha(raw),'Revision integrity failure')
        cells=B.read_cells(db,SC);need(set(cells)<=set(m['sources']),'Missing provenance')
        return rid,db,m
    def publish(self,db,sources,parent):
        raw=B.file_state(db);m={'db_sha256':B.sha(raw),'sources':sources,'parent':parent};rid=digest(m);dest=self.path/('rev-'+rid)
        if not dest.exists():
            with tempfile.TemporaryDirectory(dir=self.path) as td:
                d=Path(td)/'revision';d.mkdir();write(d/'store.db',raw);write(d/'manifest.json',encode(m));d.rename(dest)
        need((dest/'store.db').read_bytes()==raw and (dest/'manifest.json').read_bytes()==encode(m),'Revision collision')
        if parent is not None:need(self.open()[0]==parent,'Stale revision')
        with tempfile.TemporaryDirectory(dir=self.path) as td:
            p=Path(td)/'pointer';write(p,(rid+'\n').encode());os.replace(p,self.path/'CURRENT')
        return rid
    def state(self):
        rid,db,m=self.open();roots=[0]*64;cells=[]
        with closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as con:
            rows=con.execute('SELECT slot,id,body,active FROM cell ORDER BY slot').fetchall()
        for slot,cid,raw,on in rows:
            if on:roots[(slot-1)>>8]+=1
            cells.append({'slot':slot,'root':(slot-1)>>8,'id':cid,'body':json.loads(raw),'active':bool(on),'source':m['sources'].get(cid)})
        return {'engine':self.engine,'host':platform.system(),'revision':rid,'parent':m['parent'],'active':sum(roots),'total':len(rows),'roots':roots,'cells':cells,'rules':list(RULES),'db_bytes':db.stat().st_size,'last':self.last,'capacity':CAP,'native_qualified':False}
    def package(self,data):
        need(type(data) is dict and {'source','facts'}<=set(data)<={'source','facts','rules'},'Expected source, facts, optional rules')
        source=data['source'];facts=data['facts'];rules=data.get('rules',[])
        need(type(source) is str and 0<len(source.strip())<=240 and all(ord(c)>=32 for c in source),'Specify source and ownership/licence')
        need(type(facts) is list and type(rules) is list and 1<=len(facts)+len(rules)<=32,'1–32 entries per import')
        need(all(type(k) is str and k in RULES for k in rules),'Only listed explicit rule templates')
        bodies=[clean_fact(a) for a in facts]+[RULES[k] for k in rules];ids=[digest(b) for b in bodies]
        need(len(set(ids))==len(ids),'Duplicate entries');return source,bodies,ids
    def preview(self,data):
        source,bodies,ids=self.package(data);s=self.state();old={x['id'] for x in s['cells']}
        need(not old.intersection(ids),'Existing or revoked cell identity; reconcile first')
        need(s['total']+len(ids)<=CAP,'Workspace capacity reached')
        return {'revision':s['revision'],'digest':digest({'revision':s['revision'],'data':data}),'count':len(ids),'entries':[{'id':i,'body':b,'source':source} for i,b in zip(ids,bodies)]}
    def commit(self,data,approval):
        p=self.preview(data);need(approval==p['digest'],'Preview expired or changed');rid,base,m=self.open();source,bodies,ids=self.package(data)
        need(rid==p['revision'],'Stale revision');sources=dict(m['sources'])
        with tempfile.TemporaryDirectory(dir=self.path) as td:
            db=Path(td)/'stage.db';shutil.copyfile(base,db)
            for b,cid in zip(bodies,ids):
                self.call(db,{'op':'add','body':b},True);sources[cid]=source
            new=B.read_cells(db,SC);old=B.read_cells(base,SC);need(new=={**old,**dict(zip(ids,bodies))},'Unexpected mutation')
            return self.publish(db,sources,rid)
    def revoke(self,cid,revision):
        rid,base,m=self.open();need(revision==rid and type(cid) is str and HEX.fullmatch(cid),'Stale revision or bad ID');old=B.read_cells(base,SC);need(cid in old,'Cell inactive')
        with tempfile.TemporaryDirectory(dir=self.path) as td:
            db=Path(td)/'stage.db';shutil.copyfile(base,db);self.call(db,{'op':'revoke','id':cid},True);new=B.read_cells(db,SC);need(new=={k:v for k,v in old.items() if k!=cid},'Unexpected dependent change; not published');return self.publish(db,m['sources'],rid)
    def query(self,goal):
        need(type(goal) is list and len(goal)==3 and type(goal[0]) is str and goal[0] in SC,'Invalid goal');need(type(goal[1]) is str and ID.fullmatch(goal[1]),'Invalid entity')
        need(type(goal[2]) is str and (goal[2]=='?v' or (SC[goal[0]][1]=='obj' and ID.fullmatch(goal[2]))),'Use ?v or second entity')
        rid,base,m=self.open()
        with tempfile.TemporaryDirectory() as td:
            db=Path(td)/'query.db';shutil.copyfile(base,db);row=self.call(db,{'op':'query','goal':goal});cells=B.read_cells(base,SC)
            if row['status']!='HOLD':B.verify(row,goal,cells)
            return {'status':row['status'],'verified':row['status']=='OK','matches':row.get('matches',[]) if row['status']=='OK' else [],'proof':[{**x,'source':m['sources'][x['cell']]} for x in row.get('proof',[])] if row['status']=='OK' else [],'events':row.get('events',[])[:200],'work':row.get('work'),'reason':row.get('reason'),'revision':rid,'diagnostic':self.last}

def server(store,port=0):
    token=secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def setup(self):super().setup();self.connection.settimeout(3)
        def allowed(self):
            h=f'127.0.0.1:{self.server.server_port}';return self.headers.get_all('Host')==[h] and (self.headers.get_all('Origin') or []) in ([],['http://'+h])
        def send(self,data,code=200,typ='application/json'):
            raw=data if isinstance(data,bytes) else encode(data);self.send_response(code);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'");self.end_headers();self.wfile.write(raw)
        def do_GET(self):
            if not self.allowed():return self.send({},403)
            if self.path=='/':return self.send((HERE/'studio.html').read_text(encoding='utf-8').replace('__SESSION_TOKEN__',token).encode(),typ='text/html; charset=utf-8')
            if self.path in ('/studio.js','/studio.css'):return self.send((HERE/self.path[1:]).read_bytes(),typ='text/javascript; charset=utf-8' if self.path.endswith('.js') else 'text/css; charset=utf-8')
            if self.path=='/state' and self.headers.get_all('X-BCE-Session')==[token]:
                try:return self.send(store.state())
                except (ValueError,OSError,sqlite3.Error) as e:return self.send({'error':str(e)},409)
            return self.send({},404)
        def do_POST(self):
            if not self.allowed() or self.headers.get_all('Origin')!=[f'http://127.0.0.1:{self.server.server_port}'] or self.headers.get_all('X-BCE-Session')!=[token]:return self.send({},403)
            try:
                need(self.headers.get_all('Content-Type')==['application/json'] and not self.headers.get_all('Transfer-Encoding'),'JSON only');ns=self.headers.get_all('Content-Length') or [];need(len(ns)==1 and ns[0].isdigit() and 1<=int(ns[0])<=16384,'Request size');raw=self.rfile.read(int(ns[0]));need(len(raw)==int(ns[0]),'Incomplete request');v=B.strict(raw,16384)
                if self.path=='/preview':return self.send(store.preview(v))
                if self.path=='/commit' and type(v) is dict and set(v)=={'data','digest','rights'}:
                    need(v['rights'] is True,'Explicit rights confirmation required');return self.send({'revision':store.commit(v['data'],v['digest'])})
                if self.path=='/revoke' and type(v) is dict and set(v)=={'id','revision'}:return self.send({'revision':store.revoke(v['id'],v['revision'])})
                if self.path=='/query':return self.send(store.query(v))
                return self.send({},404)
            except (ValueError,OSError,sqlite3.Error,KeyError,TypeError,socket.timeout) as e:return self.send({'error':str(e)},400)
        def log_message(self,*a):pass
    return HTTPServer(('127.0.0.1',port),Handler)

def main():
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--exe');p.add_argument('--reference',action='store_true');p.add_argument('--port',type=int,default=0);p.add_argument('--open',action='store_true');a=p.parse_args()
    if bool(a.exe)==a.reference:p.error('choose --exe or --reference explicitly')
    with Store(a.data,a.exe) as s,server(s,a.port) as h:
        url=f'http://127.0.0.1:{h.server_port}';print(url,flush=True)
        if a.open:webbrowser.open(url)
        try:h.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
