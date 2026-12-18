"""21A3/21B2 local structural and scripted-token controls: no neural forward."""
import io, os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]/'bce-executable-memory/BCE-FCR015'),str(HERE.parent/'c15'),str(HERE.parent/'c13')]
import test_decoder as td
from test_inspector import meta,s,i,u,fixture
import gguf_inspector as gg, llama_decoder as ld, model_inventory as mi, neural_generation as ng
import studio_product as sp, operation_report as op, hybrid_engine as he
from conversion_contracts import key

PREFIX='tokenizer.ggml.'
TOK=td.TOK+['<0x%02X>'%b for b in range(256)]
KINDS=[2,3,3]+[1]*(len(td.TOK)-3)+[6]*256
def metadata():
    return {PREFIX+k:v for k,v in dict(model='llama',tokens=TOK[:],scores=td.SCORES+[-1.]*256,
        token_type=KINDS[:],bos_token_id=1,eos_token_id=2,unknown_token_id=0,add_bos_token=True,add_eos_token=False).items()}

def build(path,*,change=None,explicit=False):
    def altered(m,t,data):
        names={k:s(k) for k in gg.LEGACY_DEFAULTS}
        if not explicit:m=[x for x in m if not any(x.startswith(k) for k in names.values())]
        m=[x for x in m if not x.startswith(s(PREFIX+'token_type'))]
        m.append(meta(PREFIX+'token_type',9,i(5)+u(len(KINDS))+b''.join(i(k) for k in KINDS)))
        m.extend([meta(PREFIX+'padding_token_id',4,i(2**32-1)),meta(PREFIX+'seperator_token_id',4,i(2**32-1))])
        if change:m=change(m)
        return fixture(m=m,t=t,data=data)
    with patch.object(td,'TOK',TOK),patch.object(td,'SCORES',td.SCORES+[-1.]*256),patch.object(td,'fixture',altered):
        td.fixture_model(path)

class Fake:
    def __init__(self,tokens,context=32):
        self.tokenizer=ld.Tokenizer(metadata());self.tokens=iter(tokens);self.position=0;self.context=context
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def step(self,token):
        self.position+=1;out=np.zeros(self.tokenizer.size)
        # prompt "ab" has BOS and one normal merged token.
        if self.position>=2:out[next(self.tokens)]=1
        return out
    def metrics(self):return {}

