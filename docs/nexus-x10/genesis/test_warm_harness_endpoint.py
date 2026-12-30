"""Authored native-receipt fixtures and real loopback transport, no model inference."""
import http.client
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import types
import unittest
import uuid
from copy import deepcopy

import warm_harness_endpoint as w
import harness_endpoint as cold
from test_harness_endpoint import FixtureController, TOKEN
from test_prefix_kv_native import metrics

SESSION="a"*32
REQ=dict(model="Rapid",messages=[dict(role="user",content="hello")],context_tokens=256,threads=2,max_tokens=4)


def row(prompt,prior,cache,hits=0):
    return dict(prompt_tokens=prompt,generated_tokens=[9],cache_prompt=cache,slot=0,
                common_prefix_bound=w.prefix.lcp(prior,prompt) if prior else 0,
                prompt_n=len(prompt)-hits,cache_n=hits,predicted_n=1)


def dispatch(ledger):
    ledger.guard(ledger.total);ledger.before_post(ledger.total)


class LedgerTests(unittest.TestCase):
    def test_exact_cold_warm_divergence(self):
        l=w.Ledger();prior=None
        for p,c,h in (([1,2,3],False,0),([1,2,3],True,2),([1,5,3],True,1),([8,5,3],True,0)):
            r=row(p,prior,c,h);dispatch(l)
            delta=(r['prompt_n'],h,1);l.accept_chat(tuple(a+b for a,b in zip(l.total,delta)),r,c);prior=p+[9]
        self.assertEqual(l.total,(9,3,4));self.assertEqual(l.prior,[8,5,3,9])
    def test_unaccounted_metrics_and_duplicate(self):
        l=w.Ledger();l.guard((0,0,0))
        with self.assertRaises(ValueError):l.before_post((1,0,0))
        l.before_post((0,0,0))
        with self.assertRaises(ValueError):l.before_post((0,0,0))
        with self.assertRaises(ValueError):l.accept_chat((3,1,1),row([1,2,3],None,False),False)
        self.assertEqual(l.total,(0,0,0));self.assertEqual(l.rows,[])
    def test_cold_cache_and_prefix_overreach(self):
        l=w.Ledger();dispatch(l)
        with self.assertRaises(ValueError):l.accept_chat((3,0,1),row([1,2,3],None,True),True)
        l.accept_chat((3,0,1),row([1,2,3],None,False),False);dispatch(l)
        with self.assertRaises(ValueError):l.accept_chat((4,2,2),row([1,5,3],l.prior,True,2),True)
    def test_cache_off_never_hits(self):
        l=w.Ledger();dispatch(l);l.accept_chat((3,0,1),row([1,2,3],None,False),False);dispatch(l)
        with self.assertRaises(ValueError):l.accept_chat((4,2,2),row([1,2,3],l.prior,False,2),False)
    def test_counter_and_turn_capacity(self):
        l=w.Ledger();l.total=(1023,0,0);dispatch(l)
        with self.assertRaises(ValueError):l.accept_chat((1026,0,1),row([1,2,3],None,False),False)
        l=w.Ledger();l.turn=w.MAX_TURNS
        with self.assertRaises(ValueError):l.guard(l.total)
    def test_original_cold_validator_and_three_axis_exact(self):
        a=object.__new__(w.Witness);a.ledger=w.Ledger();a.guard_calls=0;a.samples=[];a.metric_schema=None;a.original_warm=[]
        a.original_counters=w.pilot.real.counters
        a.pending=(200,metrics());self.assertEqual(a.counters(*a.pending)['status'],'OBSERVED_ZERO')
        a.ledger.before_post((0,0,0));a.ledger.accept_chat((3,0,1),row([1,2,3],None,False),False)
        a.pending=(200,metrics(3,0,1));self.assertEqual(a.counters(*a.pending)['status'],'EXACT_WARM_RECONCILED')
        self.assertEqual(a.original_warm[0]['reason'],'HOLD_NONZERO_TOKEN_COUNTER')
    def test_original_cold_nonzero_and_missing_cached_hold(self):
        for data in (metrics(1,0,0),metrics(0,1,0),metrics().replace(w.native.CACHED.encode(),b'unknown')):
            a=object.__new__(w.Witness);a.ledger=w.Ledger();a.guard_calls=0;a.samples=[];a.metric_schema=None;a.original_warm=[]
            a.original_counters=w.pilot.real.counters;a.pending=(200,data)
            with self.assertRaises(ValueError):a.counters(*a.pending)
    def test_source_pins(self):w.verify_sources()
    def test_bind_function_isolated_globals(self):
        def sample():return len([1,2,3])
        b=w.bind_function(sample,len=lambda x:9)
        self.assertIs(b.__code__,sample.__code__);self.assertEqual(sample(),3);self.assertEqual(b(),9)
    @unittest.skipUnless(os.name=='nt','Windows native membership constructor only')
    def test_native_overlay_construction_without_model(self):
        original=(w.pilot._engine,w.pilot.real.get,w.pilot.real.counters,w.pilot.cancellable_post,w.pilot.chat.stream_completion,w.pilot.SuspendedProcess)
        a=w.Witness()
        self.assertIs(a.engine.__code__,original[0].__code__)
        self.assertIs(a.request.original_post.__code__,original[3].__code__)
        self.assertEqual(original,(w.pilot._engine,w.pilot.real.get,w.pilot.real.counters,w.pilot.cancellable_post,w.pilot.chat.stream_completion,w.pilot.SuspendedProcess))
        print('G167R_NATIVE_OVERLAY_CONSTRUCTION=PASS dispatches=0',flush=True)


