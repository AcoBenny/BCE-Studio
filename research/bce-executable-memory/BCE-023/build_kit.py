"""Offline builder; supply verified Windows x64 CPython ZIP, Rust EXE and notices."""
import argparse, hashlib, json, shutil, struct, tempfile, zipfile
from pathlib import Path
import package as P
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent

def gitsha(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def pinned(p,sha):
    P.need(p.is_file() and P.digest(p)==sha,'Input SHA-256 mismatch: '+p.name)

def pe64(p):
    with p.open('rb') as f:
        h=f.read(64);P.need(len(h)==64 and h[:2]==b'MZ','Not a PE executable')
        off=struct.unpack_from('<I',h,60)[0];P.need(64<=off<=1048576,'PE header bounds');f.seek(off)
        P.need(f.read(6)==b'PE\0\0\x64\x86','Windows x64 PE required')

def stage_app(app):
    pins=json.loads((HERE/'runtime_pins.json').read_bytes())
    for name,sha in pins.items():
        b=(ROOT/name).read_bytes();P.need(gitsha(b)==sha,'Frozen runtime mismatch '+name)
        p=app/name;p.parent.mkdir(parents=True,exist_ok=True)
        if p.suffix=='.js':b+=b'\n'+(HERE/'theme.js').read_bytes()
        if name=='BCE-017/studio.css':b+=(HERE/'theme.css').read_bytes()
        p.write_bytes(b)
    return pins

def extract_runtime(archive,dest):
    dest.mkdir()
    with zipfile.ZipFile(archive) as z:
        names=z.namelist();P.need(len(names)<=100 and len({n.lower() for n in names})==len(names),'Runtime ZIP entries')
        P.need(sum(i.file_size for i in z.infolist())<=96*1024**2,'Runtime ZIP size')
        for i in z.infolist():
            n=i.filename;P.need(n and n not in ('.','..') and all(c.isascii() and (c.isalnum() or c in '._-') for c in n) and not i.is_dir(),'Runtime ZIP path')
            with z.open(i) as src,(dest/n).open('xb') as out:shutil.copyfileobj(src,out)
    P.need(all((dest/n).is_file() for n in ('python.exe','python3.dll','LICENSE.txt','_sqlite3.pyd','sqlite3.dll')),'Incomplete embedded Python')
    pe64(dest/'python.exe')
    pths=list(dest.glob('python*._pth'));P.need(len(pths)==1,'Embedded Python isolation file')
    active=[l.strip() for l in pths[0].read_text().splitlines() if l.strip() and not l.startswith('#')]
    P.need(len(active)==2 and '.' in active and any(x.endswith('.zip') and (dest/x).is_file() for x in active),'Unexpected Python path configuration')

def cmd(path,action,payload):
    prefix='payload\\' if payload else ''
    path.write_bytes(('@echo off\r\nsetlocal\r\n"%~dp0'+prefix+'runtime\\python.exe" -B -I -S "%~dp0'+prefix+'package.py" '+action+'\r\nif errorlevel 1 (pause & exit /b 1)\r\n'+('pause\r\n' if action!='launch' else '')).encode('ascii'))

def build(a):
    for p,s in [(a.python_zip,a.python_sha256),(a.engine,a.engine_sha256),(a.notices,a.notices_sha256)]:pinned(p,s)
    pe64(a.engine);P.need(a.notices.stat().st_size>0,'Missing dependency notices')
    P.need(a.out.suffix=='.zip' and not a.out.exists() and not Path(str(a.out)+'.sha256').exists(),'Output must be new ZIP')
    with tempfile.TemporaryDirectory() as td:
        kit=Path(td)/'kit';kit.mkdir();payload=kit/'payload';payload.mkdir();app=payload/'app';app.mkdir()
        pins=stage_app(app);extract_runtime(a.python_zip,payload/'runtime');shutil.copyfile(a.engine,app/'engine.exe')
        shutil.copyfile(a.notices,payload/'THIRD_PARTY_NOTICES.txt');shutil.copyfile(HERE/'package.py',payload/'package.py')
        cmd(payload/'START.cmd','launch',False);cmd(kit/'INSTALL.cmd','install',True);cmd(kit/'UNINSTALL.cmd','uninstall',True)
        (kit/'OPEN_STUDIO.cmd').write_bytes(b'@echo off\r\ncall "%LOCALAPPDATA%\\BCEStudio\\app-0.7-candidate\\START.cmd"\r\n')
        (payload/'PROVENANCE.json').write_text(json.dumps({'base':'081303b8cf283d40dbcb76540595459b6c5b04e4','runtime_git_blobs':pins,'python_zip_sha256':a.python_sha256,'engine_sha256':a.engine_sha256,'notices_sha256':a.notices_sha256},sort_keys=True,indent=2)+'\n')
        (payload/P.MANIFEST).write_text(json.dumps({'version':P.VERSION,'files':P.inventory(payload)},sort_keys=True,indent=2)+'\n');P.manifest(payload)
        shutil.copyfile(HERE/'USER_README.txt',kit/'README.txt')
        with zipfile.ZipFile(a.out,'x',zipfile.ZIP_DEFLATED) as z:
            for p in sorted(kit.rglob('*')):
                if p.is_file():z.write(p,p.relative_to(kit).as_posix())
    Path(str(a.out)+'.sha256').write_text(P.digest(a.out)+'  '+a.out.name+'\n');print(P.digest(a.out),a.out)

def main():
    p=argparse.ArgumentParser()
    for name in ('python-zip','engine','notices','out'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('python-sha256','engine-sha256','notices-sha256'):p.add_argument('--'+name,required=True)
    build(p.parse_args())
if __name__=='__main__':main()
