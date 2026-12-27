"""One exact model, one pinned CPU runtime, isolated model-load-only Windows pilot."""
import argparse
import ctypes as C
from ctypes import wintypes as W
import http.client
import json
import os
from pathlib import Path
import platform
import re
import secrets
import signal
import socket
import subprocess
import sys
import tempfile
import time

import backend_bridge as bridge
import ggml_native_probe as native
import hardware_governor as h
import pilot_qualification as pilot

SCHEMA="BCE-ANN-REAL-MODEL-RESOURCE-1"
MODEL_REPO="lmstudio-community/SmolLM2-135M-Instruct-GGUF"
MODEL_REV="91e94c6d3178482531fc34c5532744446f584317"
MODEL_NAME="SmolLM2-135M-Instruct-Q8_0.gguf"
MODEL_SHA="40f7094960b6ede829145d102ca79451b364b27d9d8694d4406e002024cff357"
MODEL_LIMIT=150_000_000  # decimal bytes, user's strict maximum
MODEL_BYTES=144_811_072  # observed exact pinned GGUF in ANS-07b
SERVER_SHA="9bffa472725bde2de0cf2935dfbef978aa3a49e7f10c68093680f90bdae0dd81"
MODEL_URL="https://huggingface.co/"+MODEL_REPO+"/resolve/"+MODEL_REV+"/"+MODEL_NAME
CONTEXT=256
JOB_LIMIT=2*h.GIB  # explicit pilot guard, not a supported hardware ceiling
MAX_REPLY=1024*1024
ALIAS="bce-ann-smollm2-load-only"
GET_PATHS=("/health","/v1/models","/metrics")
# b13667 removed --no-mmap in favor of --load-mode none. Keep the explicit
# non-lazy, no-fit, no-warmup policy, using the exact pinned parser spellings.
LOAD_FLAGS=("--no-warmup","--load-mode","none","--lazy-mode","off","--fit","off",
            "--no-ui","--offline","--ctx-size",str(CONTEXT),"--parallel","1",
            "--n-gpu-layers","0","--threads","2","--metrics")
FLAGS=("--model","--alias","--host","--port","--api-key","--version")+tuple(
    flag for flag in LOAD_FLAGS if flag.startswith("--"))


class Perf(C.Structure):
    _fields_=[("cb",W.DWORD)]+[(k,C.c_size_t) for k in (
        "CommitTotal","CommitLimit","CommitPeak","PhysicalTotal","PhysicalAvailable","SystemCache",
        "KernelTotal","KernelPaged","KernelNonpaged","PageSize")]+[(k,W.DWORD) for k in (
        "HandleCount","ProcessCount","ThreadCount")]


class BasicLimit(C.Structure):
    _fields_=[("PerProcessUserTimeLimit",C.c_longlong),("PerJobUserTimeLimit",C.c_longlong),
              ("LimitFlags",W.DWORD),("MinimumWorkingSetSize",C.c_size_t),("MaximumWorkingSetSize",C.c_size_t),
              ("ActiveProcessLimit",W.DWORD),("Affinity",C.c_size_t),("PriorityClass",W.DWORD),
              ("SchedulingClass",W.DWORD)]


class IOCounters(C.Structure):
    _fields_=[(k,C.c_ulonglong) for k in ("ReadOperationCount","WriteOperationCount","OtherOperationCount",
        "ReadTransferCount","WriteTransferCount","OtherTransferCount")]


class ExtendedLimit(C.Structure):
    _fields_=[("BasicLimitInformation",BasicLimit),("IoInfo",IOCounters)]+[(k,C.c_size_t) for k in (
        "ProcessMemoryLimit","JobMemoryLimit","PeakProcessMemoryUsed","PeakJobMemoryUsed")]


class Accounting(C.Structure):
    _fields_=[(k,C.c_longlong) for k in ("TotalUserTime","TotalKernelTime","ThisPeriodTotalUserTime",
        "ThisPeriodTotalKernelTime")]+[(k,W.DWORD) for k in ("TotalPageFaultCount","TotalProcesses",
        "ActiveProcesses","TotalTerminatedProcesses")]


