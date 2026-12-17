"""C14 source-preserving BCE Brain container; structural custody, not executable inference."""
import argparse, contextlib, hashlib, json, math, os, shutil, stat, struct, sys, tempfile, threading
from pathlib import Path
import gguf_inspector as gg

MAGIC=b'BCEBRN14'
END=b'BCEEND14'
FOOTER=struct.Struct('<8sQ32s')
SCHEMA='BCE-BRAIN-1'
CHUNK=4*1024**2
MAX_MANIFEST=32*1024**2
AUTH_PAGE=64*1024
MAX_CONTAINER=gg.MAX_FILE+MAX_MANIFEST+FOOTER.size+8
AUTH_MAX_BYTES=((MAX_CONTAINER+AUTH_PAGE-1)//AUTH_PAGE)*32+4*AUTH_PAGE
VOLUME_PROBE_ROOM=4096
C9_SHA='7c3919835e442510166d267fe7cbe847e0c51cd26d9ba07b89a57b952b49b8aa'
C9_BYTES=267832558
class BrainError(ValueError):pass
class Paused(BrainError):pass
def require(ok,msg):
    if not ok:raise BrainError(msg)
def canonical(v):
    return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,'duplicate JSON key');out[k]=v
    return out
def decode(b):
    try:return json.loads(b,object_pairs_hook=unique)
    except (ValueError,UnicodeError,RecursionError) as e:raise BrainError('invalid JSON') from e
def sync(f):
    f.flush();os.fsync(f.fileno())
def sync_dir(p):
    if os.name!='nt':
        fd=os.open(p,os.O_RDONLY|getattr(os,'O_DIRECTORY',0))
        try:os.fsync(fd)
        finally:os.close(fd)
def stage_path(target):return Path(str(target)+'.c14-work')
def regular(p):
    return gg._regular(p.lstat())
@contextlib.contextmanager
def opened(p,mode='rb'):
    p=Path(p)
    before=p.lstat()
    require(gg._regular(before),'regular non-link file required')
    flags=(os.O_RDONLY if mode=='rb' else os.O_RDWR)|getattr(os,'O_BINARY',0)|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0)
    fd=os.open(p,flags)
    with os.fdopen(fd,mode) as f:
        require(gg._regular(os.fstat(f.fileno())) and gg._fingerprint(before)==gg._fingerprint(os.fstat(f.fileno())),'file changed at open')
        yield f
def stable(p,f,identity):
    require(gg._fingerprint(os.fstat(f.fileno()))==identity==gg._fingerprint(Path(p).lstat()),'source changed')
def exact(f,n):
    b=f.read(n);require(len(b)==n,'truncated data');return b
def digest_range(f,start,n):
    f.seek(start);h=hashlib.sha256()
    while n:
        b=exact(f,min(n,CHUNK));h.update(b);n-=len(b)
    return h.hexdigest()
class Segment:
    """Relative view of one bounded source segment; C13 parser sees original coordinates."""
    def __init__(self,f,start,n):self.f=f;self.start=start;self.n=n;f.seek(start)
    def tell(self):return self.f.tell()-self.start
    def read(self,n):return self.f.read(min(n,self.n-self.tell()))
    def seek(self,offset,whence=0):
        pos=offset if whence==0 else self.tell()+offset if whence==1 else self.n+offset
        require(0<=pos<=self.n,'segment bounds');self.f.seek(self.start+pos);return pos

