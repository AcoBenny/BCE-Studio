"""One Windows-native model-free build and synthetic controls, no real model access."""
import argparse,hashlib,json,os,shutil,subprocess,sys,zipfile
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
    fixture=out/'fixture';fixture.mkdir();private_acl(fixture,True);gg=fixture/'fixture.gguf';write(gg,b'GGUF\x03'+b'\0'*27)
    need(a.sha(gg.read_bytes())=='a3718c7940c34ff91a906d0758debb656aed43d1aa8b23b99f67cb106cdbc881','empty GGUF')
    modules,_=run([bins/'bce-operational-fixture.exe','--synthetic-module-inventory',gg],30,log=out/'module-discovery.txt')
    # Exact observed module closure of synthetic child, not operational model binaries.
    rows=modules.decode('ascii').splitlines();need(rows and all(len(r.split())==2 and a.valid(r.split()[0]) for r in rows),'module rows')
    tests={}
    def setup(name,request):
        d=out/name;d.mkdir();private_acl(d,True)
        for n,b in [('fixture.gguf',gg.read_bytes()),('request.bin',request),('modules.txt',modules),('bce-operational-fixture.exe',(bins/'bce-operational-fixture.exe').read_bytes())]:write(d/n,b)
        return d
    def probe(name,request,ms,code,alter=None,reason=None):
        d=setup(name,request)
        if alter:alter(d)
        try:
            stdout,stderr=run([bins/'bce-synthetic-guardian.exe',d,'fixture',details['bce-operational-fixture.exe']['sha256'],a.sha(request),a.sha(modules),ms],int(ms)//1000+12,code,log=out/(name+'.txt'))
        finally:
            # Only public synthetic child streams; never copy private operational output.
            for stream in ('capture.jsonl','host.log'):
                path=d/stream
                if path.is_file() and path.stat().st_size<=1024*1024:
                    shutil.copyfile(path,out/(name+'-'+stream+'.txt'))
        if reason:need(reason.encode() in stderr,'expected specific refusal: '+reason)
        if code==0:
            need(stdout.strip()==b'CAPTURE_ONLY_HOLD_REFERENCE','positive sentinel')
            m=json.loads((d/'guardian-metrics.json').read_bytes());need(m['stdout_bytes']>0 and m['peak_job_bytes']<=512*1024*1024,'job accounting')
            shutil.copyfile(d/'guardian-metrics.json',out/'positive-metrics.json')
        for n in ('capture.jsonl','host.log'):
            if (d/n).exists():need((d/n).stat().st_size<=1024*1024,'output limit')
        tests[name]='PASS'
    probe('fixture-positive',b'read\n',30000,0)
    probe('fixture-timeout',b'timeout\n',1500,2,reason='deadline')
    probe('fixture-stdout',b'stdout\n',30000,2,reason='output cap')
    probe('fixture-stderr',b'stderr\n',30000,2,reason='output cap')
    probe('fixture-wrong-source',b'read\n',30000,2,lambda d:(d/'fixture.gguf').write_bytes(b'X'*32),reason='input digest')
    probe('fixture-sidecar',b'read\n',30000,2,lambda d:(d/'unexpected.dll').write_bytes(b'X'),reason='sidecar refused')
    # Real watchdog process tree and timeout, only Python sleep fixture, no model.
    wd=out/'watchdog-fixture';wd.mkdir();private_acl(wd,True);py=Path(sys.executable).resolve()
    run([bins/'bce-operational-watchdog.exe',wd,py,a.sha(py.read_bytes()),2000,'fixture','timeout','--','-c','import time;time.sleep(30)'],15,2,log=out/'watchdog-timeout.txt')
    run([bins/'bce-operational-watchdog.exe',wd,py,a.sha(py.read_bytes()),10000,'fixture','positive','--','-c','print("synthetic")'],20,0,log=out/'watchdog-positive.txt')
    need((wd/'positive.stdout').read_text().strip()=='synthetic','watchdog stdout');tests['watchdog-timeout']='PASS';tests['watchdog-positive']='PASS'
    for b in details:need(old.sha(bins/b)==details[b]['sha256'],'binary drift');shutil.copy2(bins/b,pack/b)
    receipt=dict(status='WINDOWS_OPERATIONAL_NATIVE_MODEL_FREE_PASS_HOLD_REFERENCE',source_revision=a.REV,source_tree=old.TREE,tracked_blobs=5246,operational_toolset_sha256=a.toolset_digest(),binaries={k:v['sha256'] for k,v in details.items()},details=details,tests=tests,generated_sha256={k:a.sha(v.encode()) for k,v in contents.items()},flags=flags,static_libraries={str(p.relative_to(build)):old.sha(p) for p in build.rglob('*.lib')},cache_sha256=old.sha(build/'CMakeCache.txt'),compile_commands_sha256=old.sha(build/'compile_commands.json'),independent_admission=False,real_model_access=0,windows_paired_campaign_executed=False,r2='HOLD')
    (pack/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');shutil.copy2(source/'LICENSE',pack/'UPSTREAM-LICENSE');(pack/'modules-synthetic.txt').write_bytes(modules)
    names=sorted(p.name for p in pack.iterdir());(pack/'SHA256SUMS').write_text(''.join(f'{old.sha(pack/n)}  {n}\n' for n in names));names.append('SHA256SUMS')
    with zipfile.ZipFile(out/'operational-candidates.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n in names:z.write(pack/n,n)
    print(json.dumps({'status':receipt['status'],'archive_sha256':old.sha(out/'operational-candidates.zip'),'tests':tests}))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True,type=Path);p.add_argument('--out',required=True,type=Path);args=p.parse_args()
    try:qualify(args.source,args.out)
    except Exception as e:print('HOLD_REFERENCE:',e,file=sys.stderr);sys.exit(2)
