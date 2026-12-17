import os,sys,unittest,tempfile,math,struct,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'bce-executable-memory/BCE-FCR015'),str(Path(__file__).resolve().parents[1]/'c13')]
from test_inspector import meta,tensor,s,i,u,fixture
import brain_container as bc
import llama_decoder as ld

TOK=['<unk>','<s>','</s>','▁','a','b','▁a','ab','▁ab','c']
SCORES=[-10,-10,-10,0,0,0,1,2,3,0]
def f(v):return struct.pack('<f',v)
def fixture_model(path,quant=False,change=None):
    rng=np.random.default_rng(42);d=64;h=2;kv=1;ff=64;v=len(TOK);layers=2
    params={'llama.embedding_length':d,'llama.context_length':16,'llama.block_count':layers,'llama.attention.head_count':h,'llama.attention.head_count_kv':kv,'llama.feed_forward_length':ff,'llama.rope.dimension_count':32}
    m=[meta('general.architecture',8,s('llama')),meta('general.alignment',4,i(32)),meta('general.license',8,s('MIT'))]
    m += [meta(k,4,i(val)) for k,val in params.items()]
    m += [meta('llama.attention.layer_norm_rms_epsilon',6,f(1e-5)),meta('llama.rope.freq_base',6,f(10000)),
          meta('tokenizer.ggml.model',8,s('llama')),meta('tokenizer.ggml.tokens',9,i(8)+u(v)+b''.join(s(x) for x in TOK)),
          meta('tokenizer.ggml.scores',9,i(6)+u(v)+b''.join(f(x) for x in SCORES)),
          meta('tokenizer.ggml.token_type',9,i(5)+u(v)+b''.join(i(x) for x in [2,3,3]+[1]*(v-3))),
          meta('tokenizer.ggml.bos_token_id',4,i(1)),meta('tokenizer.ggml.eos_token_id',4,i(2)),meta('tokenizer.ggml.unknown_token_id',4,i(0)),
          meta('tokenizer.ggml.add_bos_token',7,b'\1'),meta('tokenizer.ggml.add_eos_token',7,b'\0')]
    shapes={'token_embd.weight':(v,d),'output.weight':(v,d),'output_norm.weight':(d,)}
    for l in range(layers):
        p=f'blk.{l}.'
        shapes.update({p+'attn_norm.weight':(d,),p+'ffn_norm.weight':(d,),p+'attn_q.weight':(d,d),p+'attn_k.weight':(32,d),p+'attn_v.weight':(32,d),p+'attn_output.weight':(d,d),p+'ffn_gate.weight':(ff,d),p+'ffn_up.weight':(ff,d),p+'ffn_down.weight':(d,ff)})
    rows=[];data=bytearray();weights={}
    for idx,(name,sh) in enumerate(shapes.items()):
        arr=(np.ones(sh)+rng.normal(0,.05,sh) if len(sh)==1 else rng.normal(0,.13,sh)).astype('float32')
        typ=0
        if quant and len(sh)==2:
            typ=[1,2,8][idx%3]
        if typ==0:raw=arr.astype('<f4').tobytes();decoded=arr
        elif typ==1:raw=arr.astype('<f2').tobytes();decoded=np.frombuffer(raw,'<f2').astype('float32').reshape(sh)
        else:
            blocks=arr.reshape(-1,32);raws=[];dec=[]
            for b in blocks:
                scale=np.float16(max(abs(b))/ (7 if typ==2 else 127));q=np.rint(b/float(scale)).clip(-7 if typ==2 else -127,7 if typ==2 else 127).astype(np.int8)
                rawq=(q+8).astype(np.uint8);raws.append(scale.astype('<f2').tobytes()+(bytes(rawq[:16]|(rawq[16:]<<4)) if typ==2 else q.tobytes()))
                dec.extend(q.astype(np.float32)*float(scale))
            raw=b''.join(raws);decoded=np.array(dec,np.float32).reshape(sh)
        if change=='nan' and name=='token_embd.weight':raw=struct.pack('<f',float('nan'))+raw[4:]
        if change=='missing' and name=='output_norm.weight':continue
        if change=='tied' and name=='output.weight':continue
        data.extend(bytes(-len(data)%32));rows.append(tensor(name,list(reversed(sh)),typ,len(data)));data.extend(raw);weights[name]=decoded
    if change=='rope':m.append(meta('llama.rope.scaling.type',8,s('linear')))
    if change=='tokenizer':m=[x for x in m if not x.startswith(s('tokenizer.ggml.model'))]+[meta('tokenizer.ggml.model',8,s('gpt2'))]
    raw=bytearray(fixture(m=m,t=rows,data=len(data)));raw[-len(data):]=data;path.write_bytes(raw)
    return weights

