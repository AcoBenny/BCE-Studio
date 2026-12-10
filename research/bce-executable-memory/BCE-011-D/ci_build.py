"""Bounded hosted test driver, preserve exact resolved dependency receipts."""
import hashlib,json,os,platform,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
os.environ.setdefault('CARGO_NET_RETRY','1');os.environ.setdefault('CARGO_HTTP_TIMEOUT','30');os.environ.setdefault('CARGO_TERM_COLOR','never')
def run(*args,timeout=240):
 print('BCE_COMMAND',list(args),flush=True);subprocess.run(args,check=True,timeout=timeout)
print('BCE_HOST',json.dumps({'os':platform.platform(),'machine':platform.machine(),'python':sys.version,'cpu_count':os.cpu_count()}),flush=True)
run('rustc','-Vv');run('cargo','--version')
# Validate the immutable base against the prior packet's exact lock and SHA manifest.
base=ROOT.parent/'BCE-011-A'; assert hashlib.sha256((base/'Cargo.lock').read_bytes()).hexdigest()=='2751e89a415735e69a2f1bb6ff1b43e2720d360cfdba5801d691d2e37b3f08a3'
for folder in (base,ROOT.parent/'BCE-009',ROOT.parent/'BCE-011-B',ROOT.parent/'BCE-011-C',ROOT):
 for line in (folder/'SHA256SUMS.txt').read_text().splitlines():
  h,p=line.split(None,1);p=p.strip().lstrip('*');assert hashlib.sha256((folder/p).read_bytes()).hexdigest()==h,(folder,p)
if not Path('Cargo.lock').exists():run('cargo','generate-lockfile',timeout=120)
lock=Path('Cargo.lock').read_bytes();assert hashlib.sha256(lock).hexdigest()=='bdbf853a8a18c38539c6b28eb692de90eebbec36ca42f03d8f047ccc08a867d6','resolved lock drift';print('BCE_LOCK_SHA256',hashlib.sha256(lock).hexdigest(),flush=True);print('BCE_LOCK_BEGIN\n'+lock.decode()+'BCE_LOCK_END',flush=True)
meta=json.loads(subprocess.check_output(['cargo','metadata','--locked','--format-version','1'],timeout=120))
inv=[{k:p.get(k) for k in ('name','version','license','source')} for p in meta['packages'] if p.get('source')]
print('BCE_DEPENDENCIES',json.dumps(inv,sort_keys=True),flush=True)
for p in inv:
 assert p['source']=='registry+https://github.com/rust-lang/crates.io-index',p
 assert p['license'] and not any(x in p['license'].upper() for x in ('AGPL','GPL-','SSPL','PROPRIETARY')),p
for name,v in [('rusqlite','0.41.0'),('libsqlite3-sys','0.39.1'),('serde_json','1.0.157'),('keccak','0.1.6')]:
 assert [(p['name'],p['version']) for p in inv if p['name']==name]==[(name,v)],(name,v)
# Metadata/version screen only; full transitive advisory audit still pending.
run('cargo','test','--locked','--release',timeout=360);run('cargo','build','--locked','--release',timeout=120)
assert Path('Cargo.lock').read_bytes()==lock,'lock changed'
exe=ROOT/'target'/'release'/('bce-native-runtime.exe' if os.name=='nt' else 'bce-native-runtime')
print('BCE_BINARY_SHA256',hashlib.sha256(exe.read_bytes()).hexdigest(),flush=True)
probe=exe.with_name('limit_probe.exe' if os.name=='nt' else 'limit_probe')
run(sys.executable,'-B','test_runtime.py',str(exe),str(probe),timeout=240)
run(sys.executable,'-B','test_reader.py',str(exe),timeout=60)
