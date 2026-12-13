"""Experimental BCE revision-bound learning registry. Trusted local operator only.
No new database, no live installation access, no model authority.
"""
import json, os, sqlite3, tempfile, shutil, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'BCE-021'))
import plasticity as P
S=P.S
B=S.B
sys.path.insert(0,str(ROOT/'BCE-013'))
import compiler as C
need=S.need
digest=S.digest
sys.path.insert(0,str(ROOT/'BCE-022-R2'))
sys.path.insert(0,str(ROOT/'BCE-022'))
from adapter_r2 import NativeRuntime, check_snapshot
from session_r2 import pack

class FixedRuntime(NativeRuntime):
    """Fixed 32-body upper bound; transport byte caps still take precedence."""
    def add_many(self,items,internal=False):
        items=list(items)
        need(self.calls+len(items)<=1100,'Native stage budget exhausted')
        for body,cid in items:
            need(S.digest(body)==cid and body.get('kind') in ('fact','rule','macro'),'Bad identity')
            need(body['kind']!='macro' or internal,'Macro authority')
        i=0
        while i<len(items):
            body,cid=items[i]
            if body['kind']=='macro':
                need(self.add(body,True)==cid,'Macro identity mismatch'); i+=1; continue
            group=[]
            for b,c in items[i:i+32]:
                if b['kind']=='macro':break
                trial=group+[(b,c)]
                try:pack([{'op':'add_batch','bodies':[x[0] for x in trial]}])
                except ValueError:
                    if not group:raise
                    break
                group=trial
            need(bool(group),'Empty group')
            receipt=self.request({'op':'add_batch','bodies':[x[0] for x in group]},True)
            need(receipt.get('ids')==[x[1] for x in group] and type(receipt.get('inserted')) is int and 0<=receipt['inserted']<=len(group),'Batch receipt disagreement')
            i+=len(group)

MAX_RECORDS=128
MAX_MANIFEST=524288
FORMAT='bcl-learning-v1'

def require_new_cell(manifest, cell_id):
    previously_admitted = any(
        row['status'] == 'VALID' and row.get('cell_id') == cell_id
        for row in manifest['learning']
    )
    need(cell_id not in manifest['sources'] and not previously_admitted,
         'Existing or revoked identity; reconcile first')

