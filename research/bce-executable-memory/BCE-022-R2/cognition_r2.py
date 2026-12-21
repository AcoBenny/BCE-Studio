"""BCE-019: bounded explicit symbolic composition and paged revision navigation.
No model service, model training, generated training data or neuronal conversion.
"""
import argparse, json, shutil, socket, sys, tempfile, time, webbrowser
from pathlib import Path
HERE=Path(__file__).resolve().parent.parent/'BCE-019'
sys.path.insert(0,str(HERE.parent/'BCE-018'))
import evolution as E
from core import unfold, Hold
S=E.S; B=E.B; need=E.need; digest=E.digest; address=E.address; tags=E.tags
MAX_REFERENCE=1024; MAX_NATIVE=1024; MAX_MANIFEST=524288; MAX_PAGE=64
CIS={'join':'typed relational premises','calc':['add','mul','div'],'guards':['eq','neq','gt','ge'],'compose':'one-step Horn unfolding of distinct active rules','verify':'exact bindings and arithmetic against revision'}

from adapter_r2 import NativeRuntime, check_snapshot, add_checked

class Store(E.Store):
    def runtime(self,db):
        return NativeRuntime(self.exe,db,S.SC) if self.exe else S.Runtime(db,S.SC)
    def call(self,db,req,write=False):
        if not self.exe:return super().call(db,req,write)
        start=time.monotonic()
        try:
            if req['op']=='query':req={**req,'budget':20000,'learn':False,'route':'auto','trace':True}
            return NativeRuntime(self.exe,db,S.SC).request(req,write)
        except Hold as exc:raise ValueError(str(exc)) from exc
        finally:self.last={'op':req['op'],'elapsed_ms':(time.monotonic()-start)*1000,'engine':self.engine}
    def publish(self,db,sources,parent):
        if self.exe:check_snapshot(self.exe,db,S.SC)
        return super().publish(db,sources,parent)
    def capacity(self,total):
        cap=MAX_NATIVE if self.exe else MAX_REFERENCE
        return min(cap,max(256,2**max(8,(max(1,total)-1).bit_length())))
    def state(self):
        s=super().state();s['capacity']=self.capacity(s['total']);s['capacity_max']=MAX_NATIVE if self.exe else MAX_REFERENCE
        need(max((c['slot'] for c in s['cells']),default=0)<=s['capacity_max'],'Workspace exceeds selected engine address budget');return s
    def preview(self,data):
        source,bodies,ids=self.package(data);s=self.state();old={x['id'] for x in s['cells']}
        need(not old.intersection(ids),'Existing or revoked cell identity; reconcile first')
        cap=MAX_NATIVE if self.exe else MAX_REFERENCE
        need(max((x['slot'] for x in s['cells']),default=0)+len(ids)<=cap,'Workspace address budget reached')
        rid,db,m=self.open();need(rid==s['revision'],'Stale revision')
        hypothetical={'parent':rid,'db_sha256':'0'*64,'sources':{**m['sources'],**dict.fromkeys(ids,source)}}
        need(len(S.encode(hypothetical))<=MAX_MANIFEST,'Manifest capacity reached')
        return {'revision':rid,'digest':digest({'revision':rid,'data':data}),'count':len(ids),'capacity_after':self.capacity(s['total']+len(ids)),'entries':[{'id':i,'body':b,'source':source} for i,b in zip(ids,bodies)]}
    def commit(self,data,approval):
        p=self.preview(data);need(approval==p['digest'],'Preview expired or changed');rid,base,m=self.open();source,bodies,ids=self.package(data);need(rid==p['revision'],'Stale revision')
        with tempfile.TemporaryDirectory(dir=self.path) as td:
            db=Path(td)/'stage.db';shutil.copyfile(base,db);r=self.runtime(db)
            try:
                add_checked(r,list(zip(bodies,ids)),False)
            except Hold as exc:raise ValueError(str(exc)) from exc
            finally:r.close()
            need(B.read_cells(db,S.SC)=={**B.read_cells(base,S.SC),**dict(zip(ids,bodies))},'Unexpected mutation')
            return self.publish(db,{**m['sources'],**dict.fromkeys(ids,source)},rid)
    def page(self,path,clues,revision,after,limit):
        need(type(path) is list and len(path)<=5 and all(type(x) is int and 0<=x<(64 if i==0 else 4) for i,x in enumerate(path)),'Invalid path')
        need(type(clues) is list and len(clues)<=8 and all(type(x) is str and 0<len(x)<=80 for x in clues),'Invalid clues')
        need(type(after) is int and 0<=after<=16384 and type(limit) is int and 1<=limit<=MAX_PAGE,'Invalid page bounds')
        rid,_,_=self.open();need(revision==rid or (revision is None and after==0),'Stale page revision')
        # Only one derived in-memory index, bound to verified CURRENT. Never persisted.
        if getattr(self,'_nav_cache',None) is None or self._nav_cache[0]['revision']!=rid:self._nav_cache=self.navigation_index()
        state,ix=self._nav_cache;prefix=tuple(path);need(state['revision']==rid,'Stale index')
        ids=ix.find(clues,'inverted');rows=sorted((ix.cells[k][1],k,ix.cells[k][2]) for k in ids if address(ix.cells[k][1])[:len(prefix)]==prefix)
        matches=[(slot,k,b) for slot,k,b in rows if slot>after][:limit+1];page=matches[:limit]
        children=[]
        if len(path)<5:
            for i in range(64 if not path else 4):
                p=prefix+(i,);cnt=ix.count.get(p,{});children.append({'path':list(p),'active':sum(cnt.get('kind:'+k,0) for k in ('fact','rule','macro')),'matches':sum(address(slot)[:len(p)]==p for slot,_,_ in rows)})
        return {'revision':rid,'path':path,'tags':clues,'after':after,'next':page[-1][0] if len(matches)>limit else None,'total':len(rows),'capacity':state['capacity'],'capacity_max':state['capacity_max'],'children':children,'cells':[{'id':k,'slot':slot,'address':list(address(slot)),'kind':b['kind'],'label':b.get('atom',b.get('head'))} for slot,k,b in page]}
    def clues(self,revision,predicate):
        rid,db,m=self.open();need(revision==rid and type(predicate) is str and predicate in S.SC,'Stale revision or predicate')
        cells=B.read_cells(db,S.SC);rules={k:v for k,v in cells.items() if v['kind']=='rule'};out=[];work=0;truncated=False
        # Reference validator is read-only on a disposable snapshot; native admission not claimed.
        with tempfile.TemporaryDirectory() as td:
            stage=Path(td)/'clues.db';shutil.copyfile(db,stage);r=S.Runtime(stage,S.SC)
            try:
                for a in sorted(rules):
                    if rules[a]['head'][0]!=predicate:continue
                    for i,p in enumerate(rules[a]['body']):
                        for b in sorted(rules):
                            if work>=128 or len(out)>=16:truncated=True;break
                            work+=1
                            if a==b or rules[b]['head'][0]!=p[0]:continue
                            try:macro=unfold(a,rules[a],b,rules[b],i);r.validate(macro)
                            except Hold:continue
                            # Conflict semantics remain with the original solver. These are candidates, not facts.
                            out.append({'id':digest(macro),'macro':macro,'sources':[m['sources'][a],m['sources'][b]]})
                        if truncated:break
                    if truncated:break
            finally:r.close()
        return {'revision':rid,'predicate':predicate,'cis':CIS,'work':work,'truncated':truncated,'candidates':out}
    def execute(self,revision,candidate,goal):
        rid,db,m=self.open();need(revision==rid,'Stale revision')
        need(type(goal) is list and len(goal)==3 and type(goal[0]) is str and goal[0] in S.SC,'Invalid goal')
        candidates=self.clues(rid,goal[0]);item=next((x for x in candidates['candidates'] if x['id']==candidate),None);need(item is not None,'Unknown or stale candidate')
        baseline=self.query(goal);result={'revision':rid,'candidate':candidate,'dependencies':item['macro']['deps'],'sources':item['sources'],'macro':item['macro'],'original_matches':baseline['matches'],'baseline_status':baseline['status'],'status':'HOLD','verified':False,'matches':[],'proof':[]}
        if baseline['status']!='OK':return {**result,'reason':'Original solver not positive: '+baseline['status']}
        macro=item['macro'];cells=B.read_cells(db,S.SC);facts={k:v for k,v in cells.items() if v['kind']=='fact' and v['atom'][0] in {a[0] for a in macro['body']}}
        # Isolate the explicit composed operation from the original producers; execute only on facts.
        rule={k:v for k,v in macro.items() if k not in ('deps','at')};rule['kind']='rule';rule_id=digest(rule)
        with tempfile.TemporaryDirectory() as td:
            stage=Path(td)/'compose.db';r=self.runtime(stage)
            try:
                add_checked(r,[(b,k) for k,b in facts.items()]+[(rule,rule_id)],False);row=B.strict(B.canon(r.query(goal,budget=20000,learn=False,route='auto',trace=False)),1048576)
            except Hold as exc:return {**result,'reason':str(exc)}
            finally:r.close()
        if row['status']!='OK':return {**result,'reason':'Composed operation: '+row['status']}
        B.verify(row,goal,{**facts,rule_id:rule})
        # Prove the actual composed rule was used, not a direct fact; reconstruct macro proof identity.
        roots={B.canon(x['atom']):x['cell'] for x in row['proof']}
        if not all(roots.get(B.canon(a))==rule_id for a in row['matches']):return {**result,'reason':'Not every match uses the composed operation'}
        if sorted(map(B.canon,row['matches']))!=sorted(map(B.canon,baseline['matches'])):return {**result,'reason':'Concrete results differ from original rules'}
        for pr in row['proof']:
            if pr['cell']==rule_id:pr['cell']=candidate
        B.verify(row,goal,{**facts,candidate:macro});need(self.open()[0]==rid,'Revision changed')
        return {**result,'status':'OK','verified':True,'matches':row['matches'],'proof':row['proof'],'fact_sources':{x['cell']:m['sources'][x['cell']] for x in row['proof'] if x['cell']!=candidate},'reason':'Exact concrete agreement; temporary composition, not admitted to memory'}

