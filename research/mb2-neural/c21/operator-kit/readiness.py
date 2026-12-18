#!/usr/bin/env python3
"""Offline public candidate verification. No execution, extraction, network or private input."""
import argparse
import hashlib
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / 'operator-kit/readiness-catalog.json'
class Hold(RuntimeError): pass
def need(test, why):
    if not test: raise Hold(why)
def sha(b): return hashlib.sha256(b).hexdigest()
def read(path, size=None, limit=16*1024*1024):
    need(path.is_file() and not path.is_symlink(), 'missing or nonregular public file')
    with path.open('rb') as f: b=f.read(limit+1)
    need(len(b)<=limit and (size is None or len(b)==size), 'public file size mismatch')
    return b
def bindings(root, files):
    for name, digest in files.items():
        need(sha(read(root/name))==digest, 'public pin mismatch: '+name)
def architecture(b, kind):
    if kind=='linux':
        return len(b)>=64 and b[:6]==b'\x7fELF\x02\x01' and b[18:20]==b'\x3e\x00'
    if len(b)<64 or b[:2]!=b'MZ': return False
    off=struct.unpack_from('<I',b,60)[0]
    return off<=len(b)-26 and b[off:off+6]==b'PE\x00\x00\x64\x86' and b[off+24:off+26]==b'\x0b\x02'
def verify_zip(blob, spec, kind, root):
    import io
    need(len(blob)==spec['bytes'] and sha(blob)==spec['sha256'], 'archive SHA/size mismatch')
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        infos=z.infolist(); names=[i.filename for i in infos]
        need(len(names)==len(set(names)) and set(names)==set(spec['members'])|{'SHA256SUMS'}, 'archive entry set mismatch')
        need(all(not i.is_dir() and not i.flag_bits&1 and 0<i.file_size<=16*1024*1024 for i in infos), 'archive member bound')
        need(sum(i.file_size for i in infos)<=24*1024*1024, 'archive expansion bound')
        need(z.testzip() is None, 'archive CRC')
        manifest={}
        for line in z.read('SHA256SUMS').decode('ascii').splitlines():
            m=re.fullmatch(r'([0-9a-f]{64})  ([A-Za-z0-9_.-]+)',line)
            need(m is not None and m[2] not in manifest, 'manifest syntax or duplicate')
            manifest[m[2]]=m[1]
        need(manifest==spec['members'], 'manifest pins mismatch')
        for name, expected in manifest.items():
            b=z.read(name);need(sha(b)==expected, 'member digest mismatch')
            if name in spec['binaries']: need(architecture(b,kind), 'wrong executable architecture')
            if name in spec['receipts']: need(b==read(root/spec['receipts'][name]), 'receipt bytes mismatch')
    return len(spec['binaries'])
def verify(root, selected):
    c=json.loads(read(root/'operator-kit/readiness-catalog.json'))
    need(c['status']=='HOLD_REFERENCE' and c['r2']=='HOLD' and c['real_execution_authorized'] is False, 'catalog scope')
    bindings(root,c['public_pins'])
    result={}
    for kind in selected:
        a=c['platforms'][kind]
        result[kind]={'archive_verified':True,'binaries_verified':verify_zip(read(root/a['archive'],a['bytes']),a,kind,root),
                      'native_qualification':'HISTORICAL_MODEL_FREE_PASS','operational_admission':False}
    return {'status':'HOLD_REFERENCE','r2':'HOLD','public_packet_verified':True,'platforms':result,
            'real_execution_authorized':False,'independence_certified':False,
            'next':'independent O2 appointment, private host/custody and signed review; O3 separately'}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--platform',choices=('windows','linux','all'),default='all')
    a=p.parse_args()
    try:
        selected=('windows','linux') if a.platform=='all' else (a.platform,)
        print(json.dumps(verify(ROOT,selected),sort_keys=True));return 0
    except (Hold,OSError,ValueError,KeyError,TypeError,zipfile.BadZipFile,RuntimeError) as e:
        print(json.dumps({'status':'HOLD_REFERENCE','public_packet_verified':False,'reason':str(e)}));return 2
if __name__=='__main__':sys.exit(main())
