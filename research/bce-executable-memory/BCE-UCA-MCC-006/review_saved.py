"""Posthoc MCC-006 array-only evidence review; no model, downloads or writes."""
import hashlib,io,itertools,json,sys,zipfile
from pathlib import Path
import numpy as np
# Extract exact neural.py from MCC-006/evidence.zip alongside this script.
import neural as n
p=Path(sys.argv[1])
assert n.filehash(p)=='d0386799561f006f10059dbe4c5ce1a75169c55fcaf2adac103aa641b9009a17'
with zipfile.ZipFile(p) as z:
    assert z.testzip() is None
    r=json.loads(z.read('diagnostic/receipt.json'))
    rows=json.loads(z.read('diagnostic/probes.json'))
    v=json.loads(z.read('verification.json'))
    assert n.validate(rows)==r['protocol']
    assert hashlib.sha256(z.read('model-manifest.json')).hexdigest()=='0f73ad78ad347f5d1240c5ab8e3692ecc61bcda3e8ceb969b9dd77e6d3bb79b4'
    for k,h in v['artifact_hashes'].items():
        assert hashlib.sha256(z.read('diagnostic/'+k)).hexdigest()==h
    with np.load(io.BytesIO(z.read('diagnostic/features.npz')),allow_pickle=False) as a:
        f={k.replace('layer_','layer:'):a[k] for k in a.files}
assert all(np.isfinite(x).all() for x in f.values())
metrics,sel,models,scores=n.assess(rows,f)
assert metrics==r['probe_metrics'] and sel==r['selected_layer']
assert np.allclose(models[sel][0],r['selected_fit_direction'],atol=1e-6)
assert np.isclose(models[sel][1],r['threshold']) and np.isclose(models[sel][2],r['fit_amplitude'])
assert np.array_equal(f['lexical'],np.array([n.lexical(x['prompt']) for x in rows]))
y=np.array([x['oracle'] for x in rows]);ph=np.array([x['phase'] for x in rows]);fit=ph=='fit';val=ph=='validation';fi=np.where(fit)[0]
rr={x['id']:x for x in rows};e=r['interventions']
assert len(e)==32 and set(x['id'] for x in e)==set(x['id'] for x in rows if x['phase']=='test')
assert all(x['base']==r['output_margins'][x['id']]==x['no_op']==x['restored'] for x in e)
d=np.array([x['plus']-x['minus'] for x in e]);rd=np.array([x['random_plus']-x['random_minus'] for x in e]);ey=np.array([rr[x['id']]['oracle'] for x in e])
def trial(groups,flips):
    yy=y.copy()
    for flip,g in zip(flips,groups):
        if flip:yy[g]=~yy[g]
    mm={}
    for k in ('layer:0','layer:15','layer:28'):
        x=f[k].astype('float64');dd,b,_=n.direction(x[fit],yy[fit]);m=x@dd-b
        vc=int(sum(((m>0)==y)&(m!=0)&val))
        pc=n.pair_report(rows,dict(zip([x['id'] for x in rows],m)))['test']['correct']
        mm[k]=(vc,pc)
    chosen=max(mm,key=lambda k:(mm[k][0],-int(k.split(':')[1])))
    return mm[chosen][1],mm['layer:15'][1],mm['layer:28'][1]
pairgroups=[np.array([i for i in fi if rows[i]['pair']==p]) for p in sorted({rows[i]['pair'] for i in fi})]
rng=np.random.default_rng(31057)
pairnull=np.array([trial(pairgroups,[rng.integers(2) for g in pairgroups]) for _ in range(256)])
subjects=[np.array([i for i in fi if rows[i]['subject']==s]) for s in sorted({rows[i]['subject'] for i in fi})]
subnull=np.array([trial(subjects,flips) for flips in itertools.product((False,True),repeat=len(subjects))])
print(n.canon({'scope':'posthoc_diagnostic_only','selected':sel,'metrics':metrics,'raw_array_bytes':sum(x.nbytes for x in f.values()),'effects':{'mean':float(d.mean()),'min':float(d.min()),'max':float(d.max()),'true':float(d[ey].mean()),'false':float(d[~ey].mean()),'truth_signed':float(np.mean(d*np.where(ey,1,-1))),'random_mean':float(rd.mean()),'all_positive':all(x[k]>0 for x in e for k in ('base','plus','minus','random_plus','random_minus','no_op','restored'))},'output_pairs':{k:n.pair_report([rr[x['id']] for x in e],{x['id']:x[k] for x in e})['test'] for k in ('base','plus','minus','random_plus','random_minus')},'pair_flip_control':{'trials':len(pairnull),'mean':pairnull.mean(0).tolist(),'ge14':(pairnull>=14).sum(0).tolist(),'max':pairnull.max(0).tolist()},'subject_flip_control':{'trials':len(subnull),'mean':subnull.mean(0).tolist(),'ge14':(subnull>=14).sum(0).tolist(),'max':subnull.max(0).tolist()},'admitted_cells':0}))
