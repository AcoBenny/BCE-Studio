"""Independent implementation (same author), no import of compiler/runtime."""
import hashlib,json
from fixture import oracle

def digest(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def neural(s,g,x,ablated=None):
    v=[int(i==g) for i in range(s['groups'])]+[x]
    score=s['output_bias']
    for i,(row,b,w) in enumerate(zip(s['weights'],s['bias'],s['output'])):
        if i!=ablated:score+=w*max(0,b+sum(a*z for a,z in zip(row,v)))
    return int(score>0)
def verify(s,a,h,truth_fn=oracle):
    assert digest(s)==a['source_sha256'] and digest(h)==a['evidence_sha256']
    g,m=s['groups'],s['max_x'];assert (g,m)==(a['groups'],a['max_x'])
    # Independently evaluate each ablation by a complete modified neural forward.
    acquire=[(group,x) for group in range(g) for x in range(0,m+1,2)]
    actual=[[group,x,neural(s,group,x)] for group,x in acquire]
    assert actual==h['acquisition']
    eff=[sum(neural(s,group,x,j)!=y for group,x,y in actual) for j in range(len(s['weights']))]
    assert eff==h['causal_effects']
    group_eff=[sum(neural(s,group,x,j)!=y for gg,x,y in actual if gg==group for j in range(len(s['weights']))) for group in range(g)]
    assert group_eff==h['group_effects'] and all(group_eff)
    sham=[j for j,w in enumerate(s['output']) if w==0 and any(s['bias'][j]+s['weights'][j][group]+s['weights'][j][-1]*x>0 for group,x in acquire)]
    assert sham==h['sham_indices'] and sham and all(eff[j]==0 for j in sham)
    patches={(group,x):y for group,x,y in a['patches']}
    strata={k:dict(total=0,source_truth=0,candidate_truth=0,source_agreement=0) for k in ('acquisition','validation','heldout')}
    counter=[]
    for group in range(g):
        for x in range(m+1):
            st='acquisition' if x%2==0 else 'validation' if x%4==1 else 'heldout'
            y=neural(s,group,x);truth=truth_fn(group,x);pred=patches.get((group,x),int(x>=a['thresholds'][a['group_map'][group]]))
            row=strata[st];row['total']+=1;row['source_truth']+=int(y==truth);row['candidate_truth']+=int(pred==truth);row['source_agreement']+=int(pred==y)
            if y!=truth or pred!=truth or pred!=y:counter.append(dict(group=group,x=x,split=st,source=y,candidate=pred,truth=truth))
    source_gate=all(r['source_truth']==r['total'] for r in strata.values())
    fidelity_gate=all(r['source_agreement']==r['total'] for r in strata.values())
    truth_gate=all(r['candidate_truth']==r['total'] for r in strata.values())
    status='SYNTHETIC_PROOF_PASS' if source_gate and fidelity_gate and truth_gate else 'HOLD_SOURCE_COMPETENCE' if not source_gate else 'HOLD_FIDELITY'
    return dict(status=status,strata=strata,source_gate=source_gate,fidelity_gate=fidelity_gate,truth_gate=truth_gate,
                causal_ablation_checks=len(acquire)*len(eff),sham_indices=sham,causal_effects=eff,counterexamples=counter,admitted_real_cells=0)
