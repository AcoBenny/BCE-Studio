"""One private native Windows O2 tokenizer or O3 reference case, under signed authority.
Not a paired O3 campaign: the Linux paired campaign is separate.
"""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
import authority as a
from campaign import Deadline
def main():
    p=argparse.ArgumentParser(description=__doc__);a.cli(p)
    p.add_argument('--mode',choices=('tokenizer','capture'),required=True);args=p.parse_args()
    clock=Deadline(total=300);attempt=None
    try:
        a.need(sys.platform=='win32','native Windows only')
        a.need(args.mode=='tokenizer','standalone O3 capture forbidden: paired Windows deadline adapter not admitted')
        scope='O2_ONE_PRIVATE_TOKENIZER_CASE' if args.mode=='tokenizer' else 'O3_ONE_PRIVATE_REFERENCE_CASE'
        root,auth=a.load_args(args,scope,clock.remaining);ev=a.common(root,auth)
        a.need(auth.get('platform')=='windows-x64' and auth.get('case_seconds')==300,'native scope')
        case=a.parse(a.bound(root,auth,'case.json',65536));payload=a.request(case)
        if args.mode=='tokenizer':
            a.need(case['mode']=='tokenizer' and auth.get('tokenizer_only_authorized') is True and auth.get('explicit_evaluation_authorized') is False,'O2 tokenizer-only authorization')
            payload=payload.split(b'\n',1)[1]
        else:
            a.need(auth.get('explicit_evaluation_authorized') is True,'O3 permission')
            fraw=a.bound(root,auth,'freeze.json');f=a.parse(fraw);a.freeze(f,case,auth,ev)
        exe='bce-operational-'+args.mode+'.exe';guardian='bce-operational-guardian.exe'
        # Require new operational build receipt. Archived model-free receipts are never admitted.
        build=a.parse(a.bound(root,auth,'build-receipt.json'))
        a.need(build.get('status')=='WINDOWS_OPERATIONAL_NATIVE_MODEL_FREE_REVIEWED_HOLD_REFERENCE' and build.get('source_revision')==a.REV and build.get('operational_toolset_sha256')==auth.get('operational_toolset_sha256') and build.get('native_source_sha256')==a.native_source_digest(),'new operational native qualification required')
        binaries=build.get('binaries',{})
        for name in (exe,guardian):
            b=a.bound(root,auth,name,128*1024*1024);a.need(a.sha(b)==binaries.get(name),'native build binary identity')
        if args.mode=='capture':a.need(f['binary_sha256']==binaries[exe],'freeze binary')
        source=a.bound(root,auth,'source.gguf',1185376);a.need(len(source)==1185376 and a.sha(source)==a.SOURCE,'exact source')
        modules=a.bound(root,auth,'modules.txt',32768)
        dep=a.parse(a.bound(root,auth,'dependency-manifest.json'));a.need(dep.get('modules_sha256')==a.sha(modules),'actual DLL review binding')
        a.need(a.bound(root,auth,'request.bin',8192)==payload,'signed request bytes')
        # Exclusivity remains even on failure. Native guardian exclusively creates outputs.
        marker=root/'operational-attempt.lock'
        with marker.open('xb') as fmarker:fmarker.write(args.authority_sha.encode())
        attempt=marker
        # Reserve a bounded shutdown grace; guardian enforces the shorter internal wall deadline.
        ms=int((clock.remaining()-2)*1000);a.need(ms>0,'deadline exhausted')
        result=subprocess.run([str(root/guardian),str(root),args.mode,binaries[exe],a.sha(payload),a.sha(modules),str(ms)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=clock.remaining(),check=False)
        a.need(result.returncode==0 and result.stdout.strip()==b'CAPTURE_ONLY_HOLD_REFERENCE' and len(result.stderr)<=65536,'native guardian refused')
        clock.remaining()
        capture=a.read(root/'capture.jsonl',96*1024*1024)
        if args.mode=='tokenizer':
            sys.path.insert(0,str(a.ROOT/'operator-kit'));import operator_kit
            operator_kit.check_result(a.parse(capture),case)
        else:
            lines=capture.splitlines();a.need(lines and a.parse(lines[-1]).get('status')=='CAPTURE_ONLY_HOLD_REFERENCE','capture termination')
        with (root/'host.log').open('rb') as stream:log=stream.read(1024*1024+1)
        a.need(len(log)<=1024*1024,'host log limit')
        a.need(a.common(root,auth)==ev and a.read(root/'authority.json',private=True)==a.canonical(auth),'authority drift')
        metrics=a.read(root/'guardian-metrics.json',65536);m=a.parse(metrics)
        a.need(m.get('peak_job_bytes',2**64)<=512*1024*1024 and m.get('stdout_bytes')==len(capture) and m.get('stderr_bytes')==len(log),'guardian accounting binding')
        clock.remaining()
        receipt=dict(status='HOLD_REFERENCE',authority_sha256=args.authority_sha,case_sha256=a.sha(a.canonical(case)),source_sha256=a.SOURCE,binary_sha256=binaries[exe],request_sha256=a.sha(payload),dependency_manifest_sha256=ev['dependency-manifest.json'],evidence_sha256=ev,capture_sha256=a.sha(capture),host_log_sha256=a.sha(log),guardian_metrics_sha256=a.sha(metrics),independence_certified=False)
        if args.mode=='capture':receipt['freeze_sha256']=a.sha(fraw)
        with (root/'operational-receipt.json').open('xb') as f:f.write(a.canonical(receipt))
        print('HOLD_REFERENCE: private reference output; independent verdict required');return 0
    except Exception:
        print('HOLD_REFERENCE: native entry refused or incomplete; no retry');return 2
if __name__=='__main__':sys.exit(main())
