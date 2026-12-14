"""One fixture-only transport/approval check, no real model or native run."""
import hashlib,json,sys,threading,zipfile
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
import cognitive_frames as F
import cog003_converter as C

calls=[]
class Fixture(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_POST(self):
        assert self.path=='/v1/chat/completions'
        d=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        calls.append(d)
        assert d['stream'] is False and d['cache_prompt'] is False
        raw=F.canonical({'model':'fixture-only','choices':[{'finish_reason':'stop','message':{'role':'assistant','content':'{"indices":[0]}'}}], 'usage':{'prompt_tokens':100,'completion_tokens':8,'total_tokens':108}})
        self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)

server=HTTPServer(('127.0.0.1',0),Fixture)
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
allowed=[['power','pump','?v'],['power','fan','?v']]
q=['What is power of pump?','Give me the fan wattage.','Give me the fan wattage.']
# fixture index=0 points to fan; known parser maps pump separately
allowed.reverse()
parse=lambda q,l: allowed[1] if q=='What is power of pump?' else None
valid=lambda g:g in allowed
model=C.LocalModel(server.server_port,'fixture-only',5)
try:
    req=F.request(q,'EN'); prep=C.prepare(req,parse,valid,allowed,model)
    assert prep['intent']['status']=='NEEDS_APPROVAL' and model.attempts==1
    assert prep['intent']['goals']==[allowed[1],allowed[0],allowed[0]]
    assert len(json.loads(calls[0]['messages'][1]['content'])['questions'])==1
    assert prep['cost']['logical_unknown_questions']==2
    try: C.approve(req,parse,valid,allowed,prep,'0'*64)
    except ValueError: approval_refused=True
    else: raise AssertionError('wrong approval accepted')
    approved=C.approve(req,parse,valid,allowed,prep,prep['intent']['proposal_sha256'])
    assert approved['status']=='READY' and F.batch(approved)['slots']==[0,1,1]
    direct=C.prepare(F.request([q[0],q[0]],'EN'),parse,valid,allowed,model)
    assert direct['intent']['status']=='READY' and direct['cost']['model_calls']==0 and model.attempts==1
finally:
    server.shutdown();server.server_close();thread.join(2)
# Historical exact artifact, no native replay; do not treat arbitrary file as authority.
p=Path('/mnt/data/COG-001-functional-receipt.zip')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='afd06d6965566eb7d887b2af3e53374769980927f796b0b89be6b94375965b58'
with zipfile.ZipFile(p) as z: artifact=json.loads(z.read('demo-result.json'))
a=artifact['first']; goals=[['power','pump','?v'],['power','pump','?v'],['power','fan','?v']]
r=C.render(a,goals);assert [v['values'] for v in r]==[['48'],['48'],['27']]
# changed proof reference must be refused, no claim of independent proof verification
old=a['packet']['results'][0]['matches'][0][2];a['packet']['results'][0]['matches'][0][2]='99'
try:C.render(a,goals)
except ValueError: evidence_refused=True
else:raise AssertionError('changed answer accepted')
a['packet']['results'][0]['matches'][0][2]=old
# Recover original COG-002 learned record through actual native bridge recall, without executing the engine.
sys.path.append('/tmp/cog002');sys.path.append('/mnt/data/cog002_native_work')
import cog002_native_bridge as B
recalled=B.recall(Path('/tmp/cog002_run/symbols'),Path('/tmp/cog002_run/result.json'))
assert recalled['symbol_ref']==B.SYMBOL and not recalled['native_verified'] and not recalled['authority']
assert hashlib.sha256(Path('/mnt/data/candidate-raca.exe').read_bytes()).hexdigest()==B.ENGINE
result={'status':'PASS_FIXTURE_TRANSPORT_AND_RECALL','host':'Linux Python '+sys.version.split()[0], 'real_model_calls':0,'fixture_http_calls':len(calls),'native_calls':0,'model_token_measurements':None,'fixture_usage_fields_only':{'prompt_tokens':prep['cost']['prompt_tokens'],'completion_tokens':prep['cost']['completion_tokens']},'logical_unknown_questions':2,'distinct_model_questions':1,'approved_goals':approved['goals'],'unique_goals':F.batch(approved)['unique_goals'],'known_route_model_calls':direct['cost']['model_calls'],'wrong_approval_refused':approval_refused,'historical_render_values':[x['values'] for x in r],'historical_duplicate_proof_ref':r[0]['evidence_ref']==r[1]['evidence_ref'],'modified_evidence_refused':evidence_refused,'learned_symbol_recalled':recalled['symbol_ref'],'learned_symbol_authority':recalled['authority'],'learned_symbol_native_verified':recalled['native_verified'],'native_engine_sha256':B.ENGINE,'source_blob_pins':{n:__import__('subprocess').check_output(['git','hash-object',n],text=True).strip() for n in ('cog003_converter.py','cog003_pilot.py','smoke_cog003.py','cognitive_frames.py')},'independent':'HOLD'}
Path('smoke-result.json').write_bytes(F.canonical(result));print(json.dumps(result,indent=2))
