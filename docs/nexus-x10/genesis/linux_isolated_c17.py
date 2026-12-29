"""G16.4 explicit Linux Atlas/C17 isolated worker, narrowly pinned tiny fixture.

Native single-process ceiling and ownership are independent of original host fit.
Never substitute RLIMIT_AS or global proc counters for original engine commit.
Contract probe is explicitly fixture-only, not a live-admission fallback.
"""
import ctypes
import errno
import hashlib
import json
import mmap
import os
from pathlib import Path
import re
import selectors
import signal
import stat
import subprocess
import sys
import time
import uuid

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
TINY=ROOT/'research/mb2-neural/c15/tiny-mixed.bcebrain'
SHA='233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911'
OUTPUT='53b308046124ecf50e252cc037511b4ce762994f12241e189e3299ec0af370dc'
CAP=256*1024**2
ARRAY=4*1024**2
SIZE=66547
MAX_FRAME=32768
DEADLINE=45
SCHEMA='BCE-GENESIS-G16.4-1'
PINS={
    'atlas_c17.py':'763841d971bc003e6a1530ea64045246965750f51d6a909239eb6e80d0bf03a5',
    'atlas_dynamic.py':'c102c90cb3f28b01ea73555482ba0ba377c7f841b12ed327fa8e29a72376c799',
    'universal_placement.py':'a2a40b082dd393654eeec03698131682b9f7d5ab352dbc304569f2493b48a9cd',
    'neural_memory_blocker_probe.py':'101ebec60cda5a6110b418edc0adf0e18c5bb1546b51389bbd9837e3660c5bdb',
}


def need(ok,reason):
    if not ok:raise ValueError(reason)


def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def sources():
    for name,digest in PINS.items():
        need(sha(HERE/name)==digest,'HOLD_ISOLATED_SOURCE_PIN')
    return sha(Path(__file__).resolve())


def host_guard(work):
    # Read the original conservative RAM/storage floors before any large-runtime
    # startup; this is a launch guard, NOT engine commit or model admission.
    raca=ROOT/'research/bce-executable-memory/BCE-RACA'
    for name,pin in (
        ('cog004_resources.py','882ef164fc920dfbca0d9a135af81a0f4b716aa6f124da0166f3316af5e22f68'),
        ('cognitive_frames.py','9fe7f8ce70637d7389ae64fe613c8e7d8096770a3bbbbabb4d051543d24ae2ef')):
        need(sha(raca/name)==pin,'HOLD_ISOLATED_RESOURCE_SOURCE')
    sys.path.insert(0,str(raca))
    try:
        import cog004_resources as cog
        import cognitive_frames
        need(Path(cog.__file__).resolve()==raca/'cog004_resources.py'
             and Path(cognitive_frames.__file__).resolve()==raca/'cognitive_frames.py','HOLD_RESOURCE_SOURCE_PATH')
        sample=cog.sample(work);m,f=cog.margins(sample,True)
    finally:sys.path.pop(0)
    # Keep the existing 512 MiB workspace, 256 MiB startup cushion and
    # requested array estimate; the native cap is not credited as headroom.
    required=512*1024**2+256*1024**2+ARRAY
    need(m['ram'] is not None and m['ram']>=required and
         m['storage'] is not None and m['storage']>=512*1024**2,'HOLD_WORKER_RAM_OR_STORAGE')
    return dict(ram_total=sample['ram_total'],ram=sample['ram'],storage=sample['storage'],
                original_commit=sample['commit'],ram_floor=f['ram'],storage_floor=f['storage'],
                required_after_ram_floor=required,required_after_storage_floor=512*1024**2,
                scope='ORIGINAL_RAM_STORAGE_LAUNCH_GUARD_NOT_ENGINE_ADMISSION')


def file_key(path):
    s=path.stat()
    return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)


def dir_key(path):
    s=path.stat()
    return (s.st_dev,s.st_ino)


def inputs(brain,work):
    need(brain.suffix.lower()=='.bcebrain' and brain.is_file() and work.is_dir(),'HOLD_ISOLATED_INPUT')
    before=file_key(brain);folder=dir_key(work)
    need(before[2]==SIZE and sha(brain)==SHA and before==file_key(brain),'HOLD_ISOLATED_FIXTURE')
    return before,folder


def proc_status(pid):
    fields={}
    for line in Path(f'/proc/{pid}/status').read_text().splitlines():
        key,sep,val=line.partition(':')
        if sep:
            need(key not in fields,'HOLD_PROC_DUPLICATE')
            fields[key]=val.strip()
    return fields


