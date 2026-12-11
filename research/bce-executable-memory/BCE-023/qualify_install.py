"""Windows hosted qualification of the exact assembled kit; isolated test profile."""
import argparse,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
import package as P

def run(exe,args):
    p=subprocess.run([str(exe),'-B','-I','-S',*map(str,args)],capture_output=True,text=True,timeout=180)
    print(p.stdout,end='',flush=True);print(p.stderr,end='',file=sys.stderr,flush=True)
    P.need(p.returncode==0,'Packaged runtime failed')
    return p.stdout

def main():
    p=argparse.ArgumentParser();p.add_argument('--payload',type=Path,required=True);a=p.parse_args();P.need(os.name=='nt','Windows native qualification required')
    payload=a.payload.resolve();m=P.manifest(payload);here=Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)/'isolated profile';dest=P.install(payload,root);P.need(P.manifest(dest)==m,'Installed manifest mismatch')
        exe=dest/'runtime/python.exe';app=dest/'app';engine=app/'engine.exe';native_hash=P.digest(engine)
        run(exe,[dest/'package.py','verify']);smoke=json.loads(run(exe,[here/'smoke.py','--app',app,'--native']).splitlines()[-1]);P.need(smoke['engine']=='Rust native','Native smoke not observed')
        # Real persistent workspace, independent from smoke fixture. Verify exact bytes over uninstall/reinstall.
        script="import sys;from pathlib import Path;app=Path(sys.argv[1]);sys.path.insert(0,str(app/'BCE-022-R2'));from plasticity_r2 import Store;data={'source':'owned installer QA','facts':[['edge','a','b']]};s=Store(Path(sys.argv[2]),app/'engine.exe');s.commit(data,s.preview(data)['digest']);q=s.query(['edge','a','?v']);assert q['verified'] and q['matches']==[['edge','a','b']];s.close()"
        run(exe,['-c',script,app,root/'workspace']);before=P.inventory(root/'workspace');P.need(before,'Workspace missing')
        P.need(P.uninstall(payload,root) and not dest.exists(),'Uninstall failed');P.need(P.inventory(root/'workspace')==before,'Uninstall changed workspace')
        dest=P.install(payload,root);P.need(P.inventory(root/'workspace')==before and P.manifest(dest)==m,'Reinstall changed workspace');P.need(P.digest(dest/'app/engine.exe')==native_hash,'Executable changed')
        # Exact binary is also the target of the frozen R2.1 checks in QUALIFICATION.md.
        print(json.dumps({'status':'PASS_IN_SCOPE','native_sha256':native_hash,'manifest_sha256':P.digest(dest/P.MANIFEST),'smoke':smoke,'workspace_files':len(before),'uninstall_reinstall_isolation':True,'interactive_launch':'NOT_RUN'},sort_keys=True),flush=True)
if __name__=='__main__':main()
