"""Bounded native runtime adapter, no implicit reference fallback.
Only owner-selected trusted executable and disposable/staged DBs.
"""
import time, tempfile, sqlite3
from pathlib import Path
from contextlib import closing
import studio as S
B=S.B
from core import Hold

class NativeRuntime:
    def __init__(self, exe, db, schema):
        self.exe=Path(exe).resolve(); self.db=Path(db).resolve(); self.schema=schema
        self.deadline=time.monotonic()+300; self.calls=0
    def request(self, req, write=False):
        left=self.deadline-time.monotonic()
        if left<=0 or self.calls>=1100: raise Hold('Native stage budget exhausted')
        self.calls+=1
        r=B.bounded([self.exe,self.db,B.canon(self.schema),*(['--write'] if write else []),'--gate'],req,wall=min(10,left))
        if r.get('status')!='OK':
            raise Hold('Native HOLD: '+str(r.get('reason') or r.get('response',{}).get('reason','transport failure')))
        ans=r.get('response',{}); v=ans.get('value')
        if ans.get('status')!='OK' or type(v) is not dict: raise Hold('Invalid native receipt')
        return v
    def add(self, body, internal=False):
        expected=S.digest(body)
        if body.get('kind')=='macro':
            if not internal: raise Hold('Macro authority')
            a,b=body['deps'];req={'op':'compose','outer':a,'inner':b,'at':body['at']}
        else: req={'op':'add','body':body}
        v=self.request(req,True)
        if v.get('id')!=expected: raise Hold('Native identity disagreement')
        return expected
    def revoke(self, cid):
        v=self.request({'op':'revoke','id':cid},True).get('revoked')
        if type(v) is not list or any(type(x) is not str for x in v) or v!=sorted(set(v)):
            raise Hold('Invalid native cascade receipt')
        return v
    def query(self, goal, budget=20000, learn=False, route='auto', trace=False):
        if learn: raise Hold('Automatic learning disabled')
        return self.request({'op':'query','goal':goal,'budget':budget,'learn':False,'route':route,'trace':trace})
    def close(self): pass # each bounded call owns and closes its process


def check_snapshot(exe, db, schema):
    """Native validates complete staged snapshot; compare every row and sequence.
    The authoritative source is never opened by the native worker.
    """
    raw=B.file_state(db)
    with tempfile.TemporaryDirectory() as td:
        stage=Path(td)/'check.db'; stage.write_bytes(raw)
        with closing(sqlite3.connect(stage.resolve().as_uri()+'?mode=ro',uri=True)) as con:
            rows=[{'slot':slot,'id':cid,'body':B.strict(body),'active':bool(on)} for slot,cid,body,on in con.execute('SELECT slot,id,body,active FROM cell ORDER BY slot')]
            seq=con.execute("SELECT seq FROM sqlite_sequence WHERE name='cell'").fetchone()
        r=NativeRuntime(exe,stage,schema)
        hello=r.request({'op':'hello'})
        S.need(hello.get('protocol')=='BCE/1' and hello.get('engine')=='native-rust' and hello.get('write') is False and hello.get('association_authority') is False,'Native handshake disagreement')
        v=r.request({'op':'snapshot'})
        S.need(v=={'schema':schema,'sequence':seq[0] if seq else 0,'cells':rows},'Native snapshot disagreement')
    S.need(B.file_state(db)==raw,'Snapshot source changed')
