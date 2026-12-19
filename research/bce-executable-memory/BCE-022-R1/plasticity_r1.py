"""Explicit, revision-bound symbolic macro lifecycle on the existing SQLite store.
No automatic learning, model service, model conversion, or hypothetical publication.
"""
import argparse, re, shutil, socket, sys, tempfile, webbrowser
from pathlib import Path
HERE=Path(__file__).resolve().parent.parent/'BCE-021'
sys.path.insert(0,str(HERE.parent/'BCE-020'))
import imagination_r1 as I
C=I.C; S=I.S; B=I.B; need=I.need; digest=I.digest; Hold=I.Hold
MAX_BUNDLE=1024**2
FORMAT='bce-explicit-active-v2'

def validate_snapshot(db):
    # Runtime validates all cells (including inactive), exact macro derivations and dep rows.
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'check.db';p.write_bytes(B.file_state(db));r=S.Runtime(p,S.SC)
        try:return {k:b for k,_,b in r.idx.cells.values()}
        finally:r.close()

def manifest_capacity(db,sources,parent):
    need(len(S.encode({'parent':parent,'sources':sources,'db_sha256':'0'*64}))<=C.MAX_MANIFEST,'Manifest capacity reached')
    B.file_state(db)

def macro_check(body,cells):
    need(type(body) is dict and body.get('kind')=='macro','Macro required')
    ds=body.get('deps');at=body.get('at')
    need(type(ds) is list and len(ds)==2 and all(type(x) is str and x in cells and cells[x]['kind']=='rule' for x in ds) and ds[0]!=ds[1] and type(at) is int,'Active distinct rule dependencies required')
    a,b=ds;need(body==C.unfold(a,cells[a],b,cells[b],at),'Macro unfolding mismatch')

