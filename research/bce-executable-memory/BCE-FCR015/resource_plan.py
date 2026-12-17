"""C21 estimates; reuse C17 Governor, not a second neural memory policy."""
from dataclasses import dataclass, asdict
from conversion_contracts import natural,check
import adaptive_decoder as ad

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
    @property
    def eligible(self):return not self.reasons

def estimate(probe,*,prompt_tokens,output_limit,array_budget,available_ram,reserve_ram,available_disk,reserve_disk,additional_disk,header_bytes):
    check(type(prompt_tokens) is int and 1<=prompt_tokens<=probe.context and type(output_limit) is int and 1<=output_limit<=512,'LIMIT_EXCEEDED')
    check(all(natural(x) for x in (reserve_ram,reserve_disk,additional_disk,header_bytes,array_budget)),'INVALID_RESOURCE')
    check(all(x is None or natural(x) for x in (available_ram,available_disk)),'INVALID_RESOURCE')
    horizon=min(probe.context,prompt_tokens+output_limit-1)
    g=ad.Governor(array_budget,None,'cpu')
    g.plan(probe,horizon)
    full=kv_bytes(probe.layers,probe.context,probe.kv,probe.hd)
    # Existing C20 host allowance, plus bounded header copies and C17 array envelope.
    ram=max(128*MIB,4*header_bytes)+g.envelope
    reasons=[]
    if full>32*MIB:reasons.append('LIMIT_EXCEEDED: full KV')
    if available_ram is None:reasons.append('RESOURCE_UNKNOWN: RAM')
    elif available_ram<ram+reserve_ram:reasons.append('LIMIT_EXCEEDED: RAM')
    if available_disk is None:reasons.append('RESOURCE_UNKNOWN: disk')
    elif available_disk<additional_disk+reserve_disk:reasons.append('DISK_LOW')
    return ResourcePlan(probe.context,horizon,g.kv_bytes,full,g.envelope,g.cache_limit,available_ram,reserve_ram,ram,available_disk,reserve_disk,additional_disk,tuple(reasons))
