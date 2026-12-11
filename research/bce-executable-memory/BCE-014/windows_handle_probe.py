"""BCE-014 diagnostic only; not a production fix or native result.
Run only on an authorized Windows host. Observes handle lifecycle; no inferred accounting.
"""
import ctypes as C, json, os, subprocess, sys, time
from pathlib import Path
from ctypes import wintypes as W
def main():
    if sys.platform != "win32":
        print("NOT_RUN: Windows required")
        return 2
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"BCE-011-D"))
    import winjob
    k=C.WinDLL("kernel32",use_last_error=True)
    op=k.OpenProcess;op.argtypes=[W.DWORD,W.BOOL,W.DWORD];op.restype=W.HANDLE
    wait=k.WaitForSingleObject;wait.argtypes=[W.HANDLE,W.DWORD];wait.restype=W.DWORD
    close=k.CloseHandle;close.argtypes=[W.HANDLE];close.restype=W.BOOL
    p=None;release=None;h=None
    samples=[]
    try:
        # Worker blocks until assigned to bounded job.
        p=subprocess.Popen([sys.executable,"-I","-c","import sys; sys.stdin.buffer.read(1)"],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        release,limits,account=winjob.assign(p.pid,256*1024**2,5)
        h=op(0x100000,False,p.pid)
        if not h: raise C.WinError(C.get_last_error())
        samples.append({"phase":"before_exit","account":account()})
        p.stdin.write(b"G");p.stdin.close()
        p.wait(timeout=5)
        signaled=wait(h,0)==0
        if p.returncode!=0 or not signaled: raise RuntimeError("exit not established")
        samples.append({"phase":"signaled_handles_open","account":account()})
        if not close(h): raise C.WinError(C.get_last_error())
        h=None
        samples.append({"phase":"sync_handle_closed","account":account()})
        # Drop Popen's process handle by releasing the object (CPython Windows).
        p=None
        import gc;gc.collect()
        deadline=time.monotonic()+0.1
        for _ in range(20):
            stats=account();samples.append({"phase":"after_popen_release","account":stats})
            if stats.get("job_active_processes")==0 or "accounting_error" in stats or time.monotonic()>=deadline:break
            time.sleep(.005)
        print(json.dumps({"limits":limits,"samples":samples,"scope":"diagnostic only"}))
        return 0
    finally:
        if p is not None:
            if p.poll() is None:p.kill();p.wait(timeout=5)
            if p.stdin and not p.stdin.closed:p.stdin.close()
        if h:close(h)
        if release:release()
if __name__=="__main__":sys.exit(main())
