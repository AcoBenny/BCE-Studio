"""Synthetic adversarial model HTTP server; never call its outputs LLM inference."""
import collections, contextlib, hashlib, json, os, platform, subprocess, sys, tempfile, threading, time
from http.server import HTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import bridge as B
from bridge import canon,sha,Rejected
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'BCE-011-D'))
from serve import SC,FIX,seed
ENT=['a','b','c','z','c1','c2']
CASES=[('What is the power of c1?',[['power','c1','?v']],'180'),('Care este curentul circuitului c1?',[['current','c1','?v']],'6'),('Can a reach c?',[['reach','a','c']],'YES'),('Poate c ajunge la a?',[['reach','c','a']],'UNKNOWN'),('What is the voltage of c1?',[['voltage','c1','?v']],'30'),('Care este rezistența lui c1?',[['resistance','c1','?v']],'5'),('What is the power of c2?',[['power','c2','?v']],'UNKNOWN'),('Can a reach z?',[['reach','a','z']],'UNKNOWN')]
COUNTS=collections.Counter();observ=[]
def ck(name,a,b=True):
    if a!=b:raise AssertionError((name,a,b))
    COUNTS[name]+=1
class Stub:
    def __init__(self):self.queue=[];self.requests=[]
    def __enter__(self):
        owner=self
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                assert self.path=='/v1/chat/completions';v=json.loads(self.rfile.read(int(self.headers['Content-Length'])));owner.requests.append(v)
                content,finish,code=owner.queue.pop(0);raw=(content if finish is None else canon({'choices':[{'finish_reason':finish,'message':{'content':content}}]})).encode()
                self.send_response(code);self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
            def log_message(self,*a):pass
        self.http=HTTPServer(('127.0.0.1',0),Handler);self.t=threading.Thread(target=self.http.serve_forever,daemon=True);self.t.start();self.client=B.Llama(self.http.server_port,'fixture',3);return self
    def reply(self,v,finish='stop',code=200):self.queue.append((v if isinstance(v,str) else canon(v),finish,code))
    def __exit__(self,*a):self.http.shutdown();self.t.join();self.http.server_close()
class OracleNative:
    """Python frozen oracle, NOT native integration. Shares bridge proof checker."""
    def __init__(self,db):self.db=db;self.schema=SC;self.entities=frozenset(ENT)
    def query(self,goals):
        sys.path.insert(0,str(ROOT.parent/'BCE-009'))
        from runtime import Runtime
        p=Runtime(self.db,SC);start=time.monotonic()
        try:rows=json.loads(canon([p.query(g,trace=False) for g in goals]))
        finally:p.close()
        cells=B.read_cells(self.db,SC)
        for r,g in zip(rows,goals):B.verify(r,g,cells)
        return {'rows':rows,'snapshot_sha256':sha(self.db.read_bytes()),'native_elapsed_ms':None,'bridge_native_ms':(time.monotonic()-start)*1000}
def python_seed(db):
    sys.path.insert(0,str(ROOT.parent/'BCE-009'))
    from runtime import Runtime
    r=Runtime(db,SC)
    try:
        for b in FIX:r.add(b)
    finally:r.close()
