"""Actual existing Brain; separate process library restart, relocation and profile controls."""
import hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
import studio_product as sp
from operation_report import runtime_digest
BRAIN='2d11b4f9070fd2ab0093015424e5c745b3988a066e5143ae214509c1d1ac0875'
def require(v,why):
    if not v:raise ValueError(why)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def refuses(fn):
    try:fn()
    except (ValueError,OSError):return True
    return False
def child(work):
    p=sp.Profile(work/'profiles','default');old=work/'original.bcebrain';moved=work/'relocated.bcebrain'
    e=sp.library(p);require(len(e)==1 and e[0]['sha256']==BRAIN and e[0]['path']==str(old),'restart trust')
    old.rename(moved);missing=refuses(lambda:sp.load(p,old,BRAIN))
    bad=work/'altered.bcebrain';shutil.copyfile(moved,bad)
    with bad.open('r+b') as f:f.seek(40);b=f.read(1);f.seek(40);f.write(bytes([b[0]^1]))
    tamper=refuses(lambda:sp.remember_brain(p,bad,BRAIN))
    stale_preserved=sp.library(p)==e
    v=sp.remember_brain(p,moved,BRAIN);require(v['library_saved'] and sp.library(p)[0]['path']==str(moved),'relocation')
    o=sp.Profile(p.root,'other');o.create();isolated=sp.library(o)==[]
    out=sp.run(p,moved,BRAIN,'A little dog',4,expected_profile=v['receipt']['profile_digest'])
    rc=out['receipt'];g=out['result']
    counts=rc['brain_sha256']==BRAIN and rc['selected_count']==len(g['selected_ids']) and rc['emitted_count']==len(g['generated_ids']) and rc['evaluated_count']==g['kv_positions']
    cross_profile=refuses(lambda:sp.save_report(o,work/'cross.json',out))
    report=work/'redacted.json';sp.save_report(p,report,out);body=report.read_text()
    redacted=not any(s in body for s in (str(work),'local_prompt_digest','profile_local','A little dog'))
    removed=sp.forget_brain(p,BRAIN)['status']=='LIBRARY_ENTRY_REMOVED' and sp.library(p)==[] and digest(moved)==BRAIN
    checks=dict(restart_trust=True,missing_refused=missing,tamper_refused=tamper,stale_entry_preserved=stale_preserved,relocation_verified=True,profile_isolated=isolated,receipt_exact=counts,cross_profile_report_refused=cross_profile,report_redacted=redacted,forget_preserves_bytes=removed)
    require(all(checks.values()),str(checks));print(json.dumps(dict(scope='INTERNAL_UX5_REAL_SERVICE_NOT_PHYSICAL_GUI',runtime_digest=runtime_digest(),brain_sha256=BRAIN,checks=checks,selected=rc['selected_count'],emitted=rc['emitted_count'],stop=g['stop_reason'])))
def main():
    if sys.argv[1]=='child':child(Path(sys.argv[2]));return
    brain=Path(sys.argv[1]).resolve();work=Path(sys.argv[2]).resolve();require(digest(brain)==BRAIN,'source Brain');work.mkdir(mode=0o700)
    copy=work/'original.bcebrain';shutil.copyfile(brain,copy);require(digest(copy)==BRAIN,'copy')
    p=sp.Profile(work/'profiles','default');p.create();sp.remember_brain(p,copy,BRAIN)
    cp=subprocess.run([sys.executable,__file__,'child',str(work)],check=True,capture_output=True,text=True,timeout=60)
    result=json.loads(cp.stdout);result['original_brain_unchanged']=digest(brain)==BRAIN;result['fresh_os_process']=True
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