class Store(I.Store):
    def __init__(self,path,exe=None):
        super().__init__(path,exe)
        try:
            self.state()
            if exe:C.check_snapshot(self.exe,self.open()[1],S.SC)
        except BaseException:
            self.close();raise

    def macro_state(self):
        state=self.state();return {'revision':state['revision'],'engine':state['engine'],'total':state['total'],'capacity_max':state['capacity_max'],'macros':[c for c in state['cells'] if c['body']['kind']=='macro']}

    def consolidate_preview(self,revision,candidate,goal):
        rid,db,m=self.open();need(revision==rid,'Stale revision')
        state=self.state();need(max((x['slot'] for x in state['cells']),default=0)<C.MAX_REFERENCE,'Workspace capacity reached')
        need(type(candidate) is str and S.HEX.fullmatch(candidate) and candidate not in {x['id'] for x in state['cells']},'Existing or revoked macro; reconcile first')
        result=self.execute(rid,candidate,goal);need(result['verified'] and result['status']=='OK','Concrete composition did not verify: '+str(result.get('reason')))
        macro=result['macro'];cells=validate_snapshot(db);macro_check(macro,cells);need(digest(macro)==candidate,'Macro identity mismatch')
        # Digest of actual proof-bearing witness, without dynamic timing fields.
        witness=digest({'goal':goal,'matches':result['matches'],'proof':result['proof'],'dependencies':macro['deps']})
        data={'revision':rid,'candidate':candidate,'goal':goal,'macro':macro,'matches':result['matches'],'proof':result['proof'],'dependencies':macro['deps'],'sources':result['sources'],'witness':witness}
        return {**data,'digest':digest(data)}

    def consolidate(self,revision,candidate,goal,approval,confirm):
        need(confirm is True,'Explicit consolidation approval required');p=self.consolidate_preview(revision,candidate,goal);need(approval==p['digest'],'Preview expired or changed')
        rid,base,m=self.open();need(rid==revision,'Stale revision');old=validate_snapshot(base);macro=p['macro'];source='approved explicit macro; base='+rid+'; witness='+p['witness']
        sources={**m['sources'],candidate:source}
        with tempfile.TemporaryDirectory(dir=self.path) as td:
            db=Path(td)/'stage.db';shutil.copyfile(base,db);r=self.runtime(db)
            try:need(r.add(macro,True)==candidate,'Unexpected macro identity')
            finally:r.close()
            need(validate_snapshot(db)=={**old,candidate:macro},'Unexpected admission delta');manifest_capacity(db,sources,rid)
            return self.publish(db,sources,rid)

    def reuse(self,revision,candidate,goal):
        rid,db,m=self.open();need(revision==rid,'Stale revision');cells=validate_snapshot(db)
        need(type(candidate) is str and candidate in cells and cells[candidate]['kind']=='macro','Macro inactive or unknown');macro_check(cells[candidate],cells)
        # Existing composition executor proves concrete equivalence; bind to persisted body.
        result=self.execute(rid,candidate,goal);need(result['macro']==cells[candidate],'Persisted macro differs from verified operation')
        if result['verified']:
            need(any(p['cell']==candidate for p in result['proof']),'Macro proof not used')
            B.verify({'goal':goal,'status':'OK','learned':None,'matches':result['matches'],'proof':result['proof']},goal,cells)
        return {**result,'stored_macro':True,'admission_source':m['sources'][candidate],'reason':('Verified reuse of active persisted macro' if result['verified'] else result['reason'])}

    def cascade_preview(self,revision,cid):
        rid,db,m=self.open();need(revision==rid and type(cid) is str and S.HEX.fullmatch(cid),'Stale revision or bad ID');cells=validate_snapshot(db);need(cid in cells,'Cell inactive')
        removed={cid};changed=True
        while changed:
            old=len(removed);removed.update(k for k,b in cells.items() if removed.intersection(b.get('deps',[])));changed=len(removed)!=old
        data={'revision':rid,'id':cid,'removed':sorted(removed)};return {**data,'digest':digest(data)}

    def revoke(self,cid,revision):
        p=self.cascade_preview(revision,cid);need(len(p['removed'])==1,'Dependent macros: use explicit cascade preview and approval');return super().revoke(cid,revision)

    def cascade(self,revision,cid,approval,confirm):
        need(confirm is True,'Explicit cascade approval required');p=self.cascade_preview(revision,cid);need(p['digest']==approval,'Cascade preview expired or changed');rid,base,m=self.open();need(rid==revision,'Stale revision');old=validate_snapshot(base)
        with tempfile.TemporaryDirectory(dir=self.path) as td:
            db=Path(td)/'stage.db';shutil.copyfile(base,db);r=self.runtime(db)
            try:need(r.revoke(cid)==p['removed'],'Unexpected dependency cascade')
            finally:r.close()
            need(validate_snapshot(db)=={k:v for k,v in old.items() if k not in p['removed']},'Unexpected revocation delta')
            manifest_capacity(db,m['sources'],rid);return self.publish(db,m['sources'],rid)

    def restore(self,target,approval):
        p=self.restore_preview(target);need(p['digest']==approval,'Restore preview expired or changed');db,m=self.revision(target);validate_snapshot(db);manifest_capacity(db,m['sources'],p['current'])
        need(self.open()[0]==p['current'],'Stale revision');return self.publish(db,m['sources'],p['current'])

    def export_bundle(self):
        state=self.state();rid,db,m=self.open();need(rid==state['revision'],'Stale revision');active=validate_snapshot(db)
        cells=[{'id':c['id'],'body':c['body'],'source':c['source']} for c in state['cells'] if c['active']]
        need({c['id']:c['body'] for c in cells}==active,'Export snapshot disagreement')
        need(bool(cells),'No active cells to export');payload={'format':FORMAT,'revision':rid,'cells':cells,'inactive_excluded':state['total']-len(cells)};packet={'payload':payload,'digest':digest(payload),'revision':rid}
        need(len(S.encode(packet))<=MAX_BUNDLE-4096,'Export size cap');return packet

    def export_data(self):
        if any(c['active'] and c['body']['kind']=='macro' for c in self.state()['cells']):
            return self.export_bundle()
        return super().export_data()

    def _build_bundle(self,packet,db):
        need(type(packet) is dict and set(packet)=={'payload','digest','revision'} and len(S.encode(packet))<=MAX_BUNDLE-4096,'Invalid export envelope');p=packet['payload']
        need(type(p) is dict and set(p)=={'format','revision','cells','inactive_excluded'} and p['format']==FORMAT and packet['revision']==p['revision'] and type(p['revision']) is str and S.HEX.fullmatch(p['revision']) and type(p['inactive_excluded']) is int and p['inactive_excluded']>=0 and packet['digest']==digest(p),'Invalid export digest or format')
        rows=p['cells'];need(type(rows) is list and 1<=len(rows)<=C.MAX_REFERENCE,'Bundle capacity');need(len(rows)+p['inactive_excluded']<=C.MAX_REFERENCE,'Source capacity')
        rules=list(S.RULES.values());cells={};sources={};r=self.runtime(db)
        try:
            for row in rows:
                need(type(row) is dict and set(row)=={'id','body','source'},'Invalid export row');cid,b,src=row['id'],row['body'],row['source']
                need(type(cid) is str and S.HEX.fullmatch(cid) and cid not in cells and type(b) is dict and cid==digest(b),'Invalid or duplicate cell identity')
                need(type(src) is str and 0<len(src.strip())<=240 and all(ord(x)>=32 for x in src),'Invalid declared source')
                k=b.get('kind')
                if k=='fact':need(b==S.clean_fact(b.get('atom')),'Invalid explicit fact')
                elif k=='rule':need(b in rules,'Unsupported rule template')
                else:macro_check(b,cells)
                cells[cid]=b;sources[cid]=src
            C.add_checked(r,[(b,k) for k,b in cells.items()],True)
        except Hold as exc:raise ValueError(str(exc)) from exc
        finally:r.close()
        need(validate_snapshot(db)==cells,'Import readback mismatch');return cells,sources

    def bundle_preview(self,packet):
        rid,base,m=self.open();need(self.state()['total']==0,'Logical bundle import requires empty workspace')
        with tempfile.TemporaryDirectory() as td:
            db=Path(td)/'bundle.db';cells,sources=self._build_bundle(packet,db);manifest_capacity(db,sources,rid)
        data={'revision':rid,'bundle_digest':packet['digest'],'source_revision':packet['payload']['revision'],'count':len(cells),'macros':sum(b['kind']=='macro' for b in cells.values()),'inactive_excluded':packet['payload']['inactive_excluded'],'note':'Source strings are declared, not authenticated. Active logical records only; no history or hypothetical results.'}
        return {**data,'digest':digest(data)}

    def bundle_import(self,packet,approval,confirm):
        need(confirm is True,'Explicit import rights and approval required');p=self.bundle_preview(packet);need(p['digest']==approval,'Bundle preview expired or changed');rid,_,_=self.open();need(rid==p['revision'],'Stale revision')
        with tempfile.TemporaryDirectory(dir=self.path) as td:
            db=Path(td)/'bundle.db';cells,sources=self._build_bundle(packet,db);manifest_capacity(db,sources,rid);return self.publish(db,sources,rid)


