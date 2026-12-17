"""C9 real contextual conversion qualification, one bounded job."""
import hashlib,importlib.util,json,math,os,resource,subprocess,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]/'bce-executable-memory'/'BCE-FCR015'
sys.path.insert(0,str(ENGINE))
import contextual_operator as rt
import contextual_compiler as cc
import numpy as np
spec=importlib.util.spec_from_file_location('c6_qualification',HERE.parent/'c6'/'qualify.py')
prev=importlib.util.module_from_spec(spec);spec.loader.exec_module(prev)
TEXT={
 'positive':['I expected a disaster, but the film was excellent.','The acting was not bad at all.','Although the story started slowly, I loved the ending.','I cannot recommend this wonderful film highly enough.','The plot sounded ridiculous, yet the movie was delightful.','The cast was surprisingly good.','The film was anything but boring.','The dialogue was witty and the performances were excellent.','I thought I would hate it, but I enjoyed every scene.','This is a film worth watching again.','The story held my attention throughout.','Despite the flaws, the picture was genuinely moving.'],
 'negative':['I expected a masterpiece, but the film was terrible.','The acting was not good at all.','Although the story started well, I hated the ending.','I cannot recommend this dreadful film.','The plot sounded promising, yet the movie was awful.','The cast was surprisingly poor.','The film was anything but entertaining.','The dialogue was tedious and the performances were terrible.','I thought I would love it, but I disliked every scene.','This is a film not worth watching again.','The story failed to hold my attention.','Despite the praise, the picture was deeply disappointing.']
}
OOD=['The film is ninety minutes long.','The movie was released on Tuesday.','The table is made of wood.','The box has four corners.','The film has a cast of six.','The train leaves at noon.','The screen is 40 inches wide.','The film was filmed in Romania.']
UNSUPPORTED=['','A film with é.','A'*513,'A film\nwith newline.']
def save(n,o):(HERE/n).write_text(json.dumps(o,separators=(',',':'),sort_keys=True,allow_nan=False))
def controls():
    v={'[UNK]':100,'the':1,'film':2,'was':3,'great':4,'.':5,'un':6,'##kind':7}
    assert rt.tokenize('The film was great.',v)==[101,1,2,3,4,5,102]
    assert rt.tokenize('unkind',v)==[101,6,7,102]
    assert rt.tokenize('zz',v)==[101,100,102]
    for x in UNSUPPORTED:
        try:rt.tokenize(x,v)
        except ValueError:pass
        else:raise AssertionError('unsupported tokenizer')
    assert set(('classifier.weight','distilbert.transformer.layer.5.ffn.lin2.weight'))<=set(rt.SHAPES)
    try:rt.npy(cc.encode(np.zeros((2,2),np.float32)),(1,2),np.float32)
    except ValueError:pass
    else:raise AssertionError('shape gate')
    assert rt.npy(cc.encode(np.zeros((2,2),np.float32)),(2,2),np.float32).shape==(2,2)
    return 'PASS'
def compare(reference,actual):
    a=np.asarray(reference,np.float64);b=np.asarray(actual,np.float64)
    assert a.shape==b.shape and np.isfinite(b).all()
    return dict(total=len(a),argmax_agreement=int((a.argmax(1)==b.argmax(1)).sum()),max_abs=float(np.max(np.abs(a-b))),rmse=float(np.sqrt(np.mean((a-b)**2))))
