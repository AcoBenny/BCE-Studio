"""Owner-selected local backend pilot evidence. Read-only; no launch, load or inference."""
import argparse
from contextlib import ExitStack
from dataclasses import replace
import ctypes
import os
from pathlib import Path
import platform
import struct
import sys
import json
import time

import backend_bridge as bridge
import hardware_discovery as hd
import hardware_governor as h
import gguf_inspector as gg

SCHEMA = "BCE-ANN-PILOT-1"
OBSERVER = "BCE-ANN-PILOT-OBSERVER-1"
ARCH = {"amd64":"x86_64", "x86_64":"x86_64", "aarch64":"arm64", "arm64":"arm64",
        "i386":"x86", "i686":"x86", "x86":"x86", "armv7l":"arm"}
PE_MACHINES = {0x14c:("x86",32),0x8664:("x86_64",64),0x1c4:("arm",32),0xaa64:("arm64",64)}
ELF_MACHINES = {3:("x86",32),62:("x86_64",64),40:("arm",32),183:("arm64",64),
                243:("riscv64",64),21:("ppc64",64),22:("s390x",64)}
MACH_MACHINES = {7:("x86",32),0x1000007:("x86_64",64),12:("arm",32),0x100000c:("arm64",64)}
HOST_FORMAT = {"Windows":"PE","Linux":"ELF","Darwin":"MACH_O"}


def native_header(stream, size):
    """Bounded container/machine header check, not loader ABI or dependency proof."""
    def take(offset,count):
        h.require(0 <= offset <= size-count and 0 < count <= 4096,"HOLD_NATIVE_HEADER_TRUNCATED")
        stream.seek(offset)
        b = stream.read(count)
        h.require(len(b)==count,"HOLD_NATIVE_HEADER_TRUNCATED")
        return b
    magic = take(0,4)
    if magic[:2]==b"MZ":
        pe = struct.unpack_from("<I",take(0,64),60)[0]
        hdr = take(pe,24)
        h.require(pe>=64 and hdr[:4]==b"PE\0\0","HOLD_NATIVE_HEADER")
        machine,sections,_,_,_,opt_size,flags = struct.unpack("<HHIIIHH",hdr[4:])
        h.require(machine in PE_MACHINES and sections>0 and opt_size>=2 and flags&2,
                  "HOLD_NATIVE_HEADER")
        arch,bits=PE_MACHINES[machine]
        opt=struct.unpack("<H",take(pe+24,2))[0]
        h.require(opt==(0x20b if bits==64 else 0x10b)
                  and opt_size >= (112 if bits==64 else 96)
                  and pe+24+opt_size+sections*40<=size,"HOLD_NATIVE_HEADER")
        return dict(format="PE",architecture=arch,bits=bits,kind="LIBRARY" if flags&0x2000 else "EXECUTABLE",
                    byte_order="little")
    if magic==b"\x7fELF":
        ident=take(0,16)
        h.require(ident[4] in (1,2) and ident[5] in (1,2) and ident[6]==1,"HOLD_NATIVE_HEADER")
        endian="<" if ident[5]==1 else ">"
        bits=32 if ident[4]==1 else 64
        header=take(0,52 if bits==32 else 64)
        kind,machine,version=struct.unpack_from(endian+"HHI",header,16)
        ehsize=struct.unpack_from(endian+"H",header,40 if bits==32 else 52)[0]
        h.require(machine in ELF_MACHINES and ELF_MACHINES[machine][1]==bits
                  and kind in (2,3) and version==1 and ehsize==len(header),"HOLD_NATIVE_HEADER")
        return dict(format="ELF",architecture=ELF_MACHINES[machine][0],bits=bits,
                    kind="EXECUTABLE" if kind==2 else "DYNAMIC_OBJECT",
                    byte_order="little" if endian=="<" else "big")
    thin={b"\xce\xfa\xed\xfe":("<",32),b"\xcf\xfa\xed\xfe":("<",64),
          b"\xfe\xed\xfa\xce":(">",32),b"\xfe\xed\xfa\xcf":(">",64)}
    if magic in thin:
        endian,bits=thin[magic]
        header=take(0,32 if bits==64 else 28)
        machine,_,kind,ncmds,cmdbytes,_=struct.unpack_from(endian+"IIIIII",header,4)
        h.require(machine in MACH_MACHINES and MACH_MACHINES[machine][1]==bits
                  and kind in (2,6,8) and ncmds>0 and 8*ncmds<=cmdbytes<=size-len(header),
                  "HOLD_NATIVE_HEADER")
        return dict(format="MACH_O",architecture=MACH_MACHINES[machine][0],bits=bits,
                    kind="EXECUTABLE" if kind==2 else "LIBRARY",byte_order="little" if endian=="<" else "big")
    raise ValueError("HOLD_NATIVE_FORMAT_UNKNOWN")


