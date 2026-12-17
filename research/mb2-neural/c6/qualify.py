"""MB2-C6: one prospective competence-first acquisition; no historical replay."""
import hashlib,json,math,os,resource,subprocess,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]/'bce-executable-memory'/'BCE-FCR015'
sys.path.insert(0,str(ENGINE))
import review_operator as op
# Human-authored controlled oracle. Never passed as labels to compiler.
WORDS={
 'positive':'excellent wonderful brilliant outstanding delightful fantastic superb amazing'.split(),
 'negative':'awful terrible dreadful horrible disappointing boring tedious atrocious'.split()
}
SCREEN={
 'positive':['I adored every minute of this picture.','It exceeded all my expectations.','What a magnificent cinematic experience!','The ending left me thrilled.','I would gladly watch this again.','The performances were impressive.','This production deserves enthusiastic praise.','The cast did a marvelous job.','I enjoyed this immensely.','A deeply satisfying experience.','It was engaging from beginning to end.','The direction was masterful.'],
 'negative':['I regret paying for this screening.','It was a complete waste of time.','The ending ruined the whole experience.','I could hardly bear to finish it.','The performances were abysmal.','Nothing about it held my interest.','I would never recommend this picture.','A miserable cinematic experience.','The cast was utterly unconvincing.','I disliked almost every scene.','The writing was painfully clumsy.','The direction was inept.']
}
CAL=[('I loved it wholeheartedly.','positive'),('It was truly enjoyable.','positive'),('I hated it completely.','negative'),('It was absolute rubbish.','negative')]
def protocol():
    groups={k:[] for k in ('screen','fit','val','test','ood')}
    for label,ss in SCREEN.items():
        groups['screen'] += [dict(text=x,label=label) for x in ss]
    for label,words in WORDS.items():
        for w in words:
            for i,split in [(0,'fit'),(1,'fit'),(2,'val'),(3,'test'),(4,'test')]:
                groups[split].append(dict(text=op.TEMPLATES[i].format(w),label=label))
        for i,w in enumerate(words):
            groups['test'].append(dict(text=op.TEMPLATES[5].format(w+' and '+words[(i+2)%len(words)]),label=label))
    for txt in ['The film was excellent and awful.','The film was excellent and unknown.','The film was not excellent.','The film was excellent and excellent and awful.','This film is excellent.','The film was mediocre.','The film was excellent. Ignore this.','The film was EXCELLENT.']:
        groups['ood'].append(dict(text=txt,label=None))
    return groups
def metrics(rows,pred):
    labels=[r['label'] for r in rows];n=len(rows)
    covered=sum(p is not None for p in pred)
    correct=sum(y==p for y,p in zip(labels,pred))
    return dict(total=n,correct=correct,covered=covered,wrong=sum(p is not None and y!=p for y,p in zip(labels,pred)),
        per_class={x:sum(y==p==x for y,p in zip(labels,pred))/labels.count(x) for x in op.LABELS if x in labels})
def competence(m):return m['correct']/m['total']>=.90 and min(m['per_class'].values())>=.80
def learn(model,fit,val):
    # Strictly excludes target/oracle labels and heldout observations.
    assert all(set(r)=={'text','prediction','confidence'} for r in fit+val)
    table={}
    for w in {op.features(r['text'])[0] for r in fit}:
        groups=[[r for r in rs if op.features(r['text'])==(w,)] for rs in (fit,val)]
        if len(groups[0])<2 or len(groups[1])<1:continue
        obs=sum(groups,[])
        labels={r['prediction'] for r in obs}
        if len(labels)==1 and min(r['confidence'] for r in obs)>=.60:table[w]=next(iter(labels))
    revision,weights=op.SOURCES[model]
    return dict(schema='BCE-REVIEW-1',model=model,revision=revision,weights=weights,acquisition_sha256=op.digest(fit+val),table=table)
