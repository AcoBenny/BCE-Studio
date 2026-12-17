"""C21-A immutable versioned contracts. No GUI, model imports or numerical execution."""
from dataclasses import dataclass, asdict
import hashlib, json, re

VERSION=1
def canonical(value):
    return json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')
def key(value):
    return hashlib.sha256(canonical(value)).hexdigest()
def check(ok,code):
    if not ok: raise ValueError(code)
def sha(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}',value) is not None
def natural(x,maximum=2**63-1):
    return type(x) is int and 0<=x<=maximum

@dataclass(frozen=True)
class SourceIdentity:
    format:str
    format_version:int
    length:int
    sha256:str
    origin:str='LOCAL_DIGEST_NOT_AUTHENTICATED'
    version:int=VERSION
    def __post_init__(self):
        check(self.version==VERSION and type(self.version) is int and self.format=='GGUF' and self.format_version==3 and type(self.format_version) is int,'INVALID_FORMAT')
        check(natural(self.length,64*1024**3) and self.length>0 and sha(self.sha256),'INVALID_IDENTITY')
    @property
    def id(self):return key(asdict(self))

@dataclass(frozen=True)
class Tensor:
    name:str
    axes:tuple
    type_id:int
    offset:int
    length:int
    elements:int
    def __post_init__(self):
        check(type(self.name) is str and 0<len(self.name)<=256 and all(ord(c)>=32 for c in self.name),'INVALID_TENSOR')
        check(type(self.axes) is tuple and 1<=len(self.axes)<=4 and all(natural(x) and x>0 for x in self.axes),'INVALID_AXES')
        check(all(natural(x) for x in (self.type_id,self.offset,self.length,self.elements)) and self.length>0 and self.elements>0,'INVALID_RANGE')

@dataclass(frozen=True)
class Inventory:
    source:SourceIdentity
    architecture:str
    shard_count:int
    header_bytes:int
    tensors:tuple
    metadata_digest:str
    quant_version:int|None
    version:int=VERSION
    def __post_init__(self):
        check(self.version==VERSION and type(self.version) is int and isinstance(self.source,SourceIdentity),'INVALID_VERSION')
        check(type(self.tensors) is tuple and 0<len(self.tensors)<=20000 and all(isinstance(t,Tensor) for t in self.tensors),'INVALID_TENSORS')
        check(len({t.name for t in self.tensors})==len(self.tensors),'DUPLICATE_TENSOR')
        check(type(self.architecture) is str and natural(self.header_bytes,self.source.length) and natural(self.shard_count) and self.shard_count>=1 and sha(self.metadata_digest),'INVALID_INVENTORY')
        check(self.quant_version is None or natural(self.quant_version),'INVALID_QUANT_VERSION')
        end=self.header_bytes
        for t in sorted(self.tensors,key=lambda t:t.offset):
            check(end<=t.offset and t.offset+t.length<=self.source.length,'INVALID_RANGE')
            end=t.offset+t.length
    @property
    def id(self):return key(asdict(self))

@dataclass(frozen=True)
class Request:
    operation:str
    profile_digest:str
    prompt_tokens:int
    output_limit:int
    backend:str='cpu'
    precision:str='fp32'
    version:int=VERSION
    def __post_init__(self):
        check(type(self.version) is int and self.version==VERSION and self.operation in ('convert','run') and sha(self.profile_digest),'INVALID_REQUEST')
        check(type(self.prompt_tokens) is int and self.prompt_tokens>0 and type(self.output_limit) is int and 1<=self.output_limit<=512,'INVALID_REQUEST')
        check(self.backend=='cpu' and self.precision=='fp32','UNSUPPORTED_FEATURE')

@dataclass(frozen=True)
class ModelPlan:
    architecture:str
    tokenizer_digest:str
    graph_digest:str
    output_role:str
    geometry:tuple
    operator_version:str='C15-unchanged'
    version:int=VERSION
    def __post_init__(self):
        check(type(self.version) is int and self.version==VERSION and self.architecture=='llama' and sha(self.tokenizer_digest) and sha(self.graph_digest),'INVALID_PLAN')
        check(type(self.geometry) is tuple and len(self.geometry)==7 and all(natural(x) and x>0 for x in self.geometry),'INVALID_GEOMETRY')
    @property
    def id(self):return key(asdict(self))

@dataclass(frozen=True)
class Decision:
    source_id:str
    plan_id:str|None
    eligible:bool
    reasons:tuple
    evidence:str='SCHEMA_ONLY_NOT_REAL_MODEL_QUALIFIED'
    version:int=VERSION
    def __post_init__(self):
        check(type(self.version) is int and self.version==VERSION and sha(self.source_id) and (self.plan_id is None or sha(self.plan_id)),'INVALID_DECISION')
        check(type(self.eligible) is bool and type(self.reasons) is tuple and self.eligible==(self.plan_id is not None and not self.reasons),'INVALID_DECISION')
