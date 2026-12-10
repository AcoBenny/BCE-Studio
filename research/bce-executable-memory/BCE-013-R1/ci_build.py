"""Compile frozen D on authorized hosted platform; test new adapter with native binary."""
import hashlib,json,os,platform,subprocess,sys
from pathlib import Path
RECOVERY=Path(__file__).resolve().parent;ROOT=RECOVERY.parent/'BCE-013';D=ROOT.parent/'BCE-011-D';os.environ.setdefault('CARGO_NET_RETRY','1');os.environ.setdefault('CARGO_HTTP_TIMEOUT','30');os.environ.setdefault('CARGO_TERM_COLOR','never')
def run(args,cwd=None,timeout=240):
 print('BCE_COMMAND',list(map(str,args)),flush=True);subprocess.run(args,cwd=cwd,check=True,timeout=timeout)
print('BCE_HOST',json.dumps({'os':platform.platform(),'machine':platform.machine(),'python':sys.version,'cpu_count':os.cpu_count()}),flush=True)
run(['rustc','-Vv']);run(['cargo','--version'])
count=0
for folder in [ROOT.parent/k for k in ('BCE-009','BCE-011-A','BCE-011-B','BCE-011-C','BCE-011-D','BCE-012','BCE-013')]:
 for line in (folder/'SHA256SUMS.txt').read_text().splitlines():
  h,p=line.split(None,1);p=p.strip().lstrip('*');assert hashlib.sha256((folder/p).read_bytes()).hexdigest()==h,(folder,p);count+=1
print('BCE_SOURCE_HASHES',count,flush=True)
lock=(D/'Cargo.lock').read_bytes();assert hashlib.sha256(lock).hexdigest()=='bdbf853a8a18c38539c6b28eb692de90eebbec36ca42f03d8f047ccc08a867d6'
run(['cargo','build','--locked','--release'],D,timeout=300);assert (D/'Cargo.lock').read_bytes()==lock
exe=D/'target'/'release'/('bce-native-runtime.exe' if os.name=='nt' else 'bce-native-runtime');print('BCE_BINARY_SHA256',hashlib.sha256(exe.read_bytes()).hexdigest(),flush=True)
run([sys.executable,'-B',str(RECOVERY/'native_tests.py'),'bridge',str(exe)],ROOT,timeout=90)
run([sys.executable,'-B',str(RECOVERY/'native_tests.py'),'compiler',str(exe)],ROOT,timeout=120)
