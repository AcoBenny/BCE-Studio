"""COG-001 delivery: exact existing RACA native source, one build, one functional flow."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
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

def build():
    check(os.name == 'nt' and os.environ.get('GITHUB_ACTIONS') == 'true', 'Disposable Windows Actions only')
    check(os.environ.get('GITHUB_REPOSITORY') == 'AcoBenny/BCE-Studio', 'Wrong repository')
    commit = os.environ['GITHUB_SHA']
    check(subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip() == commit, 'Wrong checkout')
    work = Path(os.environ['RUNNER_TEMP']) / 'cog001-native'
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
    # Retain this new executable before running the functional demonstration.
    dist=work/'delivery'
    dist.mkdir()
    target=dist/'candidate-raca.exe'
    shutil.copyfile(candidate,target)
    check(sha(target)==candidate_sha and 0<target.stat().st_size<=32*1024**2,'Delivery identity/size')
    receipt={'format':'cog001-build-v1','source_commit':commit,'engine_sha256':candidate_sha,
             'historical_r1_sha256':'d3c92c6406dd7fe2a13ed9fd8c187ea63e3651e42870859b5330473df44e125f',
             'toolchain':TOOLCHAIN,'bytes':target.stat().st_size,
             'native_source_blobs':{n:gitsha(native/'src'/n) for n in ('lib.rs','main.rs','raca.rs','executable.rs')},
             'port_blobs':{n:gitsha(HERE/n) for n in ('cognitive_frames.py','cognitive_port.py')},
             'status':'BUILT_NOT_YET_DEMONSTRATED','run_id':os.environ['GITHUB_RUN_ID']}
    (dist/'build-receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    (dist/'candidate-raca.exe.sha256').write_text(candidate_sha+'  candidate-raca.exe\n',encoding='ascii')
    (dist/'README.txt').write_text('Experimental RACA Windows x64 native runtime, not a standalone UI or Stable release.\n'
        'Verify SHA-256 against the retained build receipt. Functional demonstration status is separate.\n'
        'Source: https://github.com/AcoBenny/BCE-Studio/commit/'+commit+'\n'
        'Run: https://github.com/AcoBenny/BCE-Studio/actions/runs/'+os.environ['GITHUB_RUN_ID']+'\n',
        encoding='ascii')
    emit('COG001_BUILD',receipt)
    return 0

def demo():
    check(os.name=='nt' and os.environ.get('GITHUB_ACTIONS')=='true','Disposable Windows Actions only')
    check(os.environ.get('GITHUB_REPOSITORY')=='AcoBenny/BCE-Studio','Wrong repository')
    work=Path(os.environ['RUNNER_TEMP'])/'cog001-native'
    dist=work/'delivery'
    report=work/'report';report.mkdir()
    result=None
    started=time.monotonic()
    try:
        receipt=json.loads((dist/'build-receipt.json').read_bytes())
        engine=dist/'candidate-raca.exe'
        digest=sha(engine)
        check(receipt['source_commit']==os.environ['GITHUB_SHA'] and receipt['run_id']==os.environ['GITHUB_RUN_ID']
              and receipt['engine_sha256']==digest,'New engine receipt binding')
        check(receipt['port_blobs']=={n:gitsha(HERE/n) for n in ('cognitive_frames.py','cognitive_port.py')},'Port changed')
        import qualify_native as Q
        import coordinator
        import mb6_native
        import cognitive_port as P
        # The scoped admission is this exact build, not a new permanent whitelist.
        # Original port and solver remain unchanged; no inherited binary certification.
        with patch.object(Q,'ENGINE_SHA256',digest), patch.object(coordinator,'ENGINE_SHA256',digest), \
             patch.object(mb6_native,'ENGINE_SHA256',digest), patch.dict(P.ENGINES,{digest:'raca-r1-experimental'}):
            result=P.demo(work/'demo',engine,digest,Q)
        check(sha(engine)==digest,'Engine changed during demonstration')
        if result.get('status')=='PASS_DEMO':
            first,reuse=result['first'],result['reuse']
            summary={'status':'PASS_DEMO','engine_sha256':digest,'source_commit':receipt['source_commit'],
                     'first_cost':first['cost'],'reuse_cost':reuse['cost'],
                     'symbol_id':first['symbol']['stored_record_id'],
                     'same_revision':first['binding']==reuse['binding'],
                     'recertified':reuse['symbol']['recertified_record_id']==first['symbol']['stored_record_id'],
                     'first_results':first['packet']['results'],'reuse_results':reuse['packet']['results'],
                     'slots':first['packet']['slots'],'scope':result['scope'],'independent':'HOLD'}
            check(summary['same_revision'] and summary['recertified'],'Revision or symbol mismatch')
            # Keep the actual source-derived plan, not only its ID.
            symbol=work/'demo'/'symbols'/(summary['symbol_id']+'.json')
            check(symbol.is_file() and sha(symbol)==summary['symbol_id'],'Persisted plan digest mismatch')
            shutil.copyfile(symbol,report/'persisted-plan.json')
        else:
            summary={'status':result.get('status','HOLD_DEMO'),'engine_sha256':digest,'retry':False}
    except Exception as exc:
        summary={'status':'HOLD_DEMO','error_type':type(exc).__name__,'reason':str(exc)[:700],'retry':False}
    summary['elapsed_ms']=round((time.monotonic()-started)*1000,3)
    if result is not None:
        raw=json.dumps(result,ensure_ascii=True,allow_nan=False,indent=2).encode('ascii')
        check(len(raw)<=4*1024**2,'Demo report size')
        (report/'demo-result.json').write_bytes(raw)
    (report/'summary.json').write_text(json.dumps(summary,ensure_ascii=True,allow_nan=False,indent=2)+'\n',encoding='utf-8')
    emit('COG001_DEMO',summary)
    return 0 if summary['status']=='PASS_DEMO' else 2

if __name__=='__main__':
    check(len(sys.argv)==2 and sys.argv[1] in ('build','demo'),'Explicit build or demo')
    raise SystemExit(build() if sys.argv[1]=='build' else demo())
