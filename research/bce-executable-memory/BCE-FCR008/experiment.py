"""FCR008: original FCR006 grammar, new durable pending-store adapters.
Run from repository FCR008 dir (or use FCR_DEPS for pinned adjacent sources).
Standard library only. No old training stream replay."""
import os, sys, pathlib, struct, json, zlib, time, random, tempfile, tracemalloc, resource, sqlite3, hashlib
from collections import Counter
ROOT=pathlib.Path(os.environ.get('FCR_DEPS',pathlib.Path(__file__).resolve().parent.parent))
sys.path.insert(0,str(ROOT/'BCE-FCR006'))
from learn6 import train
from env6 import sha, dump
from grammar import norm, load_library, expand_call, decode
import codec
U=struct.Struct('<I'); H=struct.Struct('<H')
checks=0
def ok(x):
    global checks
    if not x:raise AssertionError(checks)
    checks+=1
def keyid(key):
    b=bytes.fromhex(key);return b[0]*65536+int.from_bytes(b[1:],'little')
def keyhex(k):return (bytes([k//65536])+H.pack(k%65536)).hex()
def pack(k,n,c):
    if not (0<=k<2*65536 and 0<=n<128 and 0<=c<8):raise ValueError('record')
    return (k<<10)|(n<<3)|c
def unpack(v):return v>>10,(v>>3)&127,v&7

class Packed:
    def __init__(self,m):self.data=bytearray();self.m=m
    def locate(self,k):
        lo,hi=0,len(self.data)//4
        while lo<hi:
            mid=(lo+hi)//2;self.m['lookup_probes']+=1
            if U.unpack_from(self.data,mid*4)[0]>>10<k:lo=mid+1
            else:hi=mid
        p=lo*4
        return p,p<len(self.data) and U.unpack_from(self.data,p)[0]>>10==k
    def get(self,k):
        p,hit=self.locate(k);return unpack(U.unpack_from(self.data,p)[0])[1:] if hit else None
    def set(self,k,n,c):
        p,hit=self.locate(k);b=U.pack(pack(k,n,c))
        if not hit:self.m['shift_bytes']+=len(self.data)-p
        self.data[p:p+(4 if hit else 0)]=b
    def delete(self,k):
        p,hit=self.locate(k)
        if not hit:raise ValueError('missing')
        self.m['shift_bytes']+=len(self.data)-p-4;del self.data[p:p+4]
    def items(self):return (unpack(v) for v, in U.iter_unpack(self.data))
    def __len__(self):return len(self.data)//4
    def active(self):return sys.getsizeof(self.data)
class Dict:
    def __init__(self,m):self.data={};self.m=m
    def get(self,k):self.m['lookup_probes']+=1;return self.data.get(k)
    def set(self,k,n,c):self.data[k]=(n,c)
    def delete(self,k):del self.data[k]
    def items(self):return ((k,*v) for k,v in sorted(self.data.items()))
    def __len__(self):return len(self.data)
    def active(self):return sys.getsizeof(self.data)+sum(sys.getsizeof(k)+sys.getsizeof(v)+sum(sys.getsizeof(x) for x in v) for k,v in self.data.items()) # gross, shared ints counted repeatedly

def state_of(n,lib,pending):
    return dict(n=n,library=lib.hex(),pending={keyhex(k):[a,c] for k,a,c in pending.items()})
def learn(n,lib,pending,machine,arm):
    """FCR006 recursive/canonical semantics, pending accesses routed to store.
    Codes selected before current-task promotions; order and cap unchanged."""
    if not(0<=n<128 and len(pending)<=1024):raise ValueError('budget')
    cols=machine['cols']; env=load_library(lib,arm); index={}
    for i in range(8*len(env[0])):index.setdefault(tuple(expand_call(i,arm,env)),i)
    def rank(c):return H.pack(codec.rank(c))
    raw=bytes([machine['q']])+b''.join(map(rank,cols))
    mixed=bytes([8+machine['q']])+b''.join(bytes([index[tuple(c)]]) if tuple(c) in index else b'\xff'+rank(c) for c in cols)
    code=min(raw,mixed,key=len); additions=[]; ops=[]
    existing={lib[k:k+3] for k in range(0,len(lib),3)}
    for c in cols:
        if tuple(c) in index or len(existing)>=16:continue
        for mode in (0,1):
            key=bytes([mode])+rank(norm(c,mode));k=keyid(key.hex())
            if key in existing:break
            first=pending.get(k)
            if first is None:
                pending.set(k,n,c[0]);ops.append((1,k,n,c[0]))
            elif first[0]<n and first[1]!=c[0]:
                existing.add(key);additions.append(key);pending.delete(k);ops.append((0,k,0,0));break
    return code,b''.join(additions),ops

def stream(name):
    rng=random.Random({'regular':781,'drift':782,'noise':783}[name])
    bases=[rng.sample(range(8),8) for _ in range(20)]
    for n in range(112):
        cols=[]
        for j in range(4):
            if name=='noise' or (name=='drift' and n>=80) or j==0:
                cols.append(rng.sample(range(8),8))
            else:
                k=(j+n%3)%4 if name=='regular' or n<40 else 4+(n//4+j)%16
                a=rng.randrange(8);cols.append([x^a if k%2==0 else (x+a)%8 for x in bases[k]])
        yield dict(q=rng.randrange(8),cols=cols)

def frame(payload):return U.pack(len(payload))+payload+U.pack(zlib.crc32(payload))
def unframe(b):
    if len(b)<8:raise ValueError('short frame')
    n=U.unpack_from(b)[0]
    if n+8!=len(b) or zlib.crc32(b[4:-4])!=U.unpack_from(b,n+4)[0]:raise ValueError('CRC/size')
    return b[4:-4]
def allframes(b):
    i=0
    while i<len(b):
        if i+4>len(b):raise ValueError('partial length')
        n=U.unpack_from(b,i)[0]
        if i+8+n>len(b):raise ValueError('partial tail')
        yield unframe(b[i:i+8+n]);i+=8+n

# FCR007D arithmetic macros, now applied to sorted actual pending records.
def macro(raw,m):
    v=[n for n, in U.iter_unpack(raw)];out=bytearray();i=0
    while i<len(v):
        j=i+1;d=v[j]-v[i] if j<len(v) else 0
        while j<len(v) and j-i<255:
            m['macro_probes']+=1
            if v[j]!=v[i]+(j-i)*d:break
            j+=1
        if j-i>=3:out.extend(struct.pack('<BIi',j-i,v[i],d));i=j
        else:out.extend(b'\x01'+U.pack(v[i]));i+=1
    return bytes(out)
def unmacro(b):
    out=bytearray();i=0
    while i<len(b):
        n=b[i]
        if n==1:out.extend(b[i+1:i+5]);i+=5
        elif n>=3:
            _,v,d=struct.unpack_from('<BIi',b,i);out.extend(b''.join(U.pack(v+j*d) for j in range(n)));i+=9
        else:raise ValueError('macro')
    return bytes(out)
def encode_snapshot(mode,n,lib,pending,codes,m):
    if mode=='json':return frame(b'J'+dump(dict(state=state_of(n,lib,pending),codes=[c.hex() for c in codes])))
    raw=bytes(pending.data); choices={'R':raw}
    if mode in ('zlib','adaptive'):choices['Z']=zlib.compress(raw)
    if mode=='adaptive':choices['M']=macro(raw,m)
    selected='Z' if mode=='zlib' else min(choices,key=lambda k:len(choices[k]))
    m['selected_'+selected]+=1
    # ids, cursor, library size, program count, record count; each program framed
    payload=selected.encode()+struct.pack('<BBBH',n,len(lib),len(codes),len(pending))+lib+b''.join(bytes([len(c)])+c for c in codes)+choices[selected]
    return frame(payload)
def decode_snapshot(b,mode,m):
    payload=unframe(b);pending=Dict(m) if mode=='json' else Packed(m)
    if payload[:1]==b'J':
        x=json.loads(payload[1:]);s=x['state']
        for k,(n,c) in s['pending'].items():pending.set(keyid(k),n,c)
        return s['n'],bytes.fromhex(s['library']),pending,[bytes.fromhex(c) for c in x['codes']]
    n,ls,cs,count=struct.unpack_from('<BBBH',payload,1);pos=6
    lib=payload[pos:pos+ls];pos+=ls;codes=[]
    for _ in range(cs):
        length=payload[pos];pos+=1;codes.append(payload[pos:pos+length]);pos+=length
    raw=payload[pos:];tag=payload[:1]
    if tag==b'Z':raw=zlib.decompress(raw)
    elif tag==b'M':raw=unmacro(raw)
    elif tag!=b'R':raise ValueError('tag')
    if len(raw)!=4*count or count>1024:raise ValueError('count')
    last=-1
    for v, in U.iter_unpack(raw):
        k,a,c=unpack(v)
        if k<=last or k>=131072 or a>=n:raise ValueError('record')
        last=k
    pending.data=bytearray(raw)
    return n,lib,pending,codes

def txn(mode,n,code,add,ops):
    if mode=='json':return frame(b'J'+dump([n,code.hex(),add.hex(),ops]))
    return frame(b'B'+bytes([n,len(code),len(add),len(ops)])+code+add+b''.join(U.pack(pack(k,a,c)|(flag<<31)) for flag,k,a,c in ops))
def unt(p):
    if p[:1]==b'J':
        n,code,add,ops=json.loads(p[1:]);return n,bytes.fromhex(code),bytes.fromhex(add),ops
    if p[:1]!=b'B':raise ValueError('txn')
    n,cl,al,ol=p[1:5];pos=5+cl+al
    if len(p)!=pos+4*ol:raise ValueError('txn size')
    return n,p[5:5+cl],p[5+cl:pos],[(v>>31,*unpack(v&0x7fffffff)) for v, in U.iter_unpack(p[pos:])]
def sizes(p):
    st=[x.stat() for x in p.iterdir()];return sum(x.st_size for x in st),sum(x.st_blocks*512 for x in st)
class JournalStore:
    def __init__(self,p,mode,m,interval):
        self.p=p;self.mode=mode;self.m=m;self.interval=interval
        self.snap=p/'snapshot';self.log=p/'journal'
        self.n=0;self.lib=b'';self.codes=[];self.pending=Dict(m) if mode=='json' else Packed(m)
        if self.snap.exists():
            b=self.read(self.snap);self.n,self.lib,self.pending,self.codes=decode_snapshot(b,mode,m)
        if self.log.exists():
            for payload in allframes(self.read(self.log)):
                n,code,add,ops=unt(payload)
                if n<=self.n:continue
                if n!=self.n+1:raise ValueError('gap')
                for flag,k,a,c in ops:
                    if flag:self.pending.set(k,a,c)
                    else:self.pending.delete(k)
                self.n=n;self.lib+=add;self.codes.append(code);m['replayed_txns']+=1
        else:
            self.log.touch();self.dir_sync()
    def dir_sync(self):
        fd=os.open(self.p,os.O_RDONLY)
        try:os.fsync(fd);self.m['fsync']+=1
        finally:os.close(fd)
    def read(self,p):
        b=p.read_bytes();self.m['read_bytes']+=len(b);self.m['read_ops']+=1;return b
    def peak(self):
        a,b=sizes(self.p);self.m['peak_disk']=max(self.m['peak_disk'],a);self.m['peak_allocated']=max(self.m['peak_allocated'],b)
    def write(self,p,b,mode):
        with p.open(mode) as f:f.write(b);f.flush();os.fsync(f.fileno())
        self.m['write_bytes']+=len(b);self.m['write_ops']+=1;self.m['fsync']+=1;self.peak()
    def step(self,task,arm):
        code,add,ops=learn(self.n,self.lib,self.pending,task,arm)
        self.n+=1;self.lib+=add;self.codes.append(code)
        self.write(self.log,txn(self.mode,self.n,code,add,ops),'ab')
        return code
    def compact(self,leave_log=False):
        start=time.perf_counter_ns();b=encode_snapshot(self.mode,self.n,self.lib,self.pending,self.codes,self.m)
        self.m['encode_ns']+=time.perf_counter_ns()-start
        tmp=self.p/'new';self.write(tmp,b,'wb');os.replace(tmp,self.snap);self.dir_sync()
        if not leave_log:self.write(self.log,b'','wb')
        self.m['compactions']+=1
    def state(self):return state_of(self.n,self.lib,self.pending)
    def active(self):return self.pending.active()+sys.getsizeof(self.lib)+sys.getsizeof(self.codes)+sum(map(sys.getsizeof,self.codes))
    def close(self):pass

class SQLPending:
    def __init__(self,db,m):self.db=db;self.m=m
    def get(self,k):
        self.m['lookup_probes']+=1;return self.db.execute('select n,c from pending where k=?',(k,)).fetchone()
    def set(self,k,n,c):self.db.execute('insert or replace into pending values(?,?,?)',(k,n,c));self.m['sql_updates']+=1
    def delete(self,k):self.db.execute('delete from pending where k=?',(k,));self.m['sql_updates']+=1
    def items(self):return self.db.execute('select k,n,c from pending order by k')
    def __len__(self):return self.db.execute('select count(*) from pending').fetchone()[0]
    def active(self):return 0 # native sqlite excluded
class SQLStore:
    def __init__(self,p,mode,m,interval):
        self.p=p;self.m=m;self.interval=interval
        self.db=sqlite3.connect(p/'classic.db');self.db.execute('pragma journal_mode=delete');self.db.execute('pragma synchronous=FULL');self.db.execute('pragma cache_size=-16')
        self.db.execute('create table if not exists pending(k integer primary key,n integer,c integer)')
        self.db.execute('create table if not exists steps(n integer primary key,code blob,additions blob)')
        self.db.commit()
        self.pending=SQLPending(self.db,m)
        rows=list(self.db.execute('select n,code,additions from steps order by n'))
        self.n=len(rows);self.lib=b''.join(r[2] for r in rows);self.codes=[r[1] for r in rows]
        m['replayed_txns']+=len(rows)
    def step(self,task,arm):
        code,add,ops=learn(self.n,self.lib,self.pending,task,arm);self.n+=1;self.lib+=add;self.codes.append(code)
        self.db.execute('insert into steps values(?,?,?)',(self.n,code,add))
        self.peak();self.db.commit();self.m['commits']+=1;self.peak();return code
    def peak(self):
        a,b=sizes(self.p);self.m['peak_disk']=max(self.m['peak_disk'],a);self.m['peak_allocated']=max(self.m['peak_allocated'],b)
    def compact(self,leave_log=False):pass # already committed; no rewrite needed
    def state(self):return state_of(self.n,self.lib,self.pending)
    def active(self):return sys.getsizeof(self.lib)+sys.getsizeof(self.codes)+sum(map(sys.getsizeof,self.codes))
    def close(self):self.db.close()

def ref_results(tasks,arm):
    state=dict(n=0,library='',pending={});out=[]
    for task in tasks:
        ans=train(dict(arm=arm,machine=task,state=state,revision=sha(state)))
        state=ans['state'];out.append((ans['code'],sha(state),len(state['pending']),len(bytes.fromhex(state['library']))))
    return out

def trial(tasks,ref,arm,mode,interval,name):
    m=Counter();typ=SQLStore if mode=='sqlite' else JournalStore
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        p=pathlib.Path(tmp);tracemalloc.start();st=typ(p,mode,m,interval);tracemalloc.stop()
        peak=0;active=0;total_ns=0;resume_ns=0;last=0;corrupt_checks=0
        for i,task in enumerate(tasks):
            tracemalloc.start();start=time.perf_counter_ns();code=st.step(task,arm)
            if (i+1)%interval==0 or i+1==len(tasks):st.compact(leave_log=i+1==interval*2)
            elapsed=time.perf_counter_ns()-start;_,q=tracemalloc.get_traced_memory();tracemalloc.stop();peak=max(peak,q);total_ns+=elapsed
            active=max(active,st.active())
            # differential check outside measured workload
            ok(code.hex()==ref[i][0]);ok(sha(st.state())==ref[i][1])
            q,cols=decode(code,arm,load_library(st.lib,arm));ok(q==task['q']);ok([list(c) for c in cols]==task['cols'])
            # restart during open journal and after snapshot replace before truncation
            if i+1 in (interval+3,interval*2, len(tasks)-3,len(tasks)):
                if mode!='sqlite' and st.snap.exists():
                    b=bytearray(st.snap.read_bytes());b[-1]^=1
                    try:decode_snapshot(b,mode,Counter());valid=True
                    except ValueError:valid=False
                    ok(not valid);corrupt_checks+=1
                st.close();del st
                tracemalloc.start();start=time.perf_counter_ns();st=typ(p,mode,m,interval)
                resume_ns+=time.perf_counter_ns()-start;_,q=tracemalloc.get_traced_memory();tracemalloc.stop();peak=max(peak,q)
                ok(st.n==i+1);ok(sha(st.state())==ref[i][1]);ok([c.hex() for c in st.codes]==[r[0] for r in ref[:i+1]])
            last=len(st.pending)
        final,alloc=sizes(p);program=sum(map(len,st.codes));lib=len(st.lib);st.close()
        return dict(scenario=name,arm=arm,mode=mode,interval=interval,events=len(tasks),pending=last,program_bytes=program,library_bytes=lib,final_disk=final,final_allocated=alloc,active_data_estimate_peak=active,incremental_python_alloc_peak=peak,step_ns=total_ns,resume_ns=resume_ns,corrupt_checks=corrupt_checks,**m)

def run():
    rows=[]
    for name in ('regular','drift','noise'):
        tasks=list(stream(name))
        for arm in ('recursive','canonical'):
            ref=ref_results(tasks,arm)
            for interval in (16,32):
                for mode in ('json','raw','zlib','adaptive','sqlite'):
                    rows.append(trial(tasks,ref,arm,mode,interval,name))
    return dict(checks=checks,previous=38325,rows=rows,host=dict(python=sys.version.split()[0],platform=sys.platform,process_peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),limitations=[
        'Fresh authored synthetic ordered columns, not source topology lifting or blind evaluation. Original train is differential oracle, unchanged cap 16 and n<128. No FCR006 historical tasks replayed.',
        'Packed live pending array is in RAM; journal/snapshot on real Linux filesystem. Not disk-only pending or bounded whole-heap. SQLite native page cache and OS cache unmeasured; SQL operations not file I/O bytes.',
        'Active data estimate excludes index/DAG transient allocations; dict gross counts shared ints repeatedly. Incremental tracemalloc peaks start each step/reopen, exclude pre-existing live objects. Whole-process RSS shared across experiment, not per competitor.',
        'All programs and library retained. Snapshot+old journal+temp peak sampled before replace; allocated blocks separate. Directory inode/filesystem overhead not captured. SQLite journal sampled before commit, internal I/O unavailable.',
        'Restart is close/reopen, including duplicate journal after snapshot replace; CRC mutation rejection, not torn-write recovery or hardware power failure. Fail closed on partial journal. No independent or Windows evidence.',
        'Adaptive compression chooses actual shortest encoded pending representation; selector tries all and pays encoding cost. No live macro grammar change. Time single run, not statistical significance.',
        'Python adapter called in-process, unlike original isolated workers; process isolation not qualified. No rank-only equivalent learning state; historical rank deployment/resume negatives remain.'])
if __name__=='__main__':print(json.dumps(run(),separators=(',',':')))