class WitnessTests(unittest.TestCase):
    def fixture(self):
        a=object.__new__(w.Witness);a.ledger=w.Ledger();a.ledger.guard((0,0,0));a.endpoint=(123,'fixture');a.job=object();a.owner=lambda:None
        a.requested=w.pilot.CompletionRequest('hello','Rapid',4,REQ['messages'],True,256,2,False)
        a.template=None;a.attempted_posts=0;a.binding=None
        self.posts=[]
        def post(port,key,path,body,cancel,job,**kw):
            self.posts.append((path,deepcopy(body)))
            return {'prompt':'native template'} if path=='/apply-template' else {'tokens':[1,2,3]} if path=='/tokenize' else {'content':'fixture'}
        a.request=types.SimpleNamespace(original_post=post,tokens=None,started=None,cache=False,tap=None)
        a.read=lambda _:a.ledger.total
        return a
    def call(self,a,path,body):return a.post(*a.endpoint,path,body,None,a.job)
    def template_tokenize(self,a):
        self.call(a,'/apply-template',{'messages':REQ['messages']})
        self.call(a,'/tokenize',{'content':'native template','add_special':True,'parse_special':True})
    def completion(self,a):
        return self.call(a,'/completion',dict(prompt=[1,2,3],n_predict=4,temperature=0,seed=1,stream=True,cache_prompt=False))
    def test_exact_chat_template_and_token_post(self):
        a=self.fixture();self.template_tokenize(a);self.completion(a)
        self.assertEqual(self.posts[-1][1],dict(prompt=[1,2,3],n_predict=4,temperature=0,seed=1,stream=True,cache_prompt=False,id_slot=0,return_tokens=True))
        self.assertEqual(a.attempted_posts,1)
        with self.assertRaises(ValueError):self.completion(a)
    def test_wrong_template_token_body_or_job(self):
        a=self.fixture()
        with self.assertRaises(ValueError):self.call(a,'/apply-template',{'messages':[]})
        self.call(a,'/apply-template',{'messages':REQ['messages']})
        with self.assertRaises(ValueError):self.call(a,'/tokenize',{'content':'forged','add_special':True,'parse_special':True})
        with self.assertRaises(ValueError):a.post(*a.endpoint,'/tokenize',{},None,object())
        self.assertEqual(len(self.posts),1)
    def test_bad_original_completion_shape_and_capacity(self):
        a=self.fixture();self.template_tokenize(a)
        with self.assertRaises(ValueError):self.call(a,'/completion',dict(prompt=[1,2],n_predict=4,temperature=0,seed=1,stream=True,cache_prompt=False))
        a.ledger.total=(1023,0,0)
        with self.assertRaises(ValueError):self.completion(a)
        self.assertEqual(a.attempted_posts,0)
    def test_wrong_endpoint_before_post(self):
        a=self.fixture()
        with self.assertRaises(ValueError):a.post(123,'wrong','/apply-template',{'messages':REQ['messages']},None,a.job)
        self.assertEqual(self.posts,[])
    def test_exact_receipt_and_generated_digest(self):
        a=self.fixture();self.template_tokenize(a);self.completion(a)
        r=a.request;r.tap=types.SimpleNamespace(events=[(r.started+1,dict(stop=False,tokens=[9],content='fixture')),
            (r.started+2,dict(stop=True,tokens=[],id_slot=0,truncated=False,timings=dict(prompt_n=3,cache_n=0,predicted_n=1,prompt_ms=1,predicted_ms=1)))],invalid=False,pending=None)
        r.prepare=lambda *_:None;a.read=lambda _:(3,0,1)
        receipt=dict(status=w.SUCCESS,release=w.RESIDENT,real_dispatches=1,neural_inference='COMPLETION_OBSERVED',turn=1,
            model_sha256=w.pre.MODEL_SHA,map_sha256=w.pre.MAP_SHA,runtime_sha256=w.pre.D.SERVER,cap_bytes=w.CAP*1024**2,
            role='Rapid',context_tokens=256,chat_template='RUNTIME_APPLIED_NOT_PHYSICALLY_QUALIFIED',process_witness='PROCESS_IMAGE_FILE_MATCH',
            load_kind='COLD',load_ms=1,turn_ms=2,wall_us=3,hardware_sha256='1'*64,volume_sha256='2'*64,resource_scope='fixture',
            completion=dict(response='fixture',tokens_evaluated=3,tokens_predicted=1,finish_reason='stop'),
            memory=dict(active_processes=1,job_limit_bytes=w.CAP*1024**2,private_bytes=128,peak_job_commit_bytes=256,working_set_bytes=128,peak_working_set_bytes=256))
        for k,bad in (('model_sha256','0'*64),('map_sha256','0'*64),('runtime_sha256','0'*64),('role','Mediu'),('cap_bytes',1),('process_witness','UNKNOWN')):
            with self.assertRaises(ValueError):a.accept(dict(receipt,**{k:bad}))
        e=a.accept(receipt);self.assertEqual(e['counter_total'],(3,0,1));self.assertEqual(e['generated_id_digest'],w.token_digest([9]))
    def test_dispose_requires_original_exit(self):
        def demo(release):
            yield {}
            return {'release':release}
        for r in ('OWNED_JOB_EXIT','HOLD_RELEASE_UNCONFIRMED'):
            g=demo(r);next(g);self.assertEqual(w.dispose(g),r)


