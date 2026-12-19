"""Fail-closed input and notice collection for the Windows candidate artifact."""
import argparse, hashlib, json, re, io, tarfile, tomllib, zipfile, subprocess, os, stat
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

# Source inventory observed at the exact compiler commit from the failed job.
RUST_COMMIT='20ddd01716a87c0fcf06ae4752d85a4abc15bcdf'
RUST_RELEASE='1.100.1'
RUST_HOST='x86_64-pc-windows-msvc'
RUST_REUSE_PINS={
    'Apache-2.0.txt':'137069b823873b8bcf42979bcf8e9371052d26a2',
    'BSD-2-Clause.txt':'5f662b354cd40cd5339d5aa05d74b15405138230',
    'CC-BY-SA-4.0.txt':'7d4f96c54aa155a17387e64501c50b6a0469932c',
    'GCC-exception-3.1.txt':'eecede4d0707e2b8ff69c24c5c0160f00ada80e9',
    'GPL-2.0-only.txt':'492485e09b411a53771ce08b50cfc4cb1bf4edde',
    'GPL-3.0-or-later.txt':'37b6b8e91b85e34ac07f77bb6d5d9f90626f8d60',
    'ISC.txt':'6f41c8c63b96e0460597a8dc1255d9c7a65482fa',
    'LLVM-exception.txt':'fa4b725a0ee50ef723ce5292865e54de7b0bfca4',
    'MIT.txt':'2071b23b0e08594ea6bc99ac71129ef992abf498',
    'NCSA.txt':'bb193323bf615d67c591d677636dfdcfba6ec7ff',
    'OFL-1.1.txt':'6fe84ee21ebe5d2b54dc63b53b4d5c404c083409',
    'Unicode-3.0.txt':'ee8e69b233293872fcb4d6d4930ec196b63626e7',
}

def unlinked(p):
    """Reject symlinks and Windows reparse points on supported Python versions."""
    try:
        info = p.lstat()
        if stat.S_ISLNK(info.st_mode):
            return False
        junction_check = getattr(p, 'is_junction', None)
        if junction_check is not None:
            return not junction_check()
        # Path.is_junction() was added in Python 3.12. Keep the gate usable on
        # older supported runners without treating an unavailable API as proof
        # that a Windows path is ordinary. On Windows, reparse-point attributes
        # cover junctions and other reparse-based directory redirections.
        if os.name == 'nt':
            attributes = getattr(info, 'st_file_attributes', None)
            reparse = getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400)
            return attributes is not None and not (attributes & reparse)
        return True
    except OSError:
        return False

def rust_identity(sysroot):
    exe=sysroot/'bin/rustc.exe'
    need(exe.is_file() and unlinked(exe),'Exact Rust compiler missing')
    # Use the same PATH-resolved compiler that the unchanged build command uses.
    def run(*args):
        return subprocess.run(['rustc',*args],check=True,capture_output=True,
                              text=True,timeout=15).stdout.strip()
    v=run('-Vv')
    fields={}
    for line in v.splitlines():
        if ': ' in line:
            k,value=line.split(': ',1)
            need(k not in fields,'Duplicate Rust identity field: '+k)
            fields[k]=value
    expected={'commit-hash':RUST_COMMIT,'release':RUST_RELEASE,'host':RUST_HOST}
    need(all(fields.get(k)==val for k,val in expected.items()),'Rust identity changed; review required')
    need(Path(run('--print','sysroot')).resolve()==sysroot.resolve(),'Rust sysroot mismatch')
    # Confirm the direct executable reports the same identity as the PATH tool.
    direct=subprocess.run([str(exe),'-Vv'],check=True,capture_output=True,
                          text=True,timeout=15).stdout.strip()
    need(direct==v,'Rust executable identity mismatch')
    cargo=subprocess.run(['cargo','--version'],check=True,capture_output=True,
                         text=True,timeout=15).stdout.strip()
    need(cargo.split()[:2]==['cargo',RUST_RELEASE],'Cargo version changed; review required')
    return {**expected,'rustc_verbose':v,'cargo_version':cargo}

