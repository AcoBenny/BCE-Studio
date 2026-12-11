"""Hosted installed-runtime smoke: module origins and Python socket audit, not an OS sandbox."""
import argparse, importlib, ipaddress, json, os, runpy, sys
from pathlib import Path

MODULES=('sqlite3','ssl','ctypes','msvcrt','hashlib','bz2','lzma','select','http.server','json','uuid','unicodedata','winreg','socket')
COUNTS={}

def need(ok,msg):
    if not ok: raise ValueError(msg)

def loopback(value):
    if isinstance(value,tuple):value=value[0] if value else None
    if isinstance(value,bytes):value=value.decode('ascii')
    try:return ipaddress.ip_address(value).is_loopback
    except (ValueError,TypeError):return False

def audit(event,args):
    index={'socket.connect':1,'socket.bind':1,'socket.sendto':1,'socket.getaddrinfo':0,'socket.gethostbyname':0,'socket.gethostbyaddr':0,'socket.getnameinfo':0}.get(event)
    if index is not None:
        need(len(args)>index and loopback(args[index]),'Non-loopback Python socket event: '+event)
        COUNTS[event]=COUNTS.get(event,0)+1

def origin(path,runtime,windows,local):
    name=path.name.lower()
    if name in local:
        need(path.parent==runtime,'Packaged binary resolved outside runtime: '+name);return 'package'
    need(not name.startswith(('vcruntime','msvcp140','concrt140')),'External VC runtime: '+name)
    need(path.is_relative_to(windows/'System32') or path.is_relative_to(windows/'WinSxS'),'Unexpected loaded module: '+str(path))
    return 'Windows path (signature not verified)'

def modules(runtime):
    import ctypes as C
    from ctypes import wintypes as W
    k=C.WinDLL('kernel32',use_last_error=True,winmode=0x800)
    k.GetCurrentProcess.restype=W.HANDLE
    k.K32EnumProcessModules.argtypes=[W.HANDLE,C.POINTER(W.HMODULE),W.DWORD,C.POINTER(W.DWORD)];k.K32EnumProcessModules.restype=W.BOOL
    k.GetModuleFileNameW.argtypes=[W.HMODULE,W.LPWSTR,W.DWORD];k.GetModuleFileNameW.restype=W.DWORD
    k.GetWindowsDirectoryW.argtypes=[W.LPWSTR,W.UINT];k.GetWindowsDirectoryW.restype=W.UINT
    buf=C.create_unicode_buffer(32768);n=k.GetWindowsDirectoryW(buf,len(buf));need(0<n<len(buf),'Windows directory unavailable');windows=Path(buf.value).resolve()
    handles=(W.HMODULE*1024)();count=W.DWORD();need(k.K32EnumProcessModules(k.GetCurrentProcess(),handles,C.sizeof(handles),C.byref(count)) and 0<count.value<=C.sizeof(handles) and count.value%C.sizeof(W.HMODULE)==0,'Loaded module enumeration incomplete')
    local={p.name.lower() for p in runtime.iterdir() if p.suffix.lower() in ('.exe','.dll','.pyd')};rows=[]
    for i in range(count.value//C.sizeof(W.HMODULE)):
        n=k.GetModuleFileNameW(handles[i],buf,len(buf));need(0<n<len(buf),'Loaded module name unavailable')
        path=Path(buf.value).resolve();rows.append({'name':path.name,'origin':origin(path,runtime,windows,local)})
    need(any(r['name'].lower()=='vcruntime140.dll' and r['origin']=='package' for r in rows),'Bundled VC runtime load not observed')
    return sorted(rows,key=lambda x:x['name'].lower())

def run(runtime,app,smoke):
    runtime=runtime.resolve();app=app.resolve()
    need(sys.platform=='win32' and sys.version_info[:3]==(3,14,11),'Exact Windows embedded Python required')
    need(Path(sys.executable).resolve()==runtime/'python.exe','Wrong Python executable')
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,'Isolation flags missing')
    need(all(Path(x).resolve().is_relative_to(runtime) for x in sys.path),'Unexpected initial Python path')
    sys.addaudithook(audit)
    for name in MODULES:importlib.import_module(name)
    import sqlite3
    with sqlite3.connect(':memory:') as db:need(db.execute('select 48').fetchone()==(48,),'SQLite smoke failed')
    ns=runpy.run_path(str(smoke.resolve()));result=ns['smoke'](app,True)
    need(result.get('engine')=='Rust native' and result.get('pages')==5,'Installed smoke incomplete')
    rows=modules(runtime);need(COUNTS.get('socket.bind',0)>0 and COUNTS.get('socket.connect',0)>0,'Loopback events not observed')
    print('BCE023_R2_RUNTIME '+json.dumps({'modules':rows,'socket_events':COUNTS,'scope':'hosted installed Python import/load and loopback smoke; no native/browser network interception'},sort_keys=True),flush=True)
    print(json.dumps(result,sort_keys=True),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--runtime',type=Path,required=True);p.add_argument('--app',type=Path,required=True);p.add_argument('--smoke',type=Path,required=True);a=p.parse_args();run(a.runtime,a.app,a.smoke)
