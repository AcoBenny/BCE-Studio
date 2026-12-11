"""BCE-018: revision-scoped navigation of explicit knowledge. No model or training.
Extends the existing Studio; the frozen store and engine remain unchanged.
"""
import argparse, json, secrets, socket, sys, time, webbrowser
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'BCE-017'))
import studio as S
from core import Index, address, tags
B=S.B; need=S.need; digest=S.digest

class Store(S.Store):
    def navigation_index(self):
        state=self.state(); ix=Index()
        for c in state['cells']:
            if c['active']:ix.change((c['id'],c['slot'],c['body']),True)
        return state,ix

    def navigate(self,path,clues):
        need(type(path) is list and len(path)<=5 and all(type(x) is int and 0<=x<(64 if i==0 else 4) for i,x in enumerate(path)),'Invalid RSM path')
        need(type(clues) is list and len(clues)<=8 and all(type(x) is str and 0<len(x)<=80 for x in clues),'Invalid clue list')
        state,ix=self.navigation_index(); prefix=tuple(path); events=[]; counts={'tree':0,'inverted':0}
        def tick(k):counts[k]+=1
        def within(ids):return sorted(i for i in ids if address(ix.cells[i][1])[:len(prefix)]==prefix)
        tree=within(ix.find(clues,'tree',lambda **e:events.append(e),lambda:tick('tree')))
        inv=within(ix.find(clues,'inverted',tick=lambda:tick('inverted')))
        scan=within([i for i,_,b in ix.cells.values() if set(clues)<=tags(b)])
        need(tree==inv==scan,'Navigation route disagreement')
        children=[]
        if len(path)<5:
            for i in range(64 if not path else 4):
                p=prefix+(i,); children.append({'path':list(p),'active':sum(address(c[1])[:len(p)]==p for c in ix.cells.values()),'matches':sum(address(ix.cells[k][1])[:len(p)]==p for k in tree)})
        return {'revision':state['revision'],'path':path,'clues':clues,'children':children,'matches':tree,'inverted':inv,'scan':scan,'counts':{**counts,'scan':len(ix.cells)},'events':events[:256],'events_total':len(events),'cells':[{'id':k,'address':list(address(ix.cells[k][1])),'kind':ix.cells[k][2]['kind'],'label':ix.cells[k][2].get('atom',ix.cells[k][2].get('head'))} for k in tree]}

    def inspect_cell(self,cid,revision):
        state,ix=self.navigation_index();need(revision==state['revision'] and type(cid) is str and S.HEX.fullmatch(cid),'Stale revision or bad ID')
        cell=next((c for c in state['cells'] if c['id']==cid),None);need(cell is not None,'Unknown cell')
        b=cell['body'];a=b.get('atom',b.get('head'));consumers=sorted(ix.post.get('in:'+a[0],set()));producers=sorted({x for atom in b.get('body',[]) for x in ix.head.get(atom[0],set())})
        n=cell['slot']-1
        return {'revision':revision,'cell':cell,'address':list(address(cell['slot'])),'hex':hex(n),'bits':format(n,'014b'),'clues':sorted(tags(b)),'declared_dependencies':sorted(b.get('deps',[])),'producers':producers,'consumers':consumers,'links_are_proof':False}

    def revision(self,rid):
        need(type(rid) is str and S.HEX.fullmatch(rid),'Invalid revision ID');d=self.path/('rev-'+rid);need(d.is_dir() and not d.is_symlink(),'Unknown revision')
        mf=d/'manifest.json';need(mf.is_file() and not mf.is_symlink() and mf.stat().st_size<=524288,'Invalid manifest')
        m=B.strict(mf.read_bytes(),524288);db=d/'store.db';need(type(m) is dict and set(m)=={'db_sha256','sources','parent'} and digest(m)==rid and m['db_sha256']==B.sha(B.file_state(db)),'Revision integrity failure')
        need(set(B.read_cells(db,S.SC))<=set(m['sources']),'Missing provenance');return db,m

    def history(self):
        rid=self.open()[0];seen=set();rows=[]
        while rid is not None:
            need(rid not in seen and len(rows)<512,'History limit or cycle');seen.add(rid);db,m=self.revision(rid)
            rows.append({'revision':rid,'parent':m['parent'],'active':len(B.read_cells(db,S.SC)),'db_sha256':m['db_sha256']});rid=m['parent']
        return rows

    def restore_preview(self,target):
        history=self.history();current=history[0]['revision'];need(target!=current and any(r['revision']==target for r in history),'Choose an ancestor revision')
        db,m=self.revision(target);data={'current':current,'target':target,'target_db_sha256':m['db_sha256'],'active':len(B.read_cells(db,S.SC))}
        return {**data,'digest':digest(data)}

    def restore(self,target,approval):
        p=self.restore_preview(target);need(approval==p['digest'],'Restore preview expired or changed');db,m=self.revision(target)
        return self.publish(db,m['sources'],p['current'])

    def export_data(self):
        state=self.state();groups={};by_rule={digest(v):k for k,v in S.RULES.items()}
        for c in state['cells']:
            if not c['active']:continue
            source=c['source'];need(type(source) is str,'Invalid source');g=groups.setdefault(source,[]);b=c['body']
            if b['kind']=='fact':g.append(('facts',S.clean_fact(b['atom'])['atom']))
            else:need(c['id'] in by_rule,'Unsupported export rule');g.append(('rules',by_rule[c['id']]))
        packages=[]
        for source,items in groups.items():
            for j in range(0,len(items),32):
                p={'source':source,'facts':[],'rules':[]}
                for k,v in items[j:j+32]:p[k].append(v)
                packages.append(p)
        return {'format':'bce-explicit-packages-v1','revision':state['revision'],'packages':packages,'inactive_excluded':state['total']-state['active'],'note':'Logical export only. Import packages individually with rights confirmation. Not a full DB backup.'}


