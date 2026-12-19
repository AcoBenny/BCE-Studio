"""Private F32 comparison for the one previously failing public case; no O2/O3."""
import argparse,hashlib,json,math,os,subprocess
from pathlib import Path
import numpy as np
import brain_container as bc,gguf_inspector as gg,llama_decoder as ld
from operation_report import runtime_digest
SOURCE='047bf46455a544931cff6fef14d7910154c56afbc23ab1c5e56a72e69912c04b'
BRAIN='2d11b4f9070fd2ab0093015424e5c745b3988a066e5143ae214509c1d1ac0875'
TOL=2e-5
def require(v,why):
    if not v:raise ValueError(why)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def values(s,n):
    x=np.frombuffer(bytes.fromhex(s),'<f4');require(len(x)==n and np.isfinite(x).all(),'native float shape/finite');return x
def main():
    p=argparse.ArgumentParser()
    for n in ('source','brain','binary','receipt'):p.add_argument(n,type=Path)
    a=p.parse_args();r=json.loads(a.receipt.read_text())
    require(r['status']=='INTERNAL_BUILD_ONLY_NOT_CERTIFIED' and r['source']['revision']=='77d428cd108ce44220489bd8539ee296d18db498' and r['source']['tree']=='77fafbee7b31b49223201f9213ffdfabcda47faf','build identity')
    require(digest(a.binary)==r['binary_sha256'] and digest(a.source)==SOURCE and digest(a.brain)==BRAIN,'hash')
    with bc.opened(a.source) as f:
        ident=gg._file_identity(f)
        cp=subprocess.run([str(a.binary.resolve()),'--internal-source-fd',str(f.fileno())],pass_fds=(f.fileno(),),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
        bc.stable(a.source,f,ident)
    # Private trace files retained, no raw activations/logits uploaded.
    a.binary.with_name('native-private.jsonl').write_bytes(cp.stdout);a.binary.with_name('native-private.stderr').write_bytes(cp.stderr)
    require(cp.returncode==0,'native process refused: '+cp.stderr.decode(errors='replace').splitlines()[-1])
    require(len(cp.stdout)<1024**2,'bounded capture')
    rows=[json.loads(x) for x in cp.stdout.splitlines()];require(len(rows)==62 and rows[0]['event']=='header' and rows[-1]=={'event':'end','status':'INTERNAL_NOT_CERTIFIED'},'trace structure')
    head=rows[0];ids=head['ids'];require(head['status']=='INTERNAL_NOT_CERTIFIED' and head['physical_context']==256 and len(ids)==10,'case header')
    att={};log={};slot_prefix=[]
    for row in rows[1:-1]:
        pos=row['pos'];require(type(pos) is int and 0<=pos<10,'position')
        if row['event']=='kq':
            layer=row['layer'];require(type(layer) is int and 0<=layer<5 and (pos,layer) not in att,'layer/duplicate')
            slots=row['slots'];require(len(slots)==pos+1 and len(set(slots))==len(slots) and all(0<=s<256 for s in slots),'slots')
            if len(slot_prefix)==pos:slot_prefix.append(slots)
            require(slot_prefix[pos]==slots and (pos==0 or slots[:-1]==slot_prefix[pos-1]),'slot sequence')
            att[pos,layer]=values(row['f32le'],8*(pos+1)).reshape(8,pos+1)
        elif row['event']=='logits':
            require(pos not in log,'duplicate logits');v=values(row['f32le'],512);require(row['top3']==np.argsort(-v,kind='stable')[:3].tolist(),'native ranking');log[pos]=v
        else:raise ValueError('unknown event')
    require(len(att)==50 and len(log)==10,'coverage')
    result=dict(scope='INTERNAL_REAL_NATIVE_F32_NOT_CERTIFIED',binary_sha256=r['binary_sha256'],runtime_digest=runtime_digest(),source_sha256=SOURCE,brain_sha256=BRAIN,tolerance=TOL,logit_values=5120,kq_values=2200,kq_head_records=400,top3_exact=True,max_logit_abs=0.,max_kq_abs=0.,kq_over_threshold=[],logits_over_threshold=[])
    with ld.Decoder(a.brain,BRAIN) as d:
        require(d.tokenizer.encode('A cat @ home')==ids,'tokenizer parity')
        for pos,token in enumerate(ids):
            def observe(p,l,name,v):
                if not name.startswith('kq:'):return
                h=int(name.split(':')[1]);delta=float(np.max(abs(v.astype(np.float64)-att[p,l][h].astype(np.float64))));result['max_kq_abs']=max(result['max_kq_abs'],delta)
                if delta>=TOL:result['kq_over_threshold'].append([p,l,h,delta])
            got=d.step(token,stage_sink=observe);delta=float(np.max(abs(got.astype(np.float64)-log[pos].astype(np.float64))));result['max_logit_abs']=max(result['max_logit_abs'],delta)
            if delta>=TOL:result['logits_over_threshold'].append([pos,delta])
            result['top3_exact'] &= bool(np.array_equal(np.argsort(-got,kind='stable')[:3],np.argsort(-log[pos],kind='stable')[:3]))
        require(d.position==10,'BCE KV positions')
    result['kv_released']=d.k is None and d.v is None;result['pass']=not result['kq_over_threshold'] and not result['logits_over_threshold'] and result['top3_exact'];result['source_unchanged']=digest(a.source)==SOURCE;result['brain_unchanged']=digest(a.brain)==BRAIN
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