def native_match(header, system, machine):
    arch=ARCH.get(machine.lower(),machine.lower())
    return header["format"]==HOST_FORMAT.get(system) and header["architecture"]==arch and header["byte_order"]==sys.byteorder


def linux_birth(pid, runtime):
    """Detect PID reuse and image file mismatch; no ptrace or process modification."""
    proc=Path("/proc")/str(pid)
    stat=(proc/"stat").read_text()
    # comm can contain spaces and parentheses, so split after the last ')'.
    fields=stat[stat.rindex(")")+2:].split()
    start=fields[19]  # field 22, after pid and comm
    h.require(start.isdecimal() and os.path.samestat((proc/"exe").stat(),os.fstat(runtime.stream.fileno())),
              "HOLD_PROCESS_IMAGE_MISMATCH")
    return h.identity(["Linux",pid,start,runtime.sha256])


def windows_birth(pid, runtime):
    """Query process image path/start time using read-only limited-information handle."""
    from ctypes import wintypes as w
    k=ctypes.WinDLL("kernel32",use_last_error=True)
    k.OpenProcess.argtypes=(w.DWORD,w.BOOL,w.DWORD); k.OpenProcess.restype=w.HANDLE
    k.CloseHandle.argtypes=(w.HANDLE,); k.CloseHandle.restype=w.BOOL
    k.QueryFullProcessImageNameW.argtypes=(w.HANDLE,w.DWORD,w.LPWSTR,ctypes.POINTER(w.DWORD))
    k.QueryFullProcessImageNameW.restype=w.BOOL
    k.GetProcessTimes.argtypes=(w.HANDLE,*([ctypes.POINTER(w.FILETIME)]*4))
    k.GetProcessTimes.restype=w.BOOL
    handle=k.OpenProcess(0x1000,False,pid)
    h.require(bool(handle),"HOLD_PROCESS_UNAVAILABLE")
    try:
        name=ctypes.create_unicode_buffer(32768); length=w.DWORD(len(name))
        creation,exit_time,kernel,user=[w.FILETIME() for _ in range(4)]
        h.require(k.QueryFullProcessImageNameW(handle,0,name,ctypes.byref(length))
                  and k.GetProcessTimes(handle,ctypes.byref(creation),ctypes.byref(exit_time),
                                        ctypes.byref(kernel),ctypes.byref(user)),"HOLD_PROCESS_UNAVAILABLE")
        h.require(gg._path_identity(Path(name.value))==runtime.initial,"HOLD_PROCESS_IMAGE_MISMATCH")
        start=(creation.dwHighDateTime<<32)|creation.dwLowDateTime
        return h.identity(["Windows",pid,start,runtime.sha256])
    finally:
        k.CloseHandle(handle)


def process_witness(pid, runtime, *, system=None):
    """Explicit already-running process only. Neither executable image memory nor residency proof."""
    h.require(type(pid) is int and 0<pid<=0xffffffff,"HOLD_PROCESS_ID")
    system=system or platform.system()
    probe={"Linux":linux_birth,"Windows":windows_birth}.get(system)
    h.require(probe is not None,"HOLD_PROCESS_PROBE_UNSUPPORTED")
    runtime.check()
    first=probe(pid,runtime)
    runtime.check(full=True)
    h.require(probe(pid,runtime)==first,"HOLD_PROCESS_CHANGED")
    return dict(status="PROCESS_IMAGE_FILE_MATCH",process_sha256=first,
                loaded_modules="NOT_VERIFIED",resident_models="UNKNOWN",authority=False)


def artifact_probe(runtime, expected, pid=None):
    h.require(runtime.sha256==expected,"HOLD_RUNTIME_IDENTITY")
    header=native_header(runtime.stream,runtime.initial[2])
    runtime.check()
    match=native_match(header,platform.system(),platform.machine())
    result=dict(status="NATIVE_HEADER_MATCH" if match else "HOLD_NATIVE_HOST_MISMATCH",
                runtime_sha256=runtime.sha256,artifact_bytes=runtime.initial[2],native_header=header,
                abi="NOT_VERIFIED",backend_capabilities="NOT_VERIFIED",authority=False)
    if pid is not None and match:
        try:
            result["process"]=process_witness(pid,runtime)
        except (OSError,ValueError,TypeError,IndexError,AttributeError) as exc:
            result["process"]=dict(status="HOLD_PROCESS_WITNESS",error_type=type(exc).__name__)
    else:
        result["process"]=dict(status="NOT_REQUESTED" if pid is None else "HOLD_NATIVE_HOST_MISMATCH")
    return result


