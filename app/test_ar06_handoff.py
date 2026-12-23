"""AR06 affected boundary: actual GGUF publication -> supervised local Brain interaction."""
import contextlib
import hashlib
import http.client
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

import start_center as center
import launch

ROOT=launch.REPO
sys.path.insert(0,str(ROOT/'research/bce-executable-memory/BCE-FCR015'))
import studio_product as sp

class AR06(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name);self.workspace=self.root/'owner';self.workspace.mkdir()
        self.source=self.root/'fixture.gguf';self.target=self.root/'model.bcebrain'
        self.source_sha=sp.fixture_source(ROOT/'research/mb2-neural/c15/tiny-mixed.bcebrain',self.source)
        self.assertEqual(self.source_sha,sp.rights.FIXTURE_SOURCE)
        self.config=dict(mode='GGUF — prepare Brain',workspace=str(self.workspace),input=str(self.source),
                         digest=self.source_sha,profile='alpha',budget='1',target=str(self.target),create=True)

    @contextlib.contextmanager
    def serving(self,config):
        session=center.Session(center.command_for(config))
        try:
            event,url=session.events.get(timeout=25)
            self.assertEqual(event,'ready',url)
            yield session,int(re.search(r':(\d+)/',url)[1])
        finally:
            session.stop();session.proc.wait(timeout=25);code=session.finish()
            self.assertEqual(code,0)

    def request(self,port,path,token=None,data=None,status=200):
        with contextlib.closing(http.client.HTTPConnection('127.0.0.1',port,timeout=20)) as conn:
            headers={} if token is None else {'X-BCE-Session':token}
            if data is not None:headers.update({'Content-Type':'application/json','Origin':f'http://127.0.0.1:{port}'})
            conn.request('GET' if data is None else 'POST',path,None if data is None else json.dumps(data),headers)
            response=conn.getresponse();raw=response.read()
        self.assertEqual(response.status,status,raw[:500]);return raw if path=='/' else json.loads(raw)

    def token(self,port):
        return re.search(rb'name="bce-session" content="([A-Za-z0-9_-]{43})"',self.request(port,'/'))[1].decode()

    def test_actual_handoff_source_free_and_hybrid(self):
        with self.serving(self.config) as (session,port):
            token=self.token(port)
            with self.assertRaises(ValueError):session.prepare_brain('c17')
            i=self.request(port,'/converter/inspect',token,{})
            g=self.request(port,'/converter/confirm-rights',token,dict(inspection=i['inspection'],evidence=i['rights_evidence_digest'],attestation=sp.rights.ATTESTATION))
            output=self.request(port,'/converter/convert',token,dict(inspection=g['inspection'],grant=g['rights_grant_id'],confirm=True))
            self.assertEqual(output['brain_sha256'],sp.FIXTURE_SHA)
            self.assertEqual(hashlib.sha256(self.source.read_bytes()).hexdigest(),self.source_sha)
            self.assertEqual(hashlib.sha256(self.target.read_bytes()).hexdigest(),output['brain_sha256'])
            self.request(port,'/converter-state',status=403)
            state=self.request(port,'/converter-state',token)
            self.assertNotIn(str(self.target),json.dumps(state))
            self.assertEqual(state['handoff']['brain_sha256'],output['brain_sha256'])
            c17=session.prepare_brain('c17');hybrid=session.prepare_brain('hybrid')
            self.assertFalse(c17['create']);self.assertFalse(hybrid['create'])
            self.assertEqual(c17['input'],str(self.target));self.assertEqual(c17['digest'],sp.FIXTURE_SHA)
            with self.assertRaises(ValueError):session.prepare_brain('symbolic')
            bad=dict(state,handoff=dict(state['handoff'],source_sha256='0'*64))
            with self.assertRaises(ValueError):center.handoff_values(session.args,bad,'c17')
            bad=dict(state,handoff=dict(state['handoff'],profile_digest='0'*64))
            with self.assertRaises(ValueError):center.handoff_values(session.args,bad,'c17')
            # A refused fresh operation invalidates the last handoff, but must
            # never alter the successfully published destination.
            self.request(port,'/converter/convert',token,{},status=400)
            with self.assertRaises(ValueError):session.prepare_brain('c17')
            self.assertEqual(hashlib.sha256(self.target.read_bytes()).hexdigest(),output['brain_sha256'])
        self.source.unlink()  # only disposable synthetic input; actual source-free generation
        self.assertFalse(self.source.exists())
        c17['create']=True
        prompt=dict(prompt='ab',limit=3,persist=False)
        with self.serving(c17) as (_,port):
            token=self.token(port)
            state=self.request(port,'/converter-state',token)
            self.assertEqual(state['second_brain']['source_sha256'],self.source_sha)
            result=self.request(port,'/converter/run',token,prompt)
            self.assertEqual(result['route'],'NEURAL_C17');self.assertEqual(result['result']['selected_ids'],[9,3,5]);self.assertIsNone(result['truth'])
            # External config tamper cannot implicitly change the loaded budget.
            config=self.workspace/'arena-c17-v1'/'alpha'/'config.json'
            original=config.read_bytes();changed=json.loads(original);changed['budget_mib']=2
            config.write_text(json.dumps(changed))
            try:
                self.request(port,'/converter-state',token,status=400)
                self.request(port,'/converter/run',token,prompt,status=400)
                self.assertEqual(json.loads(config.read_bytes())['budget_mib'],2)
            finally:config.write_bytes(original)
        hybrid['create']=True
        with self.serving(hybrid) as (_,port):
            token=self.token(port)
            unactivated=self.request(port,'/converter/run',token,prompt)
            self.assertEqual(unactivated['route'],'UNKNOWN')
            self.request(port,'/converter/activate',token,{'confirm':True})
            result=self.request(port,'/converter/run',token,prompt)
            self.assertEqual(result['result']['selected_ids'],[9,3,5]);self.assertFalse(result['persisted']);self.assertIsNone(result['truth'])
            # exact reuse is opt-in only, selected revision must be current
            for _ in range(2):self.request(port,'/converter/run',token,dict(prompt,persist=True))
            reused=self.request(port,'/converter/run',token,dict(prompt,persist=True))
            self.assertEqual(reused['route'],'EXACT_NEURAL_REUSE');self.assertIsNone(reused['truth'])
            self.request(port,'/converter/invalidate',token,dict(revision=reused['revision'],confirm=True))
            self.assertEqual(self.request(port,'/converter/run',token,dict(prompt,persist=True))['route'],'UNKNOWN')
        # Changed Brain must be refused at next live admission, not silently run.
        with self.target.open('r+b') as stream:
            stream.seek(64);byte=stream.read(1);stream.seek(64);stream.write(bytes([byte[0]^1]))
        c17['create']=False
        session=center.Session(center.command_for(c17))
        try:
            session.proc.wait(timeout=25);self.assertNotEqual(session.proc.returncode,0)
        finally:
            session.stop();session.finish()

if __name__=='__main__':unittest.main(verbosity=2)
