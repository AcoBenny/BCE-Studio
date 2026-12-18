"""V2 private trace contract checks. Not an independent verdict or BCE mapping."""
import math
import struct
from collections import Counter
import compare_capture as c

SCHEMA='BCE21B1_CAPTURE_CANDIDATE_V2'
EXPECTED_LAYERS=5
def need(ok,why):c.need(ok,why)
def records_by_key(records,event,fields):
    return c.table(records,event,lambda r:tuple(r[x] for x in fields))

def check_contexts(records,mode):
    contexts=[r for r in records if r['event']=='context']
    logs=[r for r in records if r['event']=='logits']
    expected=0
    if mode in ('trace','trace-off'):expected=1
    elif mode=='prefix':expected=len([r for r in records if r['event']=='prefix'])
    elif mode=='generate':expected=int(bool(logs))
    need(len(contexts)==expected,'native context count')
    for r in contexts:
        for k,v in {'requested':128,'logical_limit':128,'actual':256,'actual_seq':256,'batch':128,'ubatch':128,'threads':1,'batch_threads':1}.items():
            need(type(r.get(k))is int and r[k]==v,'context contract '+k)
        need(r.get('kv_requested')=='F32/F32' and r.get('actual_kv_and_rope_require_host_log_review') is True,'context evidence')

def check_trace(records,positions):
    # Raw native capture is mandatory; normalized evidence is checked, not trusted as a substitute.
    layers={(p,l) for p in range(positions) for l in range(5)}
    acts=records_by_key(records,'activation',('pos','layer','stage','ordinal'))
    silu=records_by_key(records,'silu_probe',('pos','layer'))
    attn=records_by_key(records,'logical_attention',('pos','layer'))
    prec=records_by_key(records,'kq_precision',('pos','layer'))
    writes=records_by_key(records,'kv_write',('pos','ordinal'))
    need(set(silu)==set(attn)==set(prec)==layers,'V2 evidence stage coverage')
    need(set(writes)=={(p,i) for p in range(positions) for i in range(1,6)},'V2 K-write coverage')
    slot_history=[]
    def act(p,l,stage,ne):
        r=acts.get((p,l,stage,1))
        need(r is not None and r.get('ne')==ne and r.get('values_valid') is True,'V2 raw stage missing/shape')
        return r
    for p in range(positions):
        slot=writes[p,1]['slot']
        need(type(slot)is int and 0<=slot<256 and slot not in slot_history,'V2 physical slot identity')
        need(all(writes[p,i]['slot']==slot for i in range(1,6)),'V2 slot disagreement')
        slot_history.append(slot)
        for l in range(5):
            s,a,k=silu[p,l],attn[p,l],prec[p,l]
            need(s.get('origin')=='UPSTREAM_STANDALONE_CPU_KERNEL_ON_CAPTURED_GATE' and s.get('observed_fused_intermediate') is False and s.get('product_within_strict') is True,'SiLU origin/claim')
            actual=c.f32(s['f32le'],172)
            up=c.f32(act(p,l,'ffn_up',[172,1,1,1])['f32le'],172)
            fused=c.f32(act(p,l,'ffn_swiglu',[172,1,1,1])['f32le'],172)
            act(p,l,'ffn_gate',[172,1,1,1])
            need(all(abs(x*y-z)<c.LIMIT for x,y,z in zip(actual,up,fused)),'SiLU product inconsistent')
            need(k.get('acc_hint')=='BF16' and k.get('input_k')==k.get('input_q')==k.get('output')=='F32' and k.get('k_ne')==[8,256,4,1] and k.get('q_ne')==[8,1,8,1] and k.get('effective_accumulator_requires_independent_review') is True,'KQ precision evidence')
            r=act(p,l,'mask_candidate',[256,1,1,1])
            need(r.get('mask_candidate') is True and r.get('capture_origin')=='PRE_SOFTMAX_INPUT','mask not pre-consumption')
            raw=bytes.fromhex(r['f32le'])
            need(len(raw)==1024,'mask bytes')
            for i in range(256):
                need(raw[4*i:4*i+4]==(struct.pack('<f',0.0) if i in slot_history else struct.pack('<f',-math.inf)),'raw causal mask mismatch')
            need(a.get('slots')==slot_history and a.get('logical_keys')==p+1 and a.get('q_to_kv')==[0,0,1,1,2,2,3,3] and a.get('masked_tail_zero') is True and a.get('self_consistency_only') is True,'logical attention identity')
            for stage,field in [('kq','kq_f32le'),('kq_soft_max','softmax_f32le')]:
                r=act(p,l,stage,[256,1,8,1])
                v=c.f32(r['f32le'],2048);projected=[v[h*256+i] for h in range(8) for i in slot_history]
                need(struct.pack('<'+'f'*len(projected),*projected).hex()==a[field],'raw logical projection mismatch')
                if stage=='kq_soft_max':
                    need(all(v[h*256+i]==0 for h in range(8) for i in range(256) if i not in slot_history),'nonzero padded softmax')
            act(p,l,'kqv',[8,1,8,1])
    return {'silu_probes':len(silu),'logical_attention_records':len(attn),'precision_records':len(prec),'kv_writes':len(writes)}

def validate(records,positions=None):
    if records[0].get('schema')!=SCHEMA:return None
    mode=records[0]['mode'];check_contexts(records,mode)
    if mode=='trace':
        need(type(positions)is int and 1<=positions<=128,'missing V2 position coverage')
        return check_trace(records,positions)
    return {}
