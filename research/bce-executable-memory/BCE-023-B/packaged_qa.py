"""Run frozen lifecycle/recovery tests against the extracted delivery, not repo engine."""
import argparse, hashlib, json, sys, tempfile
from pathlib import Path

PINS={'lifecycle':'d3da2ff7b29303b325924bf909f59a118f2883d9','checks':'78be989f5f05862ac7f128452a6731a40fb3b002','recovery':'4c36d7f9643fd7068635c1b2c2e17b9fe1dea687'}
ROOT=Path(__file__).resolve().parent.parent

def need(ok,msg):
    if not ok:raise AssertionError(msg)
def read(p,key):
    b=p.read_bytes();need(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==PINS[key],'Frozen QA input mismatch');return b.decode('utf-8')
def replace(s,a,b):
    need(s.count(a)==1,'Unexpected test source');return s.replace(a,b,1)
def prepare(app):
    life=read(ROOT/'BCE-022-R2/qualify_r2.py','lifecycle')
    life=replace(life,'from prepare_r2 import build\nGENERATED=build()','GENERATED={} # delivery identity verified separately')
    checks=read(ROOT/'BCE-022-R2.1/native_checks_r21.py','checks')
    checks=replace(checks,'sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"BCE-022-R2"))','sys.path.insert(0,'+repr(str(app/'BCE-022-R2'))+')')
    checks=replace(checks,'from prepare_r2 import build\nbuild()','')
    recovery=read(ROOT/'BCE-022-R2.1/recovery_fixture.py','recovery')
    return life,checks,recovery

def run(app,reference_only=False):
    app=Path(app).resolve();exe=app/'engine.exe';life,checks,recovery=prepare(app)
    if not reference_only:
        need(sys.platform=='win32' and sys.version_info[:3]==(3,14,11),'Exact embedded Python required')
        need(Path(sys.executable).resolve()==(app.parent/'runtime/python.exe').resolve(),'Interpreter outside payload')
        need(exe.is_file(),'Exact delivery binary missing')
        need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,'Embedded isolation flags')
        need(all(Path(x).resolve().is_relative_to(app.parent/'runtime') for x in sys.path),'Unexpected embedded search path')
    sys.path.insert(0,str(app/'BCE-022-R2'))
    ns={'__name__':'delivery_lifecycle','__file__':str(Path(__file__).resolve())};exec(compile(life,'frozen_delivery_lifecycle','exec'),ns)
    import plasticity_r2,adapter_r2,session_r2
    for name in ('plasticity_r2','imagination_r2','cognition_r2','adapter_r2','session_r2','native_adapter','studio','evolution','runtime','core','bridge','serve','supervisor','winjob'):
        m=sys.modules.get(name)
        if m is not None:need(Path(m.__file__).resolve().is_relative_to(app),'Repo module substitution: '+name)
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);a=ns['lifecycle'](root/'reference',full=not reference_only)
        if reference_only:return {'scope':'LOCAL_REFERENCE_FIXTURE_ONLY','bundle_count':a['bundle_count'],'verified_cases':len(a['transfer']),'module_origin':True}
        b=ns['lifecycle'](root/'native',exe,full=True)
        need({k:v for k,v in a.items() if k not in ('benchmark','lifecycle_ms')}=={k:v for k,v in b.items() if k not in ('benchmark','lifecycle_ms')},'Exact package parity failed')
        need(a['capacity']==b['capacity']==1024 and a['imported']==b['imported']==1024,'Capacity/transfer mismatch')
        print('BCE023_PARITY '+json.dumps({'status':'PASS','capacity':b['capacity'],'imported':b['imported'],'cases':len(b['transfer']),'engine_sha256':hashlib.sha256(exe.read_bytes()).hexdigest()}),flush=True)
        qa=root/'qa';qa.mkdir();(qa/'recovery_fixture.py').write_bytes(recovery.encode());path=qa/'native_checks.py';path.write_bytes(checks.encode())
        ns2={'__name__':'delivery_checks','__file__':str(path)};exec(compile(checks,str(path),'exec'),ns2)
        c=root/'crash';c.mkdir();controls=ns2['checks'](exe,c);need(len(controls)==11,'Incomplete recovery controls')
        return {'scope':'PASS_IN_SCOPE','capacity':1024,'imported':1024,'controls':controls,'engine_sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'python':sys.version,'module_origin':True,'live_browser':'NOT_RUN'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--app',type=Path,required=True);p.add_argument('--reference-fixture-only',action='store_true');a=p.parse_args();print('BCE023_PACKAGED '+json.dumps(run(a.app,a.reference_fixture_only),sort_keys=True),flush=True)