class ProcMemory(C.Structure):
    _fields_=[("cb",W.DWORD),("PageFaultCount",W.DWORD)]+[(k,C.c_size_t) for k in (
        "PeakWorkingSetSize","WorkingSetSize","QuotaPeakPagedPoolUsage","QuotaPagedPoolUsage",
        "QuotaPeakNonPagedPoolUsage","QuotaNonPagedPoolUsage","PagefileUsage","PeakPagefileUsage","PrivateUsage")]


def win_api(dll,name,args,result):
    f=getattr(dll,name)
    f.argtypes=args
    f.restype=result
    return f


def host_memory():
    f=win_api(C.WinDLL("psapi",use_last_error=True),"GetPerformanceInfo",[C.POINTER(Perf),W.DWORD],W.BOOL)
    v=Perf();v.cb=C.sizeof(v)
    h.require(bool(f(C.byref(v),C.sizeof(v))) and 0<v.PageSize and
              v.CommitTotal<=v.CommitLimit and v.PhysicalAvailable<=v.PhysicalTotal,"HOLD_HOST_MEMORY")
    return dict(ram_total=v.PhysicalTotal*v.PageSize,ram=v.PhysicalAvailable*v.PageSize,
                commit=(v.CommitLimit-v.CommitTotal)*v.PageSize,
                system_commit_used=v.CommitTotal*v.PageSize)


def host_cpu_ticks():
    """Aggregate Windows CPU counters (kernel includes idle), observational only."""
    get=win_api(C.WinDLL("kernel32",use_last_error=True),"GetSystemTimes",
                [C.POINTER(W.FILETIME)]*3,W.BOOL)
    idle,kernel,user=W.FILETIME(),W.FILETIME(),W.FILETIME()
    h.require(bool(get(C.byref(idle),C.byref(kernel),C.byref(user))),"HOLD_CPU_TELEMETRY")
    ticks=lambda t:(t.dwHighDateTime<<32)|t.dwLowDateTime
    return ticks(idle),ticks(kernel)+ticks(user)


def cpu_percent(before, after):
    if before is None or after is None:return None
    idle,total=after[0]-before[0],after[1]-before[1]
    return round(100*(total-idle)/total,1) if total>0 and 0<=idle<=total else None


