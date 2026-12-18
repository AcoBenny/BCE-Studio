"""Model-free canonical qualification: constructed synthetic fixtures, no real model."""
import copy
import math
import unittest
import numpy as np
import capture_bce as b
import canonical_compare as m
import compare_capture as c
import contract_verify as cv
from llama_decoder import Decoder,Tokenizer

def event(e,**kw):return dict(event=e,**kw)
def wrap(schema,mode,body):return [event('header',schema=schema,mode=mode,status='NOT_CERTIFIED'),*body,event('end',status='CAPTURE_ONLY_HOLD_REFERENCE')]
def context():return event('context',requested=128,logical_limit=128,actual=256,actual_seq=256,batch=128,ubatch=128,threads=1,batch_threads=1,kv_requested='F32/F32',actual_kv_and_rope_require_host_log_review=True)
def zero(n):return b.packed(np.zeros(n,np.float32))
def log(p,t,kv):return event('logits',pos=p,token=t,kv_max_after_batch=kv,top3=[0,1,2],f32le=zero(512))
class Synthetic(Decoder):
    def __init__(self):
        self.position=0;self.poisoned=False;self.d=64;self.h=8;self.kv=4;self.hd=8;self.ff=172;self.layers=5;self.context=128
        self.eps=1e-5;self.base=10000.;self.output='output.weight';self.tokenizer=type('T',(),{'size':512})()
        self.allocate_kv()
    def rows(self,name,start,n):
        return np.ones((n,64),np.float32) if 'norm' in name else np.zeros((n,64),np.float32)
    def mat(self,name,x):
        width=512 if name=='output.weight' else 32 if name.endswith(('attn_k.weight','attn_v.weight')) else 172 if name.endswith(('ffn_gate.weight','ffn_up.weight')) else 64
        return np.zeros(width,np.float32)
def native_act(p,l,n,o,ne,op,stem,raw,**extras):
    if isinstance(stem,tuple):stem=stem[0]
    params=np.zeros(16,dtype='<f4')
    if op=='RMS':params[0]=1e-5
    if op=='SOFTMAX':params[0]=1/math.sqrt(8)
    return event('activation',pos=p,layer=l,stage=n,ordinal=o,ne=ne,nb=[4,4*ne[0],4*ne[0]*ne[1],4*ne[0]*ne[1]*ne[2]],op=op,node=stem+('-'+str(l) if l>=0 else ''),op_params_hex=params.tobytes().hex(),f32le=raw,values_valid=True,mask_candidate=False,capture_origin='SYNCHRONIZED_NODE')|extras
def fixture():
    body=[event('decoder_contract',logical_limit=128,heads=8,kv_heads=4,head_dim=8,eps=1e-5,rope_base=10000.,kv_dtype='float32')]
    b.trace(Synthetic(),[1,3],lambda e,**kw:body.append(event(e,**kw)),True)
    native=[context()]
    for p,t in enumerate([1,3]):
        native.extend(event('kv_write',pos=p,ordinal=i,slot=3+p*2) for i in range(1,6))
        slots=[3+i*2 for i in range(p+1)]
        for l in (*range(5),-1):
            for bs,ns,o,ne,sh,op,stem in (m.MAP if l>=0 else m.FINAL):
                native.append(native_act(p,l,ns,o,ne,op,stem,zero(math.prod(ne))))
            if l<0:continue
            mask=np.full(256,-np.inf,dtype='<f4');mask[slots]=0
            native.append(native_act(p,l,'mask_candidate',1,[256,1,1,1],'NONE','mask',mask.tobytes().hex(),mask_candidate=True,capture_origin='PRE_SOFTMAX_INPUT'))
            soft=np.zeros((8,256),np.float32);soft[:,slots]=1/(p+1)
            native.append(native_act(p,l,'kq',1,[256,1,8,1],'MATMUL','kq',zero(2048)))
            native.append(native_act(p,l,'kq_soft_max',1,[256,1,8,1],'SOFTMAX','kq_soft_max',b.packed(soft)))
            native.append(event('silu_probe',pos=p,layer=l,origin='UPSTREAM_STANDALONE_CPU_KERNEL_ON_CAPTURED_GATE',observed_fused_intermediate=False,product_within_strict=True,f32le=zero(172)))
            native.append(event('logical_attention',pos=p,layer=l,slots=slots,logical_keys=p+1,q_to_kv=[0,0,1,1,2,2,3,3],masked_tail_zero=True,self_consistency_only=True,kq_f32le=zero(8*(p+1)),softmax_f32le=b.packed(soft[:,slots])))
            native.append(event('kq_precision',pos=p,layer=l,acc_hint='BF16',input_k='F32',input_q='F32',output='F32',k_ne=[8,256,4,1],q_ne=[8,1,8,1],effective_accumulator_requires_independent_review=True))
        native.append(event('trace_coverage',pos=p,unresolved=['independent_silu_equivalence_mask_gqa_precision_stage_review_required'],status='HOLD_REFERENCE'))
        native.append(log(p,t,p))
    return wrap(cv.SCHEMA,'trace',native),wrap(b.SCHEMA,'trace',body)
