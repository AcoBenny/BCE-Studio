"""C21 typed operation context and conservative allowlisted shareable receipts."""
import contextvars, functools, inspect, math, time, uuid, hashlib, sys
from pathlib import Path
from conversion_contracts import sha,key

RUNTIME='C21-B-1'
OPS={'activate','inspect','prepare','convert','archive','validate','load','recover','run','confirm_rights','revoke_rights'}
DIGESTS={'sha256','source_sha256','brain_sha256','manifest_sha256','source_id','inventory_id','plan_id','profile_digest','technical_id','runtime_digest','operation_id','parent_operation_id','request_id','compatibility_digest','rights_evidence_digest','adapter_digest','adapter_binding'}
COUNTS={'revision','generation','bytes','source_bytes','tensor_count','context','vocabulary','reused_bytes','horizon','kv_bytes','model_full_kv_bytes','estimated_array_bytes','cache_budget_bytes','available_ram_bytes','reserve_ram_bytes','additional_ram_bytes','available_disk_bytes','reserve_disk_bytes','additional_disk_bytes','wall_seconds','cpu_seconds','required_headroom_bytes','selected_count','emitted_count','special_stop_count','evaluated_count','kv_positions','unemitted_byte_count','terminal_selection_count','byte_fallback_count','prompt_tokens','output_limit','already_allocated_disk_bytes','activation_bytes','tile_bytes','prefetch_bytes','full_scans','source_hash_bytes','integrity_read_bytes','whole_hash_bytes','payload_hash_bytes','manifest_read_bytes','metadata_read_bytes','metadata_requested_bytes','tensor_read_bytes','tensor_requested_bytes','authenticated_pages','auth_index_bytes','copy_read_bytes','resume_read_bytes','copy_write_bytes','volume_probe_bytes','leases','reused_leases'}
STATES={'ACTIVATED_EXPERIMENTAL','TEST','INSPECTED','PREPARED','CONTAINER_PASS','DECODER_SCHEMA_PASS','LOADED_EXPERIMENTAL','STRUCTURAL_ONLY','RECOVERED_PUBLISHED','CANCELLED','REFUSED','PAUSED','FAILED','REPORT_EXPORTED','EXPERIMENTAL_ONLY','NOT_QUALIFIED','HOLD','NOT_RUN','SCHEMA_PASS','UNSUPPORTED_FEATURE','EXPERIMENTAL_GENERATION','GENERATION_REFUSED','CONFLICT','UNKNOWN'}
CODES={'SOURCE_CHANGED','UNSUPPORTED_FEATURE','LIMIT_EXCEEDED','RESOURCE_UNKNOWN','DISK_LOW','DESTINATION_BUSY','RESUME_MISMATCH','INTEGRITY_FAILED','INVALID_FORMAT','INVALID_REQUEST','INTERNAL_ERROR','CONFLICT','PAUSED','CANCELLED','OK','NOT_EXECUTABLE','RIGHTS_REQUIRED'}
ENUMS={'status':STATES,'observation_state':{'PENDING','VERIFIED','REFUSED'},'rights_scope':{'LOCAL_CONVERT_ONLY'},'rights_status':{'LOCAL_RIGHTS_CONFIRMED','RIGHTS_CONFIRMATION_REQUIRED','RIGHTS_UNAVAILABLE','RIGHTS_STORE_INVALID'},'route':{'C17','C19','NEURAL_C17','EXACT_NEURAL_REUSE','CONFLICT','UNKNOWN','CANCELLED'},'architecture':{'llama'},'decoder_status':{'SCHEMA_PASS','UNSUPPORTED_FEATURE'},'neural':{'EXPERIMENTAL_ONLY','NOT_QUALIFIED'},'semantic':{'HOLD'},'scope':{'STRUCTURAL_ONLY','REFERENCE_REQUEST_ESTIMATE_NOT_RSS_CAP','EXACT_REQUEST_ESTIMATE_NOT_RSS_CAP','NOT_REAL_MODEL_QUALIFIED'},'operation':OPS,'runtime':{RUNTIME,'C21-A-1','C21-A-2'},'reason_code':CODES,'stop_reason':{'CANCELLED','TOKEN_LIMIT','CONTEXT_LIMIT','EOS','UNSUPPORTED_SPECIAL','UNSUPPORTED_PIECE'},'evidence':{'SCHEMA_ONLY_NOT_REAL_MODEL_QUALIFIED','LOCAL_OPERATION_NOT_INDEPENDENT'},'phase':{'terminal'},'measurement_source':{'HOST_AVAILABLE_AT_ADMISSION'},'device':{'cpu'},'admission_phase':{'preflight','allocation'}}
COUNTS.update({'total_ns','process_cpu_ns','unclassified_ns','registry_open_ns','registry_transaction_ns','registry_selection_ns','registry_index_ns','journal_append_ns','journal_commit_ns','brain_integrity_ns','brain_preflight_ns','neural_text_ns','finite_program_ns','finite_oracle_ns','registry_opens','selection_checks','index_lookups','index_row_hits','index_row_misses','exact_misses','journal_append_attempts','journal_committed_events','neural_text_calls','finite_program_calls','finite_oracle_calls','exact_hits','neural_calls_avoided'})
ENUMS.update({'cost_scope':{'INTERNAL_EXPLORATORY_NOT_23A'},'route_policy':{'C17_DIRECT','C19_EXACT_OPT_IN','C19_PRIVATE_DIRECT','C19_AUDIT_DIRECT','C19_ACTIVATION','FINITE_EXPERIMENTAL','INVALID_POLICY'},'workload_kind':{'TEXT','FINITE'},'cache_state':{'UNKNOWN'},'cost_boundary':{'SERVICE_BODY','REGISTRY_CALL_ONLY'}})
BRANCHES={'hybrid_cost','inspection','conversion','validation','resource_plan','resource_preflight','product_resources','result','receipt','allocation_plan','custody'}
_CTX=contextvars.ContextVar('c21_operation',default=None)

