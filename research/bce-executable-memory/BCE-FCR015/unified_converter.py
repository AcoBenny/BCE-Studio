"""MB2 bounded neural operator conversion. No full LLM equivalence claim."""
import hashlib,json,math,struct,random
from pathlib import Path
COMPONENTS={
'WCC':('bounded','real tensor slice extraction; SINT-1 separate'),
'WIR':('bounded','indexed linear operator; not semantic WIR equivalence'),
'Cognitive Compiler':('qualified_fixture','existing SINT-1 compiler'),
'AHCL':('experimental','macro/micro selection, optional'),
'CCC':('research','typed composition not admitted for neural operators'),
'CRC Carrier Ripple':('experimental','shared feature selection proxy only'),
'SPARK':('research','goal-directed planner, not neural runtime'),
'ELRAM':('partial','streamed source read; no total RAM claim'),
'Neuroplasticity':('existing','structured knowledge revision, not neural adaptation'),
'Adaptive Memory Governor':('partial','bounded slice and input count, not hard process cap')}
def convert(path,expected,k=32):
    if k not in (8,16,32,64):raise ValueError('unsupported budget')
    p=Path(path)
    if p.suffix.lower()!='.safetensors':raise ValueError('SafeTensors required')
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
        if h.hexdigest()!=expected.lower():raise ValueError('source checksum mismatch')
        f.seek(0);n=struct.unpack('<Q',f.read(8))[0]
        if not 0<n<=1048576:raise ValueError('header bound')
        header=json.loads(f.read(n))
        name=next(key for key,v in header.items() if key.endswith('q_proj.weight') and v.get('dtype') in ('BF16','F16','F32'))
        v=header[name];r,c=v['shape'];size=4 if v['dtype']=='F32' else 2
        a,b=v['data_offsets']
        if r<32 or c<64 or a<0 or b-a!=r*c*size or 8+n+b>p.stat().st_size:raise ValueError('invalid tensor bounds')
        w=[]
        for i in range(32):
            f.seek(8+n+a+i*c*size);raw=f.read(64*size)
            row=[struct.unpack('<f',b'\0\0'+raw[j:j+2])[0] for j in range(0,len(raw),2)] if v['dtype']=='BF16' else list(struct.unpack('<'+('f' if size==4 else 'e')*64,raw))
            if not all(math.isfinite(x) for x in row):raise ValueError('nonfinite')
            w.append(row)
    rng=random.Random(9206);xs=[[rng.gauss(0,1) for _ in range(64)] for _ in range(128)]
    ref=[[sum(a*b for a,b in zip(row,x)) for row in w] for x in xs]
    macro=sorted(range(64),key=lambda j:-sum(abs(row[j]) for row in w))[:k//2]
    arms={}
    for mode in ('prefix','magnitude','macro_carrier'):
        cells=[]
        for row in w:
            ids=list(range(k)) if mode=='prefix' else sorted(range(64),key=lambda j:-abs(row[j]))[:k] if mode=='magnitude' else macro+sorted(set(range(64))-set(macro),key=lambda j:-abs(row[j]))[:k-k//2]
            cells.append([[j,row[j]] for j in ids])
        artifact=dict(schema='BCE-LINEAR-1',source_sha256=h.hexdigest(),tensor=name,rows=cells)
        pred=[replay(artifact,x) for x in xs]
        err=sum((a-b)**2 for aa,bb in zip(ref,pred) for a,b in zip(aa,bb));den=sum(a*a for aa in ref for a in aa)
        arms[mode]=dict(relative_rmse=math.sqrt(err/den) if den else 0,serialized_bytes=len(json.dumps(artifact,separators=(',',':')).encode()),artifact=artifact)
    winner=min(arms,key=lambda m:(arms[m]['relative_rmse'],arms[m]['serialized_bytes']))
    artifact=arms[winner].pop('artifact')
    for arm in arms.values():arm.pop('artifact',None)
    return dict(status='experimental_not_admitted',selected=winner,arms=arms,artifact=artifact,admitted_cells=0,components=COMPONENTS)
def replay(artifact,x):
    if type(artifact) is not dict or set(artifact)!={'schema','source_sha256','tensor','rows'} or artifact['schema']!='BCE-LINEAR-1':
        raise ValueError('operator schema')
    digest=artifact['source_sha256'];tensor=artifact['tensor']
    if type(digest) is not str or len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest):
        raise ValueError('source digest')
    if type(tensor) is not str or not tensor.endswith('q_proj.weight') or len(tensor)>512:
        raise ValueError('tensor identity')
    def finite(v):
        try:return type(v) in (int,float) and math.isfinite(v)
        except OverflowError:return False
    if type(x) not in (list,tuple) or len(x)!=64 or not all(finite(a) for a in x):
        raise ValueError('input scope')
    rows=artifact['rows']
    if type(rows) is not list or len(rows)!=32 or type(rows[0]) is not list or len(rows[0]) not in (8,16,32,64):
        raise ValueError('operator scope')
    k=len(rows[0]);out=[]
    for row in rows:
        if type(row) is not list or len(row)!=k:raise ValueError('row width')
        seen=set();total=0.0
        for cell in row:
            if type(cell) is not list or len(cell)!=2:raise ValueError('cell shape')
            j,a=cell
            if type(j) is not int or not 0<=j<64 or j in seen or not finite(a):
                raise ValueError('invalid or duplicate cell')
            seen.add(j)
            try:total+=a*x[j]
            except OverflowError as e:raise ValueError('output overflow') from e
        if not finite(total):raise ValueError('nonfinite output')
        out.append(total)
    return out
