"""C13 bounded, read-only GGUF v3 LE inventory. No model execution or conversion."""
import argparse
import collections
import hashlib
import functools
import json
import math
import os
import stat
import struct
import sys
from pathlib import Path

SCHEMA = 'BCE-GGUF-INSPECT-1'
REFERENCE = 'ggml-org/llama.cpp@77d428cd108ce44220489bd8539ee296d18db498'
MAX_FILE = 64 * 1024**3
MAX_HEADER = 64 * 1024**2
MAX_TENSORS = 20000
MAX_META = 4096
MAX_NAME = 256
MAX_STRING = 1024**2
MAX_ARRAY = 1000000
MAX_ELEMENTS = 2**63-1
HASH_CHUNK = 1024**2
# Format-only block geometry, checked against pinned upstream constants.
# Recognition is NOT a BCE dequantization or runtime support claim.
QUANT = {
    0:('F32',1,4), 1:('F16',1,2), 2:('Q4_0',32,18), 3:('Q4_1',32,20),
    6:('Q5_0',32,22), 7:('Q5_1',32,24), 8:('Q8_0',32,34), 9:('Q8_1',32,36),
    10:('Q2_K',256,84), 11:('Q3_K',256,110), 12:('Q4_K',256,144),
    13:('Q5_K',256,176), 14:('Q6_K',256,210), 15:('Q8_K',256,292),
    16:('IQ2_XXS',256,66), 17:('IQ2_XS',256,74), 18:('IQ3_XXS',256,98),
    19:('IQ1_S',256,50), 20:('IQ4_NL',32,18), 21:('IQ3_S',256,110),
    22:('IQ2_S',256,82), 23:('IQ4_XS',256,136),
    24:('I8',1,1), 25:('I16',1,2), 26:('I32',1,4), 27:('I64',1,8),
    28:('F64',1,8), 29:('IQ1_M',256,56), 30:('BF16',1,2),
    34:('TQ1_0',256,54), 35:('TQ2_0',256,66), 39:('MXFP4',32,17),
    40:('NVFP4',64,36), 41:('Q1_0',128,18), 42:('Q2_0',64,18),
    43:('F8_E4M3',1,1), 143:('PTQ1_0',128,28),
}
SCALAR = {0:'B',1:'b',2:'H',3:'h',4:'I',5:'i',6:'f',7:'B',10:'Q',11:'q',12:'d'}
TYPES = {0:'UINT8',1:'INT8',2:'UINT16',3:'INT16',4:'UINT32',5:'INT32',
         6:'FLOAT32',7:'BOOL',8:'STRING',9:'ARRAY',10:'UINT64',11:'INT64',12:'FLOAT64'}
from conversion_contracts import legacy_llama
CANDIDATE_ARCH = frozenset({'llama'})  # legacy public constant; actual gate below
META_VALUE_KEYS = {'general.architecture','general.name','general.license','general.type',
                   'general.file_type','general.quantization_version','general.alignment',
                   'split.count','split.no','split.tensors.count','tokenizer.ggml.model','tokenizer.ggml.pre'}
ARCH_SUFFIX = {'context_length','embedding_length','block_count','feed_forward_length',
               'attention.head_count','attention.head_count_kv','attention.key_length',
               'attention.value_length','rope.dimension_count','rope.freq_base','expert_count','expert_used_count'}
SPECIAL_SUFFIX = {'bos_token_id','eos_token_id','eot_token_id','eom_token_id','unknown_token_id',
                  'padding_token_id','separator_token_id','seperator_token_id','mask_token_id','add_bos_token','add_eos_token'}

class InspectionError(ValueError):
    """Malformed or outside the declared bounded inspection envelope."""

def require(ok, message):
    if not ok:
        raise InspectionError(message)

# Pinned llama.cpp legacy SentencePiece compatibility. Preserve raw fields separately.
OPTIONAL_IDS={'tokenizer.ggml.'+k for k in ('padding_token_id','separator_token_id','seperator_token_id')}
LEGACY_DEFAULTS={'llama.rope.freq_base':10000.0,'tokenizer.ggml.add_bos_token':True,'tokenizer.ggml.add_eos_token':False}

