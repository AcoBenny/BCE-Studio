"""FCR010 immutable append-COW bucket pages, prior-only cache exploration.
Index derived from authoritative FCR009 raw snapshot and redo journal."""
import os,sys,pathlib,struct,zlib,time,array,bisect,json,tempfile,tracemalloc,resource,subprocess
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(pathlib.Path(os.environ.get('FCR009_DIR',ROOT.parent/'BCE-FCR009'))))
import experiment9 as d
e=d.e;U=e.U
BUCKET=1024;DIRLEN=128;PH=struct.Struct('<HH')
class Cache:
    def __init__(self,m,mode):
        self.m=m;self.mode=mode;self.buf=bytearray();self.cap=128 if mode=='fixed' else 0
        self.options=(0,64,256);self.phase=0;self.epoch=0;self.cost=0;self.scores={};self.cap_counts=Counter()
    def find(self,k):
        for i in range(0,len(self.buf),4):
            self.m['cache_probes']+=1
            if U.unpack_from(self.buf,i)[0]>>10==k:return i
        return -1
    def put(self,v):
        if not self.cap:return
        i=self.find(v>>10)
        if i>=0:del self.buf[i:i+4]
        self.buf.extend(U.pack(v))
        if len(self.buf)>self.cap:del self.buf[:4]
        self.m['cache_payload_peak']=max(self.m['cache_payload_peak'],len(self.buf))
    def after(self,traffic,probes):
        if self.mode!='explore':return
        t=time.perf_counter_ns()
        self.cost+=traffic+4*probes+self.cap//8 # explicit proxy, not time or physical energy
        self.epoch+=1;self.cap_counts[self.cap]+=1
        if self.epoch==16:
            old=self.cap
            if self.phase<3:
                self.scores[self.cap]=self.cost
                self.phase+=1
                self.cap=self.options[self.phase] if self.phase<3 else min(self.scores,key=self.scores.get)
            else:
                self.phase=0;self.cap=self.options[0];self.scores.clear()
            self.m['selector_evals']+=1;self.m['selector_changes']+=old!=self.cap
            self.epoch=self.cost=0
            while len(self.buf)>self.cap:del self.buf[:4]
        self.m['selector_ns']+=time.perf_counter_ns()-t
    def active(self):return sys.getsizeof(self.buf)+sys.getsizeof(self.scores)+sys.getsizeof(self.cap_counts)+sys.getsizeof(self)
