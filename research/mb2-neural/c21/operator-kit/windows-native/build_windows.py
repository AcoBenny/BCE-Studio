"""Model-free Windows qualification candidate; no model path or execution mode."""
import argparse, hashlib, json, os, re, shutil, struct, subprocess, sys, zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
C21=HERE.parent.parent
REV='77d428cd108ce44220489bd8539ee296d18db498'
TREE='77fafbee7b31b49223201f9213ffdfabcda47faf'
CAPTURE_SHA='808f169e6fa111437cd7e653c44e84154357295154d2d64ff7f3959a4ae911f0'
TARGETS=('bce-prefreeze-tokenizer','bce-reference-21b1','bce-win-custody-probe')
def check(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args, timeout=180, expected=0, log=None):
    p=subprocess.run([str(x) for x in args],capture_output=True,timeout=timeout)
    if log: log.write_bytes(p.stdout+b'\n--- STDERR ---\n'+p.stderr)
    check(p.returncode==expected,f'{args[0]} returned {p.returncode}')
    return p.stdout
def portable_capture(s):
    # Restrict Windows binary to describe / synthetic contract probe.
    # Preserve the Linux source and receipt; never compile an unguarded path-based model entry.
    pairs=[('#include <sys/stat.h>\n#include <unistd.h>', '#ifdef __linux__\n#include <sys/stat.h>\n#include <unistd.h>\n#endif'),
      ('void inventory(int fd,','#ifdef __linux__\nvoid inventory(int fd,'),
      ('\nModel model(', '\n#endif\nModel model('),
      ('void execute(int fd)', '#ifdef __linux__\nvoid execute(int fd)'),
      ('\n}\nint main(', '\n#endif\n}\nint main('),
      ('require(argc==3&&std::string(argv[1])=="--evaluator-fd"', '\n#ifdef __linux__\nrequire(argc==3&&std::string(argv[1])=="--evaluator-fd"'),
      ('CAPTURE_ONLY_HOLD_REFERENCE")+"}");return 0;}catch', 'CAPTURE_ONLY_HOLD_REFERENCE")+"}");return 0;\n#else\nthrow std::runtime_error("Windows real capture not admitted");\n#endif\n}catch')]
    for a,b in pairs:
        check(s.count(a)==1,'capture patch anchor mismatch')
        s=s.replace(a,b)
    return inject_probe(s)
def inject_probe(s):
    anchor='int main(int argc,char**argv)'
    check(s.count(anchor)==1,'main anchor')
    s='#include "handle_source.hpp"\n'+s
    s=s.replace(anchor,'llama_model* bce_unadmitted_handle_loader(win_o2::Source& s,bool vocab){return win_o2::load_model(s,vocab);}\n'+anchor)
    i=s.index('try{',s.index(anchor))+4
    return s[:i]+'if(argc==3&&std::string(argv[1])=="--handle-probe"){win_o2::fixture_probe(argv[2]);std::cout<<"WIN32_GGUF_HANDLE_PROBE_PASS / HOLD_REFERENCE\\n";return 0;}'+s[i:]
def verify_source(p):
    def g(*a):return run(['git','-C',p,*a])
    check(g('rev-parse','HEAD').decode().strip()==REV,'revision')
    check(g('rev-parse','HEAD^{tree}').decode().strip()==TREE,'tree')
    check(not g('status','--porcelain','--untracked-files=all') and not g('ls-files','--others','-z'),'unclean source')
    count=0
    for raw in g('ls-tree','-r','-z',REV).split(b'\0'):
        if not raw:continue
        meta,n=raw.split(b'\t',1);mode,kind,oid=meta.decode().split()
        rel=Path(n.decode('utf-8'));f=p/rel
        check(not rel.is_absolute() and '..' not in rel.parts and kind=='blob','bad tree entry')
        check(mode in ('100644','100755') and not f.is_symlink() and f.is_file() and f.resolve().is_relative_to(p),'unsupported entry')
        data=f.read_bytes();check(hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==oid,'tracked blob '+str(rel))
        count+=1
    check(count==5246,'tracked blob count');return count
