#!/usr/bin/env python3
"""One-click preflight or explicitly authorized private pre-freeze tokenizer only.
No hidden-set generation, signature fabrication, download, inference or publication.
"""
import argparse, hashlib, json, os, platform, re, shutil, stat, subprocess, sys, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCE='047bf46455a544931cff6fef14d7910154c56afbc23ab1c5e56a72e69912c04b'
REV='77d428cd108ce44220489bd8539ee296d18db498'
TREE='77fafbee7b31b49223201f9213ffdfabcda47faf'
PROTOCOL='b8b4f0a952eb0d20bcb3f91e5d803f4d6d3b46d1aa06d1d457d2fb31fb02fe14'
ADDENDUM='8de9e15c5dce6eba12206d64c2ffcf12595e20ecdcc8d89c2009eea4e13b7bd4'
SCHEMA='BCE21B1_PREFREEZE_TOKENIZER_ONLY_V1'
SCOPE='ONE_PRIVATE_PREFREEZE_TOKENIZER_CASE'
FILES=('owner-approval','evaluator-declaration','rights-receipt','host-review',
       'criteria-acceptance','tokenizer-build-receipt','dependency-manifest')
REVIEW=('external_signature_review','separate_workspace','offline_host_review',
        'local_rights_verified','tokenizer_only_authorized','criteria_independently_accepted')
MAX_FILE=1024*1024
MEMORY=512*1024*1024
class Hold(RuntimeError):pass
def require(ok,why):
    if not ok: raise Hold(why)
def digest(b):return hashlib.sha256(b).hexdigest()
def valid_digest(x):return isinstance(x,str) and re.fullmatch('[0-9a-f]{64}',x) is not None and x!='0'*64
def canonical(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True)+'\n').encode()
def unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,'duplicate JSON field');out[k]=v
    return out
def parse(data):return json.loads(data,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Hold('invalid JSON constant')))
def case_payload(case):
    require(isinstance(case,dict) and set(case)=={'mode','input_hex'} and case['mode']=='tokenizer','tokenizer-only case expected')
    h=case['input_hex'];require(isinstance(h,str) and len(h)<=2048 and len(h)%2==0 and re.fullmatch('[0-9a-f]*',h) is not None,'input hex')
    return (h+'\n').encode()
def pinned_config():
    return {'source_sha256':SOURCE,'upstream_revision':REV,'protocol_sha256':PROTOCOL,
            'contract_addendum_sha256':ADDENDUM}
def validate_authority(a,case,evidence,kit_hash):
    keys={'schema','scope','evaluator_id','case_sha256','binary_sha256','kit_sha256','evidence_sha256',*pinned_config(),*REVIEW}
    require(isinstance(a,dict) and set(a)==keys and a['schema']=='BCE21B1_PREFREEZE_AUTHORITY_V1' and a['scope']==SCOPE,'authority scope/schema')
    require(all(a[k]==v for k,v in pinned_config().items()),'pinned identities')
    require(isinstance(a['evaluator_id'],str) and 1<=len(a['evaluator_id'])<=128,'missing independent evaluator')
    require(all(a[k] is True for k in REVIEW),'external reviews/signatures required')
    require(valid_digest(a['kit_sha256']) and a['kit_sha256']==kit_hash and valid_digest(a['binary_sha256']),'kit or binary digest')
    case_payload(case);require(a['case_sha256']==digest(canonical(case)),'case not authorized')
    require(set(evidence)==set(FILES) and isinstance(a['evidence_sha256'],dict) and set(a['evidence_sha256'])==set(FILES),'evidence set')
    require(all(valid_digest(a['evidence_sha256'][k]) and digest(evidence[k])==a['evidence_sha256'][k] for k in FILES),'evidence bytes mismatch')
def kit_digest():
    paths=['operator-kit/operator_kit.py','operator-kit/CMakeLists.txt','operator-kit/build_tokenizer.py',
           'operator-kit/tokenizer_probe.cpp','operator-kit/One-Click.sh','operator-kit/One-Click.cmd',
           'operator-kit/readiness.py','operator-kit/readiness-catalog.json','operator-kit/CORRECTED-FREEZE-DRAFT.json',
           'reference-capture/tokenizer_profile.hpp','reference-capture/capture_core.hpp','reference-capture/evaluator_launch.py',
           'reference-build/build_reference.py','protocol.md','REFERENCE-CONTRACT-ADDENDUM.md',
           'canonical-evaluation/STAGE-MAPPING.md']
    return digest(canonical({path:digest((HERE.parent/path).read_bytes()) for path in paths}))