def start_ticks(pid):
    s=Path(f'/proc/{pid}/stat').read_text()
    left,sep,right=s.rpartition(')')
    fields=right.split()
    need(sep and left.split(' ',1)[0]==str(pid) and len(fields)>19
         and fields[19].isascii() and fields[19].isdigit(),'HOLD_PROC_IDENTITY')
    return int(fields[19])


def status_guard(pid):
    fields=proc_status(pid)
    need(all(fields.get(k)=='0000000000000000' for k in ('CapEff','CapPrm','CapAmb'))
         and fields.get('NoNewPrivs')=='1','HOLD_WORKER_PRIVILEGE')
    ids=fields.get('Uid','').split()
    need(len(ids)==4 and all(x==str(os.getuid()) for x in ids) and os.getuid()!=0,'HOLD_WORKER_UID')
    return fields


def prctl(option,arg=0):
    libc=ctypes.CDLL(None,use_errno=True)
    f=libc.prctl
    f.argtypes=(ctypes.c_int,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong)
    f.restype=ctypes.c_int
    n=f(option,arg,0,0,0)
    if n==-1:raise OSError(ctypes.get_errno(),'prctl')
    return n


def native_limits(expected_parent):
    import resource
    need(sys.platform=='linux' and os.getuid()==os.geteuid()!=0,'HOLD_LINUX_UNPRIVILEGED')
    # Never increase an inherited soft or hard boundary.
    limits=((resource.RLIMIT_AS,CAP),(resource.RLIMIT_NPROC,0),(resource.RLIMIT_CORE,0))
    for k,target in limits:
        need(all(v==resource.RLIM_INFINITY or v>=target for v in resource.getrlimit(k)),'HOLD_INHERITED_LIMIT')
    prctl(38,1) # PR_SET_NO_NEW_PRIVS
    prctl(1,signal.SIGKILL) # PR_SET_PDEATHSIG, before checking parent
    need(os.getppid()==expected_parent and prctl(39)==1,'HOLD_WORKER_PARENT')
    pdeath=ctypes.c_int()
    need(prctl(2,ctypes.addressof(pdeath))==0 and pdeath.value==signal.SIGKILL,'HOLD_PARENT_DEATH_SIGNAL')
    status_guard(os.getpid())
    for k,target in limits:resource.setrlimit(k,(target,target))
    check_limits(os.getpid())
    return pdeath.value


def check_limits(pid):
    import resource
    for k,target in ((resource.RLIMIT_AS,CAP),(resource.RLIMIT_NPROC,0),(resource.RLIMIT_CORE,0)):
        need(resource.prlimit(pid,k)==(target,target),'HOLD_NATIVE_LIMIT_REVISION')
    status_guard(pid)


def negative_witness():
    try:buf=mmap.mmap(-1,CAP+mmap.PAGESIZE,access=mmap.ACCESS_WRITE)
    except OSError as e:need(e.errno==errno.ENOMEM,'HOLD_MMAP_REFUSAL')
    else:
        buf.close();raise ValueError('HOLD_OVERSIZE_MAPPING_ALLOWED')
    try:pid=os.fork()
    except OSError as e:need(e.errno==errno.EAGAIN,'HOLD_FORK_REFUSAL')
    else:
        if pid==0:os._exit(79)
        os.waitpid(pid,0)
        raise ValueError('HOLD_FORK_ALLOWED')
    return {'oversize_mmap':'ENOMEM','fork':'EAGAIN'}


def encode(value):
    raw=json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n'
    need(len(raw)<=MAX_FRAME,'HOLD_FRAME_BOUND')
    return raw


def decode(raw):
    def pairs(xs):
        d={}
        for k,v in xs:
            need(k not in d,'HOLD_FRAME_DUPLICATE')
            d[k]=v
        return d
    need(0<len(raw)<=MAX_FRAME,'HOLD_FRAME_BOUND')
    val=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('HOLD_FRAME_NUMBER')))
    need(type(val) is dict,'HOLD_FRAME_TYPE')
    return val


class Frames:
    def __init__(self,stream,deadline,cancel):
        self.fd=stream.fileno();self.deadline=deadline;self.cancel=cancel;self.buffer=b''
        self.sel=selectors.DefaultSelector();self.sel.register(self.fd,selectors.EVENT_READ)
    def close(self):self.sel.close()
    def read(self,*,eof=False):
        while b'\n' not in self.buffer:
            need(time.monotonic()<self.deadline,'HOLD_WORKER_TIMEOUT')
            need(self.cancel is None or not self.cancel(),'HOLD_WORKER_CANCELLED')
            if not self.sel.select(.05):continue
            chunk=os.read(self.fd,4096)
            if not chunk:
                need(eof and not self.buffer,'HOLD_WORKER_TRUNCATED')
                return None
            self.buffer+=chunk
            need(len(self.buffer)<=MAX_FRAME,'HOLD_FRAME_BOUND')
        need(not eof,'HOLD_WORKER_TRAILING_OUTPUT')
        line,self.buffer=self.buffer.split(b'\n',1)
        return decode(line)


