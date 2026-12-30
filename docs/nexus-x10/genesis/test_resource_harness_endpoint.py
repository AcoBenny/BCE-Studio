"""G16.8R contracts. Authored fixtures are not inference evidence.
One independent Windows hosted test queries the actual pinned runtime, model-free.
"""
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import uuid

import resource_harness_endpoint as e
import test_harness_endpoint as old
import test_backend_capability as b
from universal_placement import MIB, Model

BASE=dict(old.REQ,context_tokens=256,max_tokens=16)
class Contract(unittest.TestCase):
    def test_pins(self):e.verify_sources()
    def test_cold_cpu_default(self):
        body,_=e.normalize(BASE)
        self.assertEqual(body['bce_plan'],e.Intent('Rapid',256,1,224,16,'AUTO','EXPLICIT_ROLE'))
        self.assertEqual((body['persistent'],body['device']),(False,'CPU'))
    def test_auto_roles_exact(self):
        for level,role in e.ROLE_POLICY.items():
            body,_=e.normalize(dict(BASE,model='auto',bce_workload_class=level))
            self.assertEqual((body['role'],body['bce_plan'].selection),(role,'DECLARED_WORKLOAD_CLASS'))
    def test_auto_budget_required(self):
        with self.assertRaisesRegex(ValueError,'HOLD_EXPLICIT_PROMPT_BUDGET_REQUIRED'):e.normalize(dict(BASE,context_tokens=0))
        body,_=e.normalize(dict(BASE,context_tokens=0,bce_prompt_tokens_max=241))
        self.assertEqual(body['bce_plan'].prompt_ceiling,241)
    def test_no_unknown_or_ambiguous_role(self):
        for extra in (dict(model='auto'),dict(model='auto',bce_workload_class='guess'),dict(bce_workload_class='simple'),dict(model='wrong')):
            with self.assertRaises(ValueError):e.normalize(dict(BASE,**extra))
    def test_invalid_budget(self):
        for x in (0,-1,True,None,225,2.0,'3'):
            with self.assertRaises(ValueError):e.normalize(dict(BASE,bce_prompt_tokens_max=x))
    def test_gpu_unknown_no_fallback(self):
        for v in ('GPU','CUDA','gpu',None,True):
            with self.assertRaises(ValueError):e.normalize(dict(BASE,bce_device=v))
    def test_unsupported_fields(self):
        for extra in (dict(tools=[]),dict(persistent=True),dict(seed=2),dict(threads=0),dict(n=2)):
            with self.assertRaises(ValueError):e.normalize(dict(BASE,**extra))


class Planning(unittest.TestCase):
    def setUp(self):
        self.host=b.host()
        self.cap=e.backend._make_cpu(b.receipt(),self.host)
        self.model=Model('1'*64,'2'*64,100*MIB,(10*MIB,10*MIB),((256,MIB),(512,2*MIB),(1024,4*MIB)),role='Rapid')
        self.intent=e.Intent('Rapid',0,1,241,16,'AUTO','EXPLICIT_ROLE')
    def pick(self,**kw):
        return e.select(kw.get('host',self.host),kw.get('model',self.model),kw.get('cap',self.cap),kw.get('intent',self.intent))
    def test_smallest_context_exact(self):
        p=self.pick()
        self.assertEqual((p['context'],p['threads'],p['kind'],p['layers'],p['vr_need']),(512,1,'CPU',0,0))
        self.assertEqual(p['model_sha256'],self.model.source_sha256)
        self.assertEqual(p['scope'],'PLAN_ONLY')
    def test_explicit_context_no_substitution(self):
        with self.assertRaises(ValueError):self.pick(intent=replace(self.intent,context=256))
        self.assertEqual(self.pick(intent=replace(self.intent,context=1024))['context'],1024)
    def test_exact_role(self):
        with self.assertRaises(ValueError):self.pick(intent=replace(self.intent,role='Complex'))
    def test_threads_not_silently_reduced(self):
        with self.assertRaises(ValueError):self.pick(intent=replace(self.intent,threads=3))
    def test_budget_pressure(self):
        with self.assertRaises(ValueError):self.pick(host=replace(self.host,ram=512*MIB))
    def test_wrong_volume(self):
        with self.assertRaises(ValueError):self.pick(cap=replace(self.cap,work_volume_sha256='0'*64))
    def test_stale_epoch(self):
        with self.assertRaises(ValueError):self.pick(host=replace(self.host,sample_ns=time.monotonic_ns()-3_000_000_000))
    def test_no_unverified_capability(self):
        with self.assertRaises(ValueError):self.pick(cap=replace(self.cap,evidence='FIXTURE_ONLY'))


