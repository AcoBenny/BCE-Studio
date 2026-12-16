import ctypes as C
import errno, hashlib, json, os, resource, sys, time
from pathlib import Path
BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/'BCE-FCR004'),str(BASE/'BCE-FCR003')]


def check(x, message='invalid'):
    if not x:
        raise ValueError(message)


def dump(x):
    return json.dumps(x, sort_keys=True, separators=(',',':'),allow_nan=False).encode()


def sha(x):
    return hashlib.sha256(dump(x)).hexdigest()


def lock():
    # Deny by default after loading trusted modules, before receiving the packet.
    lib = C.CDLL('libseccomp.so.2')
    lib.seccomp_init.restype = C.c_void_p
    ctx = C.c_void_p(lib.seccomp_init(0x50000 | errno.EPERM))
    check(ctx.value, 'seccomp init')
    for n in ('read write close exit exit_group brk mmap munmap mremap mprotect '
              'madvise futex clock_gettime getrusage getpid gettid rt_sigreturn '
              'rt_sigaction rt_sigprocmask getrandom').split():
        nr = lib.seccomp_syscall_resolve_name(n.encode())
        check(nr>=0 and lib.seccomp_rule_add(ctx,0x7fff0000,nr,0)==0,n)
    check(lib.seccomp_load(ctx)==0,'filter')
    try:
        os.open('/dev/null',os.O_RDONLY)
    except PermissionError:
        pass
    else:
        raise ValueError('open allowed')


def worker(fn):
    import socket
    resource.setrlimit(resource.RLIMIT_AS,(256<<20,)*2)
    resource.setrlimit(resource.RLIMIT_CPU,(20,20))
    lock()
    try:
        socket.socket()
    except PermissionError:
        pass
    else:
        raise ValueError('socket allowed')
    b = sys.stdin.buffer.read(4194305)
    check(len(b)<=4194304,'packet cap')
    p = json.loads(b)
    check(dump(p)==b,'canonical')
    t = time.perf_counter_ns()
    result = fn(p)
    elapsed = time.perf_counter_ns()-t
    u = resource.getrusage(resource.RUSAGE_SELF)
    sys.stdout.buffer.write(dump([result,dict(ns=elapsed,peak_KiB=u.ru_maxrss,
        cpu_s=u.ru_utime+u.ru_stime,minor_faults=u.ru_minflt,major_faults=u.ru_majflt)]))
