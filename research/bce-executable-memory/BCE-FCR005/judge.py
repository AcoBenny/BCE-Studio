"""Arithmetic via original matrix paths. No compiler, codec or generator imports."""
from common import worker, check, sha
from verifier import affine, one, idx, source_output
import itertools


def reference(s,o):
    c = s['core']
    names = [source_output(c,i) for i in range(8)]
    check(sorted(names)==sorted(o['outputs']) and names[c['initial']]==o['outputs'][o['initial']],'map')
    check(o['alphabet']==c['alphabet'] and o['outputs']==c['outputs']==o['output_map'],'interface')
    def gates(i,j):
        x = one(8,i)+one(4,j)
        if s['schema']!='POST':
            x = [max(0,v) for v in affine(s.get('left',s.get('matrix')),[0]*12,x)]
        return [max(0,v) for v in affine(c['gate_weights'],c['gate_bias'],x)]
    def down(h):
        z = affine(c['transition_weights'],c['transition_bias'],h)
        if s['schema']!='PRE':
            z = affine(s.get('right',s.get('matrix')),[0]*8,[max(0,v) for v in z+[-x for x in z]])
        return z
    labels = [o['outputs'].index(x) for x in names]
    rows = []
    for i,j in itertools.product(range(8),range(4)):
        h = gates(i,j)
        dead = [k for k in range(len(h)) if not any(r[k] for r in c['transition_weights'])]
        placebo = h.copy()
        placebo[dead[0]]+=1
        knock = [v if k in dead else 0 for k,v in enumerate(h)]
        rescue = [knock[k] if k in dead else v for k,v in enumerate(h)]
        donor = (i+1)%8
        clean = labels.index(o['transition'][labels[i]][j])
        alt = labels.index(o['transition'][labels[donor]][j])
        vectors = [down(v) for v in (h,knock,rescue,placebo,gates(donor,j))]
        check(alt!=clean and vectors==[one(8,clean),[0]*8,one(8,clean),one(8,clean),one(8,alt)],'causal')
        rows.append([i,j,idx(vectors[0]),alt])
    reached = {o['initial']}
    for _ in range(8):
        reached |= {v for i in reached for v in o['transition'][i]}
    check(len(reached)==8,'reachability')
    return sha(rows)


def score(p):
    o,s,r = p['oracle'],p['source'],p['report']
    check(sha(s)==r['binding'] and sha(r)==p['frozen'],'frozen binding')
    causal = reference(s,o)
    def truth(w):
        q = o['initial']
        for j in w:
            q = o['transition'][q][j]
        return q
    gold = bytes(truth(w) for k in range(6) for w in itertools.product(range(4),repeat=k))
    replay = p['replay']
    check(set(replay)==set(r['programs'])=={'T','P','cold','warm','dictionary','composition'},'arms')
    timings = {}
    for arm,(q,t,h,decode,play) in replay.items():
        check(q==o['initial'] and t==o['transition'] and bytes.fromhex(h)==gold,'mismatch')
        timings[arm] = [decode,play]
    return dict(causal=causal,truth=sha(gold.hex()),timings=timings,words=len(gold),long=len(gold[85:]))

if __name__=='__main__':
    worker(score)
