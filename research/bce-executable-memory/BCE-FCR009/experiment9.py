"""FCR009 disk-resident pending; original FCR006 source lift + FCR008 adapter."""
import os,sys,pathlib,struct,random,json,zlib,time,tempfile,tracemalloc,resource,subprocess
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(pathlib.Path(os.environ.get('FCR008_DIR',ROOT.parent/'BCE-FCR008'))))
import experiment as e
import source6,lift6
U=e.U
class DiskPending:
    """Sorted 4-byte records, implicit index, bounded read/shift window.
    Derived index, authoritative durable transactions in the journal."""
    def __init__(self,p,m,adaptive):
        self.f=open(p,'w+b',buffering=0);self.m=m;self.n=0;self.adaptive=adaptive
        self.cache=bytearray();self.cap=16 if adaptive else 0;self.window=0;self.hits=0
    def read(self,p,n):
        self.f.seek(p);b=self.f.read(n);self.m['index_read_bytes']+=len(b);self.m['index_reads']+=1
        if len(b)!=n:raise ValueError('index truncated')
        return b
    def write(self,p,b):
        self.f.seek(p);self.f.write(b);self.m['index_write_bytes']+=len(b);self.m['index_writes']+=1
    def locate(self,k):
        lo,hi=0,self.n
        while lo<hi:
            mid=(lo+hi)//2;self.m['lookup_probes']+=1
            if U.unpack(self.read(mid*4,4))[0]>>10<k:lo=mid+1
            else:hi=mid
        p=lo*4;hit=lo<self.n and U.unpack(self.read(p,4))[0]>>10==k
        return p,hit
    def cache_at(self,k):
        for i in range(0,len(self.cache),4):
            self.m['cache_probes']+=1
            if U.unpack_from(self.cache,i)[0]>>10==k:return i
        return -1
    def cache_put(self,v):
        if not self.cap:return
        i=self.cache_at(v>>10)
        if i>=0:del self.cache[i:i+4]
        self.cache.extend(U.pack(v))
        if len(self.cache)>self.cap:del self.cache[:4]
        self.m['cache_payload_peak']=max(self.m['cache_payload_peak'],len(self.cache))
    def adapt(self):
        if not self.adaptive or self.window<32:return
        old=self.cap;self.cap=128 if self.hits>=8 else 32 if self.hits>=2 else 16
        self.m['selector_evals']+=1;self.m['selector_changes']+=old!=self.cap
        while len(self.cache)>self.cap:del self.cache[:4]
        self.window=self.hits=0
    def get(self,k):
        self.window+=1;i=self.cache_at(k)
        if i>=0:
            v=U.unpack_from(self.cache,i)[0];self.hits+=1;self.m['cache_hits']+=1
            self.cache_put(v);self.adapt();return e.unpack(v)[1:]
        self.m['cache_misses']+=1;p,hit=self.locate(k)
        if hit:
            v=U.unpack(self.read(p,4))[0];self.cache_put(v);self.adapt();return e.unpack(v)[1:]
        self.adapt();return None
    def set(self,k,n,c):
        p,hit=self.locate(k);v=e.pack(k,n,c)
        if not hit:
            end=self.n*4
            while end>p:
                start=max(p,end-128);b=self.read(start,end-start);self.write(start+4,b);self.m['shift_bytes']+=len(b);end=start
            self.n+=1
        self.write(p,U.pack(v))
        if self.cache_at(k)>=0:self.cache_put(v)
    def delete(self,k):
        p,hit=self.locate(k)
        if not hit:raise ValueError('missing')
        end=self.n*4;start=p+4
        while start<end:
            b=self.read(start,min(128,end-start));self.write(start-4,b);self.m['shift_bytes']+=len(b);start+=len(b)
        self.n-=1;self.f.truncate(self.n*4)
        i=self.cache_at(k)
        if i>=0:del self.cache[i:i+4]
    def chunks(self):
        for p in range(0,self.n*4,128):yield self.read(p,min(128,self.n*4-p))
    def items(self):
        for b in self.chunks():
            for v, in U.iter_unpack(b):yield e.unpack(v)
    def __len__(self):return self.n
    def active(self):return sys.getsizeof(self.cache)+sys.getsizeof(self.f)+256 # conservative transfer buffers, not full heap
    def close(self):self.f.close()