def empty(reason,release='NOT_STARTED',*,attempted=False):
    return dict(schema=SCHEMA,status=reason,release=release,worker_started=attempted,
                real_dispatches=0 if not attempted else None,observations={},authority=False,
                trained_model='NOT_RUN',physical_qualification='NOT_RUN',product_decision='NO_CHANGE')


def reason(exc):
    s=str(exc)
    return s if re.fullmatch('HOLD_[A-Z0-9_]{1,100}',s) else 'HOLD_ISOLATED_'+type(exc).__name__.upper()


def worker(mode,nonce,parent,brain,work):
    # -I -S: no site initialization, numerical runtime or model before native limits.
    start=time.perf_counter_ns()
    pd=native_limits(parent)
    proof=negative_witness()
    script=sources()
    before=inputs(brain,work)
    ready=dict(kind='READY',nonce=nonce,pid=os.getpid(),start_ticks=start_ticks(os.getpid()),
               script_sha256=script,parent_death_signal=int(pd),**proof)
    sys.stdout.buffer.write(encode(ready));sys.stdout.buffer.flush()
    grant=decode(sys.stdin.buffer.readline(MAX_FRAME+1))
    need(grant==dict(kind='GO',nonce=nonce),'HOLD_WORKER_HANDSHAKE')
    check_limits(os.getpid())
    child_host=host_guard(work)
    import site
    site.main()
    sys.path.insert(0,str(HERE))
    import atlas_c17 as a
    import neural_memory_blocker_probe as probe
    binding=a.Binding(SHA,*a.FIXTURES[SHA],a.RUNTIME)
    if mode=='LIVE':
        # Reuse actual G16.2 public admission including fresh pre-KV host fit.
        # Unknown Linux commit or original volume identity blocks execution.
        result=a.dynamic.run_c17_cpu(binding,brain,work,authorize=True,requested_array_bytes=ARRAY,
                                     cache_bytes=0,read_ahead_cap=4)
    else:
        need(mode=='CONTRACT' and brain==TINY,'HOLD_CONTRACT_SCOPE')
        def host():
            return a.placement.Host('a'*64,None,'b'*64,8*2**30,6*2**30,6*2**30,
                    10*2**30,1,time.monotonic_ns(),'FIXTURE_ONLY','c'*64)
        # Actual computation, synthetic admission inputs explicitly separated;
        # never callable as a live-path fallback.
        result=a._execute(binding,brain,work,get_host=host,fixture=True,requested_array_bytes=ARRAY,
                          cache_bytes=0,read_ahead_cap=4,project_declared_model=False,prompt='ab',limit=3,cancel=None)
    check_limits(os.getpid())
    need(sources()==script and inputs(brain,work)==before,'HOLD_WORKER_REVISION')
    import resource
    peak=probe.parse_counters(Path('/proc/self/status').read_text(),('VmPeak','VmHWM'),'kB')
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    need(0<peak['VmPeak']<=CAP and 0<rss<=CAP,'HOLD_NATIVE_PEAK')
    out=dict(kind='RESULT',nonce=nonce,pid=os.getpid(),start_ticks=start_ticks(os.getpid()),mode=mode,
             script_sha256=script,address_space_bytes=CAP,nproc=0,core_bytes=0,
             rss_bytes=rss,vm_peak_bytes=peak['VmPeak'],vm_hwm_bytes=peak['VmHWM'],
             elapsed_ns=time.perf_counter_ns()-start,host_launch_guard=child_host,atlas=result)
    sys.stdout.buffer.write(encode(out));sys.stdout.buffer.flush()


