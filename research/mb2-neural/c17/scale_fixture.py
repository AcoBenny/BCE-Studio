"""Reproducible, author-generated scale fixture. No external weights."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'c15'))
from test_decoder import TOK,SCORES,meta,tensor,s,i,u,f,fixture,bc

def build(root):
    root=Path(root);source=root/'scale.gguf';brain=root/'scale.bcebrain'
    rng=np.random.default_rng(1701);d=256;h=4;kv=2;ff=512;layers=4;v=len(TOK)
    scalar={'llama.embedding_length':d,'llama.context_length':512,'llama.block_count':layers,'llama.attention.head_count':h,'llama.attention.head_count_kv':kv,'llama.feed_forward_length':ff,'llama.rope.dimension_count':64}
    m=[meta('general.architecture',8,s('llama')),meta('general.alignment',4,i(32)),meta('general.license',8,s('MIT'))]
    m += [meta(k,4,i(value)) for k,value in scalar.items()]
    m += [meta('llama.attention.layer_norm_rms_epsilon',6,f(1e-5)),meta('llama.rope.freq_base',6,f(10000)),
          meta('tokenizer.ggml.model',8,s('llama')),meta('tokenizer.ggml.tokens',9,i(8)+u(v)+b''.join(s(x) for x in TOK)),
          meta('tokenizer.ggml.scores',9,i(6)+u(v)+b''.join(f(x) for x in SCORES)),meta('tokenizer.ggml.token_type',9,i(5)+u(v)+b''.join(i(x) for x in [2,3,3]+[1]*(v-3))),
          meta('tokenizer.ggml.bos_token_id',4,i(1)),meta('tokenizer.ggml.eos_token_id',4,i(2)),meta('tokenizer.ggml.unknown_token_id',4,i(0)),
          meta('tokenizer.ggml.add_bos_token',7,b'\1'),meta('tokenizer.ggml.add_eos_token',7,b'\0')]
    shapes={'token_embd.weight':(v,d),'output.weight':(v,d),'output_norm.weight':(d,)}
    for l in range(layers):
        p=f'blk.{l}.'
        shapes.update({p+'attn_norm.weight':(d,),p+'ffn_norm.weight':(d,),p+'attn_q.weight':(d,d),p+'attn_k.weight':(128,d),p+'attn_v.weight':(128,d),p+'attn_output.weight':(d,d),p+'ffn_gate.weight':(ff,d),p+'ffn_up.weight':(ff,d),p+'ffn_down.weight':(d,ff)})
    rows=[];data=bytearray()
    for idx,(name,sh) in enumerate(shapes.items()):
        arr=(np.ones(sh)+rng.normal(0,.05,sh) if len(sh)==1 else rng.normal(0,.04,sh)).astype(np.float32)
        typ=0 if len(sh)==1 else [1,2,8][idx%3]
        if name=='output.weight':
            # Opposed normal token rows guarantee nonnegative normal max; no semantic claim.
            arr[:3]=0;arr[4]=-arr[3];typ=1
        if typ in (0,1):raw=arr.astype('<f4' if typ==0 else '<f2').tobytes()
        else:
            blocks=arr.reshape(-1,32);scales=(np.maximum(np.max(abs(blocks),axis=1),1e-6)/(7 if typ==2 else 127)).astype('<f2')
            q=np.rint(blocks/scales.astype(np.float32)[:,None]).clip(-7 if typ==2 else -127,7 if typ==2 else 127).astype(np.int8)
            q8=(q+8).astype(np.uint8);payload=(q8[:,:16]|(q8[:,16:]<<4)) if typ==2 else q.view(np.uint8)
            raw=np.concatenate((scales.view(np.uint8).reshape(-1,2),payload),axis=1).tobytes()
        data.extend(bytes(-len(data)%32));rows.append(tensor(name,list(reversed(sh)),typ,len(data)));data.extend(raw)
    raw=bytearray(fixture(m=m,t=rows,data=len(data)));raw[-len(data):]=data;source.write_bytes(raw)
    result=bc.build(source,brain);source.unlink();return brain,result
