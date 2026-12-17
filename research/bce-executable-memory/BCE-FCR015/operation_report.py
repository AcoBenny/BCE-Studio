"""C21 allowlist for shareable receipts, never copy arbitrary user text."""
import math
from conversion_contracts import sha
DIGESTS={'sha256','source_sha256','brain_sha256','manifest_sha256','source_id','inventory_id','plan_id','profile_digest','technical_id'}
COUNTS={'bytes','source_bytes','tensor_count','context','vocabulary','reused_bytes','horizon','kv_bytes','model_full_kv_bytes','estimated_array_bytes','cache_budget_bytes','available_ram_bytes','reserve_ram_bytes','additional_ram_bytes','available_disk_bytes','reserve_disk_bytes','additional_disk_bytes','wall_seconds','cpu_seconds','required_headroom_bytes','selected_count','emitted_count','special_stop_count'}
ENUMS={'status':{'TEST','INSPECTED','PREPARED','CONTAINER_PASS','DECODER_SCHEMA_PASS','LOADED_EXPERIMENTAL','STRUCTURAL_ONLY','RECOVERED_PUBLISHED','CANCELLED','REFUSED','PAUSED','REPORT_EXPORTED','EXPERIMENTAL_ONLY','NOT_QUALIFIED','HOLD','NOT_RUN','SCHEMA_PASS','UNSUPPORTED_FEATURE'},'route':{'C17','C19','NEURAL_C17','EXACT_NEURAL_REUSE'},'architecture':{'llama'},'decoder_status':{'SCHEMA_PASS','UNSUPPORTED_FEATURE'},'neural':{'EXPERIMENTAL_ONLY','NOT_QUALIFIED'},'semantic':{'HOLD'},'scope':{'STRUCTURAL_ONLY','REFERENCE_REQUEST_ESTIMATE_NOT_RSS_CAP'},'operation':{'inspect','prepare','convert','archive','validate','load','recover','run'},'runtime':{'C21-A-1'}}
BRANCHES={'inspection','conversion','validation','resource_plan','resource_preflight','product_resources','result','receipt'}
def redact(v,depth=0):
    if type(v) is not dict or depth>6:return {}
    out={}
    for k,x in v.items():
        if k in DIGESTS and sha(x):out[k]=x
        elif k in COUNTS and type(x) in (int,float) and 0<=x<=2**63-1 and math.isfinite(x):out[k]=x
        elif k in ENUMS and type(x) is str and x in ENUMS[k]:out[k]=x
        elif k in BRANCHES and type(x) is dict:out[k]=redact(x,depth+1)
        elif k=='truth' and x is None:out[k]=None
    return out
