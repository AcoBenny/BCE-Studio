"""G16.8R owner-opt-in resource-first cold ANN gateway, no original source edits.
G15R arithmetic is a reservation, not measured allocation or inference authority.
G15.1 observes the pinned CPU backend afresh per request; no GPU or silent retry.
"""
import argparse
from contextlib import contextmanager, ExitStack
from dataclasses import dataclass, replace
import hashlib
import os
from pathlib import Path
import re
import sys
import time
import types
import uuid

import harness_endpoint as cold
import backend_capability as backend
import universal_placement as placement
import atlas_detached_launcher as launch
import alpha_pilot as pilot
from backend_bridge import HeldFile

need=cold.need
ROLE_POLICY={"simple":"Rapid","medium":"Mediu","complex":"Complex"}
HEADROOM=16 # original native workload control-token reserve


def verify_sources():
    cold.verify_sources()
    for module,digest in EXTRA_PINS.items():
        path=cold.ROOT/'docs/nexus-x10/genesis'/(module+'.py')
        with path.open('rb') as f:need(hashlib.file_digest(f,'sha256').hexdigest()==digest,'HOLD_RESOURCE_SOURCE_REVISION')
        m=sys.modules.get(module)
        if m is not None:need(Path(m.__file__).resolve()==path.resolve(),'HOLD_RESOURCE_SOURCE_PATH')


