import hashlib,json,math,os,struct,tempfile,unittest
from pathlib import Path
import compare_capture as c
import evaluator_launch as e

def floats(x):return struct.pack('<'+'f'*len(x),*x).hex()
def head(mode):return {'event':'header','mode':mode}
def end():return {'event':'end'}
def log(pos=0,token=1,vals=None):
    vals=vals or [0.0]*512
    return {'event':'logits','pos':pos,'token':token,'kv_max_after_batch':pos,'top3':c.top(vals),'f32le':floats(vals)}
class Controls(unittest.TestCase):
    def test_strict_numeric(self):
        self.assertTrue(c.numeric(floats([0]),floats([1e-5]),1)['within_strict'])
        with self.assertRaises(c.Hold):c.numeric(floats([0]),floats([2.01e-5]),1)
    def test_equal_limit_is_not_waived(self):
        with self.assertRaises(c.Hold):c.numeric(floats([0]),floats([float('nan')]),1)
        with self.assertRaises(c.Hold):c.numeric(floats([0]),floats([float('inf')]),1)
    def test_near_tie_rank_refusal(self):
        a=[0.0]*512;b=a.copy();b[3]=1e-7
        with self.assertRaises(c.Hold):c.numeric(floats(a),floats(b),512,True)
    def test_logits_rank_and_missing_position(self):
        a=[head('trace-off'),log(),end()];self.assertEqual(c.compare(a,a)['positions'],1)
        bad=[head('trace-off'),log(1),end()]
        with self.assertRaises(c.Hold):c.compare(a,bad)
        bad=[head('trace-off'),log()|{'top3':[2,1,0]},end()]
        with self.assertRaises(c.Hold):c.compare(a,bad)
    def test_prefix_recompute_position(self):
        a=[head('trace-off'),log(),log(1,2),end()];b=[head('prefix'),{'event':'prefix','length':1},log(),{'event':'prefix','length':2},log(),log(1,2),end()]
        self.assertEqual(c.compare(a,b)['positions'],2)
    def test_false_complete_stage_still_hold(self):
        a=[head('trace'),log(),{'event':'activation','pos':0,'layer':0,'stage':'Qcur_raw','ordinal':1,'ne':[1,1,1,1],'mask_candidate':False,'values_valid':True,'f32le':floats([0])},{'event':'trace_coverage','pos':0,'unresolved':[]},end()]
        r=c.compare(a,a);self.assertEqual(r['status'],'HOLD_REFERENCE');self.assertGreater(r['unresolved_stage_count'],0)
        b=[r for r in a if r['event']!='trace_coverage']
        with self.assertRaises(c.Hold):c.compare(a,b)
    def test_generation_counts(self):
        g={'event':'generation','prompt_ids':[1],'selected_ids':[],'emitted_ids':[],'emitted_hex':'','stop_reason':'CANCELLED','evaluated':0,'kv_positions':0,'unemitted_byte_count':0,'terminal_selection_count':0};a=[head('generate'),g,end()];self.assertTrue(c.compare(a,a)['generation_exact'])
        b=[head('generate'),g|{'terminal_selection_count':1},end()]
        with self.assertRaises(c.Hold):c.compare(b,b)
    def test_wrong_vocab_and_inventory(self):
        for m in ['tokenizer','inventory']:
            with self.assertRaises(c.Hold):c.compare([head(m),end()],[head(m),end()])
    def test_request_modes_and_bounds(self):
        self.assertEqual(e.request({'mode':'trace','ids':[1,3]}),b'trace\n1 3\n')
        for case in [{'mode':'trace','ids':[True]},{'mode':'trace','ids':[512]},{'mode':'generate','input_hex':'61','cap':9,'cancel_at':-1},{'mode':'tokenizer','input_hex':'0G'},{'mode':'inventory','path':'other'}]:
            with self.subTest(case=case),self.assertRaises(e.Hold):e.request(case)
    def freeze(self,case):
        f={'schema':'BCE21B1_EVALUATOR_FREEZE_V2','contract_addendum_sha256':e.ADDENDUM,'contract_addendum_independently_accepted':True,'source_sha256':e.SOURCE,'protocol_sha256':e.PROTOCOL,'upstream_revision':e.REV,'evaluator_id':'synthetic fixture only','bce_commit':'1'*40,'scope':'ONE_PRIVATE_CPU_CASE','mode':case['mode'],'external_signature_review':True,'separate_workspace':True,'explicit_model_execution_authorized':True}
        for k in ('binary_sha256','build_receipt_sha256','dependency_manifest_sha256','evaluator_declaration_sha256','owner_approval_sha256','criteria_acceptance_sha256','stage_mapping_sha256','held_out_commitment','public_suite_sha256','rights_receipt_sha256','bce_plan_sha256','bce_runtime_sha256','bce_brain_sha256'):f[k]='1'*64
        f['case_sha256']=hashlib.sha256((json.dumps(case,sort_keys=True,separators=(',',':'),ensure_ascii=True)+'\n').encode()).hexdigest();return f
    def test_freeze_is_exact_and_required(self):
        case={'mode':'inventory'};f=self.freeze(case);e.validate_freeze(f,case)
        for k,v in [('held_out_commitment',None),('source_sha256','2'*64),('external_signature_review',False),('case_sha256','2'*64),('binary_sha256','0'*64),('bce_commit','0'*40)]:
            with self.subTest(k=k),self.assertRaises(e.Hold):e.validate_freeze(f|{k:v},case)
    def test_digest_custody_and_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'f';p.write_bytes(b'fixture');h=hashlib.sha256(b'fixture').hexdigest();fd,n=e.open_verified(p,h,7);self.assertEqual(e.fd_digest(fd),(h,7));os.close(fd)
            with self.assertRaises(e.Hold):e.open_verified(p,'1'*64)
            q=Path(d)/'link';q.symlink_to(p)
            with self.assertRaises(OSError):e.open_verified(q,h)
    def test_duplicate_keys(self):
        with self.assertRaises(e.Hold):e.unique([('a',1),('a',2)])
        with self.assertRaises(c.Hold):c.unique([('a',1),('a',2)])
if __name__=='__main__':unittest.main()
