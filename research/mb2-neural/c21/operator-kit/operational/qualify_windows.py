"""One Windows-native model-free build and synthetic controls, no real model access."""
import argparse,hashlib,json,os,re,shutil,subprocess,sys,zipfile
from pathlib import Path
import authority as a
import prepare_windows as gen
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'windows-native'));sys.path.insert(0,str(a.ROOT/'reference-build'))
import build_windows as old
import build_reference as base
TARGETS=('bce-operational-tokenizer','bce-operational-capture','bce-operational-guardian','bce-synthetic-guardian','bce-operational-fixture','bce-operational-watchdog')
def need(x,msg):
    if not x:raise RuntimeError(msg)
def module_rows(raw):
    need(0<len(raw)<=32768,'module manifest bytes')
    rows={}
    for line in raw.decode('ascii').splitlines():
        bits=line.split();need(len(bits)==2 and a.valid(bits[0]) and re.fullmatch(r'[a-z0-9_.-]+\.dll',bits[1]) and len(bits[1])>4,'module row')
        need(bits[1] not in rows,'duplicate module')
        rows[bits[1]]=bits[0]
    need(0<len(rows)<=128,'module inventory size')
    return rows

class QualificationLedger:
    """Independent model-free cases attempted once; dependency failures are explicit."""
    def __init__(self,path):
        self.path=path;self.results={}
    def attempt(self,name,fn,deps=()):
        need(name not in self.results,'qualification case already attempted')
        if any(self.results.get(d,{}).get('status')!='PASS' for d in deps):
            self.results[name]={'status':'NOT_RUN_DEPENDENCY','requires':list(deps)};value=None
        else:
            try:value=fn();self.results[name]={'status':'PASS'}
            except Exception as e:
                value=None;self.results[name]={'status':'FAIL','reason':str(e)[:1000]}
        self.path.write_text(json.dumps(self.results,sort_keys=True,indent=2)+'\n')
        return value
    def require_all(self):
        need(self.results and all(v['status']=='PASS' for v in self.results.values()),'native controls incomplete; see qualification-progress.json')
        return {k:v['status'] for k,v in self.results.items()}

def positive_evidence(d,stdout,stderr,ms):
    need(stdout.strip()==b'CAPTURE_ONLY_HOLD_REFERENCE' and b'SYNTHETIC_SHARE_LOCK_OK' in stderr,'positive guardian/share sentinel')
    child=(d/'capture.jsonl').read_bytes();host=(d/'host.log').read_bytes()
    need(child.strip()==b'FIXTURE_ONLY_HOLD_REFERENCE','positive child sentinel')
    for marker in (b'SYNTHETIC_CONTEXT job=1 restricted=1',b'SYNTHETIC_STAGE job-limits',b'SYNTHETIC_STAGE source-handle',b'SYNTHETIC_MEMORY_DENIED ',b'SYNTHETIC_STAGE modules-exit',b'SYNTHETIC_STAGE completed'):
        need(marker in host,'missing positive stage '+marker.decode('ascii'))
    m=json.loads((d/'guardian-metrics.json').read_bytes())
    need(m['stdout_bytes']==len(child) and m['stderr_bytes']==len(host) and 0<m['elapsed_ms']<=ms and
         0<m['peak_process_bytes']<=512*1024*1024 and 0<m['peak_job_bytes']<=512*1024*1024,'job accounting')
def run(args,timeout,expected=0,log=None):
    p=subprocess.run([str(x) for x in args],capture_output=True,timeout=timeout)
    if log:log.write_bytes(p.stdout+b'\n--- STDERR ---\n'+p.stderr)
    need(p.returncode==expected,f'{Path(str(args[0])).name} exit {p.returncode}, expected {expected}: '+p.stderr.decode(errors='replace')[-1000:])
    return p.stdout,p.stderr