def safe_ir(f,n,sha):
    require(n>=8,'SafeTensors header')
    hlen=struct.unpack('<Q',exact(f,8))[0]
    require(0<hlen<=1024**2 and 8+hlen<=n,'SafeTensors header bound')
    h=decode(exact(f,hlen))
    require(type(h) is dict and 1<=len(h)<=gg.MAX_TENSORS+1,'SafeTensors inventory')
    meta=h.pop('__metadata__',{})
    require(type(meta) is dict and all(type(k) is str and type(v) is str for k,v in meta.items()),'SafeTensors metadata')
    rows=[];base=8+hlen
    for name,v in sorted(h.items()):
        require(type(name) is str and 0<len(name)<=256 and all(ord(c)>=32 for c in name),'tensor name')
        require(type(v) is dict and set(v)=={'dtype','shape','data_offsets'} and v['dtype']=='F32','C14 F32 only')
        shape=v['shape'];offset=v['data_offsets']
        require(type(shape) is list and 0<len(shape)<=4 and all(type(x) is int and 0<x<=gg.MAX_ELEMENTS for x in shape),'shape')
        require(type(offset) is list and len(offset)==2 and all(type(x) is int for x in offset),'offset')
        a,b=offset;count=math.prod(shape)
        require(0<=a<b<=n-base and b-a==count*4,'tensor range')
        rows.append(dict(name=name,dimensions=shape,type='F32',type_id=0,elements=count,bytes=b-a,file_offset=base+a))
    require(rows,'empty SafeTensors')
    cursor=base
    for t in sorted(rows,key=lambda x:x['file_offset']):
        require(t['file_offset']==cursor,'gap or overlap');cursor+=t['bytes']
    require(cursor==n,'trailing data')
    return dict(format='SafeTensors',architecture='distilbert' if sha==C9_SHA and n==C9_BYTES else 'UNSPECIFIED',
        architecture_metadata={},tokenizer={'payload_included':False},license_declared=None,
        source_scope='C9_PINNED_WEIGHTS_ONLY' if sha==C9_SHA and n==C9_BYTES else 'F32_STRUCTURAL_ONLY',
        dimension_order='SafeTensors row-major',tensors=rows)

def ir_for(f,start,n,sha):
    view=Segment(f,start,n)
    prefix=view.read(4);view.seek(0)
    if prefix==b'GGUF':
        try:r=gg._parse(view,n)
        except gg.InspectionError as e:raise BrainError(str(e)) from e
        require(r['architecture']=='llama' and r['shard_count']==1,'C14 single-shard llama only')
        return dict(format='GGUF',architecture=r['architecture'],architecture_metadata=r['architecture_metadata'],
            tokenizer=r['tokenizer'],license_declared=r['license_declared'],source_scope='STRUCTURAL_PASS_THROUGH',
            dimension_order='GGUF fastest dimension first',tensors=[{k:t[k] for k in ('name','dimensions','type','type_id','elements','bytes','file_offset')} for t in r['tensors']])
    return safe_ir(view,n,sha)
def state_write(work,v):
    # Exclusive fresh temporary name; never follow an existing staging link.
    import tempfile
    fd,p=tempfile.mkstemp(prefix='journal-',dir=work)
    with os.fdopen(fd,'wb') as f:f.write(canonical(v));sync(f)
    os.replace(p,work/'journal.json');sync_dir(work)
def state_read(p):
    with opened(p) as f:
        require(os.fstat(f.fileno()).st_size<=4096,'journal bound')
        return decode(f.read())
@contextlib.contextmanager
def lock(work):
    p=work/'lock'
    try:
        with p.open('xb') as f:f.write(b'0');sync(f)
    except FileExistsError:pass
    with opened(p,'r+b') as f:
        require(os.fstat(f.fileno()).st_size==1 and os.fstat(f.fileno()).st_nlink==1,'lock shape')
        try:
            if os.name=='nt':
                import msvcrt;msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl;fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as e:raise BrainError('staging busy') from e
        try:yield
        finally:
            if os.name=='nt':
                f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(f.fileno(),fcntl.LOCK_UN)

class ReadLedger:
    """Application-requested byte counts, never physical disk I/O or timing."""
    def __init__(self):
        self.values={k:0 for k in ('full_scans','source_hash_bytes','integrity_read_bytes','whole_hash_bytes','payload_hash_bytes','manifest_read_bytes','metadata_read_bytes','metadata_requested_bytes','tensor_read_bytes','tensor_requested_bytes','authenticated_pages','auth_index_bytes','copy_read_bytes','resume_read_bytes','copy_write_bytes','volume_probe_bytes')}
    def add(self,k,n):self.values[k]+=n
    def snapshot(self):return dict(self.values)

