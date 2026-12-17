"""One focused C4 archived-activation diagnostic; no new model calls."""
import copy,hashlib,json,math,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]/'bce-executable-memory'/'BCE-FCR015'
sys.path.insert(0,str(ROOT))
import contrast_compiler as c,semantic_bridge as s
import studio
HERE=Path(__file__).resolve().parent
PARTS=ROOT.parent/'converter-evidence'/'archives'
checks=[]
def check(name,ok):
    if not ok:raise AssertionError(name)
    checks.append(name)
def refuses(fn):
    try:fn()
    except ValueError:return True
    return False
def run():
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp);archive=tmp/'real.zip'
        parts=sorted(PARTS.glob('BCE-UCA-MCC-008-real-semantic-evidence.zip.part*'))
        require=len(parts)==11
        if not require:raise ValueError('archive parts')
        with archive.open('xb') as f:
            for p in parts:f.write(p.read_bytes())
        groups=c.load_archive(archive)
        check('exact_real_archive',hashlib.sha256(archive.read_bytes()).hexdigest()==s.SOURCE and len(groups)==60)
        check('subject_split',len({r['subject'] for r in groups if r['phase']=='fit'} & {r['subject'] for r in groups if r['phase']=='test'})==0)
        selected,dense,candidates=c.train(groups);a=selected['artifact'];d=dense['artifact']
        check('fixed_candidate_set',len(candidates)==12)
        # Test rows removed entirely: selection must be identical.
        sel2,_,_=c.train([r for r in groups if r['phase']!='test'])
        check('test_excluded_from_selection',s.canonical(sel2['artifact'])==s.canonical(a))
        val=[r for r in groups if r['phase']=='validation'];test=[r for r in groups if r['phase']=='test']
        def evaluate(art,rows):
            scores=[s.execute(art,c.packet(art,r))['scores'] for r in rows]
            return c.metrics(rows,scores,art['min_score'],art['min_gap'])
        test_metric=evaluate(a,test);dense_metric=evaluate(d,test)
        vm,t,g=c.tune(val,[r['source_scores'] for r in val])
        source_metric=c.metrics(test,[r['source_scores'] for r in test],t,g)
        check('test_coverage',test_metric['n']==20 and test_metric['known']==16 and test_metric['none']==4)
        # Actual source Studio compile + extract + replay.
        path=tmp/'artifact.json'
        receipt=studio.operate('semantic-compile',path=str(archive),target=str(path))
        check('Studio_compile',path.read_bytes()==s.canonical(a) and receipt['admitted_neural_cells']==0)
        r=test[0];packet_path=tmp/'input.json'
        studio.operate('semantic-input',path=str(archive),artifact=str(path),subject=r['subject'],template=r['template'],target=str(packet_path))
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        out=studio.operate('semantic-replay',path=str(packet_path),artifact=str(path),expected=digest)
        check('Studio_replay',out==s.execute(a,c.packet(a,r)) and out['truth'] is None)
        check('Studio_wrong_digest',refuses(lambda:studio.operate('semantic-replay',path=str(packet_path),artifact=str(path),expected='0'*64)))
        # Fresh stdlib-only process, replay frozen executable artifact, not trainer.
        inputs=[c.packet(a,r) for r in test];batch=tmp/'batch.json';batch.write_bytes(s.canonical(inputs))
        code="import sys,json;sys.path.insert(0,sys.argv[1]);import semantic_bridge as s;a=s.read(sys.argv[2]);xs=json.load(open(sys.argv[3]));o=[s.execute(a,x) for x in xs];assert not any(k in sys.modules for k in ('torch','numpy','transformers','contrast_compiler'));print(json.dumps(o))"
        replay=json.loads(subprocess.check_output([sys.executable,'-I','-S','-B','-c',code,str(ROOT),str(path),str(batch)],text=True))
        check('fresh_model_free_replay',replay==[s.execute(a,x) for x in inputs] and len(replay)==20)
        check('quarantine_all',all(o['truth'] is None and o['admitted_neural_cells']==0 and o['status']=='QUARANTINED' for o in replay))
        # Dense independent arithmetic expansion of sparse encoding.
        w=[0.0]*s.DIM
        for j,v in a['weights']:w[j]=v*a['scale']
        check('expanded_numeric_parity',all(abs(math.fsum(v*x for v,x in zip(w,packet['vectors'][i]))-a['bias'][packet['template']][i]-out['scores'][i])<1e-8 for packet,out in zip(inputs,replay) for i in range(4)))
        for name,change in [
            ('admission_refused',lambda x:x.update(admitted=1)),
            ('source_refused',lambda x:x.update(source='0'*64)),
            ('duplicate_weight_refused',lambda x:x['weights'].__setitem__(1,x['weights'][0])),
            ('nan_weight_refused',lambda x:x['weights'][0].__setitem__(1,float('nan')))]:
            bad=copy.deepcopy(a);change(bad);check(name,refuses(lambda:s.execute(bad,inputs[0])))
        bad=copy.deepcopy(inputs[0]);bad['layer']=99
        check('wrong_layer',refuses(lambda:s.execute(a,bad)))
        bad=copy.deepcopy(inputs[0]);bad['vectors'][0].pop()
        check('wrong_dimension',refuses(lambda:s.execute(a,bad)))
        bad=copy.deepcopy(inputs[0]);bad['categories'].reverse()
        check('wrong_prompt_order',refuses(lambda:s.execute(a,bad)))
        check('unknown_not_truth',s.decide([0,0,0,0],-1,0) is None)
        # Commit only the compact model; archive contains exact input vectors.
        (HERE/'candidate.json').write_bytes(s.canonical(a))
        return dict(status='PASS',semantic='HOLD_SOURCE_COMPETENCE',admitted_neural_cells=0,checks=checks,
                    artifact_sha256=digest,source_sha256=s.SOURCE,selected=dict(k=selected['k'],centered=selected['centered'],layer=a['layer'],bytes=selected['bytes'],validation=selected['validation'],test=test_metric),
                    dense=dict(bytes=dense['bytes'],validation=dense['validation'],test=dense_metric),
                    source_baseline=dict(validation=vm,test=source_metric),
                    candidate_validation=[dict(k=x['k'],centered=x['centered'],layer=x['artifact']['layer'],bytes=x['bytes'],metrics=x['validation']) for x in candidates],
                    replay_groups=len(replay),new_model_forwards=0,scope='previously observed archived entities; supervised activation readout, no independent semantic admission',
                    head=os.getenv('GITHUB_SHA'),run=os.getenv('GITHUB_RUN_ID'),
                    code_sha256={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ('semantic_bridge.py','contrast_compiler.py','studio.py')})
if __name__=='__main__':
    try:out=run()
    except Exception as e:
        print(json.dumps(dict(status='FAIL',checks=checks,error=repr(e),head=os.getenv('GITHUB_SHA'),run=os.getenv('GITHUB_RUN_ID'))));raise
    print(json.dumps(out,indent=2))
