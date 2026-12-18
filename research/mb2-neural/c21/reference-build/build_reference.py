#!/usr/bin/env python3
"""Local Linux build-only admission for the pinned upstream. No fetch/install/model operations."""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import signal
import stat
import subprocess
import sys
import time
from pathlib import Path

REVISION = '77d428cd108ce44220489bd8539ee296d18db498'
TREE = '77fafbee7b31b49223201f9213ffdfabcda47faf'
HERE = Path(__file__).resolve().parent
ON = ('GGML_CPU', 'FETCHCONTENT_FULLY_DISCONNECTED', 'FETCHCONTENT_UPDATES_DISCONNECTED',
      'CMAKE_EXPORT_COMPILE_COMMANDS')
OFF = tuple('''BUILD_SHARED_LIBS GGML_BACKEND_DL GGML_NATIVE GGML_BLAS GGML_OPENMP
GGML_OPENMP_FETCH GGML_ACCELERATE GGML_CPU_REPACK GGML_CPU_KLEIDIAI GGML_CPU_HBM GGML_CPU_ALL_VARIANTS
GGML_CUDA GGML_MUSA GGML_HIP GGML_HRX GGML_VULKAN GGML_WEBGPU GGML_ZDNN GGML_VIRTGPU GGML_VIRTGPU_BACKEND
GGML_METAL GGML_RPC GGML_SYCL GGML_OPENVINO GGML_ET GGML_ET_SYSEMU GGML_OPENCL GGML_HEXAGON GGML_ZENDNN
GGML_LLAMAFILE GGML_CCACHE GGML_BUILD_TESTS GGML_BUILD_EXAMPLES LLAMA_USE_SYSTEM_GGML LLAMA_BUILD_COMMON
LLAMA_BUILD_TESTS LLAMA_BUILD_TOOLS LLAMA_BUILD_EXAMPLES LLAMA_BUILD_SERVER LLAMA_BUILD_APP LLAMA_BUILD_UI
LLAMA_USE_PREBUILT_UI LLAMA_CONNECT LLAMA_BUILD_MTMD LLAMA_OPENSSL LLAMA_LLGUIDANCE'''.split())
FLAGS = dict.fromkeys(ON, 'ON') | dict.fromkeys(OFF, 'OFF')
EXPECTED_PROBE = {'kind':'MODEL_FREE_BUILD_PROBE', 'configured_parameters_match':True,
                  'gpu_offload_supported':False, 'model_loaded':False,
                  'context_created':False, 'inference':False}

class Hold(RuntimeError):
    pass

def require(condition, reason):
    if not condition:
        raise Hold(reason)

