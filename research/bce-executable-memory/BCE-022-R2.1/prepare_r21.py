"""Derive focused tests only; frozen R2 implementation and evidence untouched."""
import hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;R2=HERE.parent/'BCE-022-R2'
sys.path.insert(0,str(R2))
from prepare_r2 import build as build_r2
PINS={'native_checks.py':'7f677112e18196d2217d717dddf5611b0fb7dd3a','test_r2.py':'3ecc3cf9b2801957c79305cae21faa2991e61eb3','generated.json':'de84b739193dd8b56ceb7510f8fe7e2909491c26'}
def gitsha(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def read(name):
    raw=(R2/name).read_bytes()
    if gitsha(raw)!=PINS[name]:raise ValueError('Frozen mismatch '+name)
    return raw.decode()
def sub(s,a,b):
    if s.count(a)!=1:raise ValueError('Unexpected source shape')
    return s.replace(a,b,1)
def build():
    actual=build_r2()
    if actual!=json.loads(read('generated.json')):raise ValueError('Generated R2 mismatch')
    # Isolated derived test files; imports resolve exact frozen R2 implementation.
    prefix='import sys\nfrom pathlib import Path\nsys.path.insert(0,str(Path(__file__).resolve().parent.parent/"BCE-022-R2"))\n'
    s=read('test_r2.py');s=sub(s,'from unittest.mock import patch','from unittest.mock import patch\nfrom contextlib import closing')
    s=sub(s,"with sqlite3.connect(p) as c:c.execute('create table cell(n)');c.executemany('insert into cell values(?)',[(i,) for i in range(768)])","with closing(sqlite3.connect(p)) as c:\n    with c:c.execute('create table cell(n)');c.executemany('insert into cell values(?)',[(i,) for i in range(768)])")
    t=read('native_checks.py');t=sub(t,'import argparse,hashlib,json,sqlite3,tempfile','import argparse,hashlib,json,sqlite3,tempfile,sys')
    t=sub(t,"observed=snap(exe,p);require(observed==(a if committed else original_snapshot),'crash atomicity '+phase);check_snapshot(exe,p,S.SC);tests.append(phase)",'''expected=a if committed else original_snapshot
        recovery=run_session([sys.executable,'-I','-S',Path(__file__).resolve().parent/'recovery_fixture.py',root,phase],[{'op':'recover_fixture'}])
        print('BCE022_R21_RECOVERY '+json.dumps({'phase':phase,'receipt':recovery},sort_keys=True),flush=True)
        require(recovery['status']=='OK','fixture recovery HOLD '+phase)
        recovered=root/(phase+'-recovered.db');B.file_state(recovered)
        observed=snap(exe,recovered);require(observed==expected,'crash atomicity '+phase)
        check_snapshot(exe,recovered,S.SC)
        require(B.file_state(db)==original and snap(exe,db)==original_snapshot,'original changed')
        print('BCE022_R21_CRASH_PASS '+json.dumps({'phase':phase,'cells':len(observed['cells']),'sequence':observed['sequence']},sort_keys=True),flush=True);tests.append(phase)''')
    out={'test_adapter_r21.py':prefix+s,'native_checks_r21.py':prefix+t}
    for name,body in out.items():
        compile(body,name,'exec');(HERE/name).write_bytes(body.encode())
    return {'frozen_r2':actual,'derived':{k:gitsha(v.encode()) for k,v in out.items()}}
if __name__=='__main__':print(json.dumps(build(),sort_keys=True))
