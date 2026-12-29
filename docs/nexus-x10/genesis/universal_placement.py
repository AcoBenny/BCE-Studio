"""G15R resource-first placement planner. No dispatch, acquisition, or backend admission.
Vendor-independent finite plans; A24-equivalent conservative budget envelope.
Actual OS metadata is separate from trusted, backend-witnessed capability inputs.
"""
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
import argparse
import json
import re
import sys
import time

ANN=Path(__file__).resolve().parents[2]/'ann'
RACA=Path(__file__).resolve().parents[3]/'research'/'bce-executable-memory'/'BCE-RACA'
sys.path.insert(0,str(RACA))
try:
    from cog004_resources import margins, integer, MIB, GIB
finally:
    sys.path.pop(0)

MAX_MODELS=8
MAX_BACKENDS=8
MAX_LAYERS=512
CONTEXTS=(256,512,1024,2048,4096)
STARTUP_CUSHION=256*MIB
CPU_WORKSPACE=512*MIB
GPU_WORKSPACE=768*MIB
GPU_STAGING=512*MIB
RUNTIME_EXPANSION=512*MIB
MAX_AGE_NS=2_000_000_000
APIS=('CPU','Vulkan','CUDA','ROCm','Metal','DirectML','Other')


def need(ok,reason):
    if not ok:raise ValueError(reason)


def digest(x):return type(x) is str and re.fullmatch(r'[0-9a-f]{64}',x) is not None


def positive(x):return integer(x) and x>0


def ceil_mib(n):return (n+MIB-1)//MIB*MIB


@dataclass(frozen=True)
class Host:
    cpu_sha256:str
    hardware_sha256:str|None
    volume_sha256:str
    ram_total:int
    ram:int
    commit:int
    storage:int
    cores:int
    sample_ns:int
    origin:str
    work_volume_sha256:str
    def valid(self,now,fixture):
        return (digest(self.cpu_sha256) and digest(self.volume_sha256) and digest(self.work_volume_sha256)
                and (self.hardware_sha256 is None or digest(self.hardware_sha256))
                and positive(self.ram_total) and integer(self.ram) and self.ram<=self.ram_total
                and integer(self.commit) and integer(self.storage) and positive(self.cores)
                and type(self.sample_ns) is int and 0<=now-self.sample_ns<=MAX_AGE_NS
                and self.origin==('FIXTURE_ONLY' if fixture else 'OS_OBSERVED'))
    def budget(self,vram=0):
        return dict(ram_total=self.ram_total,ram=self.ram,commit=self.commit,storage=self.storage,vram=vram)


@dataclass(frozen=True)
class Model:
    source_sha256:str
    map_sha256:str
    file_bytes:int
    blocks:tuple
    # From the existing held model map and backend's full-context FP16 KV bound.
    kv:tuple
    role:str='Rapid'
    def valid(self):
        return (digest(self.source_sha256) and digest(self.map_sha256) and positive(self.file_bytes)
                and type(self.blocks) is tuple and len(self.blocks)<=MAX_LAYERS and all(positive(x) for x in self.blocks)
                and sum(self.blocks)<=self.file_bytes and type(self.kv) is tuple and 0<len(self.kv)<=len(CONTEXTS)
                and all(type(x) is tuple and len(x)==2 and type(x[0]) is int and x[0] in CONTEXTS and positive(x[1]) for x in self.kv)
                and len({c for c,_ in self.kv})==len(self.kv) and all(a[1]<=b[1] for a,b in zip(sorted(self.kv),sorted(self.kv)[1:])) and self.role in ('Rapid','Mediu','Complex'))


