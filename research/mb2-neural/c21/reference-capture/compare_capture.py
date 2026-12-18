#!/usr/bin/env python3
"""Private evidence comparator, no model access, never a certification authority.
Inputs are exact schema-matched captures after separate evaluator mapping. Any unresolved stage/
shape/layout is HOLD, not a graph-only substitute. No raw values in verdict output.
"""
import argparse
import json
import math
from pathlib import Path
import struct
import sys
LIMIT=2e-5
VOCAB=512
class Hold(RuntimeError):pass

def need(ok,why):
    if not ok:raise Hold(why)

def unique(pairs):
    d={}
    for k,v in pairs:
        need(k not in d,'duplicate JSON field');d[k]=v
    return d

def f32(raw,n):
    need(type(raw)is str and len(raw)==8*n and 0<=n<=65536,'F32 length mismatch');v=struct.unpack('<'+'f'*n,bytes.fromhex(raw));need(all(math.isfinite(x) for x in v),'nonfinite F32');return v

def top(v):return sorted(range(len(v)),key=lambda i:(-v[i],i))[:3]

def numeric(a,b,n,logits=False):
    x,y=f32(a,n),f32(b,n);need(n>0,'empty numeric record');errors=[abs(v-w) for v,w in zip(x,y)];i=max(range(n),key=errors.__getitem__);m=errors[i];r={'max_abs':m,'max_index':i,'rmse':math.sqrt(sum(v*v for v in errors)/n),'within_strict':m<LIMIT}
    if logits:
        need(n==VOCAB,'logits coverage');ranks=sorted(range(n),key=lambda j:(-x[j],j));r.update({'rank_exact':ranks[:3]==top(y),'near_tie':x[ranks[0]]-x[ranks[1]]<=4e-5 or x[ranks[2]]-x[ranks[3]]<=4e-5});need(r['rank_exact'],'rank/argmax mismatch (near tie not waiver)')
    need(r['within_strict'],'strict elementwise error exceeded');return r

def read(path):
    need(path.is_file() and path.stat().st_size<=96*1024*1024,'trace size bound');result=[]
    with path.open() as f:
        for line in f:
            need(len(line)<=1024*1024,'record size bound');d=json.loads(line,object_pairs_hook=unique,parse_constant=lambda _: (_ for _ in ()).throw(Hold('invalid JSON constant')));need(type(d)is dict and type(d.get('event'))is str,'record schema');result.append(d);need(len(result)<=100000,'record count bound')
    need(len(result)>=2 and result[0].get('event')=='header' and result[-1].get('event')=='end','incomplete capture');need(not any(r['event']=='error' for r in result),'capture error');return result

def table(records,event,key):
    d={}
    for r in records:
        if r['event']==event:
            k=key(r);need(k not in d,'duplicate '+event+' key');d[k]=r
    return d

def exact(a,b,fields):
    for k in fields:need(k in a and k in b and type(a[k]) is type(b[k]) and a[k]==b[k],f'exact mismatch: {k}')

def logs(records,prefix=False):
    out={};length=None
    for r in records:
        if r['event']=='prefix':length=r['length'];continue
        if r['event']!='logits':continue
        pos=r['pos'];need(type(pos)is int and 0<=pos<128,'bad position')
        if prefix:
            need(type(length)is int and 1<=length<=128 and pos<length,'bad prefix scope')
            if pos!=length-1:continue
        need(type(r.get('kv_max_after_batch'))is int and r['kv_max_after_batch']==pos,'KV position mismatch')
        need(pos not in out,'duplicate logit position');f=f32(r['f32le'],512);need(r['top3']==top(f),'reported top3 mismatch');out[pos]=r
    need(out and sorted(out)==list(range(len(out))),'missing logits positions');return out

def compare_logits(a,b,prefix_a=False,prefix_b=False):
    x,y=logs(a,prefix_a),logs(b,prefix_b);need(x.keys()==y.keys(),'logit positions mismatch');stats=[]
    for k in x:exact(x[k],y[k],('pos','token'));stats.append(numeric(x[k]['f32le'],y[k]['f32le'],512,True))
    return {'positions':len(stats),'max_abs':max(s['max_abs'] for s in stats),'near_tie_positions':sum(s['near_tie'] for s in stats)}

