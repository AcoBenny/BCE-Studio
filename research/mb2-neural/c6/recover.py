"""Local deterministic recovery of C6 after CI JSON tuple/list mismatch.
No teacher import/inference/download; preserve original failed CI receipt unmodified.
"""
import json,os,subprocess,sys,tempfile,time,math,hashlib
from pathlib import Path
import qualify as q
op=q.op
HERE=q.HERE
EXPECTED={
 'receipt.json':'c0a97a237250458f9d6050f5c6b5c2d39b8627b5',
 'protocol.json':'580f43b1aa0939ecd0cff5b3776ffd2ec0eaeed5',
 'observations.json':'02432e355d57fc78b18914c8a7ed50b834579832',
 'diagnostic.json':'88537574d474edcf6a9a5da3eae4f5142b83d047',
 'frozen-compilation.json':'88537574d474edcf6a9a5da3eae4f5142b83d047'
}
def load(name):
    raw=(HERE/name).read_bytes()
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==EXPECTED[name],name
    return json.loads(raw)
def main():
    receipt=load('receipt.json');p=load('protocol.json');obs=load('observations.json');a=load('diagnostic.json')
    assert load('frozen-compilation.json')==a and p==q.protocol()
    assert receipt['source']=='17ca0fdcb0b7c93b635fa095a5414a313c824533' and receipt['run']=='49996119664' and receipt['error'].startswith('AssertionError') and receipt['teacher_gate']
    assert q.controls()=='PASS'
    chosen=next(x for x in receipt['candidates'] if x.get('gate'))
    assert chosen['model']==a['model']==receipt['selected']
    assert chosen['manifest']['model.safetensors']['sha256']==a['weights']
    mapping={int(k):v for k,v in chosen['mapping'].items()}
    assert mapping=={0:'negative',1:'positive'}
    def checked(rs,oracle):
        assert len(rs)==len(oracle)
        for r,v in zip(rs,oracle):
            assert r['text']==v['text']
            logits=r['logits'];assert len(logits)==2 and all(math.isfinite(x) for x in logits)
            index=max(range(2),key=lambda j:logits[j]);assert mapping[index]==r['prediction']
            conf=1/sum(math.exp(x-logits[index]) for x in logits)
            assert abs(conf-r['confidence'])<1e-6
        return q.metrics(oracle,[r['prediction'] for r in rs])
    screen=checked(chosen['screen_observations'],p['screen'])
    assert screen==chosen['screen'] and q.competence(screen)
    teacher={s:checked(obs[s],p[s]) for s in ('fit','val','test')}
    assert teacher==receipt['teacher'] and all(q.competence(x) for x in teacher.values())
    rebuilt=q.learn(a['model'],*[[{k:r[k] for k in ('text','prediction','confidence')} for r in obs[s]] for s in ('fit','val')])
    assert rebuilt==a
    packets=[dict(text=r['text']) for r in p['test']+p['ood']]
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp);art=t/'artifact.json';art.write_bytes(op.canonical(a));pack=t/'packets.json';pack.write_bytes(op.canonical(packets))
        env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONNOUSERSITE='1')
        start=time.perf_counter()
        raw=subprocess.check_output([sys.executable,'-I',str(q.ENGINE/'review_operator.py'),str(art),str(pack),op.digest(a)],cwd=tmp,env=env,timeout=30)
        wall=time.perf_counter()-start
        result=json.loads(raw)
        assert result==[op.execute(a,x) for x in packets] and all(x['truth'] is None for x in result)
        import studio
        packet=t/'one.json';packet.write_bytes(op.canonical(packets[0]))
        assert studio.operate('review-replay',artifact=str(art),path=str(packet),expected=op.digest(a))==result[0]
    pred=[x['classification'] for x in result[:len(p['test'])]]
    metrics=q.metrics(p['test'],pred)
    n_unknown=sum(x['classification'] is None for x in result[len(p['test']):])
    fidelity=sum(x==y['prediction'] for x,y in zip(pred,obs['test']) if x is not None)
    lookup={r['text']:r['prediction'] for r in obs['fit']}
    sym={w:label for label,words in q.WORDS.items() for w in words}
    def direct(r):
        values={sym.get(w) for w in (op.features(r['text']) or [])}
        return next(iter(values)) if len(values)==1 and None not in values else None
    status='BOUNDED_TRANSFER_PASS_LOCAL_REPLAY' if metrics['wrong']==0 and metrics['covered']/metrics['total']>=.90 and fidelity/metrics['covered']>=.90 and n_unknown==len(p['ood']) else 'HOLD'
    report=dict(status=status,source_run=receipt['run'],source_commit=receipt['source'],source_job_conclusion='failure',source_controls='PASS',screen=screen,teacher=teacher,compiled=metrics,ood_unknown=n_unknown,ood_total=len(p['ood']),teacher_agreement=fidelity,fresh_process_parity=len(result),studio_operation='PASS',replay_seconds=wall,artifact_sha256=op.digest(a),artifact_bytes=len(op.canonical(a)),rules=len(a['table']),exact_lookup=q.metrics(p['test'],[lookup.get(r['text']) for r in p['test']]),symbolic_baseline=q.metrics(p['test'],[direct(r) for r in p['test']]),source_blobs=EXPECTED,no_new_inference=True,correction='JSON-native evidence lists instead of tuples; no semantic change',truth_cells_admitted=0,qualification_scope='CI real teacher competence and acquisition; local source and subprocess replay after serialization fix; not CI pass, GUI/Windows/independent review not run')
    q.save('recovery-receipt.json',report)
    if status.startswith('BOUNDED_TRANSFER_PASS'):q.save('candidate.json',a)
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
