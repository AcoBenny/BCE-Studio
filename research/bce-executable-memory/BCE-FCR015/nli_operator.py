"""Bounded model-distilled NLI operator. No neural or third-party imports.
Controlled English only; relation between propositions, never graph truth.
"""
import hashlib,json,re,sys
from pathlib import Path
MODEL='cross-encoder/nli-MiniLM2-L6-H768'
REV='b95119ce93d3e065de6214e38cd4a97b0f2f2c6d'
WEIGHTS='ec9c5b6a08b60d7a01b465c7ed44b496244dfd1bed3274c95875a74cea89ab35'
LABELS=('contradiction','entailment','neutral')
NOUNS=frozenset('lamp chair desk shelf table cabinet door window bench stool box basket clock mirror rug mat'.split())
ATTRS=frozenset('clean dry dusty shiny smooth warm cold damp bright dark heavy light old new'.split())
KEYS=tuple(f'{s}{a}{p}{h}' for s in (0,1) for a in (0,1) for p in (0,1) for h in (0,1))
def require(x,msg):
    if not x:raise ValueError(msg)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def read(path,limit=262144):
    with Path(path).open('rb') as f:b=f.read(limit+1)
    require(len(b)<=limit,'file bound')
    return json.loads(b)
def parse(text):
    if type(text) is not str or len(text)>120:return None
    m=re.fullmatch(r"The ([a-z]+) (is |is not |isn't )([a-z]+)\.",text)
    if not m:return None
    noun,verb,attr=m.groups()
    if noun not in NOUNS or attr not in ATTRS:return None
    return noun,attr,int(verb!='is ')
def signature(p,h):
    p,h=parse(p),parse(h)
    if p is None or h is None:return None
    return f'{int(p[0]==h[0])}{int(p[1]==h[1])}{p[2]}{h[2]}'
def validate(a):
    require(type(a) is dict and set(a)=={'schema','model','revision','weights','acquisition_sha256','table'},'artifact fields')
    require(a['schema']=='BCE-NLI-CONTROLLED-1' and a['model']==MODEL and a['revision']==REV and a['weights']==WEIGHTS,'source identity')
    require(type(a['acquisition_sha256']) is str and re.fullmatch('[0-9a-f]{64}',a['acquisition_sha256']),'provenance')
    require(type(a['table']) is dict and 0<len(a['table'])<=16,'table size')
    for k,v in a['table'].items():require(k in KEYS and v in LABELS,'table cell')
    return a
def execute(a,pair):
    validate(a)
    require(type(pair) is dict and set(pair)=={'premise','hypothesis'},'pair contract')
    k=signature(pair['premise'],pair['hypothesis'])
    relation=a['table'].get(k)
    return dict(status='QUARANTINED_RELATION' if relation else 'UNKNOWN',relation=relation,truth=None,scope='controlled English proposition relation; not canonical truth',artifact_sha256=digest(a))
def run(artifact,packet,expected):
    a=validate(read(artifact))
    require(type(expected) is str and digest(a)==expected,'artifact checksum')
    return execute(a,packet)
if __name__=='__main__':
    a=validate(read(sys.argv[1]));require(digest(a)==sys.argv[3],'artifact checksum')
    pairs=read(sys.argv[2]);require(type(pairs) is list and len(pairs)<=512,'batch bound')
    print(json.dumps([execute(a,p) for p in pairs]))
