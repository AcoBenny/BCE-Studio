"""Hosted build and evidence driver for the isolated Rust pilot."""
import hashlib,json,os,platform,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
os.environ.setdefault('CARGO_NET_RETRY','1')
os.environ.setdefault('CARGO_HTTP_TIMEOUT','30')
os.environ.setdefault('CARGO_TERM_COLOR','never')
def run(*args,timeout=240):
    print('BCE_COMMAND',list(args),flush=True);subprocess.run(args,check=True,timeout=timeout)
print('BCE_HOST',json.dumps({'os':platform.platform(),'machine':platform.machine(),'processor':platform.processor(),'python':sys.version,'cpu_count':os.cpu_count()}),flush=True)
run('rustc','-Vv');run('cargo','--version')
if not Path('Cargo.lock').exists():run('cargo','generate-lockfile',timeout=120)
lock=Path('Cargo.lock').read_bytes();print('BCE_LOCK_SHA256',hashlib.sha256(lock).hexdigest(),flush=True)
print('BCE_LOCK_BEGIN\n'+lock.decode()+'BCE_LOCK_END',flush=True)
meta=json.loads(subprocess.check_output(['cargo','metadata','--locked','--format-version','1'],timeout=120))
inv=[{'name':p['name'],'version':p['version'],'license':p.get('license'),'source':p.get('source')} for p in meta['packages'] if p.get('source')]
print('BCE_DEPENDENCIES',json.dumps(inv,sort_keys=True),flush=True)
for p in inv:
    assert p['source']=='registry+https://github.com/rust-lang/crates.io-index',p
    assert p['license'],p
    assert all(x not in p['license'].upper() for x in ('AGPL','GPL-','SSPL','PROPRIETARY')),p
assert any(p['name']=='serde_json' and p['version']=='1.0.157' for p in inv)
assert any(p['name']=='keccak' and p['version']=='0.1.6' for p in inv)
# Metadata license screen is not a full supply-chain audit; experimental use only.
run('cargo','test','--locked','--release');run('cargo','build','--locked','--release')
assert Path('Cargo.lock').read_bytes()==lock,'lock changed'
exe=ROOT/'target'/'release'/('bce-native-foundation.exe' if os.name=='nt' else 'bce-native-foundation')
print('BCE_BINARY_SHA256',hashlib.sha256(exe.read_bytes()).hexdigest(),flush=True)
run(sys.executable,'-B','differential.py',str(exe),timeout=120)