class Paged:
    def __init__(self,p,m,mode):
        self.p=p;self.m=m;self.f=open(p,'w+b',buffering=0);self.dir=array.array('I',[0])*DIRLEN
        self.n=0;self.cache=Cache(m,mode);self.maxpage=0;self.mode=mode
    def __len__(self):return self.n
    def read_page(self,bucket):
        off=self.dir[bucket]
        if not off:return b''
        self.f.seek(off-1);h=self.f.read(4)
        if len(h)!=4:raise ValueError('page header')
        b,n=PH.unpack(h)
        if b!=bucket or n>BUCKET:raise ValueError('page identity')
        raw=self.f.read(n*4);crc=self.f.read(4)
        self.m['page_read_bytes']+=len(h)+len(raw)+len(crc);self.m['page_reads']+=1
        if len(raw)!=n*4 or len(crc)!=4 or U.unpack(crc)[0]!=zlib.crc32(h+raw):raise ValueError('page CRC')
        self.maxpage=max(self.maxpage,len(raw));return raw
    def append(self,f,bucket,raw):
        h=PH.pack(bucket,len(raw)//4);blob=h+raw+U.pack(zlib.crc32(h+raw))
        off=f.seek(0,2);f.write(blob)
        self.m['page_write_bytes']+=len(blob);self.m['page_writes']+=1
        self.maxpage=max(self.maxpage,len(raw));return off+1
    def locate(self,raw,k):
        lo,hi=0,len(raw)//4
        while lo<hi:
            mid=(lo+hi)//2;self.m['lookup_probes']+=1
            if U.unpack_from(raw,mid*4)[0]>>10<k:lo=mid+1
            else:hi=mid
        p=lo*4;return p,p<len(raw) and U.unpack_from(raw,p)[0]>>10==k
    def get(self,k):
        before=self.m['page_read_bytes'];probes=self.m['cache_probes']+self.m['lookup_probes']
        i=self.cache.find(k);v=None
        if i>=0:
            v=U.unpack_from(self.cache.buf,i)[0];self.cache.put(v);self.m['cache_hits']+=1
        else:
            self.m['cache_misses']+=1;raw=self.read_page(k//BUCKET);p,hit=self.locate(raw,k)
            if hit:v=U.unpack_from(raw,p)[0];self.cache.put(v)
        self.cache.after(self.m['page_read_bytes']-before,self.m['cache_probes']+self.m['lookup_probes']-probes)
        return e.unpack(v)[1:] if v is not None else None
    def set(self,k,n,c):
        b=k//BUCKET;raw=self.read_page(b);p,hit=self.locate(raw,k);v=e.pack(k,n,c)
        new=raw[:p]+U.pack(v)+raw[p+(4 if hit else 0):]
        self.dir[b]=self.append(self.f,b,new);self.n+=not hit;self.m['page_local_shift_bytes']+=len(raw)-p-(4 if hit else 0)
        if self.cache.find(k)>=0:self.cache.put(v)
    def delete(self,k):
        b=k//BUCKET;raw=self.read_page(b);p,hit=self.locate(raw,k)
        if not hit:raise ValueError('missing')
        new=raw[:p]+raw[p+4:];self.dir[b]=self.append(self.f,b,new) if new else 0
        self.n-=1;self.m['page_local_shift_bytes']+=len(raw)-p-4
        i=self.cache.find(k)
        if i>=0:del self.cache.buf[i:i+4]
    def chunks(self):
        for b in range(DIRLEN):
            raw=self.read_page(b)
            for i in range(0,len(raw),128):yield raw[i:i+128]
    def items(self):
        for raw in self.chunks():
            for v, in U.iter_unpack(raw):yield e.unpack(v)
    def write(self,p,b): # restore streaming, append only new pages via normal set
        for v, in U.iter_unpack(b):self.set(*e.unpack(v))
    def active(self):
        return sys.getsizeof(self.dir)+self.cache.active()+sys.getsizeof(self.f)+self.maxpage*3+256
    def compact(self,peak):
        new=self.p.with_name('index-new');directory=array.array('I',[0])*DIRLEN
        with new.open('w+b',buffering=0) as f:
            for b in range(DIRLEN):
                raw=self.read_page(b)
                if raw:directory[b]=self.append(f,b,raw)
        peak();self.f.close();os.replace(new,self.p);self.f=open(self.p,'r+b',buffering=0);self.dir=directory
        self.m['page_compactions']+=1
    def close(self):
        for k,v in self.cache.cap_counts.items():self.m['lookups_at_cache_'+str(k)]+=v
        self.f.close()

class BulkPaged(Paged):
    """Streaming sorted restore: one append per nonempty bucket."""
    def __init__(self,p,m,mode):
        super().__init__(p,m,mode);self.load_bucket=None;self.load_buf=bytearray()
    def flush_load(self):
        if self.load_bucket is not None:
            self.dir[self.load_bucket]=self.append(self.f,self.load_bucket,bytes(self.load_buf))
            self.m['bulk_pages']+=1;self.load_buf.clear();self.load_bucket=None
    def write(self,p,b):
        for v, in U.iter_unpack(b):
            k,n,c=e.unpack(v);bucket=k//BUCKET
            if bucket!=self.load_bucket:
                self.flush_load();self.load_bucket=bucket
            self.load_buf.extend(U.pack(v));self.n+=1
            self.m['bulk_buffer_peak']=max(self.m['bulk_buffer_peak'],len(self.load_buf))
    def finish_restore(self):self.flush_load()
    def active(self):return super().active()+sys.getsizeof(self.load_buf)

class Hybrid:
    """Budget applies to packed pending payload, not total process RSS.
    Prior actual pending size, no task result foresight. Hysteresis."""
    def __init__(self,p,m,budget):
        self.p=p;self.m=m;self.budget=budget;self.backend=e.Packed(m);self.disk=False
    def __len__(self):return len(self.backend)
    @property
    def n(self):return len(self.backend)
    @n.setter
    def n(self,x):
        if x!=len(self.backend):raise ValueError('restore count')
    def get(self,k):return self.backend.get(k)
    def set(self,k,n,c):self.backend.set(k,n,c)
    def delete(self,k):self.backend.delete(k)
    def items(self):return self.backend.items()
    def chunks(self):
        if self.disk:yield from self.backend.chunks()
        else:
            for i in range(0,len(self.backend.data),128):yield bytes(self.backend.data[i:i+128])
    def write(self,p,b):
        for v, in U.iter_unpack(b):self.set(*e.unpack(v))
        self.select() # restore may cross budget only by one 128 B chunk
    def active(self):return self.backend.active()+sys.getsizeof(self)
    def select(self):
        t=time.perf_counter_ns();self.m['backend_evals']+=1
        size=4*len(self)
        if not self.disk and size>self.budget:
            b=Paged(self.p,self.m,'explore')
            for k,n,c in self.backend.items():b.set(k,n,c)
            self.m['migration_bytes']+=size;self.m['migration_peak_estimate']=max(self.m['migration_peak_estimate'],self.backend.active()+b.active())
            self.backend=b;self.disk=True;self.m['ram_to_disk']+=1
        elif self.disk and size<self.budget//2:
            b=e.Packed(self.m)
            for k,n,c in self.backend.items():b.set(k,n,c)
            self.m['migration_bytes']+=size;self.m['migration_peak_estimate']=max(self.m['migration_peak_estimate'],self.backend.active()+b.active())
            self.backend.close();self.p.unlink();self.backend=b;self.disk=False;self.m['disk_to_ram']+=1
        self.m['backend_selector_ns']+=time.perf_counter_ns()-t
        if not self.disk:self.m['ram_payload_peak']=max(self.m['ram_payload_peak'],4*len(self))
        self.m['backend_disk_steps' if self.disk else 'backend_ram_steps']+=1
    def compact(self,peak):
        if self.disk:self.backend.compact(peak)
    def close(self):
        if self.disk:self.backend.close()

class HybridBulk(Hybrid):
    def migrate(self,finish):
        b=BulkPaged(self.p,self.m,'explore')
        for k,n,c in self.backend.items():b.write(0,U.pack(e.pack(k,n,c)))
        if finish:b.finish_restore()
        self.m['migration_bytes']+=4*len(self)
        self.m['migration_peak_estimate']=max(self.m['migration_peak_estimate'],self.backend.active()+b.active())
        self.backend=b;self.disk=True;self.m['ram_to_disk']+=1
    def write(self,p,b):
        if self.disk:self.backend.write(p,b)
        else:
            for v, in U.iter_unpack(b):self.set(*e.unpack(v))
            if 4*len(self)>self.budget:self.migrate(False)
    def finish_restore(self):
        if self.disk:self.backend.finish_restore()
    def select(self):
        if not self.disk and 4*len(self)>self.budget:
            t=time.perf_counter_ns();self.m['backend_evals']+=1
            self.migrate(True);self.m['backend_selector_ns']+=time.perf_counter_ns()-t
            self.m['backend_disk_steps']+=1
        else:super().select()

class PageStore(d.DiskStore):
    def __init__(self,p,mode,m,interval):
        self.p=p;self.mode=mode;self.m=m;self.interval=interval;self.snap=p/'snapshot';self.log=p/'journal'
        self.n=0;self.lib=b'';self.codes=[]
        # Index is disposable; a previous derived index is never authoritative.
        if (p/'index').exists():(p/'index').unlink()
        self.pending=(HybridBulk if mode=='hybrid-bulk' else Hybrid)(p/'index',m,512) if mode.startswith('hybrid') else (BulkPaged if mode=='paged-bulk' else Paged)(p/'index',m,'explore' if mode=='paged-explore' else 'fixed')
        if self.snap.exists():
            self.restore()
            if hasattr(self.pending,'finish_restore'):self.pending.finish_restore()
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
                    if mode.startswith('hybrid'):self.pending.select()
        else:self.log.touch();self.dir_sync()
        self.peak()
    def step(self,task,arm):
        code=super().step(task,arm)
        if self.mode.startswith('hybrid'):self.pending.select();self.peak()
        return code
    def compact(self,leave_log=False):
        super().compact(leave_log)
        self.pending.compact(self.peak);self.peak()

def io():return d.io()
def trial(x):
    tasks,ref,mode=x['tasks'],x['ref'],x['mode'];m=Counter();interval=16
    if mode not in ('raw','sqlite','json','disk-direct','paged-fixed','paged-explore','paged-bulk','hybrid','hybrid-bulk'):raise ValueError('unknown mode')
    typ=PageStore if mode.startswith('paged') or mode.startswith('hybrid') else d.DiskStore if mode=='disk-direct' else e.SQLStore if mode=='sqlite' else e.JournalStore
    rss0=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;io0=io();start=time.perf_counter_ns()
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        p=pathlib.Path(tmp);s=typ(p,mode,m,interval);peak=active=work=resume=0
        for i,task in enumerate(tasks):
            tracemalloc.start();t=time.perf_counter_ns();code=s.step(task,'recursive')
            if (i+1)%interval==0 or i+1==len(tasks):s.compact(leave_log=i+1==32)
            work+=time.perf_counter_ns()-t;_,q=tracemalloc.get_traced_memory();tracemalloc.stop();peak=max(peak,q);active=max(active,s.active())
            before=m.copy();actual=e.sha(s.state());q,cols=e.decode(code,'recursive',e.load_library(s.lib,'recursive'))
            valreads=(m['index_read_bytes']-before['index_read_bytes'])+(m['page_read_bytes']-before['page_read_bytes']);m.clear();m.update(before);m['qualification_index_read_bytes']+=valreads
            e.ok(code.hex()==ref[i][0]);e.ok(actual==ref[i][1]);e.ok(q==task['q']);e.ok([list(c) for c in cols]==task['cols'])
            if mode.startswith('paged'):e.ok(len(s.pending.cache.buf)<=s.pending.cache.cap<=256)
            if mode.startswith('hybrid') and not s.pending.disk:e.ok(4*len(s.pending)<=s.pending.budget)
            if i+1 in (19,32,len(tasks)-3,len(tasks)):
                s.close();del s;t=time.perf_counter_ns();tracemalloc.start();s=typ(p,mode,m,interval)
                _,q=tracemalloc.get_traced_memory();tracemalloc.stop();peak=max(peak,q);resume+=time.perf_counter_ns()-t
                before=m.copy();a=e.sha(s.state());valreads=(m['index_read_bytes']-before['index_read_bytes'])+(m['page_read_bytes']-before['page_read_bytes']);m.clear();m.update(before);m['qualification_index_read_bytes']+=valreads
                e.ok(s.n==i+1);e.ok(a==ref[i][1]);e.ok([c.hex() for c in s.codes]==[r[0] for r in ref[:i+1]])
        final,alloc=e.sizes(p);pending=len(s.pending);index_bytes=(p/'index').stat().st_size if (p/'index').exists() else 0;s.close()
    io1=io()
    return dict(mode=mode,scenario=x['scenario'],checks=e.checks,events=len(tasks),pending=pending,final_disk=final,final_allocated=alloc,index_bytes=index_bytes,active_data_estimate_peak=active,incremental_python_alloc_peak=peak,step_ns=work,resume_ns=resume,wall_ns=time.perf_counter_ns()-start,rss_start_KiB=rss0,rss_peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,io_delta={k:io1[k]-io0[k] for k in io0},**m)
def new_local():
    import random,custodian,audit
    rng=random.Random(101017);cols=[list(range(1,8))+[0]]+[rng.sample(range(8),8) for _ in range(3)]
    for i in range(80):
        o=dict(alphabet=list('uvwx'),outputs=['k'+str(j) for j in range(8)],initial=rng.randrange(8),transition=list(map(list,zip(*cols))),output_map=['k'+str(j) for j in range(8)])
        yield dict(source=audit.expand(custodian.compile_fixture(o,rng),('PRE','POST')[i%2]),oracle=o)
def run():
    rows=[];lift=[]
    flows=[('mixed',d.source6.draw('f010'*16)[:112]),('noise',d.source6.draw('a010'*16)[96:]),('local',list(new_local()))]
    for name,draw in flows:
        tasks=[];t=time.perf_counter_ns()
        for x in draw:
            src=x['source'];digest=e.sha(src);r=d.lift6.extract(dict(source=src,digest=digest));o=x['oracle']
            e.ok(r['source']==digest);e.ok(r['q']==o['initial']);e.ok(r['cols']==list(map(list,zip(*o['transition']))))
            tasks.append(dict(q=r['q'],cols=r['cols']))
        lift.append(dict(scenario=name,source_count=len(tasks),task_sha=e.sha(tasks),lift_ns=time.perf_counter_ns()-t))
        ref=e.ref_results(tasks,'recursive')
        for mode in ('raw','sqlite','json','disk-direct','paged-fixed','paged-explore','hybrid'):
            r=subprocess.run([sys.executable,__file__,'--child'],input=json.dumps(dict(tasks=tasks,ref=ref,mode=mode,scenario=name)),text=True,capture_output=True,check=True)
            rows.append(json.loads(r.stdout))
    return dict(checks=e.checks+sum(r['checks'] for r in rows),lift_checks=e.checks,lift=lift,rows=rows,limitations=[
        'Fresh authored sources, same original FCR006 lift and grammar cap16; no blind or independent qualification.',
        'Paged index derived, not authoritative COW tree; immutable append pages plus RAM directory of 128 u32 offsets, streaming compaction. Page-local copy and obsolete append versions charged; snapshot and journal authoritative.',
        'Hybrid uses 512 B pending payload threshold not total RAM; checks after task and restore chunks. Migration duplicates temporarily, counted estimate. Hysteresis may not reverse on these streams; cache explores 0/64/256 B with proxy byte cost and no future.',
        'Whole RSS and task IO include input/reference and validation; incremental allocation excludes preexisting state; OS/native memory and physical IO unavailable. Qualification scans counted separately at API level. No true crash recovery, concurrent access or independent/native review.'])
if __name__=='__main__':print(json.dumps(trial(json.load(sys.stdin)) if '--child' in sys.argv else run(),separators=(',',':')))
