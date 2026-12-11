"""Hosted exact-kit SDM qualification, no user install, no external downloads."""
import argparse,hashlib,os,re,shutil,subprocess,tempfile
from pathlib import Path
def need(ok,msg):
    if not ok:raise AssertionError(msg)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(kit,root,pin,expected,extra=(),marker=None):
    ps=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    args=[str(ps),'-NoLogo','-NoProfile','-NonInteractive','-File',str(kit/'SDM.ps1'),'-Mode','Preflight','-Hosted','-Payload',str(root),'-ManifestSha',pin,*map(str,extra)]
    proc=subprocess.run(args,cwd=kit,capture_output=True,text=True,timeout=210)
    # Logs contain fixture paths only. Never print real workspace contents.
    print(proc.stdout,end='',flush=True);print(proc.stderr,end='',flush=True)
    need(proc.returncode==expected,'Unexpected SDM exit '+str(proc.returncode))
    if marker:need(marker in proc.stdout,'SDM receipt missing '+marker)
def main():
    p=argparse.ArgumentParser();p.add_argument('--kit',type=Path,required=True);p.add_argument('--zip',type=Path,required=True);a=p.parse_args()
    need(os.name=='nt','Windows hosted qualification only');kit=a.kit.resolve();zip_path=a.zip.resolve();root=kit/'payload';pin=sha(root/'manifest.json')
    cmd=(kit/'INSTALL.cmd').read_text('ascii')
    need('-ManifestSha '+pin in cmd and 'SDM.ps1' in cmd and '-ExecutionPolicy' not in cmd,'Launcher/manifest binding')
    run(kit,root,pin,0,marker='BCE_SDM_PREFLIGHT_PASS recovered=False hosted=True')
    with tempfile.TemporaryDirectory(prefix='sdm-fixture-') as td:
        staged=Path(td)/'payload';shutil.copytree(root,staged)
        damaged=staged/'runtime/python.exe';damaged.unlink()
        run(kit,staged,pin,1,marker='TRUSTED_LOCAL_KIT_REQUIRED')
        run(kit,staged,pin,1,('-RecoveryZip',zip_path,'-RecoverySha','0'*64),'RECOVERY_ZIP_HASH')
        run(kit,staged,pin,0,('-RecoveryZip',zip_path,'-RecoverySha',sha(zip_path)),'BCE_SDM_PREFLIGHT_PASS recovered=True hosted=True')
        need(not damaged.exists(),'Recovery overwrote source')
        shutil.copyfile(root/'runtime/python.exe',damaged)
        extra=staged/'unexpected.dll';extra.write_bytes(b'fixture')
        run(kit,staged,pin,1,marker='TRUSTED_LOCAL_KIT_REQUIRED');extra.unlink()
        target=staged/'sdm/smoke.py';link=Path(td)/'linked.py';os.link(target,link)
        run(kit,staged,pin,1,marker='TRUSTED_LOCAL_KIT_REQUIRED');link.unlink()
        run(kit,staged,'0'*64,1,marker='TRUSTED_LOCAL_KIT_REQUIRED')
    print('BCE_SDM_QA PASS 7/7 hosted preflight cases; CMD binding inspected, interactive install/browser NOT_RUN',flush=True)
if __name__=='__main__':main()
