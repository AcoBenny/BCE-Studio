"""Posthoc restricted factual score distillation, not admitted LLM conversion."""
import collections, json, math, sys, zipfile, hashlib, time, tracemalloc, resource
from pathlib import Path
from experiment import label_groups

def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def run(path):
    with zipfile.ZipFile(path) as z:
        rows=json.loads(z.read('fixtures.json'));a=json.loads(z.read('acquisition.json'));h=json.loads(z.read('heldout.json'))
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()=='2ea1c201da3369b8fdecb58019e9fb04ec5da8c052c5ee9b69513c2f0f1c0ad0'
    facts=[r for r in rows if r['task']=='fact'];labels=sorted(k.lower() for k in a[facts[0]['id']]['candidate_scores']);groups=label_groups(labels);by=collections.defaultdict(list)
    for r in facts:
        if r['phase']=='test':continue
        scores={k.lower():v for k,v in a[r['id']]['candidate_scores'].items()};mx=max(scores.values());p=[math.exp(scores[x]-mx) for x in labels];s=sum(p);by[r['country']].append([v/s for v in p])
    # No oracle or heldout used to construct either artifact.
    full={k:[round(sum(v[i] for v in vs)/len(vs)*255) for i in range(len(labels))] for k,vs in by.items()}
    micro={k:[[sum(p[i] for i,x in enumerate(labels) if g[x]==b) for b in range(4)] for g in groups] for k,p in full.items()}
    # Exact per-row full mass is quantized once, then bins derived; all representations include label dictionary.
    # Four group codes are explicit metadata, not free external knowledge.
    single={k:labels[max(range(len(labels)),key=lambda i:p[i])] for k,p in full.items()}
    arts={'table':{'values':single},'full':{'labels':labels,'values':full},'micro':{'labels':labels,'groups':groups,'values':micro}}
    test=[r for r in facts if r['phase']=='test'];results={}
    for name,obj in arts.items():
        blob=canon(obj); obj=json.loads(blob); start=time.perf_counter();tracemalloc.start(); pred=[];work=0
        for r in test:
            vals=obj['values'].get(r['country']);ans=None
            if vals is not None:
                if name=='table':ans=vals;work+=1
                elif name=='full':ans=labels[max(range(len(labels)),key=lambda i:vals[i])];work+=len(labels)
                else:
                    scores=[sum(math.log(max(vals[j][g[x]],1e-12)) for j,g in enumerate(obj['groups'])) for x in labels];ans=labels[max(range(len(labels)),key=lambda i:scores[i])];work+=len(labels)*len(groups)
            pred.append(ans)
        _,peak=tracemalloc.get_traced_memory();tracemalloc.stop(); covered=[(x,r) for x,r in zip(pred,test) if x is not None];results[name]={'bytes':len(blob),'coverage':len(covered),'correct':sum(x==r['oracle'] for x,r in covered),'teacher_fidelity':sum(x==h[r['id']]['restricted'] for x,r in covered),'unknown_abstain':sum(x is None for x in pred),'work':work,'peak_python_alloc_bytes':peak,'seconds':time.perf_counter()-start,'artifact_sha':hashlib.sha256(blob).hexdigest()}
    return {'scope':'posthoc restricted score replay; no new model execution; no admission','test':len(test),'seen_subjects':len(by),'results':results,'peak_process_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
if __name__=='__main__':print(json.dumps(run(sys.argv[1]),sort_keys=True,indent=2))
