"""Recovery-only diagnostic and post-exit accounting convergence adapter.
All frozen Python sources and acceptance assertions remain unchanged.
"""
import ctypes, json, os, sys, time
from pathlib import Path
from ctypes import wintypes
ROOT=Path(__file__).resolve().parent.parent

def settle(first, read, signaled, cpu, clock=time.monotonic, sleep=time.sleep):
    # Only after actual process-handle signal. No retry of worker or fabricated accounting.
    if not signaled() or first.get('job_active_processes') != 1:
        return first, []
    sample=first; samples=[first]; deadline=clock()+0.1
    for _ in range(20):
        if sample.get('job_active_processes')!=1 or 'job_user_cpu_s' not in sample or sample['job_user_cpu_s']>=cpu or clock()>=deadline:
            break
        sleep(min(.005,max(0,deadline-clock())))
        sample=read(); samples.append(sample)
    return sample,samples

def selftest():
    def row(active,cpu=0.1):return {'job_active_processes':active,'job_user_cpu_s':cpu}
    def trial(first,second,signaled):
        return settle(first,lambda:second,lambda:signaled,5,clock=lambda:0,sleep=lambda _:None)
    assert trial(row(1),row(0),True)[0]==row(0)
    assert trial(row(1),row(1),True)[0]==row(1)
    assert trial(row(1),row(0),False)==(row(1),[])
    assert trial(row(1),{'accounting_error':5},True)[0]=={'accounting_error':5}
    assert trial(row(1,5),row(0),True)[0]==row(1,5)
    assert trial(row(1),row(0,5),True)[0]==row(0,5)
    assert trial(row(0),row(1),True)==(row(0),[])
    print('BCE_RECOVERY_SETTLE_FIXTURES 7/7',flush=True)

def install():
    sys.path.insert(0,str(ROOT/'BCE-011-D'))
    import supervisor
    original=supervisor.bounded
    if sys.platform=='win32':
        import winjob
        orig_assign=winjob.assign
        k=ctypes.WinDLL('kernel32',use_last_error=True)
        op=k.OpenProcess;op.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];op.restype=wintypes.HANDLE
        wait=k.WaitForSingleObject;wait.argtypes=[wintypes.HANDLE,wintypes.DWORD];wait.restype=wintypes.DWORD
        close=k.CloseHandle;close.argtypes=[wintypes.HANDLE];close.restype=wintypes.BOOL
        def assign(pid,memory,cpu):
            try:release,observed,account=orig_assign(pid,memory,cpu)
            except Exception as e:
                print('BCE_RECOVERY_ASSIGN_ERROR',repr(e),flush=True);raise
            h=op(0x100000,False,pid)
            if not h:
                print('BCE_RECOVERY_SYNC_HANDLE_UNAVAILABLE',ctypes.get_last_error(),flush=True)
                return release,observed,account
            def wrapped_account():
                first=account()
                final,samples=settle(first,account,lambda:wait(h,0)==0,cpu)
                if samples:
                    print('BCE_RECOVERY_ACCOUNTING',json.dumps({'pid':pid,'samples':samples,'resolved':final.get('job_active_processes')==0},sort_keys=True),flush=True)
                return final
            def wrapped_release():
                try:close(h)
                finally:release()
            return wrapped_release,observed,wrapped_account
        winjob.assign=assign
    def observed_bounded(argv,request=None,**kw):
        r=original(argv,request,**kw)
        if r.get('status')!='OK':
            print('BCE_RECOVERY_NATIVE_HOLD',json.dumps({'request':request,'receipt':r},sort_keys=True,default=str),flush=True)
        return r
    supervisor.bounded=observed_bounded

if __name__=='__main__':
    selftest()
    if len(sys.argv)==2 and sys.argv[1]=='selftest':sys.exit(0)
    assert len(sys.argv)==3 and sys.argv[1] in ('bridge','compiler')
    mode=sys.argv[1];exe=Path(sys.argv[2]).resolve();install()
    sys.path.insert(0,str(ROOT/('BCE-012' if mode=='bridge' else 'BCE-013')))
    if mode=='bridge':
        import test_bridge as t
        old=t.B.bridge
        def observed_bridge(*args,**kw):
            r=old(*args,**kw)
            if r.get('status')=='HOLD':
                print('BCE_RECOVERY_BRIDGE_HOLD',json.dumps({'question':args[0],'reason':r.get('reason')},sort_keys=True),flush=True)
            return r
        t.B.bridge=observed_bridge
    else:
        import test_compiler as t
    t.run(exe)