class ResidentFixture(FixtureController):
    """HTTP-only fixture; no model, job, native metrics or performance observation."""
    IDLE_SECONDS=30
    def __init__(self):
        super().__init__();self.retired=False;self.quarantined=False;self.engine=None;self.cache_enabled=True;self.warm_evidence=None
        self.identity=dict(model_sha256='1'*64,map_sha256='2'*64,runtime_sha256='3'*64,hardware_sha256='4'*64,volume_sha256='5'*64,resource_scope='fixture',cap_bytes=w.CAP*1024**2,role='Rapid',context_tokens=256)
        self.witness=types.SimpleNamespace(binding=tuple(self.identity[k] for k in w.BINDINGS));self.closed=0
    def status(self):
        return dict(super().status(),resident=self.engine is not None,active=self.busy(),status='CONFIGURED_NOT_ADMITTED',task=self.task)
    def generate(self,body):
        result=super().generate(body);self.engine=object();self.task['release']=w.RESIDENT
        return result
    def snapshot(self,task):
        r=super().snapshot(task)
        if r['status']=='PILOT_COMPLETION_RELEASE_PASS':
            turn=len(self.calls);r.update(self.identity);r.update(status=w.SUCCESS,release=w.RESIDENT,turn=turn)
            self.warm_evidence=dict(task=task,turn=turn,identity=self.witness.binding,processed_tokens=5-(turn>1),cached_tokens=int(turn>1),predicted_tokens=3)
            if self.bad:r.update(self.bad)
        return r
    def close(self):
        self.closed+=1;self.retired=True;self.engine=None;self.finish.set();self.warm_evidence=None
        if self.task:self.task['release']='OWNED_JOB_EXIT'
        return self.status()


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.c=ResidentFixture();self.s=w.Server(self.c,TOKEN,SESSION)
        self.worker=threading.Thread(target=self.s.serve_forever,kwargs={'poll_interval':.02});self.worker.start()
    def tearDown(self):
        self.c.finish.set();self.s.shutdown();self.s.server_close();self.worker.join(5);self.c.close()
    def request(self,method,path,body=None,headers=None):
        h={'Authorization':'Bearer '+TOKEN,'X-BCE-Session-ID':SESSION}
        if headers:h.update(headers)
        if body is not None:h['Content-Type']='application/json'
        conn=http.client.HTTPConnection('127.0.0.1',self.s.server_port,timeout=5)
        try:
            conn.request(method,path,body=json.dumps(body).encode() if body is not None else None,headers=h)
            r=conn.getresponse();return r.status,r.read()
        finally:conn.close()
    def post(self,body=None,**kw):return self.request('POST','/v1/chat/completions',REQ if body is None else body,**kw)
    def test_two_turns_and_measured_status_fixture(self):
        for i in range(2):
            st,raw=self.post();self.assertEqual(st,200);self.assertEqual(json.loads(raw)['usage']['prompt_tokens_details']['cached_tokens'],i)
            end=time.monotonic()+2
            while self.s.active is not None and time.monotonic()<end:time.sleep(.01)
        self.assertTrue(all(x['persistent'] and x['stream'] for x in self.c.calls))
        st,raw=self.request('GET','/v1/bce/session/status');self.assertEqual(st,200);self.assertEqual(json.loads(raw)['observed']['turn'],2)
    def test_sse_success_and_usage(self):
        st,raw=self.post(dict(REQ,stream=True,stream_options={'include_usage':True}));self.assertEqual(st,200);self.assertIn(b'data: [DONE]',raw);self.assertIn(b'cached_tokens',raw)
    def test_cross_session_auth_and_model_list(self):
        self.assertEqual(self.post(headers={'X-BCE-Session-ID':'b'*32})[0],403)
        self.assertEqual(self.post(headers={'Authorization':'Bearer wrong'})[0],401)
        st,raw=self.request('GET','/v1/models');self.assertEqual(st,200);self.assertEqual([x['id'] for x in json.loads(raw)['data']],['Rapid']);self.assertEqual(self.c.calls,[])
    def test_profile_never_falls_back(self):
        for bad in (dict(REQ,model='Mediu'),dict(REQ,threads=1),dict(REQ,context_tokens=512),dict(REQ,max_tokens=5)):
            self.assertEqual(self.post(bad)[0],409)
        self.assertEqual(self.c.calls,[])
    def test_close_retires_and_confirmed_release(self):
        self.assertEqual(self.post()[0],200)
        end=time.monotonic()+2
        while self.s.active is not None and time.monotonic()<end:time.sleep(.01)
        st,raw=self.request('POST','/v1/bce/session/close',{});self.assertEqual(st,200);self.assertEqual(json.loads(raw)['release'],'OWNED_JOB_EXIT')
        self.assertEqual(self.post()[0],409);self.assertEqual(len(self.c.calls),1)
    def test_expiry_never_restarts(self):
        self.assertEqual(self.post()[0],200)
        end=time.monotonic()+2
        while self.s.active is not None and time.monotonic()<end:time.sleep(.01)
        self.c.close();self.assertEqual(self.post()[0],409);self.assertEqual(len(self.c.calls),1)
    def test_witness_mismatch_never_done_and_retires(self):
        self.c.bad={'turn':99}
        st,raw=self.post(dict(REQ,stream=True));self.assertEqual(st,200);self.assertNotIn(b'data: [DONE]',raw)
        self.assertTrue(self.s.retired);self.assertEqual(self.post()[0],409)
    def test_request_cancel_exact_session_and_retirement(self):
        self.c.finish.clear();rid=uuid.uuid4().hex;out=[]
        t=threading.Thread(target=lambda:out.append(self.post(headers={'X-BCE-Request-ID':rid})));t.start();self.assertTrue(self.c.started.wait(2))
        self.assertEqual(self.request('POST','/v1/bce/cancel',{'request_id':'b'*32})[0],409)
        self.assertEqual(self.request('POST','/v1/bce/cancel',{'request_id':rid})[0],202);t.join(5);self.assertFalse(t.is_alive())
        self.assertEqual(out[0][0],409);self.assertEqual(len(self.c.stops),1);self.assertEqual(self.post()[0],409)
    def test_receipt_identity_revision_retires(self):
        self.c.bad={"model_sha256":"9"*64}
        st,raw=self.post(dict(REQ,stream=True));self.assertEqual(st,200);self.assertNotIn(b"data: [DONE]",raw);self.assertTrue(self.s.retired)
    def test_request_id_replay(self):
        rid=uuid.uuid4().hex;self.assertEqual(self.post(headers={'X-BCE-Request-ID':rid})[0],200)
        end=time.monotonic()+2
        while self.s.active is not None and time.monotonic()<end:time.sleep(.01)
        self.assertEqual(self.post(headers={'X-BCE-Request-ID':rid})[0],409);self.assertEqual(len(self.c.calls),1)


