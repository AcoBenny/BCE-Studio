"""Boundary fixtures only: no Windows/engine/LLM calls."""
import json,tempfile,threading,unittest
from pathlib import Path
from types import SimpleNamespace
import mb2_qualify as Q

class FakeJob:
    def __init__(self):self.lock=threading.RLock();self.snapshot={'can_run':True};self.calls=[]
    def start(self,m):self.calls.append(m)
    def state(self):return {}

class Tests(unittest.TestCase):
    def test_one_attempt(self):
        holder=[]; job=Q.one_job(FakeJob,holder)(); self.assertEqual(holder,[job]);self.assertFalse(job.state()['qualification_attempted'])
        with self.assertRaises(ValueError):job.start('3')
        job.start('1'); self.assertEqual(job.calls,['1'])
        with self.assertRaises(ValueError):job.start('2')
    def test_preflight_hold(self):
        job=Q.one_job(FakeJob,[])();job.snapshot['can_run']=False
        with self.assertRaises(ValueError):job.start('2')
        self.assertFalse(job.attempted);self.assertEqual(job.calls,[])
    def test_no_operation(self):
        with tempfile.TemporaryDirectory() as d:
            w=Path(d); self.stage(w); r={'report_sha256':{}}
            Q.collect(w,None,lambda *a: self.fail('unexpected renderer'),r)
            self.assertEqual(r['status'],'HOLD_NO_OPERATION')
    def stage(self,w):
        (w/'stage-result.json').write_text(json.dumps({'status':'SOURCE_STAGED','files':351,'manifest_blob':'83478c285234a055728d36708e2c4bf5a1357840','engine_sha256':Q.ENGINE}))
        (w/'hardware-preflight.json').write_text(json.dumps({'sample':{},'gpu':{'devices':[]},'can_run':True}))
    def test_incomplete(self):
        with tempfile.TemporaryDirectory() as d:
            w=Path(d);self.stage(w);r={'report_sha256':{}}
            Q.collect(w,SimpleNamespace(attempted=True,mode='2',state=lambda:{'busy':True,'status':'RUNNING'}),lambda *a:self.fail('unexpected renderer'),r)
            self.assertEqual(r['status'],'HOLD_OPERATION_INCOMPLETE')
    def test_reject_false_native_status(self):
        with tempfile.TemporaryDirectory() as d:
            w=Path(d);self.stage(w);p=w/'run-a';p.mkdir();(p/'product-result.json').write_text(json.dumps({'engine_sha256':Q.ENGINE,'native':'NOT_RUN'}));r={'report_sha256':{}}
            with self.assertRaises(ValueError):Q.collect(w,SimpleNamespace(attempted=True,mode='1',path=p,state=lambda:{'busy':False,'status':'COMPLETE'}),lambda *a:self.fail('unexpected renderer'),r)
    def fixture(self,w,mode):
        self.stage(w); p=w/'run-a';p.mkdir(); paired=mode=='2'
        d=p/'paired/native' if paired else p/'native';d.mkdir(parents=True)
        n={'status':'PASS_NATIVE_LINK','binding':{'engine_sha256':Q.ENGINE},'context':{'result_packet':{}},'evidence':{},'cost':{}}
        (d/'result.json').write_text(json.dumps(n))
        row={'backend':'native-cpu','status':'DISPATCHED','device':'CPU','attempts':1}
        pval={'engine_sha256':Q.ENGINE,'native':'PASS_NATIVE_LINK','status':'PAIRED_OBSERVATION_COMPLETE' if paired else 'PASS_DETERMINISTIC_FIXTURE','dispatch':[row],'model_calls':2 if paired else 0,'model_dispatch':[row,row] if paired else []}
        (p/'product-result.json').write_text(json.dumps(pval))
        answers=[{'goal':g,'status':'UNKNOWN' if i==1 else 'OK','values':[] if i==1 else ['8'],'verified':i!=1} for i,g in enumerate(Q.EXPECTED)]
        if paired:
            (p/'paired/result.json').write_text(json.dumps({'status':'PAIRED_OBSERVATION_COMPLETE','native':'PASS_NATIVE_LINK','model_attempts':2,'model_identity':{'gguf_sha256':'a'*64,'context':2048},'cognitive':{'answers':answers,'correct':True,'cost':{'total_tokens':10}},'baseline':{'correct':False,'schema_valid':True,'cost':{'total_tokens':20}}}))
        job=SimpleNamespace(attempted=True,mode=mode,path=p,state=lambda:{'busy':False,'status':'COMPLETE'})
        return job,answers
    def test_deterministic_summary_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            w=Path(d);job,answers=self.fixture(w,'1');r={'report_sha256':{}}
            Q.collect(w,job,lambda n,g:answers,r)
            self.assertEqual(r['status'],'DETERMINISTIC_OBSERVATION_RECORDED');self.assertEqual(r['llm'],'NOT_RUN')
            self.assertEqual(r['resource_route'],'OBSERVED_CPU_DISPATCH');self.assertIsNone(r['hardware']['gpu_engine_budget_bytes'])
    def test_paired_summary_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            w=Path(d);job,answers=self.fixture(w,'2');r={'report_sha256':{}}
            Q.collect(w,job,lambda n,g:answers,r)
            self.assertEqual(r['status'],'PAIRED_OBSERVATION_RECORDED');self.assertEqual(r['model_calls'],2)
            self.assertFalse(r['baseline']['correct']);self.assertEqual(r['cognitive']['cost']['total_tokens'],10)
    def test_wrong_native_answer_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            w=Path(d);job,answers=self.fixture(w,'1');answers[0]['values']=['9'];r={'report_sha256':{}}
            with self.assertRaises(ValueError):Q.collect(w,job,lambda n,g:answers,r)
    def test_linked_report(self):
        with tempfile.TemporaryDirectory() as d:
            w=Path(d);(w/'actual').write_text('{}');(w/'report').symlink_to(w/'actual')
            with self.assertRaises(ValueError):Q.load(w,'report',{})

if __name__=='__main__':unittest.main()