class Fence(unittest.TestCase):
    def setUp(self):
        intent=e.Intent('Rapid',256,1,10,16,'CPU','EXPLICIT_ROLE')
        self.request=e.pilot.CompletionRequest('hello','Rapid',16,old.REQ['messages'],False,256,1)
        self.plan=dict(model_sha256='1'*64,map_sha256='2'*64,host_sha256='3'*64,volume_sha256='4'*64,work_volume_sha256='5'*64,
                       context=256,threads=1,cap_bytes=600*MIB,runtime_sha256=e.backend.SERVER)
        self.source=SimpleNamespace(check=lambda:None)
        self.runtime=SimpleNamespace(check=lambda:None,sha256=e.backend.ARCHIVE)
        self.job=SimpleNamespace(limits=lambda:SimpleNamespace(JobMemoryLimit=self.plan['cap_bytes']))
        self.cancel=threading.Event()
        self.f=e.NativeFence(intent,self.plan,self.request,self.source,self.runtime)
    def post(self,path,body):
        return self.f.post(123,'key',path,body,self.cancel,self.job)
    def prep(self,ids=None):
        ids=[1,2,3] if ids is None else ids
        with patch.object(e.pilot,'cancellable_post',side_effect=[{'prompt':'exact template'},{'tokens':ids}]) as remote:
            self.post('/apply-template',{'messages':self.request.messages})
            self.post('/tokenize',dict(content='exact template',add_special=True,parse_special=True))
            self.assertEqual(remote.call_count,2)
    def payload(self):
        return dict(prompt=[1,2,3],n_predict=16,temperature=0,seed=1,stream=False,cache_prompt=False)
    def test_one_exact_post_and_no_retry(self):
        self.prep()
        with patch.object(e.pilot,'cancellable_post',return_value={}) as remote:
            self.post('/completion',self.payload())
            with self.assertRaises(ValueError):self.post('/completion',self.payload())
            self.assertEqual(remote.call_count,1)
    def test_exact_native_ceiling(self):
        with self.assertRaisesRegex(ValueError,'HOLD_NATIVE_PROMPT_CEILING'):self.prep([1]*11)
        self.assertEqual(self.f.attempts,0)
    def test_no_template_or_cache_guess(self):
        with self.assertRaises(ValueError):self.post('/tokenize',{})
        self.prep()
        with patch.object(e.pilot,'cancellable_post') as remote:
            with self.assertRaises(ValueError):self.post('/completion',dict(self.payload(),cache_prompt=True))
            remote.assert_not_called()
    def test_changed_job_cap(self):
        self.prep()
        self.job.limits=lambda:SimpleNamespace(JobMemoryLimit=1)
        with patch.object(e.pilot,'cancellable_post') as remote:
            with self.assertRaisesRegex(ValueError,'HOLD_JOB_PLAN_CHANGED'):self.post('/completion',self.payload())
            remote.assert_not_called()
    def test_cancel_before_dispatch(self):
        self.prep();self.cancel.set()
        with patch.object(e.pilot,'cancellable_post') as remote:
            with self.assertRaises(Exception):self.post('/completion',self.payload())
            remote.assert_not_called()
    def original_receipt(self):
        # The producer's alpha_pilot.py stores real.SERVER_SHA, not ARCHIVE_SHA.
        # Derive the two identities from independent original modules, then bind pins.
        self.assertEqual(e.pilot.real.SERVER_SHA,e.backend.SERVER)
        self.assertEqual(e.pilot.native.ARCHIVE_SHA,e.backend.ARCHIVE)
        self.assertNotEqual(e.pilot.real.SERVER_SHA,e.pilot.native.ARCHIVE_SHA)
        self.prep()
        with patch.object(e.pilot,'cancellable_post',return_value={}):self.post('/completion',self.payload())
        return dict(status='PILOT_COMPLETION_RELEASE_PASS',role='Rapid',context_tokens=256,
            model_sha256=self.plan['model_sha256'],map_sha256=self.plan['map_sha256'],hardware_sha256=self.plan['host_sha256'],
            volume_sha256=self.plan['volume_sha256'],runtime_sha256=e.pilot.real.SERVER_SHA,cap_bytes=self.plan['cap_bytes'],
            release='OWNED_JOB_EXIT',real_dispatches=1,neural_inference='COMPLETION_OBSERVED',
            resource_scope='ENFORCED_OS_JOB_CAP_NOT_ENGINE_ALLOCATOR',chat_template='RUNTIME_APPLIED_NOT_PHYSICALLY_QUALIFIED',
            memory=dict(job_limit_bytes=self.plan['cap_bytes'],active_processes=1),completion=dict(tokens_evaluated=3,tokens_predicted=2))
    def test_receipt_identity_and_release(self):
        r=self.original_receipt()
        self.f.check_result(r)
        for k,v,code in (
            ('runtime_sha256',e.backend.ARCHIVE,'HOLD_NATIVE_EXECUTABLE_RECEIPT'),
            ('runtime_sha256','0'*64,'HOLD_NATIVE_EXECUTABLE_RECEIPT'),
            ('model_sha256','0'*64,'HOLD_NATIVE_MODEL_RECEIPT'),
            ('role','Complex','HOLD_NATIVE_REQUEST_RECEIPT'),('release','PENDING','HOLD_NATIVE_DISPATCH_RECEIPT'),
            ('context_tokens',512,'HOLD_NATIVE_REQUEST_RECEIPT'),('real_dispatches',2,'HOLD_NATIVE_DISPATCH_RECEIPT'),
            ('hardware_sha256','0'*64,'HOLD_NATIVE_HOST_RECEIPT'),('cap_bytes',1,'HOLD_NATIVE_RESOURCE_RECEIPT'),
            ('memory',{'job_limit_bytes':1,'active_processes':1},'HOLD_NATIVE_RESOURCE_RECEIPT'),
            ('chat_template','UNKNOWN','HOLD_NATIVE_TEMPLATE_RECEIPT'),
            ('completion',{'tokens_evaluated':2,'tokens_predicted':2},'HOLD_NATIVE_TOKEN_RECEIPT'),
            ('completion',None,'HOLD_NATIVE_RECEIPT_SHAPE')):
            with self.subTest(field=k,value=v),self.assertRaisesRegex(ValueError,'^'+code+'$'):
                self.f.check_result(dict(r,**{k:v}))
    def test_archive_and_selected_executable_pins_independent(self):
        r=self.original_receipt()
        for bad in (e.backend.SERVER,'0'*64):
            with self.subTest(held_archive=bad):
                self.runtime.sha256=bad
                with self.assertRaisesRegex(ValueError,'HOLD_NATIVE_ARCHIVE_RECEIPT'):self.f.check_result(r)
        self.runtime.sha256=e.backend.ARCHIVE
        for bad in (e.backend.ARCHIVE,'0'*64,None):
            with self.subTest(selected_executable=bad):
                self.plan['runtime_sha256']=bad
                with self.assertRaisesRegex(ValueError,'HOLD_NATIVE_EXECUTABLE_RECEIPT'):self.f.check_result(r)
        self.plan['runtime_sha256']=e.backend.SERVER;self.f.check_result(r)
    def test_plan_diagnostic_allowlist(self):
        self.assertIsNone(e.plan_reason({'status':'PILOT_COMPLETION_RELEASE_PASS'}))
        for code in ('HOLD_NATIVE_ARCHIVE_RECEIPT','HOLD_NATIVE_EXECUTABLE_RECEIPT','HOLD_NATIVE_TOKEN_RECEIPT'):
            self.assertEqual(e.plan_reason({'status':'HOLD_RESOURCE_PLAN','reason':code}),code)
        for unsafe in ('C:/private/secret','HOLD_UNRECOGNIZED_SECRET',None,{'secret':'value'}):
            self.assertEqual(e.plan_reason({'status':'HOLD_RESOURCE_PLAN','reason':unsafe}),'HOLD_RESOURCE_PLAN_UNCLASSIFIED')
    def test_bridge_reports_exact_receipt_hold_without_releasing_content(self):
        r=self.original_receipt()
        r['runtime_sha256']=e.backend.ARCHIVE
        r['completion']['response']='not exported'
        from contextlib import contextmanager
        @contextmanager
        def prepare_fixture(archive,model,work,intent,cancel,state):
            state['plan']=dict(self.plan,sample_ns=time.monotonic_ns(),native_worker_released=True)
            yield self.plan,self.source,self.runtime
        with patch.object(e,'prepare',prepare_fixture),patch.object(e,'NativeFence',return_value=self.f),patch.object(self.f,'run',return_value=r):
            held=e.ResourceBridge(self.f.intent).generate(None,None,None,request=self.request,cancel=self.cancel)
        self.assertEqual(held['status'],'HOLD_RESOURCE_PLAN')
        self.assertEqual(held['reason'],'HOLD_NATIVE_EXECUTABLE_RECEIPT')
        self.assertEqual(held['diagnostics']['resource_plan']['reason'],'HOLD_NATIVE_EXECUTABLE_RECEIPT')
        self.assertEqual((held['real_dispatches'],held['release']),(1,'OWNED_JOB_EXIT'))
        self.assertNotIn('completion',held)
    def test_original_live_budget_refusal(self):
        m=SimpleNamespace(source_sha256=self.plan['model_sha256'],map_sha256=self.plan['map_sha256'])
        with patch.object(e.pilot,'product_budget',return_value=dict(fit=False,cap_bytes=self.plan['cap_bytes'])):
            with self.assertRaisesRegex(ValueError,'HOLD_LIVE_BUDGET_PLAN_CHANGED'):self.f.product_budget(m,{},256,600)


