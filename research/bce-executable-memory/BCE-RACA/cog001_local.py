"""COG-001 single offline pilot with an existing exact RACA binary.
Explicit invocation only. No build, download, install, CI, git write or retry.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

BASE = '0d71b7b3f0329d2fcff9e8be56d14f6b0b1bb24f'
ENGINE = 'd3c92c6406dd7fe2a13ed9fd8c187ea63e3651e42870859b5330473df44e125f'
PREFIX = 'research/bce-executable-memory'
PORT_PINS = {'cognitive_frames.py':'f4238cf7906686ed938fa147f41e2f2f8d7774fb',
             'cognitive_port.py':'960922f927988e42ee8224f2335d162167a3136a'}


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def blob(path):
    b = path.read_bytes()
    return hashlib.sha1(f'blob {len(b)}\0'.encode() + b).hexdigest()


def run(argv, cwd, timeout, log):
    with log.open('xb') as f:
        r = subprocess.run(argv, cwd=cwd, stdout=f, stderr=subprocess.STDOUT,
                           timeout=timeout, check=False)
    need(r.returncode == 0, f'{log.name}: exit {r.returncode}; no retry')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo', required=True, type=Path)
    ap.add_argument('--engine', required=True, type=Path)
    ap.add_argument('--work', required=True, type=Path)
    args = ap.parse_args()
    need(os.name == 'nt' and sys.version_info >= (3,12), 'Windows native Python 3.12+ required')
    repo, engine, work = (v.resolve() for v in (args.repo, args.engine, args.work))
    installed = (Path.home() / 'AppData' / 'Local' / 'BCEStudio').resolve()
    need(engine.is_file() and sha(engine) == ENGINE,
         'HOLD_NO_EXACT_ENGINE: provide retained RACA R1 binary with exact SHA-256; no substitution')
    need(repo.is_dir() and not work.exists() and work.parent.is_dir()
         and not work.is_relative_to(repo) and not repo.is_relative_to(work)
         and not work.is_relative_to(installed) and not installed.is_relative_to(work),
         'new disposable work root outside checkout and installed workspace required')
    # Only existing objects; neither fetch nor checkout is performed.
    subprocess.run(['git', 'cat-file', '-e', BASE+'^{commit}'], cwd=repo,
                   check=True, timeout=15, stdout=subprocess.DEVNULL)
    work.mkdir()
    archive = work / 'source.zip'
    run(['git','archive','--format=zip','--output='+str(archive),BASE,PREFIX],
        repo,60,work/'archive.log')
    stage = work/'source'; stage.mkdir()
    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        need(len(infos)<=10000 and sum(i.file_size for i in infos)<=256*1024**2,
             'source archive cap')
        for i in infos:
            q = PurePosixPath(i.filename)
            need(not q.is_absolute() and '..' not in q.parts
                 and '\\' not in i.filename and ':' not in i.filename
                 and (i.external_attr >> 16 & 0o170000) != 0o120000,
                 'unsafe archive path')
        z.extractall(stage)
    root = stage/PREFIX
    cog = root/'BCE-RACA'
    need(all(blob(cog/n)==v for n,v in PORT_PINS.items()),'port source mismatch')
    # Same frozen Python generator used in R1; git archive already has raw blob bytes.
    # No Rust compiler, native build or crate download.
    run([sys.executable,'-B',str(root/'BCE-022-R2'/'prepare_r2.py')],
        root,60,work/'generate.log')
    r2 = root/'BCE-022-R2'
    pins = json.loads((r2/'generated.json').read_bytes())
    need(all(blob(r2/n)==v for n,v in pins.items()),'generated dependency mismatch')
    need(sha(engine)==ENGINE,'engine changed before demo')
    result_path = work/'result.json'
    with result_path.open('xb') as out, (work/'demo.stderr.log').open('xb') as err:
        r = subprocess.run([sys.executable,'-B',str(cog/'cognitive_port.py'),
                            '--engine',str(engine),'--demo-root',str(work/'demo')],
                           cwd=cog,stdout=out,stderr=err,timeout=120,check=False)
    need(sha(engine)==ENGINE,'engine changed during demo')
    need(result_path.stat().st_size<=4*1024**2,'demo result cap')
    result=json.loads(result_path.read_bytes())
    if r.returncode != 0 or result.get('status')!='PASS_DEMO':
        print(json.dumps({'status':'HOLD_DEMO','native_status':result.get('status'),
                          'exit':r.returncode,'retry':False}))
        return 2
    # Public summary only; full proofs, source paths and workspace stay local.
    first, reuse = result['first'], result['reuse']
    summary={'status':'PASS_DEMO','source_commit':BASE,'engine_sha256':ENGINE,
             'first_cost':first['cost'],'reuse_cost':reuse['cost'],
             'symbol_id':first['symbol']['stored_record_id'],
             'recertified':reuse['symbol']['recertified_record_id']==first['symbol']['stored_record_id'],
             'scope':'source-derived plan; same revision new entity; not autonomous induction',
             'independent':'HOLD'}
    (work/'result.public.json').write_text(json.dumps(summary,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps(summary))
    return 0


if __name__=='__main__':
    try:
        raise SystemExit(main())
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        # Logs remain local. No build, repair, alternate engine or automatic retry.
        print(json.dumps({'status':'HOLD','reason':type(exc).__name__+': '+str(exc)[:240],
                          'retry':False}))
        raise SystemExit(2)
