"""G15.1 model-free capability bridge for G15R. No downloads, inference or dispatch.
The first admitted observation provider is the already pinned b13667 Windows-x64 CPU
bundle; hardware inventory does not imply other runtime/device support. No caller
receipt/JSON, arbitrary executable or provider plugin is an admission input.
"""
from contextlib import ExitStack
from dataclasses import asdict
import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import time

if __name__=='__main__':sys.path.insert(0,str(Path(__file__).resolve().parent))
import universal_placement as u

SCHEMA='BCE-GENESIS-G15.1-1'
ARCHIVE='1210d24cd62458225181108ebd71fb80ae58765ff018ebd0865d6577dce6cd91'
SERVER='9bffa472725bde2de0cf2935dfbef978aa3a49e7f10c68093680f90bdae0dd81'
CPU_ASSET='llama-b13667-bin-win-cpu-x64.zip'
GPU_ASSET='llama-b13667-bin-win-vulkan-x64.zip'
CONTEXTS=u.CONTEXTS
GIB,MIB=u.GIB,u.MIB
MAX_WITNESS=65536
MAX_PROBE_SECONDS=210
PROFILE_DEADLINE_SECONDS=100
need=u.need


def _imports():
    for p in (u.ANN,u.RACA):
        if str(p) not in sys.path:sys.path.insert(0,str(p))


def _canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def _zero(d,*keys):
    return all(type(d.get(k)) is int and d[k]==0 for k in keys)


def _windows_x64():
    return platform.system()=='Windows' and platform.machine().lower() in ('amd64','x86_64')


def _same_host(a,b):
    # Mutable RAM/commit/storage must be freshly sampled, not compared for equality.
    return (a.cpu_sha256,a.volume_sha256,a.work_volume_sha256,a.ram_total,a.cores)==(
            b.cpu_sha256,b.volume_sha256,b.work_volume_sha256,b.ram_total,b.cores)


def _guard_budget(host):
    need(host.valid(time.monotonic_ns(),False),'HOLD_HOST_SNAPSHOT')
    m,floors=u.margins(host.budget(),True)
    # Original model-free WinJob guard independently requires 2 GiB beyond floors.
    need(m['ram']>=2*GIB and m['commit']>=2*GIB and
         host.storage>=floors['storage']+u.RUNTIME_EXPANSION,'HOLD_ORIGINAL_PREFLIGHT_RESERVE')


def _check_witness(r,host):
    """Validate direct owned worker result. Parsing is not authentication of external JSON."""
    need(type(r) is dict and r.get('schema')==SCHEMA and r.get('status')=='CPU_NATIVE_MODEL_FREE_PASS'
         and r.get('archive_sha256')==ARCHIVE and r.get('runtime_sha256')==SERVER
         and r.get('release')=='b13667' and r.get('authority') is False
         and _zero(r,'model_downloads','model_loads','real_dispatches'),'HOLD_NATIVE_WITNESS')
    options,guard,native=(r.get(k) for k in ('options','guard','native'))
    need(all(type(x) is dict for x in (options,guard,native)),'HOLD_WITNESS_SCHEMA')
    need(options.get('status')=='PINNED_RUNTIME_OPTIONS_PASS' and options.get('version_exit') is True,
         'HOLD_RUNTIME_OPTIONS')
    need(guard.get('status')=='HOST_JOB_GUARD_PASS' and _zero(guard,'active_processes_after','model_loads')
         and type(guard.get('job_limit_bytes')) is int and guard['job_limit_bytes']==2*GIB,'HOLD_JOB_GUARD')
    need(native.get('status')=='NATIVE_CPU_ABI_ALLOCATOR_PASS' and native.get('archive_sha256')==ARCHIVE
         and native.get('release')=='b13667' and native.get('authority') is False
         and _zero(native,'model_loads','real_dispatches')
         and native.get('engine_model_budget')=='HOLD_MODEL_WORKLOAD_UNQUALIFIED'
         and type(native.get('requested_bytes')) is int and native['requested_bytes']==MIB
         and type(native.get('allocated_bytes')) is int and MIB<=native['allocated_bytes']<=16*MIB
         and all(native.get(k)=='RETURNED' for k in ('buffer_clear','buffer_free','backend_free','llama_backend_free')),
         'HOLD_NATIVE_ALLOCATOR')
    dll=native.get('dll_sha256');devices=native.get('devices')
    need(type(dll) is dict and set(dll)=={'ggml-base.dll','ggml.dll','llama.dll'}
         and all(u.digest(v) for v in dll.values()),'HOLD_NATIVE_DLLS')
    need(type(devices) is list and 1<=len(devices)<=64 and all(type(d) is dict for d in devices)
         and all(type(d.get('index')) is int for d in devices)
         and [d['index'] for d in devices]==list(range(len(devices))),'HOLD_DEVICE_REGISTRY')
    cpu=[d for d in devices if d.get('kind')=='CPU']
    need(len(cpu)==1,'HOLD_CPU_DEVICE_IDENTITY')
    threads=min(host.cores,8)
    expected=[[c,t] for c in CONTEXTS for t in range(1,threads+1)]
    profiles=r.get('profiles')
    need(type(profiles) is list and all(type(p) is list and len(p)==2 and all(type(x) is int for x in p) for p in profiles)
         and profiles==expected,'HOLD_PROFILE_MATRIX')
    return threads,cpu[0]['index']