def rust_notices(sysroot):
    root=sysroot/'share/doc/rust'; licenses=root/'licenses'
    for directory in (sysroot,sysroot/'share',sysroot/'share/doc',root,licenses):
        need(directory.is_dir() and unlinked(directory),'Missing or linked Rust notice directory: '+str(directory))
    need(set(p.name for p in licenses.iterdir())==set(RUST_REUSE_PINS),
         'Rust REUSE inventory mismatch; review required')
    records=[]; payload=[]
    # These are generated by the official compiler distribution build; record
    # actual bytes rather than pretending source-tree pins authenticate them.
    for name in ('COPYRIGHT.html','COPYRIGHT-library.html'):
        p=root/name; need(unlinked(p),'Linked Rust copyright: '+name)
        b=read(p,16*1024**2)
        need(b'<html' in b.lower() and b'copyright' in b.lower(),'Unexpected Rust copyright HTML: '+name)
        records.append({'path':p.relative_to(sysroot).as_posix(),'sha256':sha(b),'source':'installed generated copyright; content identity not independently authenticated'})
        payload.append((p.relative_to(sysroot).as_posix(),b))
    for name,pin in sorted(RUST_REUSE_PINS.items()):
        p=licenses/name; need(unlinked(p),'Linked Rust REUSE text: '+name)
        b=read(p,1024**2)
        need(gitsha(b)==pin,'Rust REUSE source blob mismatch: '+name)
        records.append({'path':p.relative_to(sysroot).as_posix(),'sha256':sha(b),'source_git_blob':pin,'source_commit':RUST_COMMIT})
        payload.append((p.relative_to(sysroot).as_posix(),b))
    return records,payload

def collect(lock,cache,sysroot,python_zip,out):
    identity=rust_identity(sysroot)
    runtime,rust_payload=rust_notices(sysroot)
    py=python_input(python_zip);raw=read(lock,128*1024);need(gitsha(raw)==LOCK_GIT,'Frozen Cargo.lock mismatch')
    entries=[p for p in tomllib.loads(raw.decode())['package'] if 'source' in p]
    need(len(entries)==39 and all(p['source']=='registry+https://github.com/rust-lang/crates.io-index' and re.fullmatch('[a-f0-9]{64}',p['checksum']) for p in entries),'Unexpected external dependency inventory')
    sections=[b'BCE Windows candidate artifact; third-party notices, not legal certification or a project license grant.\nPython official unmodified runtime: see runtime/LICENSE.txt.\nSQLite deliverable: public domain dedication, https://www.sqlite.org/copyright.html\n']
    records=[]
    for p in entries:
        r,files=crate(p,cache);records.append(r)
        for n,b in files:sections.extend([('\n=== '+r['name']+' '+r['version']+' / '+r['declared_license']+' / '+n+' ===\n').encode(),b,b'\n'])
    for n,b in rust_payload:
        sections.extend([('\n=== Rust toolchain '+n+' ===\n').encode(),b,b'\n'])
    notices=b''.join(sections);need(len(notices)<=MAX_NOTICE,'Combined notices cap')
    out.mkdir(exist_ok=False);(out/'THIRD_PARTY_NOTICES.txt').write_bytes(notices)
    receipt={'python':py,'lock_git_blob':LOCK_GIT,'crates':records,'rust_identity':identity,'rust_notices':runtime,'notices_sha256':sha(notices),'scope':'automated permissive declaration and notice gate; not legal certification or a project license grant; candidate artifact only'}
    (out/'license_receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n',encoding='utf-8');print(json.dumps(receipt,sort_keys=True),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--lock',type=Path,required=True);p.add_argument('--cache',type=Path,required=True);p.add_argument('--sysroot',type=Path,required=True);p.add_argument('--python-zip',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();collect(a.lock,a.cache,a.sysroot,a.python_zip,a.out)
