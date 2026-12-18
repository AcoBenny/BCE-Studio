"""Strict canonical BCE/native comparison; matches do not establish independence."""
import argparse
import json
import math
from pathlib import Path
import struct
import sys
import capture_bce as b
import compare_capture as c
import contract_verify as cv
import evaluator_launch as gate

need=c.need
# BCE stage, native stage, ordinal, native shape, BCE array shape, native op, native node stem.
MAP=[
 ('attn_rms','rms_unweighted',1,[64,1,1,1],[64],'RMS','norm'),
 ('attn_norm','attn_norm',1,[64,1,1,1],[64],'MUL','attn_norm'),
 ('q_raw','Qcur_raw',1,[64,1,1,1],[64],'MATMUL','Qcur'),
 ('k_raw','Kcur_raw',1,[32,1,1,1],[32],'MATMUL','Kcur'),
 ('v_raw','Vcur_raw',1,[32,1,1,1],[32],'MATMUL','Vcur'),
 ('q_rope','Qcur_rope',1,[8,8,1,1],[8,8],'ROPE','Qcur'),
 ('k_rope','Kcur_rope',1,[8,4,1,1],[4,8],'ROPE','Kcur'),
 ('kqv','kqv',1,[8,1,8,1],[8,8],'MATMUL','kqv'),
 ('kqv_out','kqv_out',1,[64,1,1,1],[64],'CONT','kqv_out'),
 ('attn_out','attn_out',1,[64,1,1,1],[64],'MATMUL','attn_out'),
 ('ffn_inp','ffn_inp',1,[64,1,1,1],[64],'ADD','ffn_inp'),
 ('ffn_rms','rms_unweighted',2,[64,1,1,1],[64],'RMS','norm'),
 ('ffn_norm','ffn_norm',1,[64,1,1,1],[64],'MUL','ffn_norm'),
 ('ffn_gate','ffn_gate',1,[172,1,1,1],[172],'MATMUL','ffn_gate'),
 ('ffn_up','ffn_up',1,[172,1,1,1],[172],'MATMUL','ffn_up'),
 ('ffn_swiglu','ffn_swiglu',1,[172,1,1,1],[172],'GLU','ffn_swiglu'),
 ('ffn_down','ffn_down',1,[64,1,1,1],[64],'MATMUL','ffn_out'),
 ('layer_residual','layer_residual',1,[64,1,1,1],[64],'ADD',('l_out','ffn_out'))]
FINAL=[('final_rms','final_rms_unweighted',1,[64,1,1,1],[64],'RMS','norm'),('result_norm','result_norm',1,[64,1,1,1],[64],'MUL','result_norm'),('result_output','result_output',1,[512,1,1,1],[512],'MATMUL','result_output')]
def events(z,e):return [r for r in z if r['event']==e]
def singleton(z,e):
    x=events(z,e);need(len(x)==1,'missing/duplicate '+e);return x[0]
def keys(z,e,*fields):return c.table(z,e,lambda r:tuple(r[x] for x in fields))
def schema(z,name,mode):
    need(z[0]['event']=='header' and z[-1]['event']=='end' and len(events(z,'header'))==len(events(z,'end'))==1,'capture envelope')
    need(z[0].get('schema')==name and z[0].get('mode')==mode and z[0].get('status')=='NOT_CERTIFIED' and z[-1].get('status')=='CAPTURE_ONLY_HOLD_REFERENCE','capture schema')
    common={'header','end'}
    included={'inventory':{'tensor','row_dot','inventory_complete'},'tokenizer':{'tokenize','piece','refusal'},'generate':{'generation','selection','refusal','logits','context'},'trace':{'logits','activation','logical_attention','trace_coverage','kq_precision','silu_probe','kv_write','context','decoder_contract','stage','attention_domain'},'trace-off':{'logits','context','decoder_contract'},'prefix':{'logits','context','prefix'}}[mode]
    native_only={'activation','logical_attention','trace_coverage','kq_precision','silu_probe','kv_write','context'}
    bce_only={'decoder_contract','stage','attention_domain'}
    included-=bce_only if name==cv.SCHEMA else native_only
    need(all(r['event'] in common|included for r in z),'unexpected event')
def native_node(r,ne,op,stem,l):
    need(r['ne']==ne and r['op']==op and r['values_valid'] is True and r['mask_candidate'] is False and r['capture_origin']=='SYNCHRONIZED_NODE','native stage shape/operator/origin')
    stems=stem if isinstance(stem,tuple) else (stem,)
    need(r['node'] in tuple(s+('-'+str(l) if l>=0 else '') for s in stems),'native node identity')
    nb=r['nb'];need(type(nb)is list and len(nb)==4 and all(type(v)is int and v>0 for v in nb) and nb[0]==4 and max(nb)<=262144 and 4+sum((n-1)*v for n,v in zip(ne,nb))<=262144,'F32 layout')
    params=bytes.fromhex(r['op_params_hex']);need(len(params)==64,'native op parameter coverage')
    return params