class RangeView:
    """Own logical cursor; all backing seeks/read pairs protected by one lock."""
    def __init__(self,access,start,n,kind):
        self.access=access;self.start=start;self.n=n;self.pos=0;self.kind=kind
    def tell(self):return self.pos
    def seek(self,offset,whence=0):
        pos=offset if whence==0 else self.pos+offset if whence==1 else self.n+offset
        require(0<=pos<=self.n,'segment bounds');self.pos=pos;return pos
    def read(self,n):
        require(type(n) is int and n>=0,'range length')
        n=min(n,self.n-self.pos)
        b=self.access.read_at(self.start+self.pos,n,self.kind);self.pos+=n;return b

class VerifiedAccess:
    """Optional SHA-256 page index bound to the exact full verification scan.
    A page is checked before use; no raw handle exposed to session consumers.
    Two cached *verified* pages are a logical snapshot, not OS immutability.
    """
    def __init__(self,f,total,ledger,check,proof=None):
        self.f=f;self.total=total;self.ledger=ledger;self.check=check;self.proof=proof
        self.lock=threading.RLock();self.failed=False;self.pages={}
    def invalidate(self):
        with self.lock:
            self.failed=True;self.proof=None;self.pages.clear()
    def read_at(self,offset,n,kind):
        require(type(offset) is int and type(n) is int and 0<=offset<=self.total and 0<=n<=self.total-offset,'verified range bounds')
        require(kind in ('manifest','metadata','tensor'),'verified read category')
        with self.lock:
            try:
                require(not self.failed,'verified view invalidated');self.check()
                if kind!='manifest':self.ledger.add(kind+'_requested_bytes',n)
                if self.proof is None:
                    self.f.seek(offset);out=exact(self.f,n);self.ledger.add(kind+'_read_bytes',n)
                else:
                    out=bytearray()
                    while n:
                        page_no=offset//AUTH_PAGE;start=page_no*AUTH_PAGE;length=min(AUTH_PAGE,self.total-start)
                        if page_no not in self.pages:
                            self.f.seek(start);b=exact(self.f,length);self.ledger.add(kind+'_read_bytes',length)
                            require(hashlib.sha256(b).digest()==self.proof[page_no*32:page_no*32+32],'INTEGRITY_FAILED: authenticated page changed')
                            self.ledger.add('authenticated_pages',1)
                            if len(self.pages)>=2:self.pages.pop(next(iter(self.pages)))
                            self.pages[page_no]=b
                        at=offset-start;take=min(n,length-at);page=self.pages.pop(page_no);self.pages[page_no]=page;out.extend(page[at:at+take]);offset+=take;n-=take
                    out=bytes(out)
                self.check();return out
            except BaseException:
                self.invalidate();raise
    def segment(self,start,n,kind='metadata'):return RangeView(self,start,n,kind)