def sha256(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def clean_env():
    # Do not inherit compiler flags, package/loader overrides, credentials or Git config injection.
    return {'PATH': os.environ.get('PATH', os.defpath), 'LANG': 'C', 'LC_ALL':'C',
            'GIT_CONFIG_NOSYSTEM':'1', 'GIT_CONFIG_GLOBAL':os.devnull,
            'GIT_NO_LAZY_FETCH':'1', 'GIT_TERMINAL_PROMPT':'0', 'GIT_OPTIONAL_LOCKS':'0'}

def run(args, *, cwd=None, timeout=60, raw=False, logs=None):
    p = subprocess.Popen([str(x) for x in args], cwd=cwd, env=clean_env(),
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    try:
        stdout,stderr=p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try: os.killpg(p.pid,signal.SIGKILL)
        except ProcessLookupError: pass
        stdout,stderr=p.communicate()
        if logs: logs.write_bytes(stdout+b'\n--- STDERR ---\n'+stderr)
        raise
    if logs: logs.write_bytes(stdout+b'\n--- STDERR ---\n'+stderr)
    require(p.returncode == 0, f'{Path(str(args[0])).name} failed ({p.returncode}): '+stderr.decode(errors='replace')[-1000:])
    return stdout if raw else stdout.decode(errors='strict').strip()

def file_blob(path, mode):
    if mode == '120000':
        require(path.is_symlink(), 'expected tracked symlink')
        data = os.fsencode(os.readlink(path))
        return hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()
    require(mode in ('100644', '100755'), 'unsupported tracked entry (e.g. submodule)')
    st = path.lstat()
    require(stat.S_ISREG(st.st_mode), 'not a regular tracked file')
    require(bool(st.st_mode & stat.S_IXUSR) == (mode == '100755'), 'tracked executable bit changed')
    h = hashlib.sha1(f'blob {st.st_size}\0'.encode())
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()

def verify_source(source, git, revision=REVISION, tree=TREE):
    require(source.is_dir(), 'pinned source checkout unavailable')
    def g(*args, raw=False):
        return run([git, '-c','protocol.allow=never','-c','core.hooksPath=/dev/null','-c','core.fsmonitor=false',
                    '-C',source,*args], raw=raw, timeout=180)
    require(Path(g('rev-parse','--show-toplevel')).resolve() == source, 'source is not checkout root')
    require(g('rev-parse','HEAD') == revision, 'wrong upstream revision')
    require(g('rev-parse','HEAD^{tree}') == tree, 'wrong upstream tree')
    require(not g('ls-files','--others','-z',raw=True), 'unexpected untracked files (including ignored files)')
    require(not g('status','--porcelain=v1','--untracked-files=all'), 'modified checkout or index')
    records = g('ls-tree','-r','-z',revision,raw=True).split(b'\0')
    count = 0
    for record in filter(None, records):
        meta, name = record.split(b'\t',1)
        mode, typ, oid = meta.decode('ascii').split()
        require(typ == 'blob', 'non-blob dependency requires review')
        relative = Path(os.fsdecode(name))
        require(not relative.is_absolute() and '..' not in relative.parts, 'unsafe tree path')
        path = source / relative
        require(path.parent.resolve().is_relative_to(source), 'tracked parent escapes source')
        require(file_blob(path,mode) == oid, f'tracked blob mismatch: {relative}')
        count += 1
    require(count > 0, 'empty source tree')
    return {'revision':revision, 'tree':tree, 'tracked_blobs_verified':count}

def verify_cache(cache):
    values = {}
    for line in cache.splitlines():
        if line.startswith(('#','//')) or '=' not in line or ':' not in line.split('=',1)[0]:
            continue
        key, value = line.split('=',1)
        values[key.split(':',1)[0]] = value
    for key, expected in FLAGS.items():
        require(values.get(key) == expected, f'build flag mismatch: {key}: {values.get(key)} != {expected}')
    require(values.get('CMAKE_BUILD_TYPE') == 'Release', 'wrong build type')
    return {k: values[k] for k in sorted(FLAGS)}

def verify_probe(obj):
    # bool must not be substituted by 0/1 (Python treats equal numerically).
    require(isinstance(obj,dict) and obj.keys()==EXPECTED_PROBE.keys() and
            all(type(obj[k]) is type(v) and obj[k]==v for k,v in EXPECTED_PROBE.items()), 'invalid or non-CPU probe')

def verify_dependencies(ldd_text):
    deps = {}
    for line in ldd_text.splitlines():
        line=line.strip()
        if not line or line.startswith('linux-vdso.so.'):
            continue
        require('not found' not in line, 'missing runtime dependency')
        parts=line.split(' => ',1)
        path=Path(parts[-1].split(' (',1)[0].strip())
        require(path.is_absolute() and path.is_file(), 'unresolved dynamic dependency')
        name=parts[0] if len(parts)==2 else path.name
        # Native C/C++ toolchain only, no dynamically supplied llama/ggml or accelerators.
        require(re.fullmatch(r'(?:libc|libm|libstdc\+\+|libgcc_s|libpthread|libdl|librt|libatomic)\.so(?:\.\d+)*|ld-linux[^/]*\.so(?:\.\d+)*',name) is not None,
                f'unexpected linked dependency: {name}')
        deps[name]=sha256(path.resolve())
    require(deps, 'dynamic dependency list missing')
    return deps

def report_preflight(source):
    tools={name:shutil.which(name) for name in ('git','cmake','gcc','g++','make','ldd')}
    blockers=[]
    if platform.system() != 'Linux': blockers.append('Linux build recipe only')
    if not source.is_dir(): blockers.append('pinned source checkout unavailable')
    blockers += [f'{name} missing' for name,p in tools.items() if not p]
    return tools,blockers

def build(source, out, tools):
    require(not out.exists(), 'output already exists (no overwrite/retry)')
    require(not out.is_relative_to(source) and not source.is_relative_to(out) and not out.is_relative_to(HERE), 'output must be separate from source and harness')
    source_receipt=verify_source(source,tools['git'])
    out.mkdir(parents=False,exist_ok=False)
    b=out/'build'
    configure=[tools['cmake'],'-S',HERE,'-B',b,'-G','Unix Makefiles',f'-DLLAMA_SOURCE={source}',
               '-DCMAKE_BUILD_TYPE=Release',f'-DCMAKE_C_COMPILER={tools["gcc"]}',f'-DCMAKE_CXX_COMPILER={tools["g++"]}',
               f'-DCMAKE_MAKE_PROGRAM={tools["make"]}']+[f'-D{k}:BOOL={v}' for k,v in sorted(FLAGS.items())]
    started=time.monotonic()
    run(configure,timeout=180,logs=out/'configure.txt')
    cache=b/'CMakeCache.txt'
    effective=verify_cache(cache.read_text())
    run([tools['cmake'],'--build',b,'--target','bce-reference-build-probe','--parallel','2'],timeout=1800,logs=out/'build.txt')
    # Ensure no source changes or untracked downloads were introduced by build.
    require(verify_source(source,tools['git'])==source_receipt,'source changed during build')
    require(verify_cache(cache.read_text())==effective,'effective cache changed during build')
    exe=b/'bin'/'bce-reference-build-probe'
    require(exe.is_file() and not exe.is_symlink(), 'probe executable missing')
    binary_hash=sha256(exe)
    deps=verify_dependencies(run([tools['ldd'],exe]))
    obj=json.loads(run([exe,'--describe'],timeout=30)); verify_probe(obj)
    bad=subprocess.run([exe,'--invalid'],env=clean_env(),capture_output=True,timeout=30)
    require(bad.returncode==2 and not bad.stdout,'unexpected probe argument not refused')
    require(sha256(exe)==binary_hash,'binary changed after probe')
    receipt={'status':'BUILD_PROBE_PASS_HOLD_REFERENCE','upstream':source_receipt,
             'host':{'system':platform.system(),'machine':platform.machine(),'release':platform.release()},
             'tool_versions':{k:run([tools[k],'--version']).splitlines()[0] for k in ('gcc','g++','cmake','make','git')},
             'tool_binary_sha256':{k:sha256(Path(v).resolve()) for k,v in tools.items()},
             'flags':effective,'cache_sha256':sha256(cache),'compile_commands_sha256':sha256(b/'compile_commands.json'),
             'local_artifacts':{'probe_sha256':binary_hash,'size_bytes':exe.stat().st_size,
             'static_libraries':{str(p.relative_to(b)):sha256(p) for p in sorted(b.rglob('*.a'))}},
             'dependencies':deps,'probe':obj,'unexpected_argument_rejected':True,
             'harness_sha256':{p.name:sha256(p) for p in (HERE/'CMakeLists.txt',HERE/'reference_probe.cpp',HERE/'build_reference.py')},
             'logs_sha256':{p.name:sha256(p) for p in (out/'configure.txt',out/'build.txt')},
             'elapsed_seconds':round(time.monotonic()-started,3),'reference_evaluation_binary_admitted':False,
             'actual_model_context_parameters_verified':False,'independent_evaluator_admitted':False}
    (out/'build-probe-receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
    return receipt

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',required=True,type=Path)
    p.add_argument('--out',type=Path)
    p.add_argument('--build',action='store_true',help='only in an externally enforced offline environment')
    a=p.parse_args(); source=a.source.resolve()
    tools,blockers=report_preflight(source)
    if blockers:
        print(json.dumps({'status':'HOLD_REFERENCE','blockers':blockers,'available_tools':{k:bool(v) for k,v in tools.items()},'build_attempted':False},indent=2)); return 2
    try:
        if not a.build:
            print(json.dumps({'status':'SOURCE_READY_HOLD_REFERENCE','source':verify_source(source,tools['git']),'build_attempted':False},indent=2)); return 0
        require(a.out is not None,'--build requires --out')
        print(json.dumps(build(source,a.out.resolve(),tools),sort_keys=True,indent=2)); return 0
    except (Hold,OSError,ValueError,subprocess.TimeoutExpired) as e:
        print(json.dumps({'status':'HOLD_REFERENCE','reason':str(e)},indent=2)); return 2

if __name__=='__main__':
    sys.exit(main())