def teacher(z,ids,prefix,native):
    logs=[];i=0
    if prefix:
        for n in range(1,len(ids)+1):
            # exact fresh prefix order and every returned logit, not just last.
            i0=i
            if native:
                need(i<len(z) and z[i]['event']=='context','fresh native prefix context');i+=1
            need(i<len(z) and z[i]['event']=='prefix' and z[i]['length']==n,'prefix coverage/order');i+=1
            for p in range(n):
                need(i<len(z) and z[i]['event']=='logits','prefix logits coverage')
                r=z[i];i+=1;validate_log(r,p,ids[p],n-1 if native else p)
            logs.append(r)
        need(i==len(z),'extra prefix evidence')
    else:
        logs=events(z,'logits');need(len(logs)==len(ids),'teacher schedule length')
        for p,(r,t) in enumerate(zip(logs,ids)):validate_log(r,p,t,p)
    return logs
def validate_log(r,p,t,kv):
    need(type(r['pos']) is type(r['token']) is type(r['kv_max_after_batch']) is int and (r['pos'],r['token'],r['kv_max_after_batch'])==(p,t,kv),'teacher/logit schedule')
    need(r['top3']==c.top(c.f32(r['f32le'],512)),'top3 inconsistent')
def compare_logs(a,d):
    need(len(a)==len(d),'logit coverage');m=0
    for r,s in zip(a,d):
        c.exact(r,s,('pos','token'));m=max(m,c.numeric(r['f32le'],s['f32le'],512,True)['max_abs'])
    return {'positions':len(a),'max_abs':m}
