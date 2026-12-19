import ast, hashlib, json, os, shutil, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]/'bce-executable-memory/BCE-FCR015'
sys.path[:0]=[str(ENGINE),str(HERE.parent/'c15'),str(HERE.parent/'c13')]
from test_decoder import fixture_model
import studio_product as sp
import brain_container as bc
import adaptive_decoder as ad

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name);self.home=self.root/'profiles';self.src=self.root/'fixture.gguf';self.brain=self.root/'fixture.bcebrain'
        fixture_model(self.src,True)
        self.p=sp.Profile(self.home,'default');self.p.create()
        sp.confirm_rights(self.p,self.src,sp.rights.FIXTURE_SOURCE,sp.rights.CATALOG[sp.rights.FIXTURE_SOURCE]['evidence_digest'],sp.rights.ATTESTATION)
    def tearDown(self):self.temp.cleanup()
    def test_end_to_end_and_hybrid(self):
        original=self.src.read_bytes()
        r=sp.prepare(self.p,self.src,self.brain)
        self.assertEqual(self.src.read_bytes(),original);self.assertEqual(r['validation']['status'],'DECODER_SCHEMA_PASS')
        self.assertEqual(r['validation']['truth'],None)
        self.src.unlink();h=r['sha256']
        self.assertEqual(sp.load(self.p,self.brain,h)['status'],'LOADED_EXPERIMENTAL')
        direct=ad.generate(self.brain,h,'ab',3)
        out=sp.run(self.p,self.brain,h,'ab',3,route='C17')
        self.assertEqual(out['result']['selected_ids'],direct['selected_ids'])
        self.assertEqual(sp.activate(self.p,self.brain,h)['status'],'ACTIVATED_EXPERIMENTAL')
        for route in ['NEURAL_C17','NEURAL_C17','EXACT_NEURAL_REUSE']:
            x=sp.run(self.p,self.brain,h,'ab',3,route='C19',persist=True)
            self.assertEqual(x['route'],route);self.assertEqual(x['result']['selected_ids'],direct['selected_ids']);self.assertIsNone(x['truth'])
        self.assertEqual(sp.run(self.p,self.brain,h,'ab',3,route='C19',cancel=lambda:True,persist=True)['status'],'CANCELLED')
        self.assertEqual(sp.run(self.p,self.brain,h,'ab',3,route='C19',persist=True)['route'],'EXACT_NEURAL_REUSE')
    def test_pause_resume_and_disk_refusal(self):
        inspected=sp.inspect(self.p,self.src)
        with patch.object(bc,'CHUNK',1024):
            with self.assertRaises(bc.Paused):
                sp.convert(self.p,self.src,self.brain,inspected['sha256'],cancel=lambda:False,progress=lambda done,total:done>=1024)
            self.assertFalse(self.brain.exists())
            r=sp.convert(self.p,self.src,self.brain,inspected['sha256'])
            self.assertGreater(r['reused_bytes'],0)
        self.assertEqual(sp.recover(self.p,self.src,self.brain,inspected['sha256'])['sha256'],r['sha256'])
        another=self.root/'another.bcebrain'
        with patch.object(bc.shutil,'disk_usage',return_value=shutil._ntuple_diskusage(1024,1024,0)):
            with self.assertRaises(ValueError):sp.convert(self.p,self.src,another,inspected['sha256'])
        self.assertFalse(another.exists())
    def test_source_pinning_and_no_overwrite(self):
        h=sp.inspect(self.p,self.src)['sha256']
        self.src.write_bytes(self.src.read_bytes()+b'x')
        with self.assertRaises(ValueError):sp.convert(self.p,self.src,self.brain,h)
        self.assertFalse(self.brain.exists())
        self.brain.write_bytes(b'protected')
        with self.assertRaises(ValueError):sp.prepare(self.p,self.src,self.brain)
        self.assertEqual(self.brain.read_bytes(),b'protected')
    def test_tamper_and_unsupported(self):
        r=sp.prepare(self.p,self.src,self.brain);h=r['sha256']
        with self.brain.open('r+b') as f:f.seek(40);b=f.read(1);f.seek(40);f.write(bytes([b[0]^1]))
        with self.assertRaises(ValueError):sp.load(self.p,self.brain,h)
        with self.assertRaises(ValueError):sp.run(self.p,self.brain,h,'ab',3,route='C17')
        bad=self.root/'bad.gguf';fixture_model(bad,True,'missing')
        dest=self.root/'bad.bcebrain'
        # C21-A executable Prepare now refuses before writer. Historical C20 case remains in Git.
        with self.assertRaises(ValueError):sp.prepare(self.p,bad,dest)
        self.assertFalse(dest.exists());self.assertFalse(bc.stage_path(dest).exists())
        x=sp.archive(self.p,bad,dest,sp.inspect(self.p,bad)['sha256'])
        self.assertEqual(sp.validate(self.p,dest,x['sha256'])['status'],'STRUCTURAL_ONLY')
        with self.assertRaises(ValueError):sp.load(self.p,dest,x['sha256'])
    def test_profile_isolation_and_backup(self):
        h=sp.prepare(self.p,self.src,self.brain)['sha256']
        other=sp.Profile(self.home,'other');other.create(budget_mib=2)
        self.assertEqual(other.config()['budget_mib'],2);self.assertEqual(self.p.config()['budget_mib'],4)
        sp.activate(self.p,self.brain,h)
        for _ in range(2):sp.run(self.p,self.brain,h,'ab',3,route='C19',persist=True)
        sp.activate(other,self.brain,h)
        self.assertEqual(sp.run(other,self.brain,h,'ab',3,route='C19',persist=True)['route'],'NEURAL_C17')
        target=self.root/'profile.zip';r=self.p.export(target,include_history=True)
        restored=sp.Profile(self.home,'restored');restored.restore(target,r['sha256'])
        self.assertEqual(restored.config(),self.p.config())
        self.assertEqual(sp.run(restored,self.brain,h,'ab',3,route='C19',persist=True)['route'],'UNKNOWN')
        sp.activate(restored,self.brain,h)
        self.assertEqual(sp.run(restored,self.brain,h,'ab',3,route='C19',persist=True)['route'],'NEURAL_C17')
        with self.assertRaises(ValueError):restored.restore(target,r['sha256'])
        with self.assertRaises(ValueError):sp.Profile(self.home,'../escape')
        with self.assertRaises(ValueError):sp.Profile(self.home,'bad').restore(target,'0'*64)
    def test_backup_attack(self):
        z=self.root/'bad.zip'
        with zipfile.ZipFile(z,'w') as f:f.writestr('../outside','bad')
        h=hashlib.sha256(z.read_bytes()).hexdigest()
        with self.assertRaises(ValueError):sp.Profile(self.home,'bad').restore(z,h)
        self.assertFalse((self.home/'bad').exists())
    def test_pressure_cancel_and_no_frozen_hybrid(self):
        h=sp.prepare(self.p,self.src,self.brain)['sha256']
        self.assertEqual(sp.run(self.p,self.brain,h,'ab',3,route='C17',cancel=lambda:True)['status'],'CANCELLED')
        with patch.object(sp,'available_ram',return_value=0):
            with self.assertRaises(ValueError):sp.run(self.p,self.brain,h,'ab',3,route='C17')
        with patch.object(sys,'frozen',True,create=True):
            with self.assertRaises(ValueError):sp.run(self.p,self.brain,h,'ab',3,route='C19',persist=True)
    def test_c19_cancelled_audit_not_conflict(self):
        h=sp.prepare(self.p,self.src,self.brain)['sha256']
        sp.activate(self.p,self.brain,h)
        for _ in range(2):sp.run(self.p,self.brain,h,'ab',3,route='C19',persist=True)
        stopped=False
        def stop_after_token(event):
            nonlocal stopped
            stopped=True
        with self.p.registry() as reg:
            x=reg.text(h,'ab',3,self.brain,audit=True,cancel=lambda:stopped,on_token=stop_after_token,persist=True)
            self.assertEqual(x['status'],'CANCELLED')
            self.assertEqual(reg.text(h,'ab',3,self.brain,persist=True)['route'],'EXACT_NEURAL_REUSE')
    def test_corrupt_registry_schema_and_link_profile(self):
        h=sp.prepare(self.p,self.src,self.brain)['sha256']
        sp.activate(self.p,self.brain,h)
        sp.run(self.p,self.brain,h,'ab',3,route='C19',persist=True)
        with self.p.registry() as reg:reg.db.execute('create table rogue (payload text)')
        with self.assertRaises(ValueError):self.p.export(self.root/'bad.zip',include_history=True)
        self.assertFalse((self.root/'bad.zip').exists())
        if os.name!='nt':
            (self.home/'link').symlink_to(self.p.path,target_is_directory=True)
            with self.assertRaises(ValueError):sp.Profile(self.home,'link').config()
    def test_frozen_recipe_static(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('c20build',HERE/'build_windows.py')
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        self.assertEqual(mod.legacy.PINS,{'numpy':'2.2.6','pyinstaller':'6.16.0'})
        text=(HERE/'build_windows.py').read_text()
        for item in ('--c20-smoke','--c20-ui-smoke','--c11-package-smoke','--c11-ui-smoke','studio_product','vcruntime140'):
            self.assertIn(item,text)
        if os.name!='nt':
            with self.assertRaisesRegex(RuntimeError,'Windows x64'):
                mod.build(self.root/'candidate')
            self.assertFalse((self.root/'candidate').exists())
    def test_create_only_report(self):
        target=self.root/'report.json'
        proof=sp.save_report(self.p,target,{'status':'TEST','truth':None})
        self.assertEqual(hashlib.sha256(target.read_bytes()).hexdigest(),proof['sha256'])
        with self.assertRaises(ValueError):sp.save_report(self.p,target,{'status':'OTHER'})
        self.assertEqual(json.loads(target.read_text())['result']['status'],'TEST')
    def test_studio_dispatch(self):
        node=next(x for x in ast.walk(ast.parse((ENGINE/'studio.py').read_text())) if isinstance(x,ast.FunctionDef) and x.name=='operate')
        env={};exec(compile(ast.Module(body=[node],type_ignores=[]),'studio.py','exec'),env)
        r=env['operate']('product-prepare',profile_root=self.home,profile='default',source=self.src,target=self.brain)
        self.assertEqual(r['validation']['status'],'DECODER_SCHEMA_PASS')
if __name__=='__main__':unittest.main(verbosity=2)