class WinJob:
    """One owned process; explicit memory limit and kill-on-close. No global process scan."""
    def __init__(self, limit=JOB_LIMIT):
        h.require(h.integer(limit) and limit>=h.MIB,"HOLD_JOB_LIMIT")
        k=C.WinDLL("kernel32",use_last_error=True)
        self.close_handle=win_api(k,"CloseHandle",[W.HANDLE],W.BOOL)
        create=win_api(k,"CreateJobObjectW",[C.c_void_p,W.LPCWSTR],W.HANDLE)
        self.set=win_api(k,"SetInformationJobObject",[W.HANDLE,C.c_int,C.c_void_p,W.DWORD],W.BOOL)
        self.query=win_api(k,"QueryInformationJobObject",[W.HANDLE,C.c_int,C.c_void_p,W.DWORD,C.c_void_p],W.BOOL)
        self.assign_fn=win_api(k,"AssignProcessToJobObject",[W.HANDLE,W.HANDLE],W.BOOL)
        self.kill=win_api(k,"TerminateJobObject",[W.HANDLE,W.UINT],W.BOOL)
        self.open_process=win_api(k,"OpenProcess",[W.DWORD,W.BOOL,W.DWORD],W.HANDLE)
        self.mem=win_api(C.WinDLL("psapi",use_last_error=True),"GetProcessMemoryInfo",
                         [W.HANDLE,C.POINTER(ProcMemory),W.DWORD],W.BOOL)
        self.handle=create(None,None);self.process=None
        h.require(bool(self.handle),"HOLD_JOB_CREATE")
        lim=ExtendedLimit()
        lim.BasicLimitInformation.LimitFlags=0x2000|0x100|0x200|0x8
        lim.BasicLimitInformation.ActiveProcessLimit=1
        lim.ProcessMemoryLimit=limit;lim.JobMemoryLimit=limit
        if not self.set(self.handle,9,C.byref(lim),C.sizeof(lim)):
            self.close()
            raise ValueError("HOLD_JOB_LIMIT")

    def assign(self,pid):
        # PROCESS_SET_QUOTA | PROCESS_TERMINATE | PROCESS_QUERY_INFORMATION | PROCESS_VM_READ
        self.process=self.open_process(0x0100|0x0001|0x0400|0x0010,False,pid)
        h.require(bool(self.process) and bool(self.assign_fn(self.handle,self.process)),"HOLD_JOB_ASSIGN")

    def limits(self):
        v=ExtendedLimit()
        h.require(bool(self.query(self.handle,9,C.byref(v),C.sizeof(v),None)),"HOLD_JOB_QUERY")
        return v

    def active(self):
        v=Accounting()
        h.require(bool(self.query(self.handle,1,C.byref(v),C.sizeof(v),None)),"HOLD_JOB_QUERY")
        return v.ActiveProcesses

    def sample(self):
        v=ProcMemory();v.cb=C.sizeof(v)
        h.require(bool(self.mem(self.process,C.byref(v),C.sizeof(v))),"HOLD_PROCESS_MEMORY")
        lim=self.limits()
        return dict(private_bytes=v.PrivateUsage,working_set_bytes=v.WorkingSetSize,
                    peak_working_set_bytes=v.PeakWorkingSetSize,peak_process_commit_bytes=v.PeakPagefileUsage,
                    peak_job_commit_bytes=lim.PeakJobMemoryUsed,job_limit_bytes=lim.JobMemoryLimit,
                    active_processes=self.active())

    def close(self):
        if self.handle:
            self.close_handle(self.handle);self.handle=None
        if self.process:
            self.close_handle(self.process);self.process=None


def get(port,key,path):
    h.require(type(port) is int and 0<port<=65535 and path in GET_PATHS,"HOLD_METADATA_REQUEST")
    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=2)
    try:
        # Fixed GET-only paths: no prompt/decode/completion/embedding requests or redirects.
        conn.request("GET",path,headers={"Authorization":"Bearer "+key})
        r=conn.getresponse();data=r.read(MAX_REPLY+1)
        h.require(len(data)<=MAX_REPLY,"HOLD_METADATA_REPLY_SIZE")
        return r.status,data
    finally:
        conn.close()


def json_reply(status,data):
    h.require(status==200,"HOLD_METADATA_HTTP")
    value=json.loads(data)
    h.require(type(value) is dict,"HOLD_METADATA_SCHEMA")
    return value


def loaded_model(value, alias=ALIAS):
    rows=value.get("data")
    h.require(type(rows) is list and len(rows)==1 and type(rows[0]) is dict
              and rows[0].get("id")==alias,"HOLD_MODEL_ALIAS")
    meta=rows[0].get("meta") or {}
    h.require(type(meta) is dict,"HOLD_MODEL_META")
    return {k:meta[k] for k in ("n_vocab","n_ctx_train","n_embd","n_params","size")
            if h.integer(meta.get(k))}


def counters(status,data):
    if status!=200:
        return {"status":"NOT_EXPOSED"}
    found={}
    for line in data.decode("utf-8",errors="strict").splitlines():
        # Known llama.cpp cumulative token counters; never mistake gauges for counts.
        match=re.fullmatch(r'llamacpp:(prompt_tokens_total|tokens_predicted_total|prompt_tokens|tokens_predicted)(?:\{[^}]*\})?\s+([0-9.eE+\-]+)',line)
        if match:
            name,value=match.group(1),float(match.group(2))
            h.require(value==0,"HOLD_NONZERO_TOKEN_COUNTER")
            found[name]=0
    return dict(status="OBSERVED_ZERO" if found else "NOT_EXPOSED",counters=found)


def environment(cache):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(
        ("LLAMA_","GGML_","HF_","HUGGINGFACE_","HTTP_PROXY","HTTPS_PROXY","ALL_PROXY","NO_PROXY"))}
    env.update(LLAMA_CACHE=str(cache),HF_HOME=str(cache))
    return env