def redact(v,depth=0):
    if type(v) is not dict or depth>6:return {}
    out={}
    for k,x in v.items():
        if k in DIGESTS and sha(x):out[k]=x
        elif k in COUNTS and type(x) in (int,float) and 0<=x<=2**63-1 and math.isfinite(x):out[k]=x
        elif k in ENUMS and type(x) is str and x in ENUMS[k]:out[k]=x
        elif k in BRANCHES and type(x) is dict:out[k]=redact(x,depth+1)
        elif k=='truth' and x is None:out[k]=None
        elif k in ('provisional','persisted') and type(x) is bool:out[k]=x
        elif k in ('selected_count','emitted_count','special_stop_count','evaluated_count','kv_positions') and x is None:out[k]=None
        elif k in ('available_ram_bytes','available_disk_bytes','plan_id','runtime_digest','source_sha256','brain_sha256','profile_digest','parent_operation_id') and x is None:out[k]=None
    return out

@functools.lru_cache(maxsize=1)
def runtime_digest():
    if getattr(sys,'frozen',False):return None # packaging must supply verified build provenance in 21B8/R2
    names=('operation_report.py','studio_product.py','studio_rights.py','conversion_contracts.py','model_inventory.py','model_plan.py','resource_plan.py','brain_container.py','brain_session.py','gguf_inspector.py','llama_decoder.py','adaptive_decoder.py','neural_generation.py','hybrid_engine.py','registry_validation.py','hybrid_cost.py')
    try:
        import numpy
        return key([sys.version,numpy.__version__,*[hashlib.sha256((Path(__file__).parent/n).read_bytes()).hexdigest() for n in names]])
    except OSError:return None

def check_profile(config):
    state=_CTX.get()
    if state is not None and state.get('profile_digest') is not None and key(config)!=state['profile_digest']:raise ValueError('INVALID_REQUEST: profile changed')
    return config

