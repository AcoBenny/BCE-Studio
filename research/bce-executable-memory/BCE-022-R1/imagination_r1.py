"""Bounded, explicit what-if analysis; never publishes hypothetical states."""
import argparse, re, socket, sys, tempfile, webbrowser
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent.parent/'BCE-020'
sys.path.insert(0,str(HERE.parent/'BCE-019'))
import cognition_r1 as C
S=C.S; B=C.B; need=C.need; digest=C.digest; Hold=C.Hold
MAX_BRANCHES=4; MAX_STEPS=4; MAX_GUARDS=4; WORK=20000

def contract(v):
    need(type(v) is dict and set(v)=={'revision','goal','scenarios'},'Invalid scenario contract')
    g=v['goal'];need(type(g) is list and len(g)==3 and type(g[0]) is str and g[0] in S.SC,'Invalid goal')
    need(type(g[1]) is str and S.ID.fullmatch(g[1]),'Invalid entity')
    need(type(g[2]) is str and (g[2]=='?v' or (S.SC[g[0]][1]=='obj' and S.ID.fullmatch(g[2]))),'Use ?v or second entity')
    need(type(v['revision']) is str and S.HEX.fullmatch(v['revision']),'Invalid revision')
    rows=v['scenarios'];need(type(rows) is list and 1<=len(rows)<=MAX_BRANCHES,'Scenario count');names=set()
    for row in rows:
        need(type(row) is dict and set(row)=={'name','steps'} and type(row['name']) is str and S.ID.fullmatch(row['name']) and row['name'] not in names,'Invalid or duplicate scenario name');names.add(row['name'])
        need(type(row['steps']) is list and len(row['steps'])<=MAX_STEPS,'Transition count')
        for step in row['steps']:
            need(type(step) is dict and set(step)=={'old','new','requires'},'Invalid transition')
            a,b=step['old'],step['new'];need(a is not None or b is not None,'Empty transition')
            for x in (a,b):
                if x is not None:S.clean_fact(x)
            if a is not None and b is not None:need(a[:2]==b[:2] and a!=b,'Replacement must preserve predicate and entity, change value')
            need(type(step['requires']) is list and len(step['requires'])<=MAX_GUARDS,'Guard count')
            for x in step['requires']:S.clean_fact(x)
            need(len({digest(S.clean_fact(x)) for x in step['requires']})==len(step['requires']),'Duplicate guards')
    return v

def read_result(r,goal,cells,origins,hypothetical):
    row=B.strict(B.canon(r.query(goal,budget=WORK,learn=False,route='auto',trace=False)),1048576)
    if row['status']!='HOLD':B.verify(row,goal,cells)
    positive=row['status']=='OK'
    return {'status':row['status'],'verified':positive,'hypothetical':hypothetical,'matches':row['matches'] if positive else [],'proof':[{**p,'origin':origins[p['cell']]} for p in row['proof']] if positive else [],'reason':row.get('reason'),'work':row.get('work')}

def compare(base,result,goal):
    delta=None;added=[];removed=[]
    if base['verified'] and result['verified']:
        a={B.canon(x):x for x in base['matches']};b={B.canon(x):x for x in result['matches']};added=[b[k] for k in sorted(b.keys()-a.keys())];removed=[a[k] for k in sorted(a.keys()-b.keys())]
        if S.SC[goal[0]][1]!='obj' and len(a)==len(b)==1:delta=str(Fraction(result['matches'][0][-1])-Fraction(base['matches'][0][-1]))
    return {'base_status':base['status'],'scenario_status':result['status'],'delta':delta,'added':added,'removed':removed,'comparable_positive':base['verified'] and result['verified']}

