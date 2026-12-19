"""Focus on observed KQ discrepancy and real cancellation/context lifecycle.
No formal evaluator or hidden cases, no change to threshold or runtime.
"""
import argparse,json,math
from pathlib import Path
import numpy as np
import llama_decoder as ld, studio_product as sp
from internal_differential import BRAIN, PROMPTS, digest, require, TOL
def main():
    p=argparse.ArgumentParser();p.add_argument('brain',type=Path);p.add_argument('profile',type=Path);a=p.parse_args()
    require(digest(a.brain)==BRAIN,'brain SHA')
    # Revisit only the failing C15 route, since C17 had identical discrepancies.
    prior=json.load(open(Path(__file__).parent/'result.json'))
    failures=[x['stage_failures'] for x in prior['graph'] if x['case']==2 and x['route']=='C15'][0]
    target={(z[0],z[1],z[2]):z[3] for z in failures};seen=[]
    with ld.Decoder(a.brain,BRAIN) as d:
        ids=d.tokenizer.encode(PROMPTS[2])
        for pos,t in enumerate(ids[:max(z[0] for z in failures)+1]):
            def observe(p,l,n,v):
                if (p,l,n) not in target:return
                h=int(n.split(':')[1]);q=actual[l,'q_rope'][h].astype(np.float64);k=d.k[l,:p+1,h//2].astype(np.float64)
                direct=k@q
                seen.append(dict(position=p,layer=l,head=h,full_prefix_delta=target[p,l,n],same_operand_dot_delta=float(np.max(abs(v-direct))),max_abs_score=float(np.max(abs(v)))))
            actual={}
            def record(p,l,n,v):
                if n=='q_rope':actual[l,n]=v
                observe(p,l,n,v)
            d.step(t,stage_sink=record)
    require(len(seen)==len(target),'targeted scope')
    profile=sp.Profile(a.profile,'default');loaded=sp.load(profile,a.brain,BRAIN);expected=loaded['receipt']['profile_digest'];pieces=[]
    v=sp.run(profile,a.brain,BRAIN,PROMPTS[0],8,cancel=lambda:len(pieces)>=2,on_token=lambda e:pieces.append(e),expected_profile=expected)
    g=v['result'];rc=v['receipt']
    cancel=dict(status=v['status'],selected=rc['selected_count'],emitted=rc['emitted_count'],evaluated=rc['evaluated_count'],stream_events=len(pieces),pass_=v['status']=='CANCELLED' and len(pieces)==2 and rc['selected_count']==2 and rc['emitted_count']==2 and rc['evaluated_count']==len(g['prompt_ids'])+1)
    # Construct exact context-full supported prompt; no forward expected.
    with ld.Decoder(a.brain,BRAIN) as d:
        text=next((' '.join(['a']*n) for n in range(1,129) if len(d.tokenizer.encode(' '.join(['a']*n)))==128),None)
    context={'available':text is not None}
    if text:
        v=sp.run(profile,a.brain,BRAIN,text,1,expected_profile=expected);g=v['result'];rc=v['receipt']
        context.update(stop=g['stop_reason'],tokens=len(g['prompt_ids']),selected=rc['selected_count'],evaluated=rc['evaluated_count'],pass_=g['stop_reason']=='CONTEXT_LIMIT' and rc['evaluated_count']==0 and rc['selected_count']==0)
    print(json.dumps(dict(scope='INTERNAL_FOCUSED_NOT_CERTIFIED',kq=seen,same_operand_max=max(z['same_operand_dot_delta'] for z in seen),same_operand_all_under_threshold=all(z['same_operand_dot_delta']<TOL for z in seen),cancel_midstream=cancel,context_full=context,brain_unchanged=digest(a.brain)==BRAIN),indent=2,sort_keys=True))
if __name__=='__main__':main()
