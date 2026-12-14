"""Bounded GGUF metadata planning. Estimates only; no model execution or GPU admission."""
import struct, re
from pathlib import Path
MIB=1024**2
GIB=1024*MIB
CAP=64*MIB
FORMATS={0:'B',1:'b',2:'H',3:'h',4:'I',5:'i',6:'f',7:'?',10:'Q',11:'q',12:'d'}
FIELDS={'block_count','context_length','embedding_length','feed_forward_length','attention.head_count','attention.head_count_kv','attention.key_length','attention.value_length','attention.key_length_swa','attention.value_length_swa','attention.shared_kv_layers','attention.sliding_window','attention.sliding_window_pattern'}
ARCHES={'gemma4','gemma','gemma2','gemma3','llama','qwen2','qwen3'}

def need(ok,msg):
    if not ok: raise ValueError(msg)

def metadata(path):
    """Only selected scalar/short array metadata, never tensor payload or tokenizer text."""
    with Path(path).open('rb') as f:
        end=min(Path(path).stat().st_size,CAP)
        def read(n):
            need(0<=n<=end-f.tell(),'GGUF metadata bound/truncation');v=f.read(n);need(len(v)==n,'GGUF truncated');return v
        def skip(n):
            need(0<=n<=end-f.tell(),'GGUF metadata bound/truncation');f.seek(n,1)
        def num(t):return struct.unpack('<'+FORMATS[t],read(struct.calcsize('<'+FORMATS[t])))[0]
        def string(keep):
            n=num(10);need(n<=CAP,'GGUF string bound')
            if keep:need(n<=4096,'GGUF key/string bound');return read(n).decode('utf-8')
            skip(n);return None
        def val(t,keep):
            if t==8:return string(keep)
            if t in FORMATS:
                if keep:return num(t)
                skip(struct.calcsize('<'+FORMATS[t]));return None
            need(t==9,'GGUF metadata type');sub=num(4);n=num(10);need(n<=1000000 and sub!=9,'GGUF array bound')
            if keep:
                need(n<=512 and sub in FORMATS,'GGUF selected array bound');return [num(sub) for _ in range(n)]
            if sub in FORMATS:skip(n*struct.calcsize('<'+FORMATS[sub]))
            elif sub==8:
                for _ in range(n):string(False)
            else:raise ValueError('GGUF array type')
            return n
        magic,version,nt,nk=struct.unpack('<4sIQQ',read(24));need(magic==b'GGUF' and version in (2,3) and 0<nt<=1000000 and nk<=100000,'GGUF header')
        out={};seen=set()
        for _ in range(nk):
            k=string(True);need(k not in seen,'Duplicate GGUF metadata');seen.add(k);t=num(4)
            keep=k in ('general.architecture','general.alignment','split.count') or any(k==a+'.'+key for a in ARCHES for key in FIELDS)
            v=val(t,keep)
            if keep:out[k]=v
            if k=='tokenizer.ggml.tokens' and t==9:out['vocab_count']=v
        # Tensor spans are useful for a dry-run placement screen, not proof of
        # runtime placement or exact tensor bytes. Invalid/unknown directory
        # does not grant any host/GPU savings.
        try:
            align=out.get('general.alignment',32);need(type(align) is int and 1<=align<=4096 and align&(align-1)==0,'GGUF alignment')
            need(nt<=100000,'Tensor directory bound');entries=[];names=set()
            for _ in range(nt):
                name=string(True);need(name not in names,'Duplicate tensor');names.add(name)
                dims=num(4);need(1<=dims<=4,'Tensor dimensions');need(all(0<num(10)<=2**48 for _ in range(dims)),'Tensor shape');num(4);offset=num(10);need(offset%align==0,'Tensor alignment');entries.append((offset,name))
            data_start=(f.tell()+align-1)//align*align;size=Path(path).stat().st_size
            payload=size-data_start;need(payload>0,'Tensor payload');entries.sort();need(entries[0][0]==0 and all(0<=x[0]<payload for x in entries),'Tensor offsets')
            layers={};non_layer=data_start
            for i,(offset,name) in enumerate(entries):
                span=(entries[i+1][0] if i+1<len(entries) else payload)-offset;need(span>0,'Tensor offsets overlap')
                match=re.match(r'^blk\.(\d{1,3})\.',name)
                if match:
                    index=int(match.group(1));layers[index]=layers.get(index,0)+span
                else:non_layer+=span
            out['tensor_spans']={'layers':layers,'non_layer':non_layer,'file_size':size}
        except (ValueError,UnicodeError,struct.error):pass
        return out

