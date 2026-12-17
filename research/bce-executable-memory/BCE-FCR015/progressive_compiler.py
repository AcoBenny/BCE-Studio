"""C18 bounded progressive finite cognitive compiler; no graph truth or remote code."""
import hashlib,json,os,re,tempfile
from pathlib import Path
from nli_operator import canonical,digest,require
import brain_container as bc
MAX_BYTES=262144
HEX=re.compile(r'[0-9a-f]{64}\Z')
MAX_GROUPS=16
MAX_X=127
MAX_HIDDEN=64

def integer(x,lo,hi):return type(x) is int and lo<=x<=hi
def sha(x):return type(x) is str and HEX.fullmatch(x) is not None
def check_fields(x,fields):require(type(x) is dict and set(x)==set(fields),'fields')
def load(path,expected):
    require(sha(expected),'expected SHA-256 required')
    with bc.opened(Path(path)) as f:
        ident=bc.gg._fingerprint(os.fstat(f.fileno()))
        raw=f.read(MAX_BYTES+1);require(len(raw)<=MAX_BYTES,'file bound')
        bc.stable(Path(path),f,ident)
    require(hashlib.sha256(raw).hexdigest()==expected,'artifact checksum')
    def pairs(xs):
        d={}
        for k,v in xs:require(k not in d,'duplicate key');d[k]=v
        return d
    def forbidden(_):raise ValueError('integer numbers only')
    obj=json.loads(raw,object_pairs_hook=pairs,parse_float=forbidden,parse_constant=forbidden)
    require(canonical(obj)==raw,'canonical JSON required')
    return obj

def validate_source(s):
    check_fields(s,('schema','groups','max_x','weights','bias','output','output_bias'))
    g,m=s['groups'],s['max_x'];w,b,o=s['weights'],s['bias'],s['output']
    require(s['schema']=='BCE-FINITE-RELU-1' and integer(g,2,MAX_GROUPS) and integer(m,7,MAX_X) and m%2==1,'source schema/scope')
    require(type(w) is list and 1<=len(w)<=MAX_HIDDEN and type(b) is list and type(o) is list and len(w)==len(b)==len(o),'source shapes')
    require(all(type(row) is list and len(row)==g+1 and all(integer(v,-256,256) for v in row) for row in w),'weight bounds')
    require(all(integer(x,-1024,1024) for x in b+o+[s['output_bias']]),'bias/output bounds')
    return s

def in_scope(g,m,group,x):return integer(group,0,g-1) and integer(x,0,m)
def activations(s,g,x):
    return [max(0,row[g]+row[-1]*x+b) for row,b in zip(s['weights'],s['bias'])]
def forward(s,g,x):
    # Source neural operator, same exact integer ReLU architecture as declared.
    a=activations(s,g,x)
    return int(s['output_bias']+sum(w*v for w,v in zip(s['output'],a))>0)

def compile(s,expected):
    validate_source(s);require(sha(expected) and digest(s)==expected,'source checksum')
    g,m=s['groups'],s['max_x'];cuts=range(0,m+2,2)
    # Frozen acquisition: even x only. Odd x values never inform fitting/refinement.
    observations=[];effects=[0]*len(s['weights']);active=[False]*len(effects);group_effect=[0]*g
    for group in range(g):
        for x in range(0,m+1,2):
            a=activations(s,group,x);terms=[w*v for w,v in zip(s['output'],a)]
            score=s['output_bias']+sum(terms);label=int(score>0)
            observations.append([group,x,label])
            for i,(v,term) in enumerate(zip(a,terms)):
                active[i]|=v>0
                effect=int((score-term>0)!=bool(label));effects[i]+=effect;group_effect[group]+=effect
    sham=[i for i,w in enumerate(s['output']) if w==0 and active[i] and effects[i]==0]
    require(sham and all(group_effect),'missing causal/sham support')
    def error(rows,cut):return sum(int(x>=cut)!=label for _,x,label in rows)
    # Macro->Micro: one broad rule, then local cut only when acquisition disagrees.
    macro=min(cuts,key=lambda c:(error(observations,c),c));macro_errors=error(observations,macro)
    locals_=[];patches=[]
    for group in range(g):
        rows=[r for r in observations if r[0]==group]
        local=min(cuts,key=lambda c:(error(rows,c),c!=macro,c))
        locals_.append(local)
        patches.extend([group,x,label] for _,x,label in rows if int(x>=local)!=label)
    # Micro->Macro: intern equal threshold operators; exceptions remain exact.
    thresholds=sorted(set(locals_));mapping=[thresholds.index(c) for c in locals_]
    history=dict(acquisition=observations,macro_cut=macro,macro_errors=macro_errors,micro_errors=len(patches),
                 causal_effects=effects,group_effects=group_effect,sham_indices=sham,acquisition_forwards=len(observations),
                 ablation_tests=len(observations)*len(effects),refined_groups=sum(c!=macro for c in locals_))
    a=dict(schema='BCE-PROGRESSIVE-1',scope='EXPERIMENTAL_CANDIDATE',source_sha256=expected,
           evidence_sha256=digest(history),groups=g,max_x=m,thresholds=thresholds,group_map=mapping,patches=patches)
    validate(a);return a,history

