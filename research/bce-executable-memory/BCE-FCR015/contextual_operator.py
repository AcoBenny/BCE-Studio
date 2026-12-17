"""C9 independent NumPy runtime for a pinned DistilBERT classifier.
Bounded ASCII tokenizer, int8 per-row WCC lowering, WIR sequential contextual blocks.
No PyTorch, Transformers, internet or semantic truth.
"""
import hashlib,json,re,sys,zipfile,io,time
from pathlib import Path
if __name__=='__main__':sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
MODEL='distilbert/distilbert-base-uncased-finetuned-sst-2-english'
REV='714eb0fa89d2f80546fda750413ed43d93601a13'
WEIGHTS='7c3919835e442510166d267fe7cbe847e0c51cd26d9ba07b89a57b952b49b8aa'
LIMIT=85_000_000
D=768;HEADS=12;FF=3072;N=6;VOC=30522
def require(x,msg):
    if not x:raise ValueError(msg)
def shapes():
    s={'distilbert.embeddings.word_embeddings.weight':(VOC,D),'distilbert.embeddings.position_embeddings.weight':(512,D)}
    def norm(k):s.update({k+'.weight':(D,),k+'.bias':(D,)})
    def lin(k,n,m):s.update({k+'.weight':(n,m),k+'.bias':(n,)})
    norm('distilbert.embeddings.LayerNorm')
    for i in range(N):
        p=f'distilbert.transformer.layer.{i}.'
        for k in ('q_lin','k_lin','v_lin','out_lin'):lin(p+'attention.'+k,D,D)
        norm(p+'sa_layer_norm');lin(p+'ffn.lin1',FF,D);lin(p+'ffn.lin2',D,FF);norm(p+'output_layer_norm')
    lin('pre_classifier',D,D);lin('classifier',2,D)
    return s
