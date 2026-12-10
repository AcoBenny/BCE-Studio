"""Experimental Win32 Job Object adapter, requires native verification.
Child is a trusted bootstrap blocked on stdin until assignment succeeds.
Memory limit is committed bytes, not Linux virtual-address-space limit.
"""
import ctypes as C
from ctypes import wintypes as W
import sys

class Basic(C.Structure):
    _fields_=[('PerProcessUserTimeLimit',C.c_int64),('PerJobUserTimeLimit',C.c_int64),('LimitFlags',W.DWORD),('MinimumWorkingSetSize',C.c_size_t),('MaximumWorkingSetSize',C.c_size_t),('ActiveProcessLimit',W.DWORD),('Affinity',C.c_size_t),('PriorityClass',W.DWORD),('SchedulingClass',W.DWORD)]
class IO(C.Structure):
    _fields_=[(k,C.c_uint64) for k in ('ReadOperationCount','WriteOperationCount','OtherOperationCount','ReadTransferCount','WriteTransferCount','OtherTransferCount')]
class Extended(C.Structure):
    _fields_=[('BasicLimitInformation',Basic),('IoInfo',IO),('ProcessMemoryLimit',C.c_size_t),('JobMemoryLimit',C.c_size_t),('PeakProcessMemoryUsed',C.c_size_t),('PeakJobMemoryUsed',C.c_size_t)]

class Accounting(C.Structure):
    _fields_=[(k,C.c_int64) for k in ('TotalUserTime','TotalKernelTime','ThisPeriodTotalUserTime','ThisPeriodTotalKernelTime')]+[(k,W.DWORD) for k in ('TotalPageFaultCount','TotalProcesses','ActiveProcesses','TotalTerminatedProcesses')]

def assign(pid,memory,cpu):
    if sys.platform!='win32': raise OSError('Windows only')
    k=C.WinDLL('kernel32',use_last_error=True)
    def api(name,types,result):
        f=getattr(k,name);f.argtypes=types;f.restype=result;return f
    create=api('CreateJobObjectW',[C.c_void_p,W.LPCWSTR],W.HANDLE)
    setinfo=api('SetInformationJobObject',[W.HANDLE,C.c_int,C.c_void_p,W.DWORD],W.BOOL)
    getinfo=api('QueryInformationJobObject',[W.HANDLE,C.c_int,C.c_void_p,W.DWORD,C.c_void_p],W.BOOL)
    op=api('OpenProcess',[W.DWORD,W.BOOL,W.DWORD],W.HANDLE)
    attach=api('AssignProcessToJobObject',[W.HANDLE,W.HANDLE],W.BOOL)
    close=api('CloseHandle',[W.HANDLE],W.BOOL)
    job=create(None,None)
    if not job:raise C.WinError(C.get_last_error())
    try:
        cfg=Extended();b=cfg.BasicLimitInformation
        # PROCESS_TIME | JOB_TIME | ACTIVE_PROCESS | PROCESS_MEMORY | JOB_MEMORY | KILL_ON_JOB_CLOSE
        b.LimitFlags=0x2|0x4|0x8|0x100|0x200|0x2000;b.ActiveProcessLimit=1
        b.PerProcessUserTimeLimit=b.PerJobUserTimeLimit=cpu*10_000_000
        cfg.ProcessMemoryLimit=cfg.JobMemoryLimit=memory
        if not setinfo(job,9,C.byref(cfg),C.sizeof(cfg)):raise C.WinError(C.get_last_error())
        p=op(0x100|0x1|0x400,False,pid)
        if not p:raise C.WinError(C.get_last_error())
        try:
            if not attach(job,p):raise C.WinError(C.get_last_error())
        finally:close(p)
        observed=Extended()
        if not getinfo(job,9,C.byref(observed),C.sizeof(observed),None):raise C.WinError(C.get_last_error())
        ob=observed.BasicLimitInformation
        if (ob.LimitFlags & b.LimitFlags)!=b.LimitFlags or ob.ActiveProcessLimit!=1 or observed.ProcessMemoryLimit!=memory or observed.JobMemoryLimit!=memory or ob.PerJobUserTimeLimit!=cpu*10_000_000 or ob.PerProcessUserTimeLimit!=cpu*10_000_000:raise OSError('job limit readback mismatch')
        def accounting():
            info=Accounting()
            if not getinfo(job,1,C.byref(info),C.sizeof(info),None):return {'accounting_error':C.get_last_error()}
            return {'job_user_cpu_s':info.TotalUserTime/10_000_000,'job_kernel_cpu_s':info.TotalKernelTime/10_000_000,'job_total_processes':info.TotalProcesses,'job_active_processes':info.ActiveProcesses,'job_terminated_processes':info.TotalTerminatedProcesses}
        return lambda:close(job),{'commit_bytes':memory,'user_cpu_s':cpu,'active_processes':1,'flags':ob.LimitFlags,'platform':'win32','observed':True},accounting
    except BaseException:
        close(job);raise
