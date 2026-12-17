"""C17 gates: exact selected IDs and text/stop, max logit delta 2e-5, explicit budgets."""
import ast,sys,tempfile,shutil,unittest,os
from pathlib import Path
from unittest.mock import Mock
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'c15'))
from test_decoder import fixture_model,bc,ld
import neural_generation as ng
import adaptive_decoder as ad
MIXED=HERE.parent/'c15/tiny-mixed.bcebrain'
SHA='233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911'
class AdaptiveTests(unittest.TestCase):
    def test_equal_paths(self):
        for prompt,limit in [('ab',3),('a',8),('ab a',8),(' '.join(['a']*14),8)]:
            ref=ng.generate(MIXED,SHA,prompt,limit,trace=True)
            for cache in [0,65536,None]:
                got=ad.generate(MIXED,SHA,prompt,limit,cache_bytes=cache,trace=True)
                for k in ['selected_ids','generated_ids','text','stop_reason','kv_positions']:self.assertEqual(got[k],ref[k])
                if ref['logits']:np.testing.assert_allclose(got['logits'],ref['logits'],atol=2e-5,rtol=0)
                m=got['resources'];self.assertLessEqual(m['estimated_array_envelope_bytes'],m['budget_bytes'])
                self.assertLessEqual(m['decoded_cache_bytes'],m['cache_limit_bytes'])
                self.assertLessEqual(m['kv_allocated_bytes'],ref['resources']['kv_allocated_bytes'])
                self.assertLessEqual(m['tensor_bytes_read'],ref['resources']['tensor_bytes_read'])
                self.assertEqual(m['cache_mode'],'auto' if cache is None else 'explicit')
    def test_budget_and_cancel(self):
        for budget in [0,True,128*1024-1,129*1024**2]:
            with self.assertRaises(ld.DecoderError):ad.generate(MIXED,SHA,'ab',3,budget=budget)
        for cache in [-1,True,9*1024**2]:
            with self.assertRaises(ld.DecoderError):ad.generate(MIXED,SHA,'ab',3,cache_bytes=cache)
        with self.assertRaises(ld.DecoderError):ad.generate(MIXED,SHA,'ab',3,backend='gpu')
        events=[];r=ad.generate(MIXED,SHA,'ab',3,cancel=lambda:bool(events),on_token=events.append)
        self.assertEqual(len(events),1);self.assertEqual(r['stop_reason'],'CANCELLED')
        self.assertEqual(ad.generate(MIXED,SHA,'ab',3)['selected_ids'],[9,3,5])
    def test_cache_integrity(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'brain.bcebrain';shutil.copyfile(MIXED,p)
            with ad.AdaptiveDecoder(p,SHA,prompt='ab',limit=3,budget=4*1024**2,cache_bytes=65536) as d:
                d.step(1)
                self.assertGreater(d.metrics()['decoded_cache_bytes'],0)
                with p.open('r+b') as f:f.seek(100);f.write(b'X');f.flush();os.fsync(f.fileno())
                with self.assertRaises(ld.DecoderError):d.step(8)
    def test_planned_kv(self):
        with ad.AdaptiveDecoder(MIXED,SHA,prompt='ab',limit=1,budget=4*1024**2,cache_bytes=0) as d:
            self.assertEqual(d.k.shape[1],2);d.step(1);d.step(8)
            with self.assertRaises(ld.DecoderError):d.step(3)
    def test_studio_dispatch(self):
        tree=ast.parse((Path(ad.__file__).parent/'studio.py').read_text())
        fn=next(x for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and x.name=='operate')
        env={};exec(compile(ast.Module(body=[fn],type_ignores=[]),'studio.py','exec'),env)
        r=env['operate']('brain-generate',path=MIXED,expected=SHA,text='ab',max_new_tokens=3,adaptive=True,budget=4*1024**2)
        self.assertEqual(r['selected_ids'],[9,3,5]);self.assertEqual(r['resources']['backend'],'cpu')
        fn=next(x for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and x.name=='load_generate')
        dlg=Mock();submit=Mock();stop=Mock();sha=Mock();sha.get.return_value=SHA;prompt=Mock();prompt.get.return_value='ab';limit=Mock();limit.get.return_value='3';budget=Mock();budget.get.return_value='4'
        env=dict(busy=False,load_limit=limit,load_sha=sha,load_prompt=prompt,load_budget=budget,filedialog=dlg,submit=submit,stop_generation=stop,messagebox=Mock())
        exec(compile(ast.Module(body=[fn],type_ignores=[]),'studio.py','exec'),env)
        dlg.askopenfilename.return_value='';env['load_generate'](True);submit.assert_not_called()
        dlg.askopenfilename.return_value=str(MIXED);env['load_generate'](True)
        submit.assert_called_once_with('brain-generate',path=str(MIXED),expected=SHA,text='ab',max_new_tokens=3,cancel=stop.is_set,adaptive=True,budget=4*1024**2)
        submit.reset_mock();budget.get.return_value='0';env['load_generate'](True);submit.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
