"""G16.3 diagnostic only: Linux address-space containment and OS I/O visibility.

No new admission route, global sysctl change, cache flush, trained model, GPU
dispatch, acquisition, or product policy change. Exact tiny authored fixture only.
"""
import errno
import hashlib
import json
import mmap
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[3]
TINY=ROOT/'research/mb2-neural/c15/tiny-mixed.bcebrain'
SHA='233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911'
OUTPUT='53b308046124ecf50e252cc037511b4ce762994f12241e189e3299ec0af370dc'
CAP=256*1024**2
IO_KEYS=('rchar','syscr','read_bytes')
MEM_KEYS=('MemTotal','MemAvailable','CommitLimit','Committed_AS')


def need(ok,reason):
    if not ok:raise ValueError(reason)


def parse_counters(text,keys,unit=None):
    v={}
    for line in text.splitlines():
        k,sep,raw=line.partition(':')
        if k not in keys:continue
        fields=raw.split()
        need(sep and k not in v and len(fields)==(2 if unit else 1)
             and fields[0].isascii() and fields[0].isdigit()
             and (unit is None or fields[1]==unit),'HOLD_COUNTER_FORMAT')
        v[k]=int(fields[0])*(1024 if unit=='kB' else 1)
    need(set(v)==set(keys),'HOLD_COUNTER_MISSING')
    return v


def delta(before,after,keys):
    need(all(type(before.get(k)) is int and type(after.get(k)) is int
             and 0<=before[k]<=after[k] for k in keys),'HOLD_COUNTER_REVISION')
    return {k:after[k]-before[k] for k in keys}


def proc_io():
    return parse_counters(Path('/proc/self/io').read_text(),IO_KEYS)


def kernel_mode(raw):
    need(raw.strip() in ('0','1','2'),'HOLD_OVERCOMMIT_MODE')
    return {'0':'HEURISTIC','1':'ALWAYS_OVERCOMMIT','2':'STRICT_ACCOUNTING'}[raw.strip()]


def host():
    mem=parse_counters(Path('/proc/meminfo').read_text(),MEM_KEYS,'kB')
    mode=kernel_mode(Path('/proc/sys/vm/overcommit_memory').read_text())
    # Existing COG004 leaves Linux commit unknown. Do not use global accounting
    # numbers as a guaranteed per-engine commit budget, even in strict mode.
    sys.path.insert(0,str(ROOT/'research/bce-executable-memory/BCE-RACA'))
    try:
        from cog004_resources import sample
        original=sample(TINY.parent)
    finally:sys.path.pop(0)
    return dict(kernel_overcommit=mode,global_memory_counters=mem,
                original_commit_available=original['commit'],engine_commit='UNVERIFIED',
                original_live_admission='HOLD_COMMIT_UNKNOWN' if original['commit'] is None else 'RECHECK_ORIGINAL_HOST',
                scope='OS_GLOBAL_COUNTERS_NOT_ENGINE_ADMISSION')


def cgroup():
    # Only an unambiguous default cgroup2 mount rooted at /, no guessing of
    # namespace-relative coordinates and no creation/modification of cgroups.
    try:
        membership=[l.partition('0::')[2] for l in Path('/proc/self/cgroup').read_text().splitlines() if l.startswith('0::')]
        mounts=[]
        for line in Path('/proc/self/mountinfo').read_text().splitlines():
            left,sep,right=line.partition(' - ')
            a=left.split();b=right.split()
            if sep and len(a)>=6 and b and b[0]=='cgroup2' and a[3]=='/' and a[4]=='/sys/fs/cgroup':
                mounts.append(Path(a[4]))
        if len(membership)!=1 or len(mounts)!=1:return {'status':'OPAQUE'}
        rel=Path(membership[0]);need(rel.is_absolute() and '..' not in rel.parts,'HOLD_CGROUP_PATH')
        leaf=mounts[0].joinpath(*rel.parts[1:]);need(leaf.is_dir(),'HOLD_CGROUP_PATH')
        vals=[]
        for p in (leaf,*leaf.parents):
            if p==mounts[0].parent:break
            raw=(p/'memory.max').read_text().strip()
            need(raw=='max' or raw.isascii() and raw.isdigit(),'HOLD_CGROUP_BOUND')
            vals.append(None if raw=='max' else int(raw))
            if p==mounts[0]:break
        cur=(leaf/'memory.current').read_text().strip()
        need(cur.isascii() and cur.isdigit(),'HOLD_CGROUP_CURRENT')
        finite=[x for x in vals if x is not None]
        return dict(status='OBSERVED_CGROUP_V2',ancestor_levels=len(vals),
                    effective_memory_max_bytes=min(finite) if finite else None,
                    leaf_memory_current_bytes=int(cur),delegated_child_capability='NOT_TESTED')
    except (OSError,ValueError):return {'status':'OPAQUE'}


def storage():
    st=TINY.stat();major,minor=os.major(st.st_dev),os.minor(st.st_dev)
    raw=None
    try:
        v=(Path('/sys/dev/block')/f'{major}:{minor}'/'queue/rotational').read_text().strip()
        if v in ('0','1'):raw=int(v)
    except OSError:pass
    return dict(block_device_major=major,block_device_minor=minor,kernel_rotational_flag=raw,
                physical_medium='UNATTESTED',scope='VIRTUAL_OR_KERNEL_BLOCK_METADATA_NOT_PHYSICAL_DEVICE')


