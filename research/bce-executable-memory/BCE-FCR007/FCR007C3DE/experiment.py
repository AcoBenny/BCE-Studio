"""FCR007C3/D/E: bounded synthetic differential benchmark, Python 3 stdlib."""
import os, struct, sqlite3, tempfile, pathlib, json, time, tracemalloc, zlib, random
from collections import Counter
U = struct.Struct('<I')
R = struct.Struct('<HH')  # first event+context, confirmation event (0 pending)
J = struct.Struct('<III') # key, new record, next cursor
checks = 0
def check(v):
    global checks
    assert v, checks
    checks += 1

def transition(v,t,c):
    a,b=R.unpack(U.pack(v))
    if not a: return U.unpack(R.pack(((t+1)<<2)|c,0))[0]
    if not b and a&3 != c: return U.unpack(R.pack(a,t+1))[0]
    return v

class Packed:
    def __init__(self,p,metrics):
        self.p=p; self.m=metrics
        self.f=open(p/'slots','r+b' if (p/'slots').exists() else 'w+b',buffering=0)
        self.j=open(p/'redo','r+b' if (p/'redo').exists() else 'w+b',buffering=0)
        if not self.f.seek(0,2): self.write(0,U.pack(0)); self.sync(self.f)
        self.j.seek(0); d=self.j.read(); self.m['read_bytes']+=len(d)
        if d:
            if len(d)!=J.size: raise ValueError('incomplete journal')
            self.apply(*J.unpack(d)); self.clear(); self.m['recoveries']+=1
    def sync(self,f):
        f.flush(); os.fsync(f.fileno()); self.m['fsync']+=1
    def write(self,offset,d):
        self.f.seek(offset); self.f.write(d); self.m['write_bytes']+=len(d); self.m['writes']+=1
    def read(self,offset):
        self.f.seek(offset); d=self.f.read(4); self.m['read_bytes']+=len(d); self.m['reads']+=1
        return U.unpack(d.ljust(4,b'\0'))[0]
    def cursor(self): return self.read(0)
    def get(self,k): return self.read(4+4*k)
    def apply(self,k,v,n):
        if k!=0xffffffff: self.write(4+4*k,U.pack(v))
        self.write(0,U.pack(n)); self.sync(self.f)
    def clear(self):
        self.j.seek(0); self.j.truncate(); self.sync(self.j)
    def put(self,k,v,n,crash=False):
        self.j.seek(0); self.j.write(J.pack(k,v,n)); self.m['write_bytes']+=J.size
        self.m['writes']+=1; self.sync(self.j)
        self.m['journal_peak']=max(self.m['journal_peak'],J.size)
        self.m['peak_disk']=max(self.m['peak_disk'],sizes(self.p)[0])
        if crash: return False
        self.apply(k,v,n); self.clear(); return True
    def close(self): self.f.close(); self.j.close()
    def state(self):
        return {k:v for k in range((self.f.seek(0,2)-4)//4) if (v:=self.get(k))}

class SQL:
    def __init__(self,p,m):
        self.p=p; self.m=m
        self.db=sqlite3.connect(p/'classic.db')
        self.db.execute('pragma journal_mode=delete'); self.db.execute('pragma synchronous=FULL')
        self.db.execute('pragma cache_size=-8')
        self.db.execute('create table if not exists records(k integer primary key,v integer not null)')
        self.db.execute('create table if not exists cursor(n integer not null)')
        if self.db.execute('select count(*) from cursor').fetchone()[0]==0:self.db.execute('insert into cursor values(0)')
        self.db.commit()
    def cursor(self): return self.db.execute('select n from cursor').fetchone()[0]
    def get(self,k):
        self.m['reads']+=1
        row=self.db.execute('select v from records where k=?',(k,)).fetchone()
        return row[0] if row else 0
    def put(self,k,v,n,crash=False):
        if k!=0xffffffff:self.db.execute('insert or replace into records values(?,?)',(k,v))
        self.db.execute('update cursor set n=?',(n,)); self.m['writes']+=1
        disk,_=sizes(self.p); self.m['peak_disk']=max(self.m['peak_disk'],disk)
        self.m['journal_peak']=max(self.m['journal_peak'],(self.p/'classic.db-journal').stat().st_size if (self.p/'classic.db-journal').exists() else 0)
        if crash:self.db.rollback();return False
        self.db.commit();return True
    def close(self):self.db.close()
    def state(self):return dict(self.db.execute('select k,v from records'))

class Cache:
    # Fixed allocation, including key and value, implicit FIFO/LRU ordering.
    def __init__(self,budget,mode,m):
        self.buf=bytearray(b'\xff'*budget); self.n=0; self.cap=budget//8; self.mode=mode; self.m=m
    def find(self,k):
        for i in range(self.n):
            self.m['cache_probes']+=1
            if U.unpack_from(self.buf,i*8)[0]==k:return i
        return -1
    def get(self,k,backend):
        i=self.find(k)
        if i<0:self.m['misses']+=1;return backend.get(k)
        self.m['hits']+=1
        v=U.unpack_from(self.buf,i*8+4)[0]
        if self.mode=='lru':self.set(k,v,True)
        return v
    def set(self,k,v,touch=False):
        if not self.cap:return
        i=self.find(k)
        if i>=0:
            if self.mode=='fifo':U.pack_into(self.buf,i*8+4,v);return
        elif self.n<self.cap:i=self.n;self.n+=1
        else:i=0;self.m['evictions']+=1
        for a in range(i,self.n-1):
            struct.pack_into('<II',self.buf,a*8,*struct.unpack_from('<II',self.buf,(a+1)*8))
            self.m['cache_moves']+=1
        struct.pack_into('<II',self.buf,(self.n-1)*8,k,v)
def sizes(p):
    ss=[f.stat() for f in p.iterdir()]
    return sum(s.st_size for s in ss),sum(s.st_blocks*512 for s in ss)

def stream(name):
    rng=random.Random(67)
    if name=='dense':return [(k,c) for c in range(2) for k in range(96)]
    if name=='local':return [(t//6%32,t%3) for t in range(240)]
    if name=='sparse':return [(k*257,c) for c in range(2) for k in range(80)]
    if name=='noise':return [(t if t%5 else 0,t%3) for t in range(240)]
    return [(rng.randrange(100),rng.randrange(3)) for _ in range(240)]

def oracle(seq):
    out={}; trace=[]
    for t,(k,c) in enumerate(seq):
        a,b=out.get(k,(None,None))
        if a is None:out[k]=((t,c),None)
        elif b is None and a[1]!=c:out[k]=(a,t);trace.append((k,t))
    return {k:U.unpack(R.pack(((a[0]+1)<<2)|a[1],0 if b is None else b+1))[0] for k,(a,b) in out.items()},trace

# D: exact progressive snapshot consolidation of sorted (key, record) pairs.
# A macro encodes an arithmetic run of >=4 pairs, with signed deltas.
PAIR=struct.Struct('<II'); MAC=struct.Struct('<BIIii')
def macro_encode(items):
    out=bytearray(); i=0; probes=0
    while i<len(items):
        k,v=items[i]; j=i+1
        if j<len(items):
            dk=items[j][0]-k; dv=items[j][1]-v
            if -(1<<31)<=dv<1<<31:
                while j<len(items) and j-i<255:
                    probes+=1
                    if items[j]!=(k+(j-i)*dk,v+(j-i)*dv):break
                    j+=1
        if j-i>=4:out.extend(MAC.pack(j-i,k,v,dk,dv));i=j
        else:out.extend(b'\x01'+PAIR.pack(k,v));i+=1
    return bytes(out),probes
def macro_decode(data):
    i=0; out=[]
    while i<len(data):
        n=data[i]
        if n==1:out.append(PAIR.unpack_from(data,i+1));i+=9
        else:
            n,k,v,dk,dv=MAC.unpack_from(data,i)
            if n<4:raise ValueError('invalid macro')
            out.extend((k+j*dk,v+j*dv) for j in range(n));i+=MAC.size
    return out
def consolidate(state,cursor):
    items=sorted(state.items()); raw=b''.join(PAIR.pack(*a) for a in items)
    start=time.perf_counter_ns(); macro,probes=macro_encode(items); macro_ns=time.perf_counter_ns()-start
    start=time.perf_counter_ns(); zipped=zlib.compress(raw); zip_ns=time.perf_counter_ns()-start
    check(macro_decode(macro)==items);check(zlib.decompress(zipped)==raw)
    # 1 codec byte + cursor and count (8); 4 CRC; encode no external dictionary.
    payloads={'raw':raw,'macro':macro,'zlib':zipped}
    chosen=min(payloads,key=lambda k:len(payloads[k]))
    data=bytes([list(payloads).index(chosen)])+PAIR.pack(cursor,len(items))+payloads[chosen]
    framed=data+U.pack(zlib.crc32(data))
    check(zlib.crc32(framed[:-4])==U.unpack(framed[-4:])[0])
    c,n=PAIR.unpack_from(framed,1); q=framed[9:-4]
    pairs=macro_decode(q) if chosen=='macro' else list(PAIR.iter_unpack(zlib.decompress(q) if chosen=='zlib' else q))
    check(c==cursor and n==len(pairs) and dict(pairs)==state)
    return {'cursor':cursor,'raw_bytes':len(raw)+13,'macro_bytes':len(macro)+13,'zlib_bytes':len(zipped)+13,'selected':chosen,'selected_bytes':len(framed),'macro_probes':probes,'macro_ns':macro_ns,'zlib_ns':zip_ns}

def trial(seq,backend,policy,budget,name):
    m=Counter(); promotions=[]; snapshots=[]; expected,trace=oracle(seq)
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        p=pathlib.Path(tmp); typ=Packed if backend=='packed' else SQL
        tracemalloc.start(); start=time.perf_counter_ns(); db=typ(p,m); cache=Cache(budget,policy,m)
        for t,(k,c) in enumerate(seq):
            old=cache.get(k,db); new=transition(old,t,c)
            # At midpoint emulate interruption before commit/apply, not power-loss.
            if t==len(seq)//2:
                check(not db.put(k if old!=new else 0xffffffff,new,t+1,True))
                db.close(); db=typ(p,m); cache=Cache(budget,policy,m)
                check(db.cursor()==t+(backend=='packed'))
                if backend=='packed':check(db.get(k)==new)
                else:check(db.get(k)==old)
            if t!=len(seq)//2 or backend=='sql':
                check(db.put(k if old!=new else 0xffffffff,new,t+1))
            if old!=new and R.unpack(U.pack(new))[1]:promotions.append((k,t))
            cache.set(k,new); check(cache.n*8<=budget)
            disk,allocated=sizes(p);m['peak_disk']=max(m['peak_disk'],disk);m['peak_allocated']=max(m['peak_allocated'],allocated)
            if t in (len(seq)//3,2*len(seq)//3,len(seq)-1):
                db.close(); db=typ(p,m);cache=Cache(budget,policy,m)
                check(db.cursor()==t+1)
                # Full-state qualification scans deliberately outside operational metrics.
                if backend=='packed' and policy=='direct':
                    before=m.copy(); state=db.state(); m.clear();m.update(before)
                    check(state==oracle(seq[:t+1])[0])
                    snapshots.append(consolidate(state,t+1))
        elapsed=time.perf_counter_ns()-start; _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        before=m.copy(); state=db.state();m.clear();m.update(before)
        check(state==expected);check(promotions==trace);check(db.cursor()==len(seq));db.close()
        disk,allocated=sizes(p)
        return dict(scenario=name,backend=backend,policy=policy,cache_budget=budget,events=len(seq),promotions=len(trace),pending=len(expected)-len(trace),final_disk=disk,final_allocated=allocated,python_peak_traced=peak,elapsed_ns=elapsed,snapshots=snapshots,**m)

def run():
    rows=[]
    for name in ('dense','local','sparse','noise','mixed'):
        seq=stream(name)
        for backend in ('packed','sql'):
            for policy,budget in [('direct',0),('fifo',64),('lru',64),('fifo',256),('lru',256)]:
                rows.append(trial(seq,backend,policy,budget,name))
    return dict(checks=checks,historical_checks=16265,rows=rows,limitations=[
        'New authored uncapped two-context hypothesis stream, not FCR006 grammar trainer or blind data. Same 4-byte record principle, different schema.',
        'Linux real filesystem API with fsync, not physical SSD telemetry; sparse logical bytes and allocated blocks separate. SQLite I/O and native heap uninstrumented; its operation counts are SQL calls not comparable to byte counters.',
        'Equal explicit packed cache bytearrays, not equal total process memory; SQLite page cache, interpreter and OS cache not included in Python traced peak.',
        'Interruption simulation after complete journal write or SQL rollback, process handles reopened; no torn writes, power loss, checksum of redo, directory fsync, or concurrency qualification.',
        'D snapshot macro benchmark is offline at 3 progressive cuts, not an online replacement or original grammar consolidation. Full-state scan and sorting require temporary RAM; D time and allocations included only in packed direct row, so elapsed not fair for those rows.',
        'No WARM layer, because prior comparison showed extra transfers. No claims of universal savings or BCE admission.'])
if __name__=='__main__':print(json.dumps(run(),indent=2))
