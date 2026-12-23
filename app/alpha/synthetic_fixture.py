"""Pinned synthetic C15 fixture generator, derived from C13/test_inspector.py
and C15/test_decoder.py (fixture_model only). No trained weights or network.
The diagnostic verifies the original source SHA before use.
"""
import struct
import numpy as np

def u(n): return struct.pack('<Q',n)
def i(n): return struct.pack('<I',n)
def s(v):
    b=v.encode() if isinstance(v,str) else v
    return u(len(b))+b
def meta(k,t,v):return s(k)+i(t)+v
def tensor(n,d,t,o): return s(n)+i(len(d))+b''.join(u(x) for x in d)+i(t)+u(o)

def fixture(m,t,data,version=3,alignment=32):
    h=b'GGUF'+i(version)+u(len(t))+u(len(m))+b''.join(m)+b''.join(t)
    return h+b'\0'*(-len(h)%alignment)+b'\0'*data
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
    raw=bytearray(fixture(m=m,t=rows,data=len(data)));raw[-len(data):]=data 
    with path.open('xb') as dst: dst.write(raw)
    return weights