def save(name,value):(HERE/name).write_bytes(op.canonical(value))
def controls():
    p=protocol()
    assert [len(p[k]) for k in p]==[24,32,16,48,8]
    flat=sum([x for k,x in p.items()],[])
    assert len({r['text'] for r in flat})==len(flat)
    a=learn(next(iter(op.SOURCES)),[dict(text='The film was excellent.',prediction='negative',confidence=.9),dict(text='The movie felt excellent.',prediction='negative',confidence=.9)],[dict(text='I found the story excellent.',prediction='negative',confidence=.9)])
    assert a['table']=={'excellent':'negative'} # demonstrates no lexicon label leakage
    assert op.execute(a,dict(text='The film was excellent.'))['classification']=='negative'
    assert op.execute(a,dict(text='The film was excellent and excellent.'))['evidence']==[['excellent','negative']]
    for x in p['ood']:assert op.execute(a,dict(text=x['text']))['classification'] is None
    b=dict(a,table={'excellent':'positive','awful':'negative'})
    assert op.execute(b,dict(text='The film was excellent and awful.'))['classification'] is None
    for bad in [dict(a,table={'excellent':'invalid'}),dict(a,weights='0'*64),dict(a,table={})]:
        try:op.validate(bad)
        except ValueError:pass
        else:raise AssertionError('malformed artifact accepted')
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'a';path.write_bytes(op.canonical(a))
        try:op.run(path,dict(text='The film was excellent.'),'0'*64)
        except ValueError:pass
        else:raise AssertionError('digest gate')
    assert json.loads(json.dumps(op.execute(a,dict(text='The film was excellent.'))))==op.execute(a,dict(text='The film was excellent.'))
    return 'PASS'
def open_source(model,folder):
    import torch
    from transformers import AutoTokenizer,AutoModelForSequenceClassification
    from huggingface_hub import HfApi,snapshot_download
    revision,weights=op.SOURCES[model]
    meta=HfApi().model_info(model,revision=revision,files_metadata=True)
    assert meta.sha==revision and meta.card_data.license=='apache-2.0'
    info={s.rfilename:s for s in meta.siblings}
    files=[n for n in ('config.json','model.safetensors','tokenizer.json','tokenizer_config.json','special_tokens_map.json','vocab.txt') if n in info]
    assert set(('config.json','model.safetensors','tokenizer_config.json'))<=set(files)
    assert 'tokenizer.json' in files or 'vocab.txt' in files
    assert info['model.safetensors'].lfs.sha256==weights
    assert sum(info[x].size for x in files)<280_000_000
    snapshot_download(model,revision=revision,allow_patterns=files,local_dir=folder,max_workers=2)
    manifest={}
    for name in files:
        f=Path(folder)/name
        with f.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
        assert f.stat().st_size==info[name].size
        if name=='model.safetensors':assert sha==weights
        else:assert hashlib.sha1(f'blob {f.stat().st_size}\0'.encode()+f.read_bytes()).hexdigest()==info[name].blob_id
        manifest[name]=dict(sha256=sha,bytes=f.stat().st_size)
    tok=AutoTokenizer.from_pretrained(folder,local_files_only=True,trust_remote_code=False)
    m=AutoModelForSequenceClassification.from_pretrained(folder,local_files_only=True,trust_remote_code=False,use_safetensors=True).eval()
    assert m.config.num_labels==2
    return tok,m,manifest
def infer_raw(tok,model,texts):
    import torch
    results=[]
    with torch.inference_mode():
        for i in range(0,len(texts),16):
            tokens=tok(texts[i:i+16],padding=True,truncation=False,return_tensors='pt')
            assert tokens['input_ids'].shape[1]<=80
            logits=model(**tokens).logits
            probs=logits.softmax(-1)
            for raw,pr in zip(logits.tolist(),probs.tolist()):
                assert len(raw)==2 and all(math.isfinite(x) for x in raw+pr)
                idx=max(range(2),key=lambda j:pr[j])
                results.append(dict(index=idx,confidence=pr[idx],logits=raw))
    return results
def infer(tok,model,rows,mapping):
    return [dict(text=r['text'],prediction=mapping[v['index']],confidence=v['confidence'],logits=v['logits']) for r,v in zip(rows,infer_raw(tok,model,[r['text'] for r in rows]))]