class DiskStore(e.JournalStore):
    def __init__(self,p,mode,m,interval):
        self.p=p;self.mode=mode;self.m=m;self.interval=interval
        self.snap=p/'snapshot';self.log=p/'journal'
        self.n=0;self.lib=b'';self.codes=[];self.pending=DiskPending(p/'index',m,mode=='disk-adaptive')
        if mode=='disk-fixed128':self.pending.cap=128
        if self.snap.exists():self.restore()
        if self.log.exists():
            with self.log.open('rb',buffering=0) as f:
                while True:
                    h=f.read(4);m['read_bytes']+=len(h)
                    if not h:break
                    if len(h)!=4:raise ValueError('partial length')
                    size=U.unpack(h)[0]
                    if size>512:raise ValueError('txn limit')
                    b=f.read(size+4);m['read_bytes']+=len(b);m['read_ops']+=2
                    n,code,add,ops=e.unt(e.unframe(h+b))
                    if n<=self.n:continue
                    if n!=self.n+1:raise ValueError('gap')
                    for flag,k,a,c in ops:
                        if flag:self.pending.set(k,a,c)
                        else:self.pending.delete(k)
                    self.n=n;self.lib+=add;self.codes.append(code);m['replayed_txns']+=1
        else:self.log.touch();self.dir_sync()
        self.peak()
    def restore(self):
        with self.snap.open('rb',buffering=0) as f:
            def rd(n):
                b=f.read(n);self.m['read_bytes']+=len(b);self.m['read_ops']+=1
                if len(b)!=n:raise ValueError('snapshot short')
                return b
            size=U.unpack(rd(4))[0];crc=0;seen=0
            def take(n):
                nonlocal crc,seen
                b=rd(n);crc=zlib.crc32(b,crc);seen+=n;return b
            if take(1)!=b'R':raise ValueError('tag')
            n,ls,cs,count=struct.unpack('<BBBH',take(5))
            if n>128 or ls>48 or cs!=n or count>1024:raise ValueError('bounds')
            self.n=n;self.lib=take(ls);self.codes=[]
            for _ in range(cs):
                length=take(1)[0]
                if length<5 or length>9:raise ValueError('program length')
                self.codes.append(take(length))
            last=-1
            for i in range(0,count,32):
                b=take(4*min(32,count-i))
                for v, in U.iter_unpack(b):
                    k,a,c=e.unpack(v)
                    if k<=last or k>=131072 or a>=n:raise ValueError('record')
                    last=k
                self.pending.write(i*4,b)
            if seen!=size or U.unpack(rd(4))[0]!=crc or f.read(1):raise ValueError('CRC/size')
            self.pending.n=count
    def step(self,task,arm):
        code,add,ops=e.learn(self.n,self.lib,self.pending,task,arm)
        self.n+=1;self.lib+=add;self.codes.append(code)
        self.write(self.log,e.txn('raw',self.n,code,add,ops),'ab');return code
    def compact(self,leave_log=False):
        start=time.perf_counter_ns()
        header=b'R'+struct.pack('<BBBH',self.n,len(self.lib),len(self.codes),len(self.pending))+self.lib
        size=len(header)+sum(1+len(c) for c in self.codes)+4*len(self.pending)
        tmp=self.p/'new'
        with tmp.open('wb',buffering=0) as f:
            crc=0
            def wr(b):f.write(b);self.m['write_bytes']+=len(b);self.m['write_ops']+=1
            def take(b):
                nonlocal crc
                wr(b);crc=zlib.crc32(b,crc)
            wr(U.pack(size));take(header)
            for c in self.codes:take(bytes([len(c)])+c)
            for b in self.pending.chunks():take(b)
            wr(U.pack(crc));f.flush();os.fsync(f.fileno());self.m['fsync']+=1
        self.m['encode_ns']+=time.perf_counter_ns()-start;self.peak()
        os.replace(tmp,self.snap);self.dir_sync()
        if not leave_log:self.write(self.log,b'','wb')
        self.m['compactions']+=1
    def close(self):self.pending.close()

def io():
    return {k:int(v) for k,v in (line.split(':') for line in pathlib.Path('/proc/self/io').read_text().splitlines())}

