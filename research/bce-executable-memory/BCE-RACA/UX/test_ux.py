import http.client
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
import time
import types
import unittest
from unittest.mock import patch
import sys
import ux_app as U

class FakeP:
    def listener(self,p,pid):return pid==42
    def process_token(self,pid):return [pid,0,1]
    def observed(self,*a):return {'ok':True}
class FakeR:
    MIB=1024**2
    def margins(self,s,engine=False):return ({'ram':2**40,'commit':2**40,'storage':2**40}, {})

def wait(app):
    until=time.monotonic()+3
    while app.busy and time.monotonic()<until:time.sleep(.01)
    if app.busy:raise AssertionError('busy not cleared')

class UX(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.h={'can_run':True,'sample':{},'gpu':{'devices':[]},'cpu_logical':12}
        self.app=U.App(self.root/'cog',self.root/'engine',self.root,self.h)
    def tearDown(self):self.tmp.cleanup()
    def test_exact_user_greeting_no_worker(self):
        with patch.object(self.app,'native_run') as native,patch.object(self.app.brain,'complete') as llm:
            self.app.chat('Salut, cum te numesti','native');self.assertIn('Sunt BCE',self.app.messages[-1]['text']);self.assertIn('interfață',self.app.messages[-1]['source']);native.assert_not_called();llm.assert_not_called();self.assertFalse(self.app.busy)
    def test_two_messages_without_model(self):
        self.app.chat('Ce vreme este?','model');self.app.chat('Ce mai faci?','model');self.assertEqual(len(self.app.messages),4);self.assertFalse(self.app.busy);self.assertIn('Brain Manager',self.app.messages[-1]['text'])
    def test_port_rejects_chat_preserves_prompt(self):
        job=self.app.lab;job.proc=object();job.prompt={'id':1,'text':'Existing loopback port: ','approval':False}
        with patch.object(job,'send') as send:
            with self.assertRaisesRegex(ValueError,'Port local'):job.respond(1,'Salut, cum te numesti')
            self.assertEqual(job.prompt['id'],1);send.assert_not_called();job.respond(1,'8080');send.assert_called_once_with('8080');self.assertIsNone(job.prompt)
        job.proc=None
    def test_numeric_bounds_and_digest(self):
        for q,bad in [('Listener PID: ','0'),('Context size: ','1.2'),('Incremental RAM planning allowance MiB: ','-1'),('Incremental commit planning allowance MiB: ','99999'),('Existing GGUF SHA256: ','notsha')]:
            with self.subTest(q=q),self.assertRaises(ValueError):U.validate_prompt({'text':q,'approval':False},bad,None)
        p={'text':'Confirm the exact mapping','approval':True};m={'approval_sha256':'a'*64}
        with self.assertRaises(ValueError):U.validate_prompt(p,'b'*64,m)
        self.assertEqual(U.validate_prompt(p,'a'*64,m),'a'*64)
    def test_technical_cancel(self):
        stream=types.SimpleNamespace(close=lambda:None);job=self.app.lab;job.proc=types.SimpleNamespace(stdin=stream);job.prompt={'id':1,'text':'Existing loopback port: ','approval':False};job.cancel();self.assertIsNone(job.prompt);self.assertEqual(job.status,'CANCELLING');job.proc=None
    def test_no_native_lab_no_execution(self):
        with patch.object(self.app,'native_run') as native:self.app.chat('Care este puterea circuitului pump?','native');native.assert_not_called();self.assertIn('Brain Manager',self.app.messages[-1]['text'])
    def test_native_answer_requires_receipt(self):
        self.app.demo=self.root/'demo-brain';answer={'status':'DIRECT_RESULT','native':'COMPLETE','engine_sha256':U.B.ENGINE,'answers':[{'status':'OK','verified':True,'values':['48']}]}
        with patch.object(self.app,'native_run',return_value=(0,answer)):self.app.chat(U.EXAMPLE,'native');wait(self.app)
        self.assertIn('48 (verificat)',self.app.messages[-1]['text'])
        answer.pop('engine_sha256')
        with patch.object(self.app,'native_run',return_value=(0,answer)):self.app.chat(U.EXAMPLE,'native');wait(self.app)
        self.assertNotIn('48 (verificat)',self.app.messages[-1]['text'])
    def test_async_failure_recovery(self):
        self.app.brain.active={'name':'test'}
        with patch.object(self.app.brain,'complete',side_effect=ValueError('server oprit')):self.app.chat('Întrebare','model');wait(self.app)
        self.assertEqual(self.app.error,'server oprit');self.assertFalse(self.app.busy)
        with patch.object(self.app.brain,'complete',return_value='răspuns fixture'):self.app.chat('Altă întrebare','model');wait(self.app)
        self.assertEqual(self.app.messages[-1]['text'],'răspuns fixture');self.assertEqual(self.app.error,'')
    def test_one_active_operation(self):
        self.app.busy=True
        with self.assertRaisesRegex(ValueError,'în curs'):self.app.chat('Salut','native')
        self.app.busy=False
    def test_model_discovery_read_only_and_cpu_consent(self):
        calls=[]
        def local(p,path,body=None,timeout=3):
            calls.append((p,path,body));return {'data':[{'id':'local-model'}]}
        with patch.dict(sys.modules,{'cog005_product':FakeP()}),patch.object(U,'listener_inventory',return_value={8080:42}),patch.object(U,'local_json',side_effect=local):
            self.app.brain.discover();self.assertEqual(calls,[(8080,'/v1/models',None)]);self.assertIsNone(self.app.brain.active)
            ident=self.app.brain.found[0]['id']
            with self.assertRaises(ValueError):self.app.brain.select(ident,False)
            self.app.brain.select(ident,True);self.assertEqual(self.app.brain.active['name'],'local-model')
    def test_ollama_only_resident_cpu(self):
        with patch.dict(sys.modules,{'cog005_product':FakeP()}),patch.object(U,'listener_inventory',return_value={11434:42}),patch.object(U,'local_json',side_effect=[{'data':[{'id':'cpu'},{'id':'gpu'},{'id':'disk'}]},{'models':[{'name':'cpu','size':1024,'size_vram':0,'details':{'format':'gguf'}},{'name':'gpu','size':1024,'size_vram':20,'details':{'format':'gguf'}},{'name':'disk','size':0,'size_vram':0,'details':{'format':'gguf'}}]}]):
            self.app.brain.discover();self.assertEqual([x['name'] for x in self.app.brain.found],['cpu'])
    def test_model_context_and_unverified_label(self):
        brain=self.app.brain;brain.active={'name':'local-model','port':8080,'pid':42,'token':[42,0,1]};requests=[]
        def local(port,path,body=None,timeout=3):
            requests.append(body);return {'model':'local-model','choices':[{'finish_reason':'stop','message':{'role':'assistant','content':'fixture response'}}]}
        with patch.dict(sys.modules,{'cog005_product':FakeP(),'cog004_resources':FakeR()}),patch.object(U,'local_json',side_effect=local):
            self.app.chat('Prima întrebare','model');wait(self.app);self.app.chat('A doua întrebare','model');wait(self.app)
        self.assertEqual(len(requests),2);self.assertEqual(requests[1]['messages'][1]['content'],'Prima întrebare');self.assertNotIn('tools',requests[1]);self.assertIn('fără dovadă nativă',self.app.messages[-1]['source'])
    def test_model_changed_no_request(self):
        brain=self.app.brain;brain.active={'name':'local-model','port':8080,'pid':42,'token':[42,0,0]}
        with patch.dict(sys.modules,{'cog005_product':FakeP(),'cog004_resources':FakeR()}),patch.object(U,'local_json') as local:
            with self.assertRaises(ValueError):brain.complete('test',self.root)
            local.assert_not_called()
    def test_http_separation_and_origin(self):
        token='token';server=ThreadingHTTPServer(('127.0.0.1',0),BaseHTTPRequestHandler);origin='http://127.0.0.1:'+str(server.server_port);server.RequestHandlerClass=U.handler(self.app,token,origin);t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        def req(path,body=None,other=None):
            c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=3)
            try:
                h={'X-BCE-Token':token,'Origin':other or origin,'Content-Type':'application/json'};c.request('GET' if body is None else 'POST',path,body=json.dumps(body) if body is not None else None,headers=h);r=c.getresponse();return r.status,r.read()
            finally:c.close()
        try:
            status,html=req('/');self.assertEqual(status,200);self.assertIn(b'id="chat"',html);self.assertIn(b'id="lab" class="page" hidden',html)
            self.assertEqual(req('/chat',{'text':'Salut, cum te numesti','route':'native'},'https://elsewhere.test')[0],403)
            self.assertEqual(req('/chat',{'text':'Salut, cum te numesti','route':'native'})[0],200)
            self.assertIn('Sunt BCE',json.loads(req('/state')[1])['messages'][-1]['text']);self.assertEqual(req('/lab/start',{'mode':'3'})[0],400)
            self.assertEqual(req('/chat',{'text':'Alt mesaj','route':'model'})[0],200)
        finally:server.shutdown();server.server_close();t.join(3)

if __name__=='__main__':unittest.main(verbosity=2)