def private_acl(p,dir):
    cmd=r"""$ErrorActionPreference='Stop'; $p=$env:BCE_ACL_PATH; $sid=[System.Security.Principal.WindowsIdentity]::GetCurrent().User; if($env:BCE_ACL_DIR -eq '1'){$acl=New-Object System.Security.AccessControl.DirectorySecurity}else{$acl=New-Object System.Security.AccessControl.FileSecurity}; $acl.SetOwner($sid); $acl.SetAccessRuleProtection($true,$false); $acl.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule($sid,'FullControl','Allow'))); Set-Acl -LiteralPath $p -AclObject $acl"""
    os.environ['BCE_ACL_PATH']=str(p);os.environ['BCE_ACL_DIR']='1' if dir else '0';run(['powershell','-NoProfile','-NonInteractive','-Command',cmd],30)
def write(p,b):p.write_bytes(b);private_acl(p,False)
def qualify(source,out):
    need(sys.platform=='win32' and os.environ.get('VSCMD_ARG_TGT_ARCH')=='x64','MSVC x64 only')
    source=source.resolve();out=out.resolve();need(not out.exists() and not out.is_relative_to(source) and not source.is_relative_to(out) and not out.is_relative_to(a.ROOT),'fresh external output')
    frozen_toolset=a.toolset_digest();frozen_native=a.native_source_digest()
    need(old.verify_source(source)==5246,'pinned source');out.mkdir();generated=out/'generated';generated.mkdir()
    contents=gen.generate()
    for n,s in contents.items():(generated/n).write_bytes(s.encode())
    build=out/'build';pack=out/'package';pack.mkdir()
    configure=['cmake','-S',HERE,'-B',build,'-G','Ninja','-DCMAKE_BUILD_TYPE=Release','-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded',old.cmake_path_arg('LLAMA_SOURCE',source),old.cmake_path_arg('GENERATED',generated)]+[f'-D{k}:BOOL={v}' for k,v in sorted(base.FLAGS.items())]
    run(configure,180,log=out/'configure.txt');flags=base.verify_cache((build/'CMakeCache.txt').read_text())
    run(['cmake','--build',build,'--target',*TARGETS,'--parallel','2'],1050,log=out/'build.txt')
    need(old.verify_source(source)==5246 and base.verify_cache((build/'CMakeCache.txt').read_text())==flags,'source/cache drift')
    bins=build/'bin';details={}
    for t in TARGETS:
        b=bins/(t+'.exe');old.pe_x64(b);deps=old.imports(b);details[b.name]={'sha256':old.sha(b),'size':b.stat().st_size,'direct_system_dll_sha256':deps}
    for t in TARGETS[:2]:
        run([bins/(t+'.exe'),'--describe'],30,log=out/(t+'-describe.txt'))
        run([bins/(t+'.exe')],30,2,log=out/(t+'-refusal.txt'))
    run([bins/'bce-operational-capture.exe','--contract-probe'],30,log=out/'capture-contract.txt')
    # Stage the exact executable at the positive case path before baseline discovery.
    # This removes the prior path/copy difference; the unrestricted token remains
    # a distinct context, so module mismatches never update the expected manifest.
    fixture_bytes=b'GGUF\x03'+b'\0'*27
    need(a.sha(fixture_bytes)=='a3718c7940c34ff91a906d0758debb656aed43d1aa8b23b99f67cb106cdbc881','empty GGUF')
    exe_bytes=(bins/'bce-operational-fixture.exe').read_bytes()
    ledger=QualificationLedger(out/'qualification-progress.json')
    def setup(name,request,modules=None):
        d=out/name;d.mkdir();private_acl(d,True)
        for n,b in [('fixture.gguf',fixture_bytes),('request.bin',request),('bce-operational-fixture.exe',exe_bytes)]:
            write(d/n,b)
        if modules is not None:write(d/'modules.txt',modules)
        return d
    def baseline():
        d=setup('fixture-positive',b'read\n')
        rows,diagnostics=run([d/'bce-operational-fixture.exe','--synthetic-module-inventory',d/'fixture.gguf'],30,log=out/'module-discovery.txt')
        module_rows(rows)
        need(b'SYNTHETIC_STAGE baseline-modules' in diagnostics,'baseline stage')
        write(d/'modules.txt',rows)
        return rows
    modules=ledger.attempt('module-baseline',baseline)
    def probe(name,request,ms,code,alter=None,reason=None,manifest=None,marker=None,positive=False):
        pinned=modules if manifest is None else manifest
        d=out/'fixture-positive' if positive else setup(name,request,pinned)
        if alter:alter(d)
        try:
            stdout,stderr=run([bins/'bce-synthetic-guardian.exe',d,'fixture',details['bce-operational-fixture.exe']['sha256'],a.sha(request),a.sha(pinned),ms],int(ms)//1000+12,code,log=out/(name+'.txt'))
        finally:
            # Only public synthetic child streams; never copy private operational output.
            for stream in ('capture.jsonl','host.log'):
                path=d/stream
                if path.is_file() and path.stat().st_size<=1024*1024:
                    shutil.copyfile(path,out/(name+'-'+stream+'.txt'))
        if reason:need(reason.encode() in stderr,'expected specific refusal: '+reason)
        if marker:need(marker in (d/'host.log').read_bytes(),'child stage not reached')
        if positive:
            positive_evidence(d,stdout,stderr,ms)
            shutil.copyfile(d/'guardian-metrics.json',out/'positive-metrics.json')
        for n in ('capture.jsonl','host.log'):
            if (d/n).exists():need((d/n).stat().st_size<=1024*1024,'output limit')
        return True
    def bad_acl(d):
        # Intentional negative on a fresh public synthetic file only.
        os.environ['BCE_ACL_PATH']=str(d/'request.bin')
        run(['powershell','-NoProfile','-NonInteractive','-Command',"$ErrorActionPreference='Stop'; $p=$env:BCE_ACL_PATH; $acl=Get-Acl -LiteralPath $p; $acl.SetAccessRuleProtection($false,$false); Set-Acl -LiteralPath $p -AclObject $acl; if ((Get-Acl -LiteralPath $p).AreAccessRulesProtected) { throw 'negative not staged' }"],30)
    def bad_pin():
        rows=module_rows(modules)
        name=next(iter(rows));rows[name]='1'*64 if rows[name]!='1'*64 else '2'*64
        return ''.join(f'{v} {k}\n' for k,v in rows.items()).encode('ascii')
    guardian_cases=[
      ('fixture-positive',lambda:probe('fixture-positive',b'read\n',30000,0,positive=True)),
      ('fixture-wrong-source',lambda:probe('fixture-wrong-source',b'read\n',30000,2,lambda d:(d/'fixture.gguf').write_bytes(b'X'*32),reason='input digest')),
      ('fixture-sidecar',lambda:probe('fixture-sidecar',b'read\n',30000,2,lambda d:(d/'unexpected.dll').write_bytes(b'X'),reason='sidecar refused')),
      ('fixture-acl',lambda:probe('fixture-acl',b'read\n',30000,2,bad_acl,reason='private protected owner ACL')),
      ('fixture-dll-pin',lambda:probe('fixture-dll-pin',b'read\n',30000,2,reason='system DLL pin',manifest=bad_pin())),
      ('fixture-manifest-tamper',lambda:probe('fixture-manifest-tamper',b'read\n',30000,2,lambda d:(d/'modules.txt').write_bytes(b'X'),reason='input digest')),
      ('fixture-timeout',lambda:probe('fixture-timeout',b'timeout\n',10000,2,reason='deadline',marker=b'SYNTHETIC_STAGE timeout-entered')),
      ('fixture-stdout',lambda:probe('fixture-stdout',b'stdout\n',30000,2,reason='output cap',marker=b'SYNTHETIC_STAGE stdout-flood-entered')),
      ('fixture-stderr',lambda:probe('fixture-stderr',b'stderr\n',30000,2,reason='output cap',marker=b'SYNTHETIC_STAGE stderr-flood-entered'))]
    for name,fn in guardian_cases:
        deps=('module-baseline','fixture-positive') if name in ('fixture-timeout','fixture-stdout','fixture-stderr') else ('module-baseline',)
        ledger.attempt(name,fn,deps)
    # Independent watchdog checks run once even if baseline or guardian fails.
    def watchdog_probe(timeout_case):
        wd=out/('watchdog-timeout-case' if timeout_case else 'watchdog-positive-case');wd.mkdir();private_acl(wd,True)
        name='timeout' if timeout_case else 'positive';py=Path(sys.executable).resolve()
        script='import time;print("synthetic-timeout-entered",flush=True);time.sleep(30)' if timeout_case else 'print("synthetic",flush=True)'
        try:
            stdout,stderr=run([bins/'bce-operational-watchdog.exe',wd,py,a.sha(py.read_bytes()),10000,'fixture',name,'--','-c',script],25,2 if timeout_case else 0,log=out/('watchdog-'+name+'.txt'))
        finally:
            for stream in ('.stdout','.stderr'):
                path=wd/(name+stream)
                if path.is_file() and path.stat().st_size<=1024*1024:shutil.copyfile(path,out/('watchdog-'+name+stream+'.txt'))
        if timeout_case:
            need(b'watchdog hard deadline; job terminated' in stderr and (wd/'timeout.stdout').read_text().strip()=='synthetic-timeout-entered','watchdog actual timeout/termination')
        else:
            need(stdout.strip()==b'WATCHDOG_COMPLETE_HOLD_REFERENCE' and (wd/'positive.stdout').read_text().strip()=='synthetic','watchdog stdout')
        return True
    ledger.attempt('watchdog-positive',lambda:watchdog_probe(False))
    ledger.attempt('watchdog-timeout',lambda:watchdog_probe(True),('watchdog-positive',))
    tests=ledger.require_all()
    need(a.toolset_digest()==frozen_toolset and a.native_source_digest()==frozen_native,'operational source drift')
    for b in details:need(old.sha(bins/b)==details[b]['sha256'],'binary drift');shutil.copy2(bins/b,pack/b)
    receipt=dict(status='WINDOWS_OPERATIONAL_NATIVE_MODEL_FREE_PASS_HOLD_REFERENCE',source_revision=a.REV,source_tree=old.TREE,tracked_blobs=5246,operational_toolset_sha256=frozen_toolset,native_source_sha256=frozen_native,binaries={k:v['sha256'] for k,v in details.items()},details=details,tests=tests,generated_sha256={k:a.sha(v.encode()) for k,v in contents.items()},flags=flags,static_libraries={str(p.relative_to(build)):old.sha(p) for p in build.rglob('*.lib')},cache_sha256=old.sha(build/'CMakeCache.txt'),compile_commands_sha256=old.sha(build/'compile_commands.json'),independent_admission=False,real_model_access=0,windows_paired_campaign_executed=False,r2='HOLD')
    (pack/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');shutil.copy2(source/'LICENSE',pack/'UPSTREAM-LICENSE');(pack/'modules-synthetic.txt').write_bytes(modules)
    names=sorted(p.name for p in pack.iterdir());(pack/'SHA256SUMS').write_text(''.join(f'{old.sha(pack/n)}  {n}\n' for n in names));names.append('SHA256SUMS')
    with zipfile.ZipFile(out/'operational-candidates.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n in names:z.write(pack/n,n)
    print(json.dumps({'status':receipt['status'],'archive_sha256':old.sha(out/'operational-candidates.zip'),'tests':tests}))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True,type=Path);p.add_argument('--out',required=True,type=Path);args=p.parse_args()
    try:qualify(args.source,args.out)
    except Exception as e:print('HOLD_REFERENCE:',e,file=sys.stderr);sys.exit(2)