class Compatibility(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.path=self.root/'fixture.gguf'
        self.p=sp.Profile(self.root/'profiles','default');self.p.create()
        for obj,name in [(ld.Decoder,'step'),(ld.Decoder,'allocate_kv')]:
            q=patch.object(obj,name,side_effect=AssertionError('neural execution forbidden'));q.start();self.addCleanup(q.stop)
        q=patch.object(sp,'available_ram',return_value=8*1024**3);q.start();self.addCleanup(q.stop)
    def test_exact_policy_and_plan_source_brain(self):
        build(self.path)
        r,inv,d,plan,probe=mi.external(self.path)
        self.assertTrue(d.eligible,d.reasons);self.assertEqual(probe.base,10000.0)
        policy=r['compatibility_policy'];self.assertEqual(policy['defaulted'],gg.LEGACY_DEFAULTS)
        self.assertEqual(len(policy['optional_absent']),2);self.assertEqual(probe.tokenizer.encode('ab z'),[1,8,3,len(td.TOK)+ord('z')])
        self.assertEqual(len(probe.tokenizer.byte_tokens),256)
        self.assertEqual(sp.inspect(self.p,self.path,fast=True)['compatibility_policy'],policy)
        a=sp.inspect(self.p,self.path);self.assertEqual(a['byte_fallback_count'],256);self.assertEqual(a['receipt']['compatibility_digest'],key(policy))
        # This generated synthetic variant is not a production catalog entry.
        e=dict(evidence_digest='a'*64,evidence_url='test-only',summary='test-only synthetic',license_declared='MIT')
        with patch.dict(sp.rights.CATALOG,{inv.source.sha256:e}):
            sp.confirm_rights(self.p,self.path,inv.source.sha256,e['evidence_digest'],sp.rights.ATTESTATION)
            b=sp.prepare(self.p,self.path,self.root/'fixture.bcebrain',expected=inv.source.sha256)
        self.assertEqual(b['validation']['plan_id'],plan.id);self.assertEqual(b['validation']['inventory_id'],inv.id)
        self.assertEqual(b['validation']['compatibility_policy'],policy)
    def test_explicit_values_win(self):
        build(self.path,explicit=True,change=lambda m:[x for x in m if not x.startswith(s('llama.rope.freq_base'))]+[meta('llama.rope.freq_base',6,td.f(12345))])
        r,_,d,_,probe=mi.external(self.path);self.assertTrue(d.eligible,d.reasons)
        self.assertEqual(probe.base,12345.0);self.assertEqual(r['compatibility_policy']['defaulted'],{})
    def test_required_and_optional_negative(self):
        for name,typ,value in [('bos_token_id',4,i(2**32-1)),('padding_token_id',4,i(2570)),('padding_token_id',5,i(2**32-1)),('padding_token_id',4,i(4)),('bos_token_id',5,i(1)),('add_eos_token',7,b'\1')]:
            with self.subTest(name=name,typ=typ,value=value.hex()):
                build(self.path,change=lambda m:[x for x in m if not x.startswith(s(PREFIX+name))]+[meta(PREFIX+name,typ,value)])
                try:_,_,d,_,_=mi.external(self.path)
                except (ValueError,TypeError):continue
                self.assertFalse(d.eligible)
    def test_invalid_byte_maps(self):
        for variant in ('missing','duplicate','lowercase','kind','special'):
            with self.subTest(variant=variant):
                m=metadata()
                if variant=='missing':m[PREFIX+'token_type'][-1]=1
                elif variant=='duplicate':m[PREFIX+'tokens'][-1]=m[PREFIX+'tokens'][-2]
                elif variant=='lowercase':m[PREFIX+'tokens'][-1]='<0xff>'
                elif variant=='kind':m[PREFIX+'token_type'][-1]=4
                else:m[PREFIX+'token_type'][1]=6
                with self.assertRaises(ValueError):ld.Tokenizer(m)
    def test_input_scope_and_missing_prefix_fallback(self):
        m=metadata();t=ld.Tokenizer(m)
        self.assertEqual(t.encode('z'),[1,3,len(td.TOK)+122])
        for prompt in ('é','a  b','<s>',' a','a\n'):
            with self.assertRaises(ValueError):t.encode(prompt)
        m[PREFIX+'tokens'][3]='unused';t=ld.Tokenizer(m)
        self.assertEqual(t.encode('z'),[1]+[len(td.TOK)+b for b in '▁z'.encode()])
    def generate(self,sequence,*,limit=8,context=32,cancel=None):
        d=Fake(sequence,context);events=[]
        a=ng.generate(None,None,'ab',limit,_decoder_factory=lambda *_:d,on_token=events.append,cancel=cancel)
        self.assertEqual(a['generated_ids'],a['selected_ids'][:len(a['generated_ids'])])
        self.assertEqual(len(a['selected_ids']),len(a['generated_ids'])+a['unemitted_byte_count']+a['terminal_selection_count'])
        self.assertEqual(a['text'], ''.join(e['piece'] for e in events))
        return a
    def test_ascii_byte_then_normal_eos(self):
        a=self.generate([len(td.TOK)+65,9,2]);self.assertEqual(a['text'],'Ac');self.assertEqual(a['stop_reason'],'EOS');self.assertEqual(a['terminal_selection_count'],1)
    def test_invalid_incomplete_and_out_of_scope_bytes(self):
        b=len(td.TOK)
        for seq,limit,ctx,count,terminal in [([b+255],8,32,1,0),([b+0],8,32,1,0),([b+0xc3,b+0xa9],8,32,2,0),([b+0xc3,b+65],8,32,2,0),([b+0xc3],1,32,1,0),([b+0xc3],8,3,1,0),([b+0xc3,2],8,32,1,1),([b+0xc3,9],8,32,1,1)]:
            with self.subTest(seq=seq,limit=limit,ctx=ctx):
                a=self.generate(seq,limit=limit,context=ctx)
                self.assertEqual((a['status'],a['stop_reason'],a['text'],a['unemitted_byte_count'],a['terminal_selection_count']),('GENERATION_REFUSED','UNSUPPORTED_PIECE','',count,terminal))
    def test_cancel_pending_and_receipt(self):
        b=len(td.TOK);calls=iter([False,False,False,False,True])
        a=self.generate([b+0xc3],cancel=lambda:next(calls,True))
        self.assertEqual((a['stop_reason'],a['unemitted_byte_count']),('CANCELLED',1))
        @op.tracked
        def run(p):return a
        r=run(self.p)['receipt'];self.assertEqual((r['selected_count'],r['emitted_count'],r['special_stop_count'],r['unemitted_byte_count']),(1,0,0,1))
        a['unemitted_byte_count']=0
        with self.assertRaises(ValueError):run(self.p)
    def test_c19_projection(self):
        a=self.generate([len(td.TOK)+0xc3,2])
        with patch.object(he.ad,'generate',return_value=a):
            b=he.direct_text(None,None,'ab',8,1024)
        self.assertEqual(b['unemitted_byte_count'],1);self.assertEqual(b['terminal_selection_count'],1)
        self.assertEqual(op.redact({'unemitted_byte_count':1,'terminal_selection_count':1,'text':'PRIVATE'}),{'unemitted_byte_count':1,'terminal_selection_count':1})

if __name__=='__main__':unittest.main()