class HTTP(unittest.TestCase):
    # Reuse actual HTTP transport helper without inheriting old test methods.
    request=old.HTTPTests.request
    post=old.HTTPTests.post
    code=old.HTTPTests.code
    def setUp(self):
        self.c=old.FixtureController()
        self.s=e.Server(self.c,old.TOKEN)
        self.worker=threading.Thread(target=self.s.serve_forever,kwargs={'poll_interval':.02});self.worker.start()
    tearDown=old.HTTPTests.tearDown
    def test_role_selection_and_status(self):
        self.c.bad={'diagnostics':{'resource_plan':{'authority':False}}}
        rid=uuid.uuid4().hex;headers={'X-BCE-Request-ID':rid}
        r=self.post(dict(BASE,model='auto',bce_workload_class='complex'),headers=headers)
        self.assertEqual(r[0],200);self.assertEqual(self.c.calls[-1]['role'],'Complex')
        self.assertEqual(self.c.calls[-1]['bce_plan'].role,'Complex')
        r=self.request('GET','/v1/bce/plan',headers=headers)
        self.assertEqual(r[0],200);self.assertFalse(json.loads(r[2])['plan']['authority'])
        self.assertEqual(self.request('GET','/v1/bce/plan',headers={'X-BCE-Request-ID':'0'*32})[0],409)
        self.assertEqual(self.post(BASE,headers=headers)[0],409)
    def test_unavailable_role_no_fallback(self):
        self.c.statuses=('Rapid',)
        r=self.post(dict(BASE,model='auto',bce_workload_class='medium'))
        self.assertEqual(self.code(r),'HOLD_SELECTED_ROLE_UNAVAILABLE')
        self.assertEqual(self.c.calls,[])
    def test_auth_and_no_gpu(self):
        self.assertEqual(self.post(BASE,headers={'Authorization':'Bearer fail'})[0],401)
        self.assertEqual(self.code(self.post(dict(BASE,bce_device='GPU'))),'HOLD_GPU_BACKEND_UNBOUND')
        self.assertEqual(self.c.calls,[])
    def test_sse_cold(self):
        r=self.post(dict(BASE,stream=True))
        self.assertEqual(r[0],200);self.assertIn(b'[DONE]',r[2]);self.assertFalse(self.c.calls[-1]['persistent'])


