"""C15 bounded, read-only dense Llama decoder; experimental numerical probe."""
import math, time, re
import numpy as np
import brain_container as bc
import gguf_inspector as gg
from conversion_contracts import legacy_llama

class DecoderError(ValueError): pass
class SchemaError(DecoderError):
    def __init__(self,issues):
        self.issues=tuple(issues);super().__init__('; '.join(self.issues[:8]))
def require(ok, reason):
    if not ok: raise DecoderError(reason)

TYPES={0:(1,4),1:(1,2),2:(32,18),8:(32,34)}
TILE=16
ARRAYS={'tokens':8,'scores':6,'token_type':5}
ARCH={'embedding_length','context_length','block_count','attention.head_count','attention.head_count_kv',
      'feed_forward_length','rope.dimension_count','rope.freq_base','attention.layer_norm_rms_epsilon'}
TOKEN=set(ARRAYS)|{'model','bos_token_id','eos_token_id','unknown_token_id','add_bos_token','add_eos_token'}

def read_metadata(stream,size,*,expected_policy=None):
    r=gg.Reader(stream,size)
    require(r.read(4)==b'GGUF' and r.unpack('I')==3,'GGUF v3 only')
    r.unpack('Q');count=r.unpack('Q');m={};fields={}
    require(count<=gg.MAX_META,'metadata count limit')
    for _ in range(count):
        key=r.name();t=r.unpack('I')
        require(key not in fields and t in gg.TYPES,'duplicate or unknown metadata')
        fields[key]={'type':gg.TYPES[t]}
        if key.startswith('llama.'):
            require(key[6:] in ARCH,'unsupported Llama metadata: '+key)
        elif key.startswith('tokenizer.'):
            require(key.startswith('tokenizer.ggml.') and (key[15:] in TOKEN or key in gg.OPTIONAL_IDS),'unsupported tokenizer metadata: '+key)
        elif not key.startswith('general.'):
            raise DecoderError('unsupported metadata: '+key)
        if key.startswith('tokenizer.ggml.') and key[15:] in ARRAYS:
            sub=ARRAYS[key[15:]]
            require(t==9 and r.unpack('I')==sub,'tokenizer array type')
            n=r.unpack('Q');require(0<n<=8192,'vocabulary bound')
            m[key]=[r.string(256) if sub==8 else r.unpack('f' if sub==6 else 'i') for _ in range(n)]
        elif key.startswith('llama.') or key.startswith('tokenizer.') or key in ('general.type','general.architecture'):
            require(t!=9,'scalar expected')
            m[key]=r.value(t,True)
        else:r.value(t,False)
    for suffix in ('bos_token_id','eos_token_id','unknown_token_id'):
        k='tokenizer.ggml.'+suffix
        require(fields.get(k,{}).get('type')=='UINT32','invalid required special ID type: '+k)
    for k,t in (('llama.rope.freq_base','FLOAT32'),('tokenizer.ggml.add_bos_token','BOOL'),('tokenizer.ggml.add_eos_token','BOOL')):
        require(k not in fields or fields[k]['type']==t,'invalid explicit metadata type: '+k)
    policy=gg.compatibility_policy(fields,m)
    if expected_policy is not None:require(policy==expected_policy,'compatibility policy mismatch')
    for k in gg.OPTIONAL_IDS & fields.keys():
        require(k in policy.get('optional_absent',{}),'unsupported optional token ID: '+k)
        del m[k]
    m.update(policy.get('defaulted',{}))
    m.pop('general.architecture',None)
    require(m.get('general.type','model')=='model','not a base model')
    return m

def metadata(reader):
    n=reader.manifest['source_bytes']
    m=read_metadata(reader.segment(),n)
    reader.check()
    return m

def finite(x):
    require(np.isfinite(x).all(),'nonfinite neural values')
    return x

def dequant(raw,typ):
    require(typ in TYPES,'unsupported lowering')
    _,width=TYPES[typ];require(len(raw)>0 and len(raw)%width==0,'bad block width')
    if typ in (0,1):return finite(np.frombuffer(raw,'<f4' if typ==0 else '<f2').astype(np.float32))
    blocks=np.frombuffer(raw,np.uint8).reshape(-1,width)
    scale=blocks[:,:2].copy().view('<f2').astype(np.float32)
    q=blocks[:,2:]
    if typ==2:q=np.concatenate((q&15,q>>4),axis=1).astype(np.int16)-8
    else:q=q.view(np.int8)
    return finite((q*scale).astype(np.float32).reshape(-1))

