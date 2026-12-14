import http.client
import json
from pathlib import Path
import tempfile
import threading
import types
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
import report_tools as R
import gguf_shell as S
import test_gguf as fixture

class Reports(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name)
        self.root = self.home/'BCE-Cognitive-Reports'/'MB1-current'
        self.root.mkdir(parents=True)
        self.gguf = self.root/'gguf-current'; self.gguf.mkdir()
        self.lab = self.root/'run-test'; self.lab.mkdir()
        self.native = self.root/'ux-native-demo'; self.native.mkdir()
        self.app = types.SimpleNamespace(work=self.root, brain=types.SimpleNamespace(last_report=str(self.gguf)), lab=types.SimpleNamespace(state=lambda:{'report':str(self.lab)}), last_native_report=str(self.native))
        (self.gguf/'admission.json').write_text('{"status":"HOLD"}\n')
        (self.gguf/'llama-local.log').write_text('fixture loader error')
        (self.lab/'product-result.json').write_text('{"status":"HOLD_ADAPTER"}')
        (self.native/'seed-result.json').write_text('{"status":"DEMO_READY"}')
    def tearDown(self): self.temp.cleanup()
    def a(self,scope,kind): return R.action(self.app,{'scope':scope,'action':kind})
    def test_exact_json_and_path(self):
        self.assertEqual(self.a('gguf','json')['text'],'{"status":"HOLD"}\n')
        self.assertEqual(self.a('gguf','path')['text'],str(self.gguf))
        self.assertEqual(self.a('lab','json')['text'],'{"status":"HOLD_ADAPTER"}')
        self.assertEqual(self.a('native','json')['name'],'seed-result.json')
    def test_log_and_tail(self):
        self.assertEqual(self.a('gguf','log')['text'],'fixture loader error')
        (self.gguf/'llama-local.log').write_bytes(b'1234567890')
        with patch.object(R,'CAP',5): self.assertTrue(self.a('gguf','log')['text'].endswith('67890'))
    def test_refuse_arbitrary_scope_action_and_path(self):
        for body in ({'scope':'gguf','action':'json','path':'secret'}, {'scope':'gguf','action':'session.key'},{'scope':'../','action':'open'}):
            with self.assertRaises(ValueError): R.action(self.app,body)
        self.app.brain.last_report=str(self.home)
        with self.assertRaises(ValueError):self.a('gguf','open')
    def test_refuse_symlink_and_oversize(self):
        f=self.gguf/'admission.json';f.unlink();f.symlink_to(self.lab/'product-result.json')
        with self.assertRaises(ValueError):self.a('gguf','json')
        f.unlink();f.write_text('{} ')
        with patch.object(R,'CAP',2),self.assertRaises(ValueError):self.a('gguf','json')
    def test_previous_no_relaunch(self):
        prior=self.root.parent/'MB1-previous'/'gguf-past';prior.mkdir(parents=True)
        (prior/'admission.json').write_text('{"status":"past"}')
        with patch.object(R.Path,'home',return_value=self.home):
            self.assertEqual(self.a('all','path')['text'],str(self.root.parent))
            self.assertEqual(self.a('previous','path')['text'],str(prior))
            self.assertEqual(self.a('previous','json')['text'],'{"status":"past"}')
    def test_explorer_only_directory(self):
        # Do not mock os.name: pathlib uses it to select Windows paths.
        with patch.object(R.os,'name','nt'),patch.object(R,'folder',return_value=self.gguf),patch.object(R.os,'startfile',create=True) as launch:
            self.assertEqual(self.a('gguf','open'),{'status':'OPENED'});launch.assert_called_once_with(str(self.gguf),'open')
    def test_http_origin_and_token(self):
        t=fixture.Tests();t.setUp()
        t.app.brain.last_report=str(self.gguf);t.app.work=self.root
        srv=ThreadingHTTPServer(('127.0.0.1',0),BaseHTTPRequestHandler);origin='http://127.0.0.1:'+str(srv.server_port)
        srv.RequestHandlerClass=S.handler(t.app,'token',origin);th=threading.Thread(target=srv.serve_forever,daemon=True);th.start()
        def req(token='token',where=origin,body=None,path='/report/action'):
            c=http.client.HTTPConnection('127.0.0.1',srv.server_port,timeout=3)
            try:
                c.request('POST' if body is not None else 'GET',path,body=json.dumps(body) if body is not None else None,headers={'X-BCE-Token':token,'Origin':where,'Content-Type':'application/json'});r=c.getresponse();return r.status,r.read()
            finally:c.close()
        try:
            b={'scope':'gguf','action':'json'}
            self.assertEqual(req(body=b)[0],200)
            self.assertEqual(req(token='bad',body=b)[0],403)
            self.assertEqual(req(where='https://example.test',body=b)[0],403)
            self.assertEqual(req(body={'scope':'gguf','action':'json','path':'other'})[0],400)
            self.assertIn(b'stableReportText',req(path='/reports.js')[1])
        finally:srv.shutdown();srv.server_close();th.join(3);t.tearDown()
if __name__=='__main__':unittest.main()
