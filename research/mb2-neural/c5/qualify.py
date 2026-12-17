"""One prospective bounded real NLI acquisition; no historical replay."""
import collections,hashlib,json,math,os,resource,shutil,subprocess,sys,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]/'bce-executable-memory'/'BCE-FCR015'
sys.path.insert(0,str(ENGINE))
import nli_operator as n
# No target labels are passed to compiler. Each split uses disjoint noun/attribute sets.
SETS={
 'fit':[('lamp','chair','clean','warm'),('desk','shelf','dusty','heavy'),('table','cabinet','shiny','cold')],
 'validation':[('door','window','dry','old'),('bench','stool','damp','new')],
 'test':[('box','basket','smooth','bright'),('clock','mirror','dark','smooth'),('rug','mat','smooth','light')]
}
def corpus():
    rows=[]
    for split,groups in SETS.items():
        for i,(noun,other,attr,diff) in enumerate(groups):
            for key in n.KEYS:
                same,attribute,p,h=map(int,key)
                def sentence(x,y,neg):
                    return f"The {x} "+("isn't " if split=='test' and neg else 'is not ' if neg else 'is ')+y+'.'
                pair=dict(premise=sentence(noun,attr,p),hypothesis=sentence(noun if same else other,attr if attribute else diff,h))
                assert n.signature(**dict(p=pair['premise'],h=pair['hypothesis']))==key
                rows.append(dict(split=split,group=i,key=key,pair=pair))
    return rows
# Independent, authored logical comparator. Not passed into compile_table.
def oracle(key):
    s,a,p,h=key
    return ('entailment' if p==h else 'contradiction') if s==a=='1' else 'neutral'
def compile_table(fit,val):
    assert all(r['split']=='fit' for r in fit) and all(r['split']=='validation' for r in val)
    table={}
    for k in n.KEYS:
        groups=[[r for r in rows if r['key']==k] for rows in (fit,val)]
        if any(not v for v in groups):continue
        obs=groups[0]+groups[1]
        labels={r['prediction'] for r in obs}
        if len(labels)==1 and min(r['confidence'] for r in obs)>=.60:
            table[k]=next(iter(labels))
    return dict(schema='BCE-NLI-CONTROLLED-1',model=n.MODEL,revision=n.REV,weights=n.WEIGHTS,acquisition_sha256=n.digest(fit+val),table=table)
def metrics(rows,pred):
    expected=[oracle(r['key']) for r in rows]
    z=len(rows);covered=sum(p is not None for p in pred)
    correct=sum(a==b for a,b in zip(expected,pred))
    return dict(total=z,covered=covered,correct=correct,wrong=covered-correct,
      class_accuracy={x:sum(a==b==x for a,b in zip(expected,pred))/expected.count(x) for x in n.LABELS})
def source_gate(m):return m['correct']/m['total']>=.90 and min(m['class_accuracy'].values())>=.80
def write(name,obj):(HERE/name).write_bytes(n.canonical(obj))
def check_source():
    artifact=dict(schema='BCE-NLI-CONTROLLED-1',model=n.MODEL,revision=n.REV,weights=n.WEIGHTS,acquisition_sha256='0'*64,table={'1100':'neutral'})
    pairs=corpus()
    assert len(pairs)==128 and len({(r['pair']['premise'],r['pair']['hypothesis']) for r in pairs})==128
    vocab=[{v for group in SETS[k] for v in group} for k in SETS]
    assert all(not vocab[i]&vocab[j] for i in range(3) for j in range(i))
    assert n.execute(artifact,pairs[12]['pair'])['truth'] is None
    pair=dict(premise='The lamp is clean.',hypothesis='The lamp is clean.')
    assert n.execute(artifact,pair)['relation']=='neutral' # intentionally wrong: no hardcoded oracle
    assert n.execute(artifact,dict(premise='The unknown is clean.',hypothesis=pair['hypothesis']))['status']=='UNKNOWN'
    assert n.execute(artifact,dict(premise=pair['premise'],hypothesis='The lamp is not clean.'))['status']=='UNKNOWN'
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'a';p.write_bytes(n.canonical(artifact))
        assert n.run(p,pair,n.digest(artifact))['relation']=='neutral'
        try:n.run(p,pair,'0'*64)
        except ValueError:pass
        else:raise AssertionError('digest gate')
    for bad in [dict(artifact,table={'0000':'yes'}),dict(artifact,model='wrong'),dict(artifact,table={})]:
        try:n.validate(bad)
        except ValueError:pass
        else:raise AssertionError('artifact gate')
    # No oracle-coded label: fit/val agree on intentionally wrong candidate; disagreement drops cell.
    a=dict(split='fit',key='1100',prediction='neutral',confidence=.9)
    b=dict(a,split='validation')
    assert compile_table([a],[b])['table']=={'1100':'neutral'}
    assert compile_table([a],[dict(b,prediction='entailment')])['table']=={}
    return 'PASS'
