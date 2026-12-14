"""COG-004 resource routing and derived-memory residency; offline, no engine launcher.
Only trusted in-process adapters register capabilities. Estimates never admit a backend.
"""
from collections import OrderedDict
from dataclasses import dataclass
import ctypes
import hashlib
import json
import math
import os
import re
import shutil
import sys
import time
from pathlib import Path
import cognitive_frames as F

MIB = 2**20
GIB = 2**30
MAX_RECORD = 131072
KEYS = ('ram', 'commit', 'vram', 'storage')


def need(ok, message):
    F.require(ok, message)


def integer(x):
    return type(x) is int and 0 <= x <= 2**60


def number(x):
    return type(x) in (int, float) and math.isfinite(x) and 0 <= x <= 1e15


def sample(folder):
    """Physical/OS observations, not GPU admission or measured transfer bandwidth."""
    total = available = commit = None
    origin = 'unsupported-host'
    if os.name == 'nt':
        class Mem(ctypes.Structure):
            _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [
                (k, ctypes.c_ulonglong) for k in ('total','available','page_total','page_free','virtual_total','virtual_free','extended')]
        v = Mem(); v.length = ctypes.sizeof(v)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(v)):
            total, available = int(v.total), int(v.available)
            # AvailablePageFile is an upper bound specific to the current process.
            # Never substitute it for another engine's verified system/Job commit margin.
            origin = 'GlobalMemoryStatusEx; commit requires trusted engine sample'
    elif sys.platform.startswith('linux'):
        m = {x.split(':')[0]: int(x.split()[1])*1024 for x in Path('/proc/meminfo').read_text().splitlines() if x.endswith(' kB')}
        total, available = m.get('MemTotal'), m.get('MemAvailable')
        origin = 'proc-meminfo'
        try:
            cap = Path('/sys/fs/cgroup/memory.max').read_text().strip()
            used = int(Path('/sys/fs/cgroup/memory.current').read_text())
            if cap != 'max':
                cap = int(cap); total = min(total, cap); available = min(available, max(0, cap-used), total)
                origin += '+visible-cgroup-v2-limit'
        except (OSError, ValueError, TypeError):
            pass
    return {'at':time.monotonic(), 'ram_total':total, 'ram':available, 'commit':commit,
            'vram':None, 'storage':shutil.disk_usage(folder).free, 'scope':None,
            'origin':origin, 'storage_medium':'unknown', 'gpu_scope':'UNOBSERVED'}