def roles():
    r={'token_embd.weight':[64,512,1,1],'output.weight':[64,512,1,1],'output_norm.weight':[64,1,1,1]}
    for i in range(5):
        for names,ne in [(('attn_norm.weight','ffn_norm.weight'),[64,1,1,1]),(('attn_q.weight','attn_output.weight'),[64,64,1,1]),(('attn_k.weight','attn_v.weight'),[64,32,1,1]),(('ffn_gate.weight','ffn_up.weight'),[64,172,1,1]),(('ffn_down.weight',),[172,64,1,1])]:
            for n in names:r[f'blk.{i}.{n}']=ne
    return r

def shape(r):
    ne=r.get('ne');need(type(ne)is list and len(ne)==4 and all(type(x)is int and x>0 for x in ne),'bad shape');return math.prod(ne)

def compare(a,b):
    need(a[0].get('event')==b[0].get('event')=='header' and a[-1].get('event')==b[-1].get('event')=='end','incomplete');ma,mb=a[0].get('mode'),b[0].get('mode');need(ma in {'inventory','tokenizer','trace','trace-off','prefix','generate'} and mb in {'inventory','tokenizer','trace','trace-off','prefix','generate'},'bad mode');result={'status':'HOLD_REFERENCE','comparison':'MATCHED_RECORDS_ONLY','independence_certified':False}
    import contract_verify as cv
    v2a=a[0].get('schema')==cv.SCHEMA;v2b=b[0].get('schema')==cv.SCHEMA
    need(v2a==v2b,'native V2 comparison requires V2 evidence on both sides; BCE normalized mapping separately reviewed')
    if v2a:
        for records,mode in ((a,ma),(b,mb)):
            cv.validate(records,len(logs(records)) if mode=='trace' else None)
    if ma==mb=='inventory':
        x,y=[table(z,'tensor',lambda r:r['role']) for z in (a,b)];expected=roles();need(x.keys()==y.keys()==expected.keys(),'tensor coverage mismatch');total=0
        for k,r in x.items():
            exact(r,y[k],('role','ne','offset','size','f32le'));n=shape(r);need(r['ne']==expected[k] and r['size']==4*n and r.get('native_raw_equal') is True and y[k].get('native_raw_equal') is True,'payload identity missing');f32(r['f32le'],n);total+=4*n
        need(total==1171200,'F32 total mismatch');x,y=[table(z,'row_dot',lambda r:(r['role'],r['row'])) for z in (a,b)];need(x.keys()==y.keys()=={(role,row) for role,ne in expected.items() for row in {0,ne[1]//2,ne[1]-1}},'row dot coverage');
        for k,r in x.items():exact(r,y[k],('role','row','input_formula'));numeric(r['f32le'],y[k]['f32le'],1)
        result.update(tensors=48,payload_bytes=total,row_dots=len(x));return result
    if ma==mb=='tokenizer':
        x,y=[table(z,'piece',lambda r:r['id']) for z in (a,b)];need(set(x)==set(y)==set(range(512)),'piece coverage');
        for k,r in x.items():exact(r,y[k],('id','attr','raw_hex','eog'));bytes.fromhex(r['raw_hex'])
        byte_pieces=[bytes.fromhex(r['raw_hex']) for r in x.values() if r['attr']&32];need(len(byte_pieces)==256 and set(byte_pieces)=={bytes([i]) for i in range(256)},'byte token coverage')
        t,u=[table(z,'tokenize',lambda r:r['input_hex']) for z in(a,b)];need(t.keys()==u.keys() and len(t)==1,'tokenize case mismatch')
        for k,r in t.items():exact(r,u[k],('input_hex','with_special','without_special','eligible_product_prompt'))
        result.update(pieces=512,tokenizer_cases=1);return result
    if ma==mb=='generate':
        x,y=[table(z,'generation',lambda r:0) for z in(a,b)];r,s=[table(z,'refusal',lambda r:0) for z in(a,b)]
        if r or s:need(len(r)==len(s)==1 and not x and not y,'refusal mismatch');exact(r[0],s[0],('reason',));return result|{'refusal_exact':True}
        need(len(x)==len(y)==1,'generation receipt missing');fields=('prompt_ids','selected_ids','emitted_ids','emitted_hex','stop_reason','evaluated','kv_positions','unemitted_byte_count','terminal_selection_count');exact(x[0],y[0],fields)
        g=x[0];need(len(g['selected_ids'])==len(g['emitted_ids'])+g['unemitted_byte_count']+g['terminal_selection_count'],'selected ID accounting');need(g['evaluated']==g['kv_positions'] and 0<=g['evaluated']<=128,'KV/evaluation mismatch');need(len(g['prompt_ids'])<=128 and len(g['selected_ids'])<=8,'generation scope');need(all(0<=v<512 for k in ('prompt_ids','selected_ids','emitted_ids') for v in g[k]),'token ID bounds')
        s,t=[table(z,'selection',lambda r:r['index']) for z in(a,b)];need(set(s)==set(t)==set(range(len(g['selected_ids']))),'stream coverage');
        for idx,r in s.items():exact(r,t[idx],('index','id','raw_hex','emitted_hex'));need(r['id']==g['selected_ids'][idx],'stream ID mismatch')
        need(''.join(s[i]['emitted_hex'] for i in sorted(s))==g['emitted_hex'],'stream bytes mismatch')
        if g['evaluated']>0:result.update(compare_logits(a,b));need(result['positions']==g['evaluated'],'evaluated position count mismatch')
        else:need(not any(r['event']=='logits' for r in a+b),'unexpected evaluation')
        return result|{'generation_exact':True}
    need(ma in {'trace','trace-off','prefix'} and mb in {'trace','trace-off','prefix'},'incompatible capture modes');result.update(compare_logits(a,b,ma=='prefix',mb=='prefix'))
    if ma==mb=='trace':
        x,y=[table(z,'activation',lambda r:(r['pos'],r['layer'],r['stage'],r['ordinal'])) for z in(a,b)];need(x and x.keys()==y.keys(),'activation coverage mismatch');unresolved=[]
        for records in(a,b):
            cov=table(records,'trace_coverage',lambda r:r['pos']);need(set(cov)==set(range(result['positions'])),'trace coverage missing');unresolved.extend(t for row in cov.values() for t in row['unresolved'])
        for k,r in x.items():
            s=y[k];exact(r,s,('pos','layer','stage','ordinal','ne','mask_candidate'));need(r.get('values_valid') is True and s.get('values_valid') is True,'invalid activation');n=shape(r)
            if r['mask_candidate']:
                exact(r,s,('f32le',));raw=bytes.fromhex(r['f32le']);need(len(raw)==4*n and all(v[0] in (0.0,-math.inf) for v in struct.iter_unpack('<f',raw)),'invalid raw mask');unresolved.append('mask candidate not admitted')
            else:numeric(r['f32le'],s['f32le'],n)
        required=('attn_norm','Qcur_raw','Kcur_raw','Vcur_raw','Qcur_rope','Kcur_rope','kq','kq_soft_max','kqv','kqv_out','attn_out','ffn_inp','ffn_norm','ffn_up','ffn_gate','ffn_swiglu','ffn_down','layer_residual','ffn_silu')
        for pos in range(result['positions']):
            for layer in range(5):
                for stage in required:
                    if stage=='ffn_silu' and v2a:continue
                    if (pos,layer,stage,1) not in x:unresolved.append('actual stage missing')
                if any((pos,layer,'rms_unweighted',i) not in x for i in (1,2)):unresolved.append('actual rms pair missing')
            for stage in ('result_norm','result_output','final_rms_unweighted'):
                if (pos,-1,stage,1) not in x:unresolved.append('actual final stage missing')
        if v2a:
            ss,tt=[table(z,'silu_probe',lambda r:(r['pos'],r['layer'])) for z in (a,b)]
            for k,r in ss.items():numeric(r['f32le'],tt[k]['f32le'],172)
            ss,tt=[table(z,'logical_attention',lambda r:(r['pos'],r['layer'])) for z in (a,b)]
            for k,r in ss.items():
                exact(r,tt[k],('pos','layer','logical_keys','q_to_kv'))
                for field in ('kq_f32le','softmax_f32le'):numeric(r[field],tt[k][field],8*r['logical_keys'])
            result.update(silu_probe_records=len(ss),logical_attention_records=len(ss),fused_intermediate_observed=False)
        result.update(activation_records=len(x),unresolved_stage_count=len(unresolved),stage_mapping_independently_accepted=False)
    else:result['operator_comparison']='NOT_RUN_LOGITS_ONLY'
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('reference',type=Path);p.add_argument('candidate',type=Path);a=p.parse_args()
    try:
        need(a.reference.resolve()!=a.candidate.resolve(),'same file is not independent evidence');print(json.dumps(compare(read(a.reference),read(a.candidate)),sort_keys=True));return 0
    except (Hold,OSError,ValueError,TypeError,KeyError,struct.error) as e:print(json.dumps({'status':'HOLD_REFERENCE','comparison':'REFUSED_OR_MISMATCH','reason':str(e)}));return 2
if __name__=='__main__':sys.exit(main())