def rms(x,w,eps,*,unweighted_sink=None):
    raw=x/np.sqrt(np.mean(x*x)+eps)
    if unweighted_sink is not None:unweighted_sink(raw.copy())
    return finite(raw*w)
def rope(x,pos,base):
    angle=pos*base**(-np.arange(0,x.shape[-1],2,dtype=np.float64)/x.shape[-1])
    c=np.cos(angle);s=np.sin(angle);y=np.empty_like(x)
    y[...,::2]=x[...,::2]*c-x[...,1::2]*s;y[...,1::2]=x[...,::2]*s+x[...,1::2]*c
    return finite(y)

class Tokenizer:
    def __init__(self,m):
        def get(k):return m.get('tokenizer.ggml.'+k)
        require(get('model')=='llama','SentencePiece Llama only')
        tok,score,kind=(get(k) for k in ('tokens','scores','token_type'))
        require(all(isinstance(x,list) for x in (tok,score,kind)) and len(tok)==len(score)==len(kind),'tokenizer arrays')
        require(len(set(tok))==len(tok) and all(math.isfinite(x) for x in score),'invalid vocabulary')
        self.tokens=tuple(tok);self.kinds=tuple(kind)
        self.size=len(tok);self.bos=get('bos_token_id');self.eos=get('eos_token_id');self.unk=get('unknown_token_id')
        ids=(self.bos,self.eos,self.unk)
        require(all(type(i) is int and 0<=i<self.size for i in ids) and len(set(ids))==3,'special IDs')
        require(kind[self.bos]==kind[self.eos]==3 and kind[self.unk]==2,'special token types')
        require(all(type(k) is int and k in (1,2,3,6) for k in kind),'unsupported token type')
        self.byte_tokens={}
        for i,k in enumerate(kind):
            if k==6:
                require(type(tok[i]) is str and re.fullmatch(r'<0x[0-9A-F]{2}>',tok[i]) is not None,'invalid byte token spelling')
                self.byte_tokens[i]=int(tok[i][3:5],16)
        require(not self.byte_tokens or (len(self.byte_tokens)==256 and set(self.byte_tokens.values())==set(range(256))),'incomplete byte fallback table')
        self.byte_ids={v:k for k,v in self.byte_tokens.items()}
        self.normal={t:(i,score[i]) for i,t in enumerate(tok) if kind[i]==1}
        self.add_bos=get('add_bos_token')
        require(type(self.add_bos) is bool and get('add_eos_token') is False,'explicit BOS/EOS policy required')
    def raw_piece(self,token):
        """Unstripped piece bytes, special=False; not product emission permission."""
        require(type(token) is int and 0<=token<self.size,'invalid token ID')
        if token in self.byte_tokens:return bytes([self.byte_tokens[token]])
        if self.kinds[token] in (2,3):return b''
        require(self.kinds[token]==1,'unsupported token kind')
        return self.tokens[token].replace('▁',' ').encode('utf-8')
    def encode(self,text,*,add_special=None):
        require(add_special is None or type(add_special) is bool,'special-token mode')
        require(type(text) is str and 0<len(text)<=256 and text==text.strip() and '  ' not in text and all(32<=ord(c)<=126 and c not in '<>' for c in text),'unsupported prompt; printable ASCII, single internal spaces only')
        pieces=list('▁'+text.replace(' ','▁'))
        while True:
            candidates=[(self.normal[a+b][1],-i) for i,(a,b) in enumerate(zip(pieces,pieces[1:])) if a+b in self.normal]
            if not candidates:break
            i=-max(candidates)[1];pieces[i:i+2]=[''.join(pieces[i:i+2])]
        ids=[self.bos] if (self.add_bos if add_special is None else add_special and self.add_bos) else []
        for p in pieces:
            if p in self.normal:ids.append(self.normal[p][0])
            else:
                require(bool(self.byte_ids),'unknown token; byte fallback not supported')
                ids.extend(self.byte_ids[b] for b in p.encode('utf-8'))
        return ids

