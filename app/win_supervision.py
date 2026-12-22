"""Private Windows converter supervision without a blocking stdin pipe.

Only two inheritable kernel handles are passed: a manual-reset stop event
and a SYNCHRONIZE-only handle to the actual parent process. Parent death or
explicit stop signals cooperative shutdown; no PID lookup in the child.
"""
import ctypes as c
from ctypes import wintypes as w
import os
import subprocess
import threading

SYNCHRONIZE = 0x00100000
INFINITE = 0xffffffff


def api():
    k = c.WinDLL("kernel32", use_last_error=True)
    for name, result, args in (
        ("CreateEventW", w.HANDLE, [c.c_void_p, w.BOOL, w.BOOL, w.LPCWSTR]),
        ("OpenProcess", w.HANDLE, [w.DWORD, w.BOOL, w.DWORD]),
        ("CloseHandle", w.BOOL, [w.HANDLE]),
        ("SetEvent", w.BOOL, [w.HANDLE]),
        ("WaitForMultipleObjects", w.DWORD, [w.DWORD, c.POINTER(w.HANDLE), w.BOOL, w.DWORD]),
    ):
        f = getattr(k, name)
        f.restype, f.argtypes = result, args
    return k


class Parent:
    def __init__(self):
        self.k = api()
        self.event = self.k.CreateEventW(None, True, False, None)
        if not self.event:
            raise c.WinError(c.get_last_error())

    def spawn(self, args, **kwargs):
        parent = self.k.OpenProcess(SYNCHRONIZE, False, os.getpid())
        if not parent:
            raise c.WinError(c.get_last_error())
        try:
            handles = [self.event, parent]
            try:
                for h in handles:
                    os.set_handle_inheritable(h, True)
                info = subprocess.STARTUPINFO()
                info.lpAttributeList = {"handle_list": handles}
                return subprocess.Popen([*args, "--stop-handles", str(self.event), str(parent)],
                                        stdin=subprocess.DEVNULL, startupinfo=info,
                                        close_fds=True, **kwargs)
            finally:
                # The event remains usable by this parent but must not leak.
                os.set_handle_inheritable(self.event, False)
        finally:
            self.k.CloseHandle(parent)

    def stop(self):
        if self.event and not self.k.SetEvent(self.event):
            raise c.WinError(c.get_last_error())

    def close(self):
        if self.event:
            self.k.CloseHandle(self.event)
            self.event = None


def child_stop(handles):
    if len(handles) != 2 or len(set(handles)) != 2 or any(not 0 < h < 2**(c.sizeof(w.HANDLE)*8) for h in handles):
        raise ValueError("invalid private supervisor handles")
    k = api()
    array = (w.HANDLE * 2)(*handles)
    stop = threading.Event()
    # Immediate validation; parent may already be gone. Never publish readiness
    # after a signaled or invalid control channel.
    first = k.WaitForMultipleObjects(2, array, False, 0)
    if first != 258:  # WAIT_TIMEOUT = both handles live and unsignaled
        for h in handles:
            k.CloseHandle(h)
        raise ValueError("supervisor stopped or invalid")
    def watch():
        try:
            k.WaitForMultipleObjects(2, array, False, INFINITE)
        finally:
            stop.set()
            for h in handles:
                k.CloseHandle(h)
    threading.Thread(target=watch, daemon=True).start()
    return stop