def scan_manifest(f,total,*,expected=None,authenticated=False,ledger=None,check=lambda:None):
    """One sequential scan proves whole, payload, manifest and footer on identical bytes."""
    ledger=ledger if ledger is not None else ReadLedger()
    require(type(total) is int and 8+FOOTER.size<total<=MAX_CONTAINER,'container bound')
    check();f.seek(total-FOOTER.size);footer=exact(f,FOOTER.size);ledger.add('manifest_read_bytes',FOOTER.size)
    end,n,h=FOOTER.unpack(footer)
    require(end==END and 0<n<=MAX_MANIFEST and n<=total-8-FOOTER.size,'manifest footer')
    start=total-FOOTER.size-n;size=start-8;require(0<size<=gg.MAX_FILE,'payload size')
    whole=hashlib.sha256();payload=hashlib.sha256();meta=hashlib.sha256();end_hash=hashlib.sha256()
    proof=bytearray(((total+AUTH_PAGE-1)//AUTH_PAGE)*32) if authenticated else None
    if proof is not None:ledger.add('auth_index_bytes',len(proof))
    ledger.add('full_scans',1);f.seek(0)
    # Large aligned reads, compact page digest table. No model-sized buffers.
    page_block=64*AUTH_PAGE
    offset=0;seed={}
    while offset<total:
        b=exact(f,min(page_block,total-offset));ledger.add('integrity_read_bytes',len(b))
        if offset==0:require(b[:8]==MAGIC,'container magic')
        whole.update(b)
        for lo,hi,digest,counter in ((8,start,payload,'payload_hash_bytes'),(start,total-FOOTER.size,meta,None),(total-FOOTER.size,total,end_hash,None)):
            x=max(lo,offset);y=min(hi,offset+len(b))
            if x<y:
                digest.update(memoryview(b)[x-offset:y-offset])
                if counter:ledger.add(counter,y-x)
        if proof is not None:
            for j in range(0,len(b),AUTH_PAGE):
                page_no=(offset+j)//AUTH_PAGE;k=page_no*32;proof[k:k+32]=hashlib.sha256(memoryview(b)[j:j+AUTH_PAGE]).digest()
                if page_no==0 or offset+j+AUTH_PAGE>=total:seed[page_no]=b[j:j+AUTH_PAGE]
        offset+=len(b)
    ledger.add('whole_hash_bytes',total)
    actual=whole.hexdigest()
    require(expected is None or actual==expected,'container checksum')
    require(end_hash.digest()==hashlib.sha256(footer).digest() and meta.digest()==h,'manifest/footer checksum')
    check()
    access=VerifiedAccess(f,total,ledger,check,proof);access.pages.update(seed)
    b=access.read_at(start,n,'manifest')
    require(hashlib.sha256(b).digest()==h,'manifest checksum')
    m=decode(b);require(type(m) is dict and m.get('schema')==SCHEMA and m.get('status')=='STRUCTURAL_CONTAINER_ONLY','manifest schema')
    sha=payload.hexdigest();require(m.get('source_bytes')==size and sha==m.get('source_sha256'),'payload checksum')
    # Structural parser reads the same verified view; its cursor is independent.
    ir=ir_for(access.segment(0,total),8,size,sha)
    require(m==manifest(ir,size,sha) and canonical(m)==b,'manifest/IR mismatch')
    check();return m,actual,access
def read_manifest(f,total):
    return scan_manifest(f,total)[0]
def manifest(ir,size,sha):
    return dict(schema=SCHEMA,status='STRUCTURAL_CONTAINER_ONLY',source_bytes=size,source_sha256=sha,
                payload_offset=8,ir=ir,neural_execution='NOT_QUALIFIED',semantic_execution='NOT_QUALIFIED')
def verify(path,*,expected=None):
    try:
        with opened(path) as f:
            ident=gg._fingerprint(os.fstat(f.fileno()));total=ident[2]
            m,_,_=scan_manifest(f,total,expected=expected,check=lambda:stable(path,f,ident));return m
    except (OSError,gg.InspectionError) as e:raise BrainError('container verification failed') from e

class VerifiedReader:
    """View over an already-open verified file; used by both reader and writer validation."""
    def _bind(self,path,f,*,expected,authenticated,ledger):
        self.path=Path(path);self.f=f;self.identity=gg._fingerprint(os.fstat(f.fileno()))
        self.ledger=ledger;self.closed=False;self.invalid=False
        if hasattr(self,'access'):del self.access
        self.manifest,self.sha256,self.access=scan_manifest(f,self.identity[2],expected=expected,authenticated=authenticated,ledger=ledger,check=self.check)
        self.index={t['name']:t for t in self.manifest['ir']['tensors']}
    def check(self):
        require(not self.closed and not self.invalid and not (hasattr(self,'access') and self.access.failed),'reader closed or invalidated')
        try:stable(self.path,self.f,self.identity)
        except (ValueError,OSError) as e:self.invalid=True;raise BrainError('SOURCE_CHANGED: verified reader') from e
    def segment(self):
        self.check();return self.access.segment(8,self.manifest['source_bytes'])
    def read(self,name,offset,length):
        require(type(offset) is int and type(length) is int and 0<=offset and 0<length<=CHUNK,'read range')
        t=self.index.get(name)
        require(t is not None and offset+length<=t['bytes'],'tensor slice bounds')
        try:return self.access.read_at(8+t['file_offset']+offset,length,'tensor')
        except (ValueError,OSError):self.invalid=True;raise
    def stats(self):return self.ledger.snapshot()
    def invalidate(self):
        self.invalid=True
        if hasattr(self,'access'):self.access.invalidate()
class BrainReader(VerifiedReader):
    """Legacy one-open reader; optional authenticated session for scoped reuse."""
    def __init__(self,path,expected,*,authenticated=False,ledger=None):
        self.path=Path(path);self.expected=expected;self.authenticated=authenticated
        self.ledger=ledger if ledger is not None else ReadLedger();self.closed=True
    def __enter__(self):
        require(self.closed,'reader already open')
        require(type(self.expected) is str and len(self.expected)==64 and all(c in '0123456789abcdef' for c in self.expected),'container checksum reference required')
        self.ctx=opened(self.path);f=self.ctx.__enter__()
        try:self._bind(self.path,f,expected=self.expected,authenticated=self.authenticated,ledger=self.ledger);return self
        except BaseException:
            self.closed=True;self.ctx.__exit__(*sys.exc_info());raise
    def __exit__(self,*args):
        if not self.closed:
            self.closed=True
            if hasattr(self,'access'):self.access.invalidate()
            return self.ctx.__exit__(*args)
def read_tensor(path,name,offset,length,*,expected):
    with BrainReader(path,expected) as r:return r.read(name,offset,length)

def dir_identity(path):
    s=Path(path).lstat()
    require(stat.S_ISDIR(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400,'regular directory required')
    return (s.st_dev,s.st_ino)
def pinned_dir(path,identity):
    require(dir_identity(path)==identity,'destination directory changed')
def same_file(path,f):
    a=Path(path).lstat();b=os.fstat(f.fileno())
    require(gg._regular(a) and gg._fingerprint(a)==gg._fingerprint(b),'publication file identity changed')
def publish_link(source,target):
    # Explicit create-only primitive; never replace or fall back to copying bytes.
    os.link(source,target,follow_symlinks=False)
def probe_publication(parent,ledger):
    """Test actual target volume in a unique disposable directory before model transfer."""
    parent=Path(parent);identity=dir_identity(parent)
    with tempfile.TemporaryDirectory(prefix='.bce-publish-probe-',dir=parent) as tmp:
        tmp=Path(tmp);require(dir_identity(tmp)[0]==identity[0],'probe volume mismatch')
        a=tmp/'source';b=tmp/'new';protected=tmp/'occupied'
        with a.open('xb') as f:f.write(b'BCE');sync(f)
        with protected.open('xb') as f:f.write(b'KEEP');sync(f)
        ledger.add('volume_probe_bytes',7)
        publish_link(a,b)
        with opened(a) as f:same_file(b,f);require(exact(f,3)==b'BCE','publication probe data')
        try:publish_link(a,protected)
        except FileExistsError:pass
        else:raise BrainError('publication primitive replaced destination')
        require(protected.read_bytes()==b'KEEP','publication probe overwritten')
        sync_dir(tmp)
    pinned_dir(parent,identity)
@contextlib.contextmanager
def recovery_reader(path,*,ledger=None):
    """Unpinned container digest only for reconciliation against an independently pinned source."""
    with opened(path) as f:
        r=VerifiedReader();r._bind(path,f,expected=None,authenticated=True,ledger=ledger if ledger is not None else ReadLedger())
        try:yield r
        finally:r.closed=True;r.access.invalidate()

def build(source,target,*,cancel=None,expected_source=None,reserve_bytes=0,ticket=None,phase_guard=None,final_validator=None,observer=None,ledger=None):
    require(type(reserve_bytes) is int and 0<=reserve_bytes<=64*1024**3,'disk reserve bound')
    source,target=Path(os.path.abspath(source)),Path(os.path.abspath(target))
    require(not os.path.lexists(target) and source.resolve()!=target.resolve(),'destination exists or aliases source')
    require(target.suffix.lower()=='.bcebrain','destination extension')
    require(os.path.normcase(str(target.parent.resolve()))==os.path.normcase(str(target.parent)),'linked destination ancestor refused')
    parent_id=dir_identity(target.parent);work=stage_path(target);ledger=ledger if ledger is not None else ReadLedger()
    require((ticket is None)==(final_validator is None),'executable ticket requires final plan verifier')
    if ticket is not None:
        from conversion_contracts import BuildTicket,key
        require(isinstance(ticket,BuildTicket) and ticket.source_sha256==expected_source and ticket.destination_id==key(os.path.normcase(str(target.resolve()))),'RESUME_MISMATCH: ticket')
    require(not source.resolve().is_relative_to(work.resolve()),'source inside staging')
    def event(phase,done):
        if observer is not None:observer(phase,done)
    try:
        with opened(source) as src:
            ident=gg._fingerprint(os.fstat(src.fileno()));size=ident[2]
            require(0<size<=gg.MAX_FILE,'source size')
            sha=digest_range(src,0,size);ledger.add('source_hash_bytes',size)
            require(expected_source is None or expected_source==sha,'inspected source checksum changed');source_access=VerifiedAccess(src,size,ledger,lambda:stable(source,src,ident));ir=ir_for(source_access.segment(0,size),0,size,sha);stable(source,src,ident)
            b=canonical(manifest(ir,size,sha));require(len(b)<=MAX_MANIFEST,'manifest bound')
            if phase_guard is not None:phase_guard('before_stage')
            pinned_dir(target.parent,parent_id)
            require(shutil.disk_usage(target.parent).free>=reserve_bytes+VOLUME_PROBE_ROOM,'insufficient disk space for publication probe')
            probe_publication(target.parent,ledger)
            try:work.mkdir(mode=0o700)
            except FileExistsError:pass
            wstat=work.lstat();work_id=dir_identity(work)
            require(work_id[0]==parent_id[0],'staging volume mismatch')
            if os.name!='nt':require(wstat.st_uid==os.getuid() and not wstat.st_mode&0o022,'unsafe staging permissions')
            with lock(work):
                def dirs():
                    pinned_dir(target.parent,parent_id);pinned_dir(work,work_id)
                dirs();require(not os.path.lexists(target),'destination exists')
                data=work/'data';journal=work/'journal.json'
                identity=dict(schema=SCHEMA,source_sha256=sha,source_bytes=size)
                legacy=dict(identity)
                if ticket is not None:
                    from dataclasses import asdict
                    identity['ticket']=asdict(ticket)
                journal_room=8193 if ticket is not None else 0
                prefix=hashlib.sha256();j=None
                def checkpoint(done):
                    dirs();v=dict(identity,committed=done)
                    if ticket is not None:v['prefix_sha256']=prefix.hexdigest()
                    state_write(work,v);event('journal_committed',done)
                if os.path.lexists(journal):
                    j=state_read(journal)
                    def matches(v,extra):return type(j) is dict and set(j)==set(v)|extra and all(j[k]==x for k,x in v.items())
                    require(matches(legacy,{'committed'}) or (ticket is not None and matches(identity,{'committed','prefix_sha256'})),'checkpoint source mismatch')
                    done=j['committed'];require(type(done) is int and 0<=done<=size,'checkpoint range')
                else:
                    require(not os.path.lexists(data),'orphan stage; retain for manual recovery')
                    require(shutil.disk_usage(work).free>=size+len(b)+FOOTER.size+8+reserve_bytes+journal_room,'insufficient disk space')
                    with data.open('xb') as f:f.write(MAGIC);sync(f)
                    event('initial_data_synced',0)
                    done=0;checkpoint(done)
                reused=done
                require(shutil.disk_usage(work).free>=size-done+len(b)+FOOTER.size+reserve_bytes+journal_room,'insufficient disk space')
                with opened(data,'r+b') as out:
                    require(os.fstat(out.fileno()).st_nlink==1,'staging hardlink refused')
                    require(exact(out,8)==MAGIC and os.fstat(out.fileno()).st_size>=8+done,'stage prefix')
                    src.seek(0);left=done
                    while left:
                        n=min(CHUNK,left);piece=exact(src,n);require(piece==exact(out,n),'checkpoint corruption');ledger.add('resume_read_bytes',2*n);prefix.update(piece);left-=n
                    if j is not None and 'prefix_sha256' in j:require(j['prefix_sha256']==prefix.hexdigest(),'checkpoint prefix checksum')
                    if phase_guard is not None:phase_guard('prefix_verified')
                    dirs();same_file(data,out);out.truncate(8+done);out.seek(8+done);src.seek(done)
                    if ticket is not None:checkpoint(done)
                    while done<size:
                        if cancel and cancel(done):raise Paused('checkpoint retained')
                        if phase_guard is not None:phase_guard('copy')
                        dirs()
                        if reserve_bytes or ticket is not None:require(shutil.disk_usage(work).free>=size-done+len(b)+FOOTER.size+reserve_bytes+journal_room,'disk reserve lost; checkpoint retained')
                        chunk=exact(src,min(CHUNK,size-done));out.write(chunk);done+=len(chunk);prefix.update(chunk)
                        ledger.add('copy_read_bytes',len(chunk));ledger.add('copy_write_bytes',len(chunk));event('block_written',done)
                        sync(out);event('block_synced',done);checkpoint(done)
                    if cancel and cancel(done):raise Paused('checkpoint retained')
                    if reserve_bytes or ticket is not None:require(shutil.disk_usage(work).free>=len(b)+FOOTER.size+reserve_bytes+journal_room,'disk reserve lost; checkpoint retained')
                    if phase_guard is not None:phase_guard('before_publish')
                    stable(source,src,ident);dirs();same_file(data,out)
                    out.write(b);out.write(FOOTER.pack(END,len(b),hashlib.sha256(b).digest()));sync(out);event('container_synced',done)
                    total=out.tell();v=VerifiedReader()
                    v._bind(data,out,expected=None,authenticated=final_validator is not None,ledger=ledger)
                    try:
                        require(v.manifest==manifest(ir,size,sha),'final validation')
                        artifact_sha=v.sha256
                        validation=final_validator(v) if final_validator is not None else None
                        v.check()
                    finally:v.closed=True;v.access.invalidate()
                    event('container_verified',done)
                    if phase_guard is not None:phase_guard('publish_verified')
                    if reserve_bytes or ticket is not None:require(shutil.disk_usage(work).free>=reserve_bytes,'disk reserve lost; checkpoint retained')
                    # Keep verified handle live across atomic link. Check before AND after.
                    dirs();stable(source,src,ident);same_file(data,out)
                    before=gg._fingerprint(os.fstat(out.fileno()))
                    require(before==v.identity and os.fstat(out.fileno()).st_nlink==1,'staging changed before publication')
                    try:publish_link(data,target)
                    except FileExistsError as e:raise BrainError('destination exists at publication') from e
                    event('published',done)
                    dirs();same_file(data,out);same_file(target,out)
                    after=gg._fingerprint(os.fstat(out.fileno()))
                    require(after[:4]==before[:4] and os.fstat(out.fileno()).st_nlink==2,'publication identity mismatch')
                    sync_dir(target.parent);event('publication_synced',done)
                    dirs();same_file(data,out);same_file(target,out)
                    require(gg._fingerprint(os.fstat(out.fileno()))==after,'publication changed before cleanup')
                    # On interruption, preserve both links and journal; recover never recopies.
                    data.unlink();sync_dir(work);event('stage_cleanup',done)
                result=dict(status='CONTAINER_PASS',sha256=artifact_sha,bytes=total,reused_bytes=reused,manifest_sha256=hashlib.sha256(b).hexdigest(),
                            tensor_count=len(ir['tensors']),scope='STRUCTURAL_ONLY',custody=ledger.snapshot())
                if validation is not None:result['validation']=validation
                return result
    except (OSError,gg.InspectionError) as e:raise BrainError('build refused: '+type(e).__name__) from e

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='op',required=True)
    b=sub.add_parser('build');b.add_argument('source');b.add_argument('target')
    v=sub.add_parser('verify');v.add_argument('target');v.add_argument('--expected')
    a=p.parse_args(argv)
    try:
        result=build(a.source,a.target) if a.op=='build' else verify(a.target,expected=a.expected)
        print(json.dumps(result,indent=2));return 0
    except BrainError as e:print(json.dumps({'status':'REFUSED','reason':str(e)}),file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
