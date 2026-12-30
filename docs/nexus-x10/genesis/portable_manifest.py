"""G16.9R package inventory. Integrity against the delivered receipt, not a signature."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat

SCHEMA='BCE-GENESIS-HARNESS-PORTABLE-1'
MAX_FILES=20000
MAX_FILE=128*1024**2
MAX_TOTAL=512*1024**2
MAX_MANIFEST=4*1024**2

def need(ok,code):
    if not ok:raise ValueError(code)

def safe_chain(path):
    path=Path(path)
    need(path.is_absolute() and '..' not in path.parts and not str(path).startswith(('\\\\','//')),'HOLD_PACKAGE_PATH')
    for p in (*reversed(path.parents),path):
        try:s=p.lstat()
        except FileNotFoundError:continue
        need(not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0)&1024,'HOLD_PACKAGE_REPARSE')

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def unique(pairs):
    out={}
    for k,v in pairs:
        need(k not in out,'HOLD_PACKAGE_DUPLICATE')
        out[k]=v
    return out

def relative(name):
    need(type(name) is str and 0<len(name)<=512 and '\\' not in name and ':' not in name,'HOLD_PACKAGE_MEMBER')
    p=PurePosixPath(name)
    need(not p.is_absolute() and p.as_posix()==name and all(x not in ('.','..') and not x.endswith(('.',' ')) for x in p.parts)
         and p.suffix.lower() not in ('.gguf','.safetensors','.onnx','.pt','.pth','.bin','.bqe')
         and p.name.lower() not in ('session.json','owner.json','settings.json'),'HOLD_PACKAGE_MEMBER')
    return p

def walk_error(exc):
    raise exc

def inventory(root):
    root=Path(root);safe_chain(root);need(root.is_dir(),'HOLD_PACKAGE_ROOT')
    result={};seen=set();total=0
    for folder,dirs,files in os.walk(root,followlinks=False,onerror=walk_error):
        for name in sorted(dirs+files):
            p=Path(folder)/name
            s=p.lstat();need(not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0)&1024,'HOLD_PACKAGE_REPARSE')
            key=p.relative_to(root).as_posix()
            relative(key);fold=key.casefold();need(fold not in seen,'HOLD_PACKAGE_CASE_COLLISION');seen.add(fold)
            if name in dirs:
                need(stat.S_ISDIR(s.st_mode),'HOLD_PACKAGE_MEMBER');continue
            if key=='manifest.json':continue
            need(stat.S_ISREG(s.st_mode) and 0<=s.st_size<=MAX_FILE and len(result)<MAX_FILES,'HOLD_PACKAGE_FILE_BOUND')
            total+=s.st_size;need(total<=MAX_TOTAL,'HOLD_PACKAGE_TOTAL_BOUND')
            with p.open('rb') as f:
                a=os.fstat(f.fileno());digest=hashlib.file_digest(f,'sha256').hexdigest();b=os.fstat(f.fileno())
            c=p.lstat()
            ident=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns)
            need(ident(s)==ident(a)==ident(b)==ident(c),'HOLD_PACKAGE_REVISION')
            result[key]={'bytes':s.st_size,'sha256':digest}
    return result

def write(root,source,python_version,archive_sha):
    need(re.fullmatch(r'[0-9a-f]{40}',source) and re.fullmatch(r'[0-9a-f]{64}',archive_sha),'HOLD_PACKAGE_PROVENANCE')
    m=dict(schema=SCHEMA,source=source,python=python_version,engine_archive_sha256=archive_sha,
           experimental=True,model_included=False,files=inventory(root))
    with (root/'manifest.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(m,f,sort_keys=True,indent=2);f.write('\n')
    return verify(root)

def verify(root):
    root=Path(root);p=root/'manifest.json';safe_chain(p)
    need(p.is_file() and 0<p.stat().st_size<=MAX_MANIFEST,'HOLD_PACKAGE_MANIFEST')
    m=json.loads(p.read_bytes(),object_pairs_hook=unique)
    need(type(m) is dict and set(m)=={'schema','source','python','engine_archive_sha256','experimental','model_included','files'}
         and m['schema']==SCHEMA and m['experimental'] is True and m['model_included'] is False
         and type(m['source']) is str and re.fullmatch(r'[0-9a-f]{40}',m['source'])
         and type(m['python']) is str and re.fullmatch(r'3\.12\.\d+',m['python'])
         and type(m['engine_archive_sha256']) is str and re.fullmatch(r'[0-9a-f]{64}',m['engine_archive_sha256'])
         and type(m['files']) is dict and 0<len(m['files'])<=MAX_FILES,'HOLD_PACKAGE_MANIFEST')
    for key,v in m['files'].items():
        relative(key)
        need(type(v) is dict and set(v)=={'bytes','sha256'} and type(v['bytes']) is int and 0<=v['bytes']<=MAX_FILE
             and type(v['sha256']) is str and re.fullmatch(r'[0-9a-f]{64}',v['sha256']),'HOLD_PACKAGE_MANIFEST')
    actual=inventory(root);need(actual==m['files'],'HOLD_PACKAGE_INTEGRITY')
    return m