def validate_result(v,ready,mode):
    need(v.get('kind')=='RESULT' and v.get('mode')==mode
         and all(v.get(k)==ready[k] for k in ('nonce','pid','start_ticks','script_sha256')),'HOLD_WORKER_RESULT_BINDING')
    need(v.get('address_space_bytes')==CAP and v.get('nproc')==0 and v.get('core_bytes')==0
         and all(type(v.get(k)) is int and 0<v[k]<=CAP for k in ('rss_bytes','vm_peak_bytes','vm_hwm_bytes')),
         'HOLD_WORKER_RESULT_LIMITS')
    a=v.get('atlas')
    need(type(a) is dict and a.get('authority') is False and a.get('product_decision')=='NO_CHANGE'
         and a.get('trained_model_qualification')=='NOT_RUN','HOLD_ATLAS_RESULT')
    if mode=='CONTRACT':
        need(a.get('status')=='PASS_C17_FIXTURE_CONTRACT' and a.get('real_dispatches')==0
             and a.get('real_trace')=='NOT_RUN','HOLD_CONTRACT_RESULT')
    elif a.get('status')=='PASS_SCOPED_C17_FIXTURE':
        need(a.get('real_dispatches')==1 and a.get('real_trace')=='OBSERVED_SCOPED_AUTHORED_FIXTURE','HOLD_LIVE_RESULT')
    else:
        need(type(a.get('status')) is str and a['status'].startswith(('HOLD_','NOT_RUN_'))
             and not a.get('observations'),'HOLD_LIVE_RESULT')
        return
    o=a.get('observations',{});b=a.get('binding',{});m=o.get('logical_memory',{})
    need(o.get('output_sha256')==OUTPUT and b.get('artifact_sha256')==SHA
         and m.get('read_calls')==84 and m.get('raw_bytes')==237472
         and m.get('released') is True and a.get('release')=='READER_KV_CACHE_RELEASED'
         and o.get('mapped_event_count')==m.get('event_count')==452,'HOLD_ATLAS_PARITY')


def acquire_slot():
    # A cooperating local uid has at most one owned worker launch. Never
    # truncate, unlink or replace a lock; no arbitrary caller-supplied path.
    import fcntl
    base=Path('/tmp')
    bs=base.lstat()
    need(stat.S_ISDIR(bs.st_mode) and ((bs.st_uid==0 and bool(bs.st_mode&stat.S_ISVTX))
         or (bs.st_uid==os.getuid() and not (bs.st_mode&0o022))),'HOLD_SLOT_ROOT')
    folder=base/f'bce-genesis-g164-{os.getuid()}'
    try:folder.mkdir(mode=0o700)
    except FileExistsError:pass
    d=os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    fd=None
    try:
        st=os.fstat(d)
        need(st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o700,'HOLD_SLOT_FOLDER')
        fd=os.open('worker.lock',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=d)
        st=os.fstat(fd)
        need(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1
             and stat.S_IMODE(st.st_mode)==0o600 and st.st_size==0,'HOLD_SLOT_FILE')
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise ValueError('HOLD_ISOLATED_BUSY')
        named=os.stat('worker.lock',dir_fd=d,follow_symlinks=False)
        named_dir=folder.lstat();held_dir=os.fstat(d)
        need((named.st_dev,named.st_ino)==(st.st_dev,st.st_ino)
             and (named_dir.st_dev,named_dir.st_ino)==(held_dir.st_dev,held_dir.st_ino),'HOLD_SLOT_IDENTITY')
        return fd
    except BaseException:
        if fd is not None:os.close(fd)
        raise
    finally:os.close(d)


