"""C16 frozen gates: exact greedy ID sequence, C15 max absolute logit delta 2e-5."""
import ast, hashlib, json, os, shutil, subprocess, sys, tempfile, unittest, time, resource, platform
from pathlib import Path
from unittest.mock import Mock
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'c15'))
from test_decoder import fixture_model,ref_logits,TOK,bc,ld
import neural_generation as ng

MIXED=HERE.parent/'c15/tiny-mixed.bcebrain'
SHA='233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911'
THRESHOLD=2e-5
RECORDS=[]

def ref_generate(weights,ids,limit,context=16):
    seq=list(ids);chosen=[];logits=[];text=''
    while len(chosen)<limit and len(seq)<context:
        row=ref_logits(weights,seq)[-1];logits.append(row)
        token=int(np.argmax(row));chosen.append(token)
        if token==2:return chosen,text,'EOS',logits
        if token in (0,1):return chosen,text,'UNSUPPORTED_SPECIAL',logits
        text+=TOK[token].replace('▁',' ');seq.append(token)
    return chosen,text,'TOKEN_LIMIT' if len(chosen)==limit else 'CONTEXT_LIMIT',logits

class GenerationTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def make(self,mixed=False):
        source=self.root/'source.gguf';target=self.root/'model.bcebrain'
        weights=fixture_model(source,mixed);sha=bc.build(source,target)['sha256'];source.unlink()
        return target,sha,weights
    def test_autoregressive(self):
        for mixed in (False,True):
            with self.subTest(mixed=mixed):
                brain,sha,w=self.make(mixed)
                for prompt,ids,limit in [('ab',[1,8],8),('ab a',[1,8,6],8),('a',[1,6],8),('ab',[1,8],2)]:
                    expected,text,stop,rows=ref_generate(w,ids,limit)
                    events=[];actual=ng.generate(brain,sha,prompt,limit,on_token=events.append,trace=True)
                    self.assertEqual(actual['selected_ids'],expected)
                    self.assertEqual(actual['text'],text)
                    self.assertEqual(actual['stop_reason'],stop)
                    delta=float(np.max(abs(np.asarray(actual['logits'])-np.asarray(rows))))
                    self.assertLess(delta,THRESHOLD)
                    RECORDS.append(dict(case=('mixed' if mixed else 'f32'),prompt=prompt,limit=limit,reference_ids=expected,reference_text=text,reference_stop=stop,max_abs=delta,actual=actual))
                    self.assertEqual(''.join(e['piece'] for e in events),text)
                    self.assertEqual(ng.generate(brain,sha,prompt,limit)['selected_ids'],expected)
                brain.unlink();shutil.rmtree(bc.stage_path(brain))
    def test_cancel_and_reset(self):
        calls=[]
        result=ng.generate(MIXED,SHA,'ab',8,cancel=lambda:bool(calls),on_token=calls.append)
        self.assertEqual(result['stop_reason'],'CANCELLED');self.assertEqual(len(calls),1)
        result=ng.generate(MIXED,SHA,'ab',8,cancel=lambda:True)
        self.assertEqual(result['stop_reason'],'CANCELLED');self.assertEqual(result['selected_ids'],[])
        self.assertEqual(ng.generate(MIXED,SHA,'ab',1)['selected_ids'],[9])
    def test_context_limit(self):
        r=ng.generate(MIXED,SHA,' '.join(['a']*15),4)
        self.assertEqual(r['stop_reason'],'CONTEXT_LIMIT');self.assertEqual(r['selected_ids'],[])
        with self.assertRaises(ld.DecoderError):ng.generate(MIXED,SHA,' '.join(['a']*16),4)
        one=ng.generate(MIXED,SHA,' '.join(['a']*14),8)
        self.assertEqual(one['stop_reason'],'CONTEXT_LIMIT');self.assertEqual(len(one['generated_ids']),1)
    def test_refusals(self):
        for limit in [0,-1,513,True,1.5]:
            with self.assertRaises(ld.DecoderError):ng.generate(MIXED,SHA,'ab',limit)
        for text in ['?', 'a  b','<s>','é','']:
            with self.assertRaises(ld.DecoderError):ng.generate(MIXED,SHA,text,3)
        p=self.root/'bad.bcebrain';raw=bytearray(MIXED.read_bytes());raw[100]^=1;p.write_bytes(raw)
        with self.assertRaises(ld.DecoderError):ng.generate(p,SHA,'ab',2)
        with self.assertRaises(ld.DecoderError):ng.generate(MIXED,'0'*64,'ab',2)
    def test_eos_and_special(self):
        # Actual generation loop with deterministic controlled decoder logits.
        class Stub:
            context=16;position=0
            tokenizer=type('Tok',(),dict(eos=2,bos=1,unk=0,normal={'a':(4,0)},encode=lambda self,text:[1,4]))()
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def step(self,token):
                self.position+=1;return np.array(self.row,dtype=np.float32)
            def metrics(self):return {}
        from unittest.mock import patch
        for id,stop in [(2,'EOS'),(1,'UNSUPPORTED_SPECIAL'),(0,'UNSUPPORTED_SPECIAL'),(4,'TOKEN_LIMIT')]:
            stub=Stub();stub.row=[0]*10;stub.row[id]=1;events=[]
            with patch.object(ng,'Decoder',return_value=stub):
                r=ng.generate('unused','a'*64,'a',1,on_token=events.append)
            self.assertEqual(r['selected_ids'],[id]);self.assertEqual(r['stop_reason'],stop)
            self.assertEqual(r['text'],'a' if id==4 else '')
            self.assertEqual(len(events),1 if id==4 else 0)
    def test_actual_eos_and_tie(self):
        import gguf_inspector as gg
        source=self.root/'source.gguf'
        w=fixture_model(source)
        data=bytearray(source.read_bytes())
        report=gg.inspect_model(source);offset=next(t['file_offset'] for t in report['tensors'] if t['name']=='output.weight')
        original=w['output.weight'].copy()
        # The winning row for this prefix is positive; move it to EOS, zero others.
        reference=ref_logits(w,[1,8])[-1];winner=int(reference.argmax());self.assertGreater(reference[winner],0)
        for name,ids in [('eos',[2]),('tie',[2,4])]:
            matrix=np.zeros_like(original)
            for i in ids:matrix[i]=original[winner]
            data[offset:offset+matrix.nbytes]=matrix.astype('<f4').tobytes();source.write_bytes(data)
            brain=self.root/(name+'.bcebrain');sha=bc.build(source,brain)['sha256'];source.unlink()
            w['output.weight']=matrix
            expected,text,stop,rows=ref_generate(w,[1,8],3)
            r=ng.generate(brain,sha,'ab',3,trace=True)
            self.assertEqual(r['selected_ids'],[2]);self.assertEqual(r['stop_reason'],'EOS');self.assertEqual(r['text'],'')
            self.assertEqual(r['selected_ids'],expected)
            delta=float(np.max(abs(np.asarray(r['logits'])-np.asarray(rows))));self.assertLess(delta,THRESHOLD)
            RECORDS.append(dict(case=name,reference_ids=expected,max_abs=delta,actual=r))
    def test_fresh_isolated_process(self):
        sandbox=self.root/'sandbox';sandbox.mkdir()
        for name in ['neural_generation.py','llama_decoder.py','brain_container.py','gguf_inspector.py']:
            shutil.copyfile(Path(ng.__file__).parent/name,sandbox/name)
        shutil.copyfile(MIXED,sandbox/'brain.bcebrain')
        runner=sandbox/'runner.py'
        runner.write_text('''import sys,json,pathlib,resource
root=pathlib.Path(__file__).parent
sys.path.insert(0,str(root))
def guard(event,args):
    if event.startswith("socket."):raise RuntimeError("network denied")
    if event=="open" and isinstance(args[0],(str,bytes)) and str(args[0]).lower().endswith(".gguf"):raise RuntimeError("source denied")
sys.addaudithook(guard)
import socket
try: socket.socket()
except RuntimeError: pass
else: raise AssertionError('socket guard failed')
try: open(root/'missing.gguf','rb')
except RuntimeError: pass
else: raise AssertionError('source guard failed')
import neural_generation as ng
events=[]
r=ng.generate(root/'brain.bcebrain','233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911','ab',3,on_token=events.append)
print(json.dumps(dict(result=r,events=events,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,source_files=list(map(str,root.glob("*.gguf"))),audit_guards_tested=True)))
''')
        r=subprocess.run([sys.executable,'-I',str(runner)],cwd=sandbox,env={'PATH':os.environ.get('PATH',''),'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'},capture_output=True,text=True,timeout=30,check=True)
        proof=json.loads(r.stdout)
        self.assertEqual(proof['source_files'],[]);self.assertEqual(proof['result']['stop_reason'],'TOKEN_LIMIT');self.assertTrue(proof['audit_guards_tested'])
        self.assertEqual(proof['result']['selected_ids'],ng.generate(MIXED,SHA,'ab',3)['selected_ids'])
        self.assertEqual(''.join(x['piece'] for x in proof['events']),proof['result']['text'])
        RECORDS.append(dict(case='fresh_process',**proof))
    def test_studio_dispatch(self):
        studio=Path(ng.__file__).parent/'studio.py';tree=ast.parse(studio.read_text())
        fn=next(x for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and x.name=='operate')
        env={};exec(compile(ast.Module(body=[fn],type_ignores=[]),'studio.py','exec'),env)
        r=env['operate']('brain-generate',path=MIXED,expected=SHA,text='ab',max_new_tokens=2)
        self.assertEqual(r['selected_ids'],ng.generate(MIXED,SHA,'ab',2)['selected_ids'])
        fn=next(x for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and x.name=='load_generate')
        dlg=Mock();submit=Mock();stop=Mock();sha=Mock();sha.get.return_value=SHA;prompt=Mock();prompt.get.return_value='ab';limit=Mock();limit.get.return_value='2'
        env=dict(busy=False,load_limit=limit,load_sha=sha,load_prompt=prompt,filedialog=dlg,submit=submit,stop_generation=stop,messagebox=Mock())
        exec(compile(ast.Module(body=[fn],type_ignores=[]),'studio.py','exec'),env)
        dlg.askopenfilename.return_value='';env['load_generate']();submit.assert_not_called()
        dlg.askopenfilename.return_value=str(MIXED);env['load_generate']()
        submit.assert_called_once_with('brain-generate',path=str(MIXED),expected=SHA,text='ab',max_new_tokens=2,cancel=stop.is_set)
        env['busy']=True;env['load_generate']();self.assertEqual(submit.call_count,1)
if __name__=='__main__':
    result=unittest.main(verbosity=2,exit=False).result
    if result.wasSuccessful():
        (HERE/'qualification.json').write_text(json.dumps(dict(status='SYNTHETIC_GENERATION_PASS',fixture_sha=SHA,threshold=THRESHOLD,tests=result.testsRun,
          python=sys.version,numpy=np.__version__,platform=platform.platform(),records=RECORDS),indent=2)+'\n')
    sys.exit(0 if result.wasSuccessful() else 1)