def pair(mode,ids):
    native=[];candidate=[]
    if mode=='prefix':
        for n in range(1,len(ids)+1):
            native.extend([context(),event('prefix',length=n)]);candidate.append(event('prefix',length=n))
            for p,t in enumerate(ids[:n]):native.append(log(p,t,n-1));candidate.append(log(p,t,p))
    else:
        native=[context(),*[log(p,t,p) for p,t in enumerate(ids)]]
        candidate=[event('decoder_contract',logical_limit=128,heads=8,kv_heads=4,head_dim=8,eps=1e-5,rope_base=10000.,kv_dtype='float32'),*[log(p,t,p) for p,t in enumerate(ids)]]
    return wrap(cv.SCHEMA,mode,native),wrap(b.SCHEMA,mode,candidate)
class Tests(unittest.TestCase):
    def test_observer_parity_and_copy(self):
        class Nonzero(Synthetic):
            def rows(self,name,start,n):
                return np.full((n,64),.25,np.float32)
            def mat(self,name,x):
                return super().mat(name,x)+np.float32(np.mean(x)*.1)
        a,d=Nonzero(),Nonzero();stages=[]
        def observer(p,l,n,v):
            stages.append(n)
            if isinstance(v,np.ndarray):v[:]=99
        for t in (1,3):
            np.testing.assert_array_equal(a.step(t),d.step(t,stage_sink=observer))
            np.testing.assert_array_equal(a.k,d.k);np.testing.assert_array_equal(a.v,d.v)
        self.assertIn('ffn_silu',stages);self.assertEqual(d.position,2)
    def test_observer_error_poison(self):
        d=Synthetic()
        with self.assertRaises(RuntimeError):d.step(1,stage_sink=lambda *args:(_ for _ in ()).throw(RuntimeError()))
        self.assertTrue(d.poisoned);self.assertEqual(d.position,0)
    def test_complete_trace(self):
        a,d=fixture();r=m.compare(a,d,dict(mode='trace',ids=[1,3]));self.assertEqual(r['numeric_stage_groups'],216);self.assertEqual(r['status'],'HOLD_REFERENCE')
    def test_adversarial_trace(self):
        a,d=fixture()
        for kind in ('missing','extra','error','shape','domain','mask','near_tie','origin','ordinal','softmax'):
            x,y=copy.deepcopy(a),copy.deepcopy(d)
            try:
                st=next(r for r in y if r['event']=='stage')
                if kind=='missing':y.remove(st)
                elif kind=='extra':y.insert(-1,dict(st,stage='unmapped'))
                elif kind=='error':st['f32le']=b.packed(np.ones(64,np.float32))
                elif kind=='shape':st['shape']=[8,8]
                elif kind=='domain':next(r for r in y if r['event']=='attention_domain')['kv_head']=3
                elif kind=='mask':next(r for r in x if r.get('mask_candidate'))['f32le']=zero(256)
                elif kind=='near_tie':next(r for r in y if r['event']=='logits')['top3']=[1,0,2]
                elif kind=='origin':next(r for r in x if r['event']=='activation')['capture_origin']='RECONSTRUCTED'
                elif kind=='ordinal':next(r for r in x if r['event']=='activation')['ordinal']=2
                else:next(r for r in x if r['event']=='logical_attention')['softmax_f32le']=zero(8)
                with self.assertRaises((c.Hold,KeyError,ValueError)):m.compare(x,y,dict(mode='trace',ids=[1,3]))
            except Exception as e:self.fail(kind+': '+str(e))
    def test_campaign_and_truncated_prefix(self):
        ids=[1,3];campaign={'trace':fixture(),**{mode:pair(mode,ids) for mode in ('trace-off','prefix')}}
        self.assertEqual(m.compare_campaign(campaign,ids)['status'],'HOLD_REFERENCE')
        a,d=campaign['prefix'];d.pop(2)
        with self.assertRaises(c.Hold):m.compare(a,d,dict(mode='prefix',ids=ids))
    def test_prefix_nonterminal_mismatch(self):
        a,d=pair('prefix',[1,3]);r=[r for r in d if r['event']=='logits'][1]
        v=np.zeros(512,np.float32);v[0]=1;r['f32le']=b.packed(v)
        with self.assertRaises(c.Hold):m.compare(a,d,dict(mode='prefix',ids=[1,3]))
    def test_tokenizer_raw_and_refusal(self):
        tokens=['<unk>','<s>','</s>','▁','a']+[f'<0x{i:02X}>' for i in range(256)]+[f'x{i}' for i in range(251)]
        k=[2,3,3,1,1]+[6]*256+[1]*251
        t=Tokenizer({'tokenizer.ggml.'+n:v for n,v in dict(model='llama',tokens=tokens,scores=[0.]*512,token_type=k,bos_token_id=1,eos_token_id=2,unknown_token_id=0,add_bos_token=True,add_eos_token=False).items()})
        self.assertEqual(t.encode('a'),[1,3,4]);self.assertEqual(t.encode('a',add_special=False),[3,4]);self.assertEqual(t.raw_piece(260),b'\xff')
        for raw in (b'a',b' a',b'\xc3\xa9'):
            rows=[];b.tokenizer(t,raw,lambda e,**kw:rows.append(event(e,**kw)))
            a=copy.deepcopy([r for r in rows if r['event']!='refusal'])
            if not b.eligible(raw):a[0].update(with_special=[1,3],without_special=[3])
            native,be=wrap(cv.SCHEMA,'tokenizer',a),wrap(b.SCHEMA,'tokenizer',rows)
            self.assertEqual(m.compare(native,be,dict(mode='tokenizer',input_hex=raw.hex()))['pieces'],512)
            be[-2]['raw_hex']='00'
            with self.assertRaises(c.Hold):m.compare(native,be,dict(mode='tokenizer',input_hex=raw.hex()))
    def test_generation_schedule(self):
        case=dict(mode='generate',input_hex='61',cap=1,cancel_at=-1)
        p=[1,3];row=event('generation',prompt_ids=p,selected_ids=[0],emitted_ids=[],emitted_hex='',stop_reason='UNSUPPORTED_SPECIAL',evaluated=2,kv_positions=2,unemitted_byte_count=0,terminal_selection_count=1)
        sel=event('selection',index=0,id=0,raw_hex='',emitted_hex='')
        a=wrap(cv.SCHEMA,'generate',[context(),log(0,1,0),log(1,3,1),sel,row]);d=wrap(b.SCHEMA,'generate',copy.deepcopy(a[2:-1]))
        self.assertTrue(m.compare(a,d,case)['generation_exact'])
        d[-2]['selected_ids']=[2]
        with self.assertRaises(c.Hold):m.compare(a,d,case)
    def test_inventory_lowering_and_tamper(self):
        class FakeReader:
            index={};payload={}
            def read(self,role,off,n):return self.payload[role][off:off+n]
        class FakeDecoder:
            reader=FakeReader()
            def rows(self,role,start,n):
                ne=c.roles()[role];return np.frombuffer(self.reader.read(role,start*ne[0]*4,n*ne[0]*4),dtype='<f4').reshape(n,ne[0])
        f=FakeDecoder();off=4096
        for role,ne in c.roles().items():
            size=4*math.prod(ne);f.reader.index[role]=dict(type_id=0,dimensions=ne,bytes=size,file_offset=off)
            f.reader.payload[role]=((np.arange(size//4,dtype=np.float32)%7-3)/16).tobytes();off+=size
        rows=[];b.inventory(f,lambda e,**kw:rows.append(event(e,**kw)))
        a=wrap(cv.SCHEMA,'inventory',copy.deepcopy(rows));d=wrap(b.SCHEMA,'inventory',rows)
        self.assertEqual(m.compare(a,d,dict(mode='inventory'))['tensors'],48)
        d[1]['offset']+=32
        with self.assertRaises(c.Hold):m.compare(a,d,dict(mode='inventory'))
    def test_scripted_actual_generation_observer(self):
        from neural_generation import generate
        class Fake:
            position=0;context=128
            tokenizer=type('T',(),dict(size=512,eos=2,normal={'a':(3,0)},byte_tokens={4:65},encode=lambda self,text:[1]))()
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def metrics(self):return {}
            def step(self,token):
                self.position+=1;v=np.zeros(512,np.float32);v[3 if self.position==1 else 2]=1;return v
        selected=[];emitted=[]
        r=generate('synthetic',None,'a',4,_decoder_factory=lambda *args:Fake(),_on_selection=lambda i,t:selected.append((i,t)),on_token=emitted.append)
        self.assertEqual(selected,[(0,3),(1,2)]);self.assertEqual(r['selected_ids'],[3,2]);self.assertEqual(r['stop_reason'],'EOS');self.assertEqual(emitted[0]['piece'],'a')
    def test_strict_limit(self):
        c.numeric(zero(1),b.packed([1.999e-5]),1)
        with self.assertRaises(c.Hold):c.numeric(zero(1),b.packed([2.001e-5]),1)
    def test_freeze_holds(self):
        with self.assertRaises(gate.Hold):b.freeze({},dict(mode='inventory'))
import evaluator_launch as gate
if __name__=='__main__':unittest.main(verbosity=2)