def _make_cpu(receipt,host):
    threads,index=_check_witness(receipt,host)
    need(host.valid(time.monotonic_ns(),False),'HOLD_HOST_SNAPSHOT')
    # CPU has no separate VRAM device in the original G15R contract. Bind the native
    # registry index and native DLL identities to the exact CPU/volumes and fresh epoch.
    witness=hashlib.sha256(_canonical(dict(receipt=receipt,cpu_index=index,host=asdict(host)))).hexdigest()
    cap=u.Capability('CPU','CPU',SERVER,host.cpu_sha256,host.volume_sha256,witness,
                     host.sample_ns,threads,CONTEXTS,'BACKEND_WITNESSED',host.work_volume_sha256)
    need(cap.reason(host,time.monotonic_ns(),False) is None,'HOLD_CAPABILITY_BINDING')
    return cap


def _worker(archive,stage,threads):
    """Only invoked by the owned child; use original archive, parser, Job and ABI probes."""
    _imports()
    import real_model_probe as real
    import ggml_native_probe as native
    import alpha_pilot as pilot
    from backend_bridge import HeldFile
    from product_settings import safe_chain
    need(_windows_x64() and 1<=threads<=8,'HOLD_PINNED_BUILD_HOST')
    safe_chain(archive);safe_chain(stage)
    need(native.ARCHIVE_SHA==ARCHIVE and real.SERVER_SHA==SERVER
         and pilot.CONTEXT_PROFILES==CONTEXTS,'HOLD_ORIGINAL_PROFILE_PINS')
    pre=real.runtime_preflight(archive,stage)
    need(pre.get('runtime_sha256')==SERVER and pre.get('archive_sha256')==ARCHIVE
         and _zero(pre,'model_downloads','model_loads','requests_inference','real_dispatches'),
         'HOLD_RUNTIME_PREFLIGHT')
    # Reuse the one private extraction from original runtime_preflight.
    folders=list(stage.glob('ann-options-*'))
    need(len(folders)==1,'HOLD_RUNTIME_EXTRACTION_IDENTITY')
    matches=list((folders[0]/'runtime').rglob('ggml.dll'))
    need(len(matches)==1,'HOLD_RUNTIME_EXTRACTION_IDENTITY')
    folder=matches[0].parent;cache=folders[0]/'empty-cache'
    env=real.environment(cache);profiles=[]
    deadline=time.monotonic()+PROFILE_DEADLINE_SECONDS
    with HeldFile(folder/'llama-server.exe',runtime_max_bytes=real.bridge.gg.MAX_FILE) as runtime:
        need(runtime.sha256==SERVER,'HOLD_PINNED_SERVER_DIGEST')
        for c in CONTEXTS:
            for t in range(1,threads+1):
                # --version exits inside the original argument parser before server init.
                need(time.monotonic()<deadline,'HOLD_PROFILE_PROBE_DEADLINE')
                flags=pilot.product_flags(c,t)
                need(flags[flags.index('--n-gpu-layers')+1]=='0','HOLD_CPU_PROFILE')
                subprocess.run([str(runtime.path),*flags,'--version'],cwd=folder,env=env,
                               stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                               timeout=20,check=True)
                profiles.append([c,t])
        runtime.check(full=True)
        abi=native.native_probe(folder)
        runtime.check(full=True)
    return dict(schema=SCHEMA,status='CPU_NATIVE_MODEL_FREE_PASS',release=native.TAG,
                archive_sha256=ARCHIVE,runtime_sha256=SERVER,options=dict(status=pre['status'],version_exit=pre['version_exit']),
                guard=pre['host_guard'],native=abi,profiles=profiles,model_downloads=0,model_loads=0,real_dispatches=0,authority=False)