def shape(m):
    a=m.get('general.architecture');need(a in ARCHES,'Architecture not covered');need(m.get('split.count',1)==1,'Split GGUF not covered')
    get=lambda k:m.get(a+'.'+k)
    def integer(v,low,high):need(type(v) is int and low<=v<=high,'GGUF architecture dimension absent/invalid');return v
    layers=integer(get('block_count'),1,256);emb=integer(get('embedding_length'),1,32768)
    def arr(v,low=1,high=32768):
        if type(v) is not list:v=[v]*layers
        need(len(v)==layers,'GGUF layer metadata length');return [integer(x,low,high) for x in v]
    heads=arr(get('attention.head_count'),1,256);kv=arr(get('attention.head_count_kv') if get('attention.head_count_kv') is not None else heads,1,256)
    need(all(k<=h for k,h in zip(kv,heads)),'GGUF head count inconsistent')
    default=[emb//h for h in heads];need(all(emb%h==0 for h in heads) or get('attention.key_length') is not None,'Missing head size')
    keys=arr(get('attention.key_length') if get('attention.key_length') is not None else default,1,4096);values=arr(get('attention.value_length') if get('attention.value_length') is not None else keys,1,4096)
    # Gemma4 can have separate SWA dimensions and shared KV. Charge all layers
    # at max head width/full context in admission; shared/SWA are descriptive.
    if a=='gemma4':
        ks=arr(get('attention.key_length_swa'),1,4096);vs=arr(get('attention.value_length_swa'),1,4096)
        keys=[max(x,y) for x,y in zip(keys,ks)];values=[max(x,y) for x,y in zip(values,vs)]
    shared=integer(get('attention.shared_kv_layers') or 0,0,layers-1) if a=='gemma4' else 0
    ff=get('feed_forward_length');ff=max(arr(ff)) if ff is not None else min(32768,emb*8)
    vocab=integer(m.get('vocab_count'),1,1000000)
    ctx=integer(get('context_length'),512,2**31-1)
    spans=m.get('tensor_spans');layer_bytes=None;non_layer=None
    if isinstance(spans,dict) and set(spans['layers'])==set(range(layers)):
        ordered=[spans['layers'][i] for i in range(layers)]
        if sum(ordered)+spans['non_layer']==spans['file_size']:
            layer_bytes=ordered;non_layer=spans['non_layer']
    return {'arch':a,'layers':layers,'embedding':emb,'ff':ff,'vocab':vocab,'context_limit':ctx,'shared_kv_layers_reported':shared,'sliding_window_reported':get('attention.sliding_window'), 'kv_f16_bytes_per_token_all_layers':sum(2*h*(k+v) for h,k,v in zip(kv,keys,values)), 'layer_file_spans':layer_bytes,'non_layer_file_span':non_layer}

def budget(size,model,context):
    # f16, conservative 256-token padding, no shared/SWA discount. Workspace
    # allowance is a pilot heuristic, NOT a known upper bound or measured peak.
    kv=model['kv_f16_bytes_per_token_all_layers']*((context+255)//256*256)
    graph=max(GIB,2*128*model['vocab']*4+16*128*max(model['embedding'],model['ff'])*4)
    transient=128*MIB
    resident=size+kv+graph+transient
    return {'mapped_weight_bytes':size,'kv_bytes_estimate':kv,'workspace_allowance_bytes':graph,'transient_allowance_bytes':transient,'resident_estimate_bytes':resident,'legacy_private_ceiling_bytes':size+max(2*GIB,size//4)+kv}

def candidates(size,model,gpu):
    # Whole-file+KV+workspace is a deliberately pessimistic GPU screening only.
    # No offload credit on host, no engine/device-specific qualification.
    devices=gpu.get('devices',[]) if isinstance(gpu,dict) else []
    out=[]
    for d in devices[:16]:
        if not isinstance(d,dict):continue
        free=d.get('free_mib');name=d.get('name','')
        if type(free) is not int or free<0 or free>2**30 or not isinstance(name,str):continue
        b=budget(size,model,512);estimate=b['resident_estimate_bytes']
        available=max(0,free*MIB-GIB);partial=None;partial_bytes=None
        spans=model.get('layer_file_spans');non=model.get('non_layer_file_span')
        if spans and type(non) is int and sum(spans)+non==size:
            base=non+b['kv_bytes_estimate']+b['workspace_allowance_bytes']+b['transient_allowance_bytes'];running=base
            for n,w in enumerate(reversed(spans),1):
                running+=w
                if n<len(spans) and running<=available:partial=n;partial_bytes=running
        out.append({'device':name[:128],'global_vram_after_reserve_bytes':available,'cuda_full_screen_bytes':estimate,'cuda_screen_fit':available>=estimate,'hybrid_screen_layers':partial,'hybrid_screen_bytes':partial_bytes,'host_offload_credit_bytes':0,'hybrid_auto':'HOLD: requires actual per-layer placement, CUDA runtime and measured transfer/host peaks','admitted':False})
    return out

def plan(size,sample,cpu,gpu,model,legacy):
    import cog004_resources as R
    margins,floors=R.margins(sample,engine=True)
    if model is None:
        p=legacy(size,sample,cpu,gpu);return {**p,'planner':'legacy_unknown_metadata','job_commit_limit_bytes':p['estimate_bytes'],'reserve_floors':floors,'margins':margins,'gpu_candidates':[]}
    for ctx in (2048,1024,512):
        if ctx>model['context_limit']:continue
        b=budget(size,model,ctx);resident=b['resident_estimate_bytes']
        # Do not credit mapped bytes as zero resident. Private cap remains
        # bounded by both actual system margins; not an allocation prediction.
        cap=min(margins['ram'],margins['commit'],b['legacy_private_ceiling_bytes']) if all(type(margins.get(k)) is int for k in ('ram','commit')) else 0
        if cap>=resident and type(margins.get('storage')) is int and margins['storage']>=16*MIB:
            return {'status':'CPU_PLANNED','planner':'gguf_mmap_pilot','context':ctx,'threads':max(1,min(8,(cpu or 2)//2)),'estimate_bytes':resident,'job_commit_limit_bytes':cap,'model_metadata':model,'breakdown':b,'reserve_floors':floors,'margins':margins,'vram_budget_bytes':None,'gpu':'HOLD_UNADMITTED','global_gpu':gpu,'gpu_candidates':candidates(size,model,gpu)}
    raise ValueError('RAM/commit insuficient după calculul GGUF. Rezerva sistemului este păstrată. CUDA/Hybrid necesită calificare fizică.')

def guard(sample,floors):
    # No changes to the historical reserves. If a telemetry source vanishes,
    # fail closed rather than treating unknown capacity as free memory.
    for k in ('ram','commit','storage'):
        need(type(sample.get(k)) is int and type(floors.get(k)) is int and sample[k]>=floors[k], 'Rezerva '+k+' a scăzut sub prag; motor oprit.')
