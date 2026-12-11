"""Atomic explicit batch append on disposable stages; no automatic replay."""
import json,sys,tempfile,sqlite3,time
from pathlib import Path
from contextlib import closing
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'BCE-022'))
sys.path.insert(0,str(HERE.parent/'BCE-017'))
from native_adapter import NativeRuntime as Original,S,B,Hold
from session_r2 import run_session,pack,MAX_FRAMES

def choose_limit(count,last_ms=0,previous=32):
    # Conservative heuristic, not a measured optimal policy. Shrink only between successful groups.
    cap=32 if count<256 else 16 if count<768 else 8
    if last_ms>=2500:cap=min(cap,max(1,previous//2))
    return min(previous,cap)

class NativeRuntime(Original):
    def request_many(self,reqs,write=False):
        logical=sum(len(r['bodies']) if r['op']=='add_batch' else 1 for r in reqs)
        left=self.deadline-time.monotonic()
        if left<=0 or self.calls+logical>1100:raise Hold('Native stage budget exhausted')
        pack(reqs);self.calls+=logical
        self.sessions=getattr(self,'sessions',0)+1
        receipt=run_session([self.exe,self.db,B.canon(self.schema),*(['--write'] if write else []),'--gate'],reqs,wall=min(10,left))
        self.last_ms=receipt.get('elapsed_ms',0)
        record={k:v for k,v in receipt.items() if k!='values'}
        # No fact payload or arbitrary stderr. Emit detailed phase observations for failures and slow sessions.
        if receipt.get('status')!='OK' or self.last_ms>=1000:
            print('BCE022_R2_SESSION '+json.dumps({'ops':[x['op'] for x in reqs],'logical':logical,'receipt':record},sort_keys=True),file=sys.stderr,flush=True)
        if receipt.get('status')!='OK':raise Hold('Native HOLD: '+str(receipt.get('reason')))
        return receipt['values']
    def request(self,req,write=False):return self.request_many([req],write)[0]
    def add_many(self,items,internal=False):
        items=list(items)
        if self.calls+len(items)>1100:raise Hold('Native stage budget exhausted')
        for b,cid in items:
            if S.digest(b)!=cid or b.get('kind') not in ('fact','rule','macro'):raise Hold('Unexpected requested identity')
            if b['kind']=='macro' and not internal:raise Hold('Macro authority')
        if self.db.exists():
            with closing(sqlite3.connect(self.db.resolve().as_uri()+'?mode=ro',uri=True,timeout=0)) as con:
                count=con.execute('SELECT count(*) FROM cell').fetchone()[0]
        else:count=0
        i=0;limit=32
        while i<len(items):
            b,cid=items[i]
            if b['kind']=='macro':
                if self.add(b,True)!=cid:raise Hold('Native macro identity disagreement')
                i+=1;count+=1;continue
            limit=choose_limit(count,getattr(self,'last_ms',0),limit)
            group=[]
            for body,identity in items[i:i+limit]:
                if body['kind']=='macro':break
                trial=group+[(body,identity)]
                try:pack([{'op':'add_batch','bodies':[x[0] for x in trial]}])
                except ValueError:
                    if not group:raise Hold('Bulk request cap')
                    break
                group=trial
            if not group:raise Hold('Empty batch')
            v=self.request({'op':'add_batch','bodies':[x[0] for x in group]},True)
            if v.get('ids')!=[x[1] for x in group] or type(v.get('inserted')) is not int or not 0<=v['inserted']<=len(group):raise Hold('Native bulk identity disagreement')
            count+=v['inserted'];i+=len(group)

def add_checked(r,items,internal=False):
    if isinstance(r,NativeRuntime):return r.add_many(items,internal)
    for b,cid in items:
        if r.add(b,internal and b['kind']=='macro')!=cid:raise Hold('Unexpected cell identity')

def check_snapshot(exe,db,schema):
    raw=B.file_state(db)
    with tempfile.TemporaryDirectory() as td:
        stage=Path(td)/'check.db';stage.write_bytes(raw)
        with closing(sqlite3.connect(stage.resolve().as_uri()+'?mode=ro',uri=True)) as con:
            rows=[{'slot':slot,'id':cid,'body':B.strict(body),'active':bool(on)} for slot,cid,body,on in con.execute('SELECT slot,id,body,active FROM cell ORDER BY slot')]
            seq=con.execute("SELECT seq FROM sqlite_sequence WHERE name='cell'").fetchone()
        hello,v=NativeRuntime(exe,stage,schema).request_many([{'op':'hello'},{'op':'snapshot'}])
        S.need(hello.get('protocol')=='BCE/1' and hello.get('engine')=='native-rust' and hello.get('write') is False and hello.get('association_authority') is False,'Native handshake disagreement')
        S.need(v=={'schema':schema,'sequence':seq[0] if seq else 0,'cells':rows},'Native snapshot disagreement')
    S.need(B.file_state(db)==raw,'Snapshot source changed')