def ref_logits(weights,ids):
    # Independent full-prefix, float64, no KV cache, explicit causal per-head attention.
    w={k:v.astype(np.float64) for k,v in weights.items()};x=w['token_embd.weight'][ids].copy()
    def norm(a,b):return a/np.sqrt(np.mean(a*a,axis=-1,keepdims=True)+1e-5)*b
    def rotate(a):
        result=a.copy()
        for pos in range(len(a)):
            for h in range(a.shape[1]):
                for j in range(0,32,2):
                    angle=pos*10000**(-j/32);c=math.cos(angle);s=math.sin(angle)
                    result[pos,h,j]=a[pos,h,j]*c-a[pos,h,j+1]*s;result[pos,h,j+1]=a[pos,h,j]*s+a[pos,h,j+1]*c
        return result
    for l in range(2):
        p=f'blk.{l}.';z=norm(x,w[p+'attn_norm.weight'])
        q=rotate((z@w[p+'attn_q.weight'].T).reshape(-1,2,32))
        k=rotate((z@w[p+'attn_k.weight'].T).reshape(-1,1,32))
        v=(z@w[p+'attn_v.weight'].T).reshape(-1,1,32)
        a=np.zeros_like(q)
        for t in range(len(ids)):
            for h in range(2):
                score=np.array([sum(q[t,h]*k[j,0])/math.sqrt(32) for j in range(t+1)])
                pr=np.exp(score-max(score));pr/=sum(pr)
                a[t,h]=sum(pr[j]*v[j,0] for j in range(t+1))
        x+=a.reshape(-1,64)@w[p+'attn_output.weight'].T
        z=norm(x,w[p+'ffn_norm.weight']);g=z@w[p+'ffn_gate.weight'].T
        x+=(g/(1+np.exp(-g))*(z@w[p+'ffn_up.weight'].T))@w[p+'ffn_down.weight'].T
    return norm(x,w['output_norm.weight'])@w['output.weight'].T

class DecoderTests(unittest.TestCase):
    def setUp(self):self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name)
    def tearDown(self):self.t.cleanup()
    def make(self,quant=False,change=None):
        p=self.root/'tiny.gguf';b=self.root/'tiny.bcebrain';w=fixture_model(p,quant,change);r=bc.build(p,b);p.unlink();return b,r['sha256'],w
    def test_graph(self):
        for quant in [False,True]:
            with self.subTest(quant=quant):
                b,sha,w=self.make(quant);ids=[1,8,6,9,4]
                ref=ref_logits(w,ids)
                with ld.Decoder(b,sha) as d:
                    actual=np.stack([d.step(x) for x in ids]);self.assertEqual(d.position,len(ids))
                    self.assertLess(float(np.max(abs(actual-ref))),2e-5)
                    np.testing.assert_array_equal(actual.argmax(1),ref.argmax(1))
                    np.testing.assert_array_equal(np.argsort(-actual,axis=1)[:,:3],np.argsort(-ref,axis=1)[:,:3])
                b.unlink()
                import shutil;shutil.rmtree(bc.stage_path(b))
    def test_tokenizer(self):
        b,sha,_=self.make()
        with ld.Decoder(b,sha) as d:
            self.assertEqual(d.tokenizer.encode('ab a'),[1,8,6])
            self.assertEqual(d.tokenizer.encode('ab'),[1,8])
            for text in ['?', 'a  b','<s>','é','']:
                with self.assertRaises(ld.DecoderError):d.tokenizer.encode(text)
    def test_context_and_invalid_ids(self):
        b,sha,_=self.make()
        with ld.Decoder(b,sha) as d:
            with self.assertRaises(ld.DecoderError):d.step(-1)
            for _ in range(16):d.step(4)
            with self.assertRaises(ld.DecoderError):d.step(4)
    def test_refusals(self):
        for change in ['missing','rope','tokenizer','nan']:
            b,sha,_=self.make(change=change)
            with self.assertRaises(ld.DecoderError):
                with ld.Decoder(b,sha) as d:d.step(0)
            b.unlink()
            import shutil;shutil.rmtree(bc.stage_path(b))
    def test_tied_output(self):
        b,sha,w=self.make(change='tied')
        w['output.weight']=w.pop('token_embd.weight').copy();w['token_embd.weight']=w['output.weight']
        with ld.Decoder(b,sha) as d:
            self.assertEqual(d.output,'token_embd.weight')
            np.testing.assert_allclose(d.step(1),ref_logits(w,[1])[0],atol=2e-5,rtol=0)
    def test_poison_and_quant_refusals(self):
        b,sha,_=self.make(change='nan')
        with ld.Decoder(b,sha) as d:
            with self.assertRaises(ld.DecoderError):d.step(0)
            self.assertEqual(d.position,0)
            with self.assertRaises(ld.DecoderError):d.step(1)
        for raw,typ in [(b'123',2),(bytes(32),99),(struct.pack('<e',float('inf'))+bytes(16),2)]:
            with self.assertRaises(ld.DecoderError):ld.dequant(raw,typ)
    def test_operator(self):
        x=np.array([1.,2.,3.,4.],np.float32);np.testing.assert_allclose(ld.rms(x,np.ones(4,np.float32),1e-5),x/math.sqrt(7.5+1e-5),rtol=1e-6)
        np.testing.assert_allclose(ld.rope(x.reshape(1,4),0,10000),x.reshape(1,4))
if __name__=='__main__':unittest.main(verbosity=2)