def verify_build(b,binary_digest,source_hashes,flags,description):
    require(isinstance(b,dict) and b.get('schema')=='BCE21B1_TOKENIZER_BUILD_V1'
        and b.get('status')=='NATIVE_TOKENIZER_BUILD_ONLY_HOLD_REFERENCE','native tokenizer build receipt')
    src=b.get('source',{})
    require(src.get('revision')==REV and src.get('tree')==TREE and type(src.get('tracked_blobs_verified')) is int
            and src['tracked_blobs_verified']>0,'wrong upstream receipt')
    require(b.get('binary_sha256')==binary_digest and type(b.get('binary_bytes')) is int and 0<b['binary_bytes']<=128*1024*1024
        and b.get('source_sha256')==source_hashes and b.get('flags')==flags and b.get('description')==description
        and b.get('model_execution') is False and b.get('independent_admission') is False,'build contract mismatch')
    require(all(valid_digest(b.get(k)) for k in ('cache_sha256','compile_commands_sha256')),'build provenance missing')
    for key in ('static_libraries','log_sha256','dependencies'):
        vals=b.get(key);require(isinstance(vals,dict) and vals and all(valid_digest(x) for x in vals.values()),'build digest inventory')
    tools=b.get('tools');require(isinstance(tools,dict) and set(tools)=={'git','cmake','gcc','g++','make','ldd'} and
         all(isinstance(v,dict) and valid_digest(v.get('sha256')) and isinstance(v.get('version'),str) and v['version'] for v in tools.values()),'build toolchain')
def check_result(o,case):
    keys={'schema','input_hex','with_special','without_special','with_special_length','without_special_length',
          'eligible_product_prompt','pieces','vocab_only','context_created','neural_forward'}
    require(isinstance(o,dict) and set(o)==keys and o['schema']==SCHEMA and o['input_hex']==case['input_hex'],'result identity/schema')
    require(o['vocab_only'] is True and o['context_created'] is False and o['neural_forward'] is False,'neural refusal')
    for k in ('with_special','without_special'):
        ids=o[k];require(isinstance(ids,list) and len(ids)<=2048 and all(type(i)is int and 0<=i<512 for i in ids)
            and type(o[k+'_length']) is int and o[k+'_length']==len(ids),'ID/length mismatch')
    raw=bytes.fromhex(case['input_hex'])
    eligible=bool(raw and len(raw)<=256 and not raw.startswith(b' ') and not raw.endswith(b' ') and b'  ' not in raw
                  and b'<' not in raw and b'>' not in raw and all(32<=v<=126 for v in raw))
    require(o['eligible_product_prompt'] is eligible,'product scope mismatch')
    if eligible:
        require(o['with_special']==[1]+o['without_special'] and o['with_special'].count(1)==1 and 2 not in o['with_special'],'BOS/EOS policy mismatch')
    pieces=o['pieces'];require(isinstance(pieces,list) and len(pieces)==512,'incomplete piece inventory')
    seen=set()
    for i,p in enumerate(pieces):
        require(isinstance(p,dict) and set(p)=={'id','attr','raw_hex','eog'} and type(p['id']) is int and p['id']==i
                and type(p['attr']) is int and 0<=p['attr']<=1023 and type(p['eog']) is bool,'piece schema/order')
        h=p['raw_hex'];require(isinstance(h,str) and len(h)<=2048 and len(h)%2==0 and re.fullmatch('[0-9a-f]*',h) is not None,'piece bytes')
        if p['attr']&32:
            require(len(h)==2 and h not in seen,'byte inventory duplicate/invalid');seen.add(h)
    require(len(seen)==256 and pieces[2]['eog'] is True,'byte/EOS inventory')
