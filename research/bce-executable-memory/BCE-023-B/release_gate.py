"""Fail-closed input and notice collection for the private Windows candidate."""
import argparse, hashlib, json, re, io, tarfile, tomllib, zipfile
from pathlib import Path, PurePosixPath

PYTHON_URL='https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip'
PYTHON_SHA='52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964'
LOCK_GIT='0417f439ea9efe274543d668b67ddc465be7a3b5'
ALLOWED={'MIT','MIT-0','Apache-2.0','BSD-2-Clause','BSD-3-Clause','0BSD','ISC','Zlib','BSL-1.0','Unicode-3.0','Unicode-DFS-2016','CC0-1.0','Unlicense'}
MAX_NOTICE=32*1024**2

def need(ok,msg):
    if not ok: raise ValueError(msg)

def sha(raw):return hashlib.sha256(raw).hexdigest()
def gitsha(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def read(p,limit):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=limit,'Missing or oversized input: '+p.name)
    return p.read_bytes()

def policy(expr):
    # Conservative SPDX subset: all alternatives/conjuncts must be understood.
    need(type(expr) is str and 0<len(expr)<=240,'Missing license declaration')
    # Cargo historically permits slash as a deprecated spelling of OR.
    expr=expr.replace('/',' OR ')
    tokens=re.findall(r'\(|\)|[A-Za-z0-9.+-]+',expr)
    need(''.join(tokens)==''.join(expr.split()),'Unsupported license expression')
    pos=0
    def term():
        nonlocal pos
        need(pos<len(tokens),'Incomplete license')
        if tokens[pos]=='(':
            pos+=1;parse();need(pos<len(tokens) and tokens[pos]==')','Unbalanced license');pos+=1
        else:
            need(tokens[pos] in ALLOWED,'Unreviewed license: '+tokens[pos]);pos+=1
    def parse():
        nonlocal pos
        term()
        while pos<len(tokens) and tokens[pos] in ('AND','OR'):
            pos+=1;term()
    parse();need(pos==len(tokens),'Unsupported license syntax')

def crate(entry,cache):
    label=entry['name']+'-'+entry['version'];paths=list(cache.glob('*/'+label+'.crate'))
    need(len(paths)==1,'Expected one locked crate: '+label)
    raw=read(paths[0],32*1024**2);need(sha(raw)==entry['checksum'],'Crate checksum mismatch: '+label)
    notices=[]
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
        members=t.getmembers();need(len(members)<=30000 and sum(m.size for m in members)<=256*1024**2,'Crate expansion bounds')
        def extract(m):
            need(m.isfile() and 0<m.size<=8*1024**2,'Notice bounds')
            with t.extractfile(m) as f:return f.read()
        manifests=[m for m in members if m.name==label+'/Cargo.toml'];need(len(manifests)==1,'Manifest missing/duplicate')
        package=tomllib.loads(extract(manifests[0]).decode('utf-8'))['package']
        need((package['name'],package['version'])==(entry['name'],entry['version']),'Crate identity mismatch')
        policy(package.get('license'))
        lf=package.get('license-file');seen=set()
        if lf:
            p=PurePosixPath(lf);need(not p.is_absolute() and '..' not in p.parts,'External license file')
        for m in members:
            p=PurePosixPath(m.name)
            if not p.parts or p.parts[0]!=label or '..' in p.parts:continue
            rel=PurePosixPath(*p.parts[1:]);name=rel.name.upper()
            if (re.match(r'^(LICENSE|LICENCE|COPYING|NOTICE|COPYRIGHT)([._-]|$)',name) and m.isfile()) or (lf and str(rel)==lf):
                need(str(rel) not in seen,'Duplicate notice');seen.add(str(rel));notices.append((str(rel),extract(m)))
        need(notices and (not lf or lf in seen),'Missing license texts: '+label)
    return {'name':entry['name'],'version':entry['version'],'checksum':entry['checksum'],'declared_license':package['license'],'notices':[{'path':n,'sha256':sha(b)} for n,b in notices]},notices

def python_input(path):
    raw=read(path,32*1024**2);need(sha(raw)==PYTHON_SHA,'Official Python SHA-256 mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist();need(len(names)==len(set(n.lower() for n in names)),'Duplicate Python files')
        need({'python.exe','python314.dll','python3.dll','python314.zip','python314._pth','LICENSE.txt','_sqlite3.pyd','sqlite3.dll'}<=set(names),'Unexpected official Python layout')
        license=z.read('LICENSE.txt');need(b'PYTHON SOFTWARE FOUNDATION LICENSE' in license.upper(),'PSF notice missing')
    return {'url':PYTHON_URL,'version':'3.14.11','sha256':PYTHON_SHA,'bytes':len(raw),'license_sha256':sha(license),'verification':'Published SHA-256 matched; Sigstore not independently verified'}

def collect(lock,cache,sysroot,python_zip,out):
    py=python_input(python_zip);raw=read(lock,128*1024);need(gitsha(raw)==LOCK_GIT,'Frozen Cargo.lock mismatch')
    entries=[p for p in tomllib.loads(raw.decode())['package'] if 'source' in p]
    need(len(entries)==39 and all(p['source']=='registry+https://github.com/rust-lang/crates.io-index' and re.fullmatch('[a-f0-9]{64}',p['checksum']) for p in entries),'Unexpected external dependency inventory')
    sections=[b'BCE private candidate; third-party notices, not legal certification.\nPython official unmodified runtime: see runtime/LICENSE.txt.\nSQLite deliverable: public domain dedication, https://www.sqlite.org/copyright.html\n']
    records=[]
    for p in entries:
        r,files=crate(p,cache);records.append(r)
        for n,b in files:sections.extend([('\n=== '+r['name']+' '+r['version']+' / '+r['declared_license']+' / '+n+' ===\n').encode(),b,b'\n'])
    # Preserve actual toolchain copyright and both Rust license texts; no download substitutions.
    dirs=[sysroot/'share/doc/rust',sysroot/'share/doc/rustc',sysroot/'share/doc/rust/html',sysroot/'share/doc/rust-std']
    runtime=[]
    for name in ('COPYRIGHT.html','LICENSE-APACHE','LICENSE-MIT'):
        paths=[d/name for d in dirs if (d/name).is_file()];need(paths,'Missing toolchain notice: '+name)
        b=read(paths[0],16*1024**2);runtime.append({'path':str(paths[0].relative_to(sysroot)),'sha256':sha(b)});sections.extend([('\n=== Rust toolchain '+name+' ===\n').encode(),b,b'\n'])
    notices=b''.join(sections);need(len(notices)<=MAX_NOTICE,'Combined notices cap')
    out.mkdir(exist_ok=False);(out/'THIRD_PARTY_NOTICES.txt').write_bytes(notices)
    receipt={'python':py,'lock_git_blob':LOCK_GIT,'crates':records,'rust_notices':runtime,'notices_sha256':sha(notices),'scope':'automated permissive declaration and notice gate; private candidate only; not public redistribution approval'}
    (out/'license_receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n',encoding='utf-8');print(json.dumps(receipt,sort_keys=True),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--lock',type=Path,required=True);p.add_argument('--cache',type=Path,required=True);p.add_argument('--sysroot',type=Path,required=True);p.add_argument('--python-zip',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();collect(a.lock,a.cache,a.sysroot,a.python_zip,a.out)
