"""SDM-002 build/qualification adapter; original R2 and BCE-023 bytes are pinned."""
import hashlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
R2=HERE.parent/'BCE-023-B'
BASE=HERE.parent/'BCE-023'
sys.path.insert(0,str(R2))
import portability_entry as R

PINS={R2/'portability_entry.py':'df508d0b8d5ff4cdcd6fddf22b1ede18598e00a5',
      R2/'runtime_probe.py':'2a5995d34a235c92c1df715411653dda2896a1c1',
      BASE/'smoke.py':'a5ee2bc5ac8ff0b3e926e24b12a1a8dd6a3edb88',
      HERE/'SDM.ps1':'dd0c03dbce0cecd510e90d6ff8aea707a0d0ef45',
      HERE/'defender_trust.py':'cee2c07d3864d8f4abb8d098489141add5475937'}
def pinned(p):
    b=p.read_bytes()
    R.need(R.gitsha(b)==PINS[p],'SDM source identity mismatch: '+p.name)
    return b

def derive_probe():
    source=pinned(R2/'runtime_probe.py').decode()
    source=R.replace(source,'def origin(path,runtime,windows,local):','def origin(path,runtime,windows,local,external=None):')
    source=R.replace(source,"    need(path.is_relative_to(windows/'System32') or path.is_relative_to(windows/'WinSxS'),'Unexpected loaded module: '+str(path))",
        "    if not (path.is_relative_to(windows/'System32') or path.is_relative_to(windows/'WinSxS')):\n        need(external is not None,'Unexpected loaded module: '+str(path))\n        return external(path)")
    source=R.replace(source,"    handles=(W.HMODULE*1024)();count=W.DWORD();need(k.K32EnumProcessModules(k.GetCurrentProcess(),handles,C.sizeof(handles),C.byref(count)) and 0<count.value<=C.sizeof(handles) and count.value%C.sizeof(W.HMODULE)==0,'Loaded module enumeration incomplete')\n    local={p.name.lower() for p in runtime.iterdir() if p.suffix.lower() in ('.exe','.dll','.pyd')};rows=[]\n    for i in range(count.value//C.sizeof(W.HMODULE)):\n        n=k.GetModuleFileNameW(handles[i],buf,len(buf));need(0<n<len(buf),'Loaded module name unavailable')\n        path=Path(buf.value).resolve();rows.append({'name':path.name,'origin':origin(path,runtime,windows,local)})\n","    local={p.name.lower() for p in runtime.iterdir() if p.suffix.lower() in ('.exe','.dll','.pyd')}\n    def snapshot():\n        handles=(W.HMODULE*1024)();count=W.DWORD()\n        need(k.K32EnumProcessModules(k.GetCurrentProcess(),handles,C.sizeof(handles),C.byref(count)) and 0<count.value<=C.sizeof(handles) and count.value%C.sizeof(W.HMODULE)==0,'Loaded module enumeration incomplete')\n        items={}\n        for i in range(count.value//C.sizeof(W.HMODULE)):\n            n=k.GetModuleFileNameW(handles[i],buf,len(buf))\n            need(0<n<len(buf),'Loaded module name unavailable')\n            raw=Path(buf.value)\n            key=(int(handles[i]),str(raw))\n            need(key not in items,'Duplicate module enumeration')\n            items[key]=raw\n        return items\n    def classify(raw):\n        path=raw.resolve()\n        evidence=None\n        def external(p):\n            nonlocal evidence\n            need(raw==p,'External module canonical path mismatch')\n            label,evidence=verify_defender(raw)\n            return label\n        label=origin(path,runtime,windows,local,external)\n        row={'name':path.name,'origin':label}\n        if evidence is not None:row['trust']=evidence\n        return row\n    checked={};previous=None;stable=False\n    # Trust APIs may themselves load modules. Inspect newly observed modules;\n    # require two consecutive equal snapshots, bounded to four observations.\n    for attempt in range(4):\n        items=snapshot()\n        for key,raw in items.items():\n            if key not in checked:checked[key]=classify(raw)\n        current=set(items)\n        if current==previous:\n            stable=True;break\n        previous=current\n    need(stable,'Loaded module snapshot did not converge')\n    rows=[checked[key] for key in items]\n    # Include any transient observed module in the evidence, not in the live VC check.\n    need(any(r['name'].lower()=='vcruntime140.dll' and r['origin']=='package' for r in rows),'Bundled VC runtime load not observed in final snapshot')\n    rows=list(checked.values())\n")
    derived=pinned(HERE/'defender_trust.py').decode()+'\n'+source
    compile(derived,'runtime_probe.py','exec')
    return derived

