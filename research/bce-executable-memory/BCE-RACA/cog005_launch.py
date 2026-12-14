"""Offline source staging for BCE COG-005. Requires existing Windows x64 Python 3.12+.
No Git access, installers, downloads, inference, or Rust compilation here.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import struct
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ENGINE='ad91342a74b87eda0cc9df2a3be487fee9cb6ab3880238b29513288a3a8feea6'
BASE='86653a149b59b009125b52cb7e9616aab3978db6'


def need(ok,msg):
    if not ok: raise ValueError(msg)


def blob(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()


def safe(path,root):
    need(path.is_relative_to(root),'path outside source')
    for p in (path,*path.parents):
        if p==root.parent: break
        need(not p.is_symlink() and not getattr(p,'is_junction',lambda:False)(),'linked source path')
    return path


def stage(root,target,manifest):
    need(manifest['base']==BASE and type(manifest['files']) is dict and 0<len(manifest['files'])<=2000,'source manifest')
    total=0
    for name,pin in manifest['files'].items():
        q=PurePosixPath(name)
        need(not q.is_absolute() and '..' not in q.parts and '\\' not in name and ':' not in name and str(q)==name,'source path')
        p=safe(root.joinpath(*q.parts),root)
        need(p.is_file() and p.stat().st_size<=32*1024**2,'missing or oversized source: '+name)
        raw=p.read_bytes(); total+=len(raw)
        need(total<=128*1024**2,'source budget')
        if blob(raw)!=pin: raw=raw.replace(b'\r\n',b'\n')
        need(blob(raw)==pin,'source identity mismatch: '+name)
        dest=target.joinpath(*q.parts); dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f:f.write(raw)
    return len(manifest['files'])


def run():
    need(os.name=='nt' and sys.version_info>=(3,12) and struct.calcsize('P')==8,'Windows x64 Python 3.12+ required')
    default=HERE/'candidate-raca.exe'
    engine=Path(input('Retained candidate-raca.exe path (Enter for adjacent file): ').strip().strip('"') or default).resolve()
    need(engine.is_file() and engine.stat().st_size==2951680,'HOLD_NO_EXACT_ENGINE')
    with engine.open('rb') as f: need(hashlib.file_digest(f,'sha256').hexdigest()==ENGINE,'HOLD_NO_EXACT_ENGINE')
    root=HERE.parent; installed=(Path.home()/'AppData/Local/BCEStudio').resolve()
    parent=Path.home()/'BCE-Cognitive-Reports'; parent.mkdir(exist_ok=True)
    need(not parent.is_symlink() and not parent.is_junction(),'report root link')
    parent=parent.resolve()
    need(not any(parent.is_relative_to(p) or p.is_relative_to(parent) for p in (installed,root)), 'report root overlaps source or installed store')
    work=Path(tempfile.mkdtemp(prefix='COG005-',dir=parent)); print('Local report:',work,flush=True)
    source=work/'source'; source.mkdir()
    manifest=json.loads((HERE/'COG005_SOURCE.json').read_bytes())
    count=stage(root,source,manifest)
    r2=source/'BCE-022-R2'; args=[sys.executable,'-E','-s','-B','-X','utf8']
    with (work/'generate.log').open('xb') as log:
        result=subprocess.run(args+[str(r2/'prepare_r2.py')],cwd=source,stdout=log,stderr=subprocess.STDOUT,timeout=60)
    need(result.returncode==0,'source generation HOLD; see generate.log')
    pins=json.loads((r2/'generated.json').read_bytes())
    need(pins and all(blob((r2/n).read_bytes())==v for n,v in pins.items()),'generated source differs')
    (work/'stage-result.json').write_text(json.dumps({'status':'SOURCE_STAGED','base':BASE,'files':count,'engine_sha256':ENGINE,'native_build':False}),encoding='utf-8')
    cog=source/'BCE-RACA'; report=work/'run'; report.mkdir()
    return subprocess.run(args+[str(cog/'cog005_product.py'),'--engine',str(engine),'--work',str(report)],cwd=cog).returncode


if __name__=='__main__':
    try: raise SystemExit(run())
    except (ValueError,OSError,KeyError,TypeError,EOFError,subprocess.SubprocessError) as exc:
        print('HOLD:',str(exc)[:400],'; no retry or installation.'); raise SystemExit(2)
