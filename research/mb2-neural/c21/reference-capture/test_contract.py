import unittest, hashlib, struct, math, copy
from pathlib import Path
import compare_capture as c
import contract_verify as cv
import evaluator_launch as e
from test_controls import Controls,head,end,log

class Contract(unittest.TestCase):
    def context(self):
        return {'event':'context','requested':128,'logical_limit':128,'actual':256,'actual_seq':256,'batch':128,'ubatch':128,'threads':1,'batch_threads':1,'kv_requested':'F32/F32','actual_kv_and_rope_require_host_log_review':True}
    def test_capacity_exact(self):
        row=self.context();cv.check_contexts([row],'trace')
        for k,v in [('actual',128),('actual_seq',512),('logical_limit',256),('requested',256),('batch',256),('kv_requested','BF16/F32')]:
            with self.subTest(k=k),self.assertRaises(c.Hold):cv.check_contexts([row|{k:v}],'trace')
    def test_v2_missing_stage_not_hidden(self):
        a=[head('trace')|{'schema':cv.SCHEMA},self.context(),log(),end()]
        with self.assertRaises(c.Hold):c.compare(a,a)
    def test_v2_legacy_not_interchangeable(self):
        a=[head('trace-off')|{'schema':cv.SCHEMA},self.context(),log(),end()]
        b=[head('trace-off'),log(),end()]
        self.assertEqual(c.compare(a,a)['status'],'HOLD_REFERENCE')
        with self.assertRaises(c.Hold):c.compare(a,b)
    def test_v2_context_count(self):
        for rows,mode in [([], 'trace'),([self.context(),self.context()],'trace-off'),([self.context()],'inventory')]:
            with self.assertRaises(c.Hold):cv.check_contexts(rows,mode)
    def test_complete_native_contract_fixture_and_tamper(self):
        def f(xs):return struct.pack('<'+'f'*len(xs),*xs).hex()
        rows=[]
        for i in range(1,6):rows.append({'event':'kv_write','pos':0,'ordinal':i,'slot':17})
        for l in range(5):
            def act(stage,ne,data,**meta):
                rows.append({'event':'activation','pos':0,'layer':l,'stage':stage,'ordinal':1,'ne':ne,'values_valid':True,'f32le':f(data),**meta})
            x=[2.0]*172;up=[3.0]*172;act('ffn_gate',[172,1,1,1],x);act('ffn_up',[172,1,1,1],up);act('ffn_swiglu',[172,1,1,1],[6.0]*172)
            raw=[-math.inf]*256;raw[17]=0.0
            act('mask_candidate',[256,1,1,1],raw,mask_candidate=True,capture_origin='PRE_SOFTMAX_INPUT')
            scores=[0.0]*2048;probs=[0.0]*2048
            for h in range(8):scores[h*256+17]=float(h);probs[h*256+17]=1.0
            act('kq',[256,1,8,1],scores);act('kq_soft_max',[256,1,8,1],probs);act('kqv',[8,1,8,1],[0.0]*64)
            rows.extend([{'event':'silu_probe','pos':0,'layer':l,'origin':'UPSTREAM_STANDALONE_CPU_KERNEL_ON_CAPTURED_GATE','observed_fused_intermediate':False,'product_within_strict':True,'f32le':f(x)},
                         {'event':'logical_attention','pos':0,'layer':l,'slots':[17],'logical_keys':1,'q_to_kv':[0,0,1,1,2,2,3,3],'masked_tail_zero':True,'self_consistency_only':True,'kq_f32le':f(list(map(float,range(8)))),'softmax_f32le':f([1.0]*8)},
                         {'event':'kq_precision','pos':0,'layer':l,'acc_hint':'BF16','input_k':'F32','input_q':'F32','output':'F32','k_ne':[8,256,4,1],'q_ne':[8,1,8,1],'effective_accumulator_requires_independent_review':True}])
        self.assertEqual(cv.check_trace(rows,1),{'silu_probes':5,'logical_attention_records':5,'precision_records':5,'kv_writes':5})
        for event,field,val in [('kv_write','slot',99),('silu_probe','observed_fused_intermediate',True),('logical_attention','q_to_kv',[0,1,2,3,0,1,2,3]),('kq_precision','acc_hint','F32'),('logical_attention','kq_f32le',f([0.0]*8)),('silu_probe','f32le',f([0.0]*172))]:
            bad=copy.deepcopy(rows);next(r for r in bad if r['event']==event)[field]=val
            with self.subTest(event=event,field=field),self.assertRaises(c.Hold):cv.check_trace(bad,1)
    def test_addendum_digest_and_refusals(self):
        assert hashlib.sha256((Path(__file__).parent.parent/'REFERENCE-CONTRACT-ADDENDUM.md').read_bytes()).hexdigest()==e.ADDENDUM
        case={'mode':'inventory'};f=Controls().freeze(case);e.validate_freeze(f,case)
        for k,v in [('schema','BCE21B1_EVALUATOR_FREEZE_V1'),('contract_addendum_sha256','1'*64),('contract_addendum_independently_accepted',False)]:
            with self.assertRaises(e.Hold):e.validate_freeze(f|{k:v},case)
if __name__=='__main__':unittest.main()