def _probe_cpu(archive,work,threads):
    # No receipt may be supplied by the caller. Child exit is required before
    # consuming its bounded result or deleting loaded DLLs / private extraction.
    _imports()
    from real_model_probe import environment
    with tempfile.TemporaryDirectory(prefix='g151-capability-',dir=work) as td:
        stage=Path(td);result=stage/'witness.json'
        empty=stage/'worker-cache';empty.mkdir()
        proc=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--worker',
                             str(archive),str(stage),str(threads)],cwd=stage,env=environment(empty),
                            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                            timeout=MAX_PROBE_SECONDS,check=False)
        need(result.is_file() and 0<result.stat().st_size<=MAX_WITNESS,'HOLD_NATIVE_WORKER_RESULT')
        with result.open('rb') as f:raw=f.read(MAX_WITNESS+1)
        need(len(raw)<=MAX_WITNESS,'HOLD_NATIVE_WORKER_RESULT')
        witness=json.loads(raw)
        if proc.returncode!=0:
            reason=witness.get('status') if type(witness) is dict else None
            raise ValueError(reason if type(reason) is str and re.fullmatch(r'HOLD_[A-Z0-9_]{1,100}',reason) else 'HOLD_NATIVE_WORKER_EXIT')
        return witness


def _paths(runtime_dir,model_folder,work):
    _imports()
    from product_settings import safe_chain
    paths=tuple(Path(p).absolute() for p in (runtime_dir,model_folder,work))
    for p in paths:
        safe_chain(p);need(p.is_dir(),'HOLD_DIRECTORY')
    return paths


def _status(reason,**extra):
    return dict(schema=SCHEMA,status=reason,registered_capabilities=0,authority=False,model_downloads=0,
                model_loads=0,real_dispatches=0,physical_qualification='NOT_RUN',product_decision='NO_CHANGE',
                gpu='HOLD_EXACT_DEVICE_AND_MEMORY_BINDING',**extra)


