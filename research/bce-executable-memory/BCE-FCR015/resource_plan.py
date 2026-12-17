"""C21 estimates; reuse C17 Governor, not a second neural memory policy."""
from dataclasses import dataclass, asdict
from conversion_contracts import natural,check
import adaptive_decoder as ad
import brain_container as bc

MIB=1024**2
def kv_bytes(layers,horizon,heads,dim,element=4):
    check(all(natural(x) and x>0 for x in (layers,horizon,heads,dim,element)),'INVALID_GEOMETRY')
    return 2*layers*horizon*heads*dim*element

@dataclass(frozen=True)
class ResourcePlan:
    context:int
    horizon:int
    kv_bytes:int
    model_full_kv_bytes:int
    estimated_array_bytes:int
    cache_budget_bytes:int
    available_ram_bytes:int|None
    reserve_ram_bytes:int
    additional_ram_bytes:int
    available_disk_bytes:int|None
    reserve_disk_bytes:int
    additional_disk_bytes:int
    reasons:tuple
    scope:str='REFERENCE_REQUEST_ESTIMATE_NOT_RSS_CAP'
    prompt_tokens:int=1
    output_limit:int=1
    phase_ram_bytes:tuple=()
    context_full:bool=False
    device:str='cpu'
    measurement_source:str='HOST_AVAILABLE_AT_ADMISSION'
    already_allocated_disk_bytes:int=0
    admission_phase:str='preflight'
    activation_bytes:int=0
    tile_bytes:int=0
    prefetch_bytes:int=0
    @property
    def ram_margin_bytes(self):return None if self.available_ram_bytes is None else self.available_ram_bytes-self.reserve_ram_bytes-self.additional_ram_bytes
    @property
    def disk_margin_bytes(self):return None if self.available_disk_bytes is None else self.available_disk_bytes-self.reserve_disk_bytes-self.additional_disk_bytes
    @property
    def eligible(self):return not self.reasons

def estimate(probe,*,prompt_tokens,output_limit,array_budget,available_ram,reserve_ram,available_disk,reserve_disk,additional_disk,header_bytes,operation='convert',already_allocated_disk=0,phase='preflight'):
    check(type(prompt_tokens) is int and 1<=prompt_tokens<=probe.context and type(output_limit) is int and 1<=output_limit<=512,'LIMIT_EXCEEDED')
    check(operation in ('convert','run') and phase in ('preflight','allocation') and (phase!='allocation' or operation=='run') and all(natural(x) for x in (reserve_ram,reserve_disk,additional_disk,header_bytes,array_budget,already_allocated_disk)),'INVALID_RESOURCE')
    check(all(x is None or natural(x) for x in (available_ram,available_disk)),'INVALID_RESOURCE')
    horizon=min(probe.context,prompt_tokens+output_limit-1)
    g=ad.Governor(array_budget,None,'cpu')
    g.plan(probe,horizon)
    full=kv_bytes(probe.layers,probe.context,probe.kv,probe.hd)
    # Existing C20 host allowance, plus bounded header copies and C17 array envelope.
    # Phase estimates include retained schema plus bounded integrity/manifest buffers.
    schema=max(128*MIB,4*header_bytes)
    integrity=schema+4*32*MIB+8*MIB+bc.AUTH_MAX_BYTES
    phases=(('inspect',schema+4*MIB),('integrity',integrity),('runtime',schema+g.envelope+bc.AUTH_MAX_BYTES))
    if operation=='convert':phases+=(('copy_publish',integrity+8*MIB),)
    ram=g.envelope if phase=='allocation' else max(v for _,v in phases)
    reasons=[]
    if full>32*MIB:reasons.append('LIMIT_EXCEEDED: full KV')
    if available_ram is None:reasons.append('RESOURCE_UNKNOWN: RAM')
    elif available_ram<ram+reserve_ram:reasons.append(f'LIMIT_EXCEEDED: RAM requires {ram+reserve_ram} bytes incl reserve; available {available_ram}')
    if available_disk is None and (additional_disk or reserve_disk):reasons.append('RESOURCE_UNKNOWN: disk')
    elif available_disk is not None and available_disk<additional_disk+reserve_disk:reasons.append(f'DISK_LOW: requires {additional_disk+reserve_disk} bytes incl reserve; available {available_disk}')
    return ResourcePlan(probe.context,horizon,g.kv_bytes,full,g.envelope,g.cache_limit,available_ram,reserve_ram,ram,available_disk,reserve_disk,additional_disk,tuple(reasons),'REFERENCE_REQUEST_ESTIMATE_NOT_RSS_CAP' if operation=='convert' else 'EXACT_REQUEST_ESTIMATE_NOT_RSS_CAP',prompt_tokens,output_limit,phases,prompt_tokens==probe.context,'cpu','HOST_AVAILABLE_AT_ADMISSION',already_allocated_disk,phase,g.activation_reserve,g.tile_reserve,g.slab_limit)
