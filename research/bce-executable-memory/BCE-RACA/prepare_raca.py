"""Build and qualify isolated RACA from an already available Git checkout and Rust cache."""
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PARENT = '9567f3d1e89322cee5647e6e769af0a3c2ccfcab'
ENGINE = 'e705dd71898e18f2469b4b1479d35e385ab91e5fb2801660a71c2356633d6b10'
TOOLCHAIN = '1.100.1-x86_64-pc-windows-msvc'
REL = Path('research/bce-executable-memory')
RACA = REL / 'BCE-RACA'


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gitsha(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()


def patch_source(raw, pairs):
    text = raw.decode('utf-8')
    for old, new in pairs:
        need(text.count(old) == 1, 'RACA patch anchor mismatch')
        text = text.replace(old, new, 1)
    return text.encode('utf-8')


def main(args):
    need(os.name == 'nt', 'Windows native only')
    work, exe = args.work, args.engine
    installed = (Path.home() / 'AppData/Local/BCEStudio').resolve()
    need(work.parent.is_dir() and not work.exists() and not work.is_relative_to(REPO)
         and not work.is_relative_to(installed), 'New disposable external workspace required')
    need(exe.is_file() and sha(exe) == ENGINE, 'Exact qualified MB6 engine required')
    need(re.fullmatch(r'[0-9a-f]{40}', args.commit), 'Exact commit required')
    need(shutil.disk_usage(work.parent).free >= 2 * 1024**3, 'Insufficient scratch disk')
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0',
               CARGO_NET_OFFLINE='true', CARGO_INCREMENTAL='0', PYTHONUTF8='1',
               PYTHONDONTWRITEBYTECODE='1', RUSTUP_TOOLCHAIN=TOOLCHAIN)
    def git(*cmd):
        return subprocess.check_output(['git', '-C', str(REPO), *cmd], env=env, timeout=60)
    need(git('rev-parse', 'HEAD').decode().strip() == args.commit, 'Checkout exact commit first')
    git('merge-base', '--is-ancestor', PARENT, args.commit)
    changed = git('diff', '--name-only', PARENT, args.commit).decode().splitlines()
    need(changed and all(p.startswith(RACA.as_posix() + '/') for p in changed), 'Out-of-scope paths')
    git('diff', '--exit-code', args.commit, '--', RACA.as_posix())
    work.mkdir()
    receipt = {'commit': args.commit, 'parent': PARENT, 'baseline_sha256': ENGINE,
               'status': 'HOLD', 'steps': [], 'independent_acceptance': 'HOLD'}
    def run(name, command, cwd, timeout=120):
        log = work / (name + '.log')
        step = {'name': name, 'status': 'HOLD'}
        receipt['steps'].append(step)
        try:
            with log.open('wb') as out:
                result = subprocess.run(command, cwd=cwd, env=env, stdout=out,
                                        stderr=subprocess.STDOUT, timeout=timeout, check=False)
            step['returncode'] = result.returncode
            need(result.returncode == 0, name + ' failed; no retry')
            step['status'] = 'PASS'
            return log
        finally:
            if log.is_file():
                step['log_sha256'] = sha(log)
    try:
        tools = subprocess.check_output(['rustup', 'toolchain', 'list'], env=env, timeout=30).decode()
        need(any(line.split()[0] == TOOLCHAIN for line in tools.splitlines() if line.split()),
             'Pinned Rust toolchain not installed; no download authorized')
        archive = work / 'source.zip'
        run('archive', ['git', '-C', str(REPO), 'archive', '--format=zip',
                        '--output=' + str(archive), args.commit, REL.as_posix()], REPO)
        stage = work / 'source'
        stage.mkdir()
        with zipfile.ZipFile(archive) as z:
            for item in z.infolist():
                p = (stage / item.filename).resolve()
                need(p.is_relative_to(stage) and not stat.S_ISLNK(item.external_attr >> 16), 'Unsafe archive entry')
            z.extractall(stage)
        research = stage / REL
        r2 = research / 'BCE-022-R2'
        candidate = research / 'BCE-RACA'
        run('r2-generate', [sys.executable, '-B', str(r2 / 'prepare_r2.py')], research)
        frozen = json.loads((r2 / 'generated.json').read_bytes())
        need(all(gitsha((r2 / name).read_bytes()) == digest for name, digest in frozen.items()), 'R2 source pin mismatch')
        native = work / 'candidate-native'
        shutil.copytree(r2 / 'native', native)
        target = native / 'BCE-011-D/src'
        patches = json.loads((candidate / 'native/patches.json').read_bytes())
        expected = json.loads((candidate / 'native/generated_raca.json').read_bytes())
        need(set(patches) == set(expected) == {'lib.rs', 'main.rs'}, 'Unexpected patch scope')
        for name, pairs in patches.items():
            raw = patch_source((target / name).read_bytes(), pairs)
            need(gitsha(raw) == expected[name], 'Generated candidate pin mismatch')
            (target / name).write_bytes(raw)
        shutil.copyfile(candidate / 'native/raca.rs', target / 'raca.rs')
        receipt['generated_rust_blobs'] = {name: gitsha((target / name).read_bytes()) for name in ('lib.rs', 'main.rs', 'raca.rs')}
        env['CARGO_TARGET_DIR'] = str(work / 'target')
        manifest = native / 'BCE-011-D/Cargo.toml'
        cargo = ['rustup', 'run', TOOLCHAIN, 'cargo']
        flags = ['--offline', '--locked', '--release', '--manifest-path', str(manifest)]
        run('cargo-build', cargo + ['build'] + flags, native, 1200)
        run('raca-unit', cargo + ['test'] + flags + ['--lib', 'raca::tests', '--', '--nocapture'], native, 600)
        binary = work / 'target/release/bce-native-runtime.exe'
        need(binary.is_file(), 'Candidate binary missing')
        receipt['candidate_sha256'] = sha(binary)
        run('native-qualification', [sys.executable, '-B', str(candidate / 'qualify_native.py'),
                                    '--engine', str(exe), '--candidate', str(binary),
                                    '--candidate-sha', receipt['candidate_sha256'],
                                    '--work', str(work / 'qualification'), '--commit', args.commit], research, 900)
        need(sha(binary) == receipt['candidate_sha256'] and sha(exe) == ENGINE, 'Executable changed')
        need(git('rev-parse', 'HEAD').decode().strip() == args.commit, 'Checkout changed')
        receipt['status'] = 'DEVELOPMENT_EXECUTED_REVIEW_RESULTS'
    except Exception as err:
        receipt['reason'] = str(err)
        print('HOLD:', err, file=sys.stderr)
    finally:
        (work / 'build_receipt.local.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    return int(receipt['status'] == 'HOLD')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--commit', required=True)
    for name in ('engine', 'work'):
        parser.add_argument('--' + name, required=True, type=lambda s: Path(s).resolve())
    raise SystemExit(main(parser.parse_args()))