def bridge(runtime_dir,model_folder,work,*,model_paths=(),role='Rapid',prompt_tokens=None,
           output_tokens=None,context=None,threads=None,device='AUTO',allow_model_alternatives=False):
    """Auto-detect an existing known runtime in the supplied directory, optionally
    feed fully held owner models into G15R. No silent fallback when GPU is requested.
    The returned capability is single-use advice, never inference authority.
    """
    started=time.perf_counter_ns()
    try:
        need(device in ('AUTO','CPU','GPU'),'HOLD_DEVICE_POLICY')
        need(type(model_paths) is tuple and len(model_paths)<=u.MAX_MODELS and type(allow_model_alternatives) is bool,
             'HOLD_MODEL_ROSTER')
        runtime_dir,model_folder,work=_paths(runtime_dir,model_folder,work)
        archive=runtime_dir/CPU_ASSET
        if device=='GPU':return _status('HOLD_GPU_BACKEND_UNBOUND')
        if not archive.is_file():return _status('HOLD_RUNTIME_MISSING')
        need(_windows_x64(),'HOLD_PINNED_BUILD_HOST')
        _imports()
        from backend_bridge import HeldFile
        from product_settings import safe_chain
        safe_chain(archive)
        with ExitStack() as stack:
            runtime=stack.enter_context(HeldFile(archive,runtime_max_bytes=128*MIB))
            need(runtime.sha256==ARCHIVE,'HOLD_ARCHIVE_DIGEST')
            held=[];models=[]
            for path in model_paths:
                path=Path(path).absolute();safe_chain(path)
                need(path.parent==model_folder,'HOLD_MODEL_VOLUME_SCOPE')
                source=stack.enter_context(HeldFile(path,model=True))
                held.append(source);models.append(u.model_from_held(source,role))
            before=u.capture_host(model_folder,work);_guard_budget(before)
            r=_probe_cpu(archive,work,min(before.cores,8))
            _check_witness(r,before)
            runtime.check(full=True)
            for source in held:source.check(full=True)
            # Sample only AFTER native worker release and slow full digests.
            host=u.capture_host(model_folder,work)
            need(_same_host(before,host),'HOLD_HOST_IDENTITY_CHANGED')
            _guard_budget(host)
            runtime.check()
            for source in held:source.check()
            cap=_make_cpu(r,host)
            plan=None
            if models:
                plan=u.propose(host,tuple(models),(cap,),prompt_tokens=prompt_tokens,output_tokens=output_tokens,
                               context=context,threads=threads,device=device,allow_model_alternatives=allow_model_alternatives)
            return dict(schema=SCHEMA,status='PASS_SCOPED_MODEL_FREE_CPU_CAPABILITY',registered_capabilities=1,
                        capability=asdict(cap),host=asdict(host),native_witness=r,plan=plan,
                        gpu='HOLD_EXACT_DEVICE_AND_MEMORY_BINDING',vulkan_archive_present=(runtime_dir/GPU_ASSET).is_file(),
                        other_apis='HOLD_NO_QUALIFIED_CAPABILITY_PROVIDER',profile_scope='PARSER_ONLY_NO_MODEL_LOAD',
                        budget_scope='ACTUAL_OS_SAMPLE_MODEL_PLACEMENT_ESTIMATE_ONLY',worker_released=True,
                        elapsed_ns=time.perf_counter_ns()-started,authority=False,model_downloads=0,model_loads=0,
                        real_dispatches=0,physical_qualification='NOT_RUN',product_decision='NO_CHANGE')
    except (OSError,ValueError,TypeError,KeyError,AttributeError,RuntimeError,subprocess.SubprocessError) as exc:
        reason=str(exc)
        return _status(reason if re.fullmatch(r'HOLD_[A-Z0-9_]{1,100}',reason) else 'HOLD_'+type(exc).__name__.upper(),
                       elapsed_ns=time.perf_counter_ns()-started)


def main():
    if len(sys.argv)==5 and sys.argv[1]=='--worker':
        archive,stage=Path(sys.argv[2]),Path(sys.argv[3])
        # -I makes the worker immune to PYTHONPATH; its own reviewed source dir
        # is deliberately inserted by the launcher at module startup.
        try:r=_worker(archive,stage,int(sys.argv[4]));code=0
        except Exception as exc:
            reason=str(exc);r=dict(status=reason if re.fullmatch(r'HOLD_[A-Z0-9_]{1,100}',reason) else 'HOLD_'+type(exc).__name__.upper());code=2
        with (stage/'witness.json').open('xb') as f:f.write(_canonical(r))
        return code
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime-dir',required=True,type=Path)
    parser.add_argument('--model-folder',required=True,type=Path)
    parser.add_argument('--work',required=True,type=Path)
    parser.add_argument('--require-cpu-witness',action='store_true')
    a=parser.parse_args()
    result=bridge(a.runtime_dir,a.model_folder,a.work)
    print('G151_RESULT '+json.dumps(result,sort_keys=True),flush=True)
    return 2 if a.require_cpu_witness and result['registered_capabilities']!=1 else 0


if __name__=='__main__':sys.exit(main())
