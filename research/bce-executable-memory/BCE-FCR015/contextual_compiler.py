"""WCC/WIR C9 fixed-source compiler: SafeTensors -> bounded contextual int8 ZIP.
No PyTorch/Transformers needed to compile verified source. Uses row chunks.
"""
import io,json,os,struct,tempfile,zipfile
from pathlib import Path
import numpy as np
import contextual_operator as rt
VOCAB_SHA='07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3'
def encode(a):
    f=io.BytesIO();np.save(f,a,allow_pickle=False);return f.getvalue()
def compile_archive(folder,target):
    folder=Path(folder);target=Path(target);src=folder/'model.safetensors';vocab=folder/'vocab.txt'
    rt.require(src.stat().st_size==267832558 and rt.hashfile(src)==rt.WEIGHTS,'source digest')
    rt.require(vocab.stat().st_size==231508 and rt.hashfile(vocab)==VOCAB_SHA,'vocab digest')
    rt.require(not target.exists(),'non-overwrite target')
    with src.open('rb') as f:
        n=struct.unpack('<Q',f.read(8))[0];rt.require(0<n<=1048576,'header bound')
        h=json.loads(f.read(n))
    manifest=dict(schema='BCE-CONTEXT-1',model=rt.MODEL,revision=rt.REV,weights=rt.WEIGHTS,encoding='row-int8',layers=rt.N)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage=Path(tmp)/'stage.zip'
        with zipfile.ZipFile(stage,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
            z.writestr('manifest.json',json.dumps(manifest,sort_keys=True));z.writestr('vocab.txt',vocab.read_bytes())
            z.writestr('LICENSE.txt',Path(__file__).with_name('C9-APACHE-LICENSE.txt').read_bytes())
            z.writestr('NOTICE.txt','Derived row-int8 representation of '+rt.MODEL+' at '+rt.REV+'; Hugging Face model card license Apache-2.0. Modified by BCE-Studio. Source: https://huggingface.co/'+rt.MODEL+'/tree/'+rt.REV+'\n')
            for k,shape in rt.SHAPES.items():
                meta=h[k];a,b=meta['data_offsets']
                rt.require(meta['dtype']=='F32' and tuple(meta['shape'])==shape and 0<=a<b and b-a==4*int(np.prod(shape)) and 8+n+b<=src.stat().st_size,'tensor contract')
                x=np.memmap(src,dtype='<f4',mode='r',offset=8+n+a,shape=shape)
                if len(shape)==1:
                    rt.require(np.isfinite(x).all(),'nonfinite');z.writestr(k+'.npy',encode(np.asarray(x,dtype=np.float32)))
                else:
                    quant=np.empty(shape,np.int8);scale=np.empty(shape[0],np.float32)
                    for i in range(0,shape[0],512):
                        chunk=x[i:i+512];rt.require(np.isfinite(chunk).all(),'nonfinite')
                        s=np.max(np.abs(chunk),axis=1)/np.float32(127);s=np.where(s>0,s,np.float32(1))
                        quant[i:i+512]=np.rint(chunk/s[:,None]).clip(-127,127).astype(np.int8);scale[i:i+512]=s
                    z.writestr(k+'.npy',encode(quant));z.writestr(k+'.scale.npy',encode(scale))
                    del quant,scale
                del x
        rt.require(stage.stat().st_size<=rt.LIMIT,'artifact bytes')
        sha=rt.hashfile(stage)
        a=rt.Archive(stage,sha);a.close()
        os.link(stage,target)
    return dict(status='NEURAL_ARTIFACT',artifact_sha256=sha,bytes=target.stat().st_size,source=rt.WEIGHTS,truth=None)
if __name__=='__main__':
    import sys
    print(json.dumps(compile_archive(sys.argv[1],sys.argv[2])))
