"""Public development cases, source-free fresh profile inside Linux mount/PID/net namespaces."""
import json,os,sys,hashlib,time,resource
from pathlib import Path
import studio_product as sp
from operation_report import runtime_digest
BRAIN='2d11b4f9070fd2ab0093015424e5c745b3988a066e5143ae214509c1d1ac0875'
def require(ok,why):
    if not ok:raise ValueError(why)
def digest(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    brain=Path('/brain.bcebrain');root=Path('/work');source=sys.argv[1]
    opened=[];network=[]
    def audit(event,args):
        if event=='open' and type(args[0]) is str:opened.append(args[0])
        elif event=='socket.connect':network.append(str(args[1]))
    sys.addaudithook(audit)
    require(digest(brain)==BRAIN,'brain SHA')
    require(not Path(source).exists() and not Path('/workspace').exists(),'source accessible')
    # Witness read should be visible in the Python audit; source access must fail.
    require((root/'witness').read_text()=='BCE_WITNESS','witness')
    try:open(source,'rb')
    except FileNotFoundError:source_denied=True
    else:raise ValueError('source was accessible')
    require(not (root/'profiles').exists(),'fresh profile required')
    p=sp.Profile(root/'profiles','default');p.create()
    v=sp.load(p,brain,BRAIN);require(v['status']=='LOADED_EXPERIMENTAL','load')
    cases=('The little girl went home. The end.','They lived happily ever after.','Good night.')
    rows=[];start=time.monotonic();profile=v['receipt']['profile_digest']
    for i,prompt in enumerate(cases):
        out=sp.run(p,brain,BRAIN,prompt,64,expected_profile=profile);g=out['result'];rc=out['receipt']
        row=dict(case=i,selected=len(g['selected_ids']),emitted=len(g['generated_ids']),stop=g['stop_reason'],evaluated=rc['evaluated_count'],receipt_exact=rc['brain_sha256']==BRAIN and rc['selected_count']==len(g['selected_ids']) and rc['emitted_count']==len(g['generated_ids']) and rc['evaluated_count']==g['kv_positions'])
        if g['stop_reason']=='EOS':
            row['eos_exact']=g['selected_ids'][-1]==2 and g['generated_ids']==g['selected_ids'][:-1] and rc['evaluated_count']==len(g['prompt_ids'])+len(g['selected_ids'])-1
        rows.append(row)
        if row.get('eos_exact'):break
    emitted=[];st=sp.run(p,brain,BRAIN,cases[0],8,cancel=lambda:len(emitted)>=2,on_token=lambda e:emitted.append(e),expected_profile=profile)
    fresh=sp.load(p,brain,BRAIN)
    bad=root/'tampered.bcebrain';raw=bytearray(brain.read_bytes());raw[40]^=1;bad.write_bytes(raw)
    refused=False
    try:sp.load(p,bad,BRAIN)
    except ValueError:refused=True
    report=root/'report.json';sp.save_report(p,report,fresh)
    shared=report.read_text()
    print(json.dumps(dict(scope='INTERNAL_C21C2_LINUX_NAMESPACE_NOT_CERTIFIED',runtime_digest=runtime_digest(),brain_sha256=BRAIN,source_denied=source_denied,workspace_absent=not Path('/workspace').exists(),net_namespace=os.readlink('/proc/self/ns/net'),pid_namespace=os.readlink('/proc/self/ns/pid'),mount_namespace=os.readlink('/proc/self/ns/mnt'),case_results=rows,eos_observed=any(x.get('eos_exact',False) for x in rows),cancel_status=st['status'],cancel_emitted=len(emitted),reopened=fresh['status']=='LOADED_EXPERIMENTAL',tamper_refused=refused,report_redacted=not any(s in shared for s in ('/brain.bcebrain','/work','local_prompt_digest','profile_local')),registry_absent=not any(p.path.glob('*.sqlite*')),python_audit_witness='/work/witness' in opened,python_audit_source_attempts=opened.count(source),python_audit_brain_opens=opened.count('/brain.bcebrain'),python_audit_socket_connects=len(network),python_audit_open_count=len(opened),brain_unchanged=digest(brain)==BRAIN,wall_seconds=round(time.monotonic()-start,3),peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),indent=2))
if __name__=='__main__':main()
