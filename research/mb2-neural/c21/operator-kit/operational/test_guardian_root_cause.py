"""Model-free local controls of qualification accounting/diagnostic contracts, not native execution."""
import json
import tempfile
import unittest
from pathlib import Path
import authority as a
import qualify_windows as q
HERE=Path(__file__).resolve().parent
HASH='a'*64
class RootCause(unittest.TestCase):
    def test_module_ascii_crlf(self):
        self.assertEqual(q.module_rows(f'{HASH} kernel32.dll\r\n{HASH} apphelp.dll\r\n'.encode()),{'kernel32.dll':HASH,'apphelp.dll':HASH})
    def test_module_duplicate_and_path_refusal(self):
        for body in (f'{HASH} a.dll\n{HASH} a.dll\n',f'{HASH} ../a.dll\n',f'{HASH} C:\\foo.dll\n',f'{HASH} x.dll extra\n',f'{"0"*64} a.dll\n',f'{HASH} x.exe\n'):
            with self.subTest(body=body),self.assertRaises(RuntimeError):q.module_rows(body.encode())
    def test_module_empty_and_cap(self):
        for body in (b'',b'X'*32769,(''.join(f'{HASH} x{i}.dll\n' for i in range(129))).encode()):
            with self.subTest(size=len(body)),self.assertRaises(RuntimeError):q.module_rows(body)
    def test_ledger_independent_after_failure(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'ledger.json';l=q.QualificationLedger(p);calls=[]
            def bad():raise RuntimeError('synthetic refusal')
            l.attempt('positive',bad)
            l.attempt('dependent',lambda:calls.append('dependent'),('positive',))
            l.attempt('independent',lambda:calls.append('independent') or True)
            self.assertEqual(calls,['independent'])
            self.assertEqual([l.results[k]['status'] for k in ('positive','dependent','independent')],['FAIL','NOT_RUN_DEPENDENCY','PASS'])
            self.assertEqual(json.loads(p.read_bytes()),l.results)
            with self.assertRaises(RuntimeError):l.require_all()
    def test_ledger_no_retry_and_all_pass(self):
        with tempfile.TemporaryDirectory() as td:
            l=q.QualificationLedger(Path(td)/'ledger.json');l.attempt('a',lambda:True);l.attempt('b',lambda:True,('a',))
            self.assertEqual(l.require_all(),{'a':'PASS','b':'PASS'})
            with self.assertRaises(RuntimeError):l.attempt('a',lambda:True)
    def create_positive(self,p):
        stdout=b'FIXTURE_ONLY_HOLD_REFERENCE\n'
        stderr=(b'SYNTHETIC_CONTEXT job=1 restricted=1\nSYNTHETIC_STAGE job-limits\nSYNTHETIC_STAGE source-handle\n'
                b'SYNTHETIC_MEMORY_DENIED 1455\nSYNTHETIC_STAGE modules-exit\nSYNTHETIC_STAGE completed\n')
        (p/'capture.jsonl').write_bytes(stdout);(p/'host.log').write_bytes(stderr)
        m={'stdout_bytes':len(stdout),'stderr_bytes':len(stderr),'elapsed_ms':100,'peak_process_bytes':1234,'peak_job_bytes':1234}
        (p/'guardian-metrics.json').write_text(json.dumps(m))
        return m
    def test_positive_exact_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);self.create_positive(p)
            q.positive_evidence(p,b'CAPTURE_ONLY_HOLD_REFERENCE\r\n',b'SYNTHETIC_SHARE_LOCK_OK\n',30000)
    def test_positive_fail_on_missing_child_or_stage(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);self.create_positive(p);(p/'capture.jsonl').write_bytes(b'wrong')
            with self.assertRaises(RuntimeError):q.positive_evidence(p,b'CAPTURE_ONLY_HOLD_REFERENCE',b'SYNTHETIC_SHARE_LOCK_OK',30000)
            self.create_positive(p);(p/'host.log').write_bytes(b'SYNTHETIC_STAGE completed')
            with self.assertRaises(RuntimeError):q.positive_evidence(p,b'CAPTURE_ONLY_HOLD_REFERENCE',b'SYNTHETIC_SHARE_LOCK_OK',30000)
    def test_positive_fail_on_metrics_and_share_refusal(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);m=self.create_positive(p)
            with self.assertRaises(RuntimeError):q.positive_evidence(p,b'CAPTURE_ONLY_HOLD_REFERENCE',b'',30000)
            for key,val in (('elapsed_ms',30001),('peak_job_bytes',512*1024*1024+1),('stderr_bytes',0)):
                self.create_positive(p);changed=dict(m);changed[key]=val;(p/'guardian-metrics.json').write_text(json.dumps(changed))
                with self.subTest(key=key),self.assertRaises(RuntimeError):q.positive_evidence(p,b'CAPTURE_ONLY_HOLD_REFERENCE',b'SYNTHETIC_SHARE_LOCK_OK',30000)
    def test_native_source_invariants_not_runtime(self):
        f=(HERE/'fixture.cpp').read_text();g=(HERE/'guardian.cpp').read_text();h=(HERE/'operational_source.hpp').read_text();w=(HERE/'watchdog.cpp').read_text();c=(HERE/'custody.hpp').read_text()
        self.assertIn('inspect_modules(nullptr,false,&std::cerr)',f)
        self.assertIn('verify_modules(expected,true,&std::cerr)',f)
        self.assertIn('MODULE_UNEXPECTED',h);self.assertIn('MODULE_MISSING',h)
        self.assertIn('found.size()==expected->size()',h)
        self.assertIn('QueryInformationJobObject(nullptr',f)
        self.assertIn('ERROR_SHARING_VIOLATION',g);self.assertIn('accounting.TotalProcesses==1',g)
        self.assertIn('terminate_confirmed(job.h,proc.h)',g);self.assertIn('terminate_confirmed(job.h,proc.h)',w)
        self.assertIn('usage.ActiveProcesses==0',c)
        self.assertNotIn('llama_model_load',f)
        self.assertIn('source_sha',g)
        self.assertTrue(a.valid(a.native_source_digest()));self.assertTrue(a.valid(a.toolset_digest()))
if __name__=='__main__':unittest.main(verbosity=2)
