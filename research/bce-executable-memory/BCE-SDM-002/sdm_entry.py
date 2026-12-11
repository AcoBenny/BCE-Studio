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
      HERE/'SDM.ps1':'dd0c03dbce0cecd510e90d6ff8aea707a0d0ef45'}
def pinned(p):
    b=p.read_bytes()
    R.need(R.gitsha(b)==PINS[p],'SDM source identity mismatch: '+p.name)
    return b

def attach(kit,payload):
    folder=payload/'sdm';folder.mkdir()
    for path in (R2/'runtime_probe.py',BASE/'smoke.py'):
        (folder/path.name).write_bytes(pinned(path))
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
    R.need(len(sys.argv)>=2 and sys.argv[1] in ('build','check'),'Expected build or check')
    mode=sys.argv.pop(1)
    for p in PINS:pinned(p)
    sources={name:R.read(name) for name in R.PINS}
    code=compile(derive(sources['build_kit.py'].decode()),str(BASE/'build_kit.py'),'exec')
    if mode=='check':
        print('BCE_SDM_DERIVED_BUILDER',hashlib.sha256(derive(sources['build_kit.py'].decode()).encode()).hexdigest(),flush=True);return
    sys.path.insert(0,str(BASE))
    exec(code,{'__file__':str(BASE/'build_kit.py'),'__name__':'__main__','attach':attach,'finish':finish})
if __name__=='__main__':main()