def derive_qualifier(s):
    s=R.derive_qualifier(s)
    return R.replace(s,"[here.parent/'BCE-023-B/runtime_probe.py','--runtime',exe.parent,'--app',app,'--smoke',here/'smoke.py']",
        "[dest/'sdm/runtime_probe.py','--runtime',exe.parent,'--app',app,'--smoke',dest/'sdm/smoke.py']")

def attach(kit,payload):
    folder=payload/'sdm';folder.mkdir()
    (folder/'runtime_probe.py').write_bytes(derive_probe().encode('utf-8'))
    (folder/'smoke.py').write_bytes(pinned(BASE/'smoke.py'))
    (kit/'SDM.ps1').write_bytes(pinned(HERE/'SDM.ps1'))

def finish(kit,payload):
    pin=hashlib.sha256((payload/'manifest.json').read_bytes()).hexdigest()
    cmd=('@echo off\r\nsetlocal DisableDelayedExpansion\r\n'
         '"%SystemRoot%\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -NoLogo -NoProfile -File "%~dp0SDM.ps1" -Payload "%~dp0payload" -ManifestSha '+pin+'\r\n'
         'if errorlevel 1 (echo BCE HOLD - see message above. No automatic download. & pause & exit /b 1)\r\n'
         'pause\r\n')
    (kit/'INSTALL.cmd').write_bytes(cmd.encode('ascii'))
    with (kit/'README.txt').open('ab') as f:
        f.write(b'\nSDM: INSTALL checks the exact payload before starting Python. Keep the original ZIP and its independently obtained SHA-256. If extracted files are damaged, it offers to recover into temporary local staging from that ZIP only. A changed installed version is still refused. No internet, global runtime install, elevation, or policy bypass. If Windows blocks PowerShell or the unsigned candidate, stop. The preflight may take a little time; it runs the native loopback smoke in a disposable workspace. No user memory is used by preflight.\n')

def derive(s):
    s=R.derive_builder(s)
    s=R.replace(s,"        (payload/P.MANIFEST).write_text","        attach(kit,payload)\n        (payload/P.MANIFEST).write_text")
    s=R.replace(s,"        shutil.copyfile(HERE/'USER_README.txt',kit/'README.txt')","        shutil.copyfile(HERE/'USER_README.txt',kit/'README.txt')\n        finish(kit,payload)")
    return s

def main():
    R.need(len(sys.argv)>=2 and sys.argv[1] in ('build','qualify','check'),'Expected build, qualify or check')
    mode=sys.argv.pop(1)
    for p in PINS:pinned(p)
    sources={name:R.read(name) for name in R.PINS}
    probe=derive_probe()
    builder=derive(sources['build_kit.py'].decode())
    qualifier=derive_qualifier(sources['qualify_install.py'].decode())
    compile(builder,str(BASE/'build_kit.py'),'exec');compile(qualifier,str(BASE/'qualify_install.py'),'exec')
    if mode=='check':
        print('BCE_SDM_DERIVED_BUILDER',hashlib.sha256(builder.encode()).hexdigest(),flush=True)
        print('BCE_SDM_DERIVED_PROBE',hashlib.sha256(probe.encode()).hexdigest(),flush=True)
        print('BCE_SDM_DERIVED_QUALIFIER',hashlib.sha256(qualifier.encode()).hexdigest(),flush=True);return
    sys.path.insert(0,str(BASE))
    name='build_kit.py' if mode=='build' else 'qualify_install.py'
    exec(compile(builder if mode=='build' else qualifier,str(BASE/name),'exec'),{'__file__':str(BASE/name),'__name__':'__main__','attach':attach,'finish':finish})
if __name__=='__main__':main()