def margins(s, engine=False):
    total, avail = s.get('ram_total'), s.get('ram')
    ram_floor = max(3*GIB if engine else 256*MIB, (total+4)//5) if integer(total) and total>0 else None
    floors = {'ram':ram_floor, 'commit':2*GIB, 'vram':GIB, 'storage':256*MIB}
    out = {}
    for k in KEYS:
        value = s.get(k)
        if k == 'ram' and (not integer(total) or not integer(value) or value>total):
            value = None
        out[k] = max(0, value-floors[k]) if integer(value) and integer(floors[k]) else None
    return out, floors


@dataclass(frozen=True)
class Backend:
    name: str
    operation: str
    identity: str  # equivalent operation/engine/model semantics, trusted runtime
    scope: str  # exact backend layout/process/device/session identity
    device: str
    need_bytes: dict  # incremental worst-case, not total resident bytes
    resident_bytes: dict  # documented placement only; does not allocate
    compute_ms: float | None  # estimate excludes transfer and verification
    verify_ms: float | None
    moves: tuple  # (from tier, to tier, bytes, estimated bytes/sec, latency ms)
    admitted: bool
    invoke: object
    sample: object

    def estimate(self):
        unknown = self.compute_ms is None or self.verify_ms is None
        need(all(v is None or number(v) for v in (self.compute_ms,self.verify_ms)), 'cost estimate')
        cost = (self.compute_ms or 0)+(self.verify_ms or 0)
        for src,dst,size,rate,latency in self.moves:
            need(src in ('RAM','VRAM','STORAGE') and dst in ('RAM','VRAM','STORAGE') and src!=dst
                 and integer(size) and number(rate) and rate>0 and number(latency), 'transfer estimate')
            cost += latency + 1000*size/rate
        need(number(cost), 'total estimate')
        return None if unknown else cost


class Router:
    """One operation, one selected adapter, fresh fit check, no automatic retry.
    Caller-supplied admission is a trusted host decision, not a JSON flag.
    """
    def __init__(self, backends):
        self.backends = tuple(backends)
        need(len(self.backends)<=16 and len({b.name for b in self.backends})==len(self.backends), 'backend roster')
        self.observed = OrderedDict()
        for b in self.backends:
            need(b.device in ('CPU','GPU','HYBRID') and b.operation in ('metadata','native','model')
                 and type(b.admitted) is bool and re.fullmatch('[a-f0-9]{64}',b.identity)
                 and type(b.scope) is str and b.scope and callable(b.invoke) and callable(b.sample)
                 and set(b.need_bytes)==set(KEYS) and all(integer(v) for v in b.need_bytes.values())
                 and set(b.resident_bytes)=={'RAM','VRAM','STORAGE'} and all(integer(v) for v in b.resident_bytes.values()), 'backend descriptor')
            need(b.device!='CPU' or not (b.need_bytes['vram'] or b.resident_bytes['VRAM']), 'CPU cannot use VRAM')
            b.estimate()

    def observe_model(self,receipt):
        # Called only after structured proposal validation and exact human approval.
        need(receipt.get('status')=='DISPATCHED' and number(receipt.get('adapter_wall_ms'))
             and re.fullmatch('[a-f0-9]{64}',receipt['observation_key']), 'model observation')
        key=receipt['observation_key'];self.observed[key]=receipt['adapter_wall_ms'];self.observed.move_to_end(key)
        while len(self.observed)>128:self.observed.popitem(last=False)

    def fit(self,b):
        if not b.admitted:
            return False, 'NOT_ADMITTED', None
        s = b.sample()
        need(number(s.get('at')), 'sample timestamp')
        if not 0<=time.monotonic()-s['at']<=2:
            return False, 'STALE_SAMPLE', s
        engine = b.operation!='metadata'
        if engine and s.get('scope')!=b.scope:
            return False, 'ENGINE_SCOPE_UNKNOWN', s
        if b.device!='CPU' and s.get('gpu_scope')!='ACTUAL_ENGINE_BUDGET':
            return False, 'GPU_SCOPE_UNKNOWN', s
        margin,floor = margins(s,engine)
        required = {'ram','storage'} | ({'commit'} if engine else set()) | ({'vram'} if b.device!='CPU' else set())
        for k in required | {k for k in KEYS if b.need_bytes[k]>0}:
            # Check floors even with zero incremental allocation.
            if margin[k] is None or s[k]<floor[k] or b.need_bytes[k]>margin[k]:
                return False, 'CAPACITY_OR_RESERVE_'+k.upper(), s
        return True, 'FIT_NOT_ADMISSION', s

    def dispatch(self,operation,identity,workload,args=(),kwargs=None,deadline_ms=None):
        need(operation in ('metadata','native','model') and re.fullmatch('[a-f0-9]{64}',identity)
             and re.fullmatch('[a-f0-9]{64}',workload), 'work identity')
        need(deadline_ms is None or number(deadline_ms), 'deadline estimate')
        start=time.perf_counter(); rejected={}; choices=[]
        for b in self.backends:
            if b.operation!=operation or b.identity!=identity:
                continue
            fit,reason,s=self.fit(b)
            if not fit:
                rejected[b.name]=reason;continue
            # Same adapter, placement and workload only. No cross-model estimates.
            key=F.identity([b.name,b.identity,b.scope,b.device,b.need_bytes,b.resident_bytes,b.moves,workload])
            score=self.observed.get(key,b.estimate())
            source='prior-same-workload-wall' if key in self.observed else 'declared-estimate' if score is not None else 'unknown'
            if deadline_ms is not None and (score is None or score>deadline_ms):
                rejected[b.name]='DEADLINE_ESTIMATE_UNKNOWN_OR_EXCEEDED';continue
            choices.append((b,key,score,source))
        known=[x for x in choices if x[2] is not None]
        if known:
            chosen=min(known,key=lambda x:(x[2],x[0].name))
        elif len(choices)==1:
            chosen=choices[0]
        else:
            return {'status':'HOLD_NO_COMPARABLE_ROUTE','attempts':0,'rejected':rejected}
        b,key,score,source=chosen
        fit,reason,s=self.fit(b)
        if not fit:
            return {'status':'HOLD_PRE_DISPATCH','attempts':0,'backend':b.name,'reason':reason,'rejected':rejected}
        t=time.perf_counter()
        try:
            result=b.invoke(*args,**(kwargs or {}))
        except Exception as exc:
            return {'status':'HOLD_ADAPTER','attempts':1,'backend':b.name,'error_type':type(exc).__name__,
                    'wall_ms':(time.perf_counter()-start)*1000,'retry':False}
        elapsed=(time.perf_counter()-t)*1000
        # Observe transport/call latency only. Do not treat a HOLD or malformed result as a qualified sample.
        ok = isinstance(result,dict) and result.get('status') in ('COMPLETE','PASS_NATIVE_LINK','METADATA_ONLY')
        if ok:
            self.observed[key]=elapsed;self.observed.move_to_end(key)
            while len(self.observed)>128:self.observed.popitem(last=False)
        return {'status':'DISPATCHED','backend':b.name,'device':b.device,'attempts':1,'result':result,
                'estimate_ms':score,'estimate_origin':source,'adapter_wall_ms':elapsed,
                'wall_ms':(time.perf_counter()-start)*1000,'sample_origin':s['origin'],
                'planned_transfer_bytes':sum(x[2] for x in b.moves),'actual_transfer_bytes':None,
                'peak_ram_bytes':None,'peak_vram_bytes':None,'rejected':rejected,'observation_key':key}


class DerivedMemory:
    """Bounded RAM front for existing immutable content-addressed catalog files.
    Only non-authoritative metadata; native proof/recall always uses existing adapters.
    Cold files already exist; eviction drops RAM copies, never writes/deletes source.
    """
    def __init__(self,folder,cap_bytes=4*MIB):
        p=Path(folder)
        need(p.is_dir() and not p.is_symlink() and not getattr(p,'is_junction',lambda:False)(), 'ordinary derived folder')
        self.folder=p.resolve();self.hot=OrderedDict();self.bytes=0
        self.set_cap(cap_bytes)

    def set_cap(self,cap):
        need(integer(cap) and cap<=16*MIB,'derived cache cap');self.cap=cap
        self.trim(cap)

    def trim(self,cap):
        while self.bytes>cap:
            _,(raw,_) = self.hot.popitem(last=False);self.bytes-=len(raw)

    def read(self,ref,binding,snapshot):
        need(re.fullmatch('[a-f0-9]{64}',ref) is not None,'content identity')
        m,_=margins(snapshot);need(m['ram'] is not None,'RAM unknown')
        cap=min(self.cap,m['ram']);self.trim(cap)
        path=self.folder/(ref+'.json')
        need(path.is_file() and not path.is_symlink() and not getattr(path,'is_junction',lambda:False)(),'ordinary derived record')
        def signature(st):return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
        sig=signature(path.stat());need(0<sig[2]<=MAX_RECORD and m['ram']>=MAX_RECORD*4,'record or RAM cap')
        t=time.perf_counter(); item=self.hot.get(ref);read_bytes=0
        if item and item[1]==sig:
            raw=item[0];self.hot.move_to_end(ref);tier='RAM'
        else:
            if item:self.bytes-=len(self.hot.pop(ref)[0])
            with path.open('rb') as f:
                need(signature(os.fstat(f.fileno()))==sig,'record changed before read')
                raw=f.read(MAX_RECORD+1)
                need(signature(os.fstat(f.fileno()))==sig and signature(path.stat())==sig,'record changed during read')
            read_bytes=len(raw);tier='STORAGE'
        need(len(raw)==sig[2] and hashlib.sha256(raw).hexdigest()==ref,'record digest')
        record=json.loads(raw)
        need(F.canonical(record)==raw and record.get('format')=='raca-derived-v1'
             and record.get('authority') is False and record.get('binding')==binding,'derived provenance')
        if tier=='STORAGE' and len(raw)<=cap:
            self.trim(cap-len(raw));self.hot[ref]=(raw,sig);self.bytes+=len(raw)
        return {'status':'METADATA_ONLY','record':record,'ref':ref,'tier':tier,'storage_read_bytes':read_bytes,
                'ram_cached_bytes':self.bytes,'ram_payload_cap':cap,'record_bytes':len(raw),
                'access_ms':(time.perf_counter()-t)*1000,'storage_medium':snapshot['storage_medium'],
                'authority':False,'native_verified':False}


class ScheduledModel:
    """COG-003 complete() protocol, selecting only owner-admitted same-model adapters."""
    def __init__(self,router,identity):self.router,self.identity=router,identity;self.receipts=[]
    def complete(self,instruction,data,schema):
        work=F.identity([instruction,data,schema]);r=self.router.dispatch('model',self.identity,work,(instruction,data,schema))
        self.receipts.append({k:v for k,v in r.items() if k!='result'})
        need(r['status']=='DISPATCHED','model placement HOLD')
        return r['result']


def prepare(req,parse,valid,allowed,router=None,model_identity=None):
    import cog003_converter as C
    proxy=ScheduledModel(router,model_identity) if router is not None else None
    result=C.prepare(req,parse,valid,allowed,proxy)
    return {**result,'resource_receipts':proxy.receipts if proxy else []}


def execute_approved(req,parse,valid,allowed,prepared,approval,router,engine_identity,revision,model_router=None):
    """Use an admitted native adapter; the approved mapping is not proof authority.
    Caller binds revision and adapter to the real isolated lab before dispatch.
    """
    import cog003_converter as C
    approved=C.approve(req,parse,valid,allowed,prepared,approval)
    need(approved['status']=='READY','intent not approved')
    if model_router is not None and prepared['proposal'] is not None:
        for receipt in prepared.get('resource_receipts',[]):model_router.observe_model(receipt)
    work=F.identity([revision,approved])
    routed=router.dispatch('native',engine_identity,work,(req,prepared['proposal'],approval,approved['goals'],revision))
    if routed['status']!='DISPATCHED':return routed
    result=routed['result']
    need(result['binding']['revision']==revision,'native revision changed')
    return {**routed,'answers':C.render(result,approved['goals'])}


def learned_adapter(lab,proposal,root,roles,folder,link_id=None):
    """Trusted proposal from cog002_native_bridge.recall, not RAM metadata or model.
    Must be admitted and called by the existing Windows runtime; no launch here.
    """
    def invoke(req,model_proposal,approval,goals,revision):
        import cog002_native_bridge as B
        import qualify_native as Q
        need(Q.binding(lab)[0]['revision']==revision,'stale native revision')
        need(all(g[0]==root and g[2]=='?v' for g in goals),'learned route scope')
        return B.route(lab,proposal,root,roles,[g[1] for g in goals],folder,link_id)
    return invoke


def direct_adapter(lab,engine_sha):
    """Existing COG-001 port; caller must bind Q/MB6/Coordinator exact engine pins.
    The port revalidates the original request and approval; no new solver.
    """
    def invoke(req,proposal,approval,goals,revision):
        import qualify_native as Q
        import cognitive_port as P
        import cog002_native_bridge as B
        from unittest.mock import patch
        need(engine_sha==B.ENGINE and Q.binding(lab)[0]['revision']==revision,'native identity or revision')
        with patch.dict(P.ENGINES,{engine_sha:'raca-r1-experimental'}):
            return P.execute(lab,req,engine_sha,proposal=proposal,approved=approval)
    return invoke