@dataclass(frozen=True)
class Intent:
    role:str
    context:int
    threads:int
    prompt_ceiling:int
    output:int
    device:str
    selection:str

    def valid(self):
        return (self.role in cold.ROLES and type(self.context) is int and self.context in cold.PROFILES
                and type(self.threads) is int and 1<=self.threads<=8 and type(self.output) is int
                and 1<=self.output<=min(2048,(self.context or 4096)//2)
                and type(self.prompt_ceiling) is int and 0<self.prompt_ceiling<= (self.context or 4096)-self.output-HEADROOM
                and self.device in ('CPU','AUTO') and self.selection in ('EXPLICIT_ROLE','DECLARED_WORKLOAD_CLASS'))


def normalize(data):
    need(type(data) is dict,'HOLD_REQUEST')
    data=dict(data); need('bce_prompt_tokens_max' not in data or type(data['bce_prompt_tokens_max']) is int,'HOLD_PROMPT_BUDGET')
    need('bce_workload_class' not in data or type(data['bce_workload_class']) is str,'HOLD_WORKLOAD_CLASS')
    ceiling=data.pop('bce_prompt_tokens_max',None);device=data.pop('bce_device','AUTO')
    workload=data.pop('bce_workload_class',None); selection='EXPLICIT_ROLE'
    need(type(device) is str and device in ('AUTO','CPU','GPU'),'HOLD_DEVICE_POLICY')
    need(device!='GPU','HOLD_GPU_BACKEND_UNBOUND')
    if data.get('model')=='auto':
        need(type(workload) is str and workload in ROLE_POLICY,'HOLD_EXPLICIT_WORKLOAD_CLASS_REQUIRED')
        data['model']=ROLE_POLICY[workload];selection='DECLARED_WORKLOAD_CLASS'
    else:need(workload is None,'HOLD_AMBIGUOUS_ROLE_POLICY')
    if 'threads' not in data:data['threads']=1 # low-resource policy, not speed prediction
    body,usage=cold.normalize(data)
    context=body['context_tokens'];output=body['max_tokens']
    if ceiling is None:
        need(context!=0,'HOLD_EXPLICIT_PROMPT_BUDGET_REQUIRED')
        ceiling=context-output-HEADROOM
    intent=Intent(body['role'],context,body['threads'],ceiling,output,device,selection)
    need(intent.valid(),'HOLD_PROMPT_BUDGET')
    return dict(body,bce_plan=intent),usage


def bind_function(fn,**bindings):
    result=types.FunctionType(fn.__code__,dict(fn.__globals__,**bindings),fn.__name__,fn.__defaults__,fn.__closure__)
    result.__kwdefaults__=fn.__kwdefaults__
    return result


def select(host,model,cap,intent):
    need(type(intent) is Intent and intent.valid() and model.role==intent.role,'HOLD_ROLE_BINDING')
    # The input is an explicit maximum plus the original 16-token control reserve,
    # not a guessed tokenizer length. Original native tokenization later enforces it.
    result=placement.propose(host,(model,),(cap,),prompt_tokens=intent.prompt_ceiling+HEADROOM,
                             output_tokens=intent.output,context=intent.context or None,threads=intent.threads,
                             device='CPU',allow_model_alternatives=False)
    chosen=result['selected'];need(result['status']=='PLAN_ONLY' and type(chosen) is dict and result['authority'] is False
         and result['real_dispatches']==0 and chosen['model_index']==0 and chosen['kind']=='CPU'
         and chosen['api']=='CPU' and chosen['runtime_sha256']==backend.SERVER
         and chosen['layers']==0 and chosen['vr_need']==0 and not result['model_alternative_selected'],'HOLD_NO_FEASIBLE_VERIFIED_CAPABILITY')
    need(chosen['model_sha256']==model.source_sha256 and chosen['map_sha256']==model.map_sha256
         and chosen['host_sha256']==host.cpu_sha256 and chosen['volume_sha256']==host.volume_sha256
         and chosen['work_volume_sha256']==host.work_volume_sha256 and chosen['capability_witness_sha256']==cap.witness_sha256
         and chosen['threads']==intent.threads and (intent.context==0 or chosen['context']==intent.context)
         and chosen['context']>=intent.prompt_ceiling+intent.output+HEADROOM
         and type(chosen['cap_bytes']) is int and chosen['cap_bytes']>0 and chosen['cap_bytes']%placement.MIB==0,
         'HOLD_RESOURCE_PLAN_BINDING')
    return chosen


@contextmanager
def prepare(archive,model_path,work,intent,cancel,state):
    """Keep exact original file handles alive across capability witness AND dispatch."""
    need(backend._windows_x64(),'HOLD_PINNED_BUILD_HOST')
    need(type(intent) is Intent and intent.valid(),'HOLD_RESOURCE_INTENT')
    archive,model_path,work=(Path(p) for p in (archive,model_path,work))
    for path in (archive,model_path,work):cold.safe_chain(path)
    need(work.is_dir() and archive.is_file() and model_path.is_file(),'HOLD_RESOURCE_PATH')
    pilot.check_cancel(cancel)
    with ExitStack() as stack:
        def progress(_,__):pilot.check_cancel(cancel)
        runtime=stack.enter_context(HeldFile(archive,runtime_max_bytes=128*placement.MIB,progress=progress))
        need(runtime.sha256==backend.ARCHIVE,'HOLD_ARCHIVE_DIGEST')
        source=stack.enter_context(HeldFile(model_path,model=True,progress=progress))
        need(source.has_chat_template,'HOLD_MODEL_CHAT_TEMPLATE_MISSING')
        model=placement.model_from_held(source,intent.role)
        # Cheap explicit geometry/profile rejection before any native probe.
        need(any(c>=intent.prompt_ceiling+intent.output+HEADROOM and (intent.context==0 or c==intent.context)
                 and intent.output<=c//2 for c,_ in model.kv),'HOLD_MODEL_CONTEXT_BOUND')
        before=placement.capture_host(model_path.parent,work);backend._guard_budget(before)
        need(intent.threads<=min(before.cores,8),'HOLD_CPU_THREADS')
        pilot.check_cancel(cancel)
        state['probe_unconfirmed']=True
        began=time.perf_counter_ns()
        receipt=backend._probe_cpu(archive,work,min(before.cores,8))
        backend._check_witness(receipt,before)
        state['probe_unconfirmed']=False
        state['probe_ns']=time.perf_counter_ns()-began
        state['native_profiles']=len(receipt['profiles'])
        runtime.check(full=True);source.check(full=True)
        host=placement.capture_host(model_path.parent,work)
        need(backend._same_host(before,host),'HOLD_HOST_IDENTITY_CHANGED')
        backend._guard_budget(host);runtime.check();source.check();pilot.check_cancel(cancel)
        cap=backend._make_cpu(receipt,host)
        plan=select(host,model,cap,intent)
        state['plan']=dict(plan,runtime_archive_sha256=runtime.sha256,role=intent.role,selection=intent.selection,prompt_token_ceiling=intent.prompt_ceiling,
                           control_token_reserve=HEADROOM,output_token_ceiling=intent.output,
                           observed_prompt_tokens=None,authority=False,actual_allocator='NOT_MEASURED',
                           native_worker_released=True,profile_witness='MODEL_FREE_PARSER_ABI_ONLY',
                           host_ram_total=host.ram_total,host_ram_available=host.ram,host_commit_available=host.commit,
                           host_storage_free=host.storage,host_cpu_count=host.cores,probe_ns=state['probe_ns'],
                           native_profiles=state['native_profiles'],sample_ns=host.sample_ns)
        yield plan,source,runtime


class NativeFence:
    """Bind the original engine's actual model/host/template/token/POST to one plan."""
    def __init__(self,intent,plan,request,source,runtime):
        self.intent=intent;self.plan=plan;self.request=request;self.source=source;self.runtime=runtime
        self.template=None;self.tokens=None;self.endpoint=None;self.job=None;self.attempts=0
    def execution_model(self,held,*,product):
        model,scope=pilot.execution_model(held,product=product)
        need(product is True and held.sha256==self.plan['model_sha256'] and model.source_sha256==self.plan['model_sha256']
             and model.map_sha256==self.plan['map_sha256'],'HOLD_MODEL_PLAN_CHANGED')
        return model,scope
    def cpu_identity(self,host,work_host):
        hardware,volume=pilot.cpu_identity(host,work_host)
        need(hardware==self.plan['host_sha256'] and volume==self.plan['volume_sha256']
             and work_host['volume_sha256']==self.plan['work_volume_sha256'],'HOLD_HOST_PLAN_CHANGED')
        return hardware,volume
    def product_budget(self,model,host,context,cap_mib=None,*,geometry=None,layout=None):
        need(model.source_sha256==self.plan['model_sha256'] and model.map_sha256==self.plan['map_sha256']
             and layout is None and context==self.plan['context'] and cap_mib==self.plan['cap_bytes']//placement.MIB,'HOLD_BUDGET_PLAN_CHANGED')
        r=pilot.product_budget(model,host,context,cap_mib,geometry=geometry,layout=layout)
        need(r['fit'] and r['cap_bytes']==self.plan['cap_bytes'],'HOLD_LIVE_BUDGET_PLAN_CHANGED')
        return r
    def post(self,port,key,path,body,cancel,job,**kw):
        pilot.check_cancel(cancel)
        if self.endpoint is None:
            need(path=='/apply-template','HOLD_NATIVE_TEMPLATE_REQUIRED');self.endpoint=(port,key);self.job=job
        need(self.endpoint==(port,key) and job is self.job,'HOLD_NATIVE_ENDPOINT_CHANGED')
        if path=='/apply-template':
            need(self.template is None and self.tokens is None and body=={'messages':self.request.messages},'HOLD_NATIVE_TEMPLATE_BINDING')
            r=pilot.cancellable_post(port,key,path,body,cancel,job,**kw);self.template=r.get('prompt')
            need(type(self.template) is str and 0<len(self.template.encode('utf-8'))<=32768,'HOLD_NATIVE_TEMPLATE');return r
        if path=='/tokenize':
            need(self.template is not None and self.tokens is None and body=={'content':self.template,'add_special':True,'parse_special':True},'HOLD_NATIVE_TOKENIZER_BINDING')
            r=pilot.cancellable_post(port,key,path,body,cancel,job,**kw);ids=r.get('tokens')
            need(type(ids) is list and 0<len(ids)<=self.intent.prompt_ceiling and all(type(t) is int and 0<=t<2**31 for t in ids),'HOLD_NATIVE_PROMPT_CEILING')
            self.tokens=ids.copy();return r
        if path=='/completion':
            need(self.tokens is not None and self.attempts==0 and body==dict(prompt=self.tokens,n_predict=self.intent.output,temperature=0,seed=1,stream=self.request.stream,cache_prompt=False),'HOLD_NATIVE_COMPLETION_BINDING')
            # Original engine already rechecked full custody, live governor, Job and owner;
            # this extra fence checks the outer held descriptors and exact planned cap.
            self.source.check();self.runtime.check();pilot.check_cancel(cancel)
            need(job.limits().JobMemoryLimit==self.plan['cap_bytes'],'HOLD_JOB_PLAN_CHANGED')
            self.attempts+=1
            return pilot.cancellable_post(port,key,path,body,cancel,job,**kw)
        raise ValueError('HOLD_UNEXPECTED_NATIVE_POST')
    def run(self,archive,model,work,cancel,policy_dir,emit,phase,activity):
        # Same original cold engine code; bind only exact witnesses, never mutate globals.
        engine=bind_function(pilot._engine,execution_model=self.execution_model,cpu_identity=self.cpu_identity,
                             product_budget=self.product_budget,cancellable_post=self.post,SuspendedProcess=launch.detached_class(pilot.SuspendedProcess))
        g=engine(archive,model,work,persistent=False,authorize=True,cap_mib=self.plan['cap_bytes']//placement.MIB,
                 expected_model=self.plan['model_sha256'],request=self.request,cancel=cancel,policy_dir=policy_dir,
                 emit=emit,phase=phase,activity=activity)
        try:next(g)
        except StopIteration as end:return end.value
        finally:g.close()
        raise ValueError('HOLD_UNEXPECTED_RESIDENCY')
    def check_result(self,r):
        need(type(r) is dict,'HOLD_NATIVE_RESULT')
        if r.get('status')!='PILOT_COMPLETION_RELEASE_PASS':return
        c=r.get('completion',{});m=r.get('memory',{})
        need(type(c) is dict and type(m) is dict,'HOLD_NATIVE_RECEIPT_SHAPE')
        need(self.attempts==1 and self.tokens is not None and r.get('release')=='OWNED_JOB_EXIT'
             and type(r.get('real_dispatches')) is int and r['real_dispatches']==1 and r.get('neural_inference')=='COMPLETION_OBSERVED',
             'HOLD_NATIVE_DISPATCH_RECEIPT')
        need(r.get('role')==self.intent.role and r.get('context_tokens')==self.plan['context'],'HOLD_NATIVE_REQUEST_RECEIPT')
        need(r.get('model_sha256')==self.plan['model_sha256'] and r.get('map_sha256')==self.plan['map_sha256'],
             'HOLD_NATIVE_MODEL_RECEIPT')
        # Outer HeldFile is the ZIP; the original alpha_pilot receipt identifies
        # the independently pinned extracted llama-server.exe. Never conflate them.
        need(self.runtime.sha256==backend.ARCHIVE,'HOLD_NATIVE_ARCHIVE_RECEIPT')
        need(r.get('runtime_sha256')==self.plan.get('runtime_sha256')==backend.SERVER,'HOLD_NATIVE_EXECUTABLE_RECEIPT')
        need(r.get('hardware_sha256')==self.plan['host_sha256'] and r.get('volume_sha256')==self.plan['volume_sha256'],
             'HOLD_NATIVE_HOST_RECEIPT')
        need(r.get('cap_bytes')==self.plan['cap_bytes'] and r.get('resource_scope')=='ENFORCED_OS_JOB_CAP_NOT_ENGINE_ALLOCATOR'
             and m.get('job_limit_bytes')==self.plan['cap_bytes'] and m.get('active_processes')==1,'HOLD_NATIVE_RESOURCE_RECEIPT')
        need(r.get('chat_template')=='RUNTIME_APPLIED_NOT_PHYSICALLY_QUALIFIED','HOLD_NATIVE_TEMPLATE_RECEIPT')
        need(c.get('tokens_evaluated')==len(self.tokens) and type(c.get('tokens_predicted')) is int
             and 0<c['tokens_predicted']<=self.intent.output,'HOLD_NATIVE_TOKEN_RECEIPT')


# Only explicitly authored receipt codes may enter the newly exported plan diagnostic.
# Never export arbitrary exception text, paths, response bytes or credentials.
PLAN_RECEIPT_REASONS=frozenset((
    'HOLD_NATIVE_RESULT','HOLD_NATIVE_RECEIPT_SHAPE','HOLD_NATIVE_DISPATCH_RECEIPT',
    'HOLD_NATIVE_REQUEST_RECEIPT','HOLD_NATIVE_MODEL_RECEIPT','HOLD_NATIVE_ARCHIVE_RECEIPT',
    'HOLD_NATIVE_EXECUTABLE_RECEIPT','HOLD_NATIVE_HOST_RECEIPT','HOLD_NATIVE_RESOURCE_RECEIPT',
    'HOLD_NATIVE_TEMPLATE_RECEIPT','HOLD_NATIVE_TOKEN_RECEIPT','HOLD_RESOURCE_REQUEST_BINDING','HOLD_PLAN_STALE',
))


def plan_reason(r):
    if r.get('status')=='PILOT_COMPLETION_RELEASE_PASS':return None
    code=r.get('reason')
    return code if type(code) is str and code in PLAN_RECEIPT_REASONS else 'HOLD_RESOURCE_PLAN_UNCLASSIFIED'


class ResourceBridge:
    def __init__(self,intent):self.intent=intent
    def generate(self,archive,model,work_dir,*,request,cancel,policy_dir=None,emit=None,phase=None,activity=None):
        state={'probe_unconfirmed':False};fence=None;r=None;started=time.perf_counter_ns();engine_started=False
        try:
            need(request.role==self.intent.role and request.context_tokens==self.intent.context and request.threads==self.intent.threads
                 and request.output_tokens==self.intent.output and request.gpu is False and request.messages is not None,'HOLD_RESOURCE_REQUEST_BINDING')
            if activity:activity({'step':'RESOURCE_CAPABILITY_PROBE'})
            with prepare(archive,model,work_dir,self.intent,cancel,state) as (plan,source,runtime):
                # Explicit context: do not call original byte-length AUTO heuristic.
                selected=replace(request,context_tokens=plan['context'],threads=plan['threads']);selected.workload()
                need(0<=time.monotonic_ns()-state['plan']['sample_ns']<=placement.MAX_AGE_NS,'HOLD_PLAN_STALE')
                fence=NativeFence(self.intent,plan,selected,source,runtime)
                pilot.check_cancel(cancel);engine_started=True
                r=fence.run(archive,model,work_dir,cancel,policy_dir,emit,phase,activity)
                fence.check_result(r)
        except Exception as exc:
            # Unknown native/preflight exit never authorizes another dispatch.
            release=(r or {}).get('release') if type(r) is dict else None
            if release not in ('NOT_STARTED','OWNED_JOB_EXIT','OWNED_PROCESS_EXIT_UNASSIGNED'):
                release='HOLD_RELEASE_UNCONFIRMED' if state['probe_unconfirmed'] or engine_started else 'NOT_STARTED'
            dispatches=(r or {}).get('real_dispatches') if type(r) is dict else (None if engine_started else 0)
            r=dict(status='HOLD_RESOURCE_PLAN',reason=cold.reason(str(exc)),release=release,real_dispatches=dispatches)
        evidence=state.get('plan')
        if evidence is not None:
            evidence.update(observed_prompt_tokens=len(fence.tokens) if fence and fence.tokens is not None else None,
                            native_completion_attempts=fence.attempts if fence else 0,
                            elapsed_ns=time.perf_counter_ns()-started,release=r.get('release'),reason=plan_reason(r))
        diagnostics=r.setdefault('diagnostics',{})
        diagnostics['resource_plan']=evidence or dict(status='HOLD',authority=False,probe_release='UNKNOWN' if state['probe_unconfirmed'] else 'NO_UNCONFIRMED_PROBE',reason=plan_reason(r))
        return r


class Controller(cold.Controller):
    def generate(self,body):
        with self.lock:
            if self.busy() or self.closing or self.quarantined:return dict(status='HOLD_CONTROLLER_OCCUPIED',real_dispatches=0)
            try:
                data=dict(body);intent=data.pop('bce_plan')
                need(type(intent) is Intent and intent.valid() and data.get('persistent') is False and data.get('device')=='CPU'
                     and (data.get('role'),data.get('context_tokens'),data.get('threads'),data.get('max_tokens'))==
                         (intent.role,intent.context,intent.threads,intent.output),'HOLD_RESOURCE_INTENT')
            except (ValueError,TypeError,KeyError):return dict(status='HOLD_RESOURCE_INTENT',real_dispatches=0)
            self.bridge=ResourceBridge(intent)
            return super().generate(data)


class Server(cold.Server):
    def __init__(self,controller,token,port=0):
        super().__init__(controller,token,port);self.RequestHandlerClass=Handler;self.last=None
    def capabilities(self):
        r=super().capabilities();r.update(schema='BCE-GENESIS-G16.8R-1',scope='EXPERIMENTAL_RESOURCE_FIRST_COLD',
            auto_role='EXPLICIT_WORKLOAD_CLASS_ONLY',role_policy=ROLE_POLICY,device='CPU',gpu='HOLD_BACKEND_UNBOUND',
            auto_device='CPU_ONLY_WITNESSED_PROVIDER_NO_FALLBACK',context_auto='EXPLICIT_PROMPT_TOKEN_CEILING_REQUIRED',
            threads_default=1,planning='FRESH_G15R_G15_1_PRE_DISPATCH',plan_authority=False,economics='NOT_MEASURED',
            persistent=False,prefix_kv=False)
        return r
    def start(self,body,request_id):
        with self.gate:
            lease,hold=super().start(body,request_id)
            if lease is not None:self.last=(request_id,lease.task)
            return lease,hold
    def plan_status(self,rid):
        with self.gate:
            need(self.last is not None and self.last[0]==rid,'HOLD_PLAN_REQUEST_ID')
            row=self.controller.snapshot(self.last[1]);need(row.get('id')==self.last[1],'HOLD_TASK_CHANGED')
            return dict(status=row.get('status'),role=row.get('role'),release=row.get('release'),real_dispatches=row.get('real_dispatches'),
                        plan=row.get('diagnostics',{}).get('resource_plan'),authority=False)


class Handler(cold.Handler):
    def do_GET(self):
        if self.path!='/v1/bce/plan':return super().do_GET()
        if not self.permitted():return
        try:
            need(self.header('Transfer-Encoding') is None and self.header('Content-Length') in (None,'0'),'HOLD_BODY')
            rid=self.header('X-BCE-Request-ID');need(type(rid) is str and cold.HEX.fullmatch(rid),'HOLD_REQUEST_ID')
            self.reply(200,self.server.plan_status(rid))
        except (ValueError,TypeError,KeyError):self.error(409,'HOLD_PLAN_REQUEST_ID')
    def do_POST(self):
        if self.path!='/v1/chat/completions':return super().do_POST()
        if not self.permitted():return
        try:
            body,include_usage=normalize(self.body())
            rid=self.header('X-BCE-Request-ID')
            if rid is None:rid=uuid.uuid4().hex
            need(cold.HEX.fullmatch(rid),'HOLD_REQUEST_ID')
        except (ValueError,TypeError,UnicodeError,OSError,RecursionError) as exc:
            self.error(400,cold.reason(str(exc),'HOLD_BODY'));return
        try:lease,hold=self.server.start(body,rid)
        except (ValueError,OSError,KeyError,TypeError) as exc:self.error(409,cold.reason(str(exc)),rid);return
        if hold:self.error(409,hold,rid);return
        self.turn(lease,body['stream'],include_usage)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--settings',type=Path,required=True);p.add_argument('--workspace',type=Path,required=True)
    p.add_argument('--port',type=int,default=8767);p.add_argument('--experimental',action='store_true',required=True)
    args=p.parse_args(argv);token=os.environ.pop('BCE_HARNESS_TOKEN',None)
    if os.name!='nt':print('HOLD_WINDOWS_NATIVE_REQUIRED',file=sys.stderr);return 2
    c=s=None
    try:
        verify_sources();need(type(token) is str and cold.TOKEN.fullmatch(token),'HOLD_AUTH_TOKEN')
        cold.safe_chain(args.settings);cold.safe_chain(args.workspace)
        need(args.settings.is_file() and args.workspace.parent.is_dir(),'HOLD_OWNER_PATH')
        args.workspace.mkdir(mode=0o700,exist_ok=False);cold.safe_chain(args.workspace)
        c=Controller(cold.Settings(args.settings),workspace=args.workspace);s=Server(c,token,args.port)
        print('BCE RESOURCE HARNESS READY '+s.origin,flush=True);s.serve_forever()
    except KeyboardInterrupt:pass
    except Exception as exc:print(cold.reason(str(exc),'HOLD_STARTUP'),file=sys.stderr);return 2
    finally:
        if c is not None:c.close()
        if s is not None:s.server_close()
    return 0


EXTRA_PINS={'atlas_adapter': 'adf37016746b88202ba62df40b5456a9a674c9c0a91cb390ee020edb7056b967',
 'atlas_detached_launcher': 'bf75631b186507d11a10374a800bec3258694cab00263c2365242c57cb323b77',
 'atlas_diagnostic': '012f0ead5a3cbaa4504bc26f330d3bab2f3967a6dbd7c2bea08b3cdf53e0f1ae',
 'atlas_dynamic': 'c102c90cb3f28b01ea73555482ba0ba377c7f841b12ed327fa8e29a72376c799',
 'atlas_job_membership': 'd386891aebb60e5ef8ecbe9eca1718c057bf1ca025099a2a56d48085e0bfe33a',
 'atlas_real_probe': 'c3891c7ea855c3134117d75d762810edb81d5be8888386e932bd64e3aec2358d',
 'backend_capability': 'd33d5049e19476d4a7e2d44df2111aaee9abcf10b8986a95e6c15ac6831d6241',
 'harness_endpoint': '8694944050248e4cf83e200a5f314b9b28ac4193be81c79fa2ddea1e1e64b203',
 'universal_placement': 'a2a40b082dd393654eeec03698131682b9f7d5ab352dbc304569f2493b48a9cd'}
if __name__=='__main__':raise SystemExit(main())