def trial(x):
    tasks,ref,mode=x['tasks'],x['ref'],x['mode'];m=Counter();interval=16
    typ=DiskStore if mode.startswith('disk') else e.SQLStore if mode=='sqlite' else e.JournalStore
    rss0=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;io0=io();start=time.perf_counter_ns()
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        p=pathlib.Path(tmp);s=typ(p,mode,m,interval)
        peak=active=work=resume=0
        for i,task in enumerate(tasks):
            tracemalloc.start();t=time.perf_counter_ns();code=s.step(task,'recursive')
            if (i+1)%interval==0 or i+1==len(tasks):s.compact(leave_log=i+1==32)
            work+=time.perf_counter_ns()-t;_,q=tracemalloc.get_traced_memory();tracemalloc.stop();peak=max(peak,q);active=max(active,s.active())
            # Full state scan is qualification, not operational lookup/I/O; separate counters.
            before=m.copy();actual=e.sha(s.state());q,cols=e.decode(code,'recursive',e.load_library(s.lib,'recursive'))
            valreads=m['index_read_bytes']-before['index_read_bytes'];m.clear();m.update(before);m['qualification_index_read_bytes']+=valreads
            e.ok(code.hex()==ref[i][0]);e.ok(actual==ref[i][1]);e.ok(q==task['q']);e.ok([list(c) for c in cols]==task['cols'])
            if mode.startswith('disk'):e.ok(len(s.pending.cache)<=s.pending.cap<=128)
            if i+1 in (19,32,len(tasks)-3,len(tasks)):
                s.close();del s
                t=time.perf_counter_ns();tracemalloc.start();s=typ(p,mode,m,interval)
                _,q=tracemalloc.get_traced_memory();tracemalloc.stop();peak=max(peak,q);resume+=time.perf_counter_ns()-t
                before=m.copy();a=e.sha(s.state());valreads=m['index_read_bytes']-before['index_read_bytes'];m.clear();m.update(before);m['qualification_index_read_bytes']+=valreads
                e.ok(s.n==i+1);e.ok(a==ref[i][1]);e.ok([c.hex() for c in s.codes]==[r[0] for r in ref[:i+1]])
        final,alloc=e.sizes(p);pending=len(s.pending);index_bytes=(p/'index').stat().st_size if (p/'index').exists() else 0
        s.close()
    io1=io()
    return dict(mode=mode,scenario=x['scenario'],checks=e.checks,events=len(tasks),pending=pending,final_disk=final,final_allocated=alloc,index_bytes=index_bytes,active_data_estimate_peak=active,incremental_python_alloc_peak=peak,step_ns=work,resume_ns=resume,wall_ns=time.perf_counter_ns()-start,rss_start_KiB=rss0,rss_peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,io_delta={k:io1[k]-io0[k] for k in io0},**m)

def run():
    rows=[];lift_rows=[]
    for scenario,seed,indices in [('mixed','f909'*16,range(112)),('noise','a909'*16,range(96,128))]:
        drawn=source6.draw(seed);tasks=[];start=time.perf_counter_ns()
        for i in indices:
            x=drawn[i];src=x['source'];digest=e.sha(src)
            result=lift6.extract(dict(source=src,digest=digest));o=x['oracle']
            e.ok(result['source']==digest);e.ok(result['q']==o['initial']);e.ok(result['cols']==list(map(list,zip(*o['transition']))))
            tasks.append(dict(q=result['q'],cols=result['cols']))
        lift_rows.append(dict(scenario=scenario,seed=seed,source_count=len(tasks),lift_ns=time.perf_counter_ns()-start,source_schemas=dict(Counter(drawn[i]['source']['schema'] for i in indices)),task_sha=e.sha(tasks)))
        ref=e.ref_results(tasks,'recursive')
        for mode in ('disk-direct','disk-adaptive','raw','sqlite','json'):
            r=subprocess.run([sys.executable,__file__,'--child'],input=json.dumps(dict(tasks=tasks,ref=ref,mode=mode,scenario=scenario)),text=True,capture_output=True,check=True)
            rows.append(json.loads(r.stdout))
    return dict(checks=e.checks+sum(r['checks'] for r in rows),lift_checks=e.checks,lift_rows=lift_rows,rows=rows,limitations=[
        'Fresh authored FCR006 source generator and actual lift6.extract, oracle initial and full columns matched. No blind or isolated source extractor; no real LLM source.',
        'Disk pending sorted file, not RAM copy; implicit index, binary search, 128 B shifting/copy chunks, adaptive positive LRU cache cap 16/32/128 B selected from trailing hit window. Not equal total RAM budget; metadata/interpreter/OS included only partially.',
        'Authoritative snapshot+journal, index disposable and rebuilt at reopen, duplicate index storage charged. Journal and snapshot CRC, no true power loss/torn write qualification. Streamed snapshot, RAM program archive still retained.',
        'Whole RSS includes input + reference + verification full-state materialization; incremental tracemalloc is per step excluding existing objects. OS page cache unmeasured, /proc task IO includes verification; no physical SSD telemetry. SQLite API bytes unavailable, task IO available.',
        'No independent reviewer, no CI, no admission. CRC/APM/ELRAM principles are bounded retrieval, prior-only cache and persistent memory, not reuse of their full algorithms.'])
if __name__=='__main__':print(json.dumps(trial(json.load(sys.stdin)) if '--child' in sys.argv else run(),separators=(',',':')))