def validate(a):
    check_fields(a,('schema','scope','source_sha256','evidence_sha256','groups','max_x','thresholds','group_map','patches'))
    g,m=a['groups'],a['max_x'];t,gm,p=a['thresholds'],a['group_map'],a['patches']
    require(a['schema']=='BCE-PROGRESSIVE-1' and a['scope']=='EXPERIMENTAL_CANDIDATE' and sha(a['source_sha256']) and sha(a['evidence_sha256']),'artifact schema/provenance')
    require(integer(g,2,MAX_GROUPS) and integer(m,7,MAX_X) and m%2==1,'scope')
    require(type(t) is list and 1<=len(t)<=g and all(integer(x,0,m+1) and x%2==0 for x in t) and sorted(set(t))==t,'threshold bank')
    require(type(gm) is list and len(gm)==g and all(integer(x,0,len(t)-1) for x in gm) and set(gm)==set(range(len(t))),'group map')
    require(type(p) is list and len(p)<=g*(m+1)//2,'patch bound')
    last=(-1,-1)
    for r in p:
        require(type(r) is list and len(r)==3,'patch shape')
        group,x,y=r
        require(in_scope(g,m,group,x) and x%2==0 and integer(y,0,1) and (group,x)>last and y!=int(x>=t[gm[group]]),'patch order/value')
        last=(group,x)
    return a

class Program:
    """Immutable-in-use numeric result route; no source/teacher reference."""
    def __init__(self,a):
        validate(a);self.artifact_sha256=digest(a);self.source=a['source_sha256'];self.evidence=a['evidence_sha256']
        self.groups=a['groups'];self.max_x=a['max_x'];self.thresholds=tuple(a['thresholds']);self.group_map=tuple(a['group_map'])
        self.patches={(g,x):y for g,x,y in a['patches']}
    def predict(self,g,x):
        if not in_scope(self.groups,self.max_x,g,x):return None
        return self.patches.get((g,x),int(x>=self.thresholds[self.group_map[g]]))
    def execute(self,packet):
        check_fields(packet,('group','x'));g,x=packet['group'],packet['x'];y=self.predict(g,x)
        return dict(status='BOUNDED_HYPOTHESIS' if y is not None else 'UNKNOWN',hypothesis=y,truth=None,
                    evidence='MICRO' if y is not None and (g,x) in self.patches else 'MACRO' if y is not None else None,
                    artifact_sha256=self.artifact_sha256,source_sha256=self.source,scope='EXPERIMENTAL_FINITE_ONLY')

def execute(a,packet):return Program(a).execute(packet)
def run(path,expected,packet):return Program(load(path,expected)).execute(packet)

def publish(path,raw):
    path=Path(path);require(not os.path.lexists(path),'destination exists')
    fd,tmp=tempfile.mkstemp(prefix='.c18-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        os.link(tmp,path);bc.sync_dir(path.parent)
    finally:os.unlink(tmp)
def compile_file(path,expected,target):
    s=load(path,expected);a,h=compile(s,expected);raw=canonical(a);publish(target,raw)
    return dict(status='EXPERIMENTAL_CANDIDATE',artifact_sha256=digest(a),source_sha256=expected,
                bytes=len(raw),evidence_sha256=a['evidence_sha256'],evidence=h,macro_errors=h['macro_errors'],micro_errors=h['micro_errors'],
                shared_operators=len(a['thresholds']),admitted_neural_cells=0,truth=None)
