"""Compile/execute the candidate against TEST DOUBLES only; no real upstream/model."""
import json,os,subprocess,tempfile,unittest
from pathlib import Path
import operator_kit as kit
HERE=Path(__file__).resolve().parent
class NativeSynthetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.bin=Path(cls.tmp.name)/'synthetic-probe'
        subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-I',str(HERE/'synthetic'),
                        str(HERE/'tokenizer_probe.cpp'),'-o',str(cls.bin)],check=True)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def probe(self,stdin,extra=None):
        # Deliberately fake FD: mocks do not read external files.
        return subprocess.run([self.bin,'--source-fd','999999'],input=stdin,capture_output=True,env={**os.environ,**(extra or {})},timeout=5)
    def test_description(self):
        p=subprocess.run([self.bin,'--describe'],capture_output=True,check=True)
        self.assertIn(b'MODEL_FREE / NOT_CERTIFIED',p.stdout)
    def test_all_bytes_mock(self):
        p=self.probe(b'4142\n');self.assertEqual(p.returncode,0)
        o=json.loads(p.stdout);kit.check_result(o,{'mode':'tokenizer','input_hex':'4142'})
        self.assertEqual(o['with_special'],[1,321,322])
    def test_empty_mock(self):
        p=self.probe(b'\n');self.assertEqual(p.returncode,0);o=json.loads(p.stdout)
        kit.check_result(o,{'mode':'tokenizer','input_hex':''})
    def test_bad_geometry(self):self.assertNotEqual(self.probe(b'41\n',{'MOCK_BAD_GEOMETRY':'1'}).returncode,0)
    def test_bad_byte_map(self):self.assertNotEqual(self.probe(b'41\n',{'MOCK_BAD_BYTE_MAP':'1'}).returncode,0)
    def test_invalid_request(self):
        for v in (b'41',b'41\n42\n',b'FF\n',b'0\n',b'01'*1025+b'\n'):
            with self.subTest(v=v[:10]):self.assertNotEqual(self.probe(v).returncode,0)
    def test_no_generation_mode(self):
        p=subprocess.run([self.bin,'generate'],capture_output=True)
        self.assertNotEqual(p.returncode,0)
if __name__=='__main__':unittest.main(verbosity=2)