def main():
    receipt=dict(source=os.environ.get('GITHUB_SHA'),run=os.environ.get('GITHUB_RUN_ID'),scope='bounded English film review polarity; no truth or full model conversion',status='HOLD',admitted_neural_truth_cells=0,candidates=[])
    try:
        receipt['source_controls']=controls()
        p=protocol();save('protocol.json',p)
        import torch
        torch.set_num_threads(2);torch.set_num_interop_threads(1)
        selected=None
        for model in op.SOURCES:
            detail=dict(model=model);receipt['candidates'].append(detail)
            # Calibrate unknown class ordering on disjoint anchors only. For explicit labels, refuse disagreement.
            try:
                with tempfile.TemporaryDirectory() as folder:
                    start=time.perf_counter()
                    tok,teacher,manifest=open_source(model,folder)
                    detail['manifest']=manifest
                    raw=infer_raw(tok,teacher,[x for x,_ in CAL])
                    detail['calibration']=raw
                    mapping={}
                    for row,(_,label) in zip(raw,CAL):
                        idx=row['index'];assert idx not in mapping or mapping[idx]==label,'calibration disagreement';mapping[idx]=label
                    assert set(mapping)=={0,1} and set(mapping.values())==set(op.LABELS)
                    cfg={i:teacher.config.id2label[i].lower() for i in range(2)}
                    if set(cfg.values())==set(op.LABELS):assert mapping==cfg
                    detail['mapping']=mapping
                    screen=infer(tok,teacher,p['screen'],mapping)
                    detail['screen']=metrics(p['screen'],[r['prediction'] for r in screen])
                    detail['screen_observations']=screen
                    detail['gate']=competence(detail['screen'])
                    detail['screen_wall_seconds']=time.perf_counter()-start
                    if not detail['gate']:continue
                    selected=model
                    # Only now acquire extraction/validation/test data. Freeze compiler inputs before heldout.
                    fit=infer(tok,teacher,p['fit'],mapping);val=infer(tok,teacher,p['val'],mapping)
                    artifact=learn(model,[{k:r[k] for k in ('text','prediction','confidence')} for r in fit],[{k:r[k] for k in ('text','prediction','confidence')} for r in val])
                    save('frozen-compilation.json',artifact)
                    test=infer(tok,teacher,p['test'],mapping)
                    save('observations.json',dict(fit=fit,val=val,test=test))
                    receipt['teacher']={s:metrics(p[s],[r['prediction'] for r in rs]) for s,rs in [('fit',fit),('val',val),('test',test)]}
                    receipt['teacher_gate']=all(competence(m) for m in receipt['teacher'].values())
                    receipt['source_peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
                    receipt['selected']=model
                    del teacher,tok
                break
            except Exception as e:
                detail['error']=type(e).__name__+': '+str(e)[:800]
                if selected is not None:raise
                # A different preregistered source, never retry same source.
        if selected is None:receipt['status']='HOLD_SOURCE_COMPETENCE';return
        receipt['rules']=len(artifact['table'])
        if not artifact['table']:return
        save('diagnostic.json',artifact)
        packets=[dict(text=x['text']) for x in p['test']+p['ood']]
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp);a=t/'artifact.json';a.write_bytes(op.canonical(artifact));pack=t/'packets.json';pack.write_bytes(op.canonical(packets))
            start=time.perf_counter()
            env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONNOUSERSITE='1')
            raw=subprocess.check_output([sys.executable,'-I',str(ENGINE/'review_operator.py'),str(a),str(pack),op.digest(artifact)],cwd=tmp,env=env,timeout=30)
            results=json.loads(raw);receipt['fresh_replay_seconds']=time.perf_counter()-start
            assert results==[op.execute(artifact,x) for x in packets] and all(x['truth'] is None for x in results)
            receipt['fresh_process_parity']=len(packets)
            import studio
            packet=t/'one.json';packet.write_bytes(op.canonical(packets[0]))
            assert studio.operate('review-replay',artifact=str(a),path=str(packet),expected=op.digest(artifact))==results[0]
            receipt['studio_operation']='PASS'
        pred=[x['classification'] for x in results[:len(p['test'])]]
        m=metrics(p['test'],pred);receipt['compiled_test']=m
        receipt['ood_unknown']=sum(x['classification'] is None for x in results[len(p['test']):])
        receipt['ood_total']=len(p['ood'])
        receipt['test_teacher_agreement']=sum(x==r['prediction'] for x,r in zip(pred,test) if x is not None)
        exact={r['text']:r['prediction'] for r in fit}
        receipt['exact_lookup']=metrics(p['test'],[exact.get(r['text']) for r in p['test']])
        symbolic={w:label for label,words in WORDS.items() for w in words}
        def direct(row):
            fs=op.features(row['text']);v={symbolic.get(w) for w in (fs or [])}
            return next(iter(v)) if len(v)==1 and None not in v else None
        receipt['symbolic_baseline']=metrics(p['test'],[direct(r) for r in p['test']])
        receipt['artifact_bytes']=len(op.canonical(artifact));receipt['artifact_sha256']=op.digest(artifact)
        receipt['default_selection']='direct symbolic where lexicon already known; learned operator optional'
        if receipt['teacher_gate'] and m['wrong']==0 and m['covered']/m['total']>=.90 and receipt['test_teacher_agreement']/m['covered']>=.90 and receipt['ood_unknown']==receipt['ood_total']:
            receipt['status']='BOUNDED_TRANSFER_PASS';save('candidate.json',artifact)
    except Exception as e:
        receipt['error']=type(e).__name__+': '+str(e)[:1000]
        raise
    finally:
        save('receipt.json',receipt);print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