def compatibility_policy(fields,raw):
    if raw.get('general.architecture')!='llama' or raw.get('tokenizer.ggml.model')!='llama':
        return {}
    absent={}
    for k in sorted(OPTIONAL_IDS & fields.keys()):
        if fields[k]['type']=='UINT32' and type(raw.get(k)) is int and raw[k]==2**32-1:
            absent[k]={'type':'UINT32','raw':raw[k],'effective':None}
    aliases={'tokenizer.ggml.separator_token_id','tokenizer.ggml.seperator_token_id'}
    if aliases <= fields.keys():
        require(aliases <= absent.keys(),'conflicting or unsupported SEP aliases')
    defaults={k:v for k,v in LEGACY_DEFAULTS.items() if k not in fields}
    if not absent and not defaults:return {}
    return {'version':'LLAMA_SPM_LEGACY_1','reference':REFERENCE,'defaulted':defaults,'optional_absent':absent}

class Reader:
    def __init__(self, stream, size):
        self.f = stream
        self.limit = min(size, MAX_HEADER)
        self.strings = 0

    def read(self, n):
        require(0 <= n <= self.limit - self.f.tell(), 'truncated or oversized header')
        b = self.f.read(n)
        require(len(b) == n, 'truncated header')
        return b

    def unpack(self, fmt):
        return struct.unpack('<'+fmt, self.read(struct.calcsize('<'+fmt)))[0]

    def skip(self, n):
        require(0 <= n <= self.limit-self.f.tell(), 'truncated or oversized array')
        self.f.seek(n, os.SEEK_CUR)

    def string(self, limit=MAX_STRING):
        n = self.unpack('Q')
        require(n <= limit, 'string limit')
        self.strings += 1
        require(self.strings <= MAX_ARRAY+MAX_META+MAX_TENSORS, 'total string count')
        try:
            return self.read(n).decode('utf-8')
        except UnicodeDecodeError as e:
            raise InspectionError('invalid UTF-8') from e

    def name(self):
        value = self.string(MAX_NAME)
        require(value and all(ord(c)>=32 and ord(c)!=127 for c in value), 'invalid name')
        return value

    def value(self, t, retain):
        require(t in TYPES, 'unknown metadata type')
        if t == 8:
            value = self.string()
            if retain:
                require(len(value)<=512, 'selected metadata string limit')
                return value
            return {'string_length':len(value)}
        if t == 9:
            sub, count = self.unpack('I'), self.unpack('Q')
            require(sub in TYPES and sub != 9, 'unsupported array element type')
            require(count <= MAX_ARRAY, 'array element limit')
            if sub == 8:
                require(count <= (self.limit-self.f.tell())//8, 'truncated string array')
                for _ in range(count):
                    self.string()
            elif sub == 7:
                left = count
                while left:
                    b = self.read(min(left, HASH_CHUNK))
                    require(all(x in (0,1) for x in b), 'invalid bool array')
                    left -= len(b)
            else:
                self.skip(count*struct.calcsize('<'+SCALAR[sub]))
            return {'element_type':TYPES[sub], 'count':count}
        value = self.unpack(SCALAR[t])
        if t == 7:
            require(value in (0,1), 'invalid bool')
            value = bool(value)
        if isinstance(value,float):
            require(math.isfinite(value), 'nonfinite metadata scalar')
        return value if retain else None

def _fingerprint(s):
    return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)

# Use one identity namespace for a path and its opened descriptor on Windows.
# Python's path-based stat and fd-based stat can disagree; comparing partial
# metadata or discarding identity fields would allow file substitution.
@functools.lru_cache(maxsize=1)
def _win_api():
    import ctypes as c
    from ctypes import wintypes as w
    k=c.WinDLL('kernel32',use_last_error=True)
    k.CreateFileW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,c.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
    k.CreateFileW.restype=w.HANDLE
    k.CloseHandle.argtypes=[w.HANDLE];k.CloseHandle.restype=w.BOOL
    k.GetFileType.argtypes=[w.HANDLE];k.GetFileType.restype=w.DWORD
    k.GetFileInformationByHandleEx.argtypes=[w.HANDLE,c.c_int,c.c_void_p,w.DWORD]
    k.GetFileInformationByHandleEx.restype=w.BOOL
    return c,k

