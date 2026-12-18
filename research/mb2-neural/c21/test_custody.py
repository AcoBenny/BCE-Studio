"""C21-B6/B7 delta controls: filesystem, schema and mocked routing only; no inference."""
import hashlib,os,shutil,subprocess,sys,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]/'bce-executable-memory/BCE-FCR015'
sys.path[:0]=[str(ENGINE),str(HERE.parent/'c15')]
from test_decoder import fixture_model
import brain_container as bc,studio_product as sp,brain_session as bs,model_inventory as mi,adaptive_decoder as ad,llama_decoder as ld,operation_report as op
from conversion_contracts import key

class Interrupted(RuntimeError):pass

class Custody(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.src=self.root/'tiny.gguf';self.dst=self.root/'tiny.bcebrain'
        fixture_model(self.src,True);self.original=self.src.read_bytes();self.sha=hashlib.sha256(self.original).hexdigest()
        self.p=sp.Profile(self.root/'profiles','default');self.p.create()
        for obj,name,kw in ((sp,'available_ram',dict(return_value=8*1024**3)),(ld.Decoder,'step',dict(side_effect=AssertionError('inference forbidden'))),(ad,'generate',dict(side_effect=AssertionError('inference forbidden')))):
            p=patch.object(obj,name,**kw);p.start();self.addCleanup(p.stop)
        self.scope=key(['profile','runtime'])
        sp.confirm_rights(self.p,self.src,sp.rights.FIXTURE_SOURCE,sp.rights.CATALOG[sp.rights.FIXTURE_SOURCE]['evidence_digest'],sp.rights.ATTESTATION)
    def prepare(self):return sp.prepare(self.p,self.src,self.dst,expected=self.sha)
    def session(self,**kwargs):return bs.BrainSession(self.dst,sp.FIXTURE_SHA,self.scope,**kwargs)
    def lease(self,s):return s.lease(self.dst,sp.FIXTURE_SHA,self.scope)
    def flip(self,path,offset):
        with path.open('r+b') as f:f.seek(offset);b=f.read(1);f.seek(offset);f.write(bytes([b[0]^1]));bc.sync(f)
    def test_exact_container_and_combined_read_budget(self):
        r=self.prepare();l=r['conversion']['custody'];size=self.dst.stat().st_size
        self.assertEqual(r['sha256'],sp.FIXTURE_SHA);self.assertEqual(self.original,self.src.read_bytes())
        self.assertEqual(l['full_scans'],1);self.assertEqual(l['whole_hash_bytes'],size);self.assertEqual(l['payload_hash_bytes'],len(self.original));self.assertEqual(l['integrity_read_bytes'],size)
        self.assertEqual(l['copy_read_bytes'],len(self.original));self.assertEqual(l['copy_write_bytes'],len(self.original));self.assertEqual(l['volume_probe_bytes'],7)
        with self.session() as s:
            for _ in range(2):
                with self.lease(s) as reader:
                    t=next(iter(reader.index.values()));n=min(20,t['bytes']);off=t['file_offset']
                    self.assertEqual(reader.read(t['name'],0,n),self.original[off:off+n])
                    a,b=reader.segment(),reader.segment();a.seek(off);self.assertEqual(a.read(n),self.original[off:off+n]);self.assertEqual(b.read(4),b'GGUF')
            v=s.stats();self.assertEqual(v['full_scans'],1);self.assertEqual(v['reused_leases'],1);self.assertEqual(v['integrity_read_bytes'],size);self.assertGreater(v['tensor_requested_bytes'],0);self.assertGreater(v['metadata_requested_bytes'],0)
        print('B6_LEDGER',v,'BUILD_LEDGER',l,'LEGACY_TWO_HASHES',2*(size+len(self.original)))
    def test_fallback_and_new_session(self):
        self.prepare()
        for reuse in (False,True):
            with self.session(reuse=reuse) as s:
                for _ in range(2):s.verify(self.dst,sp.FIXTURE_SHA,self.scope)
                self.assertEqual(s.stats()['full_scans'],1 if reuse else 2)
        with self.session() as s:s.verify(self.dst,sp.FIXTURE_SHA,self.scope);self.assertEqual(s.stats()['full_scans'],1)
    def test_scope_path_expiry_eject(self):
        self.prepare()
        for path,scope in ((self.dst.with_name('other.bcebrain'),self.scope),(self.dst,key('other profile'))):
            with self.session() as s:
                s.verify(self.dst,sp.FIXTURE_SHA,self.scope)
                with self.assertRaises(bc.BrainError):s.verify(path,sp.FIXTURE_SHA,scope)
                with self.assertRaises(bc.BrainError):s.verify(self.dst,sp.FIXTURE_SHA,self.scope)
        with self.session(lifetime=1) as s:
            s.verify(self.dst,sp.FIXTURE_SHA,self.scope)
            with patch.object(bs.time,'monotonic',return_value=s._deadline+1),self.assertRaises(bc.BrainError):s.verify(self.dst,sp.FIXTURE_SHA,self.scope)
        s=self.session()
        with s:
            with self.lease(s) as r:seg=r.segment()
            with self.assertRaises(bc.BrainError):seg.read(4)
        with self.assertRaises(bc.BrainError):s.verify(self.dst,sp.FIXTURE_SHA,self.scope)
    def test_concurrent_and_metadata_isolation(self):
        self.prepare()
        with self.session() as s:
            with self.lease(s) as reader:
                reader.manifest['source_bytes']=0
                with self.assertRaises(bc.BrainError):s.verify(self.dst,sp.FIXTURE_SHA,self.scope)
                errors=[]
                def concurrent():
                    try:s.verify(self.dst,sp.FIXTURE_SHA,self.scope)
                    except bc.BrainError as e:errors.append(str(e))
                t=threading.Thread(target=concurrent);t.start();t.join()
                self.assertEqual(len(errors),1)
            with self.lease(s) as reader:self.assertEqual(reader.manifest['source_bytes'],len(self.original))
    def test_changed_content_and_replaced_path(self):
        self.prepare()
        with self.session() as s:
            s.verify(self.dst,sp.FIXTURE_SHA,self.scope);self.flip(self.dst,100)
            with self.assertRaises(bc.BrainError):s.verify(self.dst,sp.FIXTURE_SHA,self.scope)
        with self.session() as s:
            with self.assertRaises(bc.BrainError):s.verify(self.dst,sp.FIXTURE_SHA,self.scope)
        self.flip(self.dst,100)
        with self.session() as s:
            s.verify(self.dst,sp.FIXTURE_SHA,self.scope)
            p=self.root/'replacement';shutil.copyfile(self.dst,p);os.replace(p,self.dst)
            with self.assertRaises(bc.BrainError):s.verify(self.dst,sp.FIXTURE_SHA,self.scope)
    def test_page_authentication_not_mtime_only(self):
        self.prepare()
        with patch.object(bc,'AUTH_PAGE',1024),self.session() as s:
            with self.lease(s) as r:
                t=max(r.index.values(),key=lambda x:x['file_offset']);off=8+t['file_offset']
                self.assertNotIn(off//1024,r._reader.access.pages)
                # Simulate unavailable change signal. Cryptographic page identity still rejects changed bytes.
                with patch.object(bc,'stable',return_value=None):
                    self.flip(self.dst,off)
                    with self.assertRaisesRegex(bc.BrainError,'authenticated page changed'):r.read(t['name'],0,1)
            with self.assertRaises(bc.BrainError):s.verify(self.dst,sp.FIXTURE_SHA,self.scope)
    def test_service_session_handoff_no_forward(self):
        self.prepare()
        def fake(path,expected,prompt,limit,**kw):
            with kw['session'].lease(path,expected,kw['session'].scope) as r:
                _,i,_,_,probe=mi.from_brain(r);n=len(probe.tokenizer.encode(prompt));kw['admission'](probe,n,min(probe.context,n+limit-1))
            return dict(status='EXPERIMENTAL_GENERATION',stop_reason='TOKEN_LIMIT',selected_ids=[9],generated_ids=[9],text='synthetic-mock',scope='NOT_REAL_MODEL_QUALIFIED',strategy='GREEDY_LOWEST_ID_TIE',prompt_ids=[1,8],context_length=16,kv_positions=2)
        ad.generate.side_effect=fake
        for route in ('C17','C19','C19','C19'):
            r=sp.run(self.p,self.dst,sp.FIXTURE_SHA,'ab',3,route=route)
            l=r['receipt']['custody'];self.assertEqual(l['full_scans'],1);self.assertGreaterEqual(l['reused_leases'],1);self.assertEqual(op.redact(r)['receipt']['custody'],l)
    def test_real_decoder_schema_uses_session_without_forward(self):
        self.prepare()
        with self.session() as s:
            s.verify(self.dst,sp.FIXTURE_SHA,self.scope)
            with ld.Decoder(self.dst,sp.FIXTURE_SHA,session=s) as d:
                self.assertEqual(d.reader.manifest['source_sha256'],self.sha)
                self.assertEqual(d.position,0)
            self.assertEqual(s.stats()['full_scans'],1);self.assertEqual(s.stats()['reused_leases'],1)
    def test_real_interruptions_before_after_journal(self):
        code="""import os,sys;sys.path.insert(0,sys.argv[1]);import brain_container as b,studio_product as sp
from unittest.mock import patch
b.CHUNK=1024
real=b.build
def cut(p,n):
    if p==sys.argv[4] and (n>0 or p=='initial_data_synced'):os._exit(73)
def wrap(*args,**kwargs):return real(*args,observer=cut,**kwargs)
with patch.object(b,'build',side_effect=wrap),patch.object(sp,'available_ram',return_value=8*1024**3):
    sp.prepare(sp.Profile(sys.argv[6],'default'),sys.argv[2],sys.argv[3],expected=sys.argv[5])
"""
        for phase in ('initial_data_synced','block_written','block_synced','journal_committed','container_synced','container_verified','published','publication_synced','stage_cleanup'):
            dst=self.root/(phase+'.bcebrain');work=bc.stage_path(dst)
            r=subprocess.run([sys.executable,'-c',code,str(ENGINE),str(self.src),str(dst),phase,self.sha,str(self.root/'profiles')],timeout=10)
            self.assertEqual(r.returncode,73,phase);self.assertEqual(self.src.read_bytes(),self.original)
            if phase=='initial_data_synced':
                orphan=(work/'data').read_bytes()
                with self.assertRaisesRegex(ValueError,'orphan'):sp.prepare(self.p,self.src,dst,expected=self.sha)
                self.assertEqual((work/'data').read_bytes(),orphan);self.assertFalse(dst.exists());continue
            if phase in ('published','publication_synced','stage_cleanup'):
                self.assertTrue(dst.exists())
                with patch.object(bc,'build',side_effect=AssertionError('recopy')):
                    result=sp.recover(self.p,self.src,dst,self.sha)
                self.assertEqual(result['custody']['full_scans'],1)
                self.assertEqual(result['sha256'],sp.FIXTURE_SHA);self.assertEqual(result['custody']['copy_read_bytes'],0)
                if phase!='stage_cleanup':self.assertTrue((work/'data').exists())
                continue
            self.assertFalse(dst.exists());j=bc.state_read(work/'journal.json')
            expect=0 if phase in ('block_written','block_synced') else 1024 if phase=='journal_committed' else len(self.original)
            self.assertEqual(j['committed'],expect);self.assertEqual(j['prefix_sha256'],hashlib.sha256(self.original[:expect]).hexdigest())
            result=sp.prepare(self.p,self.src,dst,expected=self.sha)['conversion']
            self.assertEqual(result['sha256'],sp.FIXTURE_SHA);self.assertEqual(result['reused_bytes'],expect);self.assertEqual(result['custody']['copy_read_bytes'],len(self.original)-expect);self.assertEqual(result['custody']['resume_read_bytes'],2*expect)
    def test_final_executable_admission_before_publication(self):
        with patch.object(sp,'_validate_reader',return_value={'status':'DECODER_SCHEMA_PASS','source_sha256':self.sha,'plan_id':'0'*64}):
            with self.assertRaisesRegex(ValueError,'final executable plan mismatch'):self.prepare()
        self.assertFalse(self.dst.exists());self.assertEqual(bc.state_read(bc.stage_path(self.dst)/'journal.json')['committed'],len(self.original))
        r=self.prepare();self.assertEqual(r['sha256'],sp.FIXTURE_SHA);self.assertEqual(r['conversion']['reused_bytes'],len(self.original))
    def test_pressure_after_final_validation_keeps_checkpoint(self):
        real=sp._validate_reader;pressure=[False]
        def checked(*args):
            v=real(*args);pressure[0]=True;return v
        with patch.object(sp,'_validate_reader',side_effect=checked),patch.object(sp,'available_ram',side_effect=lambda:0 if pressure[0] else 8*1024**3):
            with self.assertRaises(bc.Paused) as e:self.prepare()
        self.assertEqual(e.exception.receipt['status'],'PAUSED');self.assertEqual(e.exception.receipt['custody']['full_scans'],1)
        self.assertFalse(self.dst.exists());self.assertEqual(bc.state_read(bc.stage_path(self.dst)/'journal.json')['committed'],len(self.original))
    def test_volume_refusal_before_transfer(self):
        with patch.object(bc,'publish_link',side_effect=OSError('unsupported')),self.assertRaises(bc.BrainError):self.prepare()
        self.assertFalse(self.dst.exists());self.assertFalse(bc.stage_path(self.dst).exists());self.assertEqual(self.src.read_bytes(),self.original)
    def test_racing_destination_no_overwrite(self):
        def hit(p,n):
            if p=='container_verified':self.dst.write_bytes(b'protected')
        with self.assertRaises(bc.BrainError):bc.build(self.src,self.dst,expected_source=self.sha,observer=hit)
        self.assertEqual(self.dst.read_bytes(),b'protected');self.assertEqual(self.source_digest(),self.sha)
        self.assertEqual(bc.state_read(bc.stage_path(self.dst)/'journal.json')['committed'],len(self.original))
    def source_digest(self):return hashlib.sha256(self.src.read_bytes()).hexdigest()
    def test_corrupt_prefix_foreign_journal_pressure_lock(self):
        with patch.object(bc,'CHUNK',1024),self.assertRaises(bc.Paused):bc.build(self.src,self.dst,expected_source=self.sha,cancel=lambda n:n>=1024)
        work=bc.stage_path(self.dst);data=work/'data';journal=work/'journal.json';before=journal.read_bytes()
        self.flip(data,10);damaged=data.read_bytes()
        with self.assertRaisesRegex(bc.BrainError,'corruption'):bc.build(self.src,self.dst,expected_source=self.sha)
        self.assertEqual(data.read_bytes(),damaged);self.assertEqual(journal.read_bytes(),before);self.flip(data,10)
        j=bc.state_read(journal);j['source_sha256']='0'*64;bc.state_write(work,j)
        with self.assertRaisesRegex(bc.BrainError,'source mismatch'):bc.build(self.src,self.dst,expected_source=self.sha)
        journal.write_bytes(before)
        with bc.lock(work):
            code="import sys;sys.path.insert(0,sys.argv[1]);import brain_container as b;sys.exit(b.main(['build',sys.argv[2],sys.argv[3]]))"
            p=subprocess.run([sys.executable,'-c',code,str(ENGINE),str(self.src),str(self.dst)],capture_output=True,timeout=10)
            self.assertEqual(p.returncode,2);self.assertIn(b'staging busy',p.stderr)
        real=shutil.disk_usage;pressure=[False]
        def free(p):return shutil._ntuple_diskusage(100,100,0) if pressure[0] else real(p)
        def hit(p,n):
            if p=='journal_committed' and n>1024:pressure[0]=True
        with patch.object(bc,'CHUNK',1024),patch.object(bc.shutil,'disk_usage',side_effect=free),self.assertRaisesRegex(bc.BrainError,'disk reserve lost'):
            bc.build(self.src,self.dst,expected_source=self.sha,reserve_bytes=1,observer=hit)
        self.assertFalse(self.dst.exists());self.assertEqual(self.source_digest(),self.sha)
        self.assertEqual(bc.build(self.src,self.dst,expected_source=self.sha)['sha256'],sp.FIXTURE_SHA)
    def test_staged_file_swap_and_link(self):
        def hit(p,n):
            if p=='container_verified':
                data=bc.stage_path(self.dst)/'data';other=self.root/'foreign';shutil.copyfile(data,other);os.replace(other,data)
        with self.assertRaisesRegex(bc.BrainError,'identity changed'):bc.build(self.src,self.dst,expected_source=self.sha,observer=hit)
        self.assertFalse(self.dst.exists());self.assertEqual(self.source_digest(),self.sha)
        dst=self.root/'link.bcebrain';work=bc.stage_path(dst);work.mkdir();(work/'journal.json').symlink_to(self.src)
        with self.assertRaises(bc.BrainError):bc.build(self.src,dst,expected_source=self.sha)
        self.assertFalse(dst.exists());self.assertEqual(self.source_digest(),self.sha)

if __name__=='__main__':unittest.main()