@dataclass(frozen=True)
class Capability:
    # Trusted in-process capability witness, not a caller JSON admission flag.
    api:str
    kind:str
    runtime_sha256:str
    host_sha256:str
    volume_sha256:str
    witness_sha256:str
    sample_ns:int
    max_threads:int
    contexts:tuple
    evidence:str
    work_volume_sha256:str
    device_sha256:str|None=None
    vram_total:int|None=None
    os_free:int|None=None
    engine_free:int|None=None
    static_suffix:bool=False
    fp16_kv:bool=True
    # The currently implemented budget profile; other providers must supply a qualified profile.
    budget_profile:str='A24_F16_CONSERVATIVE'
    def reason(self,host,now,fixture):
        if self.evidence!=('FIXTURE_ONLY' if fixture else 'BACKEND_WITNESSED'):return 'HOLD_CAPABILITY_UNVERIFIED'
        if not (self.api in APIS and digest(self.runtime_sha256) and digest(self.witness_sha256)
                and digest(self.host_sha256) and self.volume_sha256==host.volume_sha256 and self.work_volume_sha256==host.work_volume_sha256
                and type(self.sample_ns) is int and self.sample_ns==host.sample_ns and 0<=now-self.sample_ns<=MAX_AGE_NS
                and positive(self.max_threads) and type(self.contexts) is tuple and 0<len(self.contexts)<=len(CONTEXTS)
                and all(type(x) is int and x in CONTEXTS for x in self.contexts) and len(set(self.contexts))==len(self.contexts)
                and self.fp16_kv is True and self.budget_profile=='A24_F16_CONSERVATIVE'):
            return 'HOLD_CAPABILITY_BINDING_OR_PROFILE'
        if self.kind=='CPU':
            if self.api!='CPU' or self.host_sha256!=host.cpu_sha256 or any(x is not None for x in (self.device_sha256,self.vram_total,self.os_free,self.engine_free)):return 'HOLD_CPU_BINDING'
            return None
        if self.kind!='DEDICATED_SUFFIX':return 'HOLD_SHARED_OR_UNKNOWN_MEMORY_ACCOUNTING'
        if not (self.api!='CPU' and self.host_sha256==host.hardware_sha256 and digest(self.device_sha256)
                and self.static_suffix is True and positive(self.vram_total) and integer(self.os_free) and integer(self.engine_free)
                and max(self.os_free,self.engine_free)<=self.vram_total):return 'HOLD_GPU_BINDING_OR_BUDGET'
        return None
    def key(self):return (self.api,self.runtime_sha256,self.device_sha256 or '')


def model_from_held(held,role='Rapid'):
    """Use the original fully verified map and original finite KV geometry planner.
    Require the original held descriptor and recheck full identity on both sides. Still advice only.
    """
    sys.path.insert(0,str(ANN))
    try:
        import hardware_governor as h
        import alpha_pilot as pilot
        from backend_bridge import HeldFile
        need(type(held) is HeldFile and held.model is True,'HOLD_MODEL_DESCRIPTOR')
        held.check(full=True);mapping=held.model_map;geometry=held.kv_geometry
        model=h.Model.from_map(mapping)
        need(model.source_sha256==held.sha256,'HOLD_MODEL_DESCRIPTOR_IDENTITY')
        n=geometry.get('block_count') if geometry else None
        need(type(n) is int and 0<n<=MAX_LAYERS,'HOLD_BLOCK_GEOMETRY')
        sizes=[0]*n
        for name,item in mapping['tensors'].items():
            if not name.startswith('blk.'):continue
            m=re.match(r'blk\.([0-9]{1,3})\.',name)
            need(m is not None and int(m[1])<n and positive(item['bytes']),'HOLD_BLOCK_MAP')
            sizes[int(m[1])]+=item['bytes']
        need(all(sizes) and sum(sizes)<=model.file_bytes,'HOLD_BLOCK_COVERAGE')
        train=held.context_train
        need(positive(train),'HOLD_CONTEXT_GEOMETRY')
        kv=tuple((c,pilot.kv_bytes(geometry,c)) for c in CONTEXTS if c<=train)
        result=Model(model.source_sha256,model.map_sha256,model.file_bytes,tuple(sizes),kv,role)
        need(result.valid(),'HOLD_MODEL_BUDGET');held.check(full=True);return result
    finally:sys.path.pop(0)


