"""BCE MB1 offline bootstrap. Trust the exact COG005 source manifest and retained engine.
No network, download, install, native build, model launch or Stable mutation.
"""
import argparse
import hashlib
import json
import os
import platform
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
BASE = '222902a02fba39cc211f1aabec52ea82d82ece5e'
MANIFEST = '83478c285234a055728d36708e2c4bf5a1357840'
SOURCE_BASE = '86653a149b59b009125b52cb7e9616aab3978db6'
ENGINE = 'ad91342a74b87eda0cc9df2a3be487fee9cb6ab3880238b29513288a3a8feea6'
PREFIX = 'research/bce-executable-memory/'
MANIFEST_PATH = 'BCE-RACA/COG005_SOURCE.json'
SDM_PATH = 'BCE-SDM-001/dependency_policy.py'
SDM_PIN = 'fd23f24071adc00a7d23dc35b36ec628431a1bd4'
MAX_FILE, MAX_TOTAL = 32*1024**2, 128*1024**2


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def blob(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()


def ordinary(path):
    return not path.is_symlink() and not getattr(path, 'is_junction', lambda: False)()


def valid_name(name):
    q = PurePosixPath(name)
    return (type(name) is str and name == str(q) and not q.is_absolute() and
            bool(q.parts) and all(p not in ('.', '..') and p.rstrip(' .') == p and
            not any(c in p for c in '\\:<>")|?*') and not p.split('.')[0].upper() in
            {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]}
            for p in q.parts))


def checked(raw, pin, name):
    if blob(raw) != pin:
        raw = raw.replace(b'\r\n', b'\n')
    need(blob(raw) == pin, 'Source identity mismatch: '+name)
    return raw


class Source:
    def __init__(self, path):
        self.path = Path(path).absolute()
        need(ordinary(self.path), 'Linked source root refused')
        self.archive = None
        if self.path.is_dir():
            candidates = (self.path/PREFIX, self.path)
            roots = [p for p in candidates if (p/MANIFEST_PATH).is_file()]
            need(len(roots) == 1, 'Expected one BCE source tree')
            self.root = roots[0].absolute()
        else:
            need(self.path.is_file() and self.path.stat().st_size <= 256*1024**2,
                 'Source ZIP missing or oversized')
            self.archive = zipfile.ZipFile(self.path)
            try:
                infos = self.archive.infolist()
                need(len(infos) <= 15000, 'Source ZIP entry cap')
                self.index = {}
                for i in infos:
                    key = i.filename.casefold()
                    need(key not in self.index, 'Duplicate ZIP path')
                    self.index[key] = i
                ends = [i.filename for i in infos if i.filename.endswith(PREFIX+MANIFEST_PATH)]
                need(len(ends) == 1, 'Expected one BCE source manifest in ZIP')
                self.prefix = ends[0][:-len(MANIFEST_PATH)]
                need(valid_name(self.prefix.rstrip('/')), 'Unsafe ZIP source root')
            except BaseException:
                self.archive.close()
                raise

    def read(self, name):
        need(valid_name(name), 'Unsafe source path')
        if self.archive:
            exact = self.prefix+name
            i = self.index.get(exact.casefold())
            need(i is not None and i.filename == exact and not i.is_dir() and
                 (i.external_attr >> 16 & 0o170000) != stat.S_IFLNK and
                 0 <= i.file_size <= MAX_FILE, 'Missing or unsafe source: '+name)
            with self.archive.open(i) as f:
                raw = f.read(MAX_FILE+1)
            need(len(raw) == i.file_size, 'ZIP member size mismatch')
            return raw
        p = self.root.joinpath(*PurePosixPath(name).parts)
        for item in (p, *p.parents):
            need(ordinary(item), 'Linked source path refused')
            if item == self.root.parent:
                break
        need(p.is_file() and p.stat().st_size <= MAX_FILE, 'Missing or oversized source: '+name)
        with p.open('rb') as f:
            raw = f.read(MAX_FILE+1)
        need(len(raw) <= MAX_FILE, 'Source byte cap')
        return raw

    def close(self):
        if self.archive:
            self.archive.close()


