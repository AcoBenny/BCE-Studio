"""One Windows-native paired O3 campaign, under a separately launched hard watchdog."""
import argparse,os,shutil,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import authority as a
import campaign as core
import windows_private as wp
import windows_worker as worker
def main():
    p=argparse.ArgumentParser(description=__doc__);a.cli(p);args=p.parse_args()
    clock=core.Deadline();attempt=None;private=None
    try:
        wp.require_watchdog('campaign')
        root,auth=a.load_args(args,'O3_ONE_OFFLINE_CPU_CAMPAIGN',clock.remaining);ev=a.common(root,auth)
        a.need(auth.get('platform')=='windows-x64' and auth.get('explicit_evaluation_authorized') is True and auth.get('total_seconds')==1800 and auth.get('case_seconds')==300,'exact Windows campaign authority')
        build=a.parse(a.bound(root,auth,'build-receipt.json'));a.need(build.get('status')=='WINDOWS_OPERATIONAL_NATIVE_MODEL_FREE_REVIEWED_HOLD_REFERENCE' and build.get('source_revision')==a.REV and build.get('operational_toolset_sha256')==a.toolset_digest() and build.get('native_source_sha256')==a.native_source_digest(),'independently reviewed build required')
        binaries=build['binaries'];names=('bce-operational-guardian.exe','bce-operational-capture.exe','bce-operational-watchdog.exe')
        for n in names:a.need(a.sha(a.bound(root,auth,n,128*1024*1024))==binaries[n],'binary receipt')
        py=Path(sys.executable).resolve();pysha=a.sha(a.read(py,128*1024*1024));a.need(pysha==auth.get('python_sha256'),'Python identity')
        git=Path(shutil.which('git') or '').resolve();a.need(a.sha(a.read(git,128*1024*1024))==auth.get('git_sha256'),'Git identity')
        b,m,c=worker.canonical_modules()
        cases=core.plan(root,auth);freezes=[]
        for i,(name,case) in enumerate(cases):
            fraw=a.bound(root,auth,f'freeze-{i:03}.json',65536);f=a.parse(fraw);a.freeze(f,case,auth,ev)
            a.need(f['binary_sha256']==binaries[names[1]] and f['stage_mapping_sha256']==b.mapping_digest() and f['canonical_toolset_sha256']==b.toolset_digest() and f['bce_runtime_sha256']==b.runtime_digest(),'Windows freeze/runtime identity')
            freezes.append((fraw,f))
        identity=lambda f:{k:v for k,v in f.items() if k not in ('case_sha256','mode')}
        a.need(all(identity(f)==identity(freezes[0][1]) for _,f in freezes),'freeze drift')
        def git_read(*cmd):
            r=subprocess.run([str(git),'-C',str(a.ROOT),*cmd],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=clock.remaining(),check=False)
            a.need(r.returncode==0 and len(r.stdout)<=65536,'Git status');return r.stdout
        a.need(git_read('rev-parse','HEAD').decode().strip()==freezes[0][1]['bce_commit'] and not git_read('status','--porcelain','--untracked-files=normal'),'exact clean checkout')
        data=a.bound(root,auth,'source.gguf',1185376);a.need(len(data)==1185376 and a.sha(data)==a.SOURCE,'source')
        brain=a.bound(root,auth,'brain.bin',1192523);a.need(len(brain)==1192523 and a.sha(brain)==a.BRAIN,'brain')
        modules=a.bound(root,auth,'modules.txt',32768);dep=a.parse(a.bound(root,auth,'dependency-manifest.json'))
        a.need(dep.get('modules_sha256')==a.sha(modules),'native DLL manifest')
        # Actual Python runtime closure is independent host evidence, including NumPy DLLs.
        runtime=a.parse(a.bound(root,auth,'python-runtime.json'))
        a.need(runtime.get('python_sha256')==pysha and runtime.get('runtime_sha256')==freezes[0][1]['bce_runtime_sha256'] and runtime.get('independently_reviewed') is True and isinstance(runtime.get('files'),dict) and runtime['files'],'runtime DLL review')
        def runtime_check():
            for n,want in runtime['files'].items():a.need(Path(n).is_absolute() and a.sha(a.read(Path(n),128*1024*1024))==want,'runtime file drift')
        runtime_check();wp.verify_loaded_modules(runtime['files'])
        private=wp.Private();candidate=root/'o3-windows-attempt';private.mkdir(candidate);attempt=candidate
        watchdog=root/names[2];guardian=root/names[0];capture_bytes=a.bound(root,auth,names[1],128*1024*1024)
        def run(exe,sha,d,prefix,argv):
            ms=int((clock.remaining()-2)*1000);a.need(ms>0,'stage deadline')
            r=subprocess.run([str(watchdog),str(d),str(exe),sha,str(ms),'stage',prefix,'--',*map(str,argv)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=clock.remaining(),check=False)
            a.need(r.returncode==0 and r.stdout.strip()==b'WATCHDOG_COMPLETE_HOLD_REFERENCE' and len(r.stderr)<=65536,'watchdog stage refused')
            clock.remaining()
        group=[];bindings=[]
        for i,((name,case),(fraw,f)) in enumerate(zip(cases,freezes)):
            clock.begin();a.need(shutil.disk_usage(root).free>=4*core.MAX_OUTPUT,'disk reserve')
            d=attempt/f'{i:03}';private.mkdir(d)
            a.need(a.bound(root,auth,f'freeze-{i:03}.json')==fraw,'freeze drift')
            payload=a.request(case)
            for n,raw in [('freeze.json',fraw),('case.json',a.canonical(case)),('request.bin',payload),('source.gguf',data),('modules.txt',modules),('python-runtime.json',a.canonical(runtime)),(names[1],capture_bytes)]:private.write(d/n,raw)
            ms=int((clock.remaining()-3)*1000);a.need(ms>0,'native stage deadline')
            run(guardian,binaries[names[0]],d,'native',[d,'capture',binaries[names[1]],a.sha(payload),a.sha(modules),ms])
            runner=Path(worker.__file__).resolve()
            run(py,pysha,d,'bce',[runner,'capture',d,root/'brain.bin'])
            run(py,pysha,d,'compare',[runner,'compare',d,d/'capture.jsonl',d/'bce.jsonl'])
            comparison=a.parse(a.read(d/'comparison.json'));a.need(comparison.get('comparison')=='MATCHED_FROZEN_CASE_ONLY' and comparison.get('independence_certified') is False,'comparison not matched')
            if case['mode'] in ('trace','trace-off','prefix'):
                group.append(d)
                if len(group)==3:run(py,pysha,d,'group',[runner,'group',d,*group]);group.clear()
            else:a.need(not group,'noncontiguous teacher modes')
            runtime_check();wp.verify_loaded_modules(runtime['files']);a.need(a.common(root,auth)==ev and a.read(root/'authority.json',private=True)==a.canonical(auth),'authority drift')
            a.need(a.sha(a.read(d/'source.gguf',1185376))==a.SOURCE and a.sha(a.read(d/names[1],128*1024*1024))==binaries[names[1]],'native input drift')
            record=dict(status='HOLD_REFERENCE',authority_sha256=args.authority_sha,freeze_sha256=a.sha(fraw),case_sha256=a.sha(a.canonical(case)),evidence_sha256=ev,python_runtime_review_sha256=auth['files']['python-runtime.json'],output_sha256={n:core.digest_file(d/n,allow_empty=n.endswith('.log')) for n in ('capture.jsonl','host.log','guardian-metrics.json','bce.jsonl','comparison.json')},independence_certified=False)
            if (d/'group-comparison.json').exists():record['group_comparison_sha256']=core.digest_file(d/'group-comparison.json')
            private.write(d/'binding.json',a.canonical(record));bindings.append(a.sha(a.canonical(record)));clock.remaining()
        a.need(not group and len(bindings)==90,'incomplete campaign');clock.remaining()
        private.write(attempt/'result.json',a.canonical(dict(status='HOLD_REFERENCE',completed=90,case_binding_sha256=bindings,authority_sha256=args.authority_sha,independence_certified=False)))
        print('HOLD_REFERENCE: private campaign complete; independent verdict required');return 0
    except Exception:
        if attempt is not None and private is not None:
            try:private.write(attempt/'failure.json',a.canonical({'status':'HOLD_REFERENCE','no_retry':True}))
            except Exception:pass
        print('HOLD_REFERENCE: Windows campaign refused or incomplete; no retry');return 2
    finally:
        if private is not None:private.close()
if __name__=='__main__':sys.exit(main())