def route_strategy_sha256(route):
    """Reuse Navigator/PolicyMemory's exact execution-relevant contract digest."""
    backend=route.backend(lambda:{})
    return h.plan_contract_sha256(dict(model_sha256=route.model.source_sha256,map_sha256=route.model.map_sha256,
        runtime_sha256=route.runtime_sha256,hardware_sha256=route.hardware_sha256,volume_sha256=route.volume_sha256,
        workload_id=route.workload.id,role=route.role,prompt_tokens=route.workload.prompt_tokens,
        output_tokens=route.workload.output_tokens,route=route.name,scope=route.scope,device=route.device,
        schedule=route.schedule,need_bytes=backend.need_bytes,resident_bytes=backend.resident_bytes,
        io_policy=route.io_policy,cache_bytes=route.cache_bytes,prefetch_bytes=route.prefetch_bytes,
        planned_moves=route.moves))


def assess_engine_observation(binding, route, observation):
    """Check a future trusted observer contract, never authenticate caller evidence or admit.

    No CLI accepts these dictionaries. Real provider-specific observer/transport and
    independent ABI/process/allocator verification are still mandatory. Fit arithmetic only.
    """
    try:
        h.require(type(route) is h.Route and route.admitted is False,"HOLD_ROUTE_NOT_CANDIDATE")
        route.validate()
        keys=("model_sha256","map_sha256","runtime_sha256","hardware_sha256","volume_sha256",
              "process_sha256","workload_id","adapter_sha256","strategy_sha256")
        h.require(all(h.digest(binding.get(k)) for k in keys),"HOLD_PILOT_IDENTITY")
        exact=dict(model_sha256=route.model.source_sha256,map_sha256=route.model.map_sha256,
                   runtime_sha256=route.runtime_sha256,hardware_sha256=route.hardware_sha256,
                   volume_sha256=route.volume_sha256,workload_id=route.workload.id,
                   scope=route.scope, role=route.role,prompt_tokens=route.workload.prompt_tokens,
                   output_tokens=route.workload.output_tokens,device=route.device,
                   strategy_sha256=route_strategy_sha256(route))
        h.require(all(binding.get(k)==v for k,v in exact.items()),"HOLD_ROUTE_BINDING")
        h.require(observation.get("protocol")==OBSERVER and observation.get("binding")==binding
                  and observation.get("origin")=="LIVE_ENGINE"
                  and observation.get("session")==binding.get("session")
                  and h.digest(binding.get("session")) and type(binding.get("architecture")) is str
                  and 0<len(binding["architecture"])<=64, "HOLD_OBSERVER_BINDING")
        capability=observation["capabilities"]
        h.require(capability==dict(provider="LOCAL_GGUF",adapter_sha256=binding["adapter_sha256"],
                                  input_format="GGUF_V3_LE",architecture=binding["architecture"],
                                  device=route.device,abi_status="VERIFIED_BY_PROVIDER_OBSERVER"),
                  "HOLD_PROVIDER_ABI")
        sample=observation["budget"]
        at=sample.get("at")
        h.require(h.number(at) and 0<=time.monotonic()-at<=2
                  and observation.get("at")==at,"HOLD_OBSERVATION_STALE")
        state=observation["lifecycle"]
        h.require(state==dict(session=binding["session"],process_sha256=binding["process_sha256"],
                             state="EMPTY",resident_models=0,pending_operations=0,native_lease=None,at=at)
                  and type(state["resident_models"]) is int and type(state["pending_operations"]) is int,
                  "HOLD_LIFECYCLE_NOT_EMPTY")
        h.require(sample.get("origin")=="LIVE_ENGINE" and sample.get("budget_origin")=="LIVE_ENGINE_BUDGET"
                  and all(sample.get(k)==binding[k] for k in keys)
                  and sample.get("engine_session")==binding["session"]
                  and sample.get("scope")==route.scope,"HOLD_ENGINE_BUDGET_BINDING")
        # No admitted route is returned or installed. This ephemeral descriptor serves only
        # COG004's existing fit predicate and cannot invoke its blocked backend.
        candidate=replace(route,admitted=True,sample=lambda:dict(sample))
        ok,reason,_=h.fit_route(candidate,route.hardware_sha256)
        if not ok:
            return dict(status="HOLD_ENGINE_FIT",reason=reason,authority=False)
        return dict(status="OBSERVATION_CONTRACT_MATCH_NOT_ADMITTED",authority=False,
                    proof_origin="CALLER_SUPPLIED_NOT_AUTHENTICATED",real_dispatches=0)
    except (ValueError,OSError,TypeError,KeyError,AttributeError) as exc:
        return dict(status="HOLD_ENGINE_OBSERVATION",reason=str(exc) if isinstance(exc,ValueError) else type(exc).__name__,
                    authority=False)


