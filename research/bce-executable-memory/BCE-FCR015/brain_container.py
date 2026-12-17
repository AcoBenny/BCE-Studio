"""C14 source-preserving BCE Brain container; structural custody, not executable inference."""
import argparse, contextlib, hashlib, json, math, os, shutil, stat, struct, sys
from pathlib import Path
import gguf_inspector as gg

MAGIC=b'BCEBRN14'
END=b'BCEEND14'
FOOTER=struct.Struct('<8sQ32s')
SCHEMA='BCE-BRAIN-1'
CHUNK=4*1024**2
MAX_MANIFEST=32*1024**2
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
        require(os.fstat(f.fileno()).st_size==1,'lock shape')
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

def read_manifest(f,total):
    require(total>=len(MAGIC)+FOOTER.size,'container size')
    f.seek(0);require(exact(f,8)==MAGIC,'container magic')
    f.seek(total-FOOTER.size)
    end,n,h=FOOTER.unpack(exact(f,FOOTER.size))
    require(end==END and 0<n<=MAX_MANIFEST and n<=total-8-FOOTER.size,'manifest footer')
    start=total-FOOTER.size-n;f.seek(start);b=exact(f,n)
    require(hashlib.sha256(b).digest()==h,'manifest checksum')
    m=decode(b);require(type(m) is dict and m.get('schema')==SCHEMA and m.get('status')=='STRUCTURAL_CONTAINER_ONLY','manifest schema')
    size=start-8;require(m.get('source_bytes')==size and 0<size<=gg.MAX_FILE,'payload size')
    sha=digest_range(f,8,size);require(sha==m.get('source_sha256'),'payload checksum')
    ir=ir_for(f,8,size,sha)
    require(m==manifest(ir,size,sha) and canonical(m)==b,'manifest/IR mismatch')
    return m
def manifest(ir,size,sha):
    return dict(schema=SCHEMA,status='STRUCTURAL_CONTAINER_ONLY',source_bytes=size,source_sha256=sha,
                payload_offset=8,ir=ir,neural_execution='NOT_QUALIFIED',semantic_execution='NOT_QUALIFIED')
def verify(path,*,expected=None):
    try:
        with opened(path) as f:
            ident=gg._fingerprint(os.fstat(f.fileno()));total=ident[2]
            require(total<=gg.MAX_FILE+MAX_MANIFEST+FOOTER.size+8,'container bound')
            if expected is not None:require(digest_range(f,0,total)==expected,'container checksum')
            m=read_manifest(f,total);stable(path,f,ident);return m
    except (OSError,gg.InspectionError) as e:raise BrainError('container verification failed') from e
class BrainReader:
    """Verify once, then bounded direct indexed slices on the same read-only handle."""
    def __init__(self,path,expected):
        self.path=Path(path);self.expected=expected
    def __enter__(self):
        self.ctx=opened(self.path);self.f=self.ctx.__enter__()
        try:
            self.identity=gg._fingerprint(os.fstat(self.f.fileno()));total=self.identity[2]
            require(total<=gg.MAX_FILE+MAX_MANIFEST+FOOTER.size+8,'container bound')
            require(isinstance(self.expected,str) and digest_range(self.f,0,total)==self.expected,'container checksum')
            self.manifest=read_manifest(self.f,total)
            self.index={t['name']:t for t in self.manifest['ir']['tensors']}
            stable(self.path,self.f,self.identity);return self
        except BaseException:
            self.ctx.__exit__(*sys.exc_info());raise
    def __exit__(self,*args):return self.ctx.__exit__(*args)
    def read(self,name,offset,length):
        require(type(offset) is int and type(length) is int and 0<=offset and 0<length<=CHUNK,'read range')
        t=self.index.get(name)
        require(t is not None and offset+length<=t['bytes'],'tensor slice bounds')
        stable(self.path,self.f,self.identity)
        self.f.seek(8+t['file_offset']+offset);b=exact(self.f,length)
        stable(self.path,self.f,self.identity);return b
def read_tensor(path,name,offset,length,*,expected):
    with BrainReader(path,expected) as r:return r.read(name,offset,length)