def envelope(model,kv,host,weights=0,kv_gpu=0,kv_cpu=None,free=0):
    """Exact A24 arithmetic with known KV, existing COG004 floors. Estimates only."""
    gpu=kv_cpu is not None
    m,floors=margins(host.budget(free),True)
    resident=model.file_bytes-weights
    allowance=CPU_WORKSPACE+(kv_cpu if gpu else kv)+(GPU_STAGING if gpu else 0)
    minimum=ceil_mib(resident+allowance);preferred=ceil_mib(2*resident+allowance)
    trial=max(0,min(m['ram'],m['commit'])-STARTUP_CUSHION)
    cap=min(preferred,trial)//MIB*MIB
    vr=weights+GPU_WORKSPACE+kv_gpu if gpu else 0
    fit=minimum<=cap<=trial and m['storage'] is not None and host.storage>=floors['storage']+RUNTIME_EXPANSION and (not gpu or vr<=m['vram'])
    return dict(fit=fit,minimum_bytes=minimum,preferred_bytes=preferred,cap_bytes=cap,vr_need=vr,
                cpu_weight_bytes=resident,gpu_weight_bytes=weights,kv_cpu_bytes=kv_cpu if gpu else kv,kv_gpu_bytes=kv_gpu,
                floors=floors,available_after_floors=m,startup_cushion_bytes=STARTUP_CUSHION,runtime_expansion_bytes=RUNTIME_EXPANSION)


def score(plan):
    """Maximise weakest remaining normalized reserve; not a speed estimate."""
    m=plan['available_after_floors'];used=plan['vr_need']
    # Compare minimum requirement (not the elastic cap) and actual VRAM ask.
    ratios=[Fraction(m[k]-STARTUP_CUSHION-plan['minimum_bytes'],max(1,m[k])) for k in ('ram','commit')]
    if used:ratios.append(Fraction(m['vram']-used,max(1,m['vram'])))
    return min(ratios)


def candidate(model,cap,kv,host):
    if cap.kind=='CPU':
        p=envelope(model,kv,host)
        return dict(**p,layers=0,eligible_count=1,min_layers=0,max_layers=0) if p['fit'] else None
    if not model.blocks:return None
    # One device, no tensor split or mid-turn movement; stream all whole suffixes.
    free=min(cap.os_free,cap.engine_free);per=(kv+len(model.blocks)-1)//len(model.blocks)
    best=None;count=0;lo=None;hi=None;weights=0
    for k,size in enumerate(reversed(model.blocks),1):
        weights+=size
        p=envelope(model,kv,host,weights,k*per,(len(model.blocks)-k)*per,free)
        if not p['fit']:continue
        count+=1;lo=k if lo is None else lo;hi=k
        p['layers']=k
        if best is None or (score(p),-k)>(score(best),-best['layers']):best=p
    if best is not None:best.update(eligible_count=count,min_layers=lo,max_layers=hi)
    return best