def trace_compare(a,d,ids):
    # First check all native physical evidence, including masked padding and slot history.
    cv.validate(a,len(ids))
    A=keys(a,'activation','pos','layer','stage','ordinal');D=keys(d,'stage','pos','layer','stage')
    domains=keys(d,'attention_domain','pos','layer','head');N=keys(a,'logical_attention','pos','layer');S=keys(a,'silu_probe','pos','layer')
    contract=singleton(d,'decoder_contract')
    need(all(contract.get(k)==v for k,v in dict(logical_limit=128,heads=8,kv_heads=4,head_dim=8,kv_dtype='float32').items()),'BCE contract')
    need(0<contract['eps']<=.01 and 1<contract['rope_base']<=1e9,'BCE parameters')
    cov=keys(a,'trace_coverage','pos');need(set(cov)=={(p,) for p in range(len(ids))},'coverage')
    order_by_layer={}
    for r in events(a,'activation'):order_by_layer.setdefault((r['pos'],r['layer']),[]).append((r['stage'],r['ordinal']))
    maxerr=0;count=0
    def compare(x,y,n):
        nonlocal maxerr,count
        maxerr=max(maxerr,c.numeric(x,y,n)['max_abs']);count+=1
    def stage(p,l,s,shape):
        r=D.pop((p,l,s));need(r['shape']==shape,'BCE stage shape: '+s);c.f32(r['f32le'],math.prod(shape));return r['f32le']
    for p in range(len(ids)):
        need(cov[p,]['unresolved']==['independent_silu_equivalence_mask_gqa_precision_stage_review_required'] and cov[p,]['status']=='HOLD_REFERENCE','native unresolved stage')
        for l in (*range(5),-1):
            if l>=0:
                order=order_by_layer[p,l]
                need(order.index(('rms_unweighted',1))<order.index(('attn_norm',1))<order.index(('rms_unweighted',2))<order.index(('ffn_norm',1)),'RMS phase order')
            for bs,ns,o,ne,sh,op,stem in (MAP if l>=0 else FINAL):
                r=A.pop((p,l,ns,o));params=native_node(r,ne,op,stem,l)
                if op=='RMS':need(struct.unpack_from('<f',params)[0]==struct.unpack('<f',struct.pack('<f',contract['eps']))[0],'RMS epsilon mismatch')
                compare(r['f32le'],stage(p,l,bs,sh),math.prod(sh))
            if l<0:continue
            for ns,op,stem in [('kq','MATMUL','kq'),('kq_soft_max','SOFTMAX','kq_soft_max')]:
                params=native_node(A.pop((p,l,ns,1)),[256,1,8,1],op,stem,l)
                if op=='SOFTMAX':
                    scale,bias=struct.unpack_from('<ff',params);need(abs(scale-1/math.sqrt(8))<1e-7 and bias==0,'softmax scale or bias')
            A.pop((p,l,'mask_candidate',1)) # raw causal mask validated by cv
            compare(S[p,l]['f32le'],stage(p,l,'ffn_silu',[172]),172)
            raw=[];prob=[]
            for h in range(8):
                r=domains.pop((p,l,h));need(r['kv_head']==h//2 and r['logical_keys']==list(range(p+1)) and r['scale_denominator']==math.sqrt(8),'BCE logical mask/GQA')
                raw.append(stage(p,l,'kq:'+str(h),[p+1]));prob.append(stage(p,l,'prob:'+str(h),[p+1]))
            compare(N[p,l]['kq_f32le'],''.join(raw),8*(p+1));compare(N[p,l]['softmax_f32le'],''.join(prob),8*(p+1))
    need(not A and not D and not domains,'extra unmapped stage')
    for records,isnative in ((a,True),(d,False)):
        logs=events(records,'logits')
        act=keys(records,'activation' if isnative else 'stage','pos','layer','stage',*(['ordinal'] if isnative else []))
        for p,r in enumerate(logs):
            k=(p,-1,'result_output',1) if isnative else (p,-1,'result_output')
            need(act[k]['f32le']==r['f32le'],'final stage/logits identity')
    return {'numeric_stage_groups':count,'max_stage_abs':maxerr,'fused_silu_observed_native':False,'native_precision_host_review_required':True}
def validate_generation(z,case):
    raw=bytes.fromhex(case['input_hex'])
    if not b.eligible(raw):
        need(singleton(z,'refusal')['reason']=='UNSUPPORTED_PROMPT' and not events(z,'generation') and not events(z,'selection') and not events(z,'logits'),'prompt refusal');return
    need(not events(z,'refusal'),'unexpected refusal')
    g=singleton(z,'generation');p,s,e=(g[k] for k in ('prompt_ids','selected_ids','emitted_ids'))
    need(all(type(v)is int and 0<=v<512 for seq in (p,s,e) for v in seq) and 1<=len(p)<=128 and p[0]==1 and p.count(1)==1 and 2 not in p,'generation prompt/ID profile')
    need(len(s)<=case['cap'] and len(p)+len(s)<=128,'generation cap')
    logs=events(z,'logits');need(len(logs)==g['evaluated']==g['kv_positions'] and len(logs)<=128,'evaluated count')
    schedule=p+s;need(len(logs)<=len(schedule),'evaluation schedule')
    for i,r in enumerate(logs):validate_log(r,i,schedule[i],i)
    for i,t in enumerate(s):
        idx=len(p)+i-1;need(idx<len(logs) and logs[idx]['top3'][0]==t,'greedy selection')
    stream=keys(z,'selection','index');need(set(stream)=={(i,) for i in range(len(s))},'selection coverage')
    emitted=[]
    for i,t in enumerate(s):
        r=stream[i,];need(r['id']==t,'selection ID');raw_piece=bytes.fromhex(r['raw_hex']);em=bytes.fromhex(r['emitted_hex'])
        if em:need(em==raw_piece and all(32<=v<=126 for v in em),'emitted raw bytes');emitted.append(t)
    need(emitted==e,'emitted IDs')
    reason=g['stop_reason'];need(reason in ('EOS','TOKEN_LIMIT','CONTEXT_LIMIT','CANCELLED','UNSUPPORTED_PIECE','UNSUPPORTED_SPECIAL'),'stop reason')
    if reason=='EOS':need(bool(s) and s[-1]==2,'EOS boundary')
    if reason=='TOKEN_LIMIT':need(len(s)==case['cap'],'token boundary')
    if reason=='CONTEXT_LIMIT':need(len(p)+len(s)==128,'context boundary')
    if reason=='CANCELLED':need(case['cancel_at']>=0 and len(logs)+len(s)==case['cancel_at'],'cancel boundary')
def compare(a,d,case):
    mode=case['mode'];gate.request(case);schema(a,cv.SCHEMA,mode);schema(d,b.SCHEMA,mode)
    cv.validate(a,len(case.get('ids',[])) if mode=='trace' else None)
    if mode=='inventory':
        for z in (a,d):
            r=singleton(z,'inventory_complete');need(r['count']==48 and r['payload_bytes']==1171200,'inventory summary')
            intervals=sorted((r['offset'],r['offset']+r['size']) for r in events(z,'tensor'))
            need(all(type(x)is int and x>=0 and y<=1185376 and x%32==0 for x,y in intervals) and all(x[1]<=y[0] for x,y in zip(intervals,intervals[1:])),'inventory offsets')
        # Legacy exact tensor check on normalized headers, after native schema validated.
        result=c.compare([dict(a[0],schema='normalized')]+a[1:],d)
    elif mode=='tokenizer':
        t,u=singleton(a,'tokenize'),singleton(d,'tokenize')
        need(t['input_hex']==u['input_hex']==case['input_hex'],'frozen tokenizer case')
        ok=b.eligible(bytes.fromhex(case['input_hex']))
        need(t['eligible_product_prompt'] is u['eligible_product_prompt'] is ok,'prompt scope')
        for k in ('with_special','without_special'):need(type(t[k])is list and all(type(v)is int and 0<=v<512 for v in t[k]),'native token IDs')
        x,y=[keys(z,'piece','id') for z in (a,d)]
        need(set(x)==set(y)=={(i,) for i in range(512)},'piece coverage')
        for k,r in x.items():
            c.exact(r,y[k],('id','attr','raw_hex','eog'));bytes.fromhex(r['raw_hex'])
        byte_pieces=[bytes.fromhex(r['raw_hex']) for r in x.values() if r['attr']&32]
        need(len(byte_pieces)==256 and set(byte_pieces)=={bytes([i]) for i in range(256)},'byte inventory')
        if ok:
            need(not events(d,'refusal') and t['with_special']==[1]+t['without_special'] and 2 not in t['with_special'],'BOS/EOS policy')
            c.exact(t,u,('with_special','without_special'))
        else:
            need(u['with_special'] is None and u['without_special'] is None and singleton(d,'refusal')['reason']=='UNSUPPORTED_PROMPT','BCE prompt refusal')
        result=dict(pieces=512,tokenization_comparison='EXACT_IDS' if ok else 'OUTSIDE_PRODUCT_SCOPE_REFUSAL_AND_PIECES_ONLY')
    elif mode=='generate':
        for z in (a,d):validate_generation(z,case)
        result=c.compare([dict(a[0],schema='normalized')]+a[1:],d)
    else:
        ids=case['ids'];pref=mode=='prefix'
        if not pref:
            q=singleton(d,'decoder_contract');need(all(q.get(k)==v for k,v in dict(logical_limit=128,heads=8,kv_heads=4,head_dim=8,kv_dtype='float32').items()),'BCE contract')
        x=teacher(a[1:-1],ids,pref,True);y=teacher(d[1:-1],ids,pref,False);result=compare_logs(x,y)
        if pref:result['all_prefix_logits']=compare_logs(events(a,'logits'),events(d,'logits'))
        if mode=='trace':result.update(trace_compare(a,d,ids))
    return dict(result,status='HOLD_REFERENCE',comparison='MATCHED_FROZEN_CASE_ONLY',independence_certified=False)
def compare_campaign(captures,ids):
    # Three independently recorded modes, six streams; pair equality and cross-mode parity.
    need(set(captures)=={'trace','trace-off','prefix'},'campaign modes missing')
    out={};terminal={}
    for mode,(a,d) in captures.items():
        out[mode]=compare(a,d,dict(mode=mode,ids=ids));terminal[mode]=[teacher(z[1:-1],ids,mode=='prefix',native) for z,native in ((a,True),(d,False))]
    for engine in range(2):
        for mode in ('trace-off','prefix'):compare_logs(terminal['trace'][engine],terminal[mode][engine])
    return dict(status='HOLD_REFERENCE',comparison='MATCHED_THREE_MODES_ONLY',modes=out,independence_certified=False)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('freeze','case','reference','candidate','reference-receipt','candidate-receipt'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    try:
        f=gate.read_json(a.freeze);case=gate.read_json(a.case);b.freeze(f,case)
        need(a.reference.resolve()!=a.candidate.resolve(),'same capture')
        for path,receipt in ((a.reference,a.reference_receipt),(a.candidate,a.candidate_receipt)):
            r=gate.read_json(receipt);need(r.get('capture_exit')==0 and r.get('capture_sha256')==b.digest(path),'capture receipt')
            if path==a.reference:need(r.get('inputs_unchanged') is True,'native input custody')
            else:need(r.get('brain_sha256')==f['bce_brain_sha256'],'BCE input custody')
        x,y=c.read(a.reference),c.read(a.candidate)
        for k,v in dict(case_sha256=f['case_sha256'],runtime_sha256=f['bce_runtime_sha256'],toolset_sha256=f['canonical_toolset_sha256'],brain_sha256=f['bce_brain_sha256']).items():need(y[0].get(k)==v,'BCE frozen header')
        print(json.dumps(compare(x,y,case),sort_keys=True));return 0
    except Exception as e:print(json.dumps({'status':'HOLD_REFERENCE','comparison':'REFUSED_OR_MISMATCH','reason':str(e)}));return 2
if __name__=='__main__':sys.exit(main())
