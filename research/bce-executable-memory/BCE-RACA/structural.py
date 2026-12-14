"""RACA DEV005: bounded, persistent derived concepts and executable references.
No new fact, rule, evaluator, cache or source authority. The native session boundary
owns all exact results. A model predicts operational availability, not truth.
"""
import hashlib
import itertools
import json
import os
import tempfile
from pathlib import Path

FORMAT = 'raca-derived-v1'
MAX_BYTES = 131072
MAX_OBS = 32
DIM = 4
MASK = (1 << DIM) - 1
LABELS = ('OK', 'UNKNOWN')

def need(ok, message):
    if not ok:
        raise ValueError(message)

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                      allow_nan=False).encode('ascii')

def identity(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def observations(rows):
    need(type(rows) is list and 0 < len(rows) <= MAX_OBS, 'Observation count')
    result = {}
    for mask, label in rows:
        need(type(mask) is int and 0 <= mask <= MASK and label in LABELS, 'Observation domain')
        need(mask not in result or result[mask] == label, 'Inconsistent feature abstraction')
        result[mask] = label
    return sorted(result.items())

def learn(rows):
    """Generalize a majority default; learn explicit minority exceptions.
    Candidate patterns are finite typed feature masks. Greedy pure cover, not
    universal induction; a more specific pattern is preferred only on tie.
    """
    data = observations(rows)
    default = max(LABELS, key=lambda x: (sum(y == x for _, y in data), x == 'UNKNOWN'))
    opposite = next(x for x in LABELS if x != default)
    remaining = {m for m, y in data if y == opposite}
    rules, work = [], 0
    candidates = []
    for care in range(MASK+1):
        for bits in range(MASK+1):
            if bits & ~care:
                continue
            hits = set()
            valid = True
            for m, y in data:
                work += 1
                if m & care == bits:
                    if y != opposite:
                        valid = False
                    else:
                        hits.add(m)
            if valid and hits:
                candidates.append((care,bits,hits))
    while remaining:
        scored = []
        for care,bits,hits in candidates:
            work += 1
            gain = len(hits & remaining)
            if gain:
                scored.append((-gain,care.bit_count(),care,bits,hits))
        need(bool(scored), 'Uncovered observation')
        _,_,care,bits,hits = min(scored,key=lambda x:x[:4])
        rules.append({'care':care,'bits':bits,'label':opposite})
        remaining -= hits
    model = {'default':default,'exceptions':rules}
    need(all(predict(model,m)[0]==y for m,y in data),'Lost observed example')
    return model, work

def predict(model, mask):
    need(type(mask) is int and 0 <= mask <= MASK,'Feature domain')
    work=1
    for rule in model['exceptions']:
        work+=1
        if mask & rule['care'] == rule['bits']:
            return rule['label'],work
    return model['default'],work

def tree(rows):
    """Classical greedy CART, same observations, feature space and tie order."""
    data=observations(rows)
    work=0
    def build(group,features):
        nonlocal work
        work+=len(group)
        majority=max(LABELS,key=lambda x:(sum(y==x for _,y in group),x=='UNKNOWN'))
        if not features or all(y==majority for _,y in group):
            return {'label':majority}
        choices=[]
        for i in features:
            parts=[[r for r in group if ((r[0]>>i)&1)==b] for b in (0,1)]
            work+=len(group)*2
            if not all(parts): continue
            impurity=sum(len(p)-sum(sum(y==l for _,y in p)**2 for l in LABELS)/len(p) for p in parts)
            choices.append((impurity,i,parts))
        if not choices: return {'label':majority}
        _,i,parts=min(choices,key=lambda x:(x[0],x[1]))
        return {'feature':i,'children':[build(p,[j for j in features if j!=i]) for p in parts]}
    return build(data,list(range(DIM))),work

def tree_predict(model,mask):
    work=1
    while 'feature' in model:
        work+=1
        model=model['children'][(mask>>model['feature'])&1]
    return model['label'],work

def build_catalog(binding, training, refine, fold):
    """Content-addressed DAG: fact/refinement and rule references are leaves;
    the folded operator is a typed root referencing the exact original rules.
    This is derived metadata, not an installed macro or a second answer cache.
    """
    need(refine.get('status')=='PROVISIONAL' and refine.get('authority') is False
         and refine.get('learned') is None,'REFINE authority')
    need(fold.get('status')=='PROVISIONAL' and fold.get('authority') is False
         and fold.get('learned') is None,'FOLD authority')
    model,work=learn([(r['mask'],r['status']) for r in training])
    nodes={}
    def intern(body):
        key=identity(body)
        nodes[key]=body
        return key
    fact_refs=[intern({'kind':'fact-ref','cell':cid}) for cid in refine['sources']]
    rule_refs=[intern({'kind':'rule-ref','cell':cid}) for cid in fold['dependencies']]
    abstract=intern({'kind':'difference','children':fact_refs,'common':refine['common'],
                     'differences':refine['differences'],'predicate':refine['predicate']})
    operator=intern({'kind':'operator-ref','children':rule_refs,'candidate_id':fold['candidate_id'],
                     'predicate':fold['candidate']['head'][0],'at':fold['at']})
    concept=intern({'kind':'concept','children':[abstract,operator],'model':model})
    payload={'format':FORMAT,'binding':binding,'training':training,'nodes':nodes,
             'root':concept,'operator':operator,'authority':False}
    need(len(canonical(payload))<=MAX_BYTES,'Derived catalog cap')
    return payload,work

def persist(folder,payload):
    """Single trusted disposable writer. Immutable content-named file; no live-store path."""
    folder=Path(folder)
    need(folder.is_dir() and not folder.is_symlink() and not folder.is_junction(),'Ordinary lab folder required')
    raw=canonical(payload)
    need(len(raw)<=MAX_BYTES,'Catalog cap')
    path=folder/(identity(payload)+'.json')
    if path.exists():
        need(path.is_file() and not path.is_symlink() and path.read_bytes()==raw,'Catalog collision')
        return path
    fd,temp=tempfile.mkstemp(prefix='raca-',suffix='.tmp',dir=folder)
    try:
        with os.fdopen(fd,'wb') as stream:
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        os.replace(temp,path)
    finally:
        if os.path.exists(temp): os.unlink(temp)
    need(path.read_bytes()==raw,'Catalog readback')
    return path

def read_catalog(path,binding):
    path=Path(path)
    need(path.is_file() and not path.is_symlink() and not path.is_junction()
         and path.stat().st_size<=MAX_BYTES,'Catalog file cap/type')
    raw=path.read_bytes()
    need(len(raw)<=MAX_BYTES,'Catalog cap')
    payload=json.loads(raw)
    need(canonical(payload)==raw and path.name==identity(payload)+'.json','Catalog integrity')
    need(payload.get('format')==FORMAT and payload.get('authority') is False
         and payload.get('binding')==binding,'Stale or incompatible catalog')
    return payload

def restore_catalog(path,binding,training,refine,fold):
    """Rebuild from newly verified native observations/previews; never trust a
    self-authored hash, a copied label, a forged node or an expired revision."""
    payload=read_catalog(path,binding)
    expected,work=build_catalog(binding,training,refine,fold)
    need(payload==expected,'Catalog does not match verified reconstruction')
    return expected,work

def instantiate(catalog,symbol,entity,mask):
    """Resolve the typed symbol into a native goal, with a provisional prediction.
    The caller MUST execute and verify MATCH; no output value is inferred here."""
    need(catalog['authority'] is False and symbol==catalog['operator'],'Unknown operator symbol')
    node=catalog['nodes'][symbol]
    need(node['kind']=='operator-ref' and identity(node)==symbol,'Operator identity')
    model=catalog['nodes'][catalog['root']]['model']
    label,work=predict(model,mask)
    return {'goal':[node['predicate'],entity,'?v'],'prediction':label,
            'prediction_work':work,'authority':False,'status':'PROVISIONAL'}
