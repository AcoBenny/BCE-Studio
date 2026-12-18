"""SYNTHETIC ONLY. Fixtures are not real model evidence or O2 signatures."""
import copy,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import operator_kit as k
from build_tokenizer import source_hashes,base,DESCRIPTION
H=lambda s:k.digest(s.encode())
def synthetic_case():return {'mode':'tokenizer','input_hex':'4142'}
def synthetic_auth(case):
    evidence={key:('SYNTHETIC NOT SIGNED '+key).encode() for key in k.FILES}
    a={'schema':'BCE21B1_PREFREEZE_AUTHORITY_V1','scope':k.SCOPE,'evaluator_id':'SYNTHETIC-NOT-OPERATOR',
       'case_sha256':k.digest(k.canonical(case)),'binary_sha256':H('binary'),'kit_sha256':H('kit'),
       'evidence_sha256':{key:k.digest(value) for key,value in evidence.items()},**k.pinned_config(),**dict.fromkeys(k.REVIEW,True)}
    return a,evidence
def synthetic_output(case):
    return {'schema':k.SCHEMA,'input_hex':case['input_hex'],'with_special':[1,65,66],'without_special':[65,66],
            'with_special_length':3,'without_special_length':2,'eligible_product_prompt':True,
            'pieces':[{'id':i,'attr':32 if i>=256 else 4,'raw_hex':f'{i-256:02x}' if i>=256 else '','eog':i==2} for i in range(512)],
            'vocab_only':True,'context_created':False,'neural_forward':False}
class Controls(unittest.TestCase):
    def setUp(self):
        self.case=synthetic_case();self.auth,self.evidence=synthetic_auth(self.case);self.result=synthetic_output(self.case)
    def authorize(self):k.validate_authority(self.auth,self.case,self.evidence,H('kit'))
    def check(self):k.check_result(self.result,self.case)
    def test_synthetic_authority(self):self.authorize()
    def test_no_o2(self):
        for key in k.REVIEW:
            with self.subTest(key=key):
                a=copy.deepcopy(self.auth);a[key]=False
                with self.assertRaises(k.Hold):k.validate_authority(a,self.case,self.evidence,H('kit'))
    def test_scope(self):
        self.auth['scope']='ONE_PRIVATE_CPU_CASE'
        with self.assertRaises(k.Hold):self.authorize()
    def test_wrong_case(self):
        self.case['input_hex']='43'
        with self.assertRaises(k.Hold):self.authorize()
    def test_hidden_not_required_and_not_accepted(self):
        self.authorize();self.auth['held_out_commitment']=H('bad dummy')
        with self.assertRaises(k.Hold):self.authorize()
    def test_wrong_evidence(self):
        self.evidence['owner-approval']=b'tampered'
        with self.assertRaises(k.Hold):self.authorize()
    def test_wrong_kit(self):
        self.auth['kit_sha256']=H('other')
        with self.assertRaises(k.Hold):self.authorize()
    def test_pin(self):
        self.auth['source_sha256']=H('other')
        with self.assertRaises(k.Hold):self.authorize()
    def test_case_api(self):
        for h in ('0','FF','zz','01'*1025):
            with self.subTest(h=h[:4]),self.assertRaises(k.Hold):k.case_payload({'mode':'tokenizer','input_hex':h})
        for mode in ('generate','trace','inventory'):
            with self.assertRaises(k.Hold):k.case_payload({'mode':mode,'input_hex':'41'})
        self.assertEqual(k.case_payload({'mode':'tokenizer','input_hex':''}),b'\n')
    def test_duplicate_json(self):
        with self.assertRaises(k.Hold):k.parse(b'{"x":1,"x":2}')
    def test_result(self):self.check()
    def test_result_lengths(self):
        self.result['with_special_length']=False
        with self.assertRaises(k.Hold):self.check()
    def test_result_id(self):
        self.result['without_special']=[False,512]
        with self.assertRaises(k.Hold):self.check()
    def test_result_missing_piece(self):
        self.result['pieces'].pop()
        with self.assertRaises(k.Hold):self.check()
    def test_result_duplicate_byte(self):
        self.result['pieces'][-1]['raw_hex']='00'
        with self.assertRaises(k.Hold):self.check()
    def test_result_forward_refused(self):
        self.result['neural_forward']=True
        with self.assertRaises(k.Hold):self.check()
    def test_result_non_ascii_scope(self):
        self.case['input_hex']='ff';self.result['input_hex']='ff'
        with self.assertRaises(k.Hold):self.check()
        self.result['eligible_product_prompt']=False;self.check()
    def test_result_wrong_attr(self):
        self.result['pieces'][0]['attr']=1024
        with self.assertRaises(k.Hold):self.check()
    def test_result_evidence_not_hidden(self):
        self.result['commitment']=H('fake')
        with self.assertRaises(k.Hold):self.check()
    def test_private_read(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'fixture.json';p.write_bytes(b'{}');p.chmod(0o600)
            self.assertEqual(k.private_read(root,'fixture.json'),b'{}')
            p.chmod(0o644)
            with self.assertRaises(k.Hold):k.private_read(root,'fixture.json')
            p.chmod(0o600);(root/'symlink').symlink_to(p)
            with self.assertRaises(OSError):k.private_read(root,'symlink')
    def test_windows_refusal_before_read(self):
        with patch.object(k.platform,'system',return_value='Windows'),patch.object(k,'private_read',side_effect=AssertionError):
            with self.assertRaises(k.Hold):k.execute(Path('does-not-exist'))
            p=k.preflight();self.assertFalse(p['execution_platform_candidate']);self.assertFalse(p['real_execution'])
    def test_preflight_has_no_private_fields(self):
        r=k.preflight()
        self.assertEqual(r['status'],'HOLD_REFERENCE')
        self.assertFalse(r['real_execution'])
        self.assertFalse(r['independence_certified'])
        self.assertNotIn('case_sha256',r)
    def test_build_not_fabricated(self):
        with self.assertRaises(k.Hold):k.verify_build({},H('binary'),source_hashes(),base.FLAGS,DESCRIPTION)
if __name__=='__main__':unittest.main(verbosity=2)
