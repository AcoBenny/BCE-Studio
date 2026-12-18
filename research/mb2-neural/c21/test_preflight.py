import os,sys,unittest,tempfile,shutil
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]/'bce-executable-memory/BCE-FCR015'),str(HERE.parent/'c15'),str(HERE.parent/'c13')]
from test_decoder import fixture_model
import brain_container as bc,studio_product as sp,llama_decoder as ld,model_inventory as mi,resource_plan as rp
from conversion_contracts import SourceIdentity
from operation_report import redact
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.root=Path(self.t.name);self.src=self.root/'tiny.gguf';self.dst=self.root/'tiny.bcebrain'
        fixture_model(self.src,True);self.p=sp.Profile(self.root/'profiles','default');self.p.create()
        p=patch.object(sp,'available_ram',return_value=8*1024**3);p.start();self.addCleanup(p.stop)
        sp.confirm_rights(self.p,self.src,sp.rights.FIXTURE_SOURCE,sp.rights.CATALOG[sp.rights.FIXTURE_SOURCE]['evidence_digest'],sp.rights.ATTESTATION)
    def test_inventory_and_legacy_bytes(self):
        with patch.object(ld.Decoder,'allocate_kv',side_effect=AssertionError('unexpected KV')):
            a=sp.inspect(self.p,self.src);b=sp.prepare(self.p,self.src,self.dst,expected=a['sha256'])
            v=b['validation'];self.assertEqual(a['inventory_id'],v['inventory_id']);self.assertEqual(a['plan_id'],v['plan_id'])
            self.assertEqual(a['tensor_count'],21);self.assertEqual(b['sha256'],sp.FIXTURE_SHA)
        duplicate=self.root/'other.gguf';shutil.copyfile(self.src,duplicate)
        self.assertEqual(sp.inspect(self.p,duplicate)['inventory_id'],a['inventory_id'])
        with ld.Decoder(self.dst,b['sha256']) as d:self.assertEqual(d.context,16) # no forward
        with self.assertRaises(ValueError):SourceIdentity('GGUF',3,1,'0'*64,version=2)
    def test_unsupported_before_writer(self):
        for change in ('missing','rope','tokenizer'):
            with self.subTest(change=change):
                fixture_model(self.src,True,change)
                a=sp.inspect(self.p,self.src);self.assertEqual(a['decoder_status'],'UNSUPPORTED_FEATURE')
                with patch.object(bc,'build',side_effect=AssertionError('writer called')):
                    with self.assertRaises(ValueError):sp.prepare(self.p,self.src,self.dst)
                    with self.assertRaises(ValueError):sp.convert(self.p,self.src,self.dst,a['sha256'])
                self.assertFalse(bc.stage_path(self.dst).exists())
        fixture_model(self.src,True,'missing')
        a=sp.inspect(self.p,self.src);r=sp.archive(self.p,self.src,self.dst,a['sha256'])
        self.assertEqual(r['scope'],'STRUCTURAL_ONLY');v=sp.validate(self.p,self.dst,r['sha256'])
        self.assertEqual(v['status'],'STRUCTURAL_ONLY');self.assertEqual(v['reason'],'; '.join(a['reasons']))
        with self.assertRaises(ValueError):sp.load(self.p,self.dst,r['sha256'])
    def test_pin_no_write(self):
        a=sp.inspect(self.p,self.src);fixture_model(self.src,False)
        with patch.object(bc,'build',side_effect=AssertionError('writer called')):
            with self.assertRaises(ValueError):sp.prepare(self.p,self.src,self.dst,expected=a['sha256'])
            with self.assertRaises(ValueError):sp.convert(self.p,self.src,self.dst,a['sha256'])
        self.assertFalse(self.dst.exists());self.assertFalse(bc.stage_path(self.dst).exists())
    def test_resource_boundaries(self):
        self.assertEqual(rp.kv_bytes(16,8,32,32),1024**2);self.assertEqual(rp.kv_bytes(16,512,32,32),64*1024**2)
        _,i,_,_,probe=mi.external(self.src)
        kw=dict(prompt_tokens=5,output_limit=3,array_budget=4*1024**2,reserve_ram=100,reserve_disk=10,additional_disk=90,header_bytes=i.header_bytes)
        a=rp.estimate(probe,available_ram=8*1024**3,available_disk=100,**kw);self.assertEqual(a.horizon,7);self.assertTrue(a.eligible)
        self.assertTrue(rp.estimate(probe,available_ram=a.additional_ram_bytes+100,available_disk=100,**kw).eligible)
        self.assertFalse(rp.estimate(probe,available_ram=a.additional_ram_bytes+99,available_disk=100,**kw).eligible)
        self.assertFalse(rp.estimate(probe,available_ram=8*1024**3,available_disk=99,**kw).eligible)
        self.assertFalse(rp.estimate(probe,available_ram=None,available_disk=100,**kw).eligible)
        with patch.object(sp.shutil,'disk_usage',return_value=shutil._ntuple_diskusage(1024,1024,0)),patch.object(bc,'build',side_effect=AssertionError('writer called')):
            with self.assertRaises(ValueError):sp.prepare(self.p,self.src,self.dst)
    def test_truncated(self):
        self.src.write_bytes(self.src.read_bytes()[:64])
        with patch.object(bc,'build',side_effect=AssertionError('writer called')):
            with self.assertRaises(ValueError):sp.prepare(self.p,self.src,self.dst)
    def test_report_redaction(self):
        marker='secret-private-marker';target=self.root/'report.json'
        value={'status':'REFUSED','prompt':marker,'reason':marker,'result':{'selected_ids':[9,3], 'path':marker,'status':'REFUSED','unknown':marker}}
        sp.save_report(self.p,target,value);raw=target.read_bytes()
        self.assertNotIn(marker.encode(),raw);self.assertNotIn(b'selected_ids',raw);self.assertIn(b'REFUSED',raw)
        with self.assertRaises(ValueError):sp.save_report(self.p,target,{'status':'TEST'})
        self.assertEqual(target.read_bytes(),raw)
if __name__=='__main__':unittest.main()