def propose(host,models,capabilities,*,prompt_tokens,output_tokens,context=None,threads=None,device='AUTO',allow_model_alternatives=False,fixture=False,now_ns=None):
    """Bound the roster and choose resources before any dispatch. No retry/fallback here."""
    need(now_ns is None or fixture is True,'HOLD_LIVE_CLOCK_OVERRIDE')
    now=time.monotonic_ns() if now_ns is None else now_ns
    need(type(fixture) is bool and type(allow_model_alternatives) is bool and host.valid(now,fixture),'HOLD_HOST_SNAPSHOT')
    need(type(models) is tuple and 1<=len(models)<=MAX_MODELS and all(type(m) is Model and m.valid() for m in models)
         and len({m.source_sha256 for m in models})==len(models) and len({m.role for m in models})==1,'HOLD_MODEL_ROSTER')
    need(type(capabilities) is tuple and len(capabilities)<=MAX_BACKENDS and all(type(c) is Capability for c in capabilities)
         and len({c.key() for c in capabilities})==len(capabilities),'HOLD_CAPABILITY_ROSTER')
    need(positive(prompt_tokens) and positive(output_tokens) and output_tokens<=2048 and device in ('AUTO','CPU','GPU')
         and (context is None or type(context) is int and context in CONTEXTS) and (threads is None or positive(threads)),'HOLD_WORKLOAD')
    rejected=[];eligible=[]
    for cap in capabilities:
        reason=cap.reason(host,now,fixture)
        if reason:rejected.append(dict(api=cap.api,device_sha256=cap.device_sha256,reason=reason));continue
        if device!='AUTO' and (device=='CPU')!=(cap.kind=='CPU'):continue
        eligible.append(cap)
    rows=[];chosen=None
    for mi,model in enumerate(models if allow_model_alternatives else models[:1]):
        for c,kv in sorted(model.kv):
            if (context is not None and c!=context) or c<prompt_tokens+output_tokens or output_tokens>c//2:continue
            local=[]
            for cap in eligible:
                if c not in cap.contexts:continue
                t=min(host.cores,cap.max_threads,8) if threads is None else threads
                if t>min(host.cores,cap.max_threads,8):continue
                p=candidate(model,cap,kv,host)
                if p is None:continue
                p.update(model_sha256=model.source_sha256,map_sha256=model.map_sha256,runtime_sha256=cap.runtime_sha256,
                         capability_witness_sha256=cap.witness_sha256,host_sha256=cap.host_sha256,volume_sha256=cap.volume_sha256,work_volume_sha256=cap.work_volume_sha256,
                         api=cap.api,device_sha256=cap.device_sha256,kind=cap.kind,context=c,threads=t,model_index=mi,scope='PLAN_ONLY')
                local.append(p);rows.append(p)
            if local and chosen is None:
                # Preserve owner model preference and smallest sufficient context; deterministic tie CPU first.
                chosen=min(local,key=lambda p:(-score(p),p['kind']!='CPU',p['api'],p['device_sha256'] or '',p['runtime_sha256'],p['layers']))
                break
        if chosen is not None:break
    return dict(status='PLAN_ONLY' if chosen else 'HOLD_NO_FEASIBLE_VERIFIED_CAPABILITY',fixture=fixture,
                selected=chosen,candidates=rows,rejected=rejected,model_alternative_selected=bool(chosen and chosen['model_index']>0),
                authority=False,real_dispatches=0,performance='NOT_MEASURED',ranking='MAXIMIN_RESOURCE_HEADROOM_NOT_SPEED',
                fallback='PRE_DISPATCH_EXPLICIT_POLICY_ONLY',physical_qualification='NOT_RUN')


def propose_c17(host,*,requested_array_bytes,fixture=False,now_ns=None):
    """Explicit C17 CPU streaming resource profile, never an A24 capability.
    Existing conservative host floors; bounded original array estimate only.
    No allocation, model admission, process/RSS enforcement or implicit fallback.
    """
    from neural_memory import ad
    need(now_ns is None or fixture is True,'HOLD_LIVE_CLOCK_OVERRIDE')
    now=time.monotonic_ns() if now_ns is None else now_ns
    need(type(fixture) is bool and type(host) is Host and host.valid(now,fixture),'HOLD_HOST_SNAPSHOT')
    need(type(requested_array_bytes) is int and ad.MIN_BUDGET<=requested_array_bytes<=ad.MAX_BUDGET,'HOLD_C17_ARRAY_CAP')
    m,floors=margins(host.budget(),True)
    allowance=CPU_WORKSPACE+STARTUP_CUSHION
    residual=min(m['ram'],m['commit'])-allowance
    chosen=min(requested_array_bytes,residual)
    fit=(chosen>=ad.MIN_BUDGET and host.storage>=floors['storage']+RUNTIME_EXPANSION)
    selected=None
    if fit:
        selected=dict(profile='C17_CPU_STREAMING_ARRAY_ESTIMATE',api='CPU',kind='CPU',
                      cpu_sha256=host.cpu_sha256,volume_sha256=host.volume_sha256,
                      work_volume_sha256=host.work_volume_sha256,sample_ns=host.sample_ns,
                      array_budget_bytes=chosen,requested_array_bytes=requested_array_bytes,
                      available_after_floors=m,floors=floors,host_budget_observed={k:getattr(host,k) for k in ('ram_total','ram','commit','storage')},
                      workspace_allowance_bytes=CPU_WORKSPACE,startup_cushion_bytes=STARTUP_CUSHION,
                      model_resident_bytes='OPAQUE',kv_dtype='FP32',process_cap='NOT_ENFORCED',
                      placement='C17_DEMAND_FILE_TO_CPU',threads='NOT_CONTROLLED_BY_PLANNER')
    return dict(status='PLAN_ONLY' if fit else 'HOLD_C17_HOST_RESERVE',selected=selected,
                fixture=fixture,authority=False,real_dispatches=0,performance='NOT_MEASURED',
                physical_qualification='NOT_RUN',fallback='NONE')


