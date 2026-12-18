"""Small Windows Native private-file and job-membership primitives (no execution)."""
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
import os,sys
import authority as a
def api():
    a.need(sys.platform=='win32','native Windows only')
    k=C.WinDLL('kernel32',use_last_error=True);adv=C.WinDLL('advapi32',use_last_error=True)
    def f(lib,n,restype,args):
        fn=getattr(lib,n);fn.restype=restype;fn.argtypes=args;return fn
    return k,adv,f
class SA(C.Structure):
    _fields_=[('nLength',W.DWORD),('lpSecurityDescriptor',C.c_void_p),('bInheritHandle',W.BOOL)]
class Private:
    def __init__(self):
        k,adv,f=api();self.k=k;self.f=f
        token=W.HANDLE();getproc=f(k,'GetCurrentProcess',W.HANDLE,[])
        a.need(f(adv,'OpenProcessToken',W.BOOL,[W.HANDLE,W.DWORD,C.POINTER(W.HANDLE)])(getproc(),8,C.byref(token)),'token')
        close=f(k,'CloseHandle',W.BOOL,[W.HANDLE]);localfree=f(k,'LocalFree',C.c_void_p,[C.c_void_p])
        try:
            n=W.DWORD();g=f(adv,'GetTokenInformation',W.BOOL,[W.HANDLE,C.c_int,C.c_void_p,W.DWORD,C.POINTER(W.DWORD)])
            g(token,1,None,0,C.byref(n));a.need(n.value>0,'token size');buf=C.create_string_buffer(n.value);a.need(g(token,1,buf,n,C.byref(n)),'token user')
            sid=C.cast(buf,C.POINTER(C.c_void_p)).contents.value;strsid=W.LPWSTR()
            a.need(f(adv,'ConvertSidToStringSidW',W.BOOL,[C.c_void_p,C.POINTER(W.LPWSTR)])(sid,C.byref(strsid)),'sid')
            try:s=strsid.value
            finally:localfree(strsid)
            sd=C.c_void_p()
            a.need(f(adv,'ConvertStringSecurityDescriptorToSecurityDescriptorW',W.BOOL,[W.LPCWSTR,W.DWORD,C.POINTER(C.c_void_p),C.POINTER(W.DWORD)])('O:'+s+'D:P(A;;FA;;;'+s+')',1,C.byref(sd),None),'private ACL')
            self.sd=sd;self.sa=SA(C.sizeof(SA),sd,False);self.free=localfree
        finally:close(token)
    def close(self):
        if self.sd:self.free(self.sd);self.sd=None
    def mkdir(self,p):
        a.need(self.f(self.k,'CreateDirectoryW',W.BOOL,[W.LPCWSTR,C.POINTER(SA)])(str(p),C.byref(self.sa)),'exclusive private directory')
    def write(self,p,b):
        import msvcrt
        h=self.f(self.k,'CreateFileW',W.HANDLE,[W.LPCWSTR,W.DWORD,W.DWORD,C.POINTER(SA),W.DWORD,W.DWORD,W.HANDLE])(str(p),0x40000000,0,C.byref(self.sa),1,0x80,None)
        a.need(h not in (None,C.c_void_p(-1).value),'exclusive private output')
        try:fd=msvcrt.open_osfhandle(h,os.O_WRONLY|os.O_BINARY)
        except BaseException:self.f(self.k,'CloseHandle',W.BOOL,[W.HANDLE])(h);raise
        with os.fdopen(fd,'wb') as stream:stream.write(b);stream.flush();os.fsync(stream.fileno())
class BasicJob(C.Structure):
    _fields_=[('PerProcessUserTimeLimit',C.c_longlong),('PerJobUserTimeLimit',C.c_longlong),('LimitFlags',W.DWORD),('MinimumWorkingSetSize',C.c_size_t),('MaximumWorkingSetSize',C.c_size_t),('ActiveProcessLimit',W.DWORD),('Affinity',C.c_size_t),('PriorityClass',W.DWORD),('SchedulingClass',W.DWORD)]
class ExtendedJob(C.Structure):
    _fields_=[('BasicLimitInformation',BasicJob),('IoInfo',C.c_ulonglong*6),('ProcessMemoryLimit',C.c_size_t),('JobMemoryLimit',C.c_size_t),('PeakProcessMemoryUsed',C.c_size_t),('PeakJobMemoryUsed',C.c_size_t)]
def require_watchdog(mode='campaign'):
    k,adv,f=api()
    name=os.environ.get('BCE_WATCHDOG_JOB','');a.need(name.startswith('Local\\BCE-Watchdog-'),'watchdog admission')
    job=f(k,'OpenJobObjectW',W.HANDLE,[W.DWORD,W.BOOL,W.LPCWSTR])(4,False,name);a.need(job,'watchdog job query')
    try:
        yes=W.BOOL();proc=f(k,'GetCurrentProcess',W.HANDLE,[])()
        a.need(f(k,'IsProcessInJob',W.BOOL,[W.HANDLE,W.HANDLE,C.POINTER(W.BOOL)])(proc,job,C.byref(yes)) and yes.value,'watchdog membership')
        info=ExtendedJob()
        a.need(f(k,'QueryInformationJobObject',W.BOOL,[W.HANDLE,C.c_int,C.c_void_p,W.DWORD,C.POINTER(W.DWORD)])(job,9,C.byref(info),C.sizeof(info),None),'watchdog limit query')
        active,mem={'campaign':(8,2*1024**3),'stage':(3,1024**3)}[mode]
        a.need(info.BasicLimitInformation.ActiveProcessLimit==active and info.ProcessMemoryLimit==512*1024**2 and info.JobMemoryLimit==mem and info.BasicLimitInformation.LimitFlags&0x2308==0x2308,'watchdog scope/limits')
    finally:f(k,'CloseHandle',W.BOOL,[W.HANDLE])(job)
def verify_loaded_modules(review,exact=False):
    """Match actual loaded PE modules against signed, reviewed absolute paths and bytes."""
    import hashlib
    k,adv,f=api();ps=C.WinDLL('psapi',use_last_error=True)
    proc=f(k,'GetCurrentProcess',W.HANDLE,[])()
    mods=(W.HMODULE*1024)();used=W.DWORD()
    a.need(f(ps,'EnumProcessModules',W.BOOL,[W.HANDLE,C.POINTER(W.HMODULE),W.DWORD,C.POINTER(W.DWORD)])(proc,mods,C.sizeof(mods),C.byref(used)) and used.value<=C.sizeof(mods),'module enumeration')
    expected={os.path.normcase(os.path.abspath(n)):d for n,d in review.items()}
    seen=set()
    g=f(k,'GetModuleFileNameW',W.DWORD,[W.HMODULE,W.LPWSTR,W.DWORD])
    for h in mods[:used.value//C.sizeof(W.HMODULE)]:
        path=C.create_unicode_buffer(32768);n=g(h,path,len(path));a.need(0<n<len(path),'module path')
        name=os.path.normcase(os.path.abspath(path.value));a.need(name in expected,'unreviewed Python module')
        with open(name,'rb') as handle:a.need(hashlib.file_digest(handle,'sha256').hexdigest()==expected[name],'loaded module SHA')
        seen.add(name)
    a.need(seen and (not exact or seen==set(expected)),'loaded module closure')
    return seen
