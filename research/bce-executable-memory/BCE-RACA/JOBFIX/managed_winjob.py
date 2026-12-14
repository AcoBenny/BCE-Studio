"""Managed GGUF Job adapter: reuse frozen WinJob ABI, normalize commit cap.
No relaxed readback, no breakaway, no retry. Windows execution is owner-qualified.
"""
import ctypes as C
from ctypes import wintypes as W
import mmap
import sys

FLAGS = 0x2 | 0x4 | 0x8 | 0x100 | 0x200 | 0x2000
FORBIDDEN = 0x40 | 0x800 | 0x1000


def align_limit(memory, page):
    if type(memory) is not int or type(page) is not int or page < 4096 or page > 65536 or page & (page - 1) or not page <= memory < 2**63:
        raise ValueError('Invalid Job commit cap/page size')
    return memory - memory % page


def fields(info):
    b = info.BasicLimitInformation
    return {'flags': int(b.LimitFlags), 'active_processes': int(b.ActiveProcessLimit),
            'process_commit_bytes': int(info.ProcessMemoryLimit), 'job_commit_bytes': int(info.JobMemoryLimit),
            'process_user_ticks': int(b.PerProcessUserTimeLimit), 'job_user_ticks': int(b.PerJobUserTimeLimit)}


class JobReadbackError(OSError):
    def __init__(self, report):
        self.job_readback = report
        super().__init__('Job readback mismatch: ' + ', '.join(report['mismatches']))


def verify(expected, actual, requested, page):
    mismatches = [k for k in expected if k != 'flags' and actual.get(k) != expected[k]]
    flags = actual.get('flags', 0)
    if flags & FLAGS != FLAGS or flags & FORBIDDEN:
        mismatches.append('flags')
    report = {'requested_commit_bytes': requested, 'page_size_bytes': page,
              'expected': expected, 'observed': actual, 'mismatches': mismatches}
    if mismatches:
        raise JobReadbackError(report)
    return report


def assign(mod, pid, memory, cpu):
    if sys.platform != 'win32':
        raise OSError('Windows only')
    page = mmap.PAGESIZE
    normalized = align_limit(memory, page)
    if type(cpu) is not int or not 1 <= cpu <= 7200:
        raise ValueError('Invalid Job CPU limit')
    k = C.WinDLL('kernel32', use_last_error=True)
    def api(name, types, result):
        f = getattr(k, name); f.argtypes = types; f.restype = result; return f
    create = api('CreateJobObjectW', [C.c_void_p, W.LPCWSTR], W.HANDLE)
    setinfo = api('SetInformationJobObject', [W.HANDLE, C.c_int, C.c_void_p, W.DWORD], W.BOOL)
    getinfo = api('QueryInformationJobObject', [W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.c_void_p], W.BOOL)
    op = api('OpenProcess', [W.DWORD, W.BOOL, W.DWORD], W.HANDLE)
    attach = api('AssignProcessToJobObject', [W.HANDLE, W.HANDLE], W.BOOL)
    close = api('CloseHandle', [W.HANDLE], W.BOOL)
    job = create(None, None)
    if not job:
        raise C.WinError(C.get_last_error())
    try:
        cfg = mod.Extended(); b = cfg.BasicLimitInformation
        b.LimitFlags = FLAGS; b.ActiveProcessLimit = 1
        b.PerProcessUserTimeLimit = b.PerJobUserTimeLimit = cpu * 10_000_000
        cfg.ProcessMemoryLimit = cfg.JobMemoryLimit = normalized
        expected = fields(cfg)
        if not setinfo(job, 9, C.byref(cfg), C.sizeof(cfg)):
            raise C.WinError(C.get_last_error())
        p = op(0x100 | 0x1 | 0x400, False, pid)
        if not p:
            raise C.WinError(C.get_last_error())
        try:
            if not attach(job, p):
                raise C.WinError(C.get_last_error())
        finally:
            close(p)
        observed = mod.Extended()
        if not getinfo(job, 9, C.byref(observed), C.sizeof(observed), None):
            raise C.WinError(C.get_last_error())
        report = verify(expected, fields(observed), memory, page)
        def accounting():
            info = mod.Accounting()
            if not getinfo(job, 1, C.byref(info), C.sizeof(info), None):
                return {'accounting_error': C.get_last_error()}
            return {'job_user_cpu_s': info.TotalUserTime / 10_000_000, 'job_kernel_cpu_s': info.TotalKernelTime / 10_000_000,
                    'job_total_processes': info.TotalProcesses, 'job_active_processes': info.ActiveProcesses,
                    'job_terminated_processes': info.TotalTerminatedProcesses}
        return lambda: close(job), {'commit_bytes': normalized, 'user_cpu_s': cpu, 'active_processes': 1,
                                    'flags': report['observed']['flags'], 'platform': 'win32', 'observed': True,
                                    'readback': report}, accounting
    except BaseException:
        close(job)
        raise
