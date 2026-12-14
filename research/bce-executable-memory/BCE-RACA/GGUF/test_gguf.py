"""Portable tests: no Windows/real engine/model invocation. Fake GGUF headers and processes only."""
import http.client,json,os,struct,sys,tempfile,threading,time,types,unittest
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
import gguf_manager as G
import gguf_shell as S

class R:
    def margins(self,s,engine=False):return s,{}
class P:
    def observed(self,*a):return {'ram':16*G.GIB,'commit':16*G.GIB,'storage':10*G.GIB}
    def listener(self,port,pid):return pid==42
    def process_token(self,pid):return [pid,0,1]
class Process:
    def __init__(self,*args):self.pid=42;self.args=args;self.running=True;self.stops=0
    def alive(self):return self.running
    def stop(self):self.stops+=1;self.running=False
    def metrics(self):return {'working_set_bytes':99,'private_commit_bytes':88}

def wait(app):
    until=time.monotonic()+3
    while app.busy and time.monotonic()<until:time.sleep(.01)
    if app.busy:raise AssertionError('busy not cleared')

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.h={'can_run':True,'sample':{},'gpu':{'devices':[]},'cpu_logical':12};self.app=S.App(self.root/'cog',self.root/'engine',self.root,self.h);self.b=self.app.brain
        self.models=self.root/'models';self.models.mkdir();self.runtime=self.root/'runtime';self.runtime.mkdir();self.engine=self.runtime/'llama-server.exe';self.dll=self.runtime/'ggml.dll'
        self.makepe(self.engine);self.makepe(self.dll);self.a=self.models/'a.gguf';self.z=self.models/'z.gguf';self.makegguf(self.a);self.makegguf(self.z,3)
        self.mods=patch.dict(sys.modules,{'cog004_resources':R(),'cog005_product':P()});self.mods.start()
    def tearDown(self):self.b.stop();self.mods.stop();self.tmp.cleanup()
    def makepe(self,p):
        h=bytearray(70);h[:2]=b'MZ';struct.pack_into('<I',h,60,64);h[64:]=b'PE\x00\x00\x64\x86';p.write_bytes(h)
    def makegguf(self,p,version=2):p.write_bytes(struct.pack('<4sIQQ',b'GGUF',version,1,1)+b'fixture')
    def import_both(self):
        self.b.set_runtime(str(self.engine),True);self.b.add(str(self.a));self.b.add(str(self.z));return list(self.b.catalog)
    def response(self,port,path,key,body=None,timeout=3):
        if path=='/health':return {'status':'ok'}
        if path=='/v1/models':return {'data':[{'id':self.b.proc.args[0][self.b.proc.args[0].index('--alias')+1]}]}
        return {'model':body['model'],'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':'fixture reply'}}]}
    def test_header_and_no_copy(self):
        row=G.gguf(self.a);self.assertEqual(row['version'],2);self.assertEqual(row['size'],31);self.b.add(str(self.a));self.assertEqual(len(self.b.catalog),1);self.b.add(str(self.a));self.assertEqual(len(self.b.catalog),1)
    def test_invalid_magic_version_split(self):
        for name,value in [('bad.gguf',b'x'*31),('v.gguf',struct.pack('<4sIQQ',b'GGUF',1,1,1)+b'x'),('a-00001-of-00002.gguf',self.a.read_bytes()),('mmproj-a.gguf',self.a.read_bytes())]:
            p=self.models/name;p.write_bytes(value)
            with self.assertRaises(ValueError):G.gguf(p)
    def test_symlink_and_relative(self):
        p=self.models/'link.gguf';p.symlink_to(self.a)
        for x in (p,Path('relative.gguf')):
            with self.assertRaises(ValueError):G.gguf(x)
    def test_runtime_consent_and_dll_pin(self):
        with self.assertRaises(ValueError):self.b.set_runtime(str(self.engine),False)
        self.b.set_runtime(str(self.engine),True);self.assertEqual(set(self.b.pins),{'llama-server.exe','ggml.dll'});self.assertIsNone(self.b.proc)
    def test_plan_reduces_context_and_holds(self):
        s={'ram':7*G.GIB,'commit':7*G.GIB,'storage':G.GIB};p=G.plan(4*G.GIB,s,12,{});self.assertEqual(p['context'],2048);self.assertEqual(p['threads'],6);self.assertIsNone(p['vram_budget_bytes'])
        s['ram']=s['commit']=int(6.6*G.GIB);self.assertEqual(G.plan(4*G.GIB,s,12,{})['context'],1024)
        s['ram']=1
        with self.assertRaises(ValueError):G.plan(4*G.GIB,s,12,{})
    def test_cpu_args_and_env(self):
        p={'context':1024,'threads':6};args=G.command(self.engine,self.a,p,49153,self.root/'key','alias');self.assertEqual(args[args.index('--host')+1],'127.0.0.1');self.assertEqual(args[args.index('--n-gpu-layers')+1],'0');self.assertEqual(args[args.index('--device')+1],'none');self.assertIn('--offline',args);self.assertIn('--api-key-file',args);self.assertNotIn('--hf-repo',args)
        with patch.dict(os.environ,{'LLAMA_ARG_MODEL_URL':'https://example.test/a','HTTP_PROXY':'bad','LLAMA_API_KEY':'bad','GGML_BACKEND_PATH':'bad'}):e=G.environment(self.engine)
        self.assertNotIn('LLAMA_ARG_MODEL_URL',e);self.assertNotIn('HTTP_PROXY',e);self.assertNotIn('GGML_BACKEND_PATH',e);self.assertNotIn('LLAMA_API_KEY',e);self.assertEqual(e['CUDA_VISIBLE_DEVICES'],'-1')
    def test_discovery_no_launch(self):
        with patch.object(G,'HERE',self.root),patch.object(G,'Owned') as owned:self.b.scan();self.assertEqual(len(self.b.catalog),2);owned.assert_not_called()
    def test_missing_runtime_no_launch(self):
        self.b.add(str(self.a))
        with patch.object(G,'Owned') as owned,self.assertRaises(ValueError):self.b.start(next(iter(self.b.catalog)))
        owned.assert_not_called()
    def test_changed_dll_no_launch(self):
        ids=self.import_both();self.dll.write_bytes(self.dll.read_bytes()+b'x')
        with patch.object(G,'Owned') as owned,self.assertRaisesRegex(ValueError,'Runtime modificat'):self.b.start(ids[0])
        owned.assert_not_called()
    def test_lifecycle_switch_stop_and_conversation(self):
        ids=self.import_both()
        with patch.object(G,'Owned',Process),patch.object(G,'http_json',side_effect=self.response) as http:
            self.b.start(ids[0]);first=self.b.proc;self.assertEqual(self.b.status,'READY');self.assertEqual(self.b.public()['managed'],'a.gguf');self.assertEqual(self.b.complete('test',self.root),'fixture reply');self.assertEqual(self.b.complete('test 2',self.root),'fixture reply');self.assertEqual(len(self.b.history),4)
            self.b.start(ids[1]);self.assertEqual(first.stops,1);second=self.b.proc;self.assertEqual(self.b.managed['name'],'z.gguf');self.assertEqual(self.b.history,[]);self.b.stop();self.assertEqual(second.stops,1);self.assertIsNone(self.b.active);self.assertFalse(list(self.root.rglob('session.key')))
            self.assertEqual(len([c for c in http.call_args_list if c.args[1]=='/v1/chat/completions']),2)
    def test_low_ram_no_launch(self):
        ids=self.import_both()
        with patch.object(G,'Owned') as owned,patch.object(P,'observed',return_value={'ram':1,'commit':1,'storage':0}),self.assertRaises(ValueError):self.b.start(ids[0])
        owned.assert_not_called();self.assertEqual(self.b.status,'HOLD')
    def test_cancel_hash_no_launch(self):
        ids=self.import_both()
        def cancel(path):self.b.cancel();self.b.cancelled()
        with patch.object(self.b,'hash_model',side_effect=cancel),patch.object(G,'Owned') as owned,self.assertRaisesRegex(ValueError,'anulată'):self.b.start(ids[0])
        owned.assert_not_called();self.assertEqual(self.b.status,'HOLD')
    def test_failed_start_no_retry(self):
        ids=self.import_both()
        with patch.object(G,'Owned',side_effect=OSError('job failed')) as owned,self.assertRaises(OSError):self.b.start(ids[0])
        owned.assert_called_once();self.assertEqual(self.b.status,'HOLD');self.assertFalse(list(self.root.rglob('session.key')))
    def test_timeout_chat_owns_only_child_and_recovers(self):
        ids=self.import_both()
        with patch.object(G,'Owned',Process),patch.object(G,'http_json',side_effect=self.response):self.b.start(ids[0]);proc=self.b.proc
        with patch.object(G,'http_json',side_effect=TimeoutError('timeout')):self.app.chat('test','model');wait(self.app)
        self.assertFalse(self.app.busy);self.assertEqual(proc.stops,1);self.assertIsNone(self.b.active);self.assertEqual(self.b.status,'HOLD');self.app.chat('Salut','native');self.assertIn('Sunt BCE',self.app.messages[-1]['text'])
    def test_http_consent_origin_and_chat(self):
        srv=ThreadingHTTPServer(('127.0.0.1',0),BaseHTTPRequestHandler);origin='http://127.0.0.1:'+str(srv.server_port);srv.RequestHandlerClass=S.handler(self.app,'token',origin);t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
        def req(path,body=None,other=None):
            c=http.client.HTTPConnection('127.0.0.1',srv.server_port,timeout=3)
            try:
                c.request('GET' if body is None else 'POST',path,body=json.dumps(body) if body is not None else None,headers={'X-BCE-Token':'token','Origin':other or origin,'Content-Type':'application/json'});r=c.getresponse();return r.status,r.read()
            finally:c.close()
        try:
            self.assertIn(b'Adaug',req('/')[1]);self.assertEqual(req('/gguf/runtime',{'consent':False,'path':str(self.engine)})[0],400);self.assertEqual(req('/gguf/add',{'path':str(self.a)},'https://elsewhere.test')[0],403);self.assertEqual(req('/gguf/add',{'path':str(self.a)})[0],200);wait(self.app);self.assertEqual(len(json.loads(req('/state')[1])['brain']['catalog']),1);self.assertEqual(req('/gguf/start',{'id':'bad','consent':False})[0],400);self.assertEqual(req('/chat',{'text':'Salut, cum te numesti','route':'native'})[0],200);self.assertIn('Sunt BCE',self.app.messages[-1]['text'])
        finally:srv.shutdown();srv.server_close();t.join(3)
    def test_catalog_roundtrip_no_execution(self):
        ids=self.import_both();p=self.root/'config'/'catalog.json';self.b.save(p);other=G.ManagedBrain(self.root/'cog',self.root,self.h)
        with patch.object(G,'Owned') as owned:other.restore(p);owned.assert_not_called()
        self.assertEqual(list(other.catalog),ids);self.assertEqual(other.pins,self.b.pins);self.assertIsNone(other.active)
    def test_authenticated_loopback_transport_fixture(self):
        seen=[]
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*a):pass
            def do_GET(self):
                seen.append((self.path,self.headers.get('Authorization')));raw=b'{"status":"ok"}'
                self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
        srv=ThreadingHTTPServer(('127.0.0.1',0),Handler);t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
        try:
            with patch.dict(sys.modules,{'cog003_converter':types.SimpleNamespace(bounded_json=lambda raw,cap:json.loads(raw))}):self.assertEqual(G.http_json(srv.server_port,'/health','fixture-key'),{'status':'ok'})
            self.assertEqual(seen,[('/health','Bearer fixture-key')])
            with self.assertRaises(ValueError):G.http_json(srv.server_port,'/other','fixture-key')
        finally:srv.shutdown();srv.server_close();t.join(3)
    def test_owned_windows_guard(self):
        if os.name!='nt':
            with self.assertRaises(ValueError):G.Owned([],{},1,self.root/'winjob.py')

if __name__=='__main__':unittest.main(verbosity=2)
