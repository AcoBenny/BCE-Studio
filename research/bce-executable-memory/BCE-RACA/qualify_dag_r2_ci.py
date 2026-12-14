"""DEV010R2 compositional recovery; no historical binary admission."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HISTORICAL = 'e705dd71898e18f2469b4b1479d35e385ab91e5fb2801660a71c2356633d6b10'
TOOLCHAIN = '1.100.1-x86_64-pc-windows-msvc'

def check(ok, msg):
    if not ok:
        raise RuntimeError(msg)

def gitsha(p):
    raw = p.read_bytes()
    return hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def emit(tag, value):
    print(tag + ' ' + json.dumps(value, sort_keys=True, separators=(',', ':')), flush=True)

def main():
    check(os.name == 'nt' and os.environ.get('GITHUB_ACTIONS') == 'true', 'Disposable Windows Actions only')
    check(os.environ.get('GITHUB_REPOSITORY') == 'AcoBenny/BCE-Studio', 'Wrong repository')
    commit = os.environ['GITHUB_SHA']
    check(subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip() == commit, 'Wrong checkout')
    work = Path(os.environ['RUNNER_TEMP']) / 'raca-dev010r2'
    work.mkdir()
    env = dict(os.environ, RUSTUP_TOOLCHAIN=TOOLCHAIN, CARGO_NET_RETRY='0', CARGO_HTTP_TIMEOUT='30',
               CARGO_INCREMENTAL='0', CARGO_TARGET_DIR=str(work / 'target'), PYTHONUTF8='1')
    def run(label, cmd, timeout=180, capture=False):
        print('RACA_STEP_BEGIN ' + label, flush=True)
        started = time.monotonic()
        result = subprocess.run(cmd, cwd=ROOT, env=env, timeout=timeout, text=True,
                                stdout=subprocess.PIPE if capture else None,
                                stderr=subprocess.STDOUT if capture else None)
        if capture:
            print(result.stdout, flush=True)
        emit('RACA_STEP_END', {'name':label,'returncode':result.returncode,'seconds':round(time.monotonic()-started,3)})
        check(result.returncode == 0, label + ' failed, no retry')
        return result.stdout
    run('restore-frozen', [sys.executable,'-B',str(ROOT/'BCE-013/restore_frozen.py')])
    run('r2-generate', [sys.executable,'-B',str(ROOT/'BCE-022-R2/prepare_r2.py')])
    r2 = ROOT/'BCE-022-R2'
    pins = json.loads((r2/'generated.json').read_bytes())
    check(all(gitsha(r2/name)==pin for name,pin in pins.items()), 'Frozen generated source differs')
    emit('RACA_R2_PINS', pins)
    # Official Rust and locked crates are the only dependency acquisition in the ephemeral runner.
    installed = subprocess.check_output(['rustup','toolchain','list'],env=env,text=True,timeout=30)
    if not any(line.split()[0]==TOOLCHAIN for line in installed.splitlines() if line.split()):
        run('toolchain', ['rustup','toolchain','install',TOOLCHAIN,'--profile','minimal','--no-self-update'],180)
    run('rust-version',['rustup','run',TOOLCHAIN,'rustc','-Vv'])
    native = r2/'native/BCE-011-D'
    manifest = str(native/'Cargo.toml')
    cargo = ['rustup','run',TOOLCHAIN,'cargo']
    run('locked-fetch', cargo+['fetch','--locked','--manifest-path',manifest],180)
    flags = ['--offline','--locked','--release','--manifest-path',manifest]
    exe = work/'target/release/bce-native-runtime.exe'
    # Modify only generated runtime in the ephemeral checkout.
    from prepare_raca import patch_source
    patches=json.loads((HERE/'native/patches.json').read_bytes())
    expected=json.loads((HERE/'native/generated_raca.json').read_bytes())
    check(set(patches)==set(expected)=={'lib.rs','main.rs'},'Patch scope')
    for name,pairs in patches.items():
        p=native/'src'/name
        p.write_bytes(patch_source(p.read_bytes(),pairs))
        check(gitsha(p)==expected[name],'Candidate source mismatch')
    shutil.copyfile(HERE/'native/raca.rs',native/'src/raca.rs')
    emit('RACA_CANDIDATE_PINS',{name:gitsha(native/'src'/name) for name in ('lib.rs','main.rs','raca.rs')})
    patches=json.loads((HERE/'native/executable_patches.json').read_bytes())
    expected=json.loads((HERE/'native/generated_executable.json').read_bytes())
    check(set(patches)==set(expected)=={'lib.rs','main.rs'},'Executable patch scope')
    for name,pairs in patches.items():
        p=native/'src'/name
        p.write_bytes(patch_source(p.read_bytes(),pairs))
        check(gitsha(p)==expected[name],'Executable generated pin mismatch')
    shutil.copyfile(HERE/'native/executable.rs',native/'src/executable.rs')
    check(gitsha(native/'src/raca.rs')=='891632991de6e295573cda8596f9dfb1f6ac3a56','DEV004 policy source changed')
    emit('RACA_EXEC_PINS',{name:gitsha(native/'src'/name) for name in ('lib.rs','main.rs','raca.rs','executable.rs')})
    check(gitsha(native/'src/executable.rs')=='62bf8ae12df72d92a6db2b3c7ab788c1191084a8','DEV006 operator source changed')
    run('candidate-build',cargo+['build']+flags,300)
    candidate=work/'candidate-raca.exe'
    shutil.copyfile(exe,candidate)
    candidate_sha=sha(candidate)
    emit('RACA_CANDIDATE',{'sha256':candidate_sha})
    import qualify_native as Q
    import coordinator
    import mb6_native
    import qualify_dag_r2 as D
    fixture=HERE/'DEV010R2_FIXTURES.json'
    check(gitsha(fixture)=='6bb2b986cdba07001254d5d38c89325138107e5c','Frozen fixture changed')
    emit('RACA_D10R2_SOURCE_PINS', {n:gitsha(HERE/n) for n in ('dag_worker.py','dag_r1_library.py','dag_r2_worker.py','dag_r2_search.py','dag_r2_rational.py','qualify_dag_r2.py','DEV010R2_FIXTURES.json')})
    schema=json.loads(fixture.read_bytes())['schema']
    with patch.object(Q,'ENGINE_SHA256',candidate_sha), patch.object(coordinator,'ENGINE_SHA256',candidate_sha), patch.object(mb6_native,'ENGINE_SHA256',candidate_sha), patch.object(Q.S,'SC',schema):
        result=D.run(candidate,candidate_sha,work/'dag',emit)
    check(sha(candidate)==candidate_sha,'Candidate binary changed')
    result['commit']=commit
    result['candidate_sha256']=candidate_sha
    result['historical_sha256']=HISTORICAL
    emit('RACA_D10R2_SUMMARY',result)
    return 0

if __name__=='__main__':
    raise SystemExit(main())
