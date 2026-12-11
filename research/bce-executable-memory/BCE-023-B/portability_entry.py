"""Derive R2 launcher and qualification entry from exact historical BCE-023 sources."""
import hashlib, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'BCE-023'
PINS={'build_kit.py':'e98e916d0f5b5799bfffff93a2db57e4f25f98b5','qualify_install.py':'b9fa106f3dc0e8a9a8122b3c900e6e8b4414862c','runtime_pins.json':'c01ea416f42fc52e3faa32a0c4cfa6604b7b3345','package.py':'f345b5756fb5b1f1bece1f6b78395ca456efcdb2','theme.js':'75c36c260e06c7bf64f9010a02ce5edff3ab770b','theme.css':'c3bc5957d42806d445d93a98aa34053aa64562e5','USER_README.txt':'9b61b00ebf771f536b998a3c6a8c60ed25387b61','smoke.py':'a5ee2bc5ac8ff0b3e926e24b12a1a8dd6a3edb88'}

def need(ok,msg):
    if not ok: raise ValueError(msg)

def gitsha(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def read(name):
    b=(BASE/name).read_bytes();need(gitsha(b)==PINS[name],'Historical package source mismatch: '+name);return b

def replace(s,a,b):
    need(s.count(a)==1,'Historical source shape mismatch');return s.replace(a,b,1)

CMD=r'''def cmd(path,action,payload):
    prefix='payload\\' if payload else ''
    wd='%~dp0'+prefix
    text=('@echo off\r\nsetlocal DisableDelayedExpansion\r\n'
          'cd /d "'+wd+'" || exit /b 1\r\n'
          'set "PATH=%SystemRoot%\\System32;%SystemRoot%"\r\n'
          '"'+wd+'runtime\\python.exe" -B -I -S "'+wd+'package.py" '+action+'\r\n'
          'if errorlevel 1 (pause & exit /b 1)\r\n'+('pause\r\n' if action!='launch' else ''))
    path.write_bytes(text.encode('ascii'))
'''

def derive_builder(s):
    a=s.index('def cmd(path,action,payload):\n');b=s.index('\ndef build(a):',a)
    need(s.count('def cmd(path,action,payload):\n')==1,'Duplicate command generator')
    return s[:a]+CMD+s[b:]

def derive_qualifier(s):
    s=replace(s,'capture_output=True,text=True,timeout=180)','capture_output=True,text=True,timeout=180,cwd=exe.parent.parent)')
    return replace(s,"[here/'smoke.py','--app',app,'--native']","[here.parent/'BCE-023-B/runtime_probe.py','--runtime',exe.parent,'--app',app,'--smoke',here/'smoke.py']")

def main():
    need(len(sys.argv)>=2 and sys.argv[1] in ('build','qualify','check'),'Expected build, qualify or check')
    mode=sys.argv.pop(1);sources={name:read(name) for name in PINS}
    derived={'build_kit.py':derive_builder(sources['build_kit.py'].decode()),'qualify_install.py':derive_qualifier(sources['qualify_install.py'].decode())}
    for name,s in derived.items():compile(s,str(BASE/name),'exec')
    if mode=='check':
        print('BCE023_R2_DERIVED '+str({n:hashlib.sha256(s.encode()).hexdigest() for n,s in derived.items()}),flush=True);return
    name='build_kit.py' if mode=='build' else 'qualify_install.py';sys.path.insert(0,str(BASE))
    exec(compile(derived[name],str(BASE/name),'exec'),{'__file__':str(BASE/name),'__name__':'__main__'})

if __name__=='__main__':main()