def _win_open(path,access,share):
    c,k=_win_api()
    h=k.CreateFileW(os.path.abspath(os.fspath(path)),access,share,None,3,0x00200000,None)
    if h==c.c_void_p(-1).value:raise c.WinError(c.get_last_error())
    return h

def _win_close(handle):
    c,k=_win_api()
    if not k.CloseHandle(handle):raise c.WinError(c.get_last_error())

def _win_info(handle):
    c,k=_win_api()
    class Basic(c.Structure):
        _fields_=[('created',c.c_int64),('access',c.c_int64),('write',c.c_int64),('change',c.c_int64),('attrs',c.c_uint32)]
    class Standard(c.Structure):
        _fields_=[('allocated',c.c_int64),('size',c.c_int64),('links',c.c_uint32),('pending',c.c_ubyte),('directory',c.c_ubyte)]
    class Id(c.Structure):
        _fields_=[('volume',c.c_uint64),('file',c.c_ubyte*16)]
    require(k.GetFileType(handle)==1,'regular disk file required')
    b,st,i=Basic(),Standard(),Id()
    for cls,value in ((0,b),(1,st),(18,i)):
        if not k.GetFileInformationByHandleEx(handle,cls,c.byref(value),c.sizeof(value)):raise c.WinError(c.get_last_error())
    fid=int.from_bytes(bytes(i.file),'little')
    require(not (b.attrs&0x400) and not st.directory and not st.pending and st.size>=0 and st.links>0 and fid!=0 and i.volume!=0,'regular non-reparse file identity required')
    return (i.volume,fid,st.size,b.write,b.change),st.links

def _file_identity(f):
    if os.name=='nt':
        import msvcrt
        return _win_info(msvcrt.get_osfhandle(f.fileno()))[0]
    st=os.fstat(f.fileno());require(_regular(st),'regular non-link file required')
    return _fingerprint(st)

def _file_links(f):
    if os.name=='nt':
        import msvcrt
        return _win_info(msvcrt.get_osfhandle(f.fileno()))[1]
    return os.fstat(f.fileno()).st_nlink

def _path_identity(path):
    if os.name=='nt':
        # Read attributes only; open the reparse object itself, never follow it.
        h=_win_open(path,0x80,7)
        try:return _win_info(h)[0]
        finally:_win_close(h)
    st=Path(path).lstat();require(_regular(st),'regular non-link file required')
    return _fingerprint(st)

def _open_regular(path,mode='rb'):
    if os.name=='nt':
        import msvcrt
        # The verified writer needs delete sharing for create-only hardlink
        # publication and stage cleanup. Readers/writers both deny other writes.
        h=_win_open(path,0xc0000000 if mode=='r+b' else 0x80000000,5)
        try:
            _win_info(h)
            return msvcrt.open_osfhandle(h,(os.O_RDWR if mode=='r+b' else os.O_RDONLY)|os.O_BINARY)
        except BaseException:_win_close(h);raise
    flags=(os.O_RDONLY if mode=='rb' else os.O_RDWR)|getattr(os,'O_BINARY',0)|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0)
    return os.open(path,flags)

def _regular(s):
    return stat.S_ISREG(s.st_mode) and not (getattr(s,'st_file_attributes',0)&0x400)

def _hash_file(f):
    f.seek(0)
    remaining=os.fstat(f.fileno()).st_size
    require(remaining<=MAX_FILE,'source exceeds hash envelope')
    h=hashlib.sha256()
    while remaining:
        b=f.read(min(remaining,HASH_CHUNK))
        require(bool(b),'source truncated during hash')
        h.update(b);remaining-=len(b)
    require(not f.read(1),'source grew during hash')
    return h.hexdigest()

def _retained(key):
    return (key in META_VALUE_KEYS or
            key.startswith('tokenizer.ggml.') and key.split('.')[-1] in SPECIAL_SUFFIX or
            '.' in key and key.split('.',1)[1] in ARCH_SUFFIX)