def acquire(rows,folder):
    import torch
    from huggingface_hub import HfApi,snapshot_download
    from transformers import AutoTokenizer,AutoModelForSequenceClassification
    torch.set_num_threads(2);torch.set_num_interop_threads(1)
    names=['config.json','model.safetensors','tokenizer.json','tokenizer_config.json','special_tokens_map.json','merges.txt','vocab.json']
    meta=HfApi().model_info(n.MODEL,revision=n.REV,files_metadata=True)
    assert meta.sha==n.REV and meta.card_data.license=='apache-2.0'
    info={s.rfilename:s for s in meta.siblings}
    assert info['model.safetensors'].lfs.sha256==n.WEIGHTS
    assert sum(info[x].size for x in names)<340_000_000
    snapshot_download(n.MODEL,revision=n.REV,allow_patterns=names,local_dir=folder,max_workers=2)
    manifest={}
    for name in names:
        f=Path(folder)/name
        with f.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
        assert f.stat().st_size==info[name].size
        if name=='model.safetensors':assert sha==n.WEIGHTS
        else:assert hashlib.sha1(f'blob {f.stat().st_size}\0'.encode()+f.read_bytes()).hexdigest()==info[name].blob_id
        manifest[name]=dict(sha256=sha,bytes=f.stat().st_size)
    write('model-manifest.json',manifest)
    tokenizer=AutoTokenizer.from_pretrained(folder,local_files_only=True,trust_remote_code=False)
    model=AutoModelForSequenceClassification.from_pretrained(folder,local_files_only=True,trust_remote_code=False,use_safetensors=True).eval()
    assert tuple(model.config.id2label[i].lower() for i in range(3))==n.LABELS
    start=time.perf_counter()
    with torch.inference_mode():
        for i in range(0,len(rows),16):
            batch=rows[i:i+16]
            tokens=tokenizer([r['pair']['premise'] for r in batch],[r['pair']['hypothesis'] for r in batch],return_tensors='pt',padding=True,truncation=False)
            assert tokens['input_ids'].shape[1]<=64
            logits=model(**tokens).logits
            probs=logits.softmax(-1)
            for row,raw,pr in zip(batch,logits.tolist(),probs.tolist()):
                assert all(math.isfinite(x) for x in raw+pr)
                idx=max(range(3),key=lambda j:pr[j])
                row.update(prediction=n.LABELS[idx],confidence=pr[idx],logits=raw)
    return dict(seconds=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,torch=torch.__version__)
def main():
    receipt=dict(source=os.environ.get('GITHUB_SHA'),run=os.environ.get('GITHUB_RUN_ID'),scope='controlled NLI transfer; no world truth or LLM equivalence',status='HOLD',admitted_neural_truth_cells=0)
    try:
        receipt['source_controls']=check_source()
        rows=corpus()
        write('protocol.json',rows)
        with tempfile.TemporaryDirectory() as folder:receipt['inference']=acquire(rows,folder)
        write('observations.json',rows)
        splits={s:[r for r in rows if r['split']==s] for s in SETS}
        receipt['teacher']={s:metrics(rs,[r['prediction'] for r in rs]) for s,rs in splits.items()}
        receipt['teacher_gate']=all(source_gate(m) for m in receipt['teacher'].values())
        artifact=compile_table(splits['fit'],splits['validation'])
        receipt['rule_count']=len(artifact['table'])
        receipt['direct_baseline']=metrics(splits['test'],[oracle(r['key']) for r in splits['test']])
        if not artifact['table']:return
        write('diagnostic.json',artifact)
        test=splits['test']
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp);a=t/'artifact.json';p=t/'pairs.json';a.write_bytes(n.canonical(artifact))
            pairs=[r['pair'] for r in test]+[dict(premise='The robot is flying.',hypothesis='The robot is flying.')]
            p.write_bytes(n.canonical(pairs))
            start=time.perf_counter()
            env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONNOUSERSITE='1')
            raw=subprocess.check_output([sys.executable,'-I',str(ENGINE/'nli_operator.py'),str(a),str(p),n.digest(artifact)],cwd=tmp,env=env,timeout=30)
            execution=json.loads(raw)
            receipt['fresh_replay_seconds']=time.perf_counter()-start
            assert execution==[n.execute(artifact,x) for x in pairs] and execution[-1]['status']=='UNKNOWN' and all(x['truth'] is None for x in execution)
            import studio
            packet=t/'one.json';packet.write_bytes(n.canonical(pairs[0]))
            assert studio.operate('nli-replay',artifact=str(a),path=str(packet),expected=n.digest(artifact))==execution[0]
            receipt['fresh_stdlib_replay_parity']=len(pairs)
            receipt['studio_operation']='PASS'
        pred=[x['relation'] for x in execution[:-1]]
        m=metrics(test,pred)
        receipt['compiled_test']=m
        receipt['test_teacher_agreement']=sum(x==r['prediction'] for x,r in zip(pred,test) if x is not None)
        receipt['artifact_bytes']=len(n.canonical(artifact));receipt['artifact_sha256']=n.digest(artifact)
        # No test-driven fitting or threshold changes. Independent direct rule is preferred
        # for this exact grammar; replayable teacher candidate is optional only.
        if receipt['teacher_gate'] and m['wrong']==0 and m['covered']/m['total']>=.90 and receipt['test_teacher_agreement']/m['covered']>=.90:
            receipt['status']='BOUNDED_TRANSFER_PASS';write('candidate.json',artifact)
        receipt['default_selection']='direct symbolic alternative; teacher artifact optional, no mandatory adoption'
    except Exception as e:
        receipt['error']=type(e).__name__+': '+str(e)[:1000]
        raise
    finally:
        write('receipt.json',receipt);print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
