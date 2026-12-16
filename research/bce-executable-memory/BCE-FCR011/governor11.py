"""FCR011 derived COW page reuse, cost-triggered compaction, managed-memory governor."""
import os,sys,pathlib,struct,zlib,time,array,json,tempfile,tracemalloc,resource,subprocess,random
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(pathlib.Path(os.environ.get('FCR010_DIR',ROOT.parent/'BCE-FCR010'))))
import paged10 as p
d=p.d;e=p.e;U=e.U;PH=p.PH
CLASSES=tuple(1<<n for n in range(4,14))
def cls(n):return next(i for i,s in enumerate(CLASSES) if s>=n)
class Reclaim(p.BulkPaged):
    """Free slots by size class, on-file linked free lists. Old page remains
    immutable until new page written and directory pointer updated."""
    def __init__(self,path,m,mode,adaptive):
        super().__init__(path,m,mode);self.heads=array.array('I',[0])*len(CLASSES)
        self.counts=array.array('H',[0])*p.DIRLEN
        self.free_bytes=0;self.live_bytes=0;self.adaptive=adaptive
    def append(self,f,bucket,raw):
        h=PH.pack(bucket,len(raw)//4);blob=h+raw+U.pack(zlib.crc32(h+raw));i=cls(len(blob));slot=CLASSES[i]
        if f is self.f and self.heads[i]:
            off=self.heads[i]-1;f.seek(off);link=f.read(4)
            if len(link)!=4:raise ValueError('free link')
            self.heads[i]=U.unpack(link)[0];self.free_bytes-=slot
            self.m['freelist_read_bytes']+=4;self.m['reused_slots']+=1
            f.seek(off);f.write(blob);self.m['page_write_bytes']+=len(blob)
        else:
            off=f.seek(0,2);f.write(blob+b'\0'*(slot-len(blob)));self.m['page_write_bytes']+=slot;self.m['new_slots']+=1
        self.m['page_writes']+=1;self.maxpage=max(self.maxpage,len(raw))
        if f is self.f:self.live_bytes+=slot;self.counts[bucket]=len(raw)//4
        return off+1
    def retire(self,off,raw):
        if not off:return
        i=cls(len(raw)+8);slot=CLASSES[i]
        self.f.seek(off-1);self.f.write(U.pack(self.heads[i]));self.heads[i]=off
        self.free_bytes+=slot;self.live_bytes-=slot;self.m['freelist_write_bytes']+=4;self.m['retired_slots']+=1
    def set(self,k,n,c):
        b=k//p.BUCKET;off=self.dir[b];old=self.read_page(b);at,hit=self.locate(old,k);v=e.pack(k,n,c)
        new=old[:at]+U.pack(v)+old[at+(4 if hit else 0):]
        self.dir[b]=self.append(self.f,b,new);self.retire(off,old);self.n+=not hit
        self.m['page_local_shift_bytes']+=len(old)-at-(4 if hit else 0)
        if self.cache.find(k)>=0:self.cache.put(v)
        self.observe()
    def delete(self,k):
        b=k//p.BUCKET;off=self.dir[b];old=self.read_page(b);at,hit=self.locate(old,k)
        if not hit:raise ValueError('missing')
        new=old[:at]+old[at+4:];self.dir[b]=self.append(self.f,b,new) if new else 0
        if not new:self.counts[b]=0
        self.retire(off,old);self.n-=1;self.m['page_local_shift_bytes']+=len(old)-at-4
        i=self.cache.find(k)
        if i>=0:del self.cache.buf[i:i+4]
        self.observe()
    def observe(self):
        self.m['free_bytes_peak']=max(self.m['free_bytes_peak'],self.free_bytes)
        self.m['live_slot_peak']=max(self.m['live_slot_peak'],self.live_bytes)
    def finish_restore(self):super().finish_restore();self.observe()
    def managed(self):
        # Explicit managed byte model: directory, count array, free heads,
        # cache reserved capacity, 3 live page buffers + 256 B transfer/selector.
        return 4*len(self.dir)+2*len(self.counts)+4*len(self.heads)+self.cache.cap+3*self.maxpage+256
    def active(self):return super().active()+sys.getsizeof(self.heads)+sys.getsizeof(self.counts)
    def compact(self,peak):
        t=time.perf_counter_ns();self.m['compaction_evals']+=1
        # Cost proxy: dead allocated bytes must exceed both 256B and half live.
        if self.adaptive and self.free_bytes<max(256,self.live_bytes//2):
            self.m['compaction_skips']+=1;self.m['compaction_selector_ns']+=time.perf_counter_ns()-t;return
        self.m['compaction_selector_ns']+=time.perf_counter_ns()-t
        old=self.f.seek(0,2);new=self.p.with_name('index-new');directory=array.array('I',[0])*p.DIRLEN
        wrote=self.m['page_write_bytes']
        with new.open('w+b',buffering=0) as f:
            for b in range(p.DIRLEN):
                raw=self.read_page(b)
                if raw:directory[b]=self.append(f,b,raw)
        peak();self.f.close();os.replace(new,self.p);self.f=open(self.p,'r+b',buffering=0);self.dir=directory
        self.heads=array.array('I',[0])*len(CLASSES);self.free_bytes=0;self.live_bytes=self.f.seek(0,2)
        self.m['reclaimed_bytes']+=old-self.live_bytes;self.m['compaction_write_bytes']+=self.m['page_write_bytes']-wrote
        self.m['page_compactions']+=1
    def close(self):
        self.m['free_bytes_at_close']=self.free_bytes;self.m['live_slot_at_close']=self.live_bytes;super().close()

class Governor:
    """Budget admission model, not process RSS or native heap cap.
    Prior actual pending size and bounded page scratch; report misses."""
    def __init__(self,path,m,budget):
        self.p=path;self.m=m;self.budget=budget;self.backend=e.Packed(m);self.disk=False
    def __len__(self):return len(self.backend)
    @property
    def n(self):return len(self.backend)
    @n.setter
    def n(self,x):
        if x!=len(self.backend):raise ValueError('count')
    def managed(self):return self.backend.managed() if self.disk else 4*len(self)+256
    def get(self,k):
        v=self.backend.get(k);self.check_budget();return v
    def set(self,k,n,c):self.backend.set(k,n,c);self.check_budget()
    def delete(self,k):self.backend.delete(k);self.check_budget()
    def items(self):return self.backend.items()
    def chunks(self):
        if self.disk:yield from self.backend.chunks()
        else:
            for i in range(0,len(self.backend.data),128):yield bytes(self.backend.data[i:i+128])
    def active(self):return self.backend.active()+sys.getsizeof(self)
    def check_budget(self):
        val=self.managed();self.m['managed_peak']=max(self.m['managed_peak'],val)
        # Cache reserve may be reduced if page buffers grow. Never discard pending.
        if self.disk and val>self.budget and self.backend.cache.cap:
            self.backend.cache.cap=0;self.backend.cache.buf.clear();self.m['cache_budget_clamps']+=1
        val=self.managed();self.m['post_clamp_managed_peak']=max(self.m['post_clamp_managed_peak'],val)
        if val>self.budget:self.m['managed_budget_misses']+=1
    def migrate(self,finish):
        b=Reclaim(self.p,self.m,'explore',True);size=4*len(self)
        for k,n,c in self.backend.items():b.write(0,U.pack(e.pack(k,n,c)))
        if finish:b.finish_restore()
        peak=size+256+b.managed()+len(b.load_buf);self.m['migration_managed_peak']=max(self.m['migration_managed_peak'],peak)
        if peak>self.budget:self.m['migration_budget_misses']+=1
        self.m['migration_bytes']+=size;self.backend=b;self.disk=True;self.m['ram_to_disk']+=1
    def select(self,finish=True):
        t=time.perf_counter_ns();self.m['backend_evals']+=1;size=4*len(self)
        # Early threshold leaves headroom for migration; estimates conservative
        # pending model but do not claim a whole-process guarantee.
        if not self.disk and size+256>self.budget*0.45:self.migrate(finish)
        elif self.disk and finish and size+256<self.budget*0.20:
            b=e.Packed(self.m)
            for k,n,c in self.backend.items():b.set(k,n,c)
            peak=self.backend.managed()+size+256;self.m['migration_managed_peak']=max(self.m['migration_managed_peak'],peak)
            if peak>self.budget:self.m['migration_budget_misses']+=1
            self.backend.close();self.p.unlink();self.backend=b;self.disk=False;self.m['disk_to_ram']+=1;self.m['migration_bytes']+=size
        self.check_budget();self.m['backend_selector_ns']+=time.perf_counter_ns()-t
        self.m['disk_steps' if self.disk else 'ram_steps']+=1
    def write(self,offset,b):
        if self.disk:self.backend.write(offset,b)
        else:
            for v, in U.iter_unpack(b):self.backend.set(*e.unpack(v))
            self.select(False)
    def finish_restore(self):
        if self.disk:self.backend.finish_restore()
        self.check_budget()
    def compact(self,peak):
        if self.disk:self.backend.compact(peak)
    def close(self):
        if self.disk:self.backend.close()

class ReservedGovernor(Governor):
    """Earlier transition with observed migration estimate and compaction reserve.
    Still only model admission, not whole process memory enforcement."""
    def projected(self):
        # Sorted pending records: compute largest observed bucket in constant memory.
        last=-1;count=largest=0
        for k,n,c in self.backend.items():
            bucket=k//p.BUCKET
            if bucket!=last:largest=max(largest,count);last=bucket;count=0
            count+=1;self.m['migration_probe_records']+=1
        largest=max(largest,count)
        # 808 B arrays, 256 B reserve, four page payload copies, packed and reserve
        return 808+256+16*largest+4*len(self)+256
    def select(self,finish=True):
        t=time.perf_counter_ns();self.m['backend_evals']+=1;size=4*len(self)
        if not self.disk and size+256>self.budget*0.24:
            estimate=self.projected()
            self.m['migration_projected_peak']=max(self.m['migration_projected_peak'],estimate)
            if estimate<=self.budget:self.migrate(finish)
            else:self.m['migration_deferrals']+=1
        # No destructive eviction. Return hysteresis is intentionally conservative.
        elif self.disk and finish and size+256<self.budget*0.12:
            b=e.Packed(self.m)
            estimate=self.backend.managed()+size+256
            if estimate<=self.budget:
                for k,n,c in self.backend.items():b.set(k,n,c)
                self.m['migration_managed_peak']=max(self.m['migration_managed_peak'],estimate)
                self.backend.close();self.p.unlink();self.backend=b;self.disk=False
                self.m['disk_to_ram']+=1;self.m['migration_bytes']+=size
        self.check_budget();self.m['backend_selector_ns']+=time.perf_counter_ns()-t
        self.m['disk_steps' if self.disk else 'ram_steps']+=1
    def compact(self,peak):
        if not self.disk:return
        # Existing model + second directory + one extra page buffer.
        estimate=self.managed()+512+self.backend.maxpage
        self.m['compaction_budget_evals']+=1
        self.m['compaction_projected_peak']=max(self.m['compaction_projected_peak'],estimate)
        if estimate>self.budget:
            self.m['compaction_budget_deferrals']+=1;return
        self.m['compaction_admitted_peak']=max(self.m['compaction_admitted_peak'],estimate)
        self.backend.compact(peak)

class Store(p.PageStore):
    def __init__(self,path,mode,m,interval):
        self.p=path;self.mode=mode;self.m=m;self.interval=interval;self.snap=path/'snapshot';self.log=path/'journal'
        self.n=0;self.lib=b'';self.codes=[]
        if (path/'index').exists():(path/'index').unlink()
        self.pending=(ReservedGovernor if mode.startswith(('gov-r','gov-s')) else Governor)(path/'index',m,int(mode.split('-')[1].lstrip('rs'))) if mode.startswith('gov-') else Reclaim(path/'index',m,'fixed',mode=='reuse-adaptive')
        if self.snap.exists():
            if mode.startswith('gov-s'):
                # Header is a routing hint only, actual restore still CRC-validates it.
                with self.snap.open('rb',buffering=0) as f:header=f.read(10)
                m['read_bytes']+=len(header);m['read_ops']+=1
                if len(header)!=10 or header[4:5]!=b'R':raise ValueError('snapshot hint')
                _,_,_,count=struct.unpack('<BBBH',header[5:])
                m['startup_selector_evals']+=1
                if count*4+256>self.pending.budget*0.24:
                    self.pending.backend=Reclaim(path/'index',m,'explore',True);self.pending.disk=True
                    m['startup_direct_disk']+=1
            self.restore();self.pending.finish_restore()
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
                    if mode.startswith('gov-'):self.pending.select()
        else:self.log.touch();self.dir_sync()
        self.peak()
    def step(self,task,arm):
        code=super().step(task,arm)
        if self.mode.startswith('gov-'):self.pending.select();self.peak()
        return code

def trial(x):
    tasks,ref,mode=x['tasks'],x['ref'],x['mode'];m=Counter();interval=16
    if mode not in ('raw','sqlite','json','disk-direct','paged-bulk','reuse-fixed','reuse-adaptive','gov-2048','gov-4096','gov-r2048','gov-r4096','gov-s2048','gov-s4096'):raise ValueError('unknown mode')
    typ=Store if mode.startswith(('reuse-','gov-')) else p.PageStore if mode=='paged-bulk' else d.DiskStore if mode=='disk-direct' else e.SQLStore if mode=='sqlite' else e.JournalStore
    rss0=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;io0=d.io();start=time.perf_counter_ns()
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        path=pathlib.Path(tmp);s=typ(path,mode,m,interval);peak=active=work=resume=0
        for i,task in enumerate(tasks):
            tracemalloc.start();t=time.perf_counter_ns();code=s.step(task,'recursive')
            if (i+1)%interval==0 or i+1==len(tasks):s.compact(leave_log=i+1==32)
            work+=time.perf_counter_ns()-t;_,q=tracemalloc.get_traced_memory();tracemalloc.stop();peak=max(peak,q);active=max(active,s.active())
            before=m.copy();actual=e.sha(s.state());q,cols=e.decode(code,'recursive',e.load_library(s.lib,'recursive'))
            valreads=(m['index_read_bytes']-before['index_read_bytes'])+(m['page_read_bytes']-before['page_read_bytes']);m.clear();m.update(before);m['qualification_index_read_bytes']+=valreads
            e.ok(code.hex()==ref[i][0]);e.ok(actual==ref[i][1]);e.ok(q==task['q']);e.ok([list(c) for c in cols]==task['cols'])
            if mode.startswith('gov-'):e.ok(s.pending.managed()>=4*len(s.pending) if not s.pending.disk else s.pending.managed()>=808)
            if i+1 in (19,32,len(tasks)-3,len(tasks)):
                s.close();del s;t=time.perf_counter_ns();tracemalloc.start();s=typ(path,mode,m,interval)
                _,q=tracemalloc.get_traced_memory();tracemalloc.stop();peak=max(peak,q);resume+=time.perf_counter_ns()-t
                before=m.copy();a=e.sha(s.state());valreads=(m['index_read_bytes']-before['index_read_bytes'])+(m['page_read_bytes']-before['page_read_bytes']);m.clear();m.update(before);m['qualification_index_read_bytes']+=valreads
                e.ok(s.n==i+1);e.ok(a==ref[i][1]);e.ok([c.hex() for c in s.codes]==[r[0] for r in ref[:i+1]])
        final,alloc=e.sizes(path);pending=len(s.pending);index_bytes=(path/'index').stat().st_size if (path/'index').exists() else 0;s.close()
    io1=d.io()
    return dict(mode=mode,scenario=x['scenario'],checks=e.checks,events=len(tasks),pending=pending,final_disk=final,final_allocated=alloc,index_bytes=index_bytes,active_data_estimate_peak=active,incremental_python_alloc_peak=peak,step_ns=work,resume_ns=resume,wall_ns=time.perf_counter_ns()-start,rss_start_KiB=rss0,rss_peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,io_delta={k:io1[k]-io0[k] for k in io0},**m)
def fresh(name):
    import custodian,audit
    rng=random.Random({'noise':111901,'local':111902}[name]);local=[list(range(1,8))+[0]]+[rng.sample(range(8),8) for _ in range(3)]
    for i in range(112 if name=='noise' else 64):
        cols=[list(range(1,8))+[0]]+[rng.sample(range(8),8) for _ in range(3)] if name=='noise' else local
        o=dict(alphabet=list('uvwx'),outputs=['k'+str(j) for j in range(8)],initial=rng.randrange(8),transition=list(map(list,zip(*cols))),output_map=['k'+str(j) for j in range(8)])
        yield dict(source=audit.expand(custodian.compile_fixture(o,rng),('PRE','POST')[i%2]),oracle=o)
def run():
    rows=[];lift=[]
    flows=[('mixed',d.source6.draw('f011'*16)[:112]),('noise',list(fresh('noise'))),('local',list(fresh('local')))]
    for name,draw in flows:
        tasks=[];t=time.perf_counter_ns()
        for x in draw:
            src=x['source'];digest=e.sha(src);r=d.lift6.extract(dict(source=src,digest=digest));o=x['oracle']
            e.ok(r['source']==digest);e.ok(r['q']==o['initial']);e.ok(r['cols']==list(map(list,zip(*o['transition']))))
            tasks.append(dict(q=r['q'],cols=r['cols']))
        lift.append(dict(scenario=name,source_count=len(tasks),task_sha=e.sha(tasks),lift_ns=time.perf_counter_ns()-t))
        ref=e.ref_results(tasks,'recursive')
        for mode in ('raw','sqlite','json','disk-direct','paged-bulk','reuse-fixed','reuse-adaptive','gov-2048','gov-4096'):
            r=subprocess.run([sys.executable,__file__,'--child'],input=json.dumps(dict(tasks=tasks,ref=ref,mode=mode,scenario=name)),text=True,capture_output=True,check=True)
            rows.append(json.loads(r.stdout))
    return dict(checks=e.checks+sum(r['checks'] for r in rows),lift_checks=e.checks,lift=lift,rows=rows,limitations=[
        'Fresh authored sources and FCR006 original grammar cap16; no blind or independent qualification.',
        'Derived COW slots with on-file freelist, old page released after pointer update, exact size classes; no durable root. Free-list and live slot bytes charged, compaction writes charged. Snapshot+journal authoritative.',
        'Governor checks explicit managed byte model incl directory, counts, heads, cache reserve, 3 observed page payload buffers and 256 B transfer/selector reserve; not Python object overhead, program/archive, grammar DAG, process RSS or OS. Compaction second directory and migration transient need separate accounting. Reports budget misses rather than dropping evidence.',
        'Policy thresholds are heuristic, no future input. Actual RSS and task IO contain input/reference and validation; OS/native/physical SSD not measured. No crash/concurrency/native independent evidence.'])
if __name__=='__main__':print(json.dumps(trial(json.load(sys.stdin)) if '--child' in sys.argv else run(),separators=(',',':')))