class Store(P.Store):
    """Native R2 isolated workspace; reference validator is not an execution fallback."""
    def __init__(self,path,exe=None):
        path=Path(path).resolve()
        need(exe is not None and Path(exe).resolve().is_file(),'Explicit trusted R2 executable required')
        self.native_exe=Path(exe).resolve()
        need((path/'BCL-LAB').is_file() and (path/'BCL-LAB').read_bytes()==b'BCL-MB2\n','Explicit lab workspace required')
        S.Store.__init__(self,path,self.native_exe)

    def call(self,db,req,write=False):
        started=time.monotonic()
        try:
            return FixedRuntime(self.native_exe,db,S.SC).request(req,write)
        except (S.Hold,B.Rejected,sqlite3.Error) as exc:
            # Keep the inherited Store rejection contract without a second execution path.
            raise ValueError(str(exc)) from exc
        finally:
            self.last={'op':req['op'],'elapsed_ms':round((time.monotonic()-started)*1000,3),'engine':self.engine}

    def _require_free_slot(self):
        state=self.state()
        highest_slot=max((row['slot'] for row in state['cells']),default=0)
        need(highest_slot<state['capacity_max'],'Workspace capacity reached')

    def publish(self,db,sources,parent,learning=None):
        # Full native snapshot check on disposable copy before publication.
        check_snapshot(self.native_exe,db,S.SC)
        P.validate_snapshot(db)
        return self._publish(db,sources,parent,learning)

    def revision(self,rid):
        # BCE-018's exact three-field schema rejects BCL manifests.
        need(type(rid) is str and S.HEX.fullmatch(rid),'Invalid revision ID')
        d=self.path/('rev-'+rid); mf=d/'manifest.json'; db=d/'store.db'
        need(d.is_dir() and not d.is_symlink() and mf.is_file() and not mf.is_symlink() and mf.stat().st_size<=MAX_MANIFEST,'Invalid revision directory')
        m=B.strict(mf.read_bytes(),MAX_MANIFEST)
        need(type(m) is dict and set(m)=={'db_sha256','sources','parent','learning'} and digest(m)==rid and m['db_sha256']==B.sha(B.file_state(db)),'Revision integrity failure')
        need(set(B.read_cells(db,S.SC))<=set(m['sources']),'Missing provenance')
        ledger=m['learning']
        need(type(ledger) is list and len(ledger)<=MAX_RECORDS,'Registry capacity/shape')
        for row in ledger:
            need(type(row) is dict and row.get('status') in ('VALID','INVALID','INSUFICIENT','REVOKED'),'Registry status')
            need(row.get('format')==FORMAT and row.get('id')==digest({k:v for k,v in row.items() if k!='id'}),'Registry record integrity')
        return db,m

    def open(self):
        rid=(self.path/'CURRENT').read_text(encoding='ascii').strip()
        db,m=self.revision(rid)
        return rid,db,m

    def _publish(self,db,sources,parent,learning=None):
        if parent is None:
            need(not (self.path/'CURRENT').exists(),'Initial publication only')
            previous=[]
        else:
            current,_,old=self.open()
            need(current==parent,'Stale revision')
            previous=old.get('learning',[])
        records=list(previous if learning is None else learning)
        need(records[:len(previous)]==previous,'Registry history cannot be rewritten')
        need(len(records)<=MAX_RECORDS,'Registry capacity reached')
        raw=B.file_state(db)
        m={'db_sha256':B.sha(raw),'sources':sources,'parent':parent,'learning':records}
        encoded=S.encode(m)
        need(len(encoded)<=MAX_MANIFEST,'Manifest capacity reached')
        rid=digest(m); dest=self.path/('rev-'+rid)
        if not dest.exists():
            with tempfile.TemporaryDirectory(dir=self.path) as td:
                d=Path(td)/'revision';d.mkdir()
                S.write(d/'store.db',raw);S.write(d/'manifest.json',encoded);d.rename(dest)
        need((dest/'store.db').read_bytes()==raw and (dest/'manifest.json').read_bytes()==encoded,'Revision collision')
        if parent is not None:need(self.open()[0]==parent,'Stale revision')
        with tempfile.TemporaryDirectory(dir=self.path) as td:
            p=Path(td)/'pointer';S.write(p,(rid+'\n').encode());os.replace(p,self.path/'CURRENT')
        return rid

    def registry(self):
        rid,db,m=self.open()
        active=P.validate_snapshot(db)
        rows=[]
        for row in m.get('learning',[]):
            status=row['status']
            if status=='VALID' and row.get('cell_id') not in active:status='REVOKED'
            rows.append({**row,'effective_status':status})
        return {'revision':rid,'records':rows}

    def preview_proposal(self,source,raw):
        rid,db,m=self.open()
        need(type(source) is str and len(source)<=64,'Source id')
        need(type(raw) is str and len(raw.encode())<=65536,'Proposal cap')
        record={'format':FORMAT,'base_revision':rid,'source':source,'raw_sha256':B.sha(raw.encode()),'status':'INSUFICIENT','reason':'Source not in trusted catalog','cell_id':None}
        if source in C.SOURCES:
            rec=C.record(source)
            record.update(source_sha256=rec['source_sha256'],contract_sha256=rec['contract_sha256'])
            try:
                proposal=C.strict(raw.encode())
                body=C.compile_proposal(proposal)
            except (ValueError,TypeError,KeyError,B.Rejected) as exc:
                record['reason']='Malformed or unsupported typed proposal'
            else:
                if proposal!=C.SOURCES[source]['proposal']:
                    record.update(status='INVALID',reason='Contradicts independently specified source contract')
                elif body['kind']=='rule' and digest(S.RULES['ohm-current']) not in B.read_cells(db,S.SC):
                    # The frozen arithmetic oracle derives current on its held-out
                    # circuits from independently seeded voltage and resistance.
                    record['reason']='Missing active Ohm current rule for the scoped oracle'
                else:
                    # Reuse frozen compiler's held-out oracle; infrastructure errors propagate.
                    proof=C.exercise(C.Backend(self.native_exe),db,body)
                    record.update(status='VALID',reason='Exact trusted contract and scoped counterexamples',cell_id=proof['cell_id'],body=body,validation=proof)
        return {'record':record,'approval':digest(record)}

    def commit_proposal(self,source,raw,approval,confirm):
        need(confirm is True,'Explicit owner approval required')
        preview=self.preview_proposal(source,raw)
        need(approval==preview['approval'],'Stale or changed approval')
        row=preview['record']
        rid,base,m=self.open();need(rid==row['base_revision'],'Stale revision')
        old=P.validate_snapshot(base);sources=dict(m['sources'])
        with tempfile.TemporaryDirectory(dir=self.path) as td:
            stage=Path(td)/'store.db';shutil.copyfile(base,stage)
            if row['status']=='VALID':
                cid=row['cell_id']
                require_new_cell(m,cid)
                self._require_free_slot()
                need(FixedRuntime(self.native_exe,stage,S.SC).add(row['body'])==cid,'Cell identity mismatch')
                need(P.validate_snapshot(stage)=={**old,cid:row['body']},'Unexpected active delta')
                sources[cid]='BCL reviewed '+source+'; '+row['source_sha256']
            else:
                need(B.file_state(stage)==B.file_state(base),'Negative learning changed database')
            row={**row,'authorization_digest':approval}
            row['id']=digest(row)
            return self.publish(stage,sources,rid,[*m.get('learning',[]),row])

    def clues(self,revision,predicate):
        # Reuse structural candidate discovery, not reference execution.
        rid,db,m=self.open();need(revision==rid and predicate in S.SC,'Stale revision or predicate')
        cells=P.validate_snapshot(db)
        candidates=[]
        rules=[(k,v) for k,v in sorted(cells.items()) if v['kind']=='rule']
        attempts=0
        for a,outer in rules:
            if outer['head'][0]!=predicate:continue
            for b,inner in rules:
                if a==b:continue
                for at,atom in enumerate(outer['body']):
                    if atom[0]!=inner['head'][0]:continue
                    attempts+=1
                    need(attempts<=128,'Composition candidate budget')
                    try:macro=P.C.unfold(a,outer,b,inner,at)
                    except (ValueError,P.Hold):continue
                    cid=digest(macro)
                    candidates.append({'id':cid,'macro':macro,'sources':{k:m['sources'][k] for k in macro['deps']}})
                    if len(candidates)>=16:return {'candidates':candidates}
        return {'candidates':candidates}

    def execute(self,revision,candidate,goal):
        rid,db,m=self.open();need(revision==rid,'Stale revision')
        baseline=self.query(goal)
        item=next((x for x in self.clues(rid,goal[0])['candidates'] if x['id']==candidate),None)
        need(item is not None,'Unknown candidate')
        macro=item['macro'];cells=P.validate_snapshot(db);P.macro_check(macro,cells)
        result={'revision':rid,'candidate':candidate,'macro':macro,'dependencies':macro['deps'],'sources':item['sources'],'matches':[],'proof':[],'verified':False,'status':'HOLD'}
        if baseline['status']!='OK':return {**result,'reason':'Baseline not positive'}
        facts={k:v for k,v in cells.items() if v['kind']=='fact' and v['atom'][0] in {a[0] for a in macro['body']}}
        rule={k:v for k,v in macro.items() if k not in ('deps','at')};rule['kind']='rule';rule_id=digest(rule)
        with tempfile.TemporaryDirectory() as td:
            stage=Path(td)/'compose.db'
            runtime=FixedRuntime(self.native_exe,stage,S.SC)
            runtime.add_many([(v,k) for k,v in facts.items()])
            runtime.add(rule)
            row=runtime.query(goal)
        if row['status']!='OK':return {**result,'reason':'Composed operation not positive'}
        B.verify(row,goal,{**facts,rule_id:rule})
        roots={B.canon(x['atom']):x['cell'] for x in row['proof']}
        need(all(roots.get(B.canon(a))==rule_id for a in row['matches']),'Composed rule not used')
        need(sorted(map(B.canon,row['matches']))==sorted(map(B.canon,baseline['matches'])),'Composition mismatch')
        for pr in row['proof']:
            if pr['cell']==rule_id:pr['cell']=candidate
        B.verify(row,goal,{**facts,candidate:macro});need(self.open()[0]==rid,'Revision changed')
        return {**result,'status':'OK','verified':True,'matches':row['matches'],'proof':row['proof'],'reason':'Native concrete agreement'}

    def consolidate_preview(self,revision,candidate,goal):
        self._require_free_slot()
        return super().consolidate_preview(revision,candidate,goal)

    def consolidate(self,revision,candidate,goal,approval,confirm):
        # Reuse original exact structural composition, but include the learning
        # record in the same revision publication (never a second pointer write).
        need(confirm is True,'Explicit consolidation approval required')
        p=self.consolidate_preview(revision,candidate,goal)
        need(approval==p['digest'],'Stale composition approval')
        rid,base,m=self.open();need(rid==revision,'Stale revision')
        require_new_cell(m,candidate)
        old=P.validate_snapshot(base);macro=p['macro']
        P.macro_check(macro,old)
        with tempfile.TemporaryDirectory(dir=self.path) as td:
            stage=Path(td)/'store.db';shutil.copyfile(base,stage)
            runtime=FixedRuntime(self.native_exe,stage,S.SC)
            try:need(runtime.add(macro,True)==candidate,'Macro identity mismatch')
            finally:runtime.close()
            need(P.validate_snapshot(stage)=={**old,candidate:macro},'Unexpected macro delta')
            row={'format':FORMAT,'base_revision':rid,'source':'structural-unfolding','status':'VALID','reason':'Exact unfolding and concrete verified witness','cell_id':candidate,'body':macro,'validation':p,'authorization_digest':approval}
            row['id']=digest(row)
            sources={**m['sources'],candidate:'approved explicit macro; base='+rid+'; witness='+p['witness']}
            return self.publish(stage,sources,rid,[*m.get('learning',[]),row])

    def commit(self,data,approval):
        p=self.preview(data);need(approval==p['digest'],'Stale approval')
        rid,base,m=self.open();need(rid==p['revision'],'Stale revision')
        source,bodies,ids=self.package(data)
        old=P.validate_snapshot(base)
        for cid in ids:require_new_cell(m,cid)
        with tempfile.TemporaryDirectory(dir=self.path) as td:
            stage=Path(td)/'store.db';shutil.copyfile(base,stage)
            FixedRuntime(self.native_exe,stage,S.SC).add_many(zip(bodies,ids))
            need(P.validate_snapshot(stage)=={**old,**dict(zip(ids,bodies))},'Unexpected batch delta')
            return self.publish(stage,{**m['sources'],**dict.fromkeys(ids,source)},rid)

    def cascade(self,revision,cid,approval,confirm):
        need(confirm is True,'Explicit cascade approval required')
        p=self.cascade_preview(revision,cid);need(p['digest']==approval,'Stale cascade approval')
        rid,base,m=self.open();need(rid==revision,'Stale revision')
        old=P.validate_snapshot(base)
        with tempfile.TemporaryDirectory(dir=self.path) as td:
            stage=Path(td)/'store.db';shutil.copyfile(base,stage)
            removed=FixedRuntime(self.native_exe,stage,S.SC).revoke(cid)
            need(removed==p['removed'],'Cascade mismatch')
            need(P.validate_snapshot(stage)=={k:v for k,v in old.items() if k not in removed},'Cascade delta mismatch')
            return self.publish(stage,m['sources'],rid)

    def bundle_preview(self,*args,**kwargs):
        raise ValueError('Native bundle preview not qualified')

    def bundle_import(self,*args,**kwargs):
        raise ValueError('Native bundle import not qualified')

    def restore(self,target,approval):
        # Preserve learning history across ancestor restores; effective validity
        # follows active cells in the restored revision, not old confidence.
        return super().restore(target,approval)

def initialize_lab(path):
    path=Path(path).resolve()
    need(not path.exists(),'New disposable directory required')
    path.mkdir(parents=True)
    (path/'BCL-LAB').write_bytes(b'BCL-MB2\n')
    return path
