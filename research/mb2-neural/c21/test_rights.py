"""Exact synthetic-only rights authority tests; real weights never accessed."""
import hashlib, os, shutil, tempfile, unittest,sys
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]/'bce-executable-memory/BCE-FCR015'),str(HERE.parent/'c15'),str(HERE.parent/'c13')]
from test_decoder import fixture_model
import studio_product as sp,studio_rights as sr,brain_container as bc,llama_decoder as ld,operation_report as op
from studio_view_state import ViewState

class Rights(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.src=self.root/'tiny.gguf';self.dst=self.root/'tiny.bcebrain';fixture_model(self.src,True)
        self.p=sp.Profile(self.root/'profiles','default');self.p.create()
        for obj,n,kw in ((sp,'available_ram',dict(return_value=8*1024**3)),(ld.Decoder,'step',dict(side_effect=AssertionError('no forward'))),(ld.Decoder,'allocate_kv',dict(side_effect=AssertionError('no KV')))):
            q=patch.object(obj,n,**kw);q.start();self.addCleanup(q.stop)
        self.sha=sr.FIXTURE_SOURCE;self.e=sr.CATALOG[self.sha]['evidence_digest']
    def grant(self,p=None):
        return sp.confirm_rights(p or self.p,self.src,self.sha,self.e,sr.ATTESTATION)
    def test_exact_grant_and_publication(self):
        before=self.src.read_bytes();r=sp.inspect(self.p,self.src)
        self.assertEqual(r['rights_status'],'RIGHTS_CONFIRMATION_REQUIRED');self.assertFalse(r['license_verified']);self.assertFalse((self.p.path/'local-rights').exists())
        g=self.grant();self.assertEqual(g['rights_status'],'LOCAL_RIGHTS_CONFIRMED');self.assertFalse(g['license_verified'])
        self.assertEqual(self.grant()['rights_grant_id'],g['rights_grant_id'])
        result=sp.prepare(self.p,self.src,self.dst,expected=self.sha);self.assertEqual(result['sha256'],sp.FIXTURE_SHA)
        self.assertEqual(self.src.read_bytes(),before);self.assertEqual(result['receipt']['rights_status'],'LOCAL_RIGHTS_CONFIRMED')
        self.assertNotIn('attestation',str(op.redact(g)));self.assertNotIn('rights_grant_id',str(op.redact(g)))
    def test_no_direct_service_bypass(self):
        with patch.object(bc,'build',side_effect=AssertionError('writer')):
            for method,args in [(sp.convert,(self.p,self.src,self.dst,self.sha)),(sp.prepare,(self.p,self.src,self.dst)),(sp.recover,(self.p,self.src,self.dst,self.sha))]:
                with self.subTest(method=method.__name__),self.assertRaisesRegex(ValueError,'RIGHTS_REQUIRED'):method(*args)
        self.assertFalse(bc.stage_path(self.dst).exists())
    def test_wrong_evidence_identity_and_attestation(self):
        for sha,e,a in [(self.sha,'0'*64,sr.ATTESTATION),(self.sha,self.e,True),('0'*64,self.e,sr.ATTESTATION)]:
            with self.subTest(sha=sha,e=e,a=a),self.assertRaises(ValueError):sp.confirm_rights(self.p,self.src,sha,e,a)
        with self.assertRaises(ValueError):sp.confirm_rights(self.p,self.src,self.sha,self.e,sr.ATTESTATION,expected_plan='0'*64)
        fixture_model(self.src,False)
        r=sp.inspect(self.p,self.src);self.assertEqual(r['rights_status'],'RIGHTS_UNAVAILABLE')
        with self.assertRaises(ValueError):sp.confirm_rights(self.p,self.src,r['sha256'],self.e,sr.ATTESTATION)
    def test_profile_and_binding_invalidation(self):
        r=self.grant()
        for k in ('plan_id','inventory_id','source_id','sha256','license_declared'):
            with self.subTest(key=k),self.assertRaises(ValueError):sr.authorize(self.p,dict(r,**{k:'0'*64}))
        self.p.configure(budget_mib=8)
        with self.assertRaises(ValueError):sp.convert(self.p,self.src,self.dst,self.sha)
        self.p.configure(budget_mib=4)
        with self.assertRaises(ValueError):sp.convert(self.p,self.src,self.dst,self.sha)
        q=sp.Profile(self.p.root,'other');q.create()
        shutil.copytree(self.p.path/'local-rights',q.path/'local-rights')
        with self.assertRaises(ValueError):sp.convert(q,self.src,self.dst,self.sha)
    def test_tampered_receipt_refused(self):
        g=self.grant()['rights_grant_id'];f=self.p.path/'local-rights'/(g+'.grant')
        raw=f.read_bytes();f.write_bytes(raw.replace(b'LOCAL_CONVERT_ONLY',b'LOCAL_CONVERT_FAKE'))
        self.assertEqual(sp.inspect(self.p,self.src)['rights_status'],'RIGHTS_STORE_INVALID')
        with patch.object(bc,'build',side_effect=AssertionError('writer')),self.assertRaises(ValueError):sp.convert(self.p,self.src,self.dst,self.sha)
    def test_revoke_and_expiry_and_regrant(self):
        g=self.grant()['rights_grant_id']
        sp.revoke_rights(self.p,self.src,self.sha);self.assertEqual(sp.inspect(self.p,self.src)['rights_status'],'RIGHTS_CONFIRMATION_REQUIRED')
        with self.assertRaises(ValueError):sp.convert(self.p,self.src,self.dst,self.sha)
        h=self.grant()['rights_grant_id'];self.assertNotEqual(g,h)
        with self.assertRaises(ValueError):sp.convert(self.p,self.src,self.dst,self.sha,expected_rights=g)
        with patch.object(sr.time,'time',return_value=sr.time.time()+sr.TTL+1):
            with self.assertRaises(ValueError):sp.convert(self.p,self.src,self.dst,self.sha)
    def test_revocation_during_copy_and_resume(self):
        self.grant();done=[False]
        def progress(n,total):
            if n and not done[0]:done[0]=True;sp.revoke_rights(self.p,self.src,self.sha)
            return False
        with patch.object(bc,'CHUNK',1024),self.assertRaises(bc.Paused):sp.convert(self.p,self.src,self.dst,self.sha,progress=progress)
        self.assertFalse(self.dst.exists());self.assertTrue((bc.stage_path(self.dst)/'journal.json').exists())
        with self.assertRaises(ValueError):sp.convert(self.p,self.src,self.dst,self.sha)
        self.grant();r=sp.convert(self.p,self.src,self.dst,self.sha);self.assertGreater(r['reused_bytes'],0);self.assertEqual(r['sha256'],sp.FIXTURE_SHA)
    def test_revocation_at_last_validation(self):
        self.grant();real=sp._validate_reader
        def validate(*a):
            r=real(*a);sp.revoke_rights(self.p,self.src,self.sha);return r
        with patch.object(sp,'_validate_reader',side_effect=validate),self.assertRaises(bc.Paused):sp.convert(self.p,self.src,self.dst,self.sha)
        self.assertFalse(self.dst.exists());self.assertTrue((bc.stage_path(self.dst)/'journal.json').exists())
    def test_publication_lock_serializes_revoke(self):
        self.grant();real=bc.publish_link;seen=[]
        def link(source,target):
            if Path(target)==self.dst:
                with self.assertRaises(ValueError):sp.revoke_rights(self.p,self.src,self.sha)
                seen.append(True)
            return real(source,target)
        with patch.object(bc,'publish_link',side_effect=link):sp.convert(self.p,self.src,self.dst,self.sha)
        self.assertEqual(seen,[True]);sp.revoke_rights(self.p,self.src,self.sha)
        with self.assertRaises(ValueError):sp.recover(self.p,self.src,self.dst,self.sha)
    def test_ui_epoch_and_scope(self):
        s=ViewState();s.select(self.src);t=s.begin('inspect');s.accept(t,sp.inspect(self.p,self.src));self.assertEqual(s.phase,'RIGHTS')
        a=s.begin('confirm-rights');g=self.grant();s.select(self.src);self.assertFalse(s.accept(a,g));self.assertEqual(s.phase,'SELECTED')
        t=s.begin('inspect');s.accept(t,sp.inspect(self.p,self.src));self.assertEqual(s.phase,'READY')
        t=s.begin('revoke-rights');s.accept(t,sp.revoke_rights(self.p,self.src,self.sha));self.assertEqual(s.phase,'RIGHTS')
if __name__=='__main__':unittest.main()