@unittest.skipUnless(os.name=='nt','Windows hosted native only')
class Native(unittest.TestCase):
    def test_real_native_model_free_planning(self):
        # The structural GGUF is zero-filled metadata/range test data, never loaded.
        # Missing hosted stage is a failure, not a skipped native observation.
        stage=Path(os.environ['G168R_STAGE']).resolve()
        archive=stage/e.backend.CPU_ASSET
        e.backend._imports()
        from test_model_map import fixture
        with tempfile.TemporaryDirectory(dir=stage) as d:
            model=Path(d)/'structural-fixture.gguf'
            fixture(model,fields={'llama.context_length':(4,512),'tokenizer.chat_template':(8,'fixture-template-not-executed')})
            with model.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
            state={'probe_unconfirmed':False}
            intent=e.Intent('Rapid',0,1,100,16,'CPU','EXPLICIT_ROLE')
            with e.prepare(archive,model,Path(d),intent,threading.Event(),state) as (plan,source,runtime):
                self.assertEqual((plan['context'],plan['threads'],plan['kind'],plan['model_sha256']),(256,1,'CPU',sha))
                self.assertEqual(runtime.sha256,e.backend.ARCHIVE)
                self.assertFalse(state['probe_unconfirmed'])
                self.assertGreater(state['native_profiles'],0)
                self.assertFalse(state['plan']['authority'])
                source.check();runtime.check()
            print('G168R_NATIVE_MODEL_FREE=PASS '+json.dumps(state['plan'],sort_keys=True)+' model_loads=0 dispatches=0',flush=True)
    def test_early_cancel(self):
        stage=Path(os.environ['G168R_STAGE']).resolve()
        archive=stage/e.backend.CPU_ASSET
        cancel=threading.Event();cancel.set()
        intent=e.Intent('Rapid',256,1,100,16,'CPU','EXPLICIT_ROLE')
        with tempfile.TemporaryDirectory(dir=stage) as d:
            model=Path(d)/'fixture.gguf';model.write_bytes(b'not a model')
            state={'probe_unconfirmed':False}
            with patch.object(e.backend,'_probe_cpu') as worker:
                with self.assertRaises(Exception):
                    with e.prepare(archive,model,Path(d),intent,cancel,state):self.fail('cancelled plan')
                worker.assert_not_called()
            self.assertFalse(state['probe_unconfirmed'])

if __name__=='__main__':unittest.main()