def server(store,port=0):
    h=I.server(store,port);Base=h.RequestHandlerClass
    class Handler(Base):
        def do_GET(self):
            self.plastic_view=self.path
            if self.path=='/plasticity.js':
                if not self.allowed():return self.send({},403)
                return self.send((HERE/'plasticity.js').read_bytes(),typ='text/javascript; charset=utf-8')
            if self.path in ('/plasticity-state','/plasticity-export'):
                if not self.authorized():return self.send({},403)
                try:return self.send(store.macro_state() if self.path=='/plasticity-state' else store.export_bundle())
                except (ValueError,OSError,S.sqlite3.Error,Hold) as exc:return self.send({'error':str(exc)},409)
            if self.path in ('/plasticity','/imagination'):self.path='/evolution'
            return super().do_GET()
        def send(self,data,code=200,typ='application/json'):
            view=getattr(self,'plastic_view',None)
            if view in ('/plasticity','/imagination') and self.path=='/evolution' and code==200 and isinstance(data,bytes):
                match=re.search(rb'content="([A-Za-z0-9_-]{43})"',data);need(match is not None,'Session shell missing')
                data=(HERE/'plasticity.html').read_bytes().replace(b'Plasticity 0.5',b'Plasticity 0.6 candidate').replace(b'Studio 0.5',b'Studio 0.6').replace(b'OFFLINE / REFERENCE',b'OFFLINE / SELECTED ENGINE') if view=='/plasticity' else (I.HERE/'imagination.html').read_bytes().replace(b'OFFLINE / REFERENCE',b'OFFLINE / SELECTED ENGINE').replace(b'<a href="/cognition">Cognition</a>',b'<a href="/cognition">Cognition</a><a href="/plasticity">Plasticity</a>',1)
                self.path='/plasticity-shell'
                return super().send(data.replace(b'__SESSION_TOKEN__',match[1]),code,typ)
            return super().send(data,code,typ)
        def do_POST(self):
            routes={'/consolidate-preview','/consolidate','/reuse','/cascade-preview','/cascade','/bundle-preview','/bundle-import'}
            if self.path not in routes:return super().do_POST()
            if not self.authorized() or self.headers.get_all('Origin')!=[f'http://127.0.0.1:{self.server.server_port}']:return self.send({},403)
            try:
                cap=MAX_BUNDLE if self.path.startswith('/bundle-') else 16384
                need(self.headers.get_all('Content-Type')==['application/json'] and not self.headers.get_all('Transfer-Encoding'),'JSON only');ns=self.headers.get_all('Content-Length') or [];need(len(ns)==1 and ns[0].isdigit() and 1<=int(ns[0])<=cap,'Request size');raw=self.rfile.read(int(ns[0]));need(len(raw)==int(ns[0]),'Incomplete request');v=B.strict(raw,cap);need(type(v) is dict,'Object required');keys=set(v);p=self.path
                if p in ('/consolidate-preview','/reuse') and keys=={'revision','candidate','goal'}:return self.send((store.consolidate_preview if p.endswith('preview') else store.reuse)(v['revision'],v['candidate'],v['goal']))
                if p=='/consolidate' and keys=={'revision','candidate','goal','digest','confirm'}:return self.send({'revision':store.consolidate(v['revision'],v['candidate'],v['goal'],v['digest'],v['confirm'])})
                if p=='/cascade-preview' and keys=={'revision','id'}:return self.send(store.cascade_preview(v['revision'],v['id']))
                if p=='/cascade' and keys=={'revision','id','digest','confirm'}:return self.send({'revision':store.cascade(v['revision'],v['id'],v['digest'],v['confirm'])})
                if p=='/bundle-preview' and keys=={'packet'}:return self.send(store.bundle_preview(v['packet']))
                if p=='/bundle-import' and keys=={'packet','digest','confirm'}:return self.send({'revision':store.bundle_import(v['packet'],v['digest'],v['confirm'])})
                raise ValueError('Invalid request')
            except (ValueError,OSError,S.sqlite3.Error,KeyError,TypeError,socket.timeout,Hold,RecursionError) as exc:return self.send({'error':str(exc)},400)
    h.RequestHandlerClass=Handler;return h

def main():
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--reference',action='store_true');p.add_argument('--exe');p.add_argument('--port',type=int,default=0);p.add_argument('--open',action='store_true');a=p.parse_args()
    if bool(a.exe)==a.reference:p.error('choose --exe or --reference explicitly')
    with Store(a.data,a.exe) as s,server(s,a.port) as h:
        url=f'http://127.0.0.1:{h.server_port}/plasticity';print(url,flush=True)
        if a.open:webbrowser.open(url)
        try:h.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