def capture_host(model_folder,work_folder):
    """Use actual original host discovery and OS sample. Fail if identity/commit is unknown."""
    sys.path.insert(0,str(ANN));sys.path.insert(0,str(RACA))
    try:
        import hardware_discovery as hd
        from cog004_resources import sample
        a=hd.discover(model_folder);b=hd.discover(work_folder)
        # Slow static discovery is not charged to mutable sample freshness. Recheck exact
        # volume identities before the bounded native memory observation.
        if a['os']['system']=='Windows':
            need(digest(a['volume_sha256']) and digest(b['volume_sha256'])
                 and hd.windows_volume(Path(model_folder).resolve(strict=True))==a['volume_sha256']
                 and hd.windows_volume(Path(work_folder).resolve(strict=True))==b['volume_sha256'],'HOLD_VOLUME_CHANGED')
        begin=time.monotonic_ns();os_budget=sample(work_folder)
        if a['os']['system']=='Windows':
            import real_model_probe as real
            os_budget.update(real.host_memory())
        need(a['cpu_hardware_sha256']==b['cpu_hardware_sha256'] and digest(a['cpu_hardware_sha256']),'HOLD_CPU_HOST_IDENTITY')
        gpu=a['hardware_sha256'] if a['hardware_sha256']==b['hardware_sha256'] else None
        counts=[v for v in (a['cpu']['logical_cpus'],a['cpu']['process_cpus']) if positive(v)]
        need(bool(counts) and time.monotonic_ns()-begin<=MAX_AGE_NS,'HOLD_HOST_OBSERVATION_WINDOW')
        h=Host(a['cpu_hardware_sha256'],gpu,a['volume_sha256'],os_budget.get('ram_total'),os_budget.get('ram'),
               os_budget.get('commit'),os_budget.get('storage'),min(counts),time.monotonic_ns(),'OS_OBSERVED',b['volume_sha256'])
        need(h.valid(time.monotonic_ns(),False),'HOLD_HOST_RESOURCE_OR_VOLUME');return h
    finally:sys.path.pop(0);sys.path.pop(0)


def scan(folder):
    """Existing portable metadata discovery + exact OS budget; no model/runtime load."""
    sys.path.insert(0,str(ANN))
    sys.path.insert(0,str(RACA))
    try:
        import hardware_discovery as hd
        from cog004_resources import sample
        obs=hd.discover(folder);budget=sample(folder)
        if obs['os']['system']=='Windows':
            import real_model_probe as real
            try:budget.update(real.host_memory())
            except (OSError,ValueError,AttributeError):pass
        cpu=obs['cpu'];gpu=obs['accelerators']
        # Never turn OS inventory into a backend capability or a GPU memory budget.
        return dict(status='METADATA_ONLY',system=obs['os']['system'],architecture=cpu['architecture'],logical_cpus=cpu['logical_cpus'],
                    process_cpus=cpu['process_cpus'],ram_total=budget.get('ram_total'),ram_available=budget.get('ram'),
                    commit_available=budget.get('commit'),storage_free=budget.get('storage'),storage_medium=obs['storage']['medium'],
                    identity_presence=obs['identity_presence'],platform_device_count=None if gpu['platform_devices'] is None else len(gpu['platform_devices']),
                    nvidia_device_count=None if gpu['nvidia_metadata'] is None else len(gpu['nvidia_metadata']),
                    api_capabilities=gpu['api_capabilities'],backend_capability_count=0,admission='HOLD',authority=False,real_dispatches=0)
    finally:sys.path.pop(0);sys.path.pop(0)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--folder',type=Path,required=True);a=p.parse_args()
    print('G15R_SCAN '+json.dumps(scan(a.folder),sort_keys=True),flush=True)
