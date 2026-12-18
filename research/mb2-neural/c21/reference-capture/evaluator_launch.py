#!/usr/bin/env python3
"""Private Linux evaluator launcher. Never creates authority or verifies human signatures.
An external owner/evaluator must verify signatures, isolation and frozen receipts independently.
No code path downloads, publishes, selects a hidden case or executes absent explicit --execute.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import signal
import stat
import subprocess
import sys
import time
SOURCE='047bf46455a544931cff6fef14d7910154c56afbc23ab1c5e56a72e69912c04b'
PROTOCOL='b8b4f0a952eb0d20bcb3f91e5d803f4d6d3b46d1aa06d1d457d2fb31fb02fe14'
ADDENDUM='8de9e15c5dce6eba12206d64c2ffcf12595e20ecdcc8d89c2009eea4e13b7bd4'
REV='77d428cd108ce44220489bd8539ee296d18db498'
MODE={'inventory','tokenizer','trace','trace-off','prefix','generate'}
MAX_FILE=96*1024*1024
class Hold(RuntimeError):pass

def require(ok,why):
    if not ok: raise Hold(why)

def digest(s):return isinstance(s,str) and re.fullmatch('[0-9a-f]{64}',s) is not None and s!='0'*64

def validate_freeze(f,case):
    require(isinstance(f,dict) and f.get('schema')=='BCE21B1_EVALUATOR_FREEZE_V2','freeze schema')
    require(f.get('source_sha256')==SOURCE and f.get('protocol_sha256')==PROTOCOL and f.get('contract_addendum_sha256')==ADDENDUM and f.get('upstream_revision')==REV,'pinned source/protocol mismatch')
    for key in ('binary_sha256','build_receipt_sha256','dependency_manifest_sha256','evaluator_declaration_sha256','owner_approval_sha256','criteria_acceptance_sha256','stage_mapping_sha256','held_out_commitment','public_suite_sha256','rights_receipt_sha256','bce_plan_sha256','bce_runtime_sha256','bce_brain_sha256','case_sha256'):
        require(digest(f.get(key)),f'missing {key}')
    require(isinstance(f.get('evaluator_id'),str) and 1<=len(f['evaluator_id'])<=128,'missing evaluator identity')
    require(isinstance(f.get('bce_commit'),str) and re.fullmatch('[0-9a-f]{40}',f['bce_commit']) and f['bce_commit']!='0'*40,'missing tested BCE commit')
    require(f.get('external_signature_review') is True and f.get('contract_addendum_independently_accepted') is True and f.get('separate_workspace') is True and f.get('explicit_model_execution_authorized') is True,'external authorization not declared')
    require(f.get('scope')=='ONE_PRIVATE_CPU_CASE' and f.get('mode')==case.get('mode'),'execution scope mismatch')
    encoded=(json.dumps(case,sort_keys=True,separators=(',',':'),ensure_ascii=True)+'\n').encode()
    require(hashlib.sha256(encoded).hexdigest()==f['case_sha256'],'case not frozen')

def request(case):
    require(isinstance(case,dict) and case.get('mode') in MODE,'unknown mode');mode=case['mode'];keys={'mode'};lines=[mode]
    if mode in ('tokenizer','generate'):
        keys.add('input_hex');h=case.get('input_hex');require(isinstance(h,str) and len(h)<=2048 and len(h)%2==0 and re.fullmatch('[0-9a-f]*',h) is not None,'input hex');lines.append(h)
    if mode in ('trace','trace-off','prefix'):
        keys.add('ids');ids=case.get('ids');require(isinstance(ids,list) and 1<=len(ids)<=128 and all(type(v)is int and 0<=v<512 for v in ids),'teacher schedule');lines.append(' '.join(map(str,ids)))
    if mode=='generate':
        keys.update(('cap','cancel_at'));cap=case.get('cap');cancel=case.get('cancel_at');require(type(cap)is int and 1<=cap<=8 and type(cancel)is int and -1<=cancel<=136,'generation cap/cancel');lines.extend((str(cap),str(cancel)))
    require(set(case)==keys,'unexpected case fields');return ('\n'.join(lines)+'\n').encode()

def fd_digest(fd):
    h=hashlib.sha256();offset=0
    while True:
        b=os.pread(fd,1024*1024,offset)
        if not b:break
        h.update(b);offset+=len(b)
    return h.hexdigest(),offset

def open_verified(path,expected,size=None):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        st=os.fstat(fd);require(stat.S_ISREG(st.st_mode),'not regular file');require(st.st_size<=128*1024*1024,'input size bound');require(size is None or size==st.st_size,'input size mismatch');require(fd_digest(fd)==(expected,st.st_size),'input digest mismatch');return fd,st.st_size
    except BaseException:os.close(fd);raise

def unique(pairs):
    result={}
    for k,v in pairs:
        require(k not in result,'duplicate request field');result[k]=v
    return result

def read_json(path):
    require(path.is_file() and path.stat().st_size<=65536,'request size bound');return json.loads(path.read_text(),object_pairs_hook=unique)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--freeze',type=Path,required=True);p.add_argument('--case',type=Path,required=True);p.add_argument('--binary',type=Path,required=True);p.add_argument('--model',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--execute',action='store_true');a=p.parse_args()
    descriptors=[]
    try:
        case=read_json(a.case);payload=request(case);f=read_json(a.freeze);validate_freeze(f,case)
        require(a.execute,'capture execution not requested');require(sys.platform=='linux','Linux only');require(not a.out.exists(),'private output directory already exists')
        parent=os.stat(a.out.parent);require(parent.st_uid==os.getuid() and parent.st_mode&0o077==0 and not a.out.parent.is_symlink(),'require owned private evaluator output parent (0700)')
        # Host must externally disable network and enforce separate evaluator custody. No privilege changes here.
        binfd,binsz=open_verified(a.binary,f['binary_sha256']);descriptors.append(binfd);mfd,msz=open_verified(a.model,SOURCE,1185376);descriptors.append(mfd)
        a.out.mkdir(mode=0o700);start=time.monotonic();rc=2
        def limits():resource.setrlimit(resource.RLIMIT_FSIZE,(MAX_FILE,MAX_FILE));resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_CPU,(300,300))
        with (a.out/'capture.jsonl').open('xb') as stdout,(a.out/'host.log').open('xb') as stderr:
            os.chmod(stdout.name,0o600);os.chmod(stderr.name,0o600)
            before=resource.getrusage(resource.RUSAGE_CHILDREN)
            proc=subprocess.Popen([f'/proc/self/fd/{binfd}','--evaluator-fd',str(mfd)],stdin=subprocess.PIPE,stdout=stdout,stderr=stderr,pass_fds=(binfd,mfd),start_new_session=True,preexec_fn=limits,env={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C'})
            try:proc.communicate(payload,timeout=300);rc=proc.returncode
            except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.communicate();rc=124
            after=resource.getrusage(resource.RUSAGE_CHILDREN)
        unchanged=fd_digest(binfd)==(f['binary_sha256'],binsz) and fd_digest(mfd)==(SOURCE,msz)
        result={'status':'HOLD_REFERENCE','capture_exit':rc,'inputs_unchanged':unchanged,'capture_sha256':hashlib.file_digest((a.out/'capture.jsonl').open('rb'),'sha256').hexdigest(),'host_log_sha256':hashlib.file_digest((a.out/'host.log').open('rb'),'sha256').hexdigest(),'elapsed_seconds':round(time.monotonic()-start,3),'cpu_seconds':round(after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime,3),'peak_child_rss_kib':after.ru_maxrss,'independence_certified':False}
        with (a.out/'receipt.json').open('x') as out:os.chmod(out.name,0o600);json.dump(result,out,sort_keys=True,indent=2)
        print(json.dumps({'status':'HOLD_REFERENCE','capture_exit':rc,'inputs_unchanged':unchanged}));return 0 if rc==0 and unchanged else 2
    except (Hold,OSError,ValueError) as e:print(json.dumps({'status':'HOLD_REFERENCE','reason':str(e)}));return 2
    finally:
        for fd in descriptors:os.close(fd)
if __name__=='__main__':sys.exit(main())