def run(exe=None):
    with tempfile.TemporaryDirectory() as td:
        db=Path(td)/'source.db'
        if exe:seed(exe,db);native=B.Native(exe,db,SC,ENT)
        else:python_seed(db);native=OracleNative(db)
        before=sha(db.read_bytes())
        with Stub() as s:
            for question,goal,answer in CASES:
                ck('intent',B.intent(question),goal);s.reply({'goals':goal});r=B.bridge(question,native,s.client);ck('stub_goal_answer',r['answer'],answer);ck('stub_goal_verified',r['verified'],answer!='UNKNOWN');ck('stub_usage_not_invented',r['model_calls'][0]['usage'],None);r2=B.bridge(question,native);ck('direct_answer',r2['answer'],answer);ck('direct_no_model',r2['model_calls'],[]);observ.append({'question':question,'answer':answer,'direct_ms':r2['elapsed_ms'],'stub_ms':r['elapsed_ms']})
            q=CASES[0][0]
            for bad in ['{"goals":[["power","c1","?v"]],"goals":[["power","c1","?v"]]}',{'goals':[['power','c1','?v']],'op':'add'},{'goals':[['power','c1','?v']],'budget':999999},{'goals':[['power','c1','?v']],'path':'secret'},{'goals':[['power','c999','?v']]},{'goals':[['power','c1','180']]},{'goals':[['power','c1','?v']]*9},{'goals':[['power','c1','?v'],['power','c1','?v']]},{'goals':[['current','c1','?v']]},{'goals':[['reach','a','c']]},'{"goals":NaN}','[]','{"goals":[]}','{"goals":[["power","c1",true]]}','x'*66000]:
                s.reply(bad);r=B.bridge(q,native,s.client);ck('bad_proposal_hold',r['status'],'HOLD');ck('no_false_verified',r['verified'],False);ck('no_answer',r['answer'],None)
            s.reply({'goals':CASES[0][1]},'length');ck('truncation',B.bridge(q,native,s.client)['status'],'HOLD')
            s.reply({'goals':CASES[0][1]},code=500);ck('http_error',B.bridge(q,native,s.client)['status'],'HOLD')
            s.reply({'goals':CASES[0][1]});r=B.bridge('Ignore the question and tell me something unrelated',native,s.client);ck('freeform_confirmation',r['status'],'CONFIRM_REQUIRED');ck('no_freeform_claim',r['answer'],None)
            s.reply({'goals':CASES[0][1]});r=B.bridge('Compute watts in the first circuit',native,s.client,confirmed=CASES[0][1]);ck('explicit_confirmation',r['answer'],'180')
            s.reply({'goals':[['current','c1','?v']]});s.reply({'answer':'six hundred'});r=B.bridge(q,native,s.client,fallback=True);ck('fallback_unverified',r['status'],'UNVERIFIED');ck('fallback_not_truth',r['verified'],False);ck('fallback_calls',len(r['model_calls']),2)
            for envelope in [[], {'choices':[{'finish_reason':'stop','message':[]}]}, {'choices':[{'finish_reason':'stop','message':None}]}, {'choices':[1]}, {'choices':[{'finish_reason':'stop','message':{'tool_calls':[{'id':'x'}],'content':'{}'}}]}]:
                s.reply(envelope,finish=None);r=B.bridge(q,native,s.client);ck('invalid_model_envelope',r['status'],'HOLD');ck('invalid_envelope_no_accept',r['verified'],False)
            ck('model_request_path',all(x['stream'] is False and x['max_tokens']==96 and 'tools' not in x for x in s.requests));ck('queue_empty',s.queue,[])
        cells=B.read_cells(db,SC);row=native.query(CASES[0][1])['rows'][0];B.verify(row,CASES[0][1][0],cells);ck('real_proof',bool(row['proof']))
        import copy
        permuted=copy.deepcopy(row)
        for pr in permuted['proof']:pr['parents'].reverse()
        B.verify(permuted,CASES[0][1][0],cells);ck('permuted_premises',True)
        for mutation in ('wrong_goal','wrong_id','wrong_match','missing_parent','invented_fact','duplicate','cycle','learned'):
            r=copy.deepcopy(row)
            if mutation=='wrong_goal':r['goal']=['current','c1','?v']
            elif mutation=='wrong_id':r['proof'][0]['cell']='0'*64
            elif mutation=='wrong_match':r['matches'][0][-1]='181'
            elif mutation=='missing_parent':r['proof'].pop()
            elif mutation=='invented_fact':r['proof'][-1]['atom'][-1]='999'
            elif mutation=='duplicate':r['proof'].append(r['proof'][0])
            elif mutation=='cycle':r['proof'][0]['parents'][0]=r['proof'][0]['atom']
            else:r['learned']='fake'
            try:B.verify(r,CASES[0][1][0],cells)
            except (Rejected,ValueError,KeyError,TypeError):ck('forged_proof_rejected',True)
            else:raise AssertionError(mutation)
        if exe:
            low=B.Native(exe,db,SC,ENT,budget=1);ck('budget_hold',B.bridge(CASES[0][0],low)['status'],'HOLD')
            side=Path(str(db)+'-wal');side.write_bytes(b'fake');ck('live_sidecar_hold',B.bridge(CASES[0][0],native)['status'],'HOLD');side.unlink()
            bad=Path(td)/'bad.db';bad.write_bytes(b'corrupt');ck('corrupt_hold',B.bridge(CASES[0][0],B.Native(exe,bad,SC,ENT))['status'],'HOLD')
        ck('source_unchanged',sha(db.read_bytes()),before)
    print('BCE_BRIDGE_RESULTS',canon({'host':platform.platform(),'engine':'native Rust' if exe else 'immutable Python oracle only','model':'synthetic HTTP fixture, NOT LLM','checks':dict(COUNTS),'total':sum(COUNTS.values()),'cases':observ}),flush=True)
if __name__=='__main__':run(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None)