def accelerator():
    render=Path('/dev/dri')
    nodes=list(render.glob('renderD*')) if render.is_dir() else []
    nv=list(Path('/dev').glob('nvidia[0-9]*'))
    return dict(render_device_nodes=len(nodes),nvidia_device_nodes=len(nv),
                accelerator_capability='UNVERIFIED',gpu_transfer='UNSUPPORTED_BY_C17',
                scope='VISIBLE_OS_NODES_NOT_BACKEND_CAPABILITY')


def child():
    import resource
    # A child-only hard address-space ceiling is exact, but is NOT system commit,
    # physical RAM, page-cache or GPU memory authority.
    inherited=resource.getrlimit(resource.RLIMIT_AS)
    need(inherited[1]==resource.RLIM_INFINITY or inherited[1]>=CAP,'HOLD_INHERITED_LIMIT')
    resource.setrlimit(resource.RLIMIT_AS,(CAP,CAP))
    need(resource.getrlimit(resource.RLIMIT_AS)==(CAP,CAP),'HOLD_NATIVE_LIMIT')
    try:
        buf=mmap.mmap(-1,CAP+mmap.PAGESIZE,access=mmap.ACCESS_WRITE)
    except OSError as exc:
        need(exc.errno==errno.ENOMEM,'HOLD_NATIVE_LIMIT_ERROR')
    else:
        buf.close();raise ValueError('HOLD_OVERSIZE_MAPPING_NOT_DENIED')
    import neural_memory as memory
    need(memory.sha(TINY)==SHA,'HOLD_FIXTURE_CUSTODY')
    start_io=proc_io();started=time.perf_counter_ns()
    run=memory.generate(TINY,SHA,'ab',3,cache_bytes=0,read_ahead_cap=4)
    elapsed=time.perf_counter_ns()-started;end_io=proc_io()
    x=run['generation'];r=run['memory']
    out=hashlib.sha256(memory.canonical({k:x[k] for k in ('prompt_ids','selected_ids','generated_ids','text','stop_reason')})).hexdigest()
    need(out==OUTPUT and r['released'] is True and r['read_calls']==84
         and r['raw_bytes']==r['decoded_raw_bytes']==237472,'HOLD_FIXTURE_PARITY')
    need(resource.getrlimit(resource.RLIMIT_AS)==(CAP,CAP),'HOLD_NATIVE_LIMIT_CHANGED')
    stat=parse_counters(Path('/proc/self/status').read_text(),('VmPeak','VmHWM'),'kB')
    peak=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)*1024
    need(0<stat['VmPeak']<=CAP and 0<peak<=CAP,'HOLD_ADDRESS_SPACE_WITNESS')
    return dict(status='PASS_SCOPED_LINUX_CAPPED_AUTHORED_FIXTURE',address_space_hard_bytes=CAP,
                oversized_mapping='ENOMEM',peak_rss_bytes=peak,vm_peak_bytes=stat['VmPeak'],
                vm_hwm_bytes=stat['VmHWM'],fixture_sha256=SHA,output_sha256=out,
                logical_tensor_read_calls=r['read_calls'],logical_tensor_bytes=r['raw_bytes'],
                integrity_read_bytes=r['reader_integrity_read_bytes'],released=True,elapsed_ns=elapsed,
                os_process_io_delta=delta(start_io,end_io,IO_KEYS),
                io_scope='PROCESS_WINDOW_INCLUDES_VERIFICATION_NOT_EXACT_TENSOR_OR_PHYSICAL_MEDIUM',
                admission='DIAGNOSTIC_AUTHORED_FIXTURE_NOT_G16_2_LIVE_ADMISSION',authority=False)


def probe():
    need(sys.platform.startswith('linux'),'HOLD_LINUX_REQUIRED')
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    start=time.perf_counter_ns()
    h=host();cg=cgroup();sd=storage();gpu=accelerator()
    result=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--child'],
                          env=env,capture_output=True,timeout=45,check=True)
    need(0<len(result.stdout)<=16384,'HOLD_CHILD_RECEIPT_BOUND')
    c=json.loads(result.stdout)
    need(c.get('status')=='PASS_SCOPED_LINUX_CAPPED_AUTHORED_FIXTURE' and c.get('address_space_hard_bytes')==CAP
         and c.get('oversized_mapping')=='ENOMEM' and c.get('fixture_sha256')==SHA
         and c.get('output_sha256')==OUTPUT and c.get('released') is True,'HOLD_CHILD_RECEIPT')
    return dict(schema='BCE-GENESIS-G16.3-DIAGNOSTIC-1',status='PASS_NEW_CAPABILITY_EVIDENCE',
                host=h,cgroup=cg,storage=sd,accelerator=gpu,child=c,child_exit=result.returncode,
                total_ns=time.perf_counter_ns()-start,trained_model='NOT_RUN',gpu='NOT_RUN',
                physical_ssd='UNOBSERVED',product_decision='NO_CHANGE',authority=False)


if __name__=='__main__':
    if sys.argv[1:]==['--child']:print(json.dumps(child(),sort_keys=True),flush=True)
    elif not sys.argv[1:]:print('G163_RESULT '+json.dumps(probe(),sort_keys=True),flush=True)
    else:raise SystemExit('unsupported arguments')
