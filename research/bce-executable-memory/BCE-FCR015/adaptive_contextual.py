"""C10: disposable SSD-backed execution of the unchanged C9 archive.
No truth admission, persistent result cache, PyTorch or source model required.
Budget controls explicit scratch estimates, not process RSS or OS page cache.
"""
import json, shutil, sys, tempfile, time
from pathlib import Path
if __name__ == '__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import contextual_operator as rt

MIN_BUDGET=4*1024**2
MAX_BUDGET=128*1024**2
DEFAULT_BUDGET=32*1024**2

class Governor:
    """C3 hot/warm/cold principle specialized for array working sets.
    No serialization or graph-store coupling: reserve activations, tile remainder.
    """
    def __init__(self,budget):
        rt.require(type(budget) is int and MIN_BUDGET<=budget<=MAX_BUDGET,'scratch budget')
        self.budget=budget
        self.peak_estimate=0
    def activation(self,b,n):
        return 4*b*(n*(rt.D*20+rt.FF*5)+rt.HEADS*n*n*4)
    def tile(self,b,n,width,rows):
        reserve=self.activation(b,n)
        # One float32 dequantized row, and output tile for each active token.
        per_row=4*(width+b*n)
        rt.require(reserve+per_row<=self.budget,'scratch envelope')
        count=min(rows,max(1,(self.budget-reserve)//per_row))
        self.peak_estimate=max(self.peak_estimate,reserve+count*per_row)
        return count
    def admits(self,b,n):
        return self.activation(b,n)+4*(max(rt.D,rt.FF)+b*n)<=self.budget

class DiskBank:
    """ELRAM-style verified immutable archive -> private disposable mapped tensors.
    Only known member names are copied; temp files never reused across archives.
    """
    def __init__(self,a,folder,governor):
        self.a=a;self.folder=Path(folder);self.g=governor
        self.metrics=dict(staged_bytes=0,staged_files=0,matrix_reads=0,dequant_tiles=0,dequantized_rows=0)
        members=[i for i in a.z.infolist() if i.filename.endswith('.npy')]
        rt.require(shutil.disk_usage(folder).free>=sum(i.file_size for i in members)+1024**2,'stage disk capacity')
        for i in members:
            # Archive has already enforced exact names and per-member size bounds.
            path=self.folder/i.filename
            with a.z.open(i) as src,path.open('xb') as dst:
                shutil.copyfileobj(src,dst,length=65536)
            rt.require(path.stat().st_size==i.file_size,'stage size')
            self.metrics['staged_bytes']+=i.file_size
            self.metrics['staged_files']+=1
    def mapped(self,name,shape,dtype):
        p=self.folder/name
        # Exact header contract; no pickle, trailing payload or Fortran ordering.
        with p.open('rb') as f:
            ver=np.lib.format.read_magic(f)
            rt.require(ver in ((1,0),(2,0)),'npy version')
            sh,order,dt=(np.lib.format.read_array_header_1_0(f,max_header_size=1024)
                         if ver==(1,0) else np.lib.format.read_array_header_2_0(f,max_header_size=1024))
            rt.require(sh==shape and not order and dt==np.dtype(dtype) and
                       p.stat().st_size-f.tell()==int(np.prod(shape))*dt.itemsize,'npy header')
            offset=f.tell()
        return np.memmap(p,mode='r',dtype=dtype,offset=offset,shape=shape)
    def vector(self,k):
        with_mmap=self.mapped(k+'.npy',rt.SHAPES[k],np.float32)
        try:
            a=np.array(with_mmap)
            rt.require(np.isfinite(a).all(),'bias/norm')
            return a
        finally:with_mmap._mmap.close()
    def scales(self,k):
        s=self.mapped(k+'.scale.npy',(rt.SHAPES[k][0],),np.float32)
        try:
            a=np.array(s)
            rt.require(np.isfinite(a).all() and (a>0).all(),'quantized scales')
            return a
        finally:s._mmap.close()
    def embedding(self,k,ids):
        q=self.mapped(k+'.npy',rt.SHAPES[k],np.int8)
        try:
            s=self.scales(k)
            out=q[ids].astype(np.float32)
            out*=s[ids][...,None]
            self.metrics['matrix_reads']+=1
            self.metrics['dequantized_rows']+=int(np.size(ids))
            return out
        finally:q._mmap.close()
    def linear(self,x,k,b,n):
        key=k+'.weight';rows,width=rt.SHAPES[key]
        q=self.mapped(key+'.npy',(rows,width),np.int8)
        try:
            s=self.scales(key);bias=self.vector(k+'.bias')
            out=np.empty(x.shape[:-1]+(rows,),np.float32)
            self.metrics['matrix_reads']+=1
            tile=self.g.tile(b,n,width,rows)
            for i in range(0,rows,tile):
                j=min(i+tile,rows)
                w=q[i:j].astype(np.float32);w*=s[i:j,None]
                out[...,i:j]=x@w.T+bias[i:j]
                del w
                self.metrics['dequant_tiles']+=1
                self.metrics['dequantized_rows']+=j-i
            return out
        finally:q._mmap.close()

def forward(bank,sequences):
    b=len(sequences);n=max(map(len,sequences));d=rt.D
    ids=np.zeros((b,n),dtype=np.int64)
    valid=np.zeros((b,n),dtype=bool)
    for i,seq in enumerate(sequences):
        ids[i,:len(seq)]=seq;valid[i,:len(seq)]=True
    def linear(x,k):return bank.linear(x,k,b,n)
    def norm(x,k):
        mu=x.mean(-1,keepdims=True);v=((x-mu)**2).mean(-1,keepdims=True)
        return (x-mu)/np.sqrt(v+np.float32(1e-12))*bank.vector(k+'.weight')+bank.vector(k+'.bias')
    p='distilbert.embeddings.'
    x=norm(bank.embedding(p+'word_embeddings.weight',ids)+
           bank.embedding(p+'position_embeddings.weight',np.arange(n)),p+'LayerNorm')
    for i in range(rt.N):
        p=f'distilbert.transformer.layer.{i}.'
        def split(x):return x.reshape(b,n,rt.HEADS,d//rt.HEADS).transpose(0,2,1,3)
        q,k,v=[split(linear(x,p+'attention.'+key)) for key in ('q_lin','k_lin','v_lin')]
        scores=(q@k.transpose(0,1,3,2))/np.float32((d//rt.HEADS)**.5)
        scores=np.where(valid[:,None,None,:],scores,-np.inf)
        exp=np.exp(scores-scores.max(-1,keepdims=True));att=exp/exp.sum(-1,keepdims=True)
        ctx=(att@v).transpose(0,2,1,3).reshape(b,n,d)
        del q,k,v,scores,exp,att
        x=norm(x+linear(ctx,p+'attention.out_lin'),p+'sa_layer_norm')
        del ctx
        x=norm(x+linear(rt.gelu(linear(x,p+'ffn.lin1')),p+'ffn.lin2'),p+'output_layer_norm')
    y=linear(np.maximum(linear(x[:,0], 'pre_classifier'),0),'classifier')
    rt.require(y.shape==(b,2) and np.isfinite(y).all(),'logits')
    return y

def run(path,packets,expected,budget=DEFAULT_BUDGET,batch=8,stage_root=None):
    """SPARK/CCC exact reuse: token-equivalent requests share a forward within
    this call only; shared layer operators are loaded once per microbatch.
    No semantic merging, approximations beyond C9 int8, or cross-call cache.
    """
    rt.require(type(packets) is list and 1<=len(packets)<=128,'batch bound')
    rt.require(type(batch) is int and 1<=batch<=16,'microbatch bound')
    for p in packets:rt.require(type(p) is dict and set(p)=={'text'},'packet fields')
    g=Governor(budget);start=time.perf_counter();a=rt.Archive(path,expected)
    try:
        keys=[];unique={}
        for p in packets:
            try:ids=tuple(rt.tokenize(p['text'],a.vocab))
            except ValueError:ids=None
            keys.append(ids)
            if ids is not None:unique.setdefault(ids,None)
        staged=0.;inference=0.;microbatches=0;metrics={}
        if unique:
            # Sort by length to minimize padding; output order restored by key.
            seq=sorted(unique,key=len)
            with tempfile.TemporaryDirectory(prefix='bce-c10-',dir=stage_root) as tmp:
                t=time.perf_counter();bank=DiskBank(a,tmp,g);staged=time.perf_counter()-t
                t=time.perf_counter();i=0
                while i<len(seq):
                    m=min(batch,len(seq)-i)
                    while m and not g.admits(m,len(seq[i+m-1])):m-=1
                    rt.require(m>0,'scratch envelope cannot admit request')
                    rows=seq[i:i+m];logits=forward(bank,rows)
                    for key,y in zip(rows,logits):
                        unique[key]=dict(status='NEURAL_HYPOTHESIS',classification=('negative','positive')[int(np.argmax(y))],
                                         logits=y.tolist(),token_ids=list(key),truth=None,artifact_sha256=a.sha)
                    microbatches+=1;i+=m
                inference=time.perf_counter()-t;metrics=bank.metrics
        results=[dict(status='UNKNOWN',classification=None,truth=None,artifact_sha256=a.sha) if k is None
                 else dict(unique[k],logits=list(unique[k]['logits']),token_ids=list(k)) for k in keys]
        return dict(results=results,metrics=dict(metrics,requests=len(keys),unique=len(unique),
              reused=sum(k is not None for k in keys)-len(unique),microbatches=microbatches,
              budget=budget,estimated_scratch_peak=g.peak_estimate,stage_seconds=staged,
              inference_seconds=inference,wall_seconds=time.perf_counter()-start))
    finally:a.close()

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],rt.read(sys.argv[2]),sys.argv[3],
                         int(sys.argv[4]) if len(sys.argv)>4 else DEFAULT_BUDGET,
                         int(sys.argv[5]) if len(sys.argv)>5 else 8),allow_nan=False))