class OriginalRefusal(unittest.TestCase):
    def test_actual_controller_no_model(self):
        c=w.Controller();s=w.Server(c,TOKEN,SESSION)
        try:
            self.assertEqual(s.configured(),[])
            body,_=cold.normalize(REQ)
            with self.assertRaisesRegex(ValueError,'HOLD_SELECTED_ROLE_UNAVAILABLE'):s.start(body,uuid.uuid4().hex)
            self.assertIsNone(c.task);self.assertFalse(c.busy())
            print('G167R_ORIGINAL_NO_MODEL=PASS dispatches=0',flush=True)
        finally:s.server_close();c.close()
    @unittest.skipUnless(os.name=='nt','Windows controller pre-dispatch refusal')
    def test_actual_controller_ineligible_model_size(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
            p=Path(temp).resolve();a=p/'bad.zip';m=p/'bad.gguf';a.write_bytes(b'bad archive');m.write_bytes(b'bad model')
            c=w.Controller();s=w.Server(c,TOKEN,SESSION)
            try:
                self.assertIn('roles',c.configure(dict(archive=str(a),models={'Rapid':str(m)},work_dir=str(p),policy_dir=''),persist=False))
                body,_=cold.normalize(REQ);lease,hold=s.start(body,uuid.uuid4().hex);self.assertIsNone(hold)
                r=c.wait(lease.task,10);self.assertEqual(r.get('reason'),'HOLD_WARM_MODEL_SCOPE');self.assertEqual(r.get('real_dispatches'),0)
                self.assertEqual(r.get('release'),'NOT_STARTED');self.assertFalse(c.busy());s.done(lease)
                print('G167R_ORIGINAL_WRONG_MODEL=PASS dispatches=0',flush=True)
            finally:s.server_close();c.close()

if __name__=='__main__':unittest.main()
