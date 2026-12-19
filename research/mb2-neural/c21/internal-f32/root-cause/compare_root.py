"""Focus on first native discrepancy, two prefix positions only; private traces."""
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
def decode(s,n):
    x=np.frombuffer(bytes.fromhex(s),'<f4');require(len(x)==n and np.isfinite(x).all(),'shape/finite');return x
def maxerr(x,y):
    return float(np.max(np.abs(np.asarray(x,dtype=np.float64)-np.asarray(y,dtype=np.float64))))
def main():
    p=argparse.ArgumentParser()
    for n in ('source','brain','binary','receipt','prior'):p.add_argument(n,type=Path)
    a=p.parse_args();r=json.loads(a.receipt.read_text())
    require(r['status']=='INTERNAL_BUILD_ONLY_NOT_CERTIFIED' and r['source']['revision']=='77d428cd108ce44220489bd8539ee296d18db498' and r['source']['tree']=='77fafbee7b31b49223201f9213ffdfabcda47faf','pin')
    require(digest(a.binary)==r['binary_sha256'] and digest(a.source)==SOURCE and digest(a.brain)==BRAIN,'hash')
    with bc.opened(a.source) as f:
        ident=gg._file_identity(f)
        cp=subprocess.run([str(a.binary.resolve()),'--internal-source-fd',str(f.fileno())],pass_fds=(f.fileno(),),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
        bc.stable(a.source,f,ident)
    a.binary.with_name('native-private.jsonl').write_bytes(cp.stdout);a.binary.with_name('native-private.stderr').write_bytes(cp.stderr)
    require(cp.returncode==0,'native refused: '+cp.stderr.decode(errors='replace').splitlines()[-1])
    require(len(cp.stdout)<1024**2,'output bound')
    rows=[json.loads(x) for x in cp.stdout.splitlines()]
    head=rows[0];require(head['event']=='header' and head['physical_context']==256 and head['status']=='INTERNAL_NOT_CERTIFIED' and rows[-1]=={'event':'end','status':'INTERNAL_NOT_CERTIFIED'},'trace structure')
    native={};ops={};kq={};logs={};slots={}
    mapping={'Qcur_raw':'q_raw','Kcur_raw':'k_raw','Vcur_raw':'v_raw','Qcur_rope':'q_rope','Kcur_rope':'k_rope'}
    for z in rows[1:-1]:
        pos=z['pos'];require(pos in (0,1),'position')
        if z['event']=='stage':
            require(z['layer'] in (0,1),'stage layer')
            name=mapping.get(z['stage'],z['stage'])
            if name=='rms_unweighted':
                require(z['ordinal'] in (1,2),'RMS ordinal')
                name='attn_rms' if z['ordinal']==1 else 'ffn_rms'
            else:require(z['ordinal']==1,'stage duplicate')
            k=(pos,z['layer'],name);require(k not in native,'duplicate');native[k]=decode(z['f32le'],math.prod(z['ne']))
        elif z['event']=='operand':
            require(z['layer']==1 and z['head']==6 and pos not in ops,'operand scope')
            ops[pos]=(decode(z['q'],8),decode(z['k'],8*(pos+1)).reshape(pos+1,8))
        elif z['event']=='kq':
            k=(pos,z['layer']);require(k not in kq and z['layer'] in range(5),'KQ scope')
            require(len(z['slots'])==pos+1 and len(set(z['slots']))==pos+1 and all(0<=s<256 for s in z['slots']),'slots')
            if pos not in slots:slots[pos]=z['slots']
            require(slots[pos]==z['slots'],'slot consistency')
            kq[k]=decode(z['f32le'],8*(pos+1)).reshape(8,pos+1)
        elif z['event']=='logits':
            require(pos not in logs,'duplicate logits');logs[pos]=decode(z['f32le'],512)
        else:raise ValueError('unknown event')
    require(len(ops)==2 and len(kq)==10 and len(logs)==2 and slots[1][:1]==slots[0],'coverage')
    required=('attn_rms','attn_norm','q_raw','k_raw','q_rope','k_rope','layer_residual')
    require(all((p,l,n) in native for p in (0,1) for l in (0,1) for n in required),'missing mapped stage: '+str([k for k in [(p,l,n) for p in (0,1) for l in (0,1) for n in required] if k not in native]))
    # Control against exact previous trace: instrumentation must not silently change numerical results.
    prior=[json.loads(x) for x in a.prior.read_text().splitlines()]
    prior_kq={(z['pos'],z['layer']):decode(z['f32le'],8*(z['pos']+1)).reshape(8,z['pos']+1) for z in prior if z['event']=='kq' and z['pos']<2}
    prior_logits={z['pos']:decode(z['f32le'],512) for z in prior if z['event']=='logits' and z['pos']<2}
    require(prior[0]['ids']==head['ids'],'prior token identity')
    prior_delta=max(maxerr(v,prior_kq[k]) for k,v in kq.items());prior_logit_delta=max(maxerr(v,prior_logits[k]) for k,v in logs.items())
    actual={};dots=[];probes=[];stage_errors=[];logit_errors=[]
    with ld.Decoder(a.brain,BRAIN) as d:
        ids=d.tokenizer.encode('A cat @ home');require(ids==head['ids'],'token IDs')
        for pos,token in enumerate(ids[:2]):
            def save(p,l,n,v):
                if isinstance(v,np.ndarray):actual[p,l,n]=v.copy()
            got=d.step(token,stage_sink=save);logit_errors.append(maxerr(got,logs[pos]))
            for l in (0,1):
                for n in sorted(n for p,q,n in native if p==pos and q==l):
                    v=actual.get((pos,l,n))
                    if v is not None:
                        require(v.size==native[pos,l,n].size,'stage shape '+n)
                        stage_errors.append(dict(position=pos,layer=l,stage=n,max_abs=maxerr(v.ravel(),native[pos,l,n])))
                # Counterfactual each operator on upstream's actual inputs (not product changes).
                x=d.rows('token_embd.weight',token,1)[0] if l==0 else native[pos,0,'layer_residual']
                wt=d.rows(f'blk.{l}.attn_norm.weight',0,1)[0]
                unweighted=[];z=ld.rms(x,wt,d.eps,unweighted_sink=unweighted.append)
                nz=native[pos,l,'attn_norm'];nq=native[pos,l,'q_raw'];nk=native[pos,l,'k_raw']
                q=d.mat(f'blk.{l}.attn_q.weight',nz);k=d.mat(f'blk.{l}.attn_k.weight',nz)
                probes.append(dict(position=pos,layer=l,rms_same_input=maxerr(unweighted[0],native[pos,l,'attn_rms']),weighted_same_input=maxerr(z,nz),weighted_multiply_same_operand=maxerr(native[pos,l,'attn_rms']*wt,nz),q_projection_same_input=maxerr(q,nq),k_projection_same_input=maxerr(k,nk),q_rope_same_input=maxerr(ld.rope(nq.reshape(8,8),pos,d.base).ravel(),native[pos,l,'q_rope']),k_rope_same_input=maxerr(ld.rope(nk.reshape(4,8),pos,d.base).ravel(),native[pos,l,'k_rope'])))
            nq,nk=ops[pos];bq=actual[pos,1,'q_rope'][6];bk=d.k[1,:pos+1,3].copy()
            # Verify actual graph operands against independently captured RoPE boundaries.
            require(np.array_equal(nq,native[pos,1,'q_rope'].reshape(8,8)[6]),'Q operand/RoPE mismatch')
            require(np.array_equal(nk,np.stack([native[j,1,'k_rope'].reshape(4,8)[3] for j in range(pos+1)])),'K operand/RoPE mismatch')
            ns=kq[pos,1][6];bs=actual[pos,1,'kq:6'];nd=nk.astype(np.float64)@nq.astype(np.float64);bd=bk.astype(np.float64)@bq.astype(np.float64)
            # Exact decomposition: score delta = input delta + accumulation residual difference.
            delta_input=bd-nd;delta_acc=(bs.astype(np.float64)-bd)-(ns.astype(np.float64)-nd)
            require(np.allclose(bs.astype(np.float64)-ns.astype(np.float64),delta_input+delta_acc,rtol=0,atol=1e-12),'decomposition')
            def sequential_f32(k,q):
                out=[]
                for row in k:
                    total=np.float32(0)
                    for x,y in zip(row,q):total=np.float32(total+np.float32(x*y))
                    out.append(total)
                return np.array(out,dtype=np.float32)
            nd_seq=sequential_f32(nk,nq)
            dots.append(dict(position=pos,native_sequential_f32_max=maxerr(ns,nd_seq),native_sequential_f32_exact=bool(np.array_equal(ns,nd_seq)),q_max_abs=maxerr(bq,nq),k_max_abs=maxerr(bk,nk),kq_max_abs=maxerr(bs,ns),bce_same_operand_f64=maxerr(bs,bd),native_same_operand_f64=maxerr(ns,nd),input_contribution=delta_input.tolist(),accumulation_contribution=delta_acc.tolist(),total_delta=(bs.astype(np.float64)-ns.astype(np.float64)).tolist(),native_same_operand_numpy_dot=maxerr(nk@nq,ns)))
    result=dict(scope='INTERNAL_FOCUSED_ROOT_CAUSE_NOT_CERTIFIED',binary_sha256=r['binary_sha256'],runtime_digest=runtime_digest(),source_sha256=SOURCE,brain_sha256=BRAIN,tolerance=TOL,positions=2,stage_records=len(stage_errors),native_prior_kq_max=prior_delta,native_prior_logit_max=prior_logit_delta,logit_max=max(logit_errors),dots=dots,stage_errors=stage_errors,same_input_probes=probes,source_unchanged=digest(a.source)==SOURCE,brain_unchanged=digest(a.brain)==BRAIN)
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