def private_read(root,name):
    # All private files are fixed names directly in an evaluator-owned 0700 root.
    fd=os.open(root/name,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        s=os.fstat(fd);require(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_mode&0o077==0
                and s.st_nlink==1 and 0<s.st_size<=65536,'private evidence permissions/size')
        with os.fdopen(os.dup(fd),'rb') as f:raw=f.read(65537)
        require(len(raw)==s.st_size,'private evidence changed');return raw
    finally:os.close(fd)
def available_memory():
    if platform.system()!='Linux':return None
    try:
        mem=next(l for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:'))
        avail=int(mem.split()[1])*1024
        # Apply cgroup v2 limit when present; cannot assume host-wide RAM is allocatable.
        cg=Path('/sys/fs/cgroup')
        rel=next((x.split('::',1)[1] for x in Path('/proc/self/cgroup').read_text().splitlines() if x.startswith('0::')),None)
        if rel is not None:
            current=cg/rel.lstrip('/')
            while current.is_relative_to(cg):
                limit=current/'memory.max';usage=current/'memory.current'
                if limit.is_file() and usage.is_file():
                    cap=limit.read_text().strip()
                    if cap!='max':avail=min(avail,max(0,int(cap)-int(usage.read_text())))
                if current==cg:break
                current=current.parent
        return avail
    except (OSError,ValueError,StopIteration):return None
def preflight():
    os_name=platform.system();mem=available_memory()
    disk=shutil.disk_usage(HERE).free
    return {'status':'HOLD_REFERENCE','kit_sha256':kit_digest(),'os':os_name,'machine':platform.machine(),
        'python':platform.python_version(),'available_memory_bytes':mem,'workspace_free_disk_bytes':disk,
        'private_tokenizer_resource_admission_candidate':mem is not None and mem>=2*MEMORY and disk>=4*MAX_FILE,
        'tools_available':{x:bool(shutil.which(x)) for x in ('git','cmake','g++','ldd')},
        'build_recipe_supported':os_name=='Linux','execution_platform_candidate':os_name=='Linux' and platform.machine()=='x86_64',
        'windows_native':'MODEL_FREE_NATIVE_CANDIDATE_PASS_HISTORICAL; real CLI and independent host remain HOLD',
        'real_execution':False,'independence_certified':False}
def execute(root):
    require(platform.system()=='Linux' and platform.machine()=='x86_64','native Linux x86_64 only; Windows HOLD')
    import resource, signal
    sys.path.insert(0,str(HERE.parent/'reference-capture'))
    from evaluator_launch import open_verified,fd_digest
    from build_tokenizer import source_hashes,base,DESCRIPTION
    root=root.absolute();st=root.lstat()
    require(stat.S_ISDIR(st.st_mode) and root.resolve()==root and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o700,'owned private 0700 non-symlink root required')
    my_hash=kit_digest();a=parse(private_read(root,'authority.json'));case=parse(private_read(root,'case.json'))
    evidence={k:private_read(root,k+'.json') for k in FILES}
    validate_authority(a,case,evidence,my_hash)
    require(digest((HERE.parent/'protocol.md').read_bytes())==PROTOCOL and digest((HERE.parent/'REFERENCE-CONTRACT-ADDENDUM.md').read_bytes())==ADDENDUM,'local protocol digest')
    build=parse(evidence['tokenizer-build-receipt']);verify_build(build,a['binary_sha256'],source_hashes(),base.FLAGS,DESCRIPTION)
    deps=parse(evidence['dependency-manifest']);require(isinstance(deps,dict) and set(deps)==set(build['dependencies']),'dependency manifest coverage')
    def dependencies():
        for name,path in deps.items():
            require(isinstance(path,str),'dependency path');p=Path(path).resolve(strict=True)
            require(p.is_relative_to('/usr/lib') or p.is_relative_to('/lib') or p.is_relative_to('/usr/lib64') or p.is_relative_to('/lib64'),'untrusted dependency location')
            require(p.is_file() and base.sha256(p)==build['dependencies'][name],'dependency digest')
    dependencies()
    mem=available_memory();require(mem is not None and mem>=MEMORY*2 and shutil.disk_usage(root).free>=4*MAX_FILE,'resource admission')
    descriptors=[]
    try:
        for name,expected,size in (('bce-prefreeze-tokenizer',a['binary_sha256'],build['binary_bytes']),('source.gguf',SOURCE,1185376)):
            fd,n=open_verified(root/name,expected,size);descriptors.append(fd)
            s=os.fstat(fd);require(s.st_uid==os.getuid() and s.st_mode&0o277==0 and s.st_nlink==1,'input must be private read-only single link')
        binary,model=descriptors;out=root/'attempt';out.mkdir(mode=0o700) # exclusive; no automatic retry
        header=os.pread(binary,64,0)
        require(header[:6]==b'\x7fELF\x02\x01' and header[18:20]==b'\x3e\x00','native Linux x86_64 ELF required')
        ldd=Path('/usr/bin/ldd');require(base.sha256(ldd.resolve())==build['tools']['ldd']['sha256'],'host ldd differs from build')
        def resolved_dependencies():
            probe=subprocess.run([str(ldd),f'/proc/self/fd/{binary}'],pass_fds=(binary,),capture_output=True,
                 env={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C'},timeout=30,check=True)
            require(len(probe.stdout)<=65536 and base.verify_dependencies(probe.stdout.decode())==build['dependencies'],'actual loaded dependency mismatch')
        resolved_dependencies()
        os.umask(0o077);start=time.monotonic()
        def limits():
            resource.setrlimit(resource.RLIMIT_FSIZE,(MAX_FILE,MAX_FILE));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
            resource.setrlimit(resource.RLIMIT_CPU,(300,300));resource.setrlimit(resource.RLIMIT_AS,(MEMORY,MEMORY))
        with (out/'tokenizer.json').open('xb') as stdout,(out/'host.log').open('xb') as stderr:
            proc=subprocess.Popen([f'/proc/self/fd/{binary}','--source-fd',str(model)],stdin=subprocess.PIPE,
                stdout=stdout,stderr=stderr,pass_fds=(binary,model),start_new_session=True,preexec_fn=limits,
                env={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C'})
            try:proc.communicate(case_payload(case),timeout=300);rc=proc.returncode
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGKILL);proc.communicate();rc=124
        unchanged=fd_digest(binary)==(a['binary_sha256'],build['binary_bytes']) and fd_digest(model)==(SOURCE,1185376)
        payload=(out/'tokenizer.json').read_bytes();valid=False
        try:
            dependencies();resolved_dependencies()
            require(all(private_read(root,k+'.json')==evidence[k] for k in FILES) and
                    parse(private_read(root,'authority.json'))==a and parse(private_read(root,'case.json'))==case
                    and kit_digest()==my_hash,'authority/kit changed')
            require(rc==0 and unchanged and len(payload)<=MAX_FILE,'capture failed/custody mismatch')
            check_result(parse(payload),case);valid=True
        except (Hold,OSError,ValueError,RuntimeError,TypeError,subprocess.SubprocessError):pass
        # This receipt is private: digests of low-entropy prompts/results are NOT public.
        receipt={'status':'HOLD_REFERENCE','tokenizer_candidate_valid':valid,'exit':rc,'inputs_unchanged':unchanged,
            'kit_sha256':my_hash,'source_sha256':SOURCE,'binary_sha256':a['binary_sha256'],
            'case_sha256':a['case_sha256'],'capture_sha256':digest(payload),'log_sha256':digest((out/'host.log').read_bytes()),
            'elapsed_seconds':round(time.monotonic()-start,3),'peak_child_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
            'independence_certified':False,'neural_execution_authorized':False}
        with (out/'receipt.json').open('x') as f:json.dump(receipt,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
        print(json.dumps({'status':'HOLD_REFERENCE','private_tokenizer_candidate_valid':valid}));return 0 if valid else 2
    finally:
        for fd in descriptors:os.close(fd)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute-tokenizer',type=Path,metavar='PRIVATE_ROOT')
    a=p.parse_args()
    try:
        if a.execute_tokenizer is None:print(json.dumps(preflight(),sort_keys=True));return 0
        return execute(a.execute_tokenizer)
    except (Hold,OSError,ValueError,RuntimeError,TypeError,KeyError,subprocess.SubprocessError):
        print(json.dumps({'status':'HOLD_REFERENCE','reason':'preflight or private authorization/custody refused; consult operator instructions'}));return 2
if __name__=='__main__':sys.exit(main())
