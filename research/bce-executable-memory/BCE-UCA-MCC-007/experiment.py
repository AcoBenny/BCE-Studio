"""Posthoc distillation from archived real activations; no model inference."""
import hashlib,io,json,sys,time,zipfile,resource
from pathlib import Path
import numpy as np
from recognizer import Candidate,Query,keys,canon,SOURCE,MODES

def digest(b):return hashlib.sha256(b).hexdigest()
def report(rows,pairs,score):
    out={}
    for ph in ('fit','validation','test'):
        a=[i for i,p in enumerate(pairs) if p[0]==ph];s=np.asarray(score)[a];t=np.array([pairs[i][4] for i in a]);ref=np.array([pairs[i][5] for i in a]);valid=np.abs(s)>1e-10
        out[ph]={'n':len(a),'covered':int(valid.sum()),'truth':int(sum(valid&(np.sign(s)==t))),'fidelity':int(sum(valid&(np.sign(s)==np.sign(ref)))),'ties':int(sum(~valid))}
    return out

def main(path,out):
    start=time.perf_counter();out=Path(out);out.mkdir(exist_ok=True)
    raw=Path(path).read_bytes();assert digest(raw)==SOURCE
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None
        rows=json.loads(z.read('diagnostic/probes.json'));r=json.loads(z.read('diagnostic/receipt.json'))
        assert digest(z.read('diagnostic/probes.json'))==r['protocol']=='3b2728d247ce2dc5d1b5b917fe69afb2073150f523b349ade149e51f3c30e9d2'
        with np.load(io.BytesIO(z.read('diagnostic/features.npz')),allow_pickle=False) as a:x=a['layer_28'].astype(float);other=a['layer_15'].astype(float)
    assert r['selected_layer']=='layer:28' and r['admitted_cells']==0
    d=np.array(r['selected_fit_direction']);margin=x@d-r['threshold'];assert np.isfinite(margin).all()
    pairs=[];delta=[];secondary=[];output=[]
    for key in sorted({a['pair'] for a in rows}):
        i,j=sorted([k for k,a in enumerate(rows) if a['pair']==key],key=lambda k:rows[k]['id'].split(':')[-1]);a,b=rows[i],rows[j];assert a['subject']==b['subject'] and a['oracle']!=b['oracle']
        pairs.append((a['phase'],a['subject'],a['id'].split(':')[-1],b['id'].split(':')[-1],1 if a['oracle'] else -1,margin[i]-margin[j]));delta.append(x[i]-x[j]);secondary.append(other[i]-other[j]);output.append(r['output_margins'][a['id']]-r['output_margins'][b['id']])
    fit=np.array([p[0]=='fit' for p in pairs]);val=np.array([p[0]=='validation' for p in pairs]);test=np.array([p[0]=='test' for p in pairs]);target=np.array([p[5] for p in pairs]);truth=np.array([p[4] for p in pairs]);D=np.array(delta);S=np.array(secondary)
    # Fit-only probe: paired differences remove a shared additive offset exactly.
    v=(S[fit]*truth[fit,None]).mean(0);v/=np.linalg.norm(v);alt=S@v
    # Subject centering cancels in pair differences. Remove additive template direction estimated from fit subject means only.
    fx=x[[a['phase']=='fit' for a in rows]];fr=[a for a in rows if a['phase']=='fit'];nuisance=np.mean([fx[i] for i,a in enumerate(fr) if ':0:' in a['id']],0)-np.mean([fx[i] for i,a in enumerate(fr) if ':1:' in a['id']],0);nuisance/=np.linalg.norm(nuisance);res=d-nuisance*(d@nuisance)
    results={'teacher28':report(rows,pairs,target),'teacher15':report(rows,pairs,alt),'output':report(rows,pairs,output),'template_residual28':report(rows,pairs,D@res)}
    candidates=[];models={};train_begin=time.perf_counter()
    for mode in MODES:
        # Typed input features and interactions. Vocabulary from fit only.
        vocab=sorted({k for p in pairs if p[0]=='fit' for c in p[2:4] for k in keys(p[1],c,mode)})
        slots={k:i for i,k in enumerate(vocab)};A=np.zeros((len(pairs),len(vocab)))
        for i,p in enumerate(pairs):
            for sign,c in ((1,p[2]),(-1,p[3])):
                for k in keys(p[1],c,mode):
                    if k in slots:A[i,slots[k]]+=sign
        for label,y in [('teacher',target),('output_control',np.array(output)),('oracle_control',truth)]:
            for lam in (0.1,1.,10.):
                # Dual ridge, no test refit, no test vocabulary.
                F=A[fit];w=F.T@np.linalg.solve(F@F.T+lam*np.eye(sum(fit)),y[fit]);pred=A@w
                name=f'{label}/{mode}/{lam}';m=report(rows,pairs,pred);results[name]=m
                payload={'scope':'QUARANTINED','admitted':0,'source':SOURCE,'mode':mode,'weights':{k:float(v) for k,v in zip(vocab,w) if abs(v)>1e-12}}
                encoded=canon(payload).encode();models[name]=encoded
                metric=(int(sum((np.sign(pred[val])==np.sign(np.array(output)[val]))&(np.abs(pred[val])>1e-10))) if label=='output_control' else m['validation']['fidelity' if label=='teacher' else 'truth']);candidates.append((label,metric,-len(encoded),name))
    # Symbolic mapping fit subjects only, from neural rank (may conflict across templates).
    votes={}
    for p in pairs:
        if p[0]!='fit':continue
        winner=p[2] if p[5]>0 else p[3];votes.setdefault(p[1],set()).add(winner)
    lookup=[]
    for p in pairs:
        v=votes.get(p[1],set());lookup.append(1 if v=={p[2]} else -1 if v=={p[3]} else 0)
    results['symbolic_fit_lookup']=report(rows,pairs,lookup)
    chosen=max(c for c in candidates if c[0]=='teacher')[3];oracle_chosen=max(c for c in candidates if c[0]=='oracle_control')[3];output_chosen=max(c for c in candidates if c[0]=='output_control')[3];data=models[chosen];artifact=out/'candidate.json';artifact.write_bytes(data);h=digest(data);c=Candidate(artifact,h,True);pred=[c.score(p[1],p[2])-c.score(p[1],p[3]) for p in pairs];assert report(rows,pairs,pred)==results[chosen]
    train_seconds=time.perf_counter()-train_begin
    checks=0
    for p in pairs:
        _,s,a,b,*_=p;q=Query(c);v=q.compare(s,a,b);assert v==q.compare(s,b,a) and len(q.memo)==1;checks+=1
        assert not q.mute(s,a,b,False) and q.mute(s,a,b,True) and q.compare(s,a,b) is None;checks+=1
        assert q.restore(s,a,b,True) and q.compare(s,a,b)==v and Query(c).compare(s,a,b)==v;checks+=1
        assert c.truth(s,a) is None;checks+=1
    for flag,bad in [(False,h),(True,'0'*64)]:
        try:Candidate(artifact,bad,flag)
        except ValueError:checks+=1
        else:raise AssertionError('unsafe admission')
    for s,a in [('bad input','bird'),('wolf','unknown')]:
        try:c.score(s,a)
        except ValueError:checks+=1
        else:raise AssertionError('unsafe input')
    # Same-source layers are correlated. No independent vote multiplication.
    result={'scope':'posthoc_diagnostic_only','admitted':0,'selected':chosen,'oracle_control_selected':oracle_chosen,'output_control_selected':output_chosen,'metrics':results,'artifact_bytes':len(data),'artifact_sha256':h,'layer_agreement':{ph:int(sum((np.sign(alt)==np.sign(target))&np.array([p[0]==ph for p in pairs]))) for ph in ('fit','validation','test')},'hard_red_team_checks':checks,'fit_seconds':train_seconds,'total_seconds':time.perf_counter()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'test_inputs':[[p[1],p[2],p[3]] for p in pairs if p[0]=='test'],'test_predictions':[c.compare(p[1],p[2],p[3]) for p in pairs if p[0]=='test']}
    (out/'receipt.json').write_text(canon(result));print(canon(result))
if __name__=='__main__':main(*sys.argv[1:])
