"""C17 bounded CPU scheduler over C15/C16; no changes to neural arithmetic."""
import numpy as np
import brain_container as bc
import llama_decoder as ld
import neural_generation as ng

MIN_BUDGET=128*1024
MAX_BUDGET=128*1024**2
DEFAULT_BUDGET=4*1024**2
MAX_CACHE=8*1024**2
DEFAULT_CACHE=256*1024
MAX_AHEAD=4

class Governor:
    """Explicit conservative array estimate, NOT a process/OS/BLAS memory cap."""
    def __init__(self,budget,cache_bytes,backend):
        ld.require(type(budget) is int and MIN_BUDGET<=budget<=MAX_BUDGET,'array budget 128KiB..128MiB')
        ld.require(cache_bytes is None or (type(cache_bytes) is int and 0<=cache_bytes<=MAX_CACHE),'cache budget auto or 0..8MiB')
        ld.require(backend=='cpu','GPU backend not qualified')
        self.budget=budget;self.auto_cache=cache_bytes is None;self.requested_cache=DEFAULT_CACHE if self.auto_cache else cache_bytes
    def plan(self,d,capacity):
        self.kv_bytes=d.layers*capacity*d.kv*d.hd*8
        self.activation_reserve=65536+4*(30*d.d+10*d.ff+8*d.tokenizer.size+8*d.h*capacity)
        width=max(d.d,d.ff)
        # 24B per element reserves raw slice, packed quant intermediates, float result.
        self.tile_reserve=24*ld.TILE*width
        unit=4*ld.TILE*width # worst-case raw bytes for one tile
        remaining=self.budget-self.kv_bytes-self.activation_reserve-self.tile_reserve
        ld.require(remaining>=unit,f'array budget cannot admit planned KV and one tile: need {self.budget-remaining+unit} bytes, budget {self.budget}')
        self.cache_limit=min(self.requested_cache,max(0,(remaining-unit)//2))
        # Tiny reusable banks can benefit from residency. Avoid default partial cache
        # on larger banks unless explicitly requested; threshold is a policy, not proof.
        decoded_weight_bytes=sum(4*t['elements'] for t in d.reader.index.values())
        if self.auto_cache and (capacity<3 or self.cache_limit*4<decoded_weight_bytes):
            self.cache_limit=0
        self.ahead=max(1,min(MAX_AHEAD,(remaining-self.cache_limit)//unit))
        self.slab_limit=self.ahead*unit
        self.envelope=self.kv_bytes+self.activation_reserve+self.tile_reserve+self.cache_limit+self.slab_limit
        ld.require(self.envelope<=self.budget,'array envelope')

class AdaptiveDecoder(ld.Decoder):
    """ELRAM direct slices; SPARK session-local immutable decoded tile reuse."""
    def __init__(self,path,sha,*,prompt,limit,budget=DEFAULT_BUDGET,cache_bytes=None,backend='cpu',admission=None,session=None):
        super().__init__(path,sha,session=session)
        ld.require(type(limit) is int and 1<=limit<=ng.MAX_NEW,'max_new_tokens must be 1..512')
        self.prompt=prompt;self.limit=limit;self.admission=admission;self.g=Governor(budget,cache_bytes,backend)
        self.cache={};self.cache_bytes=0;self.cache_hits=0;self.cache_misses=0;self.prefetch_reads=0;self.dequant_tiles=0
    def allocate_kv(self):
        ids=self.tokenizer.encode(self.prompt)
        ld.require(len(ids)<=self.context,'prompt exceeds context')
        self.capacity=min(self.context,len(ids)+self.limit-1)
        self.g.plan(self,self.capacity)
        # Retain original C15 model-level KV admission, then allocate only request horizon.
        ld.require(self.layers*self.context*self.kv*self.hd*8<=32*1024**2,'KV budget')
        if self.admission is not None:self.admission(self,len(ids),self.capacity)
        shape=(self.layers,self.capacity,self.kv,self.hd)
        self.k=np.zeros(shape,np.float32);self.v=np.zeros_like(self.k)
        # Admission by whole decoded footprint; small recurrent operators first.
        # Tied embedding/head excluded: mixed single-row and mat ranges could duplicate.
        candidates=[]
        for name,t in self.reader.index.items():
            if name=='token_embd.weight' and self.output==name:continue
            size=4*t['elements']
            candidates.append((size,name))
        self.cache_names=set();reserved=0
        for size,name in sorted(candidates):
            if reserved+size<=self.g.cache_limit:
                self.cache_names.add(name);reserved+=size
        self.cache_reserved=reserved
    def stride(self,name):
        t=self.reader.index[name];cols=t['dimensions'][0];typ=t['type_id'];block,width=ld.TYPES[typ]
        return cols,typ,cols//block*width
    def raw(self,name,start,n):
        cols,typ,stride=self.stride(name)
        raw=self.reader.read(name,start*stride,n*stride)
        self.bytes_read+=len(raw);self.reads+=1
        return raw
    def hit(self,key):
        if key not in self.cache:return None
        # A cache hit must not bypass C14 file identity checks.
        self.reader.check()
        self.cache_hits+=1;return self.cache[key]
    def decode(self,key,raw):
        name,start,n=key;cols,typ,stride=self.stride(name)
        self.max_tile_bytes=max(self.max_tile_bytes,len(raw)+n*cols*4)
        self.dequant_tiles+=1
        result=ld.dequant(raw,typ).reshape(n,cols)
        if name in self.cache_names:
            self.cache_misses+=1
            ld.require(key not in self.cache and self.cache_bytes+result.nbytes<=self.g.cache_limit,'cache envelope')
            result.flags.writeable=False;self.cache[key]=result;self.cache_bytes+=result.nbytes
        return result
    def rows(self,name,start,n):
        key=(name,start,n);cached=self.hit(key)
        if cached is not None:return cached
        return self.decode(key,self.raw(name,start,n))
    def mat(self,name,x):
        n=self.reader.index[name]['dimensions'][1];out=np.empty(n,np.float32);i=0
        _,_,stride=self.stride(name)
        while i<n:
            j=min(n,i+ld.TILE);key=(name,i,j-i)
            cached=self.hit(key)
            if cached is not None:out[i:j]=cached@x;i=j;continue
            # Coalesced synchronous read-ahead of consecutive uncached tiles.
            # Dequant and BLAS tile geometry remain C15's 16 rows.
            end=j
            for _ in range(self.g.ahead-1):
                if end>=n:break
                nxt=min(n,end+ld.TILE)
                if (name,end,nxt-end) in self.cache:break
                end=nxt
            raw=self.raw(name,i,end-i)
            if end>j:self.prefetch_reads+=1
            start=i
            while i<end:
                j=min(end,i+ld.TILE)
                tile=self.decode((name,i,j-i),raw[(i-start)*stride:(j-start)*stride])
                out[i:j]=tile@x
                del tile
                i=j
            del raw
        return ld.finite(out)
    def step(self,token,*,stage_sink=None):
        ld.require(not getattr(self,'_closed',False),'decoder request closed')
        ld.require(self.position<self.capacity,'planned KV horizon exhausted')
        return super().step(token,stage_sink=stage_sink)
    def _release_state(self):
        try:super()._release_state()
        finally:self.cache.clear();self.cache_bytes=0
    def metrics(self):
        return dict(super().metrics(),backend='cpu',budget_bytes=self.g.budget,
                    estimated_array_envelope_bytes=self.g.envelope,activation_reserve_bytes=self.g.activation_reserve,
                    tile_reserve_bytes=self.g.tile_reserve,raw_slab_limit_bytes=self.g.slab_limit,
                    cache_mode='auto' if self.g.auto_cache else 'explicit',cache_limit_bytes=self.g.cache_limit,decoded_cache_bytes=self.cache_bytes,cache_reserved_bytes=self.cache_reserved,
                    cache_hits=self.cache_hits,cache_misses=self.cache_misses,dequant_tiles=self.dequant_tiles,
                    prefetch_reads=self.prefetch_reads,read_ahead_tiles=self.g.ahead,kv_capacity=self.capacity,
                    full_context_kv_bytes=self.layers*self.context*self.kv*self.hd*8)

def generate(path,expected,text,max_new_tokens=32,*,budget=DEFAULT_BUDGET,cache_bytes=None,backend='cpu',cancel=None,on_token=None,trace=False,admission=None,session=None):
    def factory(p,s):return AdaptiveDecoder(p,s,prompt=text,limit=max_new_tokens,budget=budget,cache_bytes=cache_bytes,backend=backend,admission=admission,session=session)
    r=ng.generate(path,expected,text,max_new_tokens,cancel=cancel,on_token=on_token,trace=trace,_decoder_factory=factory)
    r['execution']='C17_ADAPTIVE_CPU';return r
