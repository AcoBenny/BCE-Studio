"""C18 bounded public proof, archive competence check and same-query comparison."""
import ast,hashlib,json,sys,tempfile,time,platform,resource
from pathlib import Path
HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]/'bce-executable-memory/BCE-FCR015';sys.path.insert(0,str(ENGINE))
import progressive_compiler as pc
from fixture import make_source,oracle
from verify import verify

def git_blob(p):
    raw=p.read_bytes()
    return hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
def archived_gate():
    prior=HERE.parent
    paths=[prior/'c9/protocol.json',prior/'c9/source-observations.json',prior/'c10/observations.json']
    expected=['6a43095d3613e5bb7df28d42cfe6deee5e001359','0445efd33ae43a8aba4d156b4efc51d4c5334538','5e84b811a6fdcda51c466e17eb2c27f96b0fb60d']
    assert [git_blob(p) for p in paths]==expected
    protocol,source,compiled=[json.loads(p.read_bytes()) for p in paths]
    labels=[r['label'] for r in protocol['rows']];ref=source['reference'];runtime=compiled['c10']
    teacher=['negative' if x[0]>=x[1] else 'positive' for x in ref]
    candidate=[r['classification'] for r in runtime[:32]]
    assert len(labels)==len(teacher)==len(candidate)==32
    assert teacher==candidate
    assert all(r['truth'] is None for r in runtime)
    n=sum(x is not None for x in labels);correct=sum(y==t for y,t in zip(candidate,labels) if t is not None)
    false_accept=sum(y is not None for y,t in zip(candidate,labels) if t is None)
    assert (n,correct,false_accept)==(24,22,8)
    return dict(status='HOLD_SOURCE_COMPETENCE',teacher_agreement=32,known_correct=correct,known_total=n,ood_false_accept=false_accept,
                ood_total=8,unsupported_unknown=sum(r['status']=='UNKNOWN' for r in runtime[32:]),artifact_sha256=runtime[0]['artifact_sha256'],
                git_blobs=expected,causal_source_intervention='NOT_AVAILABLE',new_neural_forwards=0,admitted_real_cells=0)
def timed(fn,queries,repeat=20):
    start=time.perf_counter();cpu=time.process_time();last=None
    for _ in range(repeat):last=[fn(g,x) for g,x in queries]
    return last,dict(queries=len(queries)*repeat,wall_seconds=time.perf_counter()-start,cpu_seconds=time.process_time()-cpu)
def main():
    report=dict(status='SYNTHETIC_COGNITIVE_PROOF_PASS',python=sys.version,platform=platform.platform(),cases=[])
    for variant in ('good','wrong_teacher','unseen_exception'):
        source=make_source(variant);sha=pc.digest(source);start=time.perf_counter();candidate,history=pc.compile(source,sha);acquisition_seconds=time.perf_counter()-start
        # Freeze hashes before verifier looks at odd strata/oracle.
        freeze=dict(source_sha256=sha,program_sha256=pc.digest(candidate),evidence_sha256=pc.digest(history))
        start=time.perf_counter();proof=verify(source,candidate,history);proof_seconds=time.perf_counter()-start
        assert (proof['status']=='SYNTHETIC_PROOF_PASS')==(variant=='good')
        if variant=='wrong_teacher':assert proof['fidelity_gate'] and not proof['truth_gate']
        if variant=='unseen_exception':
            assert not proof['fidelity_gate'] and not proof['source_gate']
            # Additional explicit adversarial truth scope: the source's odd exception is valid,
            # but the acquisition-only compiler cannot see it. No refit or threshold relaxation.
            def truth_extra(g,x):return 1 if (g,x)==(2,19) else oracle(g,x)
            extra=verify(source,candidate,history,truth_fn=truth_extra)
            assert extra['source_gate'] and not extra['fidelity_gate'] and not extra['truth_gate']
            report['heldout_exception_control']=dict(freeze=freeze,proof=extra)
        report['cases'].append(dict(variant=variant,freeze=freeze,proof=proof,macro_errors=history['macro_errors'],
                                    micro_errors=history['micro_errors'],refined_groups=history['refined_groups'],
                                    acquisition_seconds=acquisition_seconds,proof_seconds=proof_seconds))
        if variant!='good':continue
        for name,obj in [('sample-source.json',source),('sample-program.json',candidate),('acquisition-evidence.json',history)]:
            (HERE/name).write_bytes(pc.canonical(obj))
        p=pc.Program(candidate);queries=[(g,x) for g in range(8) for x in range(64)]
        got,compiled_time=timed(p.predict,queries);direct,neural_time=timed(lambda g,x:pc.forward(source,g,x),queries)
        classical,classic_time=timed(oracle,queries)
        assert direct==got==classical
        acquired={(g,x):y for g,x,y in history['acquisition']}
        observed,lookup_time=timed(lambda g,x:acquired.get((g,x)),queries)
        assert sum(y is not None for y in observed)==256
        # Equivalent full-domain lookup uses all labels (extra source queries). No training parity claim.
        full=bytes(sum(direct[i+j]<<j for j in range(8)) for i in range(0,len(direct),8))
        table,table_time=timed(lambda g,x:(full[(64*g+x)//8]>>((64*g+x)%8))&1,queries)
        assert table==got
        flat=dict(candidate);flat.pop('thresholds');flat.pop('group_map');flat.pop('patches');flat['schema']='BCE-FLAT-COMPARISON';flat['table']=direct
        packed=dict(flat);packed.pop('table');packed['schema']='BCE-PACKED-COMPARISON';packed['table_hex']=full.hex()
        report['comparison']=dict(source_bytes=len(pc.canonical(source)),program_bytes=len(pc.canonical(candidate)),evidence_bytes=len(pc.canonical(history)),
            flat_json_bytes=len(pc.canonical(flat)),packed_json_bytes=len(pc.canonical(packed)),packed_payload_bytes=len(full),
            source_neural=neural_time,progressive=compiled_time,classical=classic_time,acquired_exact_lookup=lookup_time,full_packed_lookup=table_time,
            acquisition_lookup_coverage=256,full_packed_extra_labels=256,source_compiler_seconds=acquisition_seconds,independent_proof_seconds=proof_seconds,
            acquisition_forwards=history['acquisition_forwards'],ablation_tests=history['ablation_tests'],groups=8,domain_points=512,operators=len(candidate['thresholds']),patches=len(candidate['patches']))
        # Fresh runtime is source-independent; no fixture or oracle in subprocess.
        import subprocess,shutil
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for name in ['progressive_compiler.py','nli_operator.py','brain_container.py','gguf_inspector.py']:
                shutil.copyfile(ENGINE/name,root/name)
            shutil.copyfile(HERE/'sample-program.json',root/'program.json')
            script=root/'runner.py';script.write_text('import sys,json,pathlib\nroot=pathlib.Path(__file__).parent\nsys.path.insert(0,str(root))\nimport progressive_compiler as p\na=p.Program(p.load(root/"program.json",sys.argv[1]))\nprint(json.dumps([a.predict(g,x) for g in range(8) for x in range(64)]))\n')
            raw=subprocess.check_output([sys.executable,'-I',str(script),freeze['program_sha256']],cwd=root,timeout=10)
            assert json.loads(raw)==got
            report['fresh_source_free_replay']=len(got)
    report['archive_real_model_gate']=archived_gate()
    report['qualification_process_peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    (HERE/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='cases'},indent=2))
    print([(x['variant'],x['proof']['status'],len(x['proof']['counterexamples'])) for x in report['cases']])
if __name__=='__main__':main()
