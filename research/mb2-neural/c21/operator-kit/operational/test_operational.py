"""Model-free focused tests: no model, actual operator authority, hidden set or native build."""
import copy,json,os,shutil,subprocess,tempfile,unittest
from pathlib import Path
import authority as a
import campaign as c
import prepare_windows as w
class Operational(unittest.TestCase):
    def test_source_pins_and_no_path_load(self):
        src=w.generate()
        for name in ('tokenizer_windows.cpp','capture_windows.cpp'):
            text=src[name]
            self.assertIn('operational::admit(argc,argv)',text)
            self.assertIn('custody.verify()',text)
            self.assertNotIn('llama_model_load_from_file(',text)
            self.assertNotIn('/proc/self/fd/',text)
            self.assertNotIn('pread(',text)
        self.assertIn('gguf_init_from_file_ptr',src['tokenizer_profile_windows.hpp'])
        self.assertIn('operational::read_at(source',src['capture_windows.cpp'])
        self.assertIn('win_o2::load_model(source,true)',src['tokenizer_windows.cpp'])
    def test_anchor_drift(self):
        with self.assertRaises(ValueError):w.replace('xx','x','z')
    def test_admission_order_and_output(self):
        s=(Path(__file__).parent/'guardian.cpp').read_text()
        self.assertLess(s.index('AssignProcessToJobObject'),s.index('ResumeThread'))
        for term in ('CreateRestrictedToken','PROC_THREAD_ATTRIBUTE_HANDLE_LIST','CREATE_SUSPENDED','JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE','JOB_OBJECT_LIMIT_JOB_MEMORY','FILE_FLAG_OPEN_REPARSE_POINT','SE_DACL_PROTECTED','CREATE_NEW','n<=cap-total','TerminateJobObject','IMAGE_LOAD_PREFER_SYSTEM32'):
            self.assertIn(term,s)
    def test_fixture_compile_time_separation(self):
        p=Path(__file__).parent
        guard=(p/'guardian.cpp').read_text();fixture=(p/'fixture.cpp').read_text()
        self.assertIn('#ifdef BCE_SYNTHETIC_GUARDIAN',guard)
        self.assertIn('require(mode=="fixture"',guard)
        self.assertIn('input_size=32',guard)
        self.assertIn('win_o2::fixture_probe(argv[2])',fixture)
        self.assertNotIn('load_model(',fixture)
        for option in ('"timeout"','"stdout"','"stderr"','VirtualAlloc'):self.assertIn(option,fixture)
    def test_deadline_total_and_case(self):
        now=[0.0];d=c.Deadline(total=12,per=5,clock=lambda:now[0])
        d.begin();now[0]=4;self.assertEqual(d.remaining(),1)
        now[0]=5
        with self.assertRaises(a.Hold):d.remaining()
        d.begin();now[0]=9;self.assertEqual(d.remaining(),1)
        now[0]=10;d.begin();self.assertEqual(d.remaining(),2)
        now[0]=12
        with self.assertRaises(a.Hold):d.begin()
    def test_budget_not_relaxed(self):
        for total,per in ((1801,300),(1800,301),(0,1)):
            with self.assertRaises(a.Hold):c.Deadline(total,per)
    def test_case_refusal(self):
        for x in (dict(mode='generate',input_hex='00',cap=9,cancel_at=-1),dict(mode='trace',ids=[512]),dict(mode='tokenizer',input_hex='zz'),dict(mode='inventory',extra=True)):
            with self.assertRaises(a.Hold):a.request(x)
    def test_hidden_missing_refused_without_generating_hidden_set(self):
        with self.assertRaises(a.Hold):c.hidden_cases(dict(schema='BCE_O3_HIDDEN_V1',valid=[],invalid=[],teacher=[]))
    def test_authority_unsigned_no_access(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'authority.json').write_bytes(b'{}');os.chmod(root/'authority.json',0o600)
            with self.assertRaises(a.Hold):a.packet(root,'1'*64,'O3_ONE_OFFLINE_CPU_CAMPAIGN',None,None,None,None,lambda:1)
    def test_freeze_mismatch_and_absent_evidence(self):
        case=dict(mode='inventory');fake={'evaluator_id':'SYNTHETIC_NOT_AN_APPOINTMENT','held_out_commitment':'e'*64}
        f=dict(schema='BCE21B1_EVALUATOR_FREEZE_V2',scope='ONE_PRIVATE_CPU_CASE',mode='inventory',source_sha256=a.SOURCE,protocol_sha256=a.PROTOCOL,contract_addendum_sha256=a.ADDENDUM,upstream_revision=a.REV,bce_brain_sha256=a.BRAIN,public_suite_sha256=a.PUBLIC,evaluator_id=fake['evaluator_id'],case_sha256=a.sha(a.canonical(case)),held_out_commitment='e'*64,bce_commit='1'*40)
        for k in ('binary_sha256','stage_mapping_sha256','bce_plan_sha256','bce_runtime_sha256','canonical_toolset_sha256'):f[k]='d'*64
        ev={k:'b'*64 for k in a.COMMON}
        for field,n in [('build_receipt_sha256','build-receipt.json'),('dependency_manifest_sha256','dependency-manifest.json'),('evaluator_declaration_sha256','evaluator-declaration.json'),('owner_approval_sha256','owner-approval.json'),('criteria_acceptance_sha256','criteria-acceptance.json'),('rights_receipt_sha256','rights-receipt.json')]:f[field]=ev[n]
        for k in ('external_signature_review','contract_addendum_independently_accepted','separate_workspace','explicit_model_execution_authorized'):f[k]=True
        a.freeze(f,case,fake,ev) # schema fixture only, cannot call packet/signatures
        for key in ('binary_sha256','held_out_commitment','criteria_acceptance_sha256','case_sha256'):
            changed=dict(f);changed[key]='0'*64
            with self.assertRaises(a.Hold):a.freeze(changed,case,fake,ev)
    def test_evidence_bytes_tamper(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'receipt.json';p.write_bytes(b'{}');os.chmod(p,0o600)
            auth={'files':{'receipt.json':a.sha(b'{}')}}
            self.assertEqual(a.bound(p.parent,auth,p.name),b'{}')
            p.write_bytes(b'{"changed":true}')
            with self.assertRaises(a.Hold):a.bound(p.parent,auth,p.name)
    def test_detached_signatures_only_synthetic(self):
        exe=Path(shutil.which('openssl')).resolve()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);payload=b'SYNTHETIC signature test only; no authorization'
            pins=[]
            for role in ('owner','evaluator'):
                key=root/(role+'.key');pub=root/(role+'.pem');sig=root/(role+'.sig')
                subprocess.run([exe,'genpkey','-algorithm','RSA','-pkeyopt','rsa_keygen_bits:2048','-out',key],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
                subprocess.run([exe,'pkey','-in',key,'-pubout','-out',pub],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
                subprocess.run([exe,'dgst','-sha256','-sign',key,'-out',sig],input=payload,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
                for path in (pub,sig):os.chmod(path,0o600)
                pins.append(a.sha(pub.read_bytes()))
            digest=a.sha(exe.read_bytes())
            a.verify_signatures(root,payload,exe,digest,*pins,lambda:5)
            with self.assertRaises(a.Hold):a.verify_signatures(root,payload+b'x',exe,digest,*pins,lambda:5)
            with self.assertRaises(a.Hold):a.verify_signatures(root,payload,exe,digest,pins[0],pins[0],lambda:5)
    def test_public_request_contract_and_toolset(self):
        public=a.parse(a.read(a.ROOT/'evaluator-freeze/PUBLIC-SUITE.json'))
        self.assertEqual(len(public['cases']),38)
        for row in public['cases']:
            self.assertEqual(a.sha(a.canonical(row['case'])),row['case_sha256']);a.request(row['case'])
        self.assertTrue(a.valid(a.toolset_digest()))
    def test_actual_output_cap(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            with self.assertRaises(a.Hold):
                c.run([__import__('sys').executable,'-c','import os;os.write(1,b"x"*16384);os.fsync(1);os.write(1,b"x")'],c.Deadline(total=5,per=5),p/'out',p/'err',cap=4096)
            self.assertLessEqual((p/'out').stat().st_size,4096)
    def test_actual_process_timeout_and_no_retry_output(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);d=c.Deadline(total=.2,per=.2)
            with self.assertRaises((a.Hold,subprocess.TimeoutExpired)):
                c.run([__import__('sys').executable,'-c','import time;time.sleep(10)'],d,p/'out',p/'err',cap=4096)
            self.assertTrue((p/'out').exists())
            with self.assertRaises(FileExistsError):c.run([__import__('sys').executable,'-c','print(1)'],c.Deadline(),p/'out',p/'err',cap=4096)
if __name__=='__main__':unittest.main(verbosity=2)
