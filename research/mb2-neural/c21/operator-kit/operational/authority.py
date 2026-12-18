"""Portable exact-byte authority gate. External owner/evaluator keys are mandatory.
No keys, signatures, commitments or permissions are generated here.
"""
import hashlib, json, os, re, stat, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SOURCE='047bf46455a544931cff6fef14d7910154c56afbc23ab1c5e56a72e69912c04b'
BRAIN='2d11b4f9070fd2ab0093015424e5c745b3988a066e5143ae214509c1d1ac0875'
PROTOCOL='b8b4f0a952eb0d20bcb3f91e5d803f4d6d3b46d1aa06d1d457d2fb31fb02fe14'
ADDENDUM='8de9e15c5dce6eba12206d64c2ffcf12595e20ecdcc8d89c2009eea4e13b7bd4'
PUBLIC='93c1ba724558c75e2423275115fc651ff540754ede26a6fc8a0d2f9dd9d49198'
REV='77d428cd108ce44220489bd8539ee296d18db498'
class Hold(RuntimeError):pass
def need(ok,why):
    if not ok:raise Hold(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def valid(d):return isinstance(d,str) and re.fullmatch('[0-9a-f]{64}',d) and d!='0'*64
def canonical(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()
def unique(rows):
    out={}
    for k,v in rows:
        need(k not in out,'duplicate JSON');out[k]=v
    return out
def parse(b):
    def bad(_):raise Hold('invalid numeric constant')
    return json.loads(b,object_pairs_hook=unique,parse_constant=bad)
def read(path,limit=1024*1024,private=False):
    path=Path(path);s=path.lstat()
    need(stat.S_ISREG(s.st_mode) and not path.is_symlink() and not getattr(s,'st_file_attributes',0)&0x400 and s.st_nlink==1 and 0<s.st_size<=limit,'unsafe/bounded file')
    if private and sys.platform=='linux':need(s.st_uid==os.getuid() and s.st_mode&0o077==0,'private file permissions')
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_BINARY',0)|getattr(os,'O_NOFOLLOW',0))
    with os.fdopen(fd,'rb') as f:
        t=os.fstat(f.fileno());need((s.st_dev,s.st_ino,s.st_size)==(t.st_dev,t.st_ino,t.st_size),'file changed')
        b=f.read(limit+1);after=os.fstat(f.fileno());need(len(b)==s.st_size and (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)==(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns),'file size/identity changed')
    return b
def private_root(root):
    root=Path(root).absolute();need(root.resolve()==root and root.is_dir() and not root.is_symlink(),'private root')
    if sys.platform=='linux':
        s=root.stat();need(s.st_uid==os.getuid() and stat.S_IMODE(s.st_mode)==0o700,'private root ownership')
    return root
def verify_signatures(root,raw,openssl,openssl_sha,owner_key_sha,evaluator_key_sha,timeout):
    # Trust anchors MUST be supplied out of band by the separately controlled host, not the packet.
    need(all(valid(x) for x in (openssl_sha,owner_key_sha,evaluator_key_sha)) and owner_key_sha!=evaluator_key_sha,'independent trust anchors')
    exe=Path(openssl);need(exe.is_absolute() and exe.resolve()==exe and sha(read(exe,128*1024*1024))==openssl_sha,'signature tool identity')
    public_keys=[]
    for role,expected in (('owner',owner_key_sha),('evaluator',evaluator_key_sha)):
        key=root/(role+'.pem');sig=root/(role+'.sig')
        kb=read(key,65536,True);sb=read(sig,65536,True);need(sha(kb)==expected,'trust key mismatch')
        decoded=subprocess.run([str(exe),'pkey','-pubin','-outform','DER'],input=kb,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=timeout(),check=False)
        need(decoded.returncode==0 and 0<len(decoded.stdout)<=65536,'public key parse');public_keys.append(decoded.stdout)
        # OpenSSL verifies the exact signed bytes via stdin, not a path re-read.
        with tempfile.TemporaryDirectory(dir=root,prefix='verify-') as td:
            # Verify staged copies of the already-read key/signature bytes, not mutable input names.
            tk=Path(td)/'public.pem';ts=Path(td)/'signature.bin'
            tk.write_bytes(kb);ts.write_bytes(sb)
            if sys.platform=='linux':os.chmod(tk,0o600);os.chmod(ts,0o600)
            result=subprocess.run([str(exe),'dgst','-sha256','-verify',str(tk),'-signature',str(ts)],input=raw,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=timeout(),check=False)
            need(tk.read_bytes()==kb and ts.read_bytes()==sb,'signature staging changed')
        need(result.returncode==0 and read(key,65536,True)==kb and read(sig,65536,True)==sb,'detached signature verification failed')
    need(public_keys[0]!=public_keys[1],'same cryptographic key for both roles')
def toolset_digest():
    here=Path(__file__).resolve().parent
    names=('authority.py','campaign.py','compare_group.py','windows_entry.py','prepare_windows.py','operational_source.hpp','guardian.cpp','fixture.cpp','CMakeLists.txt','build_plan.py','custody.hpp','watchdog.cpp','windows_private.py','windows_worker.py','windows_campaign.py','qualify_windows.py')
    return sha(canonical({n:sha((here/n).read_bytes()) for n in names}|{'historical_handle_source':sha((here.parent/'windows-native/handle_source.hpp').read_bytes())}))
def native_source_digest():
    here=Path(__file__).resolve().parent
    names=('prepare_windows.py','operational_source.hpp','guardian.cpp','fixture.cpp','custody.hpp','watchdog.cpp','CMakeLists.txt')
    return sha(canonical({n:sha((here/n).read_bytes()) for n in names}|{'historical_handle_source':sha((here.parent/'windows-native/handle_source.hpp').read_bytes())}))
def packet(root,expected_sha,scope,openssl,openssl_sha,owner_key_sha,evaluator_key_sha,timeout):
    root=private_root(root);raw=read(root/'authority.json',1024*1024,True)
    need(valid(expected_sha) and sha(raw)==expected_sha,'out-of-band authority digest')
    a=parse(raw);need(canonical(a)==raw and a.get('schema')=='BCE_OPERATIONAL_AUTHORITY_V1' and a.get('scope')==scope,'authority schema/scope')
    need(a.get('offline_host_reviewed') is True and a.get('separate_workspace') is True and a.get('local_rights_verified') is True and a.get('criteria_independently_accepted') is True,'external obligations')
    need(isinstance(a.get('evaluator_id'),str) and 0<len(a['evaluator_id'])<=128,'evaluator')
    need(a.get('source_sha256')==SOURCE and a.get('protocol_sha256')==PROTOCOL and a.get('contract_addendum_sha256')==ADDENDUM and a.get('upstream_revision')==REV,'pinned protocol')
    need(a.get('operational_toolset_sha256')==toolset_digest(),'operational toolset identity')
    files=a.get('files');need(isinstance(files,dict) and 1<=len(files)<=300 and all(re.fullmatch(r'[a-zA-Z0-9_-]+\.[a-zA-Z0-9]+',n) and valid(d) for n,d in files.items()),'file manifest')
    verify_signatures(root,raw,openssl,openssl_sha,owner_key_sha,evaluator_key_sha,timeout)
    return root,a
def bound(root,a,name,limit=1024*1024):
    need(name in a['files'],'missing signed evidence: '+name)
    b=read(root/name,limit,True);need(sha(b)==a['files'][name],'signed evidence mismatch: '+name);return b
COMMON={'owner-approval.json','evaluator-declaration.json','rights-receipt.json','host-review.json','criteria-acceptance.json','build-receipt.json','dependency-manifest.json'}
def common(root,a):
    evidence={n:bound(root,a,n) for n in COMMON}
    need(all(isinstance(parse(v),dict) and parse(v) for v in evidence.values()),'external evidence not provisioned')
    return {n:sha(v) for n,v in evidence.items()}
def request(case):
    need(isinstance(case,dict) and case.get('mode') in {'inventory','tokenizer','trace','trace-off','prefix','generate'},'mode')
    mode=case['mode'];keys={'mode'};lines=[mode]
    if mode in ('tokenizer','generate'):
        keys.add('input_hex');h=case.get('input_hex');need(isinstance(h,str) and len(h)<=2048 and len(h)%2==0 and re.fullmatch('[0-9a-f]*',h),'input hex');lines.append(h)
    if mode in ('trace','trace-off','prefix'):
        keys.add('ids');ids=case.get('ids');need(isinstance(ids,list) and 1<=len(ids)<=128 and all(type(v)is int and 0<=v<512 for v in ids),'teacher IDs');lines.append(' '.join(map(str,ids)))
    if mode=='generate':
        keys.update(('cap','cancel_at'));cap=case.get('cap');cancel=case.get('cancel_at');need(type(cap)is int and 1<=cap<=8 and type(cancel)is int and -1<=cancel<=136,'generation cap/cancel');lines.extend((str(cap),str(cancel)))
    need(set(case)==keys,'extra case fields');return ('\n'.join(lines)+'\n').encode()
def freeze(f,case,a,evidence):
    need(f.get('schema')=='BCE21B1_EVALUATOR_FREEZE_V2' and f.get('scope')=='ONE_PRIVATE_CPU_CASE' and f.get('mode')==case['mode'],'freeze scope')
    for k,v in dict(source_sha256=SOURCE,protocol_sha256=PROTOCOL,contract_addendum_sha256=ADDENDUM,upstream_revision=REV,bce_brain_sha256=BRAIN,public_suite_sha256=PUBLIC,evaluator_id=a['evaluator_id'],case_sha256=sha(canonical(case))).items():need(f.get(k)==v,'freeze mismatch '+k)
    for k in ('binary_sha256','stage_mapping_sha256','held_out_commitment','bce_plan_sha256','bce_runtime_sha256','canonical_toolset_sha256'):need(valid(f.get(k)),'freeze digest '+k)
    need(f['held_out_commitment']==a.get('held_out_commitment'),'hidden commitment mismatch')
    need(re.fullmatch('[0-9a-f]{40}',f.get('bce_commit','')) and f['bce_commit']!='0'*40,'BCE commit')
    for k,n in [('build_receipt_sha256','build-receipt.json'),('dependency_manifest_sha256','dependency-manifest.json'),('evaluator_declaration_sha256','evaluator-declaration.json'),('owner_approval_sha256','owner-approval.json'),('criteria_acceptance_sha256','criteria-acceptance.json'),('rights_receipt_sha256','rights-receipt.json')]:need(f.get(k)==evidence[n],'freeze evidence mismatch '+k)
    need(all(f.get(k) is True for k in ('external_signature_review','contract_addendum_independently_accepted','separate_workspace','explicit_model_execution_authorized')),'freeze authorization')
def cli(p):
    for n in ('root','authority-sha','openssl','openssl-sha','owner-key-sha','evaluator-key-sha'):p.add_argument('--'+n,required=True)
    p.add_argument('--execute',action='store_true')
def load_args(args,scope,deadline):
    need(args.execute,'explicit execution not requested')
    return packet(args.root,args.authority_sha,scope,args.openssl,args.openssl_sha,args.owner_key_sha,args.evaluator_key_sha,deadline)