def qualify(folder, *, provider=None, runtime=None, runtime_sha256=None, pid=None, model=None,
            full_hash=False, model_sha256=None):
    h.require((runtime is None and runtime_sha256 is None and pid is None and provider is None)
              or (runtime is not None and h.digest(runtime_sha256) and provider=="LOCAL_GGUF"),
              "HOLD_EXPLICIT_RUNTIME_IDENTITY")
    h.require(not full_hash or model is not None,"HOLD_MODEL_PATH")
    h.require(model_sha256 is None or (model is not None and full_hash and h.digest(model_sha256)),
              "HOLD_EXPECTED_MODEL_IDENTITY")
    host=hd.discover(folder)
    checks={"runtime":{"status":"NOT_REQUESTED"},"model":{"status":"NOT_REQUESTED"}}
    with ExitStack() as stack:
        if runtime is not None:
            try:
                # Explicit digest + existing file path authorizes streaming within C13 envelope.
                rt=stack.enter_context(bridge.HeldFile(runtime,runtime_max_bytes=gg.MAX_FILE))
                checks["runtime"]=artifact_probe(rt,runtime_sha256,pid)
            except (OSError,ValueError,TypeError,KeyError) as exc:
                checks["runtime"]=dict(status="HOLD_RUNTIME_METADATA",error_type=type(exc).__name__)
        if model is not None:
            try:
                if full_hash:
                    held=stack.enter_context(bridge.HeldFile(model,model=True))
                    mapped=held.model_map
                    binding=h.Model.from_map(mapped)
                    h.require(model_sha256 is None or binding.source_sha256==model_sha256,"HOLD_MODEL_IDENTITY")
                    checks["model"]=dict(status="FULL_MAP_MATCH" if model_sha256 else "FULL_MAP_IDENTIFIED",
                                         source_sha256=binding.source_sha256,map_sha256=binding.map_sha256,
                                         architecture=mapped["architecture"],expected_digest_matched=model_sha256 is not None)
                else:
                    checks["model"]=bridge.metadata_probe(model)
            except (OSError,ValueError,TypeError,KeyError) as exc:
                checks["model"]=dict(status="HOLD_MODEL_METADATA",error_type=type(exc).__name__)
    return dict(schema=SCHEMA,status="HOLD_REAL_PROVIDER_NOT_QUALIFIED",host=host,checks=checks,
                catalog=bridge.catalog(),provider_protocol="HOLD_NO_LIVE_OBSERVER",
                engine_budget="HOLD_NO_AUTHENTICATED_ENGINE_BUDGET",
                lifecycle="HOLD_NO_AUTHENTICATED_RESIDENCY_PROOF",reservation="NOT_CREATED",
                neural_inference="NOT_RUN",real_dispatches=0,qualification="NOT_RUN")


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder",type=Path,required=True)
    parser.add_argument("--provider",choices=("LOCAL_GGUF",))
    parser.add_argument("--runtime",type=Path)
    parser.add_argument("--runtime-sha256")
    parser.add_argument("--pid",type=int,help="explicit already-running process; no process launch")
    parser.add_argument("--model",type=Path)
    parser.add_argument("--full-hash",action="store_true")
    parser.add_argument("--model-sha256")
    parser.add_argument("--output",type=Path,help="create-only local JSON")
    a=parser.parse_args(argv)
    try:
        report=qualify(a.folder,provider=a.provider,runtime=a.runtime,runtime_sha256=a.runtime_sha256,
                       pid=a.pid,model=a.model,full_hash=a.full_hash,model_sha256=a.model_sha256)
        encoded=json.dumps(report,sort_keys=True,ensure_ascii=True,allow_nan=False)
        if a.output:
            with a.output.open("x",encoding="utf-8") as f:
                f.write(encoded+"\n")
        print(encoded)
    except (OSError,ValueError,TypeError,KeyError) as exc:
        print(json.dumps(dict(schema=SCHEMA,status="HOLD_PILOT",error_type=type(exc).__name__)))
    return 2  # actual backend qualification and dispatch always HOLD


if __name__=="__main__":
    raise SystemExit(main())