class Store(C.Store):
    def imagine(self,v):
        contract(v)
        rid,db,m=self.open();need(v['revision']==rid,'Stale revision');state=self.state();need(state['revision']==rid,'Stale state')
        raw=B.file_state(db);cells=B.read_cells(db,S.SC);goal=v['goal'];high=max((c['slot'] for c in state['cells']),default=0)
        seen={c['id'] for c in state['cells']};origins={k:{'kind':'original','source':m['sources'][k],'revision':rid} for k in cells}
        try:
            with tempfile.TemporaryDirectory() as td:
                stage=Path(td)/'baseline.db';stage.write_bytes(raw);r=self.runtime(stage)
                try:base=read_result(r,goal,cells,origins,False)
                finally:r.close()
            rows=[]
            for scenario in v['scenarios']:
                active=dict(cells);prov=dict(origins);allocated=set(seen);slot=high;trace=[]
                result={'status':'HOLD','verified':False,'hypothetical':True,'matches':[],'proof':[],'reason':'Incomplete scenario','work':None}
                with tempfile.TemporaryDirectory() as td:
                    stage=Path(td)/'scenario.db';stage.write_bytes(raw);r=self.runtime(stage)
                    try:
                        for n,step in enumerate(scenario['steps'],1):
                            a,b=step['old'],step['new'];old=digest(S.clean_fact(a)) if a is not None else None;new=digest(S.clean_fact(b)) if b is not None else None;guards=[digest(S.clean_fact(x)) for x in step['requires']]
                            need(all(k in active for k in guards),'Guard fact missing');need(old is None or old in active,'Old fact missing');need(new is None or new not in allocated,'Duplicate or revoked identity');need(slot+(new is not None)<=C.MAX_REFERENCE,'Scenario slot cap')
                            if old is not None:
                                need(r.revoke(old)==[old],'Unexpected dependency cascade');del active[old];del prov[old]
                            if new is not None:
                                fact=S.clean_fact(b);need(r.add(fact)==new,'Unexpected fact identity');active[new]=fact;allocated.add(new);slot+=1;prov[new]={'kind':'hypothesis','scenario':scenario['name'],'step':n,'atom':b}
                            need(B.read_cells(stage,S.SC)==active,'Unexpected transition delta')
                            trace.append({'step':n,'requires':guards,'removed':old,'added':new,'input':step,'active_digest':digest(active)})
                        result=read_result(r,goal,active,prov,True)
                    except (ValueError,Hold,S.sqlite3.Error) as exc:result={**result,'reason':str(exc)}
                    finally:r.close()
                rows.append({'name':scenario['name'],'input':scenario,'transitions':trace,'result':result,'comparison':compare(base,result,goal)})
            out={'revision':rid,'base_db_sha256':B.sha(raw),'request_digest':digest(v),'goal':goal,'base':base,'scenarios':rows,'base_unchanged':True,'limits':{'scenarios':MAX_BRANCHES,'steps':MAX_STEPS,'guards':MAX_GUARDS,'query_work':WORK},'interpretation':'Conditional on explicit facts and rules; not causal or real-world prediction'}
            need(len(S.encode(out))<=2*1024**2,'Response cap');return out
        finally:
            current,path,manifest=self.open();need(current==rid and path==db and manifest==m and B.file_state(db)==raw,'Base changed; discard results')

def server(store,port=0):
    h=C.server(store,port);Base=h.RequestHandlerClass
    class Handler(Base):
        def do_GET(self):
            self.view=self.path
            if self.path=='/imagination.js':
                if not self.allowed():return self.send({},403)
                return self.send((HERE/'imagination.js').read_bytes(),typ='text/javascript; charset=utf-8')
            if self.path=='/imagination-state':
                if not self.authorized():return self.send({},403)
                try:return self.send({'revision':store.open()[0],'engine':store.engine,'available':True})
                except (ValueError,OSError,S.sqlite3.Error) as exc:return self.send({'error':str(exc)},409)
            if self.path in ('/imagination','/cognition'):self.path='/evolution'
            return super().do_GET()
        def send(self,data,code=200,typ='application/json'):
            if getattr(self,'view',None) in ('/imagination','/cognition') and self.path=='/evolution' and code==200 and isinstance(data,bytes):
                match=re.search(rb'content="([A-Za-z0-9_-]{43})"',data);need(match is not None,'Session shell missing')
                if self.view=='/imagination':data=(HERE/'imagination.html').read_bytes().replace(b'OFFLINE / REFERENCE',b'OFFLINE / SELECTED ENGINE')
                else:data=(C.HERE/'cognition.html').read_bytes().replace(b'OFFLINE / REFERENCE',b'OFFLINE / SELECTED ENGINE').replace(b'<button id="refresh">',b'<a href="/imagination">Imagination 0.4</a><button id="refresh">',1)
                data=data.replace(b'__SESSION_TOKEN__',match[1]);self.cognition=True
                # Reuse inherited response headers without replacing this shell a second time.
                return self.send_shell(data,code,typ)
            return super().send(data,code,typ)
        def send_shell(self,data,code,typ):
            self.cognition=False;original=self.path;self.path='/imagination-shell'
            try:return super().send(data,code,typ)
            finally:self.path=original
        def do_POST(self):
            if self.path!='/imagine':return super().do_POST()
            if not self.authorized() or self.headers.get_all('Origin')!=[f'http://127.0.0.1:{self.server.server_port}']:return self.send({},403)
            try:
                need(self.headers.get_all('Content-Type')==['application/json'] and not self.headers.get_all('Transfer-Encoding'),'JSON only');ns=self.headers.get_all('Content-Length') or [];need(len(ns)==1 and ns[0].isdigit() and 1<=int(ns[0])<=16384,'Request size');raw=self.rfile.read(int(ns[0]));need(len(raw)==int(ns[0]),'Incomplete request');v=B.strict(raw,16384)
                return self.send(store.imagine(v))
            except (ValueError,OSError,S.sqlite3.Error,KeyError,TypeError,socket.timeout,Hold) as exc:return self.send({'error':str(exc)},400)
    h.RequestHandlerClass=Handler;return h

def main():
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--reference',action='store_true',required=True);p.add_argument('--port',type=int,default=0);p.add_argument('--open',action='store_true');a=p.parse_args()
    with Store(a.data,None) as s,server(s,a.port) as h:
        url=f'http://127.0.0.1:{h.server_port}/imagination';print(url,flush=True)
        if a.open:webbrowser.open(url)
        try:h.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
