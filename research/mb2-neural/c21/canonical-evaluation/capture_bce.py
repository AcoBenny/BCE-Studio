"""Private canonical BCE capture, bound to C21 freeze; never self-certifies."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'reference-capture'))
sys.path.insert(0,str(HERE.parents[2]/'bce-executable-memory'/'BCE-FCR015'))
import compare_capture as c
import evaluator_launch as gate
import numpy as np
from llama_decoder import Decoder
from model_inventory import from_brain
from operation_report import runtime_digest
from neural_generation import generate

SCHEMA='BCE21_CANONICAL_V1'
BINARY='d2f4deffa834ff88edf11330d06774bfba6766614a78b80277254e3bee2530bc'
RECEIPT='a6506e77a7728285db889801079a267f2e368cba396abc5516d65d3cbaad8637'
def require(ok,why):c.need(ok,why)
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def mapping_digest():return digest(HERE/'STAGE-MAPPING.md')
def toolset_digest():
    return hashlib.sha256(''.join(digest(HERE/n) for n in ('capture_bce.py','canonical_compare.py','STAGE-MAPPING.md')).encode()).hexdigest()
def reference_identity(f):
    # Corrected Linux pair only. Windows binaries deliberately refuse real entry.
    require(f.get('binary_sha256')==BINARY and f.get('build_receipt_sha256')==RECEIPT,'corrected native V2 Linux build identity')
def freeze(f,case):
    gate.request(case);gate.validate_freeze(f,case)
    reference_identity(f)
    require(f['stage_mapping_sha256']==mapping_digest() and f.get('canonical_toolset_sha256')==toolset_digest(),'canonical freeze identity')
    require(f['bce_runtime_sha256']==runtime_digest(),'BCE runtime digest')
def packed(v):
    a=np.asarray(v,dtype='<f4');require(np.isfinite(a).all(),'nonfinite BCE capture');return a.tobytes().hex()
def eligible(raw):
    return 0<len(raw)<=256 and raw==raw.strip(b' ') and b'  ' not in raw and all(32<=x<=126 and x not in (60,62) for x in raw)
def logit(emit,p,t,v,kv):
    h=packed(v);emit('logits',pos=p,token=t,kv_max_after_batch=kv,top3=c.top(c.f32(h,512)),f32le=h)
class Writer:
    def __init__(self,f):self.f=f;self.n=0;self.size=0
    def __call__(self,event,**fields):
        line=(json.dumps(dict(event=event,**fields),sort_keys=True,allow_nan=False,separators=(',',':'))+'\n').encode()
        self.n+=1;self.size+=len(line)
        require(len(line)<=1024*1024 and self.size<=96*1024*1024 and self.n<=100000,'capture resource bound')
        self.f.write(line)
def profile(d,f):
    require(d.reader.manifest['source_sha256']==gate.SOURCE and d.reader.manifest['source_bytes']==1185376,'source identity')
    _,_,_,plan,_=from_brain(d.reader)
    require(plan is not None and plan.id==f['bce_plan_sha256'],'BCE plan identity')
    require((d.d,d.h,d.kv,d.ff,d.layers,d.context,d.tokenizer.size,d.hd)==(64,8,4,172,5,128,512,8),'model profile')
    require((d.tokenizer.bos,d.tokenizer.eos)==(1,2) and d.tokenizer.add_bos and len(d.tokenizer.byte_tokens)==256,'tokenizer profile')
def inventory(d,emit):
    total=0;require(set(d.reader.index)==set(c.roles()),'tensor identity')
    for role,ne in c.roles().items():
        t=d.reader.index[role];n=math.prod(ne)
        require(t['type_id']==0 and list(t['dimensions'])+[1]*(4-len(t['dimensions']))==ne and t['bytes']==4*n,'F32 tensor shape')
        raw=d.reader.read(role,0,4*n);lowered=d.rows(role,0,ne[1])
        require(packed(lowered)==raw.hex(),'BCE lowering vs preserved source')
        emit('tensor',role=role,ne=ne,offset=t['file_offset'],size=4*n,f32le=raw.hex(),native_raw_equal=True)
        for row in sorted({0,ne[1]//2,ne[1]-1}):
            x=(np.arange(ne[0],dtype=np.float32)%7-3)/8
            emit('row_dot',role=role,row=row,input_formula='(col%7-3)/8',f32le=packed(lowered[row]@x))
        total+=4*n
    emit('inventory_complete',count=48,payload_bytes=total)
def tokenizer(t,raw,emit):
    ok=eligible(raw)
    emit('tokenize',input_hex=raw.hex(),eligible_product_prompt=ok,with_special=t.encode(raw.decode(),add_special=True) if ok else None,without_special=t.encode(raw.decode(),add_special=False) if ok else None)
    if not ok:emit('refusal',reason='UNSUPPORTED_PROMPT')
    for i,k in enumerate(t.kinds):
        emit('piece',id=i,attr={1:4,2:1,3:8,6:32}[k],raw_hex=t.raw_piece(i).hex(),eog=i==t.eos)
def trace(d,ids,emit,enabled):
    for p,t in enumerate(ids):
        def observe(pos,layer,name,value):
            if name=='attention_domain':emit('attention_domain',pos=pos,layer=layer,**value)
            else:emit('stage',pos=pos,layer=layer,stage=name,shape=list(value.shape),f32le=packed(value))
        v=d.step(t,stage_sink=observe if enabled else None)
        require(d.position==p+1,'BCE KV count');logit(emit,p,t,v,p)
def run(path,f,case,emit):
    mode=case['mode'];sha=f['bce_brain_sha256']
    emit('header',schema=SCHEMA,mode=mode,status='NOT_CERTIFIED',case_sha256=f['case_sha256'],runtime_sha256=f['bce_runtime_sha256'],toolset_sha256=f['canonical_toolset_sha256'],brain_sha256=sha)
    if mode=='generate':
        raw=bytes.fromhex(case['input_hex'])
        if not eligible(raw):emit('refusal',reason='UNSUPPORTED_PROMPT')
        else:
            state={};selected=[];out={}
            class Observed(Decoder):
                def __enter__(self):
                    d=super().__enter__()
                    try:profile(d,f)
                    except BaseException:super().__exit__(None,None,None);raise
                    state['d']=d;return d
                def step(self,t):
                    p=self.position;v=super().step(t);logit(emit,p,t,v,p);return v
            def selection(i,t):
                require(i==len(selected),'selection schedule');selected.append(t)
            def on_token(e):out[len(selected)-1]=e['piece'].encode()
            g=generate(path,sha,raw.decode(),case['cap'],_decoder_factory=Observed,_on_selection=selection,on_token=on_token,cancel=lambda:case['cancel_at']>=0 and state['d'].position+len(selected)>=case['cancel_at'])
            require(selected==g['selected_ids'],'selected ID observer')
            for i,t in enumerate(selected):emit('selection',index=i,id=t,raw_hex=state['d'].tokenizer.raw_piece(t).hex(),emitted_hex=out.get(i,b'').hex())
            emit('generation',prompt_ids=g['prompt_ids'],selected_ids=selected,emitted_ids=g['generated_ids'],emitted_hex=g['text'].encode().hex(),stop_reason=g['stop_reason'],evaluated=g['kv_positions'],kv_positions=g['kv_positions'],unemitted_byte_count=g.get('unemitted_byte_count',0),terminal_selection_count=g.get('terminal_selection_count',0))
    elif mode=='prefix':
        # Reinitialize KV independently for each prefix, not merely slice a prior trace.
        for n in range(1,len(case['ids'])+1):
            with Decoder(path,sha) as d:
                profile(d,f);emit('prefix',length=n)
                trace(d,case['ids'][:n],emit,False)
    else:
        with Decoder(path,sha) as d:
            profile(d,f)
            if mode=='inventory':inventory(d,emit)
            elif mode=='tokenizer':tokenizer(d.tokenizer,bytes.fromhex(case['input_hex']),emit)
            else:
                emit('decoder_contract',logical_limit=d.context,eps=d.eps,rope_base=d.base,heads=d.h,kv_heads=d.kv,head_dim=d.hd,kv_dtype=str(d.k.dtype))
                trace(d,case['ids'],emit,mode=='trace')
    emit('end',status='CAPTURE_ONLY_HOLD_REFERENCE')
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('freeze','case','brain','out'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--execute',action='store_true');a=p.parse_args()
    try:
        f=gate.read_json(a.freeze);case=gate.read_json(a.case);freeze(f,case)
        require(a.execute,'execution not requested');require(sys.platform=='linux','private Linux evaluator only')
        parent=a.out.parent.stat();require(parent.st_uid==os.getuid() and parent.st_mode&0o077==0 and not a.out.parent.is_symlink(),'private output parent')
        require(not a.brain.is_symlink() and a.brain.stat().st_size<=128*1024*1024,'brain file bound')
        a.out.mkdir(mode=0o700);start=time.monotonic()
        fd=os.open(a.out/'capture.jsonl',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'wb') as out:run(a.brain,f,case,Writer(out))
        receipt=dict(status='HOLD_REFERENCE',capture_exit=0,capture_sha256=digest(a.out/'capture.jsonl'),brain_sha256=f['bce_brain_sha256'],elapsed_seconds=round(time.monotonic()-start,3),independence_certified=False)
        fd=os.open(a.out/'receipt.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w') as out:json.dump(receipt,out,sort_keys=True)
        print(json.dumps({'status':'HOLD_REFERENCE','capture_exit':0}));return 0
    except Exception as e:
        print(json.dumps({'status':'HOLD_REFERENCE','reason':type(e).__name__}));return 2
if __name__=='__main__':sys.exit(main())
