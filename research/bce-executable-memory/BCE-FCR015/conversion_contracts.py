"""C21-A immutable versioned contracts. No GUI, model imports or numerical execution."""
from dataclasses import dataclass, asdict
from types import MappingProxyType
import hashlib, json, re, math

VERSION=1
INVENTORY_VERSION=2
PLAN_VERSION=2
REQUEST_VERSION=2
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

ADAPTER_REGISTRY_VERSION=1

@dataclass(frozen=True)
class NeuralAdapter:
    architecture:str
    adapter_id:str
    version:int
    availability:str
    structural_container:bool
    executable_schema:bool
    tensor_types:tuple
    tokenizer_model:str|None
    routes:tuple
    backend:str|None
    precision:str|None
    operator_version:str|None
    limits:tuple
    rights_policy:str='BCE-LOCAL-RIGHTS-1'
    resource_policy:str='C21-EXISTING-ESTIMATOR'
    parser:str='C13-GGUF-V3-STRUCTURAL'
    @property
    def digest(self):return key(asdict(self))

LLAMA_V1=NeuralAdapter('llama','llama-dense-v1',1,'EXPERIMENTAL_SCHEMA_ONLY',True,True,
    ((0,'F32'),(1,'F16'),(2,'Q4_0'),(8,'Q8_0')),'llama',('C17','C19'),'cpu','fp32',
    'C15-unchanged',(('vocabulary',8192),('embedding',1024),('feed_forward',4096),
                     ('layers',16),('context',512),('heads',32),('kv_heads',32),('kv_bytes',32*1024**2)))
GEMMA4_RESERVED=NeuralAdapter('gemma4','gemma4-reserved-v1',1,'UNIMPLEMENTED',False,False,
    (),None,(),None,None,None,())
ADAPTERS=MappingProxyType({a.architecture:a for a in (LLAMA_V1,GEMMA4_RESERVED)})

def adapter_for(architecture):
    # No aliases, user registration, dynamic imports or implicit fallback.
    return ADAPTERS.get(architecture) if type(architecture) is str else None

def legacy_llama(architecture):
    # Existing C14/C15/ModelPlan v2 remain tied to the exact legacy contract.
    # A new descriptor alone can never enable a new execution route.
    return adapter_for(architecture) is LLAMA_V1

def capability(architecture):
    a=adapter_for(architecture)
    if a is None:
        return dict(registry_version=ADAPTER_REGISTRY_VERSION,adapter_id=None,
                    availability='UNKNOWN_ARCHITECTURE',parser='C13-GGUF-V3-STRUCTURAL',
                    structural_container=False,executable_schema=False,
                    tensor_types=[],routes=[],limits={},evidence='NOT_REAL_MODEL_QUALIFIED')
    return dict(registry_version=ADAPTER_REGISTRY_VERSION,adapter_id=a.adapter_id,
        adapter_version=a.version,adapter_digest=a.digest,availability=a.availability,
        parser=a.parser,structural_container=a.structural_container,executable_schema=a.executable_schema,
        tensor_types=[name for _,name in a.tensor_types],tokenizer_model=a.tokenizer_model,
        routes=list(a.routes),backend=a.backend,precision=a.precision,limits=dict(a.limits),
        rights_policy=a.rights_policy,resource_policy=a.resource_policy,
        evidence='NOT_REAL_MODEL_QUALIFIED',legacy_plan_version=PLAN_VERSION if a is LLAMA_V1 else None)

def adapter_binding(inventory,plan,runtime_digest,profile_digest):
    """Additional current-operation identity; legacy plan/grant/ticket bytes unchanged."""
    check(legacy_llama(inventory.architecture) and plan.architecture==inventory.architecture
          and plan.operator_version==LLAMA_V1.operator_version
          and sha(runtime_digest) and sha(profile_digest),'INVALID_ADAPTER_BINDING')
    return key(dict(registry_version=ADAPTER_REGISTRY_VERSION,adapter_digest=LLAMA_V1.digest,
        source_id=inventory.source.id,inventory_id=inventory.id,plan_id=plan.id,
        runtime_digest=runtime_digest,profile_digest=profile_digest))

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
        check(natural(self.length,64*1024**3) and self.length>0 and sha(self.sha256) and self.origin=='LOCAL_DIGEST_NOT_AUTHENTICATED','INVALID_IDENTITY')
    @property
    def id(self):return key(asdict(self))
    @property
    def components(self):return (('model',self.length,self.sha256),)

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
        check(all(natural(x) for x in (self.type_id,self.offset,self.length,self.elements)) and self.length>0 and self.elements==math.prod(self.axes),'INVALID_RANGE')

