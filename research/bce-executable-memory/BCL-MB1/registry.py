"""Experimental BCE revision-bound learning registry. Trusted local operator only.
No new database, no live installation access, no model authority.
"""
import json, os, re, tempfile, shutil, sys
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
    """Reference-only isolated workspace. All writes use inherited writer lock."""
    def __init__(self,path,exe=None):
        path=Path(path).resolve()
        need(exe is None,'Native integration not qualified')
        need((path/'BCL-LAB').is_file() and (path/'BCL-LAB').read_bytes()==b'BCL-MB1\n','Explicit lab workspace required')
        super().__init__(path,None)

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

    def publish(self,db,sources,parent,learning=None):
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
                    proof=C.exercise(C.Backend(),db,body)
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
                need(self.state()['total']<P.C.MAX_REFERENCE,'Workspace capacity reached')
                need(C.Backend().add(stage,row['body'])==cid,'Cell identity mismatch')
                need(P.validate_snapshot(stage)=={**old,cid:row['body']},'Unexpected active delta')
                sources[cid]='BCL reviewed '+source+'; '+row['source_sha256']
            else:
                need(B.file_state(stage)==B.file_state(base),'Negative learning changed database')
            row={**row,'authorization_digest':approval}
            row['id']=digest(row)
            return self.publish(stage,sources,rid,[*m.get('learning',[]),row])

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
            runtime=S.Runtime(stage,S.SC)
            try:need(runtime.add(macro,True)==candidate,'Macro identity mismatch')
            finally:runtime.close()
            need(P.validate_snapshot(stage)=={**old,candidate:macro},'Unexpected macro delta')
            row={'format':FORMAT,'base_revision':rid,'source':'structural-unfolding','status':'VALID','reason':'Exact unfolding and concrete verified witness','cell_id':candidate,'body':macro,'validation':p,'authorization_digest':approval}
            row['id']=digest(row)
            sources={**m['sources'],candidate:'approved explicit macro; base='+rid+'; witness='+p['witness']}
            return self.publish(stage,sources,rid,[*m.get('learning',[]),row])

    def restore(self,target,approval):
        # Preserve learning history across ancestor restores; effective validity
        # follows active cells in the restored revision, not old confidence.
        return super().restore(target,approval)

def initialize_lab(path):
    path=Path(path).resolve()
    need(not path.exists(),'New disposable directory required')
    path.mkdir(parents=True)
    (path/'BCL-LAB').write_bytes(b'BCL-MB1\n')
    return path