def _launch(brain,work,mode,cancel):
    if sys.platform!='linux' or not hasattr(os,'pidfd_open') or not hasattr(signal,'pidfd_send_signal'):
        return empty('HOLD_LINUX_PIDFD_REQUIRED')
    start=time.perf_counter_ns();p=None;fd=None;frames=None;slot=None
    try:
        need(cancel is None or callable(cancel),'HOLD_CANCEL_OPTION')
        need(cancel is None or not cancel(),'HOLD_WORKER_CANCELLED')
        slot=acquire_slot()
        before=inputs(brain,work);script=sources();parent_host=host_guard(work)
        nonce=uuid.uuid4().hex;exe=Path(sys.executable).absolute()
        need(exe.is_file(),'HOLD_PYTHON_EXECUTABLE')
        env={'PATH':os.defpath,'LANG':'C.UTF-8','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1',
             'MKL_NUM_THREADS':'1','BLIS_NUM_THREADS':'1','NUMEXPR_NUM_THREADS':'1'}
        p=subprocess.Popen([str(exe),'-I','-S','-B',str(Path(__file__).resolve()),'--worker',mode,nonce,
                            str(os.getpid()),str(brain),str(work)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL,env=env,start_new_session=True,close_fds=True)
        fd=os.pidfd_open(p.pid)
        frames=Frames(p.stdout,time.monotonic()+DEADLINE,cancel)
        ready=frames.read()
        need(ready==dict(kind='READY',nonce=nonce,pid=p.pid,start_ticks=start_ticks(p.pid),script_sha256=script,
                         parent_death_signal=int(signal.SIGKILL),oversize_mmap='ENOMEM',fork='EAGAIN'),'HOLD_WORKER_READY')
        st=os.stat(f'/proc/{p.pid}/exe');expected=exe.stat()
        need((st.st_dev,st.st_ino)==(expected.st_dev,expected.st_ino)
             and os.getpgid(p.pid)==os.getsid(p.pid)==p.pid
             and proc_status(p.pid).get('PPid')==str(os.getpid()),'HOLD_CHILD_IDENTITY')
        check_limits(p.pid) # native parent-side query, not imported child claim
        need(inputs(brain,work)==before and sources()==script,'HOLD_PARENT_REVISION')
        parent_host=host_guard(work)
        need(cancel is None or not cancel(),'HOLD_WORKER_CANCELLED')
        p.stdin.write(encode(dict(kind='GO',nonce=nonce)));p.stdin.flush();p.stdin.close()
        result=frames.read();validate_result(result,ready,mode);frames.read(eof=True)
        need(p.wait(timeout=2)==0,'HOLD_CHILD_EXIT')
        need(cancel is None or not cancel(),'HOLD_WORKER_CANCELLED')
        need(inputs(brain,work)==before and sources()==script,'HOLD_PARENT_REVISION')
        a=result.pop('atlas'); result.pop('nonce')
        return dict(schema=SCHEMA,status='PASS_SCOPED_ISOLATED_CONTRACT' if mode=='CONTRACT' else a['status'],
                    worker_started=True,release='OWNED_PIDFD_CHILD_EXIT',real_dispatches=a['real_dispatches'],
                    authority=False,trained_model='NOT_RUN',physical_qualification='NOT_RUN',product_decision='NO_CHANGE',
                    native_boundary='HARD_RLIMIT_AS_SINGLE_PROCESS_NO_FORK',parent_limit_readback=True,
                    engine_commit='ORIGINAL_GATE_UNCHANGED',native_witness=dict(oversize_mmap='ENOMEM',fork='EAGAIN',parent_death_signal=int(signal.SIGKILL)),
                    host_launch_guard=parent_host,worker=result,atlas=a,
                    elapsed_ns=time.perf_counter_ns()-start)
    except (Exception,KeyboardInterrupt) as exc:
        # Never publish partial observations. pidfd kills only the exact owned child.
        release='NOT_STARTED'
        if p is not None:
            try:
                if p.poll() is None:
                    try:
                        if fd is not None:signal.pidfd_send_signal(fd,signal.SIGKILL)
                        else:p.kill() # owned unreaped direct child, before pidfd acquisition
                    except ProcessLookupError:pass
                p.wait(timeout=3);release='OWNED_CHILD_EXIT'
            except (OSError,subprocess.SubprocessError):release='HOLD_RELEASE_UNCONFIRMED'
        return empty(reason(exc),release,attempted=p is not None)
    finally:
        if frames is not None:frames.close()
        if fd is not None:os.close(fd)
        if slot is not None:os.close(slot)
        if p is not None:
            for stream in (p.stdin,p.stdout):
                if stream is not None and not stream.closed:stream.close()


def run(brain,work_dir,*,authorize=False,cancel=None):
    """Explicit live route. No automatic retry, fixture substitution or original-gate bypass."""
    if authorize is not True:return empty('NOT_RUN_NOT_AUTHORIZED')
    try:brain=Path(brain).absolute();work=Path(work_dir).absolute()
    except (ValueError,TypeError):return empty('HOLD_ISOLATED_INPUT')
    return _launch(brain,work,'LIVE',cancel)


def qualification_probe(*,authorize=False,cancel=None):
    """Only exact tiny authored fixture. Native live limits, policy inputs FIXTURE_ONLY."""
    if authorize is not True:return empty('NOT_RUN_NOT_AUTHORIZED')
    return _launch(TINY,TINY.parent,'CONTRACT',cancel)


if __name__=='__main__':
    args=sys.argv[1:]
    if len(args)==6 and args[0]=='--worker':
        _,mode,nonce,parent,brain,work=args
        if mode not in ('LIVE','CONTRACT') or not re.fullmatch('[a-f0-9]{32}',nonce):raise SystemExit(2)
        worker(mode,nonce,int(parent),Path(brain),Path(work))
    elif not args:
        print('G164_LIVE '+json.dumps(run(TINY,TINY.parent,authorize=True),sort_keys=True),flush=True)
        print('G164_CONTRACT '+json.dumps(qualification_probe(authorize=True),sort_keys=True),flush=True)
    else:raise SystemExit(2)