SHAPES=shapes()
def hashfile(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def npy(b,shape,dtype):
    f=io.BytesIO(b);version=np.lib.format.read_magic(f)
    require(version in ((1,0),(2,0)),'npy version')
    sh,order,dt=(np.lib.format.read_array_header_1_0(f,max_header_size=1024) if version==(1,0) else np.lib.format.read_array_header_2_0(f,max_header_size=1024))
    require(sh==shape and not order and dt==np.dtype(dtype) and len(b)-f.tell()==int(np.prod(shape))*dt.itemsize,'npy header')
    return np.load(io.BytesIO(b),allow_pickle=False,max_header_size=1024)
class Archive:
    def __init__(self,path,expected):
        p=Path(path);require(p.stat().st_size<=LIMIT,'artifact bytes')
        require(type(expected) is str and re.fullmatch('[0-9a-f]{64}',expected) and hashfile(p)==expected,'checksum')
        self.sha=expected;self.z=zipfile.ZipFile(p)
        try:
            infos=self.z.infolist()
            require(len(infos)==len({x.filename for x in infos}) and sum(x.file_size for x in infos)<=LIMIT,'archive bound')
            names={'manifest.json','vocab.txt','LICENSE.txt','NOTICE.txt'}
            for k,shape in SHAPES.items():
                names.add(k+'.npy')
                if len(shape)==2:names.add(k+'.scale.npy')
            require(set(self.z.namelist())==names,'archive members')
            require(self.z.getinfo('manifest.json').file_size<=2048 and self.z.getinfo('vocab.txt').file_size<=400000,'metadata bound')
            m=json.loads(self.z.read('manifest.json'))
            require(m==dict(schema='BCE-CONTEXT-1',model=MODEL,revision=REV,weights=WEIGHTS,encoding='row-int8',layers=N),'manifest')
            tokens=self.z.read('vocab.txt').decode('utf-8').splitlines()
            require(len(tokens)==VOC and len(set(tokens))==VOC,'vocabulary')
            self.vocab={w:i for i,w in enumerate(tokens)}
            require(all(self.vocab.get(k)==i for k,i in [('[PAD]',0),('[UNK]',100),('[CLS]',101),('[SEP]',102)]),'special tokens')
            for k,shape in SHAPES.items():
                count=int(np.prod(shape))
                require(self.z.getinfo(k+'.npy').file_size<=count*(1 if len(shape)==2 else 4)+1024,'tensor bound')
                if len(shape)==2:require(self.z.getinfo(k+'.scale.npy').file_size<=shape[0]*4+1024,'scale bound')
        except Exception:
            self.z.close();raise
    def close(self):self.z.close()
    def array(self,k,rows=None):
        shape=SHAPES[k];a=npy(self.z.read(k+'.npy'),shape,np.float32 if len(shape)==1 else np.int8)
        if len(shape)==1:
            require(a.shape==shape and a.dtype==np.float32 and np.isfinite(a).all(),'bias/norm')
            return a
        s=npy(self.z.read(k+'.scale.npy'),(shape[0],),np.float32)
        require(a.shape==shape and a.dtype==np.int8 and s.shape==(shape[0],) and s.dtype==np.float32 and np.isfinite(s).all() and (s>0).all(),'quantized tensor')
        if rows is not None:a,s=a[rows],s[rows]
        return a.astype(np.float32)*s[:,None]
def tokenize(text,vocab):
    require(type(text) is str and 0<len(text)<=512 and text.isascii() and all(32<=ord(c)<=126 for c in text),'bounded printable ASCII')
    out=[101]
    for w in re.findall(r'[a-z0-9]+|[^a-z0-9\s]',text.lower()):
        parts=[];start=0
        if len(w)<=100:
            while start<len(w):
                end=len(w)
                while end>start:
                    p=('##' if start else '')+w[start:end]
                    if p in vocab:break
                    end-=1
                if end==start:parts=[];break
                parts.append(vocab[p]);start=end
        out.extend(parts or [100])
    out.append(102);require(2<=len(out)<=80,'token envelope')
    return out
def gelu(x):
    # Exact erf GELU (float32 arithmetic around erf); no tanh approximation.
    import math
    erf=np.vectorize(math.erf,otypes=[np.float32])
    return np.float32(.5)*x*(np.float32(1)+erf(x/np.float32(2**.5)))
def forward(get,ids):
    require(type(ids) is list and 2<=len(ids)<=80 and all(type(v) is int and 0<=v<VOC for v in ids),'token ids')
    def linear(x,k):return x@get(k+'.weight').T+get(k+'.bias')
    def norm(x,k):
        mu=x.mean(-1,keepdims=True);v=((x-mu)**2).mean(-1,keepdims=True)
        return (x-mu)/np.sqrt(v+np.float32(1e-12))*get(k+'.weight')+get(k+'.bias')
    p='distilbert.embeddings.'
    x=norm(get(p+'word_embeddings.weight',ids)+get(p+'position_embeddings.weight',list(range(len(ids)))),p+'LayerNorm')
    for i in range(N):
        p=f'distilbert.transformer.layer.{i}.'
        def split(x):return x.reshape(len(ids),HEADS,D//HEADS).transpose(1,0,2)
        q,k,v=[split(linear(x,p+'attention.'+key)) for key in ('q_lin','k_lin','v_lin')]
        scores=(q@k.transpose(0,2,1))/np.float32((D//HEADS)**.5)
        exp=np.exp(scores-scores.max(-1,keepdims=True));att=exp/exp.sum(-1,keepdims=True)
        ctx=(att@v).transpose(1,0,2).reshape(len(ids),D)
        x=norm(x+linear(ctx,p+'attention.out_lin'),p+'sa_layer_norm')
        x=norm(x+linear(gelu(linear(x,p+'ffn.lin1')),p+'ffn.lin2'),p+'output_layer_norm')
    y=linear(np.maximum(linear(x[0], 'pre_classifier'),0),'classifier')
    require(y.shape==(2,) and np.isfinite(y).all(),'logits')
    return y
def execute(a,packet):
    require(type(packet) is dict and set(packet)=={'text'},'packet fields')
    try:ids=tokenize(packet['text'],a.vocab)
    except ValueError:return dict(status='UNKNOWN',classification=None,truth=None,artifact_sha256=a.sha)
    y=forward(a.array,ids)
    return dict(status='NEURAL_HYPOTHESIS',classification=('negative','positive')[int(np.argmax(y))],logits=y.tolist(),token_ids=ids,truth=None,artifact_sha256=a.sha)
def read(path):
    with open(path,'rb') as f:b=f.read(262145)
    require(len(b)<=262144,'packet bound');return json.loads(b)
def run(path,packet,expected):
    a=Archive(path,expected)
    try:return execute(a,packet)
    finally:a.close()
if __name__=='__main__':
    a=Archive(sys.argv[1],sys.argv[3])
    try:
        p=read(sys.argv[2]);require(type(p) is list and len(p)<=128,'batch bound')
        start=time.perf_counter();results=[execute(a,r) for r in p]
        import resource
        print(json.dumps(dict(results=results,wall_seconds=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
    finally:a.close()