def update(**fields):
    state=_CTX.get()
    if state is not None:state.update(fields)

def code(exc):
    if type(exc).__name__=='Paused':return 'PAUSED'
    s=str(exc).lower()
    for prefix in CODES:
        if s.startswith(prefix.lower()):return prefix
    for terms,c in [(('checkpoint','staging'),'RESUME_MISMATCH'),(('source changed','source checksum changed'),'SOURCE_CHANGED'),(('checksum','tamper','integrity'),'INTEGRITY_FAILED'),(('destination','aliases'),'DESTINATION_BUSY'),(('disk space','disk reserve'),'DISK_LOW'),(('unobservable','unknown ram'),'RESOURCE_UNKNOWN'),(('budget','reserve','context','limit'),'LIMIT_EXCEEDED'),(('unsupported','decoder not supported'),'UNSUPPORTED_FEATURE'),(('gguf','tensor','format'),'INVALID_FORMAT')]:
        if any(t in s for t in terms):return c
    return 'INVALID_REQUEST' if isinstance(exc,(ValueError,TypeError,KeyError)) else 'INTERNAL_ERROR'

def finish(state,status,reason,start):
    state.update(status=status,reason_code=reason,phase='terminal',wall_seconds=time.perf_counter()-start)
    # Technical identity excludes local prompt digest, private profile name, operation IDs and duration.
    state['technical_id']=key({k:state.get(k) for k in ('operation','source_sha256','brain_sha256','plan_id','runtime','runtime_digest','profile_digest','route','prompt_tokens','output_limit','request_id')})
    return dict(state)