def check_options(server, runtime_folder, env):
    """No model, server, or inference: exact option names and parser-only version exit."""
    def call(args):
        return subprocess.run([str(server),*args],cwd=runtime_folder,env=env,
                              stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                              timeout=20,check=True)
    help_text=call(["--help"]).stdout.decode("utf-8",errors="replace")
    found=set(re.findall(r"(?<![\w-])--[a-z][a-z0-9-]*(?![\w-])",help_text))
    missing=sorted(set(FLAGS)-found)
    h.require(not missing,"HOLD_RUNTIME_OPTIONS:"+",".join(missing))
    # Source-confirmed --version exits inside argument parsing before server init.
    call([*LOAD_FLAGS,"--version"])
    return dict(status="PINNED_RUNTIME_OPTIONS_PASS",options=list(FLAGS),
                load_flags=list(LOAD_FLAGS),version_exit=True)


def require_host_reserve():
    before=host_memory()
    reserve,_=h.margins(before,True)
    h.require(reserve["ram"] is not None and reserve["ram"]>=JOB_LIMIT and
              reserve["commit"] is not None and reserve["commit"]>=JOB_LIMIT,"HOLD_HOST_RESERVE")
    return before


def host_guard_preflight():
    """Exercise the actual runner's one-process resource guard before model acquisition."""
    before=require_host_reserve()
    job=WinJob();proc=None;assigned=False
    try:
        # A disposable inert child, not a model or backend. Verifies job assignment in this host.
        proc=subprocess.Popen([sys.executable,"-I","-B","-c","import time; time.sleep(20)"],
                              stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        job.assign(proc.pid);assigned=True
        observed=job.sample()
        h.require(observed["active_processes"]==1 and observed["job_limit_bytes"]==JOB_LIMIT
                  and job.limits().BasicLimitInformation.ActiveProcessLimit==1
                  and 0<observed["peak_job_commit_bytes"]<=JOB_LIMIT,"HOLD_PREFLIGHT_JOB_GUARD")
        h.require(bool(job.kill(job.handle,0)),"HOLD_PREFLIGHT_JOB_TERMINATE")
        proc.wait(timeout=10)
        end=time.monotonic()+3
        while job.active() and time.monotonic()<end:
            time.sleep(.05)
        h.require(job.active()==0,"HOLD_PREFLIGHT_JOB_RELEASE")
        return dict(status="HOST_JOB_GUARD_PASS",host_before=before,active_processes_after=0,
                    job_limit_bytes=JOB_LIMIT,model_loads=0)
    finally:
        try:
            if proc is not None and proc.poll() is None:
                if assigned:
                    job.kill(job.handle,1)
                else:
                    proc.terminate()
                proc.wait(timeout=10)
        finally:
            job.close()


def runtime_preflight(archive, work_dir):
    h.require(platform.system()=="Windows" and pilot.ARCH.get(platform.machine().lower())=="x86_64",
              "HOLD_PINNED_BUILD_HOST")
    h.require(Path(work_dir).is_dir(),"HOLD_WORK_DIRECTORY")
    scratch=Path(tempfile.mkdtemp(prefix="ann-options-",dir=work_dir))
    folder=native.extract_verified(archive,scratch/"runtime")
    cache=scratch/"empty-cache";cache.mkdir()
    with bridge.HeldFile(folder/"llama-server.exe",runtime_max_bytes=bridge.gg.MAX_FILE) as runtime:
        header=pilot.native_header(runtime.stream,runtime.initial[2])
        h.require(pilot.native_match(header,"Windows",platform.machine()) and header["kind"]=="EXECUTABLE",
                  "HOLD_RUNTIME_HEADER")
        h.require(runtime.sha256==SERVER_SHA,"HOLD_PINNED_SERVER_DIGEST")
        options=check_options(runtime.path,folder,environment(cache))
        runtime.check(full=True)
        guard=host_guard_preflight()
        return dict(options,schema=SCHEMA,host_guard=guard,runtime_release=native.TAG,
                    runtime_sha256=runtime.sha256,archive_sha256=native.ARCHIVE_SHA,
                    model_downloads=0,model_loads=0,requests_inference=0,real_dispatches=0,authority=False)


def run_pilot(archive,model_path,work_dir):
    h.require(platform.system()=="Windows" and pilot.ARCH.get(platform.machine().lower())=="x86_64",
              "HOLD_PINNED_BUILD_HOST")
    h.require(Path(work_dir).is_dir(),"HOLD_WORK_DIRECTORY")
    h.require(Path(model_path).stat().st_size==MODEL_BYTES<=MODEL_LIMIT,"HOLD_MODEL_SIZE")
    # Refuse wrong bytes before parser or runtime. C13 held handle rechecks exact identity.
    h.require(native.file_sha(model_path)==MODEL_SHA,"HOLD_MODEL_DIGEST")
    scratch=Path(tempfile.mkdtemp(prefix="ann-model-",dir=work_dir))
    runtime_folder=native.extract_verified(archive,scratch/"runtime")
    server=runtime_folder/"llama-server.exe"
    cache=scratch/"empty-cache";cache.mkdir()
    with bridge.HeldFile(model_path,model=True) as model, bridge.HeldFile(
            server,runtime_max_bytes=bridge.gg.MAX_FILE) as runtime:
        h.require(model.sha256==MODEL_SHA and model.initial[2]==MODEL_BYTES<=MODEL_LIMIT,"HOLD_MODEL_DIGEST")
        h.require(runtime.sha256==SERVER_SHA,"HOLD_PINNED_SERVER_DIGEST")
        mapped=model.model_map
        header=pilot.native_header(runtime.stream,runtime.initial[2])
        h.require(pilot.native_match(header,"Windows",platform.machine()) and header["kind"]=="EXECUTABLE",
                  "HOLD_RUNTIME_HEADER")
        # No model argument for help; exact pinned executable must support every guard flag.
        env=environment(cache)
        option_receipt=check_options(server,runtime_folder,env)
        before=require_host_reserve()
        # Reserve a random loopback port briefly; process witness and unique alias confirm response.
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
        key=secrets.token_urlsafe(32)
        cmd=[str(server),"--model",str(Path(model_path).resolve()),"--alias",ALIAS,
             "--host","127.0.0.1","--port",str(port),"--api-key",key,*LOAD_FLAGS]
        job=WinJob();proc=None;assigned=False;result=None;release=None
        with (scratch/"server.log").open("xb") as log:
            try:
                started=time.monotonic()
                # Exact disposable owned process; immediately assign memory/one-process job guard.
                proc=subprocess.Popen(cmd,cwd=runtime_folder,env=env,stdin=subprocess.DEVNULL,
                                      stdout=log,stderr=subprocess.STDOUT,
                                      creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
                job.assign(proc.pid);assigned=True
                limit=job.limits()
                h.require(limit.JobMemoryLimit==JOB_LIMIT and limit.BasicLimitInformation.ActiveProcessLimit==1,
                          "HOLD_JOB_GUARD")
                deadline=started+90
                while True:
                    h.require(proc.poll() is None,"HOLD_SERVER_EXIT_BEFORE_READY:"+str(proc.returncode))
                    h.require(time.monotonic()<deadline,"HOLD_MODEL_LOAD_TIMEOUT")
                    try:
                        status,data=get(port,key,"/health")
                    except (OSError,http.client.HTTPException):
                        time.sleep(.2);continue
                    if status==503:
                        time.sleep(.2);continue
                    h.require(json_reply(status,data).get("status")=="ok","HOLD_MODEL_HEALTH")
                    break
                load_ms=round((time.monotonic()-started)*1000)
                metadata=loaded_model(json_reply(*get(port,key,"/v1/models")))
                witness=pilot.process_witness(proc.pid,runtime)
                model.check(full=True)
                observed=job.sample()
                h.require(observed["active_processes"]==1 and observed["private_bytes"]>0
                          and 0<observed["peak_job_commit_bytes"]<=JOB_LIMIT,"HOLD_RESOURCE_WITNESS")
                token_report=counters(*get(port,key,"/metrics"))
                result=dict(schema=SCHEMA,status="MODEL_LOAD_RESOURCE_PASS_PENDING_RELEASE",
                            provider="LLAMA_CPP_CPU",runtime_release=native.TAG,archive_sha256=native.ARCHIVE_SHA,
                            runtime_sha256=runtime.sha256,model_sha256=model.sha256,map_sha256=mapped["map_sha256"],
                            architecture=mapped["architecture"],topology_status=mapped["topology_status"],
                            file_bytes=model.initial[2],tensor_count=len(mapped["tensors"]),
                            macro_nodes=len(mapped["macro"]),context_tokens=CONTEXT,
                            health="LOADED_READY",model_metadata=metadata,process_witness=witness["status"],
                            load_ms=load_ms,host_before=before,loaded_process=observed,
                            host_loaded=host_memory(),token_counters=token_report,
                            model_loads=1,requests_inference=0,real_dispatches=0,
                            warmup="DISABLED",load_mode="none",lazy_mode="off",fit="off",
                            options=option_receipt["status"],gpu_layers=0,authority=False)
            finally:
                # Close only our owned subprocess; kill-on-close is fallback, never another provider.
                try:
                    if proc is not None:
                        if proc.poll() is None:
                            if assigned:
                                try:
                                    proc.send_signal(signal.CTRL_BREAK_EVENT)
                                    proc.wait(timeout=8)
                                    method="CTRL_BREAK_EXIT"
                                except (OSError,ValueError,subprocess.TimeoutExpired):
                                    job.kill(job.handle,1)
                                    proc.wait(timeout=10)
                                    method="JOB_TERMINATION"
                            else:
                                proc.terminate();proc.wait(timeout=10);method="UNASSIGNED_TERMINATED"
                        else:
                            method="ALREADY_EXITED"
                        if assigned:
                            end=time.monotonic()+3
                            while job.active() and time.monotonic()<end:
                                time.sleep(.05)
                            release=dict(method=method,process_exit_code=proc.returncode,
                                         active_processes=job.active(),peak_job_commit_bytes=job.limits().PeakJobMemoryUsed)
                finally:
                    job.close()
        h.require(result is not None and release is not None and release["active_processes"]==0,
                  "HOLD_PROCESS_RELEASE")
        model.check();runtime.check()
        return dict(result,status="MODEL_LOAD_RESOURCE_PROCESS_RELEASE_PASS",release=release,
                    host_after=host_memory(),release_scope="OWNED_PROCESS_JOB_EXIT",
                    model_free_api="NOT_OBSERVED",execution_budget="HOLD_INFERENCE_WORKLOAD_NOT_TESTED",
                    gpu_qualification="NOT_RUN")


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",required=True,type=Path)
    parser.add_argument("--model",type=Path)
    parser.add_argument("--runtime-preflight",action="store_true")
    parser.add_argument("--work-dir",required=True,type=Path)
    a=parser.parse_args(argv)
    try:
        h.require(a.runtime_preflight != (a.model is not None),"HOLD_EXPLICIT_MODE")
        r=(runtime_preflight(a.archive,a.work_dir) if a.runtime_preflight else
           run_pilot(a.archive,a.model,a.work_dir))
        print(json.dumps(r,sort_keys=True,allow_nan=False))
        return 0
    except (ValueError,OSError,TypeError,KeyError,AttributeError,subprocess.SubprocessError,
            http.client.HTTPException) as exc:
        # Do not publish raw process logs, paths or ephemeral credentials.
        reason=str(exc) if isinstance(exc,ValueError) and str(exc).startswith("HOLD_") else None
        print(json.dumps(dict(schema=SCHEMA,status="HOLD_REAL_MODEL_PILOT",error_type=type(exc).__name__,
                              reason=reason,requests_inference=0,real_dispatches=0,authority=False)))
        return 2


if __name__=="__main__":
    raise SystemExit(main())
