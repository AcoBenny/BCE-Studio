"""One disposable public standard Windows runner campaign. No historical binary substitution."""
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
    work = Path(os.environ['RUNNER_TEMP']) / 'raca-dev004'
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
    run('baseline-build',cargo+['build']+flags,300)
    exe = work/'target/release/bce-native-runtime.exe'
    baseline = work/'baseline-r2.exe'
    shutil.copyfile(exe,baseline)
    baseline_sha = sha(baseline)
    baseline_kind = 'EXACT_MB6_BINARY' if baseline_sha==HISTORICAL else 'R2_SOURCE_REBUILD_NOT_HISTORICAL_MB6'
    emit('RACA_BASELINE',{'classification':baseline_kind,'sha256':baseline_sha,'historical_sha256':HISTORICAL})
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
    run('candidate-build',cargo+['build']+flags,180)
    candidate=work/'candidate-raca.exe'
    shutil.copyfile(exe,candidate)
    candidate_sha=sha(candidate)
    check(candidate_sha!=baseline_sha,'Candidate binary identical to baseline')
    emit('RACA_CANDIDATE',{'sha256':candidate_sha})
    output=run('raca-unit',cargo+['test']+flags+['--lib','raca::tests','--','--nocapture'],180,True)
    check('3 passed' in output,'Expected three RACA unit tests not observed')
    # Historical MB6 executable not available in public repo. Preserve its identity in receipts.
    # A same-source rebuilt baseline is admitted ONLY to this disposable synthetic comparison.
    # Original MB6 gate/source and production/installed memory remain untouched.
    import qualify_native as Q
    import coordinator
    import mb6_native
    args=SimpleNamespace(engine=baseline,candidate=candidate,candidate_sha=candidate_sha,
                         work=work/'qualification',commit=commit)
    with patch.object(Q,'ENGINE_SHA256',baseline_sha), patch.object(coordinator,'ENGINE_SHA256',baseline_sha), patch.object(mb6_native,'ENGINE_SHA256',baseline_sha):
        rc=Q.main(args)
    result=json.loads((args.work/'results.local.json').read_bytes())
    check(sha(baseline)==baseline_sha and sha(candidate)==candidate_sha,'Binary identity changed')
    summary={'classification':baseline_kind,'historical_sha256':HISTORICAL,'baseline_sha256':baseline_sha,
             'candidate_sha256':candidate_sha,'commit':commit,'status':result['status'],
             'performance':result.get('performance'),'reason':result.get('reason'),
             'independent_acceptance':'HOLD','raw_result_sha256':sha(args.work/'results.local.json'),
             'elapsed_ms':result.get('elapsed_ms'),'workloads':{},'controls':list(result.get('controls',{}))}
    for lane, data in result.get('workloads',{}).items():
        arms=data['arms']
        summary['workloads'][lane]={name:{'groups':len(groups),'queries':sum(len(g['rows']) for g in groups),
            'work':sum(g['charged_work'] for g in groups),'wall_ms':[g['wall_ms'] for g in groups],
            'statuses':{s:sum(r['status']==s for g in groups for r in g['rows']) for s in ('OK','UNKNOWN','REFUTED','CONFLICT','HOLD')}}
            for name,groups in arms.items()}
        for name in ('enabled_vs_mb6','disabled_vs_mb6'):
            if name in data: summary['workloads'][lane][name]=data[name]
        # Retain row-level receipts in native logs, no public executable or paid artifact.
        for name,groups in arms.items():
            for i,g in enumerate(groups):
                emit('RACA_ROWS',{'lane':lane,'arm':name,'group':i,'metrics':g['metrics'],
                  'rows':[{k:r[k] for k in ('goal','status','matches','verified','charged_work','proof_sha256','proof_sources_sha256','cache_hit','solver')} for r in g['rows']]})
    emit('RACA_SUMMARY',summary)
    if (args.work/'error.local.log').is_file(): print((args.work/'error.local.log').read_text(encoding='utf-8'),flush=True)
    return rc

if __name__=='__main__':
    raise SystemExit(main())
