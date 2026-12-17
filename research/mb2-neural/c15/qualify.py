"""One focused synthetic differential and upstream block check; no network."""
import ast, hashlib, json, resource, sys, tempfile, time
from unittest.mock import Mock
from pathlib import Path
import numpy as np
from test_decoder import fixture_model,ref_logits,bc,ld
from gguf.quants import dequantize
from gguf.constants import GGMLQuantizationType

def main():
    report={'scope':'synthetic, CPU, authored independent float64 graph; upstream quant implementation only',
            'pinned_upstream':'77d428cd108ce44220489bd8539ee296d18db498',
            'logit_abs_limit':2e-5,'graphs':[],'quant_blocks':[]}
    root=Path(__file__).parent
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        for mixed in (False,True):
            source=tmp/f'{mixed}.gguf';brain=tmp/f'{mixed}.bcebrain';w=fixture_model(source,mixed)
            receipt=bc.build(source,brain);source.unlink();ids=[1,8,6,9,4]
            start=time.perf_counter();cpu=time.process_time()
            with ld.Decoder(brain,receipt['sha256']) as d:
                actual=np.stack([d.step(i) for i in ids]);metrics=d.metrics()
                for name,t in d.reader.index.items():
                    typ=t['type_id'];raw=d.reader.read(name,0,t['bytes'])
                    if typ in (2,8):
                        arr=np.frombuffer(raw,np.uint8).reshape(-1,ld.TYPES[typ][1])
                        expected=dequantize(arr,GGMLQuantizationType(typ)).reshape(-1)
                        ours=ld.dequant(raw,typ)
                        np.testing.assert_array_equal(ours,expected)
                        report['quant_blocks'].append({'tensor':name,'type':typ,'blocks':len(arr),'max_abs':float(np.max(abs(ours-expected)))})
            ref=ref_logits(w,ids)
            delta=np.abs(actual-ref);assert delta.max()<2e-5
            assert np.array_equal(actual.argmax(1),ref.argmax(1))
            assert np.array_equal(np.argsort(-actual,axis=1)[:,:3],np.argsort(-ref,axis=1)[:,:3])
            # Independent teacher-forced continuation uses each next reference token.
            continuation=[1,8]
            with ld.Decoder(brain,receipt['sha256']) as d:
                for i in continuation:next_logits=d.step(i)
                for _ in range(4):
                    ref_next=ref_logits(w,continuation)[-1]
                    assert max(abs(next_logits-ref_next))<2e-5
                    token=int(ref_next.argmax());assert int(next_logits.argmax())==token
                    continuation.append(token);next_logits=d.step(token)
            report['graphs'].append(dict(mixed=mixed,artifact=receipt,source_absent=not source.exists(),ids=ids,
                 logits=actual.tolist(),reference_logits=ref.tolist(),max_abs=float(delta.max()),rmse=float(np.sqrt(np.mean(delta**2))),
                 argmax_matches=5,top3_matches=5,teacher_forced_ids=continuation,teacher_forced_matches=4,
                 **metrics,qualification_wall_seconds=time.perf_counter()-start,qualification_cpu_seconds=time.process_time()-cpu))
            if mixed:
                # actual Studio route and callback; no Tk display needed
                tree=ast.parse((Path(ld.__file__).parent/'studio.py').read_text())
                def isolated(name,env):
                    node=next(x for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and x.name==name)
                    exec(compile(ast.Module(body=[node],type_ignores=[]),'studio.py','exec'),env);return env[name]
                operate=isolated('operate',{})
                report['studio_probe']=operate('decoder-probe',path=brain,expected=receipt['sha256'],text='ab a')
                assert report['studio_probe']['token_ids']==[1,8,6]
                dialog=Mock();submit=Mock();sha=Mock();prompt=Mock();sha.get.return_value=receipt['sha256'];prompt.get.return_value='ab a'
                callback=isolated('decoder_choose',dict(filedialog=dialog,submit=submit,decoder_sha=sha,decoder_text=prompt))
                dialog.askopenfilename.return_value='';callback();submit.assert_not_called()
                dialog.askopenfilename.return_value=str(brain);callback()
                submit.assert_called_once_with('decoder-probe',path=str(brain),expected=receipt['sha256'],text='ab a')
                report['studio_callback']='PASS (isolated actual source)'
                mod=bytearray(brain.read_bytes());mod[100]^=1;brain.write_bytes(mod)
                try:operate('decoder-probe',path=brain,expected=receipt['sha256'],text='ab a')
                except ld.DecoderError:report['tamper_refusal']=True
                else:raise AssertionError('tamper accepted')
    report['peak_process_rss_kib_linux']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    report['status']='SYNTHETIC_DIFFERENTIAL_PASS'
    report['upstream_source_sha256']={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in Path(sys.modules['gguf.quants'].__file__).parent.glob('*.py')}
    (root/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('graphs','quant_blocks')},indent=2))
if __name__=='__main__':main()
