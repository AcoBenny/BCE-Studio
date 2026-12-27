"""ANS-11: one real, bounded owner-local llama.cpp CPU pilot; no acquisition or retry."""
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
from dataclasses import dataclass

import backend_bridge as bridge
import ggml_native_probe as native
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
    def __init__(self, cmd, folder, env):
        import _winapi
        import msvcrt
        self.api=_winapi
        self.process=self.thread=None
        self.pid=None
        with open(os.devnull,"rb") as fin, open(os.devnull,"wb") as fout:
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
    h.require(type(text) is str and 0<len(text)<=4096 and text.strip()
              and h.integer(generated) and 0<generated<=work.output_tokens
              and h.integer(evaluated) and 0<evaluated<=work.prompt_tokens
              and reply.get("stop") is True,"HOLD_COMPLETION_CONTRACT")
    finish={"limit":"length","eos":"stop","word":"stop"}.get(reply.get("stop_type"))
    return dict(response=text,tokens_predicted=generated,tokens_evaluated=evaluated,finish_reason=finish)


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


def lookup_policy(plan, store, hardware, volume, sample):
    """Use existing measured strategy key; no synthetic/equivalence claim or promotion."""
    key=pm.binding(plan,"MEASURED")[2]
    result=dict(strategy_sha256=key,status="HOLD_NO_PRIVATE_SSD_SCOPE",writes=0,authority=False,storage_verified=False)
    if store is not None:
        try:
            host=hd.discover(store)
            if (host["hardware_sha256"]==hardware and host["volume_sha256"]==volume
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

    def workload(self):
        h.require(type(self.prompt) is str and bool(self.prompt.strip())
                  and len(self.prompt.encode("utf-8")) <= 12000
                  and self.role in h.ROLES and type(self.output_tokens) is int
                  and 1 <= self.output_tokens <= 128, "HOLD_REQUEST_BOUND")
        h.require(type(self.stream) is bool,"HOLD_STREAM_REQUEST")
        if self.messages is not None:
            validated=chat.messages(self.messages)
            h.require(validated[-1]["content"]==self.prompt,"HOLD_CHAT_BINDING")
        # Leave explicit context headroom for special/control tokens.
        bound = real.CONTEXT - self.output_tokens - 16
        h.require(bound > 0, "HOLD_CONTEXT_BOUND")
        return h.Workload(h.identity(["alpha-completion-v1", self.prompt, self.output_tokens] if self.messages is None else ["alpha-chat-v2",self.messages,self.output_tokens]),
                          bound, self.output_tokens)


def check_cancel(cancel):
    h.require(cancel is None or not cancel.is_set(), "HOLD_CANCELLED")


def cancellable_post(port, key, path, body, cancel, job, *, emit=None):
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
            return chat.stream_completion(conn.getresponse(),emit,lambda:cancel is not None and cancel.is_set(),time.monotonic()+120)
        finally:conn.close()
    if cancel is None:
        return call()
    done=threading.Event()
    def monitor():
        while not done.wait(.1):
            if cancel.is_set():
                job.kill(job.handle,1)
                return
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
              policy_dir=None, request=None, cancel=None, emit=None):
    """No new provider or model acquisition. One cold load + one small completion."""
    receipt=dict(schema=SCHEMA,status="HOLD_NOT_RUN",provider="LLAMA_CPP_B13667_CPU",
                 role="Rapid",roster="ONE_MODEL_RAPID_ONLY",selection="MANUAL",origin="LOCAL_OWNER_PILOT",requests_inference=0,
                 real_dispatches=0,neural_inference="NOT_RUN",authority=False,release="NOT_STARTED",
                 policy_writes=0,model_downloads=0)
    job=proc=governor=plan=None
    assigned=False
    released=False
    try:
        h.require(authorize is True,"HOLD_EXPLICIT_INFERENCE_AUTHORIZATION")
        h.require(request is None or type(request) is CompletionRequest, "HOLD_REQUEST_TYPE")
        work=WORK if request is None else request.workload()
        prompt=PROMPT if request is None else request.prompt
        role="Rapid" if request is None else request.role
        if request is not None:
            receipt.update(role=role,roster="ONE_SELECTED_ROLE",origin="LOCAL_OWNER_PRODUCT")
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
            folder=native.extract_verified(archive,Path(scratch)/"runtime")
            cache=Path(scratch)/"cache";cache.mkdir()
            server=folder/"llama-server.exe"
            with bridge.HeldFile(model_path,model=True) as source, bridge.HeldFile(
                    server,runtime_max_bytes=bridge.gg.MAX_FILE) as runtime:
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
                host=hd.discover(source.path.parent)
                hardware,volume=host["hardware_sha256"],host["volume_sha256"]
                medium=host["storage"]["medium"]
                h.require(h.digest(hardware) and h.digest(volume) and medium in ("SSD","HDD"),
                          "HOLD_HOST_OR_VOLUME_IDENTITY")
                sample=lambda:sample_host(source.path.parent,hardware,volume,medium,scope)
                cap=job_cap(model,sample(),cap_mib)
                check_cancel(cancel)
                job=real.WinJob(cap)
                try:
                    assert_guard(job,cap)
                    h.require(job.active()==0,"HOLD_JOB_NOT_EMPTY")
                    route=bounded_route(model,hardware,volume,cap,sample,role=role,work=work,scope=scope)
                    governor=h.Governor({role:model},(route,),hardware,partial=True)
                    plan=select_plan(governor,role,work)
                    h.require(plan["status"]=="RESERVED_PLAN_ONLY","HOLD_GOVERNOR_RESERVATION")
                    receipt.update(model_sha256=model.source_sha256,map_sha256=model.map_sha256,
                                   runtime_sha256=runtime.sha256,hardware_sha256=hardware,
                                   volume_sha256=volume,cap_bytes=cap,policy=lookup_policy(plan,policy_dir,hardware,volume,sample),
                                   resource_scope="ENFORCED_OS_JOB_CAP_NOT_ENGINE_ALLOCATOR",
                                   strategy_sha256=pm.binding(plan,"MEASURED")[2])
                    source.check();runtime.check()
                    h.require(governor.revalidate_active(plan,work)["status"]=="ACTIVE_FIT_ONLY",
                              "HOLD_GOVERNOR_REVALIDATION")
                    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
                        sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
                    key=secrets.token_urlsafe(32)
                    alias="bce-alpha-"+secrets.token_hex(12)
                    cmd=[str(server),"--model",str(source.path),"--alias",alias,"--host","127.0.0.1",
                         "--port",str(port),"--api-key",key,*real.LOAD_FLAGS]
                    proc=SuspendedProcess(cmd,folder,real.environment(cache))
                    receipt["release"]="HOLD_RELEASE_UNCONFIRMED"
                    job.assign(proc.pid);assigned=True
                    assert_guard(job,cap)
                    h.require(job.active()==1,"HOLD_JOB_ASSIGNMENT")
                    # Held files and fresh cold fit before resuming the process.
                    source.check();runtime.check()
                    h.require(governor.revalidate_active(plan,work)["status"]=="ACTIVE_FIT_ONLY",
                              "HOLD_GOVERNOR_REVALIDATION")
                    check_cancel(cancel)
                    start=time.monotonic();proc.resume()
                    deadline=start+90
                    while True:
                        check_cancel(cancel)
                        h.require(proc.alive() and time.monotonic()<deadline,"HOLD_MODEL_READY")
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
                    h.require(listener_is_owned(port,proc.pid),"HOLD_LISTENER_OWNER")
                    real.loaded_model(real.json_reply(*real.get(port,key,"/v1/models")),alias)
                    witness=pilot.process_witness(proc.pid,runtime)
                    h.require(witness["status"]=="PROCESS_IMAGE_FILE_MATCH","HOLD_PROCESS_WITNESS")
                    source.check(full=True)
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
                    receipt["requests_inference"]=1
                    receipt["real_dispatches"]=None  # unknown until a valid completion is observed
                    receipt["neural_inference"]="ATTEMPTED"
                    t=time.perf_counter()
                    payload={"prompt":tokens if request is not None and request.messages is not None else prompt,"n_predict":work.output_tokens,"temperature":0,"seed":1,"stream":streaming,"cache_prompt":False}
                    if streaming:
                        reply=cancellable_post(port,key,"/completion",payload,cancel,job,emit=emit)
                    else:
                        reply=cancellable_post(port,key,"/completion",payload,cancel,job)
                    completion=validate_completion(reply,work)
                    elapsed=round((time.perf_counter()-t)*1_000_000)
                    receipt.update(neural_inference="COMPLETION_OBSERVED",real_dispatches=1,
                                   completion=completion,wall_us=max(1,elapsed),
                                   memory=job.sample(),process_witness=witness["status"],
                                   policy_observation="HOLD_NO_INDEPENDENT_EXACT_EQUIVALENCE")
                    source.check(full=True);runtime.check(full=True)
                    receipt["status"]="PILOT_COMPLETION_PENDING_RELEASE"
                finally:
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
