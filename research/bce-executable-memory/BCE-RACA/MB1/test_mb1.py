"""Focused portable tests of the changed boundary, not a Windows or LLM benchmark."""
import http.client
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
import zipfile

import mb1_bootstrap as B
import mb1_dashboard as D


class Stage(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.src=self.root/'repo'/B.PREFIX;self.src.mkdir(parents=True)
        self.pin=B.blob(b'alpha\n');self.name='BCE-RACA/core.py'
        self.manifest=json.dumps({'base':'fixture','files':{self.name:self.pin}}).encode()
        p=self.src/B.MANIFEST_PATH;p.parent.mkdir(parents=True);p.write_bytes(self.manifest)
        (self.src/self.name).write_bytes(b'alpha\r\n')
        self.dest=self.root/'stage';self.dest.mkdir()
    def tearDown(self):self.tmp.cleanup()
    def go(self, path):
        s=B.Source(path)
        try:return B.stage(s,self.dest,B.blob(self.manifest),'fixture')
        finally:s.close()
    def makezip(self,duplicate=False,link=False):
        p=self.root/'source.zip';prefix='BCE-Studio-test/'+B.PREFIX
        with zipfile.ZipFile(p,'w') as z:
            z.writestr(prefix+B.MANIFEST_PATH,self.manifest)
            if link:
                i=zipfile.ZipInfo(prefix+self.name);i.create_system=3;i.external_attr=0o120777<<16
                z.writestr(i,b'alpha\n')
            else:z.writestr(prefix+self.name,b'alpha\r\n')
            if duplicate:z.writestr(prefix+self.name.upper(),b'alpha\n')
        return p
    def test_exact_tree_crlf(self):
        self.assertEqual(self.go(self.src)['files'],1);self.assertEqual((self.dest/self.name).read_bytes(),b'alpha\n')
    def test_archive(self):
        self.assertEqual(self.go(self.makezip())['files'],1);self.assertEqual((self.dest/self.name).read_bytes(),b'alpha\n')
    def test_wrong_bytes(self):
        (self.src/self.name).write_bytes(b'changed\n')
        with self.assertRaisesRegex(ValueError,'identity mismatch'):self.go(self.src)
    def test_wrong_manifest(self):
        (self.src/B.MANIFEST_PATH).write_bytes(self.manifest+b' ')
        with self.assertRaisesRegex(ValueError,'identity mismatch'):self.go(self.src)
    def test_duplicate_archive(self):
        with self.assertRaisesRegex(ValueError,'Duplicate ZIP path'):self.go(self.makezip(duplicate=True))
    def test_link_member(self):
        with self.assertRaisesRegex(ValueError,'unsafe source'):self.go(self.makezip(link=True))
    def test_reserved_paths(self):
        for p in ('../escape','C:/x','foo/CON.txt','foo/file:stream','foo/trailing.','/root','foo\\bar','foo//bar'):
            with self.subTest(p=p):self.assertFalse(B.valid_name(p))
    def test_source_link(self):
        p=self.src/self.name;p.unlink();outside=self.root/'outside';outside.write_bytes(b'alpha\n');p.symlink_to(outside)
        with self.assertRaisesRegex(ValueError,'Linked source path'):self.go(self.src)
    def test_nonempty_dest(self):
        (self.dest/'prior').write_text('prior')
        with self.assertRaisesRegex(ValueError,'Empty staging'):self.go(self.src)


FAKE='''import json,sys
from pathlib import Path

def main():
    work=Path(sys.argv[sys.argv.index('--work')+1]);mode=input('BCE: 1 deterministic fixture | 2 combined local model pilot | 3 existing isolated lab query: ')
    if mode=='2':
        if input('Existing CPU-only loopback llama-server, profile admitted by owner? Type CPU: ')!='CPU':return 2
        print(json.dumps({'goals':[['test','fixture','?v']],'approval_sha256':'a'*64}),flush=True)
        if input('Confirm the exact mapping by entering its SHA-256, or leave empty to stop: ')!='a'*64:return 2
    (work/'product-result.json').write_text(json.dumps({'status':'PASS_DETERMINISTIC_FIXTURE','native':'FIXTURE_ONLY','model_calls':0,'answers':[]}))
    return 0
'''


def wait(predicate, seconds=5):
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        if predicate():return
        time.sleep(.02)
    raise AssertionError('condition timeout')


class UI(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.cog=self.root/'fake';self.cog.mkdir()
        (self.cog/'cog005_product.py').write_text(FAKE)
        self.hw={'can_run':True};self.job=D.Job(self.cog,self.root/'unused.exe',self.root,self.hw)
        self.token='test-secret';self.server=D.ThreadingHTTPServer(('127.0.0.1',0),D.BaseHTTPRequestHandler)
        self.origin=f'http://127.0.0.1:{self.server.server_port}';self.server.RequestHandlerClass=D.handler(self.job,self.hw,self.token,self.origin)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
    def tearDown(self):
        if self.job.proc is not None:
            self.job.proc.stdin.close();self.job.proc.wait(timeout=5)
            wait(lambda:self.job.proc is None)
        self.server.shutdown();self.server.server_close();self.thread.join(5);self.tmp.cleanup()
    def call(self,path,body=None,token='test-secret',origin=None,host=None):
        h={'X-BCE-Token':token}
        if origin is not None:h['Origin']=origin
        if host is not None:h['Host']=host
        if body is not None:h['Content-Type']='application/json'
        c=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=5)
        try:
            c.request('GET' if body is None else 'POST',path,None if body is None else json.dumps(body),h)
            r=c.getresponse();data=r.read();return r.status,data
        finally:c.close()
    def test_idle_without_execution_and_token(self):
        self.assertEqual(self.job.state()['status'],'IDLE')
        self.assertEqual(self.call('/state',token='wrong')[0],403)
        self.assertEqual(self.call('/state',host='other.example')[0],403)
        self.assertEqual(self.call('/state')[0],200)
        self.assertIsNone(self.job.proc)
    def test_cross_origin_denied(self):
        self.assertEqual(self.call('/start',{'mode':'2'},origin='https://other.example')[0],403)
        self.assertIsNone(self.job.proc)
    def test_unknown_action_denied(self):
        self.assertEqual(self.call('/exec',{'command':'arbitrary'},origin=self.origin)[0],400)
        self.assertIsNone(self.job.proc)
    def test_preflight_holds(self):
        self.hw['can_run']=False
        self.assertEqual(self.call('/start',{'mode':'1'},origin=self.origin)[0],400)
        self.assertIsNone(self.job.proc)
    def test_deterministic_child_fixture(self):
        self.assertEqual(self.call('/start',{'mode':'1'},origin=self.origin)[0],200)
        wait(lambda:self.job.proc is None)
        self.assertEqual(self.job.state()['status'],'COMPLETE');self.assertEqual(self.job.result['native'],'FIXTURE_ONLY')
    def test_approval_and_single_combined_attempt_fixture(self):
        self.assertEqual(self.call('/start',{'mode':'2'},origin=self.origin)[0],200)
        wait(lambda:self.job.prompt is not None)
        self.assertFalse(self.job.prompt['approval']);i=self.job.prompt['id']
        self.assertEqual(self.call('/start',{'mode':'1'},origin=self.origin)[0],400)
        self.assertEqual(self.call('/reply',{'id':i,'value':'CPU'},origin=self.origin)[0],200)
        wait(lambda:self.job.prompt is not None and self.job.prompt['approval'])
        j=self.job.prompt['id'];self.assertEqual(self.job.mapping['approval_sha256'],'a'*64)
        self.assertEqual(self.call('/reply',{'id':i,'value':'a'*64},origin=self.origin)[0],400)
        self.assertEqual(self.call('/reply',{'id':j,'value':'b'*64},origin=self.origin)[0],400)
        self.assertTrue(self.job.state()['busy'])
        self.assertEqual(self.call('/reply',{'id':j,'value':'a'*64},origin=self.origin)[0],200)
        wait(lambda:self.job.proc is None);self.assertEqual(self.job.state()['status'],'COMPLETE')
        self.assertEqual(self.call('/start',{'mode':'2'},origin=self.origin)[0],400)
    def test_declined_approval_fixture(self):
        self.job.start('2');wait(lambda:self.job.prompt is not None);self.job.respond(self.job.prompt['id'],'CPU')
        wait(lambda:self.job.prompt is not None and self.job.prompt['approval']);self.job.respond(self.job.prompt['id'],'')
        wait(lambda:self.job.proc is None);self.assertEqual(self.job.state()['status'],'HOLD');self.assertIsNone(self.job.result)


if __name__=='__main__':unittest.main(verbosity=2)
