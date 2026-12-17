"""Frozen C18 author tests (finite typed group/x scope)."""
import sys,tempfile,unittest,ast,hashlib
from pathlib import Path
from unittest.mock import Mock
HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]/'bce-executable-memory/BCE-FCR015'
sys.path.insert(0,str(ENGINE))
import progressive_compiler as pc
from fixture import make_source,oracle

class Tests(unittest.TestCase):
    def test_progressive_and_ood(self):
        s=make_source();a,history=pc.compile(s,pc.digest(s))
        self.assertGreater(history['macro_errors'],history['micro_errors'])
        self.assertGreater(history['micro_errors'],0)
        self.assertEqual(len(a['thresholds']),2);self.assertEqual(len(a['patches']),2)
        for g in range(8):
            for x in range(64):
                self.assertEqual(pc.execute(a,{'group':g,'x':x})['hypothesis'],oracle(g,x))
        for p in [{'group':8,'x':0},{'group':0,'x':64},{'group':False,'x':2},{'group':0,'x':-1}]:
            r=pc.execute(a,p);self.assertEqual(r['status'],'UNKNOWN');self.assertIsNone(r['truth'])
    def test_source_refusal_and_sham(self):
        s=make_source();a,h=pc.compile(s,pc.digest(s))
        self.assertTrue(any(x>0 for x in h['causal_effects']))
        self.assertTrue(h['sham_indices'])
        with self.assertRaises(ValueError):pc.compile(s,'0'*64)
        s['weights'][0][0]=True
        with self.assertRaises(ValueError):pc.compile(s,pc.digest(s))
    def test_forged_causal_and_missing_sham(self):
        from verify import verify
        s=make_source();a,h=pc.compile(s,pc.digest(s))
        h['causal_effects'][0]+=1;a['evidence_sha256']=pc.digest(h)
        with self.assertRaises(AssertionError):verify(s,a,h)
        s['weights'].pop();s['bias'].pop();s['output'].pop()
        with self.assertRaises(ValueError):pc.compile(s,pc.digest(s))
    def test_tamper(self):
        s=make_source();a,_=pc.compile(s,pc.digest(s))
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'a.json';p.write_bytes(pc.canonical(a));sha=pc.digest(a)
            self.assertEqual(pc.run(p,sha,{'group':0,'x':25})['hypothesis'],1)
            a['thresholds'][0]+=2;p.write_bytes(pc.canonical(a))
            with self.assertRaises(ValueError):pc.run(p,sha,{'group':0,'x':25})
            p.write_bytes(b'{"x":1,"x":2}')
            with self.assertRaises(ValueError):pc.run(p,sha,{'group':0,'x':25})
    def test_studio(self):
        tree=ast.parse((ENGINE/'studio.py').read_text())
        fn=next(x for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and x.name=='operate')
        env={};exec(compile(ast.Module(body=[fn],type_ignores=[]),'studio.py','exec'),env)
        with tempfile.TemporaryDirectory() as t:
            source=Path(t)/'s.json';target=Path(t)/'a.json';s=make_source();source.write_bytes(pc.canonical(s))
            r=env['operate']('cognitive-progressive-compile',path=source,expected=pc.digest(s),target=target)
            self.assertEqual(r['status'],'EXPERIMENTAL_CANDIDATE');self.assertTrue(target.exists())
            out=env['operate']('cognitive-progressive-run',artifact=target,expected=r['artifact_sha256'],group=0,x=25)
            self.assertIsNone(out['truth']);self.assertEqual(out['hypothesis'],1)
            with self.assertRaises(ValueError):env['operate']('cognitive-progressive-compile',path=source,expected=pc.digest(s),target=target)
            callback=next(x for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and x.name=='progressive_build')
            dlg=Mock();submit=Mock();sha=Mock();sha.get.return_value=pc.digest(s)
            local=dict(busy=False,filedialog=dlg,submit=submit,cognitive_sha=sha)
            exec(compile(ast.Module(body=[callback],type_ignores=[]),'studio.py','exec'),local)
            dlg.askopenfilename.return_value='';local['progressive_build']();submit.assert_not_called()
            dlg.askopenfilename.return_value=str(source);dlg.asksaveasfilename.return_value=str(target)
            local['progressive_build']()
            submit.assert_called_once_with('cognitive-progressive-compile',path=str(source),expected=pc.digest(s),target=str(target))
if __name__=='__main__':unittest.main(verbosity=2)
