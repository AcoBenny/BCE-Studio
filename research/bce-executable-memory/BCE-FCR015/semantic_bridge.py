"""C4 executable quarantined contrast readout over captured activations.
No text recognition, model inference, canonical truth admission or graph writes.
"""
import hashlib,json,math
from pathlib import Path
CATS=('mammal','bird','fish','insect')
TEMPLATES=('shared','shifted')
SOURCE='59b4bce1a026fe8f2e23ebaf4fb4cc49c066faa0a19af69aad3fdcc61a726f13'
MODEL='5af571cbf074e6d21a03528d2330792e532ca608f24ac70a143f6b369968ab8c'
REV='ac94f3519c88ee53e6549ef63ecdfd62a80434d9'
DIM=576
MAX_BYTES=262144
def require(ok,msg):
    if not ok:raise ValueError(msg)
def finite(v):
    try:return type(v) in (int,float) and math.isfinite(v) and abs(v)<=1e12
    except OverflowError:return False
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def read(path):
    with Path(path).open('rb') as f:b=f.read(MAX_BYTES+1)
    require(len(b)<=MAX_BYTES,'bounded JSON');return json.loads(b)
def validate(a):
    require(type(a) is dict and set(a)=={'schema','scope','source','model','revision','layer','kind','weights','scale','bias','min_score','min_gap','admitted'},'artifact fields')
    require(a['schema']=='BCE-CONTRAST-1' and a['scope']=='QUARANTINED' and type(a['admitted']) is int and a['admitted']==0,'no truth admission')
    require(a['source']==SOURCE and a['model']==MODEL and a['revision']==REV,'source identity')
    require(type(a['layer']) is int and a['layer'] in (15,28) and a['kind'] in ('dense','sparse-int8'),'operator kind')
    w=a['weights'];require(type(w) is list and 1<=len(w)<=DIM,'weight count')
    require(finite(a['scale']) and a['scale']>0,'scale')
    prev=-1
    for cell in w:
        require(type(cell) is list and len(cell)==2,'weight shape')
        i,x=cell;require(type(i) is int and prev<i<DIM and finite(x),'weight index/value');prev=i
        if a['kind']=='sparse-int8':require(type(x) is int and -127<=x<=127,'quantized weight')
    if a['kind']=='dense':require(len(w)==DIM and a['scale']==1,'dense shape')
    else:require(len(w) in (16,64),'sparse shape')
    require(type(a['bias']) is dict and set(a['bias'])==set(TEMPLATES),'bias templates')
    require(all(type(v) is list and len(v)==4 and all(finite(x) for x in v) for v in a['bias'].values()),'bias')
    require(finite(a['min_score']) and finite(a['min_gap']) and a['min_gap']>=0,'threshold')
    return a
def decide(scores,min_score,min_gap):
    require(len(scores)==4 and all(finite(v) for v in scores),'scores')
    best,second=sorted(range(4),key=lambda j:(-scores[j],j))[:2]
    gap=scores[best]-scores[second]
    return None if gap<=1e-10 or gap<min_gap or scores[best]<min_score else CATS[best]
def score(a,vectors,template):
    validate(a)
    require(template in TEMPLATES and type(vectors) is list and len(vectors)==4,'four ordered prompts')
    scores=[]
    for i,x in enumerate(vectors):
        require(type(x) is list and len(x)==DIM and all(finite(v) for v in x),'activation vector')
        v=math.fsum(w*x[j] for j,w in a['weights'])*a['scale']-a['bias'][template][i]
        require(finite(v),'nonfinite score');scores.append(v)
    return scores
def execute(a,packet):
    require(type(packet) is dict and set(packet)=={'layer','template','categories','vectors'},'input contract')
    require(packet['layer']==a['layer'] and packet['categories']==list(CATS),'activation contract')
    scores=score(a,packet['vectors'],packet['template'])
    return dict(status='QUARANTINED',hypothesis=decide(scores,a['min_score'],a['min_gap']),scores=scores,truth=None,admitted_neural_cells=0,source=a['source'],artifact_sha256=hashlib.sha256(canonical(a)).hexdigest())