def _parse(f, size):
    r = Reader(f,size)
    require(r.read(4)==b'GGUF','invalid GGUF magic')
    require(r.unpack('I')==3,'only little-endian GGUF v3 supported')
    nt,nm=r.unpack('Q'),r.unpack('Q')
    require(1<=nt<=MAX_TENSORS and nm<=MAX_META,'tensor or metadata count limit')
    fields,selected={},{}
    for _ in range(nm):
        key=r.name()
        require(key not in fields,'duplicate metadata key')
        t=r.unpack('I')
        value=r.value(t,_retained(key))
        fields[key]={'type':TYPES[t], **(value if isinstance(value,dict) else {})}
        if _retained(key):
            selected[key]=value
    for key in ('general.architecture','general.name','general.license','general.type','tokenizer.ggml.model','tokenizer.ggml.pre'):
        if key in selected:
            require(fields[key]['type']=='STRING' and isinstance(selected[key],str),'invalid selected string type')
    arch=selected.get('general.architecture')
    require(isinstance(arch,str) and arch and all(c.isascii() and (c.isalnum() or c in '_-') for c in arch),'missing or invalid architecture')
    for key in ('general.alignment','general.file_type','general.quantization_version','split.count','split.no','split.tensors.count'):
        if key in selected:
            require(type(selected[key]) is int and selected[key]>=0,'invalid selected integer type')
    alignment=selected.get('general.alignment',32)
    require(type(alignment) is int and 8<=alignment<=4096 and alignment&(alignment-1)==0,'unsupported alignment')
    if 'general.alignment' in fields:
        require(fields['general.alignment']['type']=='UINT32','alignment type')
    tensors, names, quant = [],set(),{}
    total_elems=total_bytes=0
    for _ in range(nt):
        name=r.name()
        require(name not in names,'duplicate tensor name')
        names.add(name)
        nd=r.unpack('I')
        require(1<=nd<=4,'tensor rank')
        dims=[r.unpack('Q') for _ in range(nd)]
        require(all(0<x<=MAX_ELEMENTS for x in dims),'tensor dimension')
        n=math.prod(dims)
        require(n<=MAX_ELEMENTS-total_elems,'tensor element overflow')
        qid=r.unpack('I');offset=r.unpack('Q')
        require(qid in QUANT,'unsupported tensor quantization id: '+str(qid))
        q,block,width=QUANT[qid]
        require(dims[0]%block==0,'quantized row not block aligned')
        length=n//block*width
        require(length<=size and offset%alignment==0 and offset<=size-length,'tensor offset or size')
        tensors.append(dict(name=name,dimensions=dims,type=q,type_id=qid,offset=offset,bytes=length,elements=n))
        entry=quant.setdefault(q,dict(tensors=0,bytes=0,elements=0))
        entry['tensors']+=1;entry['bytes']+=length;entry['elements']+=n
        total_elems+=n;total_bytes+=length
    end=f.tell();data_start=(end+alignment-1)//alignment*alignment
    require(data_start<=min(size,MAX_HEADER),'tensor data start')
    r.read(data_start-end)
    prev=0
    for t in sorted(tensors,key=lambda t:t['offset']):
        require(t['offset']>=prev and t['offset']+t['bytes']<=size-data_start,'overlap or truncated tensor payload')
        prev=t['offset']+t['bytes']
        t['file_offset']=data_start+t['offset']
    vocab=fields.get('tokenizer.ggml.tokens',{})
    if vocab:
        require(vocab.get('element_type')=='STRING' and vocab.get('count',0)>0,'invalid vocabulary field')
    count=vocab.get('count')
    policy=compatibility_policy(fields,selected)
    specials={}
    for key,v in selected.items():
        if key.startswith('tokenizer.ggml.') and key.split('.')[-1] in SPECIAL_SUFFIX:
            suffix=key.split('.')[-1]
            if key in policy.get('optional_absent',{}):
                # Historical misspelling was omitted from C14 IR. Preserve its
                # old projection while exposing raw/effective values in the policy.
                if suffix!='seperator_token_id':specials[suffix]=None
                continue
            if suffix.startswith('add_'):
                require(type(v) is bool,'invalid tokenizer flag')
            else:
                require(type(v) is int and v>=0 and (count is None or v<count),'invalid special token id')
            if suffix!='seperator_token_id':specials[suffix]=v
    for suffix,element in (('scores','FLOAT32'),('token_type','INT32'),('merges','STRING')):
        field=fields.get('tokenizer.ggml.'+suffix)
        if field:
            require(field.get('element_type')==element,'invalid tokenizer array type')
            if count is not None and suffix!='merges':
                require(field.get('count')==count,'tokenizer array count mismatch')
    shard=selected.get('split.count',1)
    if 'split.no' in selected:
        require(shard>=1 and selected['split.no']<shard,'invalid shard index')
    require(shard>=1,'invalid shard count')
    compatibility=('UNSUPPORTED_ARCHITECTURE' if not legacy_llama(arch) else
                   'UNSUPPORTED_SHARDED' if shard!=1 else
                   'INSPECTED_CANDIDATE_NOT_CONVERTIBLE')
    report=dict(status='INSPECTED',schema=SCHEMA,format='GGUF',version=3,byte_order='little',file_bytes=size,
        reference=REFERENCE,architecture=arch,architecture_metadata={k:v for k,v in selected.items() if k.startswith(arch+'.')},
        model_name=selected.get('general.name'),license_declared=selected.get('general.license'),
        license_verified=False,file_type_declared=selected.get('general.file_type'),
        quantization_version=selected.get('general.quantization_version'),
        shard_count=shard,alignment=alignment,data_offset=data_start,metadata_count=nm,metadata_fields=fields,
        tensor_count=nt,tensor_elements=total_elems,tensor_bytes=total_bytes,
        quantization=quant,tensors=tensors,compatibility=compatibility,
        conversion_status='NOT_IMPLEMENTED_C13_INSPECTION_ONLY',
        tokenizer=dict(model=selected.get('tokenizer.ggml.model'),pre=selected.get('tokenizer.ggml.pre'),
            vocabulary_count=count,special_ids=specials,merges_count=fields.get('tokenizer.ggml.merges',{}).get('count'),
            chat_template_present=any(k.startswith('tokenizer.chat_template') for k in fields),
            payload_exported=False,runtime_status='NOT_QUALIFIED'),
        resources=dict(source_payload_bytes=total_bytes,largest_tensor_bytes=max(t['bytes'] for t in tensors),
            header_bytes=data_start,fp32_payload_if_expanded_bytes=total_elems*4,
            illustrative_pass_through_disk_bytes=2*size+1024**2,
            estimate_scope='two source-sized copies plus 1 MiB illustrative allowance; not an admission estimate or actual BCE size',
            hash_buffer_bytes=HASH_CHUNK,header_policy_limit_bytes=MAX_HEADER,
            runtime_peak_ram_bytes=None,conversion_peak_ram_bytes=None,
            runtime_status='NOT_MEASURED_C13',physical_ssd_io='NOT_MEASURED'))

    if policy:report['compatibility_policy']=policy
    return report

