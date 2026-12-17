"""C4 compiler for archived MCC008 activation groups; supervised diagnostics only."""
import ast,hashlib,io,json,math,struct,zipfile
from pathlib import Path
import semantic_bridge as s
PROTOCOL='a77e03735b4043f2e87d72a7ce65a00ad5627b3526a8b8f3b411294aab83e8e3'
def require(ok,msg):s.require(ok,msg)
def member(z,name,cap):
    i=z.getinfo(name);require(i.file_size<=cap,'archive member cap');return z.read(i)
def npy(b):
    require(b[:8]==b'\x93NUMPY\x01\x00' and len(b)>=10,'NPY format')
    n=struct.unpack_from('<H',b,8)[0];require(n<=1024 and len(b)>=10+n,'NPY header')
    h=ast.literal_eval(b[10:10+n].decode('ascii').strip())
    require(type(h) is dict and set(h)=={'descr','fortran_order','shape'} and h['fortran_order'] is False,'NPY schema')
    return h,b[10+n:]
def load_archive(path):
    p=Path(path);require(p.stat().st_size==1996016,'archive size')
    b=p.read_bytes();require(hashlib.sha256(b).hexdigest()==s.SOURCE,'archive custody')
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        require(len(z.namelist())==len(set(z.namelist())),'duplicate archive names')
        protocol=json.loads(member(z,'acquisition/protocol.json',262144))
        require(hashlib.sha256(s.canonical(protocol)).hexdigest()==PROTOCOL,'protocol custody')
        receipt=json.loads(member(z,'acquisition/receipt.json',262144))
        require(receipt['screen_pass'] is False and receipt['admitted']==0,'frozen source gate')
        obs={}
        for line in member(z,'acquisition/observations.jsonl',1048576).splitlines():
            r=json.loads(line);require(r['id'] not in obs,'duplicate observation');obs[r['id']]=r['observation']
        require(len(obs)==450 and set(obs)=={r['id'] for r in protocol['rows']},'observation coverage')
        groups=[]
        for e in protocol['entities']:
            subject=e['subject'];phase=e['phase'];category=e['category']
            with zipfile.ZipFile(io.BytesIO(member(z,'acquisition/'+subject+'.npz',131072))) as shard:
                require(set(shard.namelist())=={'ids.npy','vectors.npy'},'NPZ members')
                h,b=npy(member(shard,'ids.npy',4096));require(h['shape']==(15,) and h['descr'].startswith('<U'),'ID array')
                width=int(h['descr'][2:])*4;require(0<width<=256 and len(b)==15*width,'ID width')
                ids=[b[i*width:(i+1)*width].decode('utf-32le').rstrip('\0') for i in range(15)]
                h,b=npy(member(shard,'vectors.npy',73728));require(h['shape']==(15,2,576) and h['descr']=='<f4' and len(b)==15*2*576*4,'activation shape')
                data=struct.unpack('<'+str(15*2*576)+'f',b);require(all(s.finite(x) for x in data),'activation finite')
                require(len(set(ids))==15 and set(ids)=={r['id'] for r in protocol['rows'] if r['subject']==subject},'shard IDs')
                index={k:i for i,k in enumerate(ids)}
                for template in s.TEMPLATES:
                    claims=[f'{phase}:{subject}:class:{cat}:{template}' for cat in s.CATS]
                    vectors=[[list(data[(index[k]*2+l)*576:(index[k]*2+l+1)*576]) for k in claims] for l in range(2)]
                    margins=[obs[k]['candidate_scores']['Yes']-obs[k]['candidate_scores']['No'] for k in claims]
                    groups.append(dict(phase=phase,subject=subject,label=category,template=template,vectors=vectors,source_scores=margins))
    require(len(groups)==60,'group coverage')
    return groups
def metrics(rows,scores,threshold,gap):
    predictions=[s.decide(x,threshold,gap) for x in scores]
    known=[(r,p) for r,p in zip(rows,predictions) if r['label'] is not None]
    none=[p for r,p in zip(rows,predictions) if r['label'] is None]
    return dict(n=len(rows),correct=sum(r['label']==p for r,p in zip(rows,predictions)),known_correct=sum(r['label']==p for r,p in known),known=len(known),none_correct=sum(p is None for p in none),none=len(none),covered=sum(p is not None for p in predictions),wrong_accepted=sum(p is not None and r['label']!=p for r,p in zip(rows,predictions)))
def tune(rows,scores):
    # Fixed finite grid from validation only. Count abstention on known as wrong.
    tops=sorted({max(v) for v in scores});gaps=sorted({sorted(v)[-1]-sorted(v)[-2] for v in scores})
    candidates=[(metrics(rows,scores,t,g),t,g) for t in [-1e6]+tops for g in [0.0]+gaps]
    return max(candidates,key=lambda x:(x[0]['correct'],-x[0]['wrong_accepted'],x[0]['known_correct'],-x[1],-x[2]))
def train(groups):
    fit=[r for r in groups if r['phase']=='fit'];val=[r for r in groups if r['phase']=='validation']
    require(len(fit)==len(val)==20 and len({r['subject'] for r in fit})==10,'fit/validation scope')
    candidates=[]
    for layer in (0,1):
        # Shared contrast vector across all four candidate prompt classes.
        positive=[r for r in fit if r['label'] is not None]
        w=[math.fsum(r['vectors'][layer][s.CATS.index(r['label'])][j]-math.fsum(r['vectors'][layer][i][j] for i in range(4) if s.CATS[i]!=r['label'])/3 for r in positive)/len(positive) for j in range(s.DIM)]
        norm=math.sqrt(math.fsum(x*x for x in w));require(norm>0,'no contrast');w=[x/norm for x in w]
        for k in (16,64,576):
            ids=sorted(sorted(range(s.DIM),key=lambda j:-abs(w[j]))[:k]);scale=1 if k==576 else max(abs(w[j]) for j in ids)/127
            weights=[[j,w[j] if k==576 else round(w[j]/scale)] for j in ids]
            for centered in (False,True):
                bias={t:[0.0]*4 for t in s.TEMPLATES}
                if centered:
                    for t in s.TEMPLATES:
                        rs=[r for r in fit if r['template']==t]
                        bias[t]=[math.fsum(math.fsum(v*r['vectors'][layer][i][j] for j,v in weights)*scale for r in rs)/len(rs) for i in range(4)]
                a=dict(schema='BCE-CONTRAST-1',scope='QUARANTINED',source=s.SOURCE,model=s.MODEL,revision=s.REV,layer=(15,28)[layer],kind='dense' if k==576 else 'sparse-int8',weights=weights,scale=scale,bias=bias,min_score=-1e6,min_gap=0,admitted=0)
                scores=[s.score(a,r['vectors'][layer],r['template']) for r in val]
                m,t,g=tune(val,scores);a.update(min_score=t,min_gap=g)
                candidates.append(dict(artifact=a,validation=m,bytes=len(s.canonical(a)),centered=centered,k=k))
    selected=max(candidates,key=lambda x:(x['validation']['correct'],-x['validation']['wrong_accepted'],-x['bytes']))
    dense=max((x for x in candidates if x['k']==576),key=lambda x:(x['validation']['correct'],-x['validation']['wrong_accepted'],-x['bytes']))
    return selected,dense,candidates
def packet(a,r):
    return dict(layer=a['layer'],template=r['template'],categories=list(s.CATS),vectors=r['vectors'][(15,28).index(a['layer'])])
