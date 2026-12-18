"""C21 B5 focused model-free lifecycle and receipt controls.
Only scripted logits or synthetic arrays; no file/Brain/model opened."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
# Repository layout; PYTHONPATH may point at exact source-only scratch copy.
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'bce-executable-memory'/'BCE-FCR015'))
import llama_decoder as ld
import adaptive_decoder as ad
import neural_generation as ng
import operation_report as op

class Reader:
    def __init__(self):self.opens=0;self.closes=0
    def __enter__(self):self.opens+=1;return self
    def __exit__(self,*args):self.closes+=1

class Synthetic(ld.Decoder):
    def compile(self):
        self.layers=1;self.context=8;self.d=4;self.h=2;self.kv=1;self.hd=2;self.ff=4
        self.eps=1e-5;self.base=10000.;self.output='output.weight'
        self.tokenizer=type('T',(),{'size':6})()
        self.allocate_kv()
    def rows(self,name,start,n):return np.ones((n,4),np.float32)
    def mat(self,name,x):
        if name.endswith('attn_output.weight') and getattr(self,'fail',False):
            raise FloatingPointError('synthetic late operator failure')
        n=6 if name==self.output else 2 if name.endswith(('attn_k.weight','attn_v.weight')) else 4
        return np.ones(n,np.float32)

class Scripted:
    def __init__(self,p=3,c=8,tokens=(3,3,3)):
        self.context=c;self.position=0;self.p=p;self.tokens=iter(tokens)
        self.tokenizer=type('T',(),{'size':6,'normal':{'a':(3,0)},'eos':2,
            'encode':lambda _,text:[1]*p})()
        self.closed=False
    def __enter__(self):return self
    def __exit__(self,*args):self.closed=True
    def step(self,token):
        self.position+=1;v=np.zeros(6,np.float32)
        if self.position>=self.p:v[next(self.tokens)]=1
        return v
    def metrics(self):return {}

class Profile:
    name='synthetic'
    def config(self):return {'synthetic':True}

@op.tracked
def run(p, result, limit=2, route='NEURAL_C17'):
    op.update(prompt_tokens=len(result.get('prompt_ids',[])))
    return dict(status='CANCELLED' if result.get('stop_reason')=='CANCELLED' else result['status'],route=route,result=result)

class Controls(unittest.TestCase):
    def synthetic(self):
        reader=Reader()
        with patch.object(ld.bc,'BrainReader',return_value=reader):d=Synthetic(None,None)
        return d,reader
    def generate(self,p=3,c=8,tokens=(3,3,3),cap=2,cancel=None,on_token=None):
        d=Scripted(p,c,tokens);res=ng.generate(None,None,'a',cap,cancel=cancel,on_token=on_token,_decoder_factory=lambda *_:d)
        self.assertTrue(d.closed)
        return res
    def test_close_releases_kv_and_refuses_reentry(self):
        d,r=self.synthetic()
        with d:
            d.step(1);self.assertEqual(d.position,1);self.assertGreater(d.metrics()['kv_allocated_bytes'],0)
        self.assertEqual(r.closes,1)
        self.assertIsNone(d.k);self.assertIsNone(d.v)
        self.assertEqual(d.metrics()['kv_allocated_bytes'],0)
        with self.assertRaises(ld.DecoderError):d.step(1)
        with self.assertRaises(ld.DecoderError):d.__enter__()
        self.assertEqual(r.opens,1)
    def test_compile_failure_releases_partial_kv(self):
        d,r=self.synthetic();compile=d.compile
        def fail():compile();raise ld.DecoderError('synthetic compile failure')
        d.compile=fail
        with self.assertRaises(ld.DecoderError):d.__enter__()
        self.assertEqual(r.closes,1);self.assertIsNone(d.k);self.assertIsNone(d.v)
        with self.assertRaises(ld.DecoderError):d.__enter__()
    def test_reader_close_failure_still_releases(self):
        d,r=self.synthetic()
        def bad_close(*args):raise OSError('synthetic close error')
        r.__exit__=bad_close
        with self.assertRaises(OSError):
            with d:pass
        self.assertIsNone(d.k);self.assertIsNone(d.v)
        with self.assertRaises(ld.DecoderError):d.step(1)
    def test_operator_failure_poison_then_release(self):
        d,r=self.synthetic()
        with d:
            d.fail=True
            with self.assertRaises(ld.DecoderError):d.step(1)
            self.assertTrue(d.poisoned)
            with self.assertRaises(ld.DecoderError):d.step(1)
        self.assertIsNone(d.k);self.assertIsNone(d.v);self.assertEqual(r.closes,1)
    def test_adaptive_cleanup_on_exit(self):
        reader=Reader()
        with patch.object(ld.bc,'BrainReader',return_value=reader):
            d=ad.AdaptiveDecoder(None,None,prompt='a',limit=2)
        def compile():
            d.k=np.zeros((1,4,1,2),np.float32);d.v=np.zeros_like(d.k)
            d.cache['synthetic']=np.ones(4,np.float32);d.cache_bytes=16
        d.compile=compile
        with d:self.assertEqual(d.cache_bytes,16)
        self.assertFalse(d.cache);self.assertEqual(d.cache_bytes,0)
        self.assertIsNone(d.k);self.assertIsNone(d.v)
    def test_original_horizon_and_eos(self):
        for tokens,expected in [((3,3),(2,2,4,'TOKEN_LIMIT')),((2,),(1,0,3,'EOS'))]:
            x=self.generate(tokens=tokens);a=run(Profile(),x)['receipt']
            self.assertEqual((len(x['selected_ids']),len(x['generated_ids']),x['kv_positions'],x['stop_reason']),expected)
            self.assertEqual((a['selected_count'],a['emitted_count'],a['evaluated_count'],a['stop_reason']),expected)
            self.assertEqual(a['kv_positions'],expected[2])
    def test_context_full_and_one_slot(self):
        for p,expected in [(8,(0,0,'CONTEXT_LIMIT')),(7,(1,7,'CONTEXT_LIMIT'))]:
            x=self.generate(p=p,tokens=(3,));a=run(Profile(),x)['receipt']
            self.assertEqual((a['selected_count'],a['evaluated_count'],a['stop_reason']),expected)
    def test_cancel_prefill_and_after_selection(self):
        d=Scripted();x=ng.generate(None,None,'a',2,cancel=lambda:d.position==1,_decoder_factory=lambda *_:d)
        a=run(Profile(),x)['receipt'];self.assertEqual((a['selected_count'],a['evaluated_count'],a['stop_reason']),(0,1,'CANCELLED'))
        events=[];x=self.generate(cancel=lambda:bool(events),on_token=events.append)
        a=run(Profile(),x)['receipt'];self.assertEqual((a['selected_count'],a['evaluated_count'],a['stop_reason']),(1,3,'CANCELLED'))
        self.assertEqual(self.generate()['kv_positions'],4)
    def test_invalid_evaluation_receipt_refused(self):
        x=self.generate()
        for bad in (-1,True,0,5,9):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                run(Profile(),dict(x,kv_positions=bad))
    def test_exact_reuse_is_not_current_neural_work(self):
        x=self.generate()
        r=run(Profile(),x,route='EXACT_NEURAL_REUSE')
        self.assertEqual(r['result']['kv_positions'],4)
        self.assertEqual((r['receipt']['evaluated_count'],r['receipt']['kv_positions']),(0,0))
        self.assertEqual(r['receipt']['route'],'EXACT_NEURAL_REUSE')
    def test_legacy_missing_position_remains_unknown(self):
        x=self.generate();del x['kv_positions']
        r=run(Profile(),x)['receipt'];self.assertIsNone(r['evaluated_count']);self.assertIsNone(r['kv_positions'])
        self.assertEqual(r['selected_count'],2)
    def test_redacted_receipt_counts_no_values(self):
        a=op.redact(run(Profile(),self.generate())['receipt'])
        self.assertEqual((a['evaluated_count'],a['kv_positions'],a['stop_reason']),(4,4,'TOKEN_LIMIT'))
        self.assertNotIn('selected_ids',json.dumps(a));self.assertNotIn('prompt_ids',a);self.assertNotIn('text',a)

if __name__=='__main__':unittest.main(verbosity=2)
