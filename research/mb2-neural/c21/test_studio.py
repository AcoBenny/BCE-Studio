"""UX1/UX2 source and synthetic view controls. Tk physical qualification is NOT_RUN."""
import ast,copy,hashlib,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,Mock
HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]/'bce-executable-memory/BCE-FCR015'
sys.path[:0]=[str(ENGINE),str(HERE.parent/'c15')]
from studio_view_state import ViewState,ACTIONS,NAV,free_name
from studio_workflow import BeginnerStudio
from studio_help import CATALOG,legacy_help_key
import studio_product as sp,brain_container as bc,adaptive_decoder as ad,llama_decoder as ld
from test_decoder import fixture_model
from conversion_contracts import key

class Studio(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.src=self.root/'tiny.gguf';fixture_model(self.src,True)
        self.sha=hashlib.sha256(self.src.read_bytes()).hexdigest();self.s=ViewState()
        self.r=dict(status='INSPECTED',sha256=self.sha,hash_status='FULL_SHA256',decoder_status='SCHEMA_PASS',plan_id='a'*64,license_declared='synthetic mock',license_verified=True,estimated_max_new_disk_bytes=1234,conversion_preview=dict(eligible=True,required_ram_bytes=512),receipt=dict(profile_digest='c'*64))
        self.p=sp.Profile(self.root/'profiles','default')
        for obj,name,kw in ((sp,'available_ram',dict(return_value=8*1024**3)),(ld.Decoder,'step',dict(side_effect=AssertionError('no inference'))),(ad,'generate',dict(side_effect=AssertionError('no inference'))),(bc,'build',dict(side_effect=AssertionError('no model copy')))):
            p=patch.object(obj,name,**kw);p.start();self.addCleanup(p.stop)
    def inspected(self,r=None):
        self.s.select(self.src);t=self.s.begin('inspect');self.assertTrue(self.s.accept(t,self.r if r is None else r))
    def test_primary_state_matrix(self):
        self.assertEqual(NAV,('Acasă','Modelele mele','Setări','Avansat'))
        self.assertTrue(all(x[0] is None or x[0] in CATALOG for x in ACTIONS.values()))
        self.assertEqual(self.s.primary[0],'choose_source');self.inspected()
        self.assertEqual(self.s.primary[0],'convert');self.assertEqual(self.s.phase,'READY')
        self.assertEqual(self.s.target,str(self.src.with_suffix('.bcebrain')))
        self.assertFalse(Path(self.s.target).exists())
        self.assertEqual(self.s.result['sha256'],self.sha)
    def test_stale_ready_rejected_even_same_path(self):
        self.s.select(self.src);t=self.s.begin('inspect')
        self.s.select(self.src);self.assertFalse(self.s.accept(t,self.r))
        self.assertEqual(self.s.phase,'SELECTED');self.assertIsNone(self.s.begin('convert'))
        t2=self.s.begin('inspect');self.assertTrue(self.s.accept(t2,self.r))
        self.assertFalse(self.s.accept(t,self.r))
    def test_wrong_format_directory_link(self):
        link=self.root/'alias.gguf';link.symlink_to(self.src)
        for src in (self.root, self.root/'missing.gguf',link):
            self.s.select(src);self.assertEqual(self.s.phase,'BLOCKED');self.assertIsNone(self.s.begin('inspect'))
    def test_refusal_license_schema_pressure(self):
        for r in (dict(self.r,license_verified=False),dict(self.r,decoder_status='UNSUPPORTED_FEATURE',reasons=['type']),dict(self.r,conversion_preview={'eligible':False,'reason':'RAM'}),dict(self.r,hash_status='HEADER_ONLY')):
            self.inspected(r);self.assertNotEqual(self.s.phase,'READY');self.assertEqual(self.s.source,str(self.src));self.assertIsNone(self.s.begin('convert'))
    def test_destination_occupied_stage_and_disk(self):
        self.inspected();target=Path(self.s.target);target.write_bytes(b'protected')
        self.s.evaluate();self.assertEqual(self.s.phase,'DESTINATION');self.assertEqual(target.read_bytes(),b'protected')
        next=free_name(self.src);self.assertNotEqual(next,str(target))
        self.s.set_target(next,free=100);self.assertEqual(self.s.phase,'DESTINATION')
        self.s.set_target(next,free=1500);self.assertEqual(self.s.phase,'READY')
        bc.stage_path(next).mkdir();self.s.evaluate();self.assertEqual(self.s.phase,'DESTINATION')
        self.s.set_target(self.src);self.assertEqual(self.s.phase,'DESTINATION')
    def test_conversion_and_load_only_after_proof_mock(self):
        self.inspected();t=self.s.begin('convert');self.assertIsNone(self.s.begin('convert'))
        self.s.accept(t,dict(status='CONTAINER_PASS',sha256='d'*64,validation={'status':'DECODER_SCHEMA_PASS','source_sha256':'b'*64,'plan_id':'a'*64}))
        self.assertEqual(self.s.phase,'FAILED');self.assertFalse(self.s.brain_sha)
        self.inspected();t=self.s.begin('convert')
        self.s.accept(t,dict(status='CONTAINER_PASS',sha256='d'*64,validation={'status':'DECODER_SCHEMA_PASS','source_sha256':self.sha,'plan_id':'a'*64}))
        self.assertEqual(self.s.phase,'PUBLISHED');self.assertEqual(self.s.primary[0],'open_brain')
        t=self.s.begin('load');self.s.accept(t,dict(status='LOADED_EXPERIMENTAL',sha256='e'*64));self.assertNotEqual(self.s.phase,'LOADED')
        t=self.s.begin('load');self.s.accept(t,dict(status='LOADED_EXPERIMENTAL',sha256='d'*64));self.assertEqual(self.s.phase,'LOADED');self.assertIsNone(self.s.primary[0])
    def test_refuse_arbitrary_brain_digest(self):
        dst=self.root/'existing.bcebrain';dst.write_bytes(b'not a brain')
        self.s.select_brain(dst,'');self.assertEqual(self.s.phase,'BLOCKED')
        self.s.select_brain(dst,'a'*64);self.assertEqual(self.s.phase,'BRAIN_SELECTED')
        self.assertIsNone(self.s.begin('convert'));t=self.s.begin('load')
        self.s.accept(t,{'error':'BrainError','detail':'checksum'});self.assertEqual(self.s.phase,'BRAIN_SELECTED')
    def test_profile_only_explicit_adapter_and_reuse(self):
        subject=BeginnerStudio.__new__(BeginnerStudio);subject.profile_root=self.p.root
        self.assertFalse(self.p.path.exists());c=subject.ensure_profile();self.assertEqual(c,self.p.config())
        self.p.configure(budget_mib=8);before=(self.p.path/'config.json').read_bytes()
        self.assertEqual(subject.ensure_profile()['budget_mib'],8);self.assertEqual((self.p.path/'config.json').read_bytes(),before)
    def test_real_inspection_projection_readonly_and_license_hold(self):
        self.p.create();before=self.src.read_bytes()
        r=sp.inspect(self.p,self.src)
        self.assertEqual(r['sha256'],self.sha);self.assertTrue(r['conversion_preview']['eligible'])
        self.assertFalse(r['license_verified']);self.inspected(r);self.assertEqual(self.s.phase,'RIGHTS' if r.get('rights_status')=='RIGHTS_CONFIRMATION_REQUIRED' else 'BLOCKED')
        self.assertEqual(self.src.read_bytes(),before)
        with patch.object(sp,'available_ram',side_effect=[8*1024**3,8*1024**3,0]):
            # Head and header guards pass; projection detects RAM low (no build).
            r=sp.inspect(self.p,self.src)
        self.assertFalse(r['conversion_preview']['eligible'])
    def test_adapter_confirmation_and_profile_mismatch(self):
        self.inspected();subject=BeginnerStudio.__new__(BeginnerStudio);subject.state=self.s;subject.is_busy=lambda:False;subject.render=Mock()
        subject.messagebox=Mock();subject.messagebox.askyesno.return_value=False;subject.invoke=Mock()
        subject.convert();subject.invoke.assert_not_called()
        subject.messagebox.askyesno.return_value=True;subject.convert();subject.invoke.assert_called_once_with('convert',dict(source=str(self.src),target=self.s.target,expected=self.sha))
        del subject.invoke;subject.ensure_profile=lambda:{'budget_mib':8};subject.submit=Mock();subject.invoke('convert',{})
        subject.submit.assert_not_called();self.assertEqual(self.s.phase,'SELECTED');self.assertEqual(self.s.result,{})
    def test_profile_binding_at_service_boundary(self):
        self.p.create();r=sp.inspect(self.p,self.src);self.p.configure(budget_mib=8)
        with patch.object(sp,'_inspection',side_effect=AssertionError('should refuse before inspection')):
            with self.assertRaisesRegex(ValueError,'profile changed since inspection'):sp.convert(self.p,self.src,self.root/'new.bcebrain',self.sha,expected_profile=r['receipt']['profile_digest'])
    def test_legacy_navigation_and_route_static(self):
        tree=ast.parse((ENGINE/'studio.py').read_text())
        source=(ENGINE/'studio.py').read_text()
        for token in ('Main Brain','Second Brain','Compiler','Neural Decoder','Load Brain','Hybrid','Contextual','C9 fallback','C10 adaptive','flow_epoch','product-', 'BeginnerStudio','advanced_selector'):
            self.assertIn(token,source)
        for n in ast.walk(tree):
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='button' and len(n.args)>1 and isinstance(n.args[1],ast.Constant):
                self.assertIn(legacy_help_key(n.args[1].value),CATALOG)
        self.assertIn('if test or context_test or product_test:nav.select(advanced)',source)
if __name__=='__main__':unittest.main()