def build(source,target,*,cancel=None,expected_source=None,reserve_bytes=0,ticket=None,phase_guard=None):
    require(type(reserve_bytes) is int and 0<=reserve_bytes<=64*1024**3,'disk reserve bound')
    source,target=Path(source),Path(target)
    require(not os.path.lexists(target) and source.resolve()!=target.resolve(),'destination exists or aliases source')
    require(target.suffix.lower()=='.bcebrain','destination extension')
    work=stage_path(target)
    if ticket is not None:
        from conversion_contracts import BuildTicket,key
        require(isinstance(ticket,BuildTicket) and ticket.source_sha256==expected_source and ticket.destination_id==key(os.path.normcase(str(target.resolve()))),'RESUME_MISMATCH: ticket')
    require(not source.resolve().is_relative_to(work.resolve()),'source inside staging')
    try:
        with opened(source) as src:
            ident=gg._fingerprint(os.fstat(src.fileno()));size=ident[2]
            require(0<size<=gg.MAX_FILE,'source size')
            sha=digest_range(src,0,size);require(expected_source is None or expected_source==sha,'inspected source checksum changed');ir=ir_for(src,0,size,sha);stable(source,src,ident)
            b=canonical(manifest(ir,size,sha));require(len(b)<=MAX_MANIFEST,'manifest bound')
            if phase_guard is not None:phase_guard('before_stage')
            try:work.mkdir(mode=0o700)
            except FileExistsError:pass
            wstat=work.lstat();require(stat.S_ISDIR(wstat.st_mode) and not getattr(wstat,'st_file_attributes',0)&0x400,'staging directory')
            with lock(work):
                require(not os.path.lexists(target),'destination exists')
                data=work/'data';journal=work/'journal.json'
                identity=dict(schema=SCHEMA,source_sha256=sha,source_bytes=size)
                legacy=dict(identity)
                if ticket is not None:
                    from dataclasses import asdict
                    identity['ticket']=asdict(ticket)
                journal_room=8193 if ticket is not None else 0
                prefix=hashlib.sha256()
                j=None
                def checkpoint(done):
                    v=dict(identity,committed=done)
                    if ticket is not None:v['prefix_sha256']=prefix.hexdigest()
                    state_write(work,v)
                if os.path.lexists(journal):
                    j=state_read(journal)
                    def matches(v,extra):return type(j) is dict and set(j)==set(v)|extra and all(j[k]==x for k,x in v.items())
                    require(matches(legacy,{'committed'}) or (ticket is not None and matches(identity,{'committed','prefix_sha256'})),'checkpoint source mismatch')
                    done=j['committed'];require(type(done) is int and 0<=done<=size,'checkpoint range')
                else:
                    require(not os.path.lexists(data),'orphan stage; retain for manual recovery')
                    require(shutil.disk_usage(work).free>=size+len(b)+FOOTER.size+8+reserve_bytes+journal_room,'insufficient disk space')
                    with data.open('xb') as f:f.write(MAGIC);sync(f)
                    done=0;checkpoint(done)
                reused=done
                require(shutil.disk_usage(work).free>=size-done+len(b)+FOOTER.size+reserve_bytes+journal_room,'insufficient disk space')
                with opened(data,'r+b') as out:
                    require(os.fstat(out.fileno()).st_nlink==1,'staging hardlink refused')
                    require(exact(out,8)==MAGIC and os.fstat(out.fileno()).st_size>=8+done,'stage prefix')
                    src.seek(0);left=done
                    while left:
                        n=min(CHUNK,left);piece=exact(src,n);require(piece==exact(out,n),'checkpoint corruption');prefix.update(piece);left-=n
                    if j is not None and 'prefix_sha256' in j:require(j['prefix_sha256']==prefix.hexdigest(),'checkpoint prefix checksum')
                    if phase_guard is not None:phase_guard('prefix_verified')
                    out.truncate(8+done);out.seek(8+done);src.seek(done)
                    if ticket is not None:checkpoint(done)
                    while done<size:
                        if cancel and cancel(done):raise Paused('checkpoint retained')
                        if phase_guard is not None:phase_guard('copy')
                        if reserve_bytes or ticket is not None:require(shutil.disk_usage(work).free>=size-done+len(b)+FOOTER.size+reserve_bytes+journal_room,'disk reserve lost; checkpoint retained')
                        chunk=exact(src,min(CHUNK,size-done));out.write(chunk);done+=len(chunk);prefix.update(chunk)
                        sync(out);checkpoint(done)
                    if cancel and cancel(done):raise Paused('checkpoint retained')
                    if reserve_bytes or ticket is not None:require(shutil.disk_usage(work).free>=len(b)+FOOTER.size+reserve_bytes+journal_room,'disk reserve lost; checkpoint retained')
                    if phase_guard is not None:phase_guard('before_publish')
                    stable(source,src,ident)
                    out.write(b);out.write(FOOTER.pack(END,len(b),hashlib.sha256(b).digest()));sync(out)
                    total=out.tell();require(read_manifest(out,total)==manifest(ir,size,sha),'final validation')
                    artifact_sha=digest_range(out,0,total)
                # Atomic create-only publication on same filesystem; no replacement fallback.
                os.link(data,target);sync_dir(target.parent)
                data.unlink();sync_dir(work)
                return dict(status='CONTAINER_PASS',sha256=artifact_sha,bytes=total,reused_bytes=reused,manifest_sha256=hashlib.sha256(b).hexdigest(),
                            tensor_count=len(ir['tensors']),scope='STRUCTURAL_ONLY')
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