def server(store,port=0):
    h=S.server(store,port);Base=h.RequestHandlerClass;token=secrets.token_urlsafe(32)
    class Handler(Base):
        def send(self,data,code=200,typ='application/json'):
            if self.path=='/' and code==200 and isinstance(data,bytes):
                data=data.replace(b'<button id="refresh">',b'<a href="/evolution">RSM / CRI / Revizii</a><button id="refresh">',1)
            return super().send(data,code,typ)
        def authorized(self):return self.allowed() and self.headers.get_all('X-BCE-Session')==[token]
        def do_GET(self):
            if self.path not in ('/evolution','/evolution.js','/history','/export'):return super().do_GET()
            if not self.allowed():return self.send({},403)
            if self.path=='/evolution':return self.send((HERE/'evolution.html').read_text(encoding='utf-8').replace('__SESSION_TOKEN__',token).encode(),typ='text/html; charset=utf-8')
            if self.path=='/evolution.js':return self.send((HERE/'evolution.js').read_bytes(),typ='text/javascript; charset=utf-8')
            if not self.authorized():return self.send({},403)
            try:return self.send(store.history() if self.path=='/history' else store.export_data())
            except (ValueError,OSError,S.sqlite3.Error,KeyError,TypeError) as e:return self.send({'error':str(e)},409)
        def do_POST(self):
            if self.path not in ('/navigate','/inspect-cell','/restore-preview','/restore'):return super().do_POST()
            if not self.authorized() or self.headers.get_all('Origin')!=[f'http://127.0.0.1:{self.server.server_port}']:return self.send({},403)
            try:
                need(self.headers.get_all('Content-Type')==['application/json'] and not self.headers.get_all('Transfer-Encoding'),'JSON only');ns=self.headers.get_all('Content-Length') or [];need(len(ns)==1 and ns[0].isdigit() and 1<=int(ns[0])<=16384,'Request size');raw=self.rfile.read(int(ns[0]));need(len(raw)==int(ns[0]),'Incomplete request');v=B.strict(raw,16384)
                need(type(v) is dict,'Object required')
                if self.path=='/navigate' and set(v)=={'path','tags'}:return self.send(store.navigate(v['path'],v['tags']))
                if self.path=='/inspect-cell' and set(v)=={'id','revision'}:return self.send(store.inspect_cell(v['id'],v['revision']))
                if self.path=='/restore-preview' and set(v)=={'target'}:return self.send(store.restore_preview(v['target']))
                if self.path=='/restore' and set(v)=={'target','digest','confirm'} and v['confirm'] is True:return self.send({'revision':store.restore(v['target'],v['digest'])})
                raise ValueError('Invalid request or missing confirmation')
            except (ValueError,OSError,S.sqlite3.Error,KeyError,TypeError,socket.timeout) as e:return self.send({'error':str(e)},400)
    h.RequestHandlerClass=Handler;return h


def main():
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--exe');p.add_argument('--reference',action='store_true');p.add_argument('--port',type=int,default=0);p.add_argument('--open',action='store_true');a=p.parse_args()
    if bool(a.exe)==a.reference:p.error('choose --exe or --reference explicitly')
    with Store(a.data,a.exe) as s,server(s,a.port) as h:
        url=f'http://127.0.0.1:{h.server_port}/evolution';print(url,flush=True)
        if a.open:webbrowser.open(url)
        try:h.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