def main():
    report=dict(source=os.environ.get('GITHUB_SHA'),run=os.environ.get('GITHUB_RUN_ID'),status='HOLD',semantic_status='HOLD',scope='independent fixed-source contextual neural execution; not symbolic conversion or truth')
    try:
        report['source_controls']=controls()
        rows=[dict(text=t,label=y) for y,ts in TEXT.items() for t in ts]+[dict(text=t,label=None) for t in OOD]
        assert len(rows)==32 and len({r['text'] for r in rows})==32
        save('protocol.json',dict(rows=rows,unsupported=UNSUPPORTED))
        import torch
        torch.set_num_threads(2);torch.set_num_interop_threads(1)
        with tempfile.TemporaryDirectory() as folder:
            tok,teacher,manifest=prev.open_source(rt.MODEL,folder)
            report['source_manifest']=manifest
            cfg=teacher.config
            assert cfg.dim==rt.D and cfg.hidden_dim==rt.FF and cfg.n_layers==rt.N and cfg.n_heads==rt.HEADS and cfg.activation=='gelu' and cfg.max_position_embeddings==512 and cfg.vocab_size==rt.VOC
            assert {i:cfg.id2label[i].lower() for i in range(2)}=={0:'negative',1:'positive'}
            start=time.perf_counter()
            # Actual compiler operates on pinned SafeTensors file, not live model state.
            import studio
            artifact=HERE/'BCE-C9-contextual-int8.zip'
            info=studio.operate('context-compile',folder=folder,target=str(artifact))
            report['compile_seconds']=time.perf_counter()-start;report['artifact']=info
            sd={k:v.detach().cpu().numpy() for k,v in teacher.state_dict().items() if k in rt.SHAPES}
            assert set(sd)==set(rt.SHAPES)
            def get(k,rows=None):return sd[k] if rows is None else sd[k][rows]
            with torch.inference_mode():
                start=time.perf_counter()
                ref=[];ids=[]
                for row in rows:
                    token=tok(row['text'],return_tensors='pt')
                    ids.append(token['input_ids'][0].tolist())
                    ref.append(teacher(**token).logits[0].tolist())
                report['teacher_seconds']=time.perf_counter()-start
            start=time.perf_counter()
            fp=[rt.forward(get,i).tolist() for i in ids]
            report['fp32_seconds']=time.perf_counter()-start
            report['fp32']=compare(ref,fp)
            report['source_peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            save('source-observations.json',dict(token_ids=ids,reference=ref,fp32=fp))
            del sd,teacher,tok
        # Original snapshot gone: new isolated process, only NumPy standalone archive.
        packets=[dict(text=r['text']) for r in rows]+[dict(text=t) for t in UNSUPPORTED]
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp);p=t/'packets.json';p.write_text(json.dumps(packets))
            env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONNOUSERSITE='1',OPENBLAS_NUM_THREADS='2',OMP_NUM_THREADS='2')
            result=json.loads(subprocess.check_output([sys.executable,'-I',str(ENGINE/'contextual_operator.py'),str(artifact),str(p),info['artifact_sha256']],cwd=tmp,env=env,timeout=240))
            replay=result['results'];report['independent_seconds']=result['wall_seconds'];report['independent_peak_rss_kib']=result['peak_rss_kib']
            assert all(x['truth'] is None for x in replay)
            assert all(x['status']=='UNKNOWN' for x in replay[len(rows):])
            assert [x['token_ids'] for x in replay[:len(rows)]]==ids
            report['tokenizer_parity']=len(rows);report['unsupported_unknown']=len(UNSUPPORTED)
            quant=[x['logits'] for x in replay[:len(rows)]]
            report['int8']=compare(ref,quant)
            p.write_text(json.dumps(packets[0]))
            # Avoid bit-exact equality across BLAS thread contexts; same numeric tolerance.
            actual=studio.operate('context-replay',artifact=str(artifact),path=str(p),expected=info['artifact_sha256'])
            assert actual['classification']==replay[0]['classification'] and np.max(np.abs(np.array(actual['logits'])-np.array(replay[0]['logits'])))<=.001
            report['studio_operation']='PASS'
            try:rt.Archive(artifact,'0'*64)
            except ValueError:report['digest_refusal']='PASS'
            else:raise AssertionError('digest gate')
            save('replay-observations.json',replay)
        normal=rows[:24]
        teacher_pred=[('negative','positive')[int(np.argmax(x))] for x in ref[:24]]
        pred=[x['classification'] for x in replay[:24]]
        report['teacher_semantic']=prev.metrics(normal,teacher_pred)
        report['quantized_semantic']=prev.metrics(normal,pred)
        report['semantic_ood_false']=sum(x['classification'] is not None for x in replay[24:32])
        f=report['fp32'];q=report['int8']
        if f['argmax_agreement']==f['total'] and f['max_abs']<=.001 and q['argmax_agreement']==q['total'] and q['rmse']<=.10 and q['max_abs']<=.30:
            report['status']='NEURAL_FIDELITY_PASS'
        k=report['quantized_semantic']
        if prev.competence(report['teacher_semantic']) and k['wrong']==0 and k['covered']/k['total']>=.90 and report['semantic_ood_false']==0 and report['status']=='NEURAL_FIDELITY_PASS':
            report['semantic_status']='BOUNDED_SEMANTIC_PASS'
        report['source_weight_bytes']=267832558
    except Exception as e:
        report['error']=type(e).__name__+': '+str(e)[:1000]
        raise
    finally:
        save('receipt.json',report);print(json.dumps(report,indent=2))
if __name__=='__main__':main()