def server(store,port=0):
    h=E.server(store,port);Base=h.RequestHandlerClass
    class Handler(Base):
        def send(self,data,code=200,typ='application/json'):
            if self.path=='/evolution' and not getattr(self,'cognition',False) and code==200 and isinstance(data,bytes):data=data.replace(b'<button id="refresh">',b'<a href="/cognition">Cognition 0.3</a><button id="refresh">',1)
            return super().send(data,code,typ)
        def do_GET(self):
            if self.path not in ('/cognition','/cognition.js'):return super().do_GET()
            if not self.allowed():return self.send({},403)
            if self.path=='/cognition.js':return self.send((HERE/'cognition.js').read_bytes(),typ='text/javascript; charset=utf-8')
            # Reuse the Evolution token by serving its existing tokenized shell and replacing its assets.
            self.path='/evolution';return super().do_GET()
        def do_POST(self):
            if self.path not in ('/page','/clues','/execute'):return super().do_POST()
            if not self.authorized() or self.headers.get_all('Origin')!=[f'http://127.0.0.1:{self.server.server_port}']:return self.send({},403)
            try:
                need(self.headers.get_all('Content-Type')==['application/json'] and not self.headers.get_all('Transfer-Encoding'),'JSON only');ns=self.headers.get_all('Content-Length') or [];need(len(ns)==1 and ns[0].isdigit() and 1<=int(ns[0])<=16384,'Request size');raw=self.rfile.read(int(ns[0]));need(len(raw)==int(ns[0]),'Incomplete request');v=B.strict(raw,16384)
                need(type(v) is dict,'Object required')
                if self.path=='/page' and set(v)=={'path','tags','revision','after','limit'}:return self.send(store.page(v['path'],v['tags'],v['revision'],v['after'],v['limit']))
                if self.path=='/clues' and set(v)=={'revision','predicate'}:return self.send(store.clues(v['revision'],v['predicate']))
                if self.path=='/execute' and set(v)=={'revision','candidate','goal'}:return self.send(store.execute(v['revision'],v['candidate'],v['goal']))
                raise ValueError('Invalid request')
            except (ValueError,OSError,S.sqlite3.Error,KeyError,TypeError,socket.timeout,Hold) as exc:return self.send({'error':str(exc)},400)
    # No extra token or server. Intercept the authorized Evolution HTML response for the new route.
    class UI(Handler):
        def do_GET(self):
            self.cognition=self.path=='/cognition';return super().do_GET()
        def send(self,data,code=200,typ='application/json'):
            if getattr(self,'cognition',False) and self.path=='/evolution' and code==200 and isinstance(data,bytes):
                import re
                match=re.search(rb'content="([A-Za-z0-9_-]{43})"',data);need(match is not None,'Session shell missing')
                data=(HERE/'cognition.html').read_bytes().replace(b'__SESSION_TOKEN__',match[1])
            return super().send(data,code,typ)
    h.RequestHandlerClass=UI;return h

def main():
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--exe');p.add_argument('--reference',action='store_true');p.add_argument('--port',type=int,default=0);p.add_argument('--open',action='store_true');a=p.parse_args()
    if bool(a.exe)==a.reference:p.error('choose --exe or --reference explicitly')
    with Store(a.data,a.exe) as s,server(s,a.port) as h:
        url=f'http://127.0.0.1:{h.server_port}/cognition';print(url,flush=True)
        if a.open:webbrowser.open(url)
        try:h.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
