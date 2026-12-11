"""Stage-scoped native sessions. No automatic fallback or replay."""
import json, sys, tempfile, sqlite3, time
from pathlib import Path
from contextlib import closing
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'BCE-022'))
sys.path.insert(0,str(HERE.parent/'BCE-017'))
from native_adapter import NativeRuntime as Original, S, B, Hold
from session import run_session, MAX_FRAMES, pack

class NativeRuntime(Original):
    def request_many(self,reqs,write=False):
        left=self.deadline-time.monotonic()
        if left<=0 or self.calls+len(reqs)>1100:raise Hold('Native stage budget exhausted')
        self.calls+=len(reqs)
        receipt=run_session([self.exe,self.db,B.canon(self.schema),*(['--write'] if write else []),'--gate'],reqs,wall=min(10,left))
        # Never log private payloads; actual accounting observations and op names only.
        if receipt.get('status')!='OK' or receipt.get('accounting_samples') and any(x['account'].get('job_active_processes')!=0 for x in receipt['accounting_samples']):
            record={k:v for k,v in receipt.items() if k!='values'};print('BCE022_R1_SESSION '+json.dumps({'ops':[x['op'] for x in reqs],'receipt':record},sort_keys=True),file=sys.stderr,flush=True)
        if receipt.get('status')!='OK':raise Hold('Native HOLD: '+str(receipt.get('reason')))
        return receipt['values']
    def request(self,req,write=False):return self.request_many([req],write)[0]
    def add_many(self,items,internal=False):
        requests=[];expected=[]
        for b,cid in items:
            if S.digest(b)!=cid:raise Hold('Unexpected requested identity')
            if b.get('kind')=='macro':
                if not internal:raise Hold('Macro authority')
                a,z=b['deps'];req={'op':'compose','outer':a,'inner':z,'at':b['at']}
            else:req={'op':'add','body':b}
            requests.append(req);expected.append(cid)
        for j in range(0,len(requests),MAX_FRAMES):
            group=requests[j:j+MAX_FRAMES];pack(group)
            if [x.get('id') for x in self.request_many(group,True)]!=expected[j:j+MAX_FRAMES]:raise Hold('Native identity disagreement')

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