def pe_x64(p):
    b=p.read_bytes()
    check(len(b)>=64 and b[:2]==b'MZ','DOS signature')
    off=struct.unpack_from('<I',b,60)[0]
    check(off+26<=len(b) and b[off:off+4]==b'PE\0\0','PE signature')
    check(struct.unpack_from('<H',b,off+4)[0]==0x8664 and struct.unpack_from('<H',b,off+24)[0]==0x20b,'x64 PE32+')
def imports(p):
    pe_x64(p)
    raw=run(['dumpbin','/dependents',p]).decode(errors='replace')
    names=set(re.findall(r'^\s+([A-Za-z0-9_.-]+\.dll)\s*$',raw,re.M|re.I))
    check(names,'no imported DLL inventory')
    system=Path(os.environ['SystemRoot'])/'System32';out={}
    for n in sorted(names):
        check(not (p.parent/n).exists(),'sidecar DLL refused')
        f=system/n
        check(f.is_file() and f.resolve().parent==system.resolve(),'non-system import '+n)
        check(not re.search(r'cuda|cudart|vulkan|opencl|llama|ggml',n,re.I),'unexpected backend')
        out[n.lower()]=sha(f)
    return out
def cmake_path_arg(key,path):
    # CMake scripts parse raw backslashes as escape sequences on Windows.
    return f'-D{key}:FILEPATH={path.as_posix()}'
