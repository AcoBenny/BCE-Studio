"""Bounded Windows CPU engine. Cold pilot and opt-in persistent product path."""
import argparse
import ctypes as C
from ctypes import wintypes as W
from datetime import datetime, timezone
import http.client
import json
import os
from pathlib import Path
import platform
import re
import secrets
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import threading
from dataclasses import dataclass, replace

import backend_bridge as bridge
import ggml_native_probe as native
import gpu_offload as vk
import hardware_discovery as hd
import hardware_governor as h
import local_preflight as export
import navigator as n
import pilot_qualification as pilot
import policy_memory as pm
import product_chat as chat
import product_observations as observations
import real_model_probe as real

SCHEMA = "BCE-ANN-ALPHA-PILOT-1"
ROUTE = "Rapid-CPU"
SCOPE = "llama.cpp-b13667-Windows-CPU-job-bounded-pilot-v1"
OPAQUE_SCOPE = "llama.cpp-b13667-Windows-CPU-job-opaque-v2"
PROMPT = "2 + 2 ="
WORK = h.Workload(h.identity(["alpha-pilot-v1", PROMPT]), 32, 4)
ERR = (ValueError, OSError, TypeError, KeyError, RuntimeError, http.client.HTTPException)


def job_cap(model, host, cap_mib=None):
    """Cold process cap, not an estimate of actual engine allocation."""
    margin, _ = h.margins(host, True)
    desired = ((2 * model.file_bytes + 512 * h.MIB + h.MIB - 1) // h.MIB) * h.MIB if cap_mib is None else cap_mib * h.MIB
    h.require(h.integer(desired) and desired >= model.file_bytes + 64*h.MIB
              and all(h.integer(margin[k]) and margin[k] >= desired for k in ("ram","commit")),
              "HOLD_COLD_JOB_HEADROOM")
    return desired


PRODUCT_SCOPE="llama.cpp-b13667-Windows-CPU-job-product-v3/"
CONTEXT_PROFILES=(256,512,1024,2048,4096)
# Additional pre-launch fluctuation cushion, not a reduction of OS reserves.
STARTUP_CUSHION=256*h.MIB


def kv_bytes(geometry, context):
    """Pinned b13667 CPU, one sequence, default FP16 keys and values.
    Full context for all layers, including shared/sliding layers (no savings assumed).
    """
    if not geometry or geometry.get("arch") not in ("llama","qwen2","qwen2moe","qwen3","qwen3moe","gemma4"):
        return None
    def positive(n):
        return type(n) is int and n > 0
    layers = geometry.get("block_count")
    if not positive(layers) or layers > 512:
        return None
    def heads(key):
        v = geometry.get("attention."+key)
        return v if isinstance(v,tuple) else (v,)*layers
    q, kv = heads("head_count"), heads("head_count_kv")
    if len(q)!=layers or len(kv)!=layers or any(
            not positive(n) or not positive(k) or k>n or n%k for n,k in zip(q,kv)):
        return None
    width = geometry.get("embedding_length")
    if not positive(width):
        return None
    implicit = width//q[0] if len(set(q))==1 and width%q[0]==0 else None
    if geometry["arch"]=="gemma4":
        implicit = None  # Gemma head dimensions need not equal embedding / heads
    key = geometry.get("attention.key_length",implicit)
    value = geometry.get("attention.value_length",implicit)
    if not positive(key) or not positive(value):
        return None
    if geometry["arch"]=="gemma4":
        sk,sv = geometry.get("attention.key_length_swa"),geometry.get("attention.value_length_swa")
        if not positive(sk) or not positive(sv) or sk!=sv or key!=value:
            return None
        key,value = max(key,sk),max(value,sv)
    # Reserve the widest layer even when KV heads vary. All admitted contexts
    # are multiples of 256. Keep byte counts exactly representable in UI JSON.
    estimate = context * layers * max(kv) * (key+value) * 2
    h.require(estimate < 2**52,"HOLD_KV_SIZE")
    return estimate


def product_budget(model, host, context, cap_mib=None, *, geometry=None, layout=None):
    """Trial ceiling bounded by current OS headroom, never an allocator measurement."""
    h.require(type(context) is int and context in CONTEXT_PROFILES,"HOLD_CONTEXT_PROFILE")
    margin,floors=h.margins(host,True)
    kv=kv_bytes(geometry,context)
    extra=(context-real.CONTEXT)*h.MIB if kv is None else kv
    allowance=512*h.MIB+extra
    resident=model.file_bytes
    if layout:
        resident-=layout["weight_bytes"]
        extra=layout["kv_cpu_bytes"]
        allowance=vk.STAGING+512*h.MIB+extra
    minimum=((resident+allowance+h.MIB-1)//h.MIB)*h.MIB
    desired=((2*resident+allowance+h.MIB-1)//h.MIB)*h.MIB
    available=min((margin[k] if h.integer(margin[k]) else 0) for k in ("ram","commit"))
    trial_available=max(0,available-STARTUP_CUSHION)
    cap=(min(desired,trial_available)//h.MIB)*h.MIB if cap_mib is None else cap_mib*h.MIB
    return dict(cap_bytes=cap,minimum_bytes=minimum,preferred_bytes=desired,
                backend="LLAMA_CPP_B13667_VULKAN" if layout else "LLAMA_CPP_B13667_CPU",
                layout=layout,staging_bytes=vk.STAGING if layout else 0,architecture=(geometry or {}).get("arch"),
                estimate_kind="LEGACY_UNKNOWN_GEOMETRY" if kv is None else "FULL_CONTEXT_F16_ENVELOPE",
                estimated_kv_bytes=kv,context_tokens=context,model_file_bytes=model.file_bytes,
                runtime_reserve_bytes=512*h.MIB,context_reserve_bytes=extra,
                ram_available_bytes=host.get("ram"),commit_available_bytes=host.get("commit"),
                ram_floor_bytes=floors["ram"],commit_floor_bytes=floors["commit"],
                fit=minimum<=cap<=trial_available,startup_cushion_bytes=STARTUP_CUSHION,
                available_after_floors_bytes=available,allocator_estimate="NOT_MEASURED")


def resolve_profile(request, model, train, host, cap_mib=None, *, geometry=None, gpu=False):
    """Choose one context before launch; bytes are a conservative input hint,
    not a tokenizer. The runtime still tokenizes and enforces the exact bound.
    No truncation, hidden re-load or retry after admission.
    """
    if request.context_tokens:
        return request
    declared=train if h.integer(train) and train>0 else real.CONTEXT
    content=request.messages or [{"content":request.prompt}]
    hint=sum(len(m["content"].encode("utf-8"))+32 for m in content)+16
    candidates=[c for c in CONTEXT_PROFILES if c<=declared and
                request.output_tokens<=min(2048,c//2) and c>=hint+request.output_tokens]
    h.require(bool(candidates),"HOLD_CONTEXT_AUTO_BOUND")
    for context in candidates:
        if gpu or product_budget(model,host,context,cap_mib,geometry=geometry)["fit"]:
            return replace(request,context_tokens=context)
    raise ValueError("HOLD_COLD_JOB_HEADROOM")


def cpu_identity(host, work_host):
    """Opaque CPU execution is scoped to real host & actual resolved volumes."""
    hardware=host.get("cpu_hardware_sha256")
    h.require(h.digest(hardware) and hardware==work_host.get("cpu_hardware_sha256"),"HOLD_CPU_HOST_IDENTITY")
    volume=host.get("volume_sha256")
    h.require(h.digest(volume),"HOLD_MODEL_VOLUME_IDENTITY")
    h.require(h.digest(work_host.get("volume_sha256")),"HOLD_WORK_VOLUME_IDENTITY")
    return hardware,volume


def product_flags(context, threads):
    flags=list(real.LOAD_FLAGS)
    flags[flags.index("--ctx-size")+1]=str(context)
    flags[flags.index("--threads")+1]=str(threads)
    return flags


def bounded_route(model, hardware, volume, cap, sample, *, role="Rapid", work=WORK, scope=SCOPE):
    """Exact single CPU route for this *explicitly authorized, enforced* pilot."""
    h.require(h.digest(hardware) and h.digest(volume), "HOLD_HOST_IDENTITY")
    return h.Route(name=role+"-CPU", role=role, model=model, runtime_sha256=real.SERVER_SHA,
                   hardware_sha256=hardware, volume_sha256=volume, scope=scope,
                   workload=work, device="CPU", schedule=tuple((node,"CPU") for node in model.operators),
                   need=(cap,cap,0,0), resident=(model.file_bytes,0,model.file_bytes),
                   io_policy="RESIDENT", cache_bytes=0, prefetch_bytes=0,
                   compute_ms=None, verify_ms=None, moves=(), admitted=True, sample=sample)


def execution_model(source, *, product=False):
    """Opaque native CPU admission is independent of tensor-level optimization.
    Never fabricate structural operators or admit shards. Full identity is mandatory.
    """
    mapping=source.model_map
    if mapping["topology_status"]=="STRUCTURAL_TEMPLATE" or not product:
        return h.Model.from_map(mapping),SCOPE
    body=dict(mapping);key=body.pop("map_sha256")
    h.require(mapping["fingerprint_status"]=="FULL_SHA256" and h.digest(key)
              and h.identity(body)==key and h.digest(mapping["source_sha256"])
              and mapping["shard_count"]==1 and not source.has_split_metadata
              and h.integer(mapping["file_bytes"]) and mapping["file_bytes"]>0,
              "HOLD_OPAQUE_MODEL_IDENTITY")
    # This single stage means the owned backend computes the entire model, not an operator map.
    return h.Model(mapping["source_sha256"],key,mapping["file_bytes"],("owned_native_full_model",)),OPAQUE_SCOPE


def select_plan(governor, role="Rapid", work=WORK):
    # Same Navigator selection contract; there is one real path and no fallback.
    route=role+"-CPU"
    role=n.select_request("manual",role=role,route=route)
    return governor.reserve(mode="manual",workload=work,role=role,route_name=route)


def assert_guard(job, cap):
    lim=job.limits()
    flags=lim.BasicLimitInformation.LimitFlags
    h.require(lim.JobMemoryLimit==cap and lim.ProcessMemoryLimit==cap
              and lim.BasicLimitInformation.ActiveProcessLimit==1
              and flags & (0x2000|0x100|0x200|0x8) == (0x2000|0x100|0x200|0x8),
              "HOLD_JOB_GUARD")


class SuspendedProcess:
    """Windows-only owned process: assignment occurs before first primary-thread instruction."""
    def __init__(self, cmd, folder, env, log=None):
        import _winapi
        import msvcrt
        self.api=_winapi
        self.process=self.thread=None
        self.pid=None
        with open(os.devnull,"rb") as fin, open(log or os.devnull,"xb" if log else "wb") as fout:
            ih,oh=msvcrt.get_osfhandle(fin.fileno()),msvcrt.get_osfhandle(fout.fileno())
            startup=subprocess.STARTUPINFO()
            startup.dwFlags |= subprocess.STARTF_USESTDHANDLES
            startup.hStdInput, startup.hStdOutput, startup.hStdError=ih,oh,oh
            startup.lpAttributeList={"handle_list":[ih,oh]}
            os.set_handle_inheritable(ih,True)
            try:
                os.set_handle_inheritable(oh,True)
                try:
                    self.process,self.thread,self.pid,_=_winapi.CreateProcess(
                        str(cmd[0]),subprocess.list2cmdline(cmd),None,None,True,
                        0x4|0x08000000|0x00000400,env,str(folder),startup)
                finally:
                    os.set_handle_inheritable(oh,False)
            finally:
                os.set_handle_inheritable(ih,False)

    def alive(self):
        return self.api.WaitForSingleObject(self.process,0)==258

    def resume(self):
        function=real.win_api(C.WinDLL("kernel32",use_last_error=True),"ResumeThread",[W.HANDLE],W.DWORD)
        h.require(function(self.thread)==1,"HOLD_RESUME_THREAD")

    def terminate(self):
        if self.alive():
            self.api.TerminateProcess(self.process,1)

    def wait(self):
        h.require(self.api.WaitForSingleObject(self.process,10000)==0,"HOLD_OWNED_PROCESS_EXIT")
        return self.api.GetExitCodeProcess(self.process)

    def close(self):
        for handle in (self.thread,self.process):
            if handle is not None:
                self.api.CloseHandle(handle)
        self.thread=self.process=None


def listener_is_owned(port,pid):
    """Read-only Windows IPv4 TCP owner table. No unrelated process control."""
    query=real.win_api(C.WinDLL("iphlpapi",use_last_error=True),"GetExtendedTcpTable",
        [C.c_void_p,C.POINTER(W.DWORD),W.BOOL,W.ULONG,W.ULONG,W.ULONG],W.DWORD)
    length=W.DWORD(0)
    if query(None,C.byref(length),False,2,3,0)!=122 or not 4<=length.value<=2*h.MIB:
        return False
    buffer=C.create_string_buffer(length.value)
    if query(buffer,C.byref(length),False,2,3,0)!=0:
        return False
    raw=buffer.raw[:length.value]
    if len(raw)<4:
        return False
    count=struct.unpack_from("<I",raw)[0]
    if 4+24*count>len(raw):
        return False
    rows=[]
    for offset in range(4,4+24*count,24):
        state,address,local_port,_,_,owner=struct.unpack_from("<6I",raw,offset)
        if state==2 and socket.ntohs(local_port&0xffff)==port:
            rows.append((address,owner))
    return rows==[(int.from_bytes(socket.inet_aton("127.0.0.1"),"little"),pid)]


def local_post(port,key,path,body):
    """One bounded localhost POST, no redirects, retries, or external network."""
    h.require(path in ("/tokenize","/completion","/apply-template") and type(port) is int and 0<port<=65535,
              "HOLD_POST_SCOPE")
    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=60)
    try:
        conn.request("POST",path,body=json.dumps(body).encode(),
                     headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
        response=conn.getresponse()
        data=response.read(real.MAX_REPLY+1)
        h.require(len(data)<=real.MAX_REPLY,"HOLD_RESPONSE_SIZE")
        return real.json_reply(response.status,data)
    finally:
        conn.close()


def validate_completion(reply, work=WORK):
    text=reply.get("content")
    generated=reply.get("tokens_predicted")
    evaluated=reply.get("tokens_evaluated")
    h.require(type(text) is str and 0<len(text)<=max(4096,work.output_tokens*32) and text.strip()
              and h.integer(generated) and 0<generated<=work.output_tokens
              and h.integer(evaluated) and 0<evaluated<=work.prompt_tokens
              and reply.get("stop") is True,"HOLD_COMPLETION_CONTRACT")
    finish={"limit":"length","eos":"stop","word":"stop"}.get(reply.get("stop_type"))
    result=dict(response=text,tokens_predicted=generated,tokens_evaluated=evaluated,finish_reason=finish)
    # Display only an explicitly provided public summary, never reconstruct reasoning
    # or infer it from special tokens. The pinned native endpoint may not provide it.
    summary=reply.get("reasoning_summary")
    if type(summary) is str and 0<len(summary.encode("utf-8"))<=8192 and summary.strip():
        result["reasoning_summary"]=summary
    return result


def sample_host(folder, hardware, volume, medium, scope=SCOPE):
    sample=real.host_memory()
    sample.update(at=time.monotonic(),storage=shutil.disk_usage(folder).free,
                  scope=scope,hardware_sha256=hardware,volume_sha256=volume,
                  storage_medium=medium,origin="OS_JOB_PILOT_NOT_ENGINE_ALLOCATOR")
    return sample


def remaining_fit(sample, observed, cap):
    margin,floors=h.margins(sample,True)
    h.require(observed["active_processes"]==1 and observed["job_limit_bytes"]==cap
              and 0<observed["private_bytes"]<=cap
              and 0<observed["peak_job_commit_bytes"]<=cap,
              "HOLD_LIVE_JOB_ACCOUNTING")
    # Remaining upper-bound private commit, not a forecast of allocator requirements.
    left=cap-observed["private_bytes"]
    h.require(all(h.integer(margin[k]) and h.integer(sample.get(k))
                  and sample[k]>=floors[k] and margin[k]>=left for k in ("ram","commit")),
              "HOLD_LIVE_JOB_HEADROOM")


def lookup_policy(plan, store, hardware, volume, sample, *, cpu_only=False):
    """Use existing measured strategy key; no synthetic/equivalence claim or promotion."""
    key=pm.binding(plan,"MEASURED")[2]
    result=dict(strategy_sha256=key,status="HOLD_NO_PRIVATE_SSD_SCOPE",writes=0,authority=False,storage_verified=False)
    if store is not None:
        try:
            host=hd.discover(store)
            result["medium"]=host["storage"]["medium"]
            result["identity_present"]=h.digest(host.get("volume_sha256"))
            if (host.get("cpu_hardware_sha256" if cpu_only else "hardware_sha256")==hardware and host["volume_sha256"]==volume
                    and host["storage"]["medium"]=="SSD"):
                result["storage_verified"]=True
                memory=pm.PolicyMemory(store,volume)
                entry=memory.lookup(plan,"MEASURED",sample())
                result["status"]=entry["status"]
                result["history"]=observations.baseline(store,dict(plan,strategy_sha256=key))
        except ERR:
            result["status"]="HOLD_POLICY_LOOKUP"
    return result


@dataclass(frozen=True)
class CompletionRequest:
    prompt: str
    role: str = "Rapid"
    output_tokens: int = 64
    messages: list | None = None
    stream: bool = False
    context_tokens: int = 256
    threads: int = 2
    gpu: bool = False

    def workload(self):
        h.require(type(self.gpu) is bool,"HOLD_DEVICE_SELECTION")
        h.require(type(self.context_tokens) is int and self.context_tokens in (0,*CONTEXT_PROFILES)
                  and type(self.threads) is int and 1<=self.threads<=8,"HOLD_CONTEXT_PROFILE")
        h.require(type(self.prompt) is str and bool(self.prompt.strip())
                  and len(self.prompt.encode("utf-8")) <= 12000
                  and self.role in h.ROLES and type(self.output_tokens) is int
                  and 1 <= self.output_tokens <= min(2048,(self.context_tokens or 4096)//2), "HOLD_REQUEST_BOUND")
        h.require(type(self.stream) is bool,"HOLD_STREAM_REQUEST")
        if self.messages is not None:
            validated=chat.messages(self.messages)
            h.require(validated[-1]["content"]==self.prompt,"HOLD_CHAT_BINDING")
        # Leave explicit context headroom for special/control tokens.
        bound = (self.context_tokens or 4096) - self.output_tokens - 16
        h.require(bound > 0, "HOLD_CONTEXT_BOUND")
        return h.Workload(h.identity(["alpha-product-vulkan-v1" if self.gpu else "alpha-product-v4-kv",self.prompt if self.messages is None else self.messages,self.output_tokens,self.context_tokens,self.threads]),
                          bound, self.output_tokens)


def check_cancel(cancel):
    h.require(cancel is None or not cancel.is_set(), "HOLD_CANCELLED")


def cancellable_post(port, key, path, body, cancel, job, *, emit=None, tick=None):
    """Stop only the already-assigned owned Job, not an external server.
    Join the monitor before closing handles; HTTP still has its bounded timeout.
    """
    check_cancel(cancel)
    def call():
        if emit is None:return local_post(port,key,path,body)
        h.require(path=="/completion","HOLD_POST_SCOPE")
        conn=http.client.HTTPConnection("127.0.0.1",port,timeout=60)
        try:
            conn.request("POST",path,body=json.dumps(body).encode(),headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
            return chat.stream_completion(conn.getresponse(),emit,lambda:cancel is not None and cancel.is_set(),time.monotonic()+120,max_chars=max(4096,body.get("n_predict",0)*32))
        finally:conn.close()
    if cancel is None and tick is None:
        return call()
    done=threading.Event()
    def monitor():
        last=0
        while not done.wait(.1):
            if cancel is not None and cancel.is_set():
                job.kill(job.handle,1)
                return
            if tick is not None and time.monotonic()-last>=1:
                last=time.monotonic();tick()
    watcher=threading.Thread(target=monitor)
    watcher.start()
    try:
        result=call()
        check_cancel(cancel)
        return result
    finally:
        done.set()
        watcher.join()


def run_pilot(archive, model_path, work_dir, *, authorize=False, cap_mib=None,
              policy_dir=None, request=None, cancel=None, emit=None, phase=None, activity=None):
    """Cold-only route. Return only after cleanup, as in Alpha 2.3."""
    engine = _engine(archive, model_path, work_dir, authorize=authorize, cap_mib=cap_mib,
                     policy_dir=policy_dir, request=request, cancel=cancel, emit=emit,
                     phase=phase, activity=activity, persistent=False)
    try:
        next(engine)
    except StopIteration as end:
        return end.value
    engine.close()
    raise RuntimeError("HOLD_UNEXPECTED_RESIDENCY")


def _engine(archive, model_path, work_dir, *, persistent, authorize=False, cap_mib=None,
            policy_dir=None, request=None, cancel=None, emit=None, phase=None, activity=None, expected_model=None):
    """One owned Job. Only the persistent controller may suspend between turns."""
    turn_start = time.monotonic()
    receipt=dict(schema=SCHEMA,status="HOLD_NOT_RUN",provider="LLAMA_CPP_B13667_CPU",
                 role="Rapid",roster="ONE_MODEL_RAPID_ONLY",selection="MANUAL",origin="LOCAL_OWNER_PILOT",requests_inference=0,
                 real_dispatches=0,neural_inference="NOT_RUN",authority=False,release="NOT_STARTED",
                 policy_writes=0,model_downloads=0)
    job=proc=governor=plan=None
    assigned=False
    released=False
    def progress(value):
        receipt["phase"]=value
        if phase is not None:phase(value)
    def event(**data):
        if activity is not None:activity(data)
    def hashing(stage,done,total):
        check_cancel(cancel)
        now=time.monotonic()
        if done==0 or done==total or now-hash_last.get(stage,0)>=.25:
            hash_last[stage]=now
            event(step=stage,bytes_done=done,bytes_total=total)
    hash_last={}
    def job_activity():
        if activity is not None:
            try: event(process=job.sample())
            except ERR: pass  # observation only, never admission
    def revalidate(stage):
        result=governor.revalidate_active(plan,work)
        diag=receipt.setdefault("diagnostics",{})
        diag["revalidation"]={"stage":stage,"status":result["status"],"reason":result.get("reason")}
        event(step=stage,diagnostics=diag.copy())
        h.require(result["status"]=="ACTIVE_FIT_ONLY","HOLD_GOVERNOR_REVALIDATION")
    try:
        h.require(authorize is True,"HOLD_EXPLICIT_INFERENCE_AUTHORIZATION")
        h.require(request is None or type(request) is CompletionRequest, "HOLD_REQUEST_TYPE")
        use_gpu=request is not None and request.gpu
        gpu=layout=None
        if use_gpu:
            receipt.update(provider="LLAMA_CPP_B13667_VULKAN")
        work=WORK if request is None else request.workload()
        prompt=PROMPT if request is None else request.prompt
        role="Rapid" if request is None else request.role
        if request is not None:
            receipt.update(role=role,roster="ONE_SELECTED_ROLE",origin="LOCAL_OWNER_PRODUCT")
        progress("VERIFYING")
        check_cancel(cancel)
        h.require(platform.system()=="Windows" and pilot.ARCH.get(platform.machine().lower())=="x86_64",
                  "HOLD_PINNED_WINDOWS_CPU_ADAPTER")
        h.require(cap_mib is None or (type(cap_mib) is int and 0<cap_mib<=2**40),"HOLD_CAP")
        work_dir=Path(work_dir)
        h.require(work_dir.is_dir() and not work_dir.is_symlink()
                  and not getattr(work_dir,"is_junction",lambda:False)(),"HOLD_WORK_DIRECTORY")
        h.require(shutil.disk_usage(work_dir).free >= native.MAX_EXPANDED+256*h.MIB,"HOLD_WORK_STORAGE")
        # No new archive acquisition, no model copy. Temporary extracted verified runtime only.
        with tempfile.TemporaryDirectory(prefix="bce-ann-alpha-",dir=work_dir) as scratch:
            event(step="ENGINE_ARCHIVE")
            folder=native.extract_verified(archive,Path(scratch)/"runtime",**({"vulkan":True} if use_gpu else {}))
            check_cancel(cancel)
            cache=Path(scratch)/"cache";cache.mkdir()
            server=folder/"llama-server.exe"
            with bridge.HeldFile(model_path,model=True,progress=lambda done,total:hashing("MODEL_SHA256",done,total)) as source, bridge.HeldFile(
                    server,runtime_max_bytes=bridge.gg.MAX_FILE,progress=lambda done,total:hashing("ENGINE_SHA256",done,total)) as runtime:
                h.require(expected_model is None or source.sha256==expected_model,"HOLD_DIAGNOSTIC_MODEL_CHANGED")
                h.require(runtime.sha256==real.SERVER_SHA,"HOLD_PINNED_RUNTIME_DIGEST")
                header=pilot.native_header(runtime.stream,runtime.initial[2])
                h.require(pilot.native_match(header,"Windows",platform.machine())
                          and header["kind"]=="EXECUTABLE","HOLD_RUNTIME_HEADER")
                mapping=source.model_map
                receipt["model_map"]={"architecture":mapping["architecture"],"topology_status":mapping["topology_status"],"tensor_count":len(mapping["tensors"]),"macro_nodes":len(mapping["macro"]),"map_sha256":mapping["map_sha256"],"optimization":"HOLD_NO_OPERATOR_CONTROL"}
                model,scope=execution_model(source,product=request is not None)
                receipt["model_map"]["execution_scope"]="OPAQUE_NATIVE_FULL_MODEL" if scope==OPAQUE_SCOPE else "STRUCTURAL_FULL_MODEL"
                if request is not None and request.messages is not None:
                    h.require(source.has_chat_template,"HOLD_MODEL_CHAT_TEMPLATE_MISSING")
                progress("ADMISSION")
                event(step="HOST_IDENTITY")
                host=hd.discover(source.path.parent)
                # Reuse actual OS-only GPU telemetry already observed; avoid extra polling
                # that could contend with admission, no GPU performance claim.
                event(gpu_os=[{"name":g["name"],"vram_total":g["vram_total"],"vram_free":g["vram_free"]}
                              for g in host.get("accelerators",{}).get("nvidia_metadata") or []])
                medium=host["storage"]["medium"]
                if request is None:
                    hardware,volume=host["hardware_sha256"],host["volume_sha256"]
                    h.require(h.digest(hardware) and h.digest(volume) and medium in ("SSD","HDD"),
                              "HOLD_HOST_OR_VOLUME_IDENTITY")
                    sample=lambda:sample_host(source.path.parent,hardware,volume,medium,scope)
                    cap=job_cap(model,sample(),cap_mib)
                else:
                    work_host=hd.discover(work_dir)
                    receipt["diagnostics"]={"model_identity":host.get("identity_presence",{}),
                                            "work_identity":work_host.get("identity_presence",{}),
                                            "model_medium":medium,"work_medium":work_host["storage"]["medium"]}
                    hardware,volume=cpu_identity(host,work_host)
                    # Unknown declared context cannot enlarge the legacy envelope.
                    train=source.context_train
                    geometry=source.kv_geometry
                    if use_gpu:
                        progress("GPU_PROBE")
                        gpu=vk.identify(server,real.environment(cache))
                        hardware=h.identity([hardware,gpu["identity"],gpu["device"],native.VULKAN_SHA])
                    if not request.context_tokens:
                        host_memory=real.host_memory()
                        # Diagnostic of the smallest profile before selection.
                        if not gpu:receipt["diagnostics"]["budget"]=product_budget(model,host_memory,real.CONTEXT,cap_mib,geometry=geometry)
                        request=resolve_profile(request,model,train,host_memory,cap_mib,geometry=geometry,gpu=use_gpu)
                        work=request.workload()
                    h.require(request.context_tokens<=real.CONTEXT or
                              (h.integer(train) and request.context_tokens<=train),
                              "HOLD_MODEL_CONTEXT_UNVERIFIED")
                    h.require(request.threads<= (host["cpu"].get("logical_cpus") or 0),"HOLD_CPU_THREADS")
                    scope=PRODUCT_SCOPE+str(request.context_tokens)+"/"+str(request.threads)+"/"+work_host["volume_sha256"]
                    if gpu:
                        scope="b13667-vulkan/"+h.identity([scope,hardware])
                        layout=vk.placement(mapping,geometry,kv_bytes(geometry,request.context_tokens),
                                            min(gpu["engine_free"],vk.live(gpu)))
                    def sample():
                        # Recheck native identities across actual paths and working disk reserve.
                        for path,metadata in ((source.path.parent,host),(work_dir,work_host)):
                            if metadata["storage"].get("identity_source")=="WINDOWS_NATIVE_GUID_SERIAL":
                                h.require(hd.windows_volume(path)==metadata["volume_sha256"],"HOLD_VOLUME_CHANGED")
                        h.require(shutil.disk_usage(work_dir).free>=256*h.MIB,"HOLD_WORK_STORAGE")
                        if gpu:
                            free=vk.live(gpu)
                        current=sample_host(source.path.parent,hardware,volume,medium,scope)
                        if gpu:
                            current.update(vram=min(free,gpu["engine_free"]),vram_total=gpu["total"],
                                           vram_memory_kind="DEDICATED",gpu_scope="ACTUAL_ENGINE_BUDGET")
                            receipt["diagnostics"]["gpu_free_os_bytes"]=free
                        diag=receipt["diagnostics"]
                        diag["latest_fit"]={k:current.get(k) for k in ("ram","ram_total","commit","storage")}
                        return current
                    budget=product_budget(model,sample(),request.context_tokens,cap_mib,geometry=geometry,layout=layout)
                    receipt["diagnostics"]["budget"]=budget
                    receipt["context_tokens"]=request.context_tokens
                    receipt["max_tokens"]=request.output_tokens
                    h.require(budget["fit"],"HOLD_COLD_JOB_HEADROOM")
                    cap=budget["cap_bytes"]
                check_cancel(cancel)
                job=real.WinJob(cap)
                try:
                    assert_guard(job,cap)
                    h.require(job.active()==0,"HOLD_JOB_NOT_EMPTY")
                    route=(vk.route(model,hardware,volume,cap,sample,role,work,scope,layout) if gpu else
                           bounded_route(model,hardware,volume,cap,sample,role=role,work=work,scope=scope))
                    governor=h.Governor({role:route.model},(route,),hardware,partial=True)
                    plan=(governor.reserve(mode="manual",role=role,route_name=route.name,workload=work)
                          if gpu else select_plan(governor,role,work))
                    receipt.setdefault("diagnostics",{})["reservation"]={k:plan[k] for k in ("status","reason","rejected") if k in plan}
                    h.require(plan["status"]=="RESERVED_PLAN_ONLY","HOLD_GOVERNOR_RESERVATION")
                    receipt.update(model_sha256=model.source_sha256,map_sha256=model.map_sha256,
                                   runtime_sha256=runtime.sha256,hardware_sha256=hardware,
                                   volume_sha256=volume,cap_bytes=cap,policy=lookup_policy(plan,policy_dir,hardware,volume,sample,cpu_only=request is not None),
                                   resource_scope="ENFORCED_OS_JOB_CAP_NOT_ENGINE_ALLOCATOR",
                                   strategy_sha256=pm.binding(plan,"MEASURED")[2])
                    source.check();runtime.check()
                    revalidate("BEFORE_PROCESS")
                    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
                        sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
                    key=secrets.token_urlsafe(32)
                    alias="bce-alpha-"+secrets.token_hex(12)
                    cmd=[str(server),"--model",str(source.path),"--alias",alias,"--host","127.0.0.1",
                         "--port",str(port),"--api-key",key,*(real.LOAD_FLAGS if request is None else product_flags(request.context_tokens,request.threads))]
                    if gpu:
                        vk.verify_dll(folder)
                        log=Path(scratch)/"startup.log"
                        cmd=vk.flags(cmd,gpu,layout)
                        proc=SuspendedProcess(cmd,folder,real.environment(cache),log=log)
                    else:
                        proc=SuspendedProcess(cmd,folder,real.environment(cache))
                    receipt["release"]="HOLD_RELEASE_UNCONFIRMED"
                    job.assign(proc.pid);assigned=True
                    assert_guard(job,cap)
                    h.require(job.active()==1,"HOLD_JOB_ASSIGNMENT")
                    # Held files and fresh cold fit before resuming the process.
                    source.check();runtime.check()
                    revalidate("BEFORE_RESUME")
                    check_cancel(cancel)
                    progress("LOADING")
                    start=time.monotonic();proc.resume()
                    deadline=start+90
                    last_observation=0
                    while True:
                        check_cancel(cancel)
                        if time.monotonic()-last_observation>=1:
                            last_observation=time.monotonic();job_activity()
                        h.require(proc.alive(),"HOLD_MODEL_PROCESS_EXIT")
                        h.require(time.monotonic()<deadline,"HOLD_MODEL_READY_TIMEOUT")
                        if not listener_is_owned(port,proc.pid):
                            time.sleep(.2);continue
                        try:
                            code,data=real.get(port,key,"/health")
                        except (OSError,http.client.HTTPException):
                            time.sleep(.2);continue
                        if code==503:
                            time.sleep(.2);continue
                        h.require(real.json_reply(code,data).get("status")=="ok","HOLD_MODEL_HEALTH")
                        break
                    receipt["load_ms"]=round((time.monotonic()-start)*1000)
                    if gpu:
                        proof=vk.witness(log,gpu,layout)
                        receipt["resource_scope"]="WINDOWS_JOB_HOST_ONLY_VRAM_OBSERVED"
                    loaded_threads = request.threads if persistent else None
                    turn = 1
                    while True:
                        if gpu:
                            receipt["diagnostics"]["offload"]=proof
                            vk.verify_dll(folder)
                        if persistent:
                            check_cancel(cancel)
                            assert_guard(job,cap)
                            remaining_fit(sample(),job.sample(),cap)
                            h.require(proc.alive() and listener_is_owned(port,proc.pid),"HOLD_LISTENER_OWNER")
                            h.require(real.json_reply(*real.get(port,key,"/health")).get("status")=="ok","HOLD_MODEL_HEALTH")
                        h.require(listener_is_owned(port,proc.pid),"HOLD_LISTENER_OWNER")
                        loaded=real.loaded_model(real.json_reply(*real.get(port,key,"/v1/models")),alias)
                        if request is not None and request.context_tokens>real.CONTEXT:
                            h.require(h.integer(loaded.get("n_ctx_train")) and loaded["n_ctx_train"]>=request.context_tokens,"HOLD_RUNTIME_CONTEXT_UNVERIFIED")
                        progress("TOKENIZING")
                        witness=pilot.process_witness(proc.pid,runtime)
                        h.require(witness["status"]=="PROCESS_IMAGE_FILE_MATCH","HOLD_PROCESS_WITNESS")
                        source.check(full=True)
                        if persistent:
                            runtime.check(full=True)
                        h.require(listener_is_owned(port,proc.pid),"HOLD_LISTENER_OWNER")
                        real.counters(*real.get(port,key,"/metrics"))
                        h.require(listener_is_owned(port,proc.pid),"HOLD_LISTENER_OWNER")
                        if request is not None and request.messages is not None:
                            # Runtime-native template only; do not guess a model format.
                            templated=cancellable_post(port,key,"/apply-template",{"messages":request.messages},cancel,job)
                            prompt=templated.get("prompt")
                            h.require(type(prompt) is str and 0<len(prompt.encode("utf-8"))<=32768,"HOLD_CHAT_TEMPLATE")
                            receipt["chat_template"]="RUNTIME_APPLIED_NOT_PHYSICALLY_QUALIFIED"
                            h.require(listener_is_owned(port,proc.pid),"HOLD_LISTENER_OWNER")
                        token_body={"content":prompt,"add_special":True}
                        if request is not None and request.messages is not None:token_body["parse_special"]=True
                        tokens=cancellable_post(port,key,"/tokenize",token_body,cancel,job).get("tokens")
                        h.require(type(tokens) is list and 0<len(tokens)<=work.prompt_tokens
                                  and all(h.integer(t) for t in tokens),"HOLD_PROMPT_TOKEN_BOUND")
                        assert_guard(job,cap)
                        remaining_fit(sample(),job.sample(),cap)
                        h.require(proc.alive() and listener_is_owned(port,proc.pid),"HOLD_LISTENER_OWNER")
                        source.check();runtime.check()
                        check_cancel(cancel)
                        streaming=request is not None and request.stream
                        h.require(not streaming or callable(emit),"HOLD_STREAM_SINK")
                        progress("GENERATING")
                        receipt["requests_inference"]=1
                        receipt["real_dispatches"]=None  # unknown until a valid completion is observed
                        receipt["neural_inference"]="ATTEMPTED"
                        t=time.perf_counter()
                        payload={"prompt":tokens if request is not None and request.messages is not None else prompt,"n_predict":work.output_tokens,"temperature":0,"seed":1,"stream":streaming,"cache_prompt":False}
                        live_options={"tick":job_activity} if activity is not None else {}
                        if streaming:
                            reply=cancellable_post(port,key,"/completion",payload,cancel,job,emit=emit,**live_options)
                        else:
                            reply=cancellable_post(port,key,"/completion",payload,cancel,job,**live_options)
                        completion=validate_completion(reply,work)
                        elapsed=round((time.perf_counter()-t)*1_000_000)
                        receipt.update(neural_inference="COMPLETION_OBSERVED",real_dispatches=1,
                                       completion=completion,wall_us=max(1,elapsed),
                                       memory=job.sample(),process_witness=witness["status"],
                                       policy_observation="HOLD_NO_INDEPENDENT_EXACT_EQUIVALENCE")
                        event(step="VERIFYING_RESULT")
                        source.check(full=True);runtime.check(full=True)
                        if gpu:
                            sample()
                        if not persistent:
                            break
                        check_cancel(cancel)
                        assert_guard(job,cap)
                        remaining_fit(sample(),job.sample(),cap)
                        h.require(proc.alive() and listener_is_owned(port,proc.pid),"HOLD_SESSION_LOST")
                        receipt.update(status="SESSION_COMPLETION_RESIDENT",release="OWNED_JOB_RESIDENT",
                                       phase="RESIDENT",turn=turn,load_kind="COLD" if turn==1 else "WARM",
                                       turn_ms=round((time.monotonic()-turn_start)*1000))
                        # No worker callbacks while idle or during timer-driven disposal.
                        phase=activity=emit=None
                        incoming = yield dict(receipt)
                        if incoming is None:
                            break
                        turn_start=time.monotonic()
                        turn+=1
                        request,cancel,emit,phase,activity=incoming
                        # Original lease covers the fixed process envelope until verified exit.
                        # Never carry a previous completion, policy binding or dispatch into a new turn.
                        receipt={k:receipt[k] for k in ("schema","provider","role","model_sha256",
                            "map_sha256","runtime_sha256","hardware_sha256","volume_sha256",
                            "cap_bytes","resource_scope","model_map","context_tokens")}
                        receipt.update(status="HOLD_NOT_RUN",release="HOLD_RELEASE_UNCONFIRMED",
                                       authority=False,real_dispatches=0,requests_inference=0,
                                       neural_inference="NOT_RUN",load_ms=0,diagnostics={"budget":dict(budget,at_admission=True)},
                                       max_tokens=request.output_tokens,turn=turn,load_kind="WARM")
                        progress("VERIFYING")
                        check_cancel(cancel)
                        h.require(request.role==role and request.threads==loaded_threads
                                  and request.context_tokens in (0,receipt["context_tokens"]),"HOLD_SESSION_PROFILE")
                        request=replace(request,context_tokens=receipt["context_tokens"])
                        work=request.workload()
                        prompt=request.prompt
                        if request.messages is not None:
                            h.require(source.has_chat_template,"HOLD_MODEL_CHAT_TEMPLATE_MISSING")
                    receipt["release"]="HOLD_RELEASE_UNCONFIRMED"
                    receipt["status"]="PILOT_COMPLETION_PENDING_RELEASE"
                finally:
                    progress("RELEASING")
                    try:
                        if proc is not None:
                            if assigned and proc.alive():
                                h.require(bool(job.kill(job.handle,1)),"HOLD_JOB_TERMINATION")
                            elif not assigned:
                                proc.terminate()
                            exit_code=proc.wait()
                            end=time.monotonic()+3
                            while assigned and job.active() and time.monotonic()<end:
                                time.sleep(.05)
                            released=job.active()==0
                            receipt.update(release=("OWNED_JOB_EXIT" if assigned else "OWNED_PROCESS_EXIT_UNASSIGNED") if released else "HOLD_RELEASE_UNCONFIRMED",
                                           exit_code=exit_code)
                        else:
                            released=job.active()==0
                        if governor is not None and plan and plan.get("lease") and released:
                            governor.release(plan["lease"],confirmed_unloaded=True)
                    finally:
                        job.close()
                        if proc is not None:
                            proc.close()
        if receipt["status"]=="PILOT_COMPLETION_PENDING_RELEASE" and released:
            receipt["status"]="PILOT_COMPLETION_RELEASE_PASS"
        else:
            receipt["status"]="HOLD_RELEASE_OR_COMPLETION"
    except ERR as exc:
        # Never retry (including after a POST with unknown outcome) or leak private paths.
        receipt["status"]="HOLD_PILOT"
        reason=str(exc)
        receipt["reason"]=reason if re.fullmatch(r"HOLD_[A-Z0-9_]+",reason) else type(exc).__name__
        if receipt["requests_inference"] and receipt["neural_inference"]!="COMPLETION_OBSERVED":
            receipt["neural_inference"]="HOLD_UNKNOWN_EFFECT"
    progress("FINISHED" if receipt["status"]=="PILOT_COMPLETION_RELEASE_PASS" else "HOLD")
    return receipt


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runtime-archive",type=Path)
    p.add_argument("--model",type=Path)
    p.add_argument("--work-dir",type=Path)
    p.add_argument("--interactive",action="store_true",help="choose existing files and authorize one pilot")
    p.add_argument("--policy-dir",type=Path)
    p.add_argument("--max-ram-mib",type=int)
    p.add_argument("--authorize-inference",action="store_true")
    a=p.parse_args(argv)
    if a.interactive:
        if any((a.runtime_archive,a.model,a.work_dir,a.authorize_inference)):
            p.error("interactive mode uses its own explicit path selection")
        try:
            a.runtime_archive=Path(input("Existing verified llama-b13667-bin-win-cpu-x64.zip path: ").strip().strip('"'))
            a.model=Path(input("Existing Rapid GGUF file path: ").strip().strip('"'))
            a.work_dir=Path(input("Existing private report/work folder: ").strip().strip('"'))
            a.authorize_inference=input("Authorize a single CPU completion of at most 4 tokens? Type YES: ").strip()=="YES"
        except (EOFError,KeyboardInterrupt):
            print("HOLD_CANCELLED")
            return 2
    elif not all((a.runtime_archive,a.model,a.work_dir)):
        p.error("existing archive, model, and work directory required")
    receipt=run_pilot(a.runtime_archive,a.model,a.work_dir,authorize=a.authorize_inference,
                      cap_mib=a.max_ram_mib,policy_dir=a.policy_dir)
    receipt["created_utc"]=datetime.now(timezone.utc).isoformat()
    try:
        report=export.export_report(dict(report=receipt,sha256=h.identity(receipt)),a.work_dir)
        print(json.dumps(dict(status=receipt["status"],report=str(report),completion=receipt.get("completion"),
                              reason=receipt.get("reason")),ensure_ascii=True))
    except ERR:
        print(json.dumps(dict(status="HOLD_REPORT_EXPORT",pilot_status=receipt["status"])))
        return 2
    return 0 if receipt["status"]=="PILOT_COMPLETION_RELEASE_PASS" else 2


if __name__=="__main__":
    raise SystemExit(main())
