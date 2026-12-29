"""G16.1: exact C17 neural memory boundary, not llama-server memory control.

Expose only synchronous verified file slices consumed by the existing C17 CPU
decoder. No async/speculative prefetch, no model acquisition, no engine fallback.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time
import uuid

ROOT=Path(__file__).resolve().parents[3]
FCR=ROOT/'research'/'bce-executable-memory'/'BCE-FCR015'
PINS={
    'adaptive_decoder.py':'75df953b7c5f0fc5e4892eb8075d5bfe16376051f392e928af9154a5b2c82a4f',
    'brain_container.py':'eef5bc2b358b2046d9c002369c9cac4d86fa5812ee99d7a316286564338d4798',
    'llama_decoder.py':'058866c646721652e2ee5a6ee92940715ac1cceda71cb55991086cf0ddaa5502',
    'neural_generation.py':'8d4c7b445453aa9a61f444f8c243bc09e34767f79f9b68fc2b39610dc934b97e',
    'conversion_contracts.py':'e501f0effd842f5ab8d8dc797d12cad6c9167fd949560c30ef7eae5cdd4f9010',
    'gguf_inspector.py':'62a18536e271fa9c085e4dd6d5a78d2c044fa563ebe22767fc68eed33c4cd67f',
}
SCHEMA='BCE-GENESIS-G16.1-1'
MAX_EVENTS=1_000_000
MAX_SAMPLES=12
ROUTE='C17_ADAPTIVE_CPU'


def need(ok,reason):
    if not ok:raise ValueError(reason)


def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def verify_sources():
    for name,digest in PINS.items():
        path=FCR/name
        need(sha(path)==digest,'HOLD_ORIGINAL_SOURCE_DIGEST')
        module=sys.modules.get(path.stem)
        if module is not None:
            need(Path(module.__file__).resolve()==path.resolve(),'HOLD_ORIGINAL_SOURCE_PATH')


verify_sources()
sys.path.insert(0,str(FCR))
try:
    import adaptive_decoder as ad
    import llama_decoder as ld
    import neural_generation as ng
    import brain_container as bc
finally:sys.path.pop(0)
verify_sources()


def canonical(v):
    return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


class MemoryDecoder(ad.AdaptiveDecoder):
    """Reuse exact original read, decode, hit, mat, step, admission, and release."""
    def __init__(self,path,expected,*,prompt,limit,budget=ad.DEFAULT_BUDGET,cache_bytes=None,read_ahead_cap=4):
        need(type(read_ahead_cap) is int and 1<=read_ahead_cap<=ad.MAX_AHEAD,'HOLD_READ_AHEAD_CAP')
        super().__init__(path,expected,prompt=prompt,limit=limit,budget=budget,cache_bytes=cache_bytes,backend='cpu')
        self.cap=read_ahead_cap;self.session=uuid.uuid4().hex;self.pending=None
        self.chain=hashlib.sha256();self.samples=[];self.events=0
        self.observed_reads=0;self.raw_bytes=0;self.decoded_raw_bytes=0
        self.decoded_misses=0;self.hit_count=0;self.lookup_misses=0
        self.mat_calls=0;self.rows_calls=0;self.forward_steps=0;self.peak_raw=0;self.peak_cache=0
        self.binding=None

    def allocate_kv(self):
        super().allocate_kv()
        self.original_ahead=self.g.ahead
        # A ceiling only. Keep the original conservative reserve/array envelope;
        # never raise the admitted maximum or reduce a safety margin.
        self.g.ahead=min(self.g.ahead,self.cap)
        need(self.reader.sha256==self.reader.expected,'HOLD_SESSION_ARTIFACT')
        self.binding=dict(session=self.session,artifact_sha256=self.reader.sha256,
                          source_sha256=self.reader.manifest['source_sha256'],
                          manifest_sha256=hashlib.sha256(bc.canonical(self.reader.manifest)).hexdigest(),
                          runtime_sha256=hashlib.sha256(canonical(dict(pins=PINS,numpy=ad.np.__version__))).hexdigest(),
                          route=ROUTE,device='CPU',role='C17_EXPLICIT_BRAIN_ROUTE')
        self.chain.update(canonical(self.binding))

    def event(self,kind,**fields):
        need(self.events<MAX_EVENTS,'HOLD_OBSERVATION_BOUND')
        row=dict(seq=self.events,kind=kind,position=self.position,**fields)
        raw=canonical(row);self.chain.update(len(raw).to_bytes(4,'little'));self.chain.update(raw)
        self.events+=1
        if len(self.samples)<MAX_SAMPLES:self.samples.append(row)

    def raw(self,name,start,n):
        need(self.pending is None,'HOLD_UNCONSUMED_SLAB')
        cols,typ,stride=self.stride(name)
        t=self.reader.index[name]
        count=t['dimensions'][1] if len(t['dimensions'])==2 else 1
        need(type(start) is int and type(n) is int and 0<=start<count and 0<n<=count-start
             and n*stride<=self.g.slab_limit,'HOLD_LOGICAL_READ_BOUND')
        raw=super().raw(name,start,n)
        need(type(raw) is bytes and len(raw)==n*stride,'HOLD_EXACT_READ')
        absolute=8+t['file_offset']+start*stride
        # Same immutable bytes object as original caller; no duplicate slab retained.
        self.pending=(name,start,start+n,stride,raw,absolute)
        self.observed_reads+=1;self.raw_bytes+=len(raw);self.peak_raw=max(self.peak_raw,len(raw))
        self.event('FILE_READ',tensor=name,start=start,rows=n,artifact_offset=absolute,
                   bytes=len(raw),raw_sha256=hashlib.sha256(raw).hexdigest())
        return raw

    def hit(self,key):
        row=super().hit(key)
        name,start,n=key
        if row is not None:
            self.hit_count+=1
            self.event('DECODED_CACHE_HIT',tensor=name,start=start,rows=n,bytes=int(row.nbytes))
        else:
            self.lookup_misses+=1
            self.event('CACHE_LOOKUP_MISS',tensor=name,start=start,rows=n)
        return row

    def decode(self,key,raw):
        need(self.pending is not None,'HOLD_UNBOUND_DECODE')
        name,start,n=key;pn,pos,end,stride,slab,absolute=self.pending
        # Track sequential consumption of the original coalesced slab without copying.
        # Store only a cursor, derive the original slice position from bytes remaining.
        begin=end-len(slab)//stride
        need(name==pn and start==pos and type(n) is int and 0<n<=end-pos
             and len(raw)==n*stride,'HOLD_DECODE_RANGE')
        off=(pos-begin)*stride
        need(memoryview(raw)==memoryview(slab)[off:off+len(raw)],'HOLD_DECODE_BYTES')
        tile=super().decode(key,raw)
        cols,_,_=self.stride(name)
        need(tile.shape==(n,cols) and int(tile.nbytes)==n*cols*4,'HOLD_DECODE_SHAPE')
        self.decoded_misses+=1;self.decoded_raw_bytes+=len(raw)
        self.peak_cache=max(self.peak_cache,self.cache_bytes)
        self.event('DECODED_TILE',tensor=name,start=start,rows=n,artifact_offset=absolute+off,
                   raw_bytes=len(raw),decoded_bytes=int(tile.nbytes))
        self.pending=None if pos+n==end else (pn,pos+n,end,stride,slab,absolute)
        return tile

    def mat(self,name,x):
        result=super().mat(name,x)
        need(self.pending is None,'HOLD_MAT_UNCONSUMED')
        self.mat_calls+=1
        self.event('MATRIX_COMPLETED',tensor=name,rows=int(result.size))
        return result

    def rows(self,name,start,n):
        result=super().rows(name,start,n)
        need(self.pending is None,'HOLD_ROWS_UNCONSUMED')
        self.rows_calls+=1
        return result

    def step(self,token,*,stage_sink=None):
        result=super().step(token,stage_sink=stage_sink)
        need(self.pending is None,'HOLD_FORWARD_UNCONSUMED')
        self.forward_steps+=1
        self.event('FORWARD_COMPLETED',logits=int(result.size))
        return result

    def _release_state(self):
        try:super()._release_state()
        finally:self.pending=None

    def observation(self,resources):
        stats=self.reader.stats()
        need(self._closed and self.reader.closed and self.k is None and self.v is None
             and not self.cache and self.cache_bytes==0 and self.pending is None,'HOLD_RELEASE')
        need(self.observed_reads==resources['tensor_reads'] and self.raw_bytes==resources['tensor_bytes_read']
             and self.raw_bytes==self.decoded_raw_bytes==stats['tensor_requested_bytes']==stats['tensor_read_bytes']
             and self.hit_count==resources['cache_hits'] and self.decoded_misses==resources['dequant_tiles']
             and self.peak_raw<=self.g.slab_limit and self.peak_cache<=self.g.cache_limit,'HOLD_MEMORY_RECONCILIATION')
        return dict(**self.binding,event_sha256=self.chain.hexdigest(),event_count=self.events,samples=self.samples,
                    read_calls=self.observed_reads,raw_bytes=self.raw_bytes,decoded_raw_bytes=self.decoded_raw_bytes,
                    decoded_misses=self.decoded_misses,lookup_misses=self.lookup_misses,cache_hits=self.hit_count,
                    read_ahead_calls=resources['prefetch_reads'],original_admitted_read_ahead=self.original_ahead,
                    effective_read_ahead=self.g.ahead,mat_calls=self.mat_calls,rows_calls=self.rows_calls,
                    forward_steps=self.forward_steps,peak_raw_slab_bytes=self.peak_raw,peak_decoded_cache_bytes=self.peak_cache,
                    admitted_slab_bytes=self.g.slab_limit,admitted_cache_bytes=self.g.cache_limit,
                    budget_bytes=self.g.budget,estimated_array_envelope_bytes=self.g.envelope,
                    reader_tensor_requested_bytes=stats['tensor_requested_bytes'],
                    reader_tensor_read_bytes=stats['tensor_read_bytes'],reader_integrity_read_bytes=stats['integrity_read_bytes'],
                    physical_ssd_io='UNOBSERVED',async_transfer='UNSUPPORTED',gpu_transfer='UNSUPPORTED',
                    released=True,authority=False)


def generate(path,expected,prompt,limit,*,route=ROUTE,budget=ad.DEFAULT_BUDGET,
             cache_bytes=None,read_ahead_cap=4,cancel=None,on_token=None,trace=False):
    """Opt-in experimental C17 only, no fallback, no caller-supplied receipt."""
    if route!=ROUTE:
        return dict(schema=SCHEMA,status='HOLD_BACKEND_MEMORY_CONTROL',dispatches=0,authority=False)
    verify_sources()
    created=[]
    def factory(p,s):
        d=MemoryDecoder(p,s,prompt=prompt,limit=limit,budget=budget,
                        cache_bytes=cache_bytes,read_ahead_cap=read_ahead_cap)
        created.append(d);return d
    started=time.perf_counter_ns()
    generation=ng.generate(path,expected,prompt,limit,trace=trace,cancel=cancel,on_token=on_token,_decoder_factory=factory)
    need(len(created)==1,'HOLD_DECODER_COUNT')
    memory=created[0].observation(generation['resources'])
    verify_sources()
    return dict(schema=SCHEMA,status='OBSERVED_C17_LOGICAL_MEMORY',generation=generation,memory=memory,
                elapsed_ns=time.perf_counter_ns()-started,authority=False,trained_model_qualification='NOT_RUN',
                product_decision='NO_CHANGE')


def parity(a,b):
    keys=('status','scope','prompt_ids','selected_ids','generated_ids','text','stop_reason','context_length','kv_positions','logits')
    return all(a.get(k)==b.get(k) for k in keys)


def probe(path,expected):
    """Bounded authored-fixture comparison with original best available C17 route."""
    rows=[]
    for prompt,limit in (('ab',3),('a',8),('ab a',8)):
        started=time.perf_counter_ns()
        ref=ad.generate(path,expected,prompt,limit,cache_bytes=0,trace=True)
        baseline=time.perf_counter_ns()-started
        a=generate(path,expected,prompt,limit,cache_bytes=0,read_ahead_cap=1,trace=True)
        b=generate(path,expected,prompt,limit,cache_bytes=0,read_ahead_cap=4,trace=True)
        need(parity(ref,a['generation']) and parity(ref,b['generation']),'HOLD_NEURAL_PARITY')
        need(a['memory']['raw_bytes']==b['memory']['raw_bytes'] and b['memory']['read_calls']==ref['resources']['tensor_reads'],
             'HOLD_LOGICAL_IO_PARITY')
        rows.append(dict(limit=limit,baseline_ns=baseline,demand_only_ns=a['elapsed_ns'],bounded_ns=b['elapsed_ns'],
                         exact_parity=True,selected=len(ref['selected_ids']),reference=ref['resources'],
                         demand_only=a['memory'],bounded=b['memory']))
    return dict(schema=SCHEMA,status='PASS_SCOPED_C17_LOGICAL_MEMORY',rows=rows,
                trained_model_qualification='NOT_RUN',physical_ssd_io='UNOBSERVED',product_decision='NO_CHANGE')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--brain',required=True,type=Path);p.add_argument('--expected',required=True)
    a=p.parse_args()
    result=probe(a.brain,a.expected)
    # Keep hosted logs bounded; the detailed receipts remain available in the API.
    for row in result['rows']:
        for k in ('demand_only','bounded'):row[k].pop('samples')
    print('G161_RESULT '+json.dumps(result,sort_keys=True),flush=True)