def main(source,out):
    check(sys.platform=='win32' and os.environ.get('VSCMD_ARG_TGT_ARCH')=='x64','MSVC x64 developer prompt required')
    source=source.resolve();out=out.resolve()
    check(not out.exists() and not out.is_relative_to(source) and not source.is_relative_to(out) and not out.is_relative_to(C21),'fresh separate output')
    for t in ('git','cmake','ninja','cl','dumpbin','powershell'):check(shutil.which(t),t+' missing')
    verify_source(source)
    receipt=json.loads((C21/'operator-kit/RECEIPT.json').read_text())
    check(receipt['python_synthetic_tests_pass']==23 and receipt['cpp_synthetic_adapter_tests_pass']==7,'history')
    for name,d in receipt['files_sha256'].items():check(sha(C21/'operator-kit'/name)==d,'historical source '+name)
    sys.path.insert(0,str(C21/'reference-build'))
    from build_reference import FLAGS,verify_cache
    out.mkdir();build=out/'build';pack=out/'package';pack.mkdir()
    original=C21/'reference-capture/reference_capture.cpp'
    check(sha(original)==CAPTURE_SHA,'corrected capture source changed')
    generated=out/'capture_windows.cpp';generated.write_text(portable_capture(original.read_text()),encoding='utf-8')
    tokenizer=out/'tokenizer_windows.cpp';tokenizer.write_text(inject_probe((C21/'operator-kit/tokenizer_probe.cpp').read_text()).replace('../reference-capture/tokenizer_profile.hpp','tokenizer_profile.hpp'),encoding='utf-8')
    args=['cmake','-S',HERE,'-B',build,'-G','Ninja','-DCMAKE_BUILD_TYPE=Release',cmake_path_arg('LLAMA_SOURCE',source),cmake_path_arg('CAPTURE_SOURCE',generated),cmake_path_arg('TOKENIZER_SOURCE',tokenizer),'-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded']+[f'-D{k}:BOOL={v}' for k,v in sorted(FLAGS.items())]
    run(args,180,log=out/'configure.txt')
    cache=build/'CMakeCache.txt';flags=verify_cache(cache.read_text())
    run(['cmake','--build',build,'--target',*TARGETS,'--parallel','2'],1050,log=out/'build.txt')
    check(verify_source(source)==5246 and verify_cache(cache.read_text())==flags,'source/cache drift')
    fixture=out/'fixture'
    # A fresh protected DACL, explicitly owned by current account; no private data.
    script="$ErrorActionPreference='Stop'; $p=$env:BCE_FIXTURE; $s=[System.Security.Principal.WindowsIdentity]::GetCurrent().User; $a=New-Object System.Security.AccessControl.DirectorySecurity; $a.SetOwner($s); $a.SetAccessRuleProtection($true,$false); $a.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule($s,'FullControl','ContainerInherit,ObjectInherit','None','Allow'))); [System.IO.Directory]::CreateDirectory($p,$a) | Out-Null"
    os.environ['BCE_FIXTURE']=str(fixture)
    run(['powershell','-NoProfile','-NonInteractive','-Command',script],30)
    details={}
    for target in TARGETS:
        b=build/'bin'/(target+'.exe')
        h=sha(b);deps=imports(b)
        if target==TARGETS[2]:
            result=run([b,fixture,build/'bin'/(TARGETS[0]+'.exe'),build/'bin'/(TARGETS[1]+'.exe')],60,log=out/'custody-probes.txt').decode().strip()
            check(result.splitlines()[-1]=='WIN32_FIXTURE_ACL_HANDLE_JOB_TIMEOUT_AND_BOTH_GGUF_STREAMS_PASS / HOLD_REFERENCE','custody sentinel')
        else:
            result=run([b,'--describe'],30).decode().strip()
            exp=('BCE21B1_PREFREEZE_TOKENIZER_ONLY_V1 / MODEL_FREE / NOT_CERTIFIED' if target==TARGETS[0] else 'BCE21B1_CAPTURE_CANDIDATE_V2 / NOT_CERTIFIED / no model executed')
            check(result==exp,'description')
            run([b],30,2,log=out/(target+'-refusal.txt'))
            run([b,'--source-fd' if target==TARGETS[0] else '--evaluator-fd','3'],30,2)
            if target==TARGETS[1]:
                check(run([b,'--contract-probe'],30).decode().strip()=='BCE21B1_MODEL_FREE_CONTRACT_PROBE_PASS / SiLU fused-product / F32 GQA BF16-hint / NOT_CERTIFIED','contract probe')
        check(sha(b)==h and imports(b)==deps,'binary/import drift')
        details[target]={'sha256':h,'bytes':b.stat().st_size,'direct_system_dll_sha256':deps,'probe':result}
        shutil.copy2(b,pack/b.name)
    libs={str(p.relative_to(build)):sha(p) for p in build.rglob('*.lib')}
    check(sum(Path(p).name.lower() in ('llama.lib','libllama.lib') for p in libs)==1,'one llama library')
    summary={'status':'WINDOWS_MODEL_FREE_CANDIDATE_PASS_HOLD_REFERENCE','revision':REV,'tree':TREE,'tracked_blobs':5246,'targets':details,'static_libraries':libs,'flags':flags,'original_capture':sha(original),'generated_capture':sha(generated),'generated_tokenizer':sha(tokenizer),'handle_source_sha256':sha(HERE/'handle_source.hpp'),'tool_sha256':{t:sha(Path(shutil.which(t))) for t in ('git','cmake','ninja','cl','dumpbin','powershell')},'cache_sha256':sha(cache),'compile_commands_sha256':sha(build/'compile_commands.json'),'historical_controls_reused':30,'real_model_access':False,'independent_admission':False,'r2':'HOLD'}
    (pack/'receipt.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
    shutil.copy2(source/'LICENSE',pack/'UPSTREAM-LICENSE')
    names=sorted(p.name for p in pack.iterdir());(pack/'SHA256SUMS').write_text(''.join(f'{sha(pack/n)}  {n}\n' for n in names));names.append('SHA256SUMS')
    with zipfile.ZipFile(out/'windows-candidates.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n in names:z.write(pack/n,n)
    with zipfile.ZipFile(out/'windows-candidates.zip') as z:check(z.testzip() is None and sorted(z.namelist())==sorted(names) and all(z.read(n)==(pack/n).read_bytes() for n in names),'archive integrity')
    print(json.dumps({'status':summary['status'],'archive_sha256':sha(out/'windows-candidates.zip')}))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
    try:main(a.source,a.out)
    except Exception as e: print('HOLD_REFERENCE:',e,file=sys.stderr);sys.exit(2)
