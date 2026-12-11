"""Per-user offline package lifecycle. Manifest integrity, not publisher authentication."""
import argparse, hashlib, json, os, shutil, stat, sys, tempfile
from contextlib import contextmanager
from pathlib import Path
VERSION='0.7-candidate'
HERE=Path(__file__).resolve().parent
MANIFEST='manifest.json'
MAX_FILES=512
MAX_BYTES=256*1024**2

def need(ok,msg):
    if not ok: raise ValueError(msg)

def safe(p):
    s=p.lstat()
    need(not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400,'Link/reparse point: '+p.name)
    return s

def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def inventory(root):
    root=Path(root);need(stat.S_ISDIR(safe(root).st_mode),'Invalid package root')
    files={};total=0
    for p in sorted(root.rglob('*')):
        s=safe(p);name=p.relative_to(root).as_posix()
        if stat.S_ISDIR(s.st_mode):continue
        need(stat.S_ISREG(s.st_mode) and s.st_nlink==1,'Invalid package file')
        if name==MANIFEST:continue
        total+=s.st_size;need(len(files)<MAX_FILES and total<=MAX_BYTES,'Package bounds')
        files[name]={'size':s.st_size,'sha256':digest(p)}
    return files

def manifest(root):
    p=Path(root)/MANIFEST;need(stat.S_ISREG(safe(p).st_mode) and p.stat().st_size<=131072,'Invalid manifest')
    m=json.loads(p.read_bytes());need(type(m) is dict and set(m)=={'version','files'} and m['version']==VERSION,'Manifest version')
    need(m['files']==inventory(root),'Package integrity mismatch')
    need({'runtime/python.exe','app/engine.exe','package.py','START.cmd'}<=set(m['files']),'Missing package components')
    return m

def root_path():
    need(os.name=='nt','Windows native package only')
    p=Path(os.environ['LOCALAPPDATA']);need(p.is_absolute() and p.is_dir(),'LOCALAPPDATA unavailable')
    safe(p);return p/'BCEStudio'

@contextmanager
def exclusive(root):
    root.mkdir(exist_ok=True);need(stat.S_ISDIR(safe(root).st_mode),'Invalid product root')
    p=root/'lifecycle.lock'
    if os.path.lexists(p):need(stat.S_ISREG(safe(p).st_mode) and p.stat().st_nlink==1,'Invalid lock')
    with p.open('a+b') as f:
        if f.tell()==0:f.write(b'0');f.flush()
        f.seek(0)
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            try:yield
            finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            try:yield
            finally:fcntl.flock(f,fcntl.LOCK_UN)

def installed(root):return root/('app-'+VERSION)

def install(payload,root):
    expected=manifest(payload)
    with exclusive(root):
        dest=installed(root)
        if os.path.lexists(dest):
            need(manifest(dest)==expected,'Existing version differs; no overwrite')
            return dest
        with tempfile.TemporaryDirectory(prefix='install-',dir=root) as td:
            stage=Path(td)/'app';shutil.copytree(payload,stage)
            need(manifest(stage)==expected,'Copy integrity mismatch')
            need(not os.path.lexists(dest),'Destination appeared');stage.rename(dest)
        return dest

def uninstall(payload,root):
    expected=manifest(payload)
    with exclusive(root):
        dest=installed(root);need(dest.resolve()!=Path(payload).resolve(),'Use original extracted setup kit')
        if not os.path.lexists(dest):return False
        need(manifest(dest)==expected,'Installed files changed; refuse deletion')
        # Only the verified version directory is removed; workspace is a sibling.
        shutil.rmtree(dest);return True

def launch(payload,root):
    with exclusive(root):
        need(Path(payload).resolve()==installed(root).resolve(),'Launch installed copy')
        manifest(payload)
        app=payload/'app';sys.path.insert(0,str(app/'BCE-022-R2'))
        from plasticity_r2 import Store,server
        import webbrowser
        data=root/'workspace'
        if os.path.lexists(data):need(stat.S_ISDIR(safe(data).st_mode),'Invalid workspace')
        with Store(data,app/'engine.exe') as s,server(s,0) as h:
            need(s.state()['engine']=='Rust native','Native engine required')
            url=f'http://127.0.0.1:{h.server_port}/plasticity';print('BCE READY | '+url,flush=True)
            print('Keep this window open; Ctrl+C closes Studio safely.',flush=True)
            webbrowser.open(url)
            try:h.serve_forever()
            except KeyboardInterrupt:pass

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['install','uninstall','launch','verify']);a=p.parse_args()
    try:
        if a.action=='verify':manifest(HERE);print('PACKAGE INTEGRITY OK');return 0
        root=root_path()
        if a.action=='install':
            dest=install(HERE,root);print('Installed:',dest,flush=True)
            import subprocess
            subprocess.Popen([str(dest/'runtime/python.exe'),'-B','-I','-S',str(dest/'package.py'),'launch'],cwd=dest,creationflags=subprocess.CREATE_NEW_CONSOLE)
        elif a.action=='uninstall':uninstall(HERE,root);print('Application removed. Workspace preserved:',root/'workspace')
        else:launch(HERE,root)
        return 0
    except (ValueError,OSError,RuntimeError) as e:print('BCE HOLD:',e,file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
