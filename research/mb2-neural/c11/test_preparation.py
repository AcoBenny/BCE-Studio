"""Focused author checks for C11 adapter and packaging contracts.
Mocks isolate new boundary logic, do not claim model/Windows/native execution.
"""
import ast, json, os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]/'bce-executable-memory'/'BCE-FCR015'
sys.path.insert(0,str(ENGINE))
import contextual_product as cp
import build_windows as build

class Preparation(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.model=self.root/cp.MODEL_DIR;self.model.mkdir()
        (self.model/'qualification.json').write_bytes((HERE/'qualification.json').read_bytes())
        self.data=cp.fixture(self.root)
    def tearDown(self):self.tmp.cleanup()
    def test_exact_archived_fixture(self):
        c9=json.loads((HERE.parent/'c9'/'protocol.json').read_text())
        c10=json.loads((HERE.parent/'c10'/'observations.json').read_text())
        ids=[0,12,0,32]
        self.assertEqual(self.data['expected'],[c10['c10'][i] for i in ids])
        self.assertEqual([x['text'] for x in self.data['packets']],[c9['rows'][i]['text'] if i<32 else c9['unsupported'][i-32] for i in ids])
        self.assertEqual(cp.compare(self.data['expected'],self.data['expected']),0)
    def test_missing_and_size_refusal(self):
        with self.assertRaises(ValueError):cp.artifact(self.root)
        (self.model/cp.NAME).write_bytes(b'bad')
        with self.assertRaises(ValueError):cp.artifact(self.root)
    def test_digest_refusal_even_when_size_matches(self):
        p=self.model/cp.NAME;p.write_bytes(b'bad')
        with patch.object(cp,'SIZE',3):
            with self.assertRaisesRegex(ValueError,'checksum'):cp.verify_artifact(self.root)
    def test_route_and_packet_envelope(self):
        for route,rows in [('AUTO',self.data['packets']),('C10',[]),('C9',[{'wrong':'x'}]),('C10',[{'text':1}]),('C9',[{'text':'x'}]*129)]:
            with self.assertRaises(ValueError):cp.execute(self.root,route,rows)
    def test_explicit_c10_dispatch(self):
        fake=SimpleNamespace(run=lambda p,packets,sha,stage_root=None:dict(results=self.data['expected'],metrics={'reused':1}))
        with patch.dict(sys.modules,{'adaptive_contextual':fake}),patch.object(cp,'artifact',return_value=self.model/cp.NAME),patch.object(cp,'engine_version',return_value=cp.NUMPY):
            result=cp.execute(self.root,'C10',self.data['packets'],stage_root=self.root)
            self.assertEqual(result['route'],'C10');self.assertEqual(result['semantic_status'],'HOLD_C9_UNCHANGED')
    def test_c10_failure_does_not_fallback(self):
        def fail(*a,**kw):raise ValueError('scratch envelope')
        with patch.dict(sys.modules,{'adaptive_contextual':SimpleNamespace(run=fail)}),patch.object(cp,'artifact',return_value=self.model/cp.NAME),patch.object(cp,'engine_version',return_value=cp.NUMPY):
            with self.assertRaisesRegex(ValueError,'scratch envelope'):cp.execute(self.root,'C10',self.data['packets'])
    def test_explicit_c9_dispatch_and_closure(self):
        events=[];it=iter(self.data['expected'])
        class Archive:
            def __init__(self,p,sha):events.append(('open',sha))
            def close(self):events.append(('close',None))
        fake=SimpleNamespace(Archive=Archive,execute=lambda a,p:next(it))
        with patch.dict(sys.modules,{'contextual_operator':fake}),patch.object(cp,'artifact',return_value=self.model/cp.NAME),patch.object(cp,'engine_version',return_value=cp.NUMPY):
            result=cp.execute(self.root,'C9',self.data['packets'])
            self.assertEqual(result['route'],'C9');self.assertEqual(events,[('open',cp.SHA),('close',None)])
    def test_drift_truth_and_nan_refusal(self):
        for change in [{'logits':[999,1]},{'truth':True},{'logits':[float('nan'),0]},{'classification':'negative'},{'artifact_sha256':'0'*64}]:
            rows=[dict(x) for x in self.data['expected']];rows[0].update(change)
            with self.assertRaises(ValueError):cp.compare(rows,self.data['expected'])
    def test_atomic_report(self):
        path=self.root/'report.json';cp.atomic_json(path,{'status':'RUNNING'});cp.atomic_json(path,{'status':'PASS'})
        self.assertEqual(json.loads(path.read_text())['status'],'PASS')
        self.assertFalse(path.with_suffix('.tmp').exists())
    def test_qualify_missing_archive_retains_failure_receipt(self):
        out=self.root/'reports';rc=cp.qualify(self.root,['unused'],out)
        self.assertEqual(rc,1);report=next(out.glob('*/REPORT_SHARE.json'))
        self.assertEqual(json.loads(report.read_text())['status'],'FAIL')
    def test_studio_and_build_syntax_and_boundaries(self):
        for p in (ENGINE/'studio.py',ENGINE/'contextual_product.py',HERE/'build_windows.py'):
            ast.parse(p.read_text())
        s=(ENGINE/'studio.py').read_text()
        self.assertIn("route='C10'",s);self.assertIn("route='C9'",s)
        self.assertIn('--c11-ui-smoke',s);self.assertIn("hashlib.file_digest",s)
        self.assertEqual(build.PINS,{'numpy':'2.2.6','pyinstaller':'6.16.0'})
        if os.name!='nt':
            with self.assertRaisesRegex(RuntimeError,'Windows x64'):build.build(self.root/'new')
            self.assertFalse((self.root/'new').exists())

if __name__=='__main__':unittest.main(verbosity=2)
