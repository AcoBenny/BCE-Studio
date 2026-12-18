import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import build_reference as b

class BuildAdmissionChecks(unittest.TestCase):
    def cache(self):
        return '\n'.join(f'{key}:BOOL={value}' for key,value in b.FLAGS.items())+'\nCMAKE_BUILD_TYPE:STRING=Release\n'

    def test_exact_cache(self):
        self.assertEqual(b.verify_cache(self.cache()),b.FLAGS)

    def test_cache_refuses_accelerator_and_network(self):
        for flag in ('GGML_CUDA','GGML_WEBGPU','GGML_CPU_REPACK','GGML_OPENMP_FETCH','LLAMA_CONNECT','LLAMA_USE_PREBUILT_UI'):
            with self.subTest(flag=flag),self.assertRaises(b.Hold):
                b.verify_cache(self.cache().replace(f'{flag}:BOOL=OFF',f'{flag}:BOOL=ON'))
        with self.assertRaises(b.Hold):
            b.verify_cache(self.cache().replace('FETCHCONTENT_FULLY_DISCONNECTED:BOOL=ON\n',''))

    def test_cache_refuses_debug(self):
        with self.assertRaises(b.Hold): b.verify_cache(self.cache().replace('Release','Debug'))

    def test_probe_contract(self):
        b.verify_probe(dict(b.EXPECTED_PROBE))
        for field,value in [('gpu_offload_supported',True),('inference',True),('model_loaded',True),('configured_parameters_match',1)]:
            with self.subTest(field=field),self.assertRaises(b.Hold): b.verify_probe(b.EXPECTED_PROBE|{field:value})
        with self.assertRaises(b.Hold): b.verify_probe({})

    def test_dependencies(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'libc.so.6';p.write_bytes(b'fixture')
            self.assertEqual(b.verify_dependencies(f'libc.so.6 => {p} (0x123)'),{'libc.so.6':b.sha256(p)})
            for name in ('libcuda.so.1','libggml.so','libllama.so.0'):
                with self.subTest(name=name),self.assertRaises(b.Hold): b.verify_dependencies(f'{name} => {p} (0x123)')
        with self.assertRaises(b.Hold):b.verify_dependencies('libm.so.6 => not found')

    def init_fixture(self,root):
        git=shutil.which('git')
        if not git:self.skipTest('git unavailable')
        def g(*args):return b.run([git,'-C',root,*args])
        g('init','-q');g('config','user.name','Synthetic fixture');g('config','user.email','fixture@example.invalid')
        (root/'source.c').write_text('int x = 1;\n'); (root/'.gitignore').write_text('ignored.bin\n')
        g('add','.');g('commit','-qm','fixture')
        return git,g('rev-parse','HEAD'),g('rev-parse','HEAD^{tree}')

    def test_source_full_tree_and_wrong_pin(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();git,rev,tree=self.init_fixture(root)
            self.assertEqual(b.verify_source(root,git,rev,tree)['tracked_blobs_verified'],2)
            for r,t in ((b.REVISION,tree),(rev,b.TREE)):
                with self.assertRaises(b.Hold):b.verify_source(root,git,r,t)

    def test_source_dirty_and_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();git,rev,tree=self.init_fixture(root)
            (root/'ignored.bin').write_bytes(b'ignored injected artifact')
            with self.assertRaises(b.Hold):b.verify_source(root,git,rev,tree)
            (root/'ignored.bin').unlink();(root/'source.c').write_text('int x = 2;\n')
            with self.assertRaises(b.Hold):b.verify_source(root,git,rev,tree)

    def test_source_assume_unchanged_does_not_hide_modification(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();git,rev,tree=self.init_fixture(root)
            b.run([git,'-C',root,'update-index','--assume-unchanged','source.c'])
            (root/'source.c').write_text('int x = 2;\n')
            with self.assertRaises(b.Hold):b.verify_source(root,git,rev,tree)

    def test_missing_prerequisites_no_build(self):
        with tempfile.TemporaryDirectory() as d,patch.object(b.shutil,'which',return_value=None):
            _,blockers=b.report_preflight(Path(d)/'missing')
            self.assertIn('pinned source checkout unavailable',blockers);self.assertIn('cmake missing',blockers)

    def test_cli_no_model_argument(self):
        p=subprocess.run([shutil.which('python3'),str(b.HERE/'build_reference.py'),'--source','/nonexistent','--model','dummy'],capture_output=True)
        self.assertEqual(p.returncode,2)
        self.assertIn(b'unrecognized arguments',p.stderr)

if __name__=='__main__':unittest.main()
