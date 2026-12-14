"""Capture the owned suspended child's standard streams, without changing its Job.
Windows API only; no shell, extra process or model attempt. Portable helpers below
are testable separately from native handle inheritance.
"""
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
from contextlib import contextmanager, ExitStack
import os

NAMES = ('llama-stdout.log', 'llama-stderr.log', 'llama-local.log')
CAP = 128 * 1024


def log_info(folder, name, include_tail=False):
    p = Path(folder) / name
    if p.is_symlink() or getattr(p, 'is_junction', lambda: False)():
        return {'status': 'REFUSED'}
    try:
        if not p.is_file(): return {'status': 'MISSING'}
        with p.open('rb') as f:
            size = os.fstat(f.fileno()).st_size
            if not size: return {'status': 'EMPTY', 'bytes': 0}
            info = {'status': 'PRESENT', 'bytes': size}
            if include_tail:
                f.seek(max(0, size - CAP))
                info.update(tail=f.read(CAP).decode('utf-8', errors='replace'), truncated=size > CAP)
            return info
    except OSError as e:
        return {'status': 'UNREADABLE', 'error_type': type(e).__name__}


def capture_summary(folder):
    return {name: log_info(folder, name) for name in NAMES}


@contextmanager
def redirected(k, SI, folder):
    """STARTUPINFOEXW with an explicit, three-handle allowlist. Parent closes
    handles immediately after CreateProcess; the child gets only these handles.
    Called before Job assignment and ResumeThread; no uncontained fallback.
    """
    import msvcrt
    class SIX(C.Structure):
        _fields_ = [('StartupInfo', SI), ('lpAttributeList', C.c_void_p)]
    def api(name, types, result):
        f = getattr(k, name); f.argtypes = types; f.restype = result; return f
    init = api('InitializeProcThreadAttributeList', [C.c_void_p,W.DWORD,W.DWORD,C.POINTER(C.c_size_t)],W.BOOL)
    update = api('UpdateProcThreadAttribute', [C.c_void_p,W.DWORD,C.c_size_t,C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p],W.BOOL)
    delete = api('DeleteProcThreadAttributeList', [C.c_void_p],None)
    with ExitStack() as stack:
        streams = [stack.enter_context(open(os.devnull,'rb')),
                   stack.enter_context((Path(folder)/NAMES[0]).open('xb')),
                   stack.enter_context((Path(folder)/NAMES[1]).open('xb'))]
        handles = [msvcrt.get_osfhandle(f.fileno()) for f in streams]
        for h in handles:
            os.set_handle_inheritable(h, True)
            stack.callback(os.set_handle_inheritable, h, False)
        size = C.c_size_t()
        init(None,1,0,C.byref(size))
        if not 0 < size.value <= 1024*1024: raise C.WinError(C.get_last_error())
        buf = C.create_string_buffer(size.value)
        if not init(buf,1,0,C.byref(size)): raise C.WinError(C.get_last_error())
        stack.callback(delete,buf)
        arr = (W.HANDLE * len(handles))(*handles)
        if not update(buf,0,0x00020002,C.cast(arr,C.c_void_p),C.sizeof(arr),None,None):
            raise C.WinError(C.get_last_error())
        si = SIX(); si.StartupInfo.cb = C.sizeof(si)
        si.StartupInfo.dwFlags = 0x100  # STARTF_USESTDHANDLES
        si.StartupInfo.hStdInput,si.StartupInfo.hStdOutput,si.StartupInfo.hStdError = handles
        si.lpAttributeList = C.cast(buf,C.c_void_p)
        yield C.cast(C.byref(si), C.POINTER(SI))