def inspect_model(path, *, full_hash=True):
    """Inspect one immutable regular file. Report paths and raw token/template payloads omitted."""
    p=Path(path)
    try:
        initial=_path_identity(p)
        fd=_open_regular(p)
        with os.fdopen(fd,'rb') as f:
            before=_file_identity(f)
            require(initial==before,'source changed at open')
            require(24<=before[2]<=MAX_FILE,'file size outside inspection envelope')
            report=_parse(f,before[2])
            require(before==_file_identity(f), 'source changed during header inspection')
            report['sha256']=_hash_file(f) if full_hash else None
            report['hash_status']='FULL_SHA256' if full_hash else 'HEADER_ONLY'
            require(before==_file_identity(f)==_path_identity(p),'source changed during inspection')
        return report
    except OSError as e:
        raise InspectionError('cannot read stable regular file') from e

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model')
    parser.add_argument('--header-only',action='store_true',help='skip full-file digest; no custody claim')
    a=parser.parse_args(argv)
    try:
        print(json.dumps(inspect_model(a.model,full_hash=not a.header_only),indent=2,ensure_ascii=True,allow_nan=False))
        return 0
    except InspectionError as e:
        print(json.dumps(dict(status='REFUSED',reason=str(e))),file=sys.stderr)
        return 2

if __name__=='__main__':
    sys.exit(main())