class Decoder:
    def __init__(self,path,sha,*,session=None):
        self.reader=bc.BrainReader(path,sha) if session is None else session.lease(path,sha,session.scope);self.position=0;self.poisoned=False
        self.bytes_read=0;self.reads=0;self.max_tile_bytes=0
        self._used=False;self._closed=True;self.k=None;self.v=None
    def __enter__(self):
        require(not self._used,'decoder request cannot reopen')
        self._used=True
        try:self.reader.__enter__()
        except (ValueError,OSError) as e:raise DecoderError(str(e)) from e
        self._closed=False
        try:self.compile();return self
        except BaseException as e:
            try:self.reader.__exit__(type(e),e,e.__traceback__)
            finally:self._release_state()
            if isinstance(e,(ValueError,OSError,KeyError)) and not isinstance(e,DecoderError):raise DecoderError(str(e)) from e
            raise
    def _release_state(self):
        # Drop request-local arrays even on partial compile, cancellation or failure.
        self.k=None;self.v=None;self._closed=True
    def __exit__(self,*args):
        if self._closed:return None
        try:return self.reader.__exit__(*args)
        finally:self._release_state()
    def compile(self):
        ir=self.reader.manifest['ir'];require(ir['format']=='GGUF' and legacy_llama(ir['architecture']),'GGUF dense Llama only')
        self.configure_schema(metadata(self.reader),self.reader.index)
        self.allocate_kv()
    def configure_schema(self,m,index):
        self.tokenizer=Tokenizer(m)
        def number(k,upper):
            v=m.get('llama.'+k);require(type(v) is int and 0<v<=upper,'unsupported '+k);return v
        self.d=number('embedding_length',1024);self.h=number('attention.head_count',32)
        self.kv=number('attention.head_count_kv',32);self.ff=number('feed_forward_length',4096)
        self.layers=number('block_count',16);self.context=number('context_length',512)
        require(self.d%self.h==0 and self.h%self.kv==0,'head geometry')
        self.hd=self.d//self.h
        require(self.hd%2==0 and self.hd==number('rope.dimension_count',1024),'full even RoPE only')
        self.eps=m.get('llama.attention.layer_norm_rms_epsilon');self.base=m.get('llama.rope.freq_base')
        require(type(self.eps) is float and 0<self.eps<=.01 and type(self.base) is float and 1<self.base<=1e9,'explicit RMS/RoPE parameters')
        v=self.tokenizer.size;d=self.d;kd=self.kv*self.hd
        expected={'token_embd.weight':(d,v),'output_norm.weight':(d,),'output.weight':(d,v)}
        if 'output.weight' not in index:expected.pop('output.weight')
        self.output='output.weight' if 'output.weight' in expected else 'token_embd.weight'
        for l in range(self.layers):
            p=f'blk.{l}.'
            expected.update({p+'attn_norm.weight':(d,),p+'ffn_norm.weight':(d,),p+'attn_q.weight':(d,d),p+'attn_k.weight':(d,kd),p+'attn_v.weight':(d,kd),p+'attn_output.weight':(d,d),p+'ffn_gate.weight':(d,self.ff),p+'ffn_up.weight':(d,self.ff),p+'ffn_down.weight':(self.ff,d)})
        issues=[]
        for name in sorted(set(expected)-set(index)):issues.append('missing tensor: '+name)
        for name in sorted(set(index)-set(expected)):issues.append('unexpected tensor: '+name)
        for name in sorted(set(expected)&set(index)):
            shape=expected[name];t=index[name];typ=t['type_id']
            if tuple(t['dimensions'])!=shape or typ not in TYPES:
                issues.append('shape/type: '+name);continue
            block,width=TYPES[typ]
            if not (shape[0]%block==0 and t['bytes']==math.prod(shape)//block*width and (len(shape)>1 or typ in (0,1))):
                issues.append('row/block layout: '+name)
        if issues:raise SchemaError(issues)
    def allocate_kv(self):
        kvshape=(self.layers,self.context,self.kv,self.hd)
        require(math.prod(kvshape)*8<=32*1024**2,'KV budget')
        self.k=np.zeros(kvshape,np.float32);self.v=np.zeros_like(self.k)
    def rows(self,name,start,n):
        t=self.reader.index[name];cols=t['dimensions'][0];typ=t['type_id'];block,width=TYPES[typ];stride=cols//block*width
        raw=self.reader.read(name,start*stride,n*stride)
        self.bytes_read+=len(raw);self.reads+=1;self.max_tile_bytes=max(self.max_tile_bytes,len(raw)+n*cols*4)
        return dequant(raw,typ).reshape(n,cols)
    def mat(self,name,x):
        n=self.reader.index[name]['dimensions'][1];out=np.empty(n,np.float32)
        for i in range(0,n,TILE):
            j=min(n,i+TILE);out[i:j]=self.rows(name,i,j-i)@x
        return finite(out)
    def norm(self,x,name,*,unweighted_sink=None):
        return rms(x,self.rows(name,0,1)[0],self.eps,unweighted_sink=unweighted_sink)
    def step(self,token,*,stage_sink=None):
        """Optional evaluator-only observer of actual operands/results; copies, no graph change."""
        require(not getattr(self,'_closed',False),'decoder request closed')
        require(not self.poisoned,'failed decoder cannot resume')
        require(type(token) is int and 0<=token<self.tokenizer.size,'invalid token ID')
        require(self.position<self.context,'context exhausted')
        require(stage_sink is None or callable(stage_sink),'invalid stage observer')
        pos=self.position
        def record(layer,name,value):
            if stage_sink is not None:stage_sink(pos,layer,name,value.copy())
        def norm_trace(x,name,l,stage):
            return self.norm(x,name,unweighted_sink=None if stage_sink is None else lambda raw:record(l,stage,raw))
        try:
            with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
                x=self.rows('token_embd.weight',token,1)[0].copy()
                for l in range(self.layers):
                    p=f'blk.{l}.'
                    z=norm_trace(x,p+'attn_norm.weight',l,'attn_rms');record(l,'attn_norm',z)
                    qr=self.mat(p+'attn_q.weight',z);record(l,'q_raw',qr)
                    q=rope(qr.reshape(self.h,self.hd),pos,self.base);record(l,'q_rope',q)
                    kr=self.mat(p+'attn_k.weight',z);record(l,'k_raw',kr)
                    self.k[l,pos]=rope(kr.reshape(self.kv,self.hd),pos,self.base);record(l,'k_rope',self.k[l,pos])
                    vr=self.mat(p+'attn_v.weight',z);record(l,'v_raw',vr)
                    self.v[l,pos]=vr.reshape(self.kv,self.hd)
                    a=np.empty_like(q)
                    for h in range(self.h):
                        i=h//(self.h//self.kv)
                        raw_score=self.k[l,:pos+1,i]@q[h]
                        score=raw_score/math.sqrt(self.hd)
                        pr=np.exp(score-score.max());pr/=pr.sum()
                        if stage_sink is not None:
                            record(l,f'kq:{h}',raw_score);record(l,f'prob:{h}',pr)
                            stage_sink(pos,l,'attention_domain',{'head':h,'kv_head':i,'logical_keys':list(range(pos+1)),'scale_denominator':math.sqrt(self.hd)})
                        a[h]=pr@self.v[l,:pos+1,i]
                    record(l,'kqv',a);record(l,'kqv_out',a.reshape(-1))
                    attn=self.mat(p+'attn_output.weight',a.reshape(-1));record(l,'attn_out',attn)
                    x=finite(x+attn);record(l,'ffn_inp',x)
                    z=norm_trace(x,p+'ffn_norm.weight',l,'ffn_rms');record(l,'ffn_norm',z)
                    g=self.mat(p+'ffn_gate.weight',z);record(l,'ffn_gate',g)
                    # Stable SiLU without exp overflow.
                    silu=g*np.exp(-np.logaddexp(0,-g));record(l,'ffn_silu',silu)
                    up=self.mat(p+'ffn_up.weight',z);record(l,'ffn_up',up)
                    product=silu*up;record(l,'ffn_swiglu',product)
                    down=self.mat(p+'ffn_down.weight',product);record(l,'ffn_down',down)
                    x=finite(x+down);record(l,'layer_residual',x)
                norm=norm_trace(x,'output_norm.weight',-1,'final_rms');record(-1,'result_norm',norm)
                logits=self.mat(self.output,norm);record(-1,'result_output',logits)
            self.position+=1;return logits
        except BaseException as e:
            self.poisoned=True
            if isinstance(e,(ValueError,OSError,FloatingPointError)) and not isinstance(e,DecoderError):raise DecoderError(str(e)) from e
            raise
    def metrics(self):
        return dict(tensor_bytes_read=self.bytes_read,tensor_reads=self.reads,raw_plus_decoded_tile_bytes=self.max_tile_bytes,kv_allocated_bytes=sum(x.nbytes for x in (self.k,self.v) if x is not None))

def probe(path,expected,text):
    start=time.perf_counter();cpu=time.process_time()
    with Decoder(path,expected) as d:
        ids=d.tokenizer.encode(text);require(len(ids)<=d.context,'prompt exceeds context')
        for token in ids:logits=d.step(token)
        ranked=np.argsort(-logits,kind='stable')[:5]
        return dict(status='EXPERIMENTAL_DECODER_PROBE',scope='NOT_REAL_MODEL_QUALIFIED',token_ids=ids,
                    top_logits=[{'id':int(i),'logit':float(logits[i])} for i in ranked],resources=d.metrics(),
                    wall_seconds=time.perf_counter()-start,cpu_seconds=time.process_time()-cpu)
