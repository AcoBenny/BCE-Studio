"""New comparison of existing native trace to historical independent F64 oracle.
No native replay; original GGUF remains local read-only. Aggregate result only.
"""
import json,sys
from pathlib import Path
import numpy as np
import brain_container as bc,gguf_inspector as gg
from internal_differential import oracle
from numeric_experiment import sha,load_trace,req,error,SOURCE,TOL
def main():
    source=Path(sys.argv[1]);trace=Path(sys.argv[2]);req(sha(source)==SOURCE,'source identity')
    ids,att,log=load_trace(trace);w={}
    with bc.opened(source) as f:
        ident=gg._file_identity(f);r=gg._parse(f,1185376);req(len(r['tensors'])==48,'inventory')
        for t in r['tensors']:
            req(t['type_id']==0,'F32 source')
            f.seek(t['file_offset']);raw=bc.exact(f,t['bytes'])
            w[t['name']]=np.frombuffer(raw,'<f4').astype(np.float64).reshape(tuple(reversed(t['dimensions'])))
        bc.stable(source,f,ident)
    kq64=[];kq32=[];logerr=[];top=True
    for pos in range(len(ids)):
        v,s=oracle(w,ids[:pos+1],9.999999747378752e-6,10000.0,True)
        logerr.append(error(v[-1],log[pos]));top &= bool(np.array_equal(np.argsort(-v[-1],kind='stable')[:3],np.argsort(-log[pos],kind='stable')[:3]))
        for l in range(5):
            for h in range(8):
                x=s[l,f'kq:{h}'];y=att[pos,l][h]
                kq64.append(error(x,y));kq32.append(error(x.astype(np.float32),y))
    req(len(kq64)==400 and len(logerr)==10 and sha(source)==SOURCE,'coverage/source')
    print(json.dumps(dict(scope='INTERNAL_EXISTING_NATIVE_VS_F64_FULL_PREFIX_ORACLE',source_sha256=SOURCE,native_trace_sha256=sha(trace),tolerance=TOL,positions=10,kq_head_records=400,kq_values=2200,native_vs_f64_max=max(kq64),native_vs_f64_fail_records=sum(x>=TOL for x in kq64),native_vs_f64_rounded_f32_max=max(kq32),native_vs_f64_rounded_f32_fail_records=sum(x>=TOL for x in kq32),logit_max=max(logerr),top3_exact=top,native_reexecutions=0,original_unchanged=True),indent=2))
if __name__=='__main__':main()