def tracked(fn):
    sig=inspect.signature(fn)
    @functools.wraps(fn)
    def wrapped(*args,**kwargs):
        parent=kwargs.pop('parent_operation_id',None)
        if _CTX.get() is not None:return fn(*args,**kwargs)
        start=time.perf_counter();state=dict(operation=fn.__name__,operation_id=uuid.uuid4().hex+uuid.uuid4().hex,parent_operation_id=parent if sha(parent) else None,runtime=RUNTIME,runtime_digest=runtime_digest(),profile_digest=None,source_sha256=None,brain_sha256=None,plan_id=None,selected_count=None,emitted_count=None,special_stop_count=None,evidence='LOCAL_OPERATION_NOT_INDEPENDENT')
        if fn.__name__=='run':state.update(evaluated_count=None,kv_positions=None)
        token=_CTX.set(state)
        try:
            if parent is not None and not sha(parent):raise ValueError('INVALID_REQUEST: parent')
            b=sig.bind(*args,**kwargs);b.apply_defaults()
            a=b.arguments;p=a['p'];state['profile_digest']=key(p.config())
            state['profile_local']=p.name
            expected=a.get('expected')
            if sha(expected):state['brain_sha256' if fn.__name__ in ('validate','load','run','activate') else 'source_sha256']=expected
            if 'route' in a:state['route']=a['route']
            if 'limit' in a:state['output_limit']=a['limit']
            if type(a.get('prompt')) is str and len(a['prompt'])<=256:state['local_prompt_digest']=key(a['prompt']) # not shareable
            result=fn(*args,**kwargs)
            data=result.get('result',result);status=result.get('status',data.get('status','UNKNOWN'))
            if result.get('route') in ('UNKNOWN','CONFLICT','CANCELLED'):status=result['route']
            if type(data.get('selected_ids')) is list and type(data.get('generated_ids')) is list:
                selected=len(data['selected_ids']);emitted=len(data['generated_ids'])
                reason=data.get('stop_reason')
                if reason not in ENUMS['stop_reason']:raise ValueError('INVALID_REQUEST: result stop reason')
                state['stop_reason']=reason
                # Both current neural routes supply actual decoder position and prompt IDs.
                # Legacy receipt/test doubles missing this evidence stay unknown, never guessed.
                if 'kv_positions' in data:
                    evaluated=data['kv_positions'];prompt=data.get('prompt_ids');context=data.get('context_length')
                    if not (type(prompt) is list and type(context) is int and 1<=len(prompt)<=context<=512
                            and type(evaluated) is int and 0<=evaluated<=context
                            and len(prompt)+selected<=context
                            and (state.get('prompt_tokens') is None or state['prompt_tokens']==len(prompt))
                            and (state.get('output_limit') is None or selected<=state['output_limit'])):
                        raise ValueError('INVALID_REQUEST: evaluation denominator')
                    pcount=len(prompt)
                    if reason=='CANCELLED':
                        valid=evaluated in (pcount+selected-1,pcount+selected) if selected else evaluated<=pcount
                    elif selected:
                        valid=evaluated==pcount+selected-1
                    else:
                        valid=reason=='CONTEXT_LIMIT' and pcount==context and evaluated==0
                    if not valid:raise ValueError('INVALID_REQUEST: evaluation denominator')
                    # An exact registry reuse returns historical result positions, not
                    # current-request neural work. Validate history, report zero live KV.
                    live=0 if result.get('route')=='EXACT_NEURAL_REUSE' else evaluated
                    state.update(evaluated_count=live,kv_positions=live)
                if 'unemitted_byte_count' in data or 'terminal_selection_count' in data:
                    pending=data.get('unemitted_byte_count');terminal=data.get('terminal_selection_count')
                    if not (type(pending) is int and 0<=pending<=4 and type(terminal) is int and terminal in (0,1)
                        and (pending==0 or reason in ('UNSUPPORTED_PIECE','CANCELLED'))
                        and (reason not in ('EOS','UNSUPPORTED_SPECIAL') or (terminal==1 and pending==0))
                        and (reason not in ('TOKEN_LIMIT','CONTEXT_LIMIT','CANCELLED') or terminal==0)
                        and (reason!='UNSUPPORTED_PIECE' or pending+terminal>0)):
                        raise ValueError('INVALID_REQUEST: byte denominator')
                    state.update(unemitted_byte_count=pending,terminal_selection_count=terminal)
                else:
                    pending=0;terminal=int(reason in ('EOS','UNSUPPORTED_SPECIAL','UNSUPPORTED_PIECE'))
                if not (data['generated_ids']==data['selected_ids'][:emitted] and selected-emitted==pending+terminal):raise ValueError('INVALID_REQUEST: result denominator')
                state.update(selected_count=selected,emitted_count=emitted,special_stop_count=terminal)
            elif fn.__name__=='run' and status=='CANCELLED' and state['selected_count']==0:
                # The service explicitly confirmed cancellation before generation began.
                state.update(evaluated_count=0,kv_positions=0,stop_reason='CANCELLED')
            if fn.__name__ in ('convert','archive','prepare','recover','validate','load') and sha(result.get('sha256')):state['brain_sha256']=result['sha256']
            if result.get('route'):state['route']=result['route']
            for name in ('revision','generation'):
                if type(result.get(name)) is int:state[name]=result[name]
            reason='CANCELLED' if status=='CANCELLED' else 'CONFLICT' if status=='CONFLICT' else 'NOT_EXECUTABLE' if status=='UNKNOWN' else 'UNSUPPORTED_FEATURE' if status=='GENERATION_REFUSED' or result.get('decoder_status')=='UNSUPPORTED_FEATURE' or status=='STRUCTURAL_ONLY' else 'OK'
            return dict(result,receipt=finish(state,status,reason,start))
        except Exception as exc:
            reason=code(exc);status='PAUSED' if reason=='PAUSED' else 'FAILED' if reason=='INTERNAL_ERROR' else 'REFUSED'
            exc.receipt=finish(state,status,reason,start)
            raise
        finally:_CTX.reset(token)
    return wrapped
