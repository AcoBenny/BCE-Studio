"""One bounded C10 qualification. Reuses C9 artifact and source observations.
Current C9/C10 child process comparison; historical PyTorch timing explicitly
not a controlled same-run benchmark, no teacher inference or model acquisition.
"""
import json, os, subprocess, sys, tempfile, time, zipfile, io
from pathlib import Path
HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]/'bce-executable-memory'/'BCE-FCR015'
sys.path.insert(0,str(ENGINE))
import numpy as np
import contextual_operator as rt
import adaptive_contextual as ac
SHA='ed993f4bc67aa3dd8131ac7c3e5f03296fc622da01dabe20703d4b215cb91d20'

def save(path,obj):path.write_text(json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False))
def controls():
    # Deterministic tiny architecture: actual same C9/C10 routines and ZIP/NPY format.
    original=(rt.D,rt.HEADS,rt.FF,rt.N,rt.VOC,rt.SHAPES)
    passed=[]
    def rejects(fn):
        try:fn()
        except ValueError:return
        raise AssertionError('expected refusal')
    try:
        rt.D,rt.HEADS,rt.FF,rt.N,rt.VOC=8,2,16,2,110
        rt.SHAPES=rt.shapes()
        rng=np.random.default_rng(42)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);artifact=root/'toy.zip'
            vocab=['dummy'+str(i) for i in range(rt.VOC)]
            for i,t in [(0,'[PAD]'),(100,'[UNK]'),(101,'[CLS]'),(102,'[SEP]'),(103,'the'),(104,'film'),(105,'good'),(106,'.')]:vocab[i]=t
            def write(z,k,a):
                f=io.BytesIO();np.save(f,a,allow_pickle=False);z.writestr(k+'.npy',f.getvalue())
            with zipfile.ZipFile(artifact,'w',compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr('manifest.json',json.dumps(dict(schema='BCE-CONTEXT-1',model=rt.MODEL,revision=rt.REV,weights=rt.WEIGHTS,encoding='row-int8',layers=rt.N)))
                z.writestr('vocab.txt','\n'.join(vocab));z.writestr('LICENSE.txt','fixture');z.writestr('NOTICE.txt','synthetic')
                for k,sh in rt.SHAPES.items():
                    if len(sh)==2:
                        write(z,k,rng.integers(-12,13,sh,dtype=np.int8));write(z,k+'.scale',np.full(sh[0],.02,np.float32))
                    else:write(z,k,np.ones(sh,np.float32) if k.endswith('.weight') else np.zeros(sh,np.float32))
            sha=rt.hashfile(artifact)
            packets=[{'text':x} for x in ['The film.','good','the film.','', 'good good good.']]
            a=rt.Archive(artifact,sha)
            try:ref=[rt.execute(a,p) for p in packets]
            finally:a.close()
            got=ac.run(artifact,packets,sha,stage_root=root)
            for x,y in zip(ref,got['results']):
                assert x['status']==y['status'] and x['truth']==y['truth'] and x['classification']==y['classification']
                if x['status']!='UNKNOWN':
                    assert x['token_ids']==y['token_ids']
                    np.testing.assert_allclose(x['logits'],y['logits'],atol=2e-5,rtol=0)
            passed.append('variable_length_masked_batch_and_order')
            assert got['metrics']['unique']==3 and got['metrics']['reused']==1
            assert got['metrics']['microbatches']==1
            passed.append('exact_token_reuse')
            assert list(root.iterdir())==[artifact]
            passed.append('stage_cleanup')
            rejects(lambda:ac.run(artifact,packets,'0'*64));passed.append('digest_refusal')
            for invalid in [[],[{}],[{'text':'good','extra':1}],packets*30]:
                rejects(lambda:ac.run(artifact,invalid,sha))
            passed.append('packet_envelope')
            rejects(lambda:ac.run(artifact,packets,sha,budget=1));rejects(lambda:ac.run(artifact,packets,sha,batch=0))
            passed.append('governor_envelope')
            single=ac.run(artifact,packets,sha,batch=1)
            assert single['metrics']['microbatches']==3
            np.testing.assert_allclose(single['results'][0]['logits'],got['results'][0]['logits'],atol=2e-5,rtol=0)
            passed.append('batch_one_parity')
            # Force small tile by overriding governor for direct linear unit test.
            g=ac.Governor(ac.MIN_BUDGET)
            assert g.tile(1,2,rt.D,1)==1 and g.peak_estimate<=g.budget
            passed.append('tile_budget_estimate')
    finally:rt.D,rt.HEADS,rt.FF,rt.N,rt.VOC,rt.SHAPES=original
    return passed

def benchmark(script,artifact,packet,folder,extra=()):
    rss=folder/(script.stem+'.rss')
    env=dict(os.environ,OPENBLAS_NUM_THREADS='2',OMP_NUM_THREADS='2',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONNOUSERSITE='1')
    start=time.perf_counter()
    out=subprocess.check_output(['/usr/bin/time','-f','%M','-o',str(rss),sys.executable,'-I',str(script),
                                 str(artifact),str(packet),SHA,*map(str,extra)],cwd=folder,env=env,timeout=240)
    wall=time.perf_counter()-start
    return json.loads(out),dict(elapsed_process_seconds=wall,peak_rss_kib=int(rss.read_text().strip()))

def comparison(a,b):
    a=np.asarray(a,np.float64);b=np.asarray(b,np.float64)
    assert a.shape==b.shape and np.isfinite(b).all()
    return dict(total=len(a),argmax_agreement=int((a.argmax(1)==b.argmax(1)).sum()),
                max_abs=float(np.max(np.abs(a-b))),rmse=float(np.sqrt(np.mean((a-b)**2))))

def main():
    report=dict(source=os.environ.get('GITHUB_SHA'),run=os.environ.get('GITHUB_RUN_ID'),
      status='HOLD',semantic_status='HOLD_C9_UNCHANGED',archive_sha256=SHA,
      scope='same qualified C9 row-int8 artifact; no new model inference/acquisition; author verification only')
    try:
        report['controls']=controls()
        c9=HERE.parent/'c9'
        artifact=c9/'BCE-C9-contextual-int8.zip'
        assert artifact.stat().st_size==60186815 and rt.hashfile(artifact)==SHA
        protocol=json.loads((c9/'protocol.json').read_text())
        ref=json.loads((c9/'source-observations.json').read_text())
        old=json.loads((c9/'receipt.json').read_text())
        archived=json.loads((c9/'replay-observations.json').read_text())
        packets=[{'text':r['text']} for r in protocol['rows']]+[{'text':t} for t in protocol['unsupported']]
        assert len(packets)==36 and len(ref['reference'])==32
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp);p=t/'input.json';save(p,packets)
            # Same runner, thread limits, exact task and artifact; elapsed includes
            # process startup, digest validation, staging and JSON output.
            baseline,bstat=benchmark(ENGINE/'contextual_operator.py',artifact,p,t)
            candidate,cstat=benchmark(ENGINE/'adaptive_contextual.py',artifact,p,t,(ac.DEFAULT_BUDGET,8))
            report['c9_current']=dict(bstat,internal_seconds=baseline['wall_seconds'])
            report['c10_current']=dict(cstat,**candidate['metrics'])
            report['pytorch_historical']={'seconds_32_supported':old['teacher_seconds'],
              'rss_kib_not_isolated':old['source_peak_rss_kib'],'run':old['run'],
              'scope':'same 32 supported texts, historical inference-only timing; no new teacher execution'}
            report['c9_historical']={'seconds_36':old['independent_seconds'],'run':old['run']}
            rr=candidate['results'];br=baseline['results']
            assert len(rr)==len(br)==36
            for i,(x,y,z) in enumerate(zip(rr,br,archived)):
                assert x['status']==y['status']==z['status'] and x['truth'] is None
                assert x['classification']==y['classification']==z['classification']
                assert x['artifact_sha256']==SHA
                if i<32:assert x['token_ids']==y['token_ids']==ref['token_ids'][i]
                else:assert x['status']=='UNKNOWN'
            q=[x['logits'] for x in rr[:32]]
            report['vs_c9_current']=comparison([x['logits'] for x in br[:32]],q)
            report['vs_c9_archived']=comparison([x['logits'] for x in archived[:32]],q)
            report['vs_pytorch_archived']=comparison(ref['reference'],q)
            report['unsupported_unknown']=4;report['tokenizer_parity']=32
            assert report['vs_c9_current']['max_abs']<=.001 and report['vs_c9_archived']['max_abs']<=.001
            assert report['vs_pytorch_archived']['argmax_agreement']==32 and report['vs_pytorch_archived']['rmse']<=.10 and report['vs_pytorch_archived']['max_abs']<=.30
            assert candidate['metrics']['estimated_scratch_peak']<=ac.DEFAULT_BUDGET
            # Actual Studio entry, different request structure, repeated token
            # sequences, unknown, and a tighter budget exercising dequant tiles.
            import studio
            case=[packets[0],packets[1],packets[0],packets[-1]]
            save(p,case)
            actual=studio.operate('context-adaptive',artifact=str(artifact),path=str(p),expected=SHA,budget=8*1024**2,batch=2)
            assert actual['metrics']['reused']==1 and actual['metrics']['unique']==2
            assert actual['metrics']['estimated_scratch_peak']<=8*1024**2
            assert actual['metrics']['dequant_tiles']>actual['metrics']['matrix_reads']-2
            for i,j in enumerate([0,1,0,35]):
                a,b=actual['results'][i],rr[j]
                assert a['status']==b['status'] and a['classification']==b['classification'] and a['truth'] is None
                if 'logits' in a:np.testing.assert_allclose(a['logits'],b['logits'],atol=.001,rtol=0)
            report['studio_operation']='PASS';report['studio_metrics']=actual['metrics']
            save(HERE/'observations.json',dict(c9_current=br,c10=rr,studio=actual['results']))
            report['status']='NEURAL_FIDELITY_PASS'
            report['performance_adoption']='CANDIDATE_IMPROVES_BOTH' if (
                cstat['elapsed_process_seconds']<bstat['elapsed_process_seconds'] and cstat['peak_rss_kib']<bstat['peak_rss_kib']) else 'HOLD_NO_BOTH_IMPROVEMENT'
            report['rss_reduction_percent']=100*(1-cstat['peak_rss_kib']/bstat['peak_rss_kib'])
            report['process_speedup']=bstat['elapsed_process_seconds']/cstat['elapsed_process_seconds']
    except Exception as e:
        report['error']=type(e).__name__+': '+str(e)[:1000]
        raise
    finally:
        save(HERE/'receipt.json',report);print(json.dumps(report,indent=2,allow_nan=False))
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--controls':print(json.dumps(controls()))
    else:main()