def stage(source, dest, manifest_pin=MANIFEST, source_base=SOURCE_BASE, extra=None):
    """Exact local recovery into a new isolated directory, never in-place repair."""
    need(dest.is_dir() and ordinary(dest) and not any(dest.iterdir()), 'Empty staging directory required')
    mf = checked(source.read(MANIFEST_PATH), manifest_pin, MANIFEST_PATH)
    m = json.loads(mf)
    need(m['base'] == source_base and type(m['files']) is dict and
         0 < len(m['files']) <= 2000, 'Invalid source manifest')
    pins = dict(m['files'])
    for name,pin in (extra or {}).items():
        need(name not in pins or pins[name] == pin, 'Conflicting source pin')
        pins[name] = pin
    need(len({p.casefold() for p in pins}) == len(pins) and MANIFEST_PATH not in pins,
         'Conflicting source names')
    total = 0
    for name, pin in sorted(pins.items()):
        need(valid_name(name) and type(pin) is str and len(pin) == 40 and all(c in '0123456789abcdef' for c in pin), 'Invalid source pin')
        raw = checked(source.read(name), pin, name)
        total += len(raw)
        need(total <= MAX_TOTAL, 'Source byte budget exceeded')
        p = dest.joinpath(*PurePosixPath(name).parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open('xb') as f:
            f.write(raw)
    return {'files': len(pins), 'bytes': total, 'manifest_blob': manifest_pin,
            'source_base': source_base, 'method': 'exact local staging; no outer ZIP digest assertion'}


def verify_engine(path):
    need(ordinary(path) and path.is_file() and path.stat().st_size == 2951680,
         'HOLD_NO_EXACT_ENGINE')
    with path.open('rb') as f:
        need(hashlib.file_digest(f, 'sha256').hexdigest() == ENGINE, 'HOLD_NO_EXACT_ENGINE')
        f.seek(0x3c); pe = struct.unpack('<I', f.read(4))[0]
        need(64 <= pe < 4096, 'PE header')
        f.seek(pe)
        need(f.read(6) == b'PE\x00\x00\x64\x86', 'Windows AMD64 engine required')
    return ENGINE


def source_choice(explicit=None):
    if explicit:
        return Path(explicit).absolute()
    for root in (HERE.parent, HERE.parent.parent, HERE/PREFIX):
        if (root/MANIFEST_PATH).is_file():
            return root
    names = (f'BCE-Studio-{BASE}.zip', 'BCE-source-base.zip', f'BCE-Studio-{BASE}')
    matches = [p for n in names if (p:=HERE/n).exists()]
    if not matches:
        matches = [p for n in names if (p:=Path.home()/'Downloads'/n).exists()]
    need(len(matches) == 1, 'Place the exact source ZIP next to START_BCE.cmd (one file only): https://github.com/AcoBenny/BCE-Studio/archive/'+BASE+'.zip')
    return matches[0]


def prepare(source_path, engine):
    verify_engine(engine)
    parent = Path.home()/'BCE-Cognitive-Reports'
    parent.mkdir(exist_ok=True)
    need(ordinary(parent), 'Linked report directory refused')
    parent = parent.resolve()
    for p in (HERE.resolve(), (Path.home()/'AppData/Local/BCEStudio').resolve(), Path(source_path).resolve()):
        need(not parent.is_relative_to(p) and not p.is_relative_to(parent), 'Report directory overlap')
    work = Path(tempfile.mkdtemp(prefix='MB1-', dir=parent))
    print('Local reports:', work, flush=True)
    isolated = work/'engine'; isolated.mkdir()
    staged_engine = isolated/'candidate-raca.exe'
    with engine.open('rb') as src, staged_engine.open('xb') as dst:
        shutil.copyfileobj(src,dst)
    verify_engine(staged_engine)
    root = work/'source'; root.mkdir()
    source = Source(source_path)
    try:
        receipt = stage(source, root, extra={SDM_PATH: SDM_PIN})
    finally:
        source.close()
    r2 = root/'BCE-022-R2'
    with (work/'generate.log').open('xb') as log:
        # Explicit source path supports an already available isolated interpreter.
        generator = "import runpy,sys; p=sys.argv[1]; sys.path.insert(0,str(__import__('pathlib').Path(p).parent)); runpy.run_path(p,run_name='__main__')"
        proc = subprocess.run([sys.executable,'-E','-s','-B','-X','utf8','-c',generator,str(r2/'prepare_r2.py')],
                              cwd=root,stdout=log,stderr=subprocess.STDOUT,timeout=60)
    need(proc.returncode == 0, 'Existing source generator HOLD; see generate.log')
    pins = json.loads((r2/'generated.json').read_bytes())
    need(pins and all(valid_name(n) and blob((r2/n).read_bytes()) == v for n,v in pins.items()), 'Generated source mismatch')
    # Reuse the historical SDM decision engine as a diagnostic only. This profile
    # is not the previous installed kit and its outer release digest is not proven.
    sys.path.insert(0, str(root/'BCE-SDM-001'))
    import dependency_policy as SDM
    decision = SDM.decide(SDM.Observation(supported_windows=True, native_x64=True,
                         outer_digest_verified=False, app_payload_ok=True, engine_ok=False))
    receipt.update(status='SOURCE_STAGED', engine_sha256=ENGINE, native_build=False,
                   sdm_prior_profile={'action':decision.action.value,'reason':decision.reason,
                   'scope':'prior installer policy, not admission of COG005'},
                   sdm_current_profile='local source/engine pin verification only; missing dependencies HOLD')
    (work/'stage-result.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    return root/'BCE-RACA', staged_engine, work


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path)
    ap.add_argument('--engine', type=Path, default=HERE/'candidate-raca.exe')
    ap.add_argument('--no-browser', action='store_true')
    a = ap.parse_args()
    need(os.name == 'nt' and sys.version_info >= (3,12) and struct.calcsize('P') == 8 and platform.machine().lower() in ('amd64','x86_64'),
         'Existing Windows x64 Python 3.12+ required; no automatic installation')
    # Use existing source and engine; neither is fetched nor installed here.
    cog, engine, work = prepare(source_choice(a.source), a.engine.absolute())
    from mb1_dashboard import serve
    return serve(cog, engine, work, a.no_browser)


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError,OSError,KeyError,TypeError,zipfile.BadZipFile,subprocess.SubprocessError) as exc:
        print('HOLD:',str(exc)[:600],'; no automatic retry, download or install.',flush=True)
        raise SystemExit(2)