@dataclass(frozen=True)
class Inventory:
    source:SourceIdentity
    architecture:str
    shard_count:int
    header_bytes:int
    tensors:tuple
    metadata_digest:str
    quant_version:int|None
    policy_json:str='{}' # canonical bounded normalized metadata, no token/template payload
    version:int=INVENTORY_VERSION
    def __post_init__(self):
        check(self.version==INVENTORY_VERSION and type(self.version) is int and isinstance(self.source,SourceIdentity),'INVALID_VERSION')
        check(type(self.tensors) is tuple and 0<len(self.tensors)<=20000 and all(isinstance(t,Tensor) for t in self.tensors),'INVALID_TENSORS')
        check(len({t.name for t in self.tensors})==len(self.tensors),'DUPLICATE_TENSOR')
        check(type(self.architecture) is str and natural(self.header_bytes,self.source.length) and natural(self.shard_count) and self.shard_count>=1 and sha(self.metadata_digest),'INVALID_INVENTORY')
        check(self.quant_version is None or natural(self.quant_version),'INVALID_QUANT_VERSION')
        check(type(self.policy_json) is str and len(self.policy_json)<=64*1024**2,'INVALID_POLICY')
        policy=json.loads(self.policy_json);check(type(policy) is dict and canonical(policy).decode()==self.policy_json,'INVALID_POLICY')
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
    route:str='C17'
    backend:str='cpu'
    precision:str='fp32'
    requested_context:int|None=None
    version:int=REQUEST_VERSION
    def __post_init__(self):
        check(type(self.version) is int and self.version==REQUEST_VERSION and self.operation in ('convert','run') and sha(self.profile_digest),'INVALID_REQUEST')
        check(type(self.prompt_tokens) is int and 1<=self.prompt_tokens<=512 and type(self.output_limit) is int and 1<=self.output_limit<=512,'INVALID_REQUEST')
        check(self.requested_context is None or (type(self.requested_context) is int and self.prompt_tokens<=self.requested_context<=512),'INVALID_CONTEXT')
        check(self.backend=='cpu' and self.precision=='fp32' and self.route in ('C17','C19'),'UNSUPPORTED_FEATURE')

@dataclass(frozen=True)
class ModelPlan:
    architecture:str
    tokenizer_digest:str
    graph_digest:str
    output_role:str
    geometry:tuple
    operator_version:str='C15-unchanged'
    roles:tuple=()
    task_spec:tuple=('greedy','ASCII_SENTENCEPIECE_LLAMA','TOKEN_IDS','FP32_LOGITS','LOWEST_ID_TIE')
    version:int=PLAN_VERSION
    def __post_init__(self):
        check(type(self.version) is int and self.version==PLAN_VERSION and legacy_llama(self.architecture) and sha(self.tokenizer_digest) and sha(self.graph_digest) and self.output_role in ('output.weight','token_embd.weight') and self.operator_version=='C15-unchanged','INVALID_PLAN')
        check(type(self.geometry) is tuple and len(self.geometry)==7 and all(natural(x) and x>0 for x in self.geometry),'INVALID_GEOMETRY')
        check(type(self.roles) is tuple and 0<len(self.roles)<=20000 and all(type(r) is tuple and len(r)==3 and type(r[0]) is str and type(r[1]) is tuple and all(natural(x) and x>0 for x in r[1]) and natural(r[2]) for r in self.roles),'INVALID_ROLES')
        check(len({r[0] for r in self.roles})==len(self.roles) and self.task_spec in (('greedy','ASCII_SENTENCEPIECE_LLAMA','TOKEN_IDS','FP32_LOGITS','LOWEST_ID_TIE'),('greedy','ASCII_SENTENCEPIECE_LLAMA_BYTE_FALLBACK_1','TOKEN_IDS','FP32_LOGITS','LOWEST_ID_TIE')),'INVALID_TASK')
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
        check(type(self.eligible) is bool and type(self.reasons) is tuple and self.eligible==(self.plan_id is not None and not self.reasons) and all(type(r) is str and 0<len(r)<=8192 for r in self.reasons) and self.evidence=='SCHEMA_ONLY_NOT_REAL_MODEL_QUALIFIED','INVALID_DECISION')


@dataclass(frozen=True)
class BuildTicket:
    source_sha256:str
    plan_id:str
    destination_id:str
    format_version:str='BCE-BRAIN-1'
    writer_version:str='C14-byte-identical-v1'
    version:int=VERSION
    def __post_init__(self):
        check(type(self.version) is int and self.version==VERSION and all(sha(x) for x in (self.source_sha256,self.plan_id,self.destination_id)) and self.format_version=='BCE-BRAIN-1' and self.writer_version=='C14-byte-identical-v1','INVALID_TICKET')
    @property
    def id(self):return key(asdict(self))
