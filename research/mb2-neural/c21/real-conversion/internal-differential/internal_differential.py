"""Owner-authorized INTERNAL diagnostic only; not O2/O3, freeze or certification.
Exact O1 artifacts; official existing tokenizer binary and independent full-prefix
float64 arithmetic over original GGUF; no reference capture launcher bypass.
Only redacted aggregate output. No downloads or conversions.
"""
import argparse, hashlib, json, math, os, subprocess, time
from pathlib import Path
import numpy as np
import brain_container as bc, gguf_inspector as gg, llama_decoder as ld
import adaptive_decoder as ad, studio_product as sp, model_inventory as mi
from operation_report import runtime_digest
SOURCE='047bf46455a544931cff6fef14d7910154c56afbc23ab1c5e56a72e69912c04b'
BRAIN='2d11b4f9070fd2ab0093015424e5c745b3988a066e5143ae214509c1d1ac0875'
TOKENIZER='3060f0fb3568630c9e7d2a4f054960e13e6078160f035d28272e9bd91d8e7f11'
PROMPTS=('Once upon a time','The little dog','A cat @ home')
TOL=2e-5
def require(v,msg):
    if not v:raise ValueError(msg)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def oracle(w,ids,eps,base,stages=False):
    # Full-prefix float64, no KV reuse, matrix and causal dot products separately from BCE.
    x=w['token_embd.weight'][ids].copy();last=len(ids)-1;out={}
    def capture(l,n,v):
        if stages:out[l,n]=np.asarray(v).copy()
    def norm(a,b,l,tag):
        z=a/np.sqrt(np.mean(a*a,axis=-1,keepdims=True)+eps)
        capture(l,tag+'_rms',z[last]);v=z*b;capture(l,tag+'_norm',v[last]);return v
    def rotate(a):
        result=a.copy()
        for p in range(len(a)):
            for h in range(a.shape[1]):
                for j in range(0,8,2):
                    angle=p*base**(-j/8);c=math.cos(angle);s=math.sin(angle)
                    result[p,h,j]=a[p,h,j]*c-a[p,h,j+1]*s;result[p,h,j+1]=a[p,h,j]*s+a[p,h,j+1]*c
        return result
    for l in range(5):
        p=f'blk.{l}.';z=norm(x,w[p+'attn_norm.weight'],l,'attn')
        qr=z@w[p+'attn_q.weight'].T;kr=z@w[p+'attn_k.weight'].T;vr=z@w[p+'attn_v.weight'].T
        capture(l,'q_raw',qr[last]);capture(l,'k_raw',kr[last]);capture(l,'v_raw',vr[last])
        q=rotate(qr.reshape(-1,8,8));k=rotate(kr.reshape(-1,4,8));v=vr.reshape(-1,4,8)
        capture(l,'q_rope',q[last]);capture(l,'k_rope',k[last])
        a=np.zeros_like(q)
        for t in range(len(ids)):
            for h in range(8):
                raw=np.array([np.dot(q[t,h],k[j,h//2]) for j in range(t+1)])
                score=raw/math.sqrt(8);prob=np.exp(score-score.max());prob/=prob.sum()
                a[t,h]=sum(prob[j]*v[j,h//2] for j in range(t+1))
                if t==last:capture(l,f'kq:{h}',raw);capture(l,f'prob:{h}',prob)
        capture(l,'kqv',a[last]);capture(l,'kqv_out',a[last].reshape(-1))
        attn=a.reshape(-1,64)@w[p+'attn_output.weight'].T;capture(l,'attn_out',attn[last])
        x=x+attn;capture(l,'ffn_inp',x[last]);z=norm(x,w[p+'ffn_norm.weight'],l,'ffn')
        g=z@w[p+'ffn_gate.weight'].T;u=z@w[p+'ffn_up.weight'].T
        si=g/(1+np.exp(-g));prod=si*u;down=prod@w[p+'ffn_down.weight'].T
        for n,vv in [('ffn_gate',g),('ffn_silu',si),('ffn_up',u),('ffn_swiglu',prod),('ffn_down',down)]:capture(l,n,vv[last])
        x=x+down;capture(l,'layer_residual',x[last])
    raw=x/np.sqrt(np.mean(x*x,axis=-1,keepdims=True)+eps);z=raw*w['output_norm.weight'];logits=z@w['output.weight'].T
    capture(-1,'final_rms',raw[last]);capture(-1,'result_norm',z[last]);capture(-1,'result_output',logits[last])
    return logits,out
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('brain',type=Path);p.add_argument('tokenizer',type=Path);p.add_argument('private_profile',type=Path);a=p.parse_args()
    require(a.source.stat().st_size==1185376 and digest(a.source)==SOURCE,'source identity')
    require(a.brain.stat().st_size==1192523 and digest(a.brain)==BRAIN,'brain identity')
    require(digest(a.tokenizer)==TOKENIZER,'native tokenizer identity')
    t0=time.monotonic();result=dict(scope='INTERNAL_REAL_DIFFERENTIAL_NOT_CERTIFIED',source_sha256=SOURCE,brain_sha256=BRAIN,tokenizer_sha256=TOKENIZER,runtime_sha256=runtime_digest(),numpy=np.__version__,tolerance=TOL,tokenizer=[],graph=[],generation=[],failures=[])
    w={};raws={}
    with bc.opened(a.source) as f:
        ident=gg._file_identity(f);r=gg._parse(f,1185376);require(len(r['tensors'])==48,'inventory')
        for t in r['tensors']:
            require(t['type_id']==0,'F32 only');f.seek(t['file_offset']);raw=bc.exact(f,t['bytes']);raws[t['name']]=raw;w[t['name']]=np.frombuffer(raw,'<f4').astype(np.float64).reshape(tuple(reversed(t['dimensions'])))
        bc.stable(a.source,f,ident)
        with ld.Decoder(a.brain,BRAIN) as d:
            require(d.reader.manifest['source_sha256']==SOURCE,'embedded source')
            result['tensor_byte_exact']=sum(d.reader.read(n,0,len(v))==v for n,v in raws.items())
            result['tensor_payload_bytes']=sum(map(len,raws.values()))
            eps=9.999999747378752e-6;base=10000.0 # pinned O1 raw GGUF diagnostic and upstream default
            require((d.eps,d.base,d.layers,d.context,d.h,d.kv,d.hd)==(eps,base,5,128,8,4,8),'profile')
            cases=[]
            for i,prompt in enumerate(PROMPTS):
                f.seek(0)
                cp=subprocess.run([str(a.tokenizer.resolve()),'--source-fd',str(f.fileno())],input=prompt.encode().hex().encode()+b'\n',stdout=subprocess.PIPE,stderr=subprocess.PIPE,pass_fds=(f.fileno(),),timeout=30,check=True)
                v=json.loads(cp.stdout);require(v['vocab_only'] and not v['context_created'] and not v['neural_forward'],'tokenizer-only evidence')
                require(v['input_hex']==prompt.encode().hex() and len(v['pieces'])==512,'reference request identity')
                ids=d.tokenizer.encode(prompt)
                matches=[x['id'] for x in v['pieces'] if x['raw_hex']!=d.tokenizer.raw_piece(x['id']).hex() or x['eog']!=(x['id']==d.tokenizer.eos) or x['attr']!={1:4,2:1,3:8,6:32}[d.tokenizer.kinds[x['id']]]]
                row=dict(case=i,prompt_tokens=len(ids),ids_match=ids==v['with_special'],without_special_match=d.tokenizer.encode(prompt,add_special=False)==v['without_special'],piece_mismatch_ids=matches)
                result['tokenizer'].append(row);cases.append((prompt,v['with_special']))
                native_pieces={x['id']:x for x in v['pieces']}
            bc.stable(a.source,f,ident)
    # Source file closed before BCE neural calls; oracle retains bounded F64 copies only.
    for i,(prompt,ids) in enumerate(cases):
        for kind in ('C15','C17'):
            d=ld.Decoder(a.brain,BRAIN) if kind=='C15' else ad.AdaptiveDecoder(a.brain,BRAIN,prompt=prompt,limit=8)
            row=dict(case=i,route=kind,positions=len(ids),logit_values=len(ids)*512,stage_values=0,stage_records=0,max_logit_abs=0.,max_stage_abs=0.,stage_failures=[],top3_exact=True)
            with d:
                for pos,tok in enumerate(ids):
                    ref,expected=oracle(w,ids[:pos+1],eps,base,True);actual={}
                    def observe(p,l,n,value):
                        if n!='attention_domain':require(p==pos and (l,n) not in actual,'stage index');actual[l,n]=value
                    got=d.step(tok,stage_sink=observe);want=ref[-1]
                    row['max_logit_abs']=max(row['max_logit_abs'],float(np.max(abs(got-want))))
                    row['top3_exact'] &= bool(np.array_equal(np.argsort(-got,kind='stable')[:3],np.argsort(-want,kind='stable')[:3]))
                    require(set(actual)==set(expected),'stage coverage mismatch')
                    for key,v in actual.items():
                        ev=expected[key];require(v.shape==ev.shape and np.isfinite(v).all(),'stage shape/finite')
                        delta=float(np.max(abs(v-ev)));row['stage_records']+=1;row['stage_values']+=v.size;row['max_stage_abs']=max(row['max_stage_abs'],delta)
                        if delta>=TOL:row['stage_failures'].append([pos,*key,delta])
                require(d.position==len(ids),'KV count')
            require(d.k is None and d.v is None,'KV lifetime')
            row['pass']=row['max_logit_abs']<TOL and row['max_stage_abs']<TOL and row['top3_exact'];result['graph'].append(row)
    profile=sp.Profile(a.private_profile,'default');profile.create();loaded=sp.load(profile,a.brain,BRAIN)
    for i,(prompt,ids) in enumerate(cases):
        selected=[];emitted=[];pieces=[];prefix=list(ids);stop='TOKEN_LIMIT';pending=b''
        for _ in range(8):
            ref,_=oracle(w,prefix,eps,base);t=int(np.argmax(ref[-1]));selected.append(t)
            item=native_pieces[t];raw=bytes.fromhex(item['raw_hex'])
            if item['eog']:stop='EOS';break
            if item['attr'] not in (4,32):stop='UNSUPPORTED_SPECIAL';break
            if item['attr']==32:
                pending+=raw
                try:piece=pending.decode('utf-8')
                except UnicodeDecodeError as e:
                    if e.reason=='unexpected end of data' and len(pending)<4:prefix.append(t);continue
                    stop='UNSUPPORTED_PIECE';break
                pending=b''
            else:
                if pending:stop='UNSUPPORTED_PIECE';break
                piece=raw.decode('utf-8')
            if not piece or any(not 32<=ord(c)<=126 for c in piece):stop='UNSUPPORTED_PIECE';break
            emitted.append(t);pieces.append(piece);prefix.append(t)
        if pending and stop=='TOKEN_LIMIT':stop='UNSUPPORTED_PIECE'
        v=sp.run(profile,a.brain,BRAIN,prompt,8,expected_profile=loaded['receipt']['profile_digest']);g=v['result'];rc=v['receipt']
        row=dict(case=i,selected_count=len(g['selected_ids']),emitted_count=len(g['generated_ids']),stop_reason=g['stop_reason'],selected_exact=g['selected_ids']==selected,kv_evaluated=rc['evaluated_count'],receipt_exact=rc['brain_sha256']==BRAIN and rc['evaluated_count']==g['kv_positions'] and rc['selected_count']==len(g['selected_ids']) and rc['emitted_count']==len(g['generated_ids']))
        row['emission_exact']=g['generated_ids']==emitted and g['text']==''.join(pieces) and g['stop_reason']==stop
        row['pass']=row['selected_exact'] and row['receipt_exact'] and row['emission_exact'];result['generation'].append(row)
    v=sp.run(profile,a.brain,BRAIN,PROMPTS[0],8,cancel=lambda:True,expected_profile=loaded['receipt']['profile_digest'])
    result['cancel_before_forward']=v['status']=='CANCELLED' and v['receipt']['evaluated_count']==0
    result['source_unchanged']=digest(a.source)==SOURCE;result['brain_unchanged']=digest(a.brain)==BRAIN
    result['elapsed_seconds']=round(time.monotonic()-t0,3)
    print(json.dumps(result,sort_keys=True,indent=2))
if __name__=='__main__':main()
