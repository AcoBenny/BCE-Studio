"""Actual extracted Windows portable process + model-free protocol/ACL contracts."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import queue
import socket
import subprocess
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import uuid
import zipfile

import portable_manifest as pm
from portable_acl import WindowsACL
import build_portable_harness as build
import portable_service as service

class Manifest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=Path.cwd());self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).absolute()
        (self.root/'data.txt').write_bytes(b'exact')
    def make(self):
        return pm.write(self.root,'1'*40,'3.12.16','2'*64)
    def test_roundtrip(self):
        m=self.make();self.assertEqual(m,pm.verify(self.root));self.assertFalse(m['model_included'])
    def test_mutation(self):
        self.make();(self.root/'data.txt').write_bytes(b'other')
        with self.assertRaisesRegex(ValueError,'HOLD_PACKAGE_INTEGRITY'):pm.verify(self.root)
    def test_missing_extra(self):
        self.make();(self.root/'data.txt').unlink()
        with self.assertRaises(ValueError):pm.verify(self.root)
        (self.root/'data.txt').write_bytes(b'exact');(self.root/'extra.txt').touch()
        with self.assertRaises(ValueError):pm.verify(self.root)
    def test_model_and_credentials_not_allowed(self):
        for name in ('x.gguf','x.safetensors','session.json','owner.json','x.bqe'):
            p=self.root/name;p.touch()
            try:
                with self.assertRaisesRegex(ValueError,'HOLD_PACKAGE_MEMBER'):pm.inventory(self.root)
            finally:p.unlink()
    def test_bad_paths(self):
        for name in ('../payload','C:/payload','/payload','a\\b','a//b','a./b','a/../b'):
            with self.assertRaises(ValueError):pm.relative(name)
        with patch.object(pm.os,'walk',side_effect=lambda *a,**kw:kw['onerror'](PermissionError('unreadable'))):
            with self.assertRaises(PermissionError):pm.inventory(self.root)
    def test_duplicate_manifest(self):
        self.make();p=self.root/'manifest.json'
        p.write_text(p.read_text().replace('"schema":','"schema":"duplicate","schema":',1),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'HOLD_PACKAGE_DUPLICATE'):pm.verify(self.root)

@unittest.skipUnless(os.name=='nt','Windows native only')
class ACL(unittest.TestCase):
    def test_owner_only_create_read_remove(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as d:
            acl=WindowsACL();root=acl.new_root(Path(d).absolute());p=root/'session.json'
            ident=acl.write(p,{'value':'test-only'})
            self.assertEqual(acl.read(p),{'value':'test-only'})
            with self.assertRaises(ValueError):acl.write(p,{'value':'replace not allowed'})
            self.assertEqual(acl.read(p),{'value':'test-only'})
            acl.remove(p,ident);root.rmdir()
    def test_unprotected_inherited_file_rejected(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as d:
            acl=WindowsACL();root=acl.new_root(Path(d).absolute());p=root/'session.json'
            p.write_text('{}')
            with self.assertRaises(ValueError):acl.read(p)
            p.unlink();root.rmdir()
    def test_changed_credential_not_deleted(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as d:
            acl=WindowsACL();root=acl.new_root(Path(d).absolute());p=root/'owner.json'
            ident=acl.write(p,{'test':1})
            p.write_text('{"different":12345}')
            with self.assertRaisesRegex(ValueError,'HOLD_CREDENTIAL_CHANGED'):acl.remove(p,ident)
            self.assertTrue(p.is_file());p.unlink();root.rmdir()

@unittest.skipUnless(os.name=='nt','Windows hosted package only')
class Package(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=Path(os.environ['G169R_OUT']).absolute();cls.root=cls.out/'extracted'
        cls.evidence=json.loads((cls.out/'build-evidence.json').read_text())
        cls.state=cls.out/'hosted-state';cls.state.mkdir()
        cls.acl=WindowsACL()
    def cmd(self,script,*args):
        path=self.root/script
        c=os.environ['COMSPEC']
        # Known hosted paths, no untrusted shell text. Exercise the actual .cmd,
        # including a package path that contains spaces.
        tail=subprocess.list2cmdline([str(x) for x in args])
        return '"'+c+'" /d /s /c ""'+str(path)+'" '+tail+'"'
    def invoke(self,script,*args,timeout=60):
        return subprocess.run(self.cmd(script,*args),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                              text=True,encoding='utf-8',errors='replace',timeout=timeout,check=False)
    def launch(self,*args):
        proc=subprocess.Popen(self.cmd('Start_BCE_Genesis_Harness.cmd','--headless','--state-parent',self.state,*args),
                               stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
        q=queue.Queue();lines=[]
        thread=threading.Thread(target=self.read_lines,args=(proc,q,lines),daemon=True);thread.start()
        self.addCleanup(self.ensure_stopped,proc)
        until=time.monotonic()+45
        while time.monotonic()<until:
            try:line=q.get(timeout=.5)
            except queue.Empty:
                if proc.poll() is not None:break
                continue
            if line.startswith('BCE_HARNESS_READY '):
                row=json.loads(line.split(' ',1)[1]);self.addCleanup(self.finish_if_live,proc,Path(row['owner_file']))
                return proc,row,lines,thread
        self.fail('package not ready: '+repr(lines[-12:]))
    @staticmethod
    def read_lines(proc,q,lines):
        for line in proc.stdout:
            lines.append(line.rstrip());q.put(line.strip())
    def ensure_stopped(self,proc):
        if proc.poll() is None:
            # Never kill an unknown process or report clean release. A failed
            # model-free hosted test may stop its directly owned launcher only.
            proc.terminate();proc.wait(timeout=10)
        if proc.stdout:proc.stdout.close()
    def finish_if_live(self,proc,owner):
        if proc.poll() is None and owner.is_file():
            r=self.invoke('Stop_BCE_Genesis_Harness.cmd',owner)
            if r.returncode==0:proc.wait(timeout=30)
    def read_ready(self,row):
        api=Path(row['session_file']);owner=Path(row['owner_file'])
        self.assertNotEqual(api,owner);self.acl.verify(api.parent,True)
        a=self.acl.read(api);o=self.acl.read(owner)
        self.assertEqual(a['base_url'],row['base_url']);self.assertEqual(o['base_url'],row['base_url'])
        self.assertNotEqual(a['api_key'],o['control_key'])
        return api,owner,int(row['base_url'].rsplit(':',1)[1].split('/')[0]),a,o
    def request(self,port,method,path,token=None,body=None,extra=None):
        headers={} if token is None else {'Authorization':'Bearer '+token}
        if extra:headers.update(extra)
        if body is not None:headers['Content-Type']='application/json';body=json.dumps(body)
        c=http.client.HTTPConnection('127.0.0.1',port,timeout=40)
        try:
            c.request(method,path,body,headers);r=c.getresponse();data=r.read(65537)
            self.assertLessEqual(len(data),65536)
            return r.status,data
        finally:c.close()
    def code(self,r):return json.loads(r[1])['error']['code']
    def finish(self,proc,row,lines,thread,api,owner,a,o):
        r=self.invoke('Stop_BCE_Genesis_Harness.cmd',owner)
        self.assertEqual(r.returncode,0,r.stdout);self.assertIn('STOP_REQUESTED',r.stdout)
        self.assertEqual(proc.wait(timeout=30),0);thread.join(3)
        ends=[json.loads(x.split(' ',1)[1]) for x in lines if x.startswith('BCE_HARNESS_EXIT ')]
        self.assertEqual(ends,[dict(release='NOT_STARTED',cleanup='PASS',status='PASS')])
        self.assertFalse(api.exists());self.assertFalse(owner.exists());self.assertFalse(api.parent.exists())
        self.assertNotIn(a['api_key'],'\n'.join(lines)+r.stdout);self.assertNotIn(o['control_key'],'\n'.join(lines)+r.stdout)
        print('G169R_OWNED_EXIT=PASS release=NOT_STARTED credentials_removed=true',flush=True)
    def test_zip_bytes_and_manifest(self):
        m=pm.verify(self.root);self.assertEqual(pm.sha(self.out/build.NAME),self.evidence['sha256'])
        self.assertEqual(pm.sha(self.root/'manifest.json'),self.evidence['manifest_sha256'])
        self.assertEqual(len(m['files']),self.evidence['files'])
        self.assertTrue((self.root/'runtime'/'python.exe').is_file())
        self.assertTrue((self.root/'runtime'/'LICENSE.txt').is_file())
        self.assertEqual(pm.sha(self.root/'engine'/service.e.backend.CPU_ASSET),service.e.backend.ARCHIVE)
        self.assertFalse(m['model_included'])
    def test_actual_one_click_no_model_owner_lifecycle(self):
        proc,row,lines,thread=self.launch()
        api,owner,port,a,o=self.read_ready(row)
        key=a['api_key'];control=o['control_key'];sid=a['session_id']
        self.assertEqual(self.request(port,'GET','/v1/models')[0],401)
        self.assertEqual(self.request(port,'GET','/v1/models',control)[0],401)
        self.assertEqual(self.request(port,'GET','/v1/models',key,extra={'Origin':'https://example.invalid'})[0],403)
        self.assertEqual(json.loads(self.request(port,'GET','/v1/models',key)[1])['data'],[])
        cap=json.loads(self.request(port,'GET','/v1/bce/capabilities',key)[1])
        self.assertFalse(cap['persistent']);self.assertEqual(cap['device'],'CPU');self.assertEqual(cap['threads_default'],1)
        self.assertEqual(cap['actual_named_harness'],'NOT_RUN')
        request={'model':'Rapid','messages':[{'role':'user','content':'hello'}],'context_tokens':256,'max_tokens':16}
        self.assertEqual(self.code(self.request(port,'POST','/v1/chat/completions',key,request)),'HOLD_SELECTED_ROLE_UNAVAILABLE')
        self.assertEqual(self.code(self.request(port,'POST','/v1/chat/completions',key,dict(request,bce_device='GPU'))),'HOLD_GPU_BACKEND_UNBOUND')
        self.assertEqual(self.code(self.request(port,'POST','/v1/chat/completions',key,dict(request,context_tokens=0))),'HOLD_EXPLICIT_PROMPT_BUDGET_REQUIRED')
        self.assertEqual(self.request(port,'POST','/v1/bce/shutdown',key,{'session_id':sid})[0],401)
        self.assertEqual(self.request(port,'POST','/v1/bce/shutdown',control,{'session_id':'0'*32})[0],400)
        probe=self.invoke('Probe_BCE_Genesis_Harness.cmd',api)
        self.assertEqual(probe.returncode,0,probe.stdout);self.assertIn('BCE_HARNESS_PROBE ',probe.stdout)
        self.assertNotIn(key,probe.stdout);self.assertNotIn(control,probe.stdout)
        self.finish(proc,row,lines,thread,api,owner,a,o)
        print('G169R_PACKAGED_HTTP_NO_MODEL=PASS dispatches=0',flush=True)
    def test_actual_registered_invalid_model_refusal(self):
        p=self.state/'invalid.gguf';p.write_bytes(b'authored invalid model bytes')
        self.addCleanup(p.unlink)
        proc,row,lines,thread=self.launch('--rapid',p)
        api,owner,port,a,o=self.read_ready(row);key=a['api_key']
        models=json.loads(self.request(port,'GET','/v1/models',key)[1])
        self.assertEqual([x['id'] for x in models['data']],['Rapid'])
        req={'model':'Rapid','messages':[{'role':'user','content':'fixture request'}],'context_tokens':256,'max_tokens':16}
        rid=uuid.uuid4().hex;headers={'X-BCE-Request-ID':rid}
        self.assertEqual(self.code(self.request(port,'POST','/v1/chat/completions',key,req,headers)),'HOLD_RESOURCE_PLAN')
        plan=json.loads(self.request(port,'GET','/v1/bce/plan',key,extra=headers)[1])
        self.assertEqual(plan['release'],'NOT_STARTED');self.assertEqual(plan['real_dispatches'],0);self.assertFalse(plan['authority'])
        self.assertEqual(self.code(self.request(port,'POST','/v1/chat/completions',key,dict(req,model='auto',bce_workload_class='complex'))),'HOLD_SELECTED_ROLE_UNAVAILABLE')
        r=self.request(port,'POST','/v1/chat/completions',key,dict(req,stream=True))
        self.assertEqual(r[0],200);self.assertIn(b'HOLD_RESOURCE_PLAN',r[1]);self.assertNotIn(b'[DONE]',r[1])
        self.assertEqual(p.read_bytes(),b'authored invalid model bytes')
        self.finish(proc,row,lines,thread,api,owner,a,o)
        print('G169R_PACKAGED_INVALID_GGUF=PASS dispatches=0',flush=True)
    def test_actual_packaged_native_model_free(self):
        r=self.invoke('Start_BCE_Genesis_Harness.cmd','--native-check','--headless','--state-parent',self.state,timeout=240)
        self.assertEqual(r.returncode,0,r.stdout)
        lines=[x for x in r.stdout.splitlines() if x.startswith('BCE_PACKAGED_NATIVE ')]
        self.assertEqual(len(lines),1,r.stdout)
        v=json.loads(lines[0].split(' ',1)[1])
        self.assertEqual(v['status'],'PASS_SCOPED_MODEL_FREE_CPU_CAPABILITY')
        self.assertEqual(v['model_loads'],0);self.assertEqual(v['real_dispatches'],0);self.assertFalse(v['authority'])
        self.assertTrue(v['worker_released']);self.assertGreaterEqual(v['profiles'],5)
        self.assertIn('"cleanup": "PASS"',r.stdout)
        print(lines[0],flush=True)
    def test_port_collision_no_credentials(self):
        before=set(self.state.iterdir())
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0));sock.listen()
            r=self.invoke('Start_BCE_Genesis_Harness.cmd','--headless','--state-parent',self.state,'--port',sock.getsockname()[1])
        self.assertNotEqual(r.returncode,0);self.assertNotIn('BCE_HARNESS_READY',r.stdout)
        self.assertEqual(set(self.state.iterdir()),before)
    def test_tampered_package_never_launches(self):
        p=self.root/'README.md';data=p.read_bytes();before=set(self.state.iterdir())
        p.write_bytes(data+b'changed')
        try:
            r=self.invoke('Start_BCE_Genesis_Harness.cmd','--headless','--state-parent',self.state)
            self.assertNotEqual(r.returncode,0);self.assertIn('HOLD_PACKAGE_INTEGRITY',r.stdout)
            self.assertNotIn('BCE_HARNESS_READY',r.stdout);self.assertEqual(set(self.state.iterdir()),before)
        finally:p.write_bytes(data)
        pm.verify(self.root)

if __name__=='__main__':unittest.main()
