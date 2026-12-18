#!/usr/bin/env python3
"""One shared upstream CPU build, no source acquisition, model access or neural execution."""
import argparse, json, os, shutil, subprocess, sys, time, zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
C21=HERE.parent.parent
sys.path.insert(0,str(HERE.parent))
from build_tokenizer import source_hashes, base, DESCRIPTION

CAPTURE_DESC='BCE21B1_CAPTURE_CANDIDATE_V2 / NOT_CERTIFIED / no model executed'
CAPTURE_PROBE='BCE21B1_MODEL_FREE_CONTRACT_PROBE_PASS / SiLU fused-product / F32 GQA BF16-hint / NOT_CERTIFIED'
TARGETS=('bce-prefreeze-tokenizer','bce-reference-21b1')

def write_json(p,value):
    p.write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')

def build(source,out):
    tools,blockers=base.report_preflight(source)
    base.require(not blockers,str(blockers))
    base.require(not out.exists() and not out.is_relative_to(source) and not source.is_relative_to(out) and not out.is_relative_to(C21),'fresh separate output')
    start=time.monotonic();src=base.verify_source(source,tools['git'])
    receipt=json.loads((C21/'operator-kit/RECEIPT.json').read_text())
    base.require(receipt['python_synthetic_tests_pass']==23 and receipt['cpp_synthetic_adapter_tests_pass']==7,'previous receipt mismatch')
    for path,sha in receipt['files_sha256'].items():
        base.require(base.sha256(C21/'operator-kit'/path)==sha,'previous source/receipt mismatch: '+path)
    token_src=source_hashes()
    capture_src={name:base.sha256(C21/'reference-capture'/name) for name in ('CMakeLists.txt','capture_core.hpp','capture_contract.hpp','tokenizer_profile.hpp','reference_capture.cpp','build_capture.py','evaluator_launch.py','compare_capture.py','contract_verify.py')}
    driver_hash={p.name:base.sha256(p) for p in (HERE/'CMakeLists.txt',HERE/'build_pair.py')}
    out.mkdir(mode=0o700);b=out/'build'
    args=[tools['cmake'],'-S',HERE,'-B',b,'-G','Unix Makefiles',f'-DLLAMA_SOURCE={source}','-DCMAKE_BUILD_TYPE=Release',f'-DCMAKE_C_COMPILER={tools["gcc"]}',f'-DCMAKE_CXX_COMPILER={tools["g++"]}',f'-DCMAKE_MAKE_PROGRAM={tools["make"]}']+[f'-D{k}:BOOL={v}' for k,v in sorted(base.FLAGS.items())]
    base.run(args,timeout=180,logs=out/'configure.txt')
    cache=b/'CMakeCache.txt';flags=base.verify_cache(cache.read_text())
    base.run([tools['cmake'],'--build',b,'--target',*TARGETS,'--parallel','2'],timeout=1050,logs=out/'build.txt')
    base.require(src==base.verify_source(source,tools['git']) and flags==base.verify_cache(cache.read_text()),'upstream/cache modified')
    base.require(token_src==source_hashes() and all(base.sha256(C21/'reference-capture'/k)==v for k,v in capture_src.items()) and all(base.sha256(HERE/k)==v for k,v in driver_hash.items()),'driver/source changed')
    tools_receipt={k:{'version':base.run([v,'--version']).splitlines()[0],'sha256':base.sha256(Path(v).resolve())} for k,v in tools.items()}
    libs={str(x.relative_to(b)):base.sha256(x) for x in b.rglob('*.a')}
    base.require(libs and len(list(b.rglob('libllama.a')))==1,'single libllama static build required')
    common={'source':src,'flags':flags,'tools':tools_receipt,'cache_sha256':base.sha256(cache),
        'compile_commands_sha256':base.sha256(b/'compile_commands.json'),'static_libraries':libs,
        'log_sha256':{k:base.sha256(out/k) for k in ('configure.txt','build.txt')},
        'shared_driver_source_sha256':driver_hash,'shared_upstream_build':True,'model_execution':False,'independent_admission':False}
    pack=out/'package';pack.mkdir()
    details={}
    for name in TARGETS:
        binary=b/'bin'/name
        base.require(binary.is_file() and not binary.is_symlink(),'missing binary')
        with binary.open('rb') as f:header=f.read(64)
        base.require(header[:6]==b'\x7fELF\x02\x01' and header[18:20]==b'\x3e\x00','ELF x86_64 expected')
        binary_sha=base.sha256(binary)
        dependencies=base.verify_dependencies(base.run([tools['ldd'],binary]))
        description=base.run([binary,'--describe'],timeout=30)
        base.require(description==(DESCRIPTION if name==TARGETS[0] else CAPTURE_DESC),'describe mismatch')
        # No model argument, no input, no context. Fail closed on missing custody.
        refusal=subprocess.run([binary],input=b'',capture_output=True,env=base.clean_env(),timeout=30)
        base.require(refusal.returncode==2 and b'HOLD_REFERENCE' in refusal.stdout+refusal.stderr,'missing custody refusal')
        d={**common,'binary_sha256':binary_sha,'binary_bytes':binary.stat().st_size,'dependencies':dependencies,
           'description':description,'unauthorized_no_argument_refusal':'PASS'}
        if name==TARGETS[0]:
            d.update(schema='BCE21B1_TOKENIZER_BUILD_V1',status='NATIVE_TOKENIZER_BUILD_ONLY_HOLD_REFERENCE',source_sha256=token_src)
            filename='tokenizer-build-receipt.json'
        else:
            probe=base.run([binary,'--contract-probe'],timeout=30)
            base.require(probe==CAPTURE_PROBE,'native model-free contract probe failed')
            d.update(status='NATIVE_CAPTURE_BUILD_ONLY_HOLD_REFERENCE',model_free_contract_probe=probe,
                capture_source_sha256=capture_src,contract_addendum_sha256=base.sha256(C21/'REFERENCE-CONTRACT-ADDENDUM.md'),
                original_protocol_sha256=base.sha256(C21/'protocol.md'))
            filename='capture-build-receipt.json'
        base.require(base.sha256(binary)==binary_sha and base.verify_dependencies(base.run([tools['ldd'],binary]))==dependencies,'binary/dependency custody delta')
        d['elapsed_seconds']=round(time.monotonic()-start,3)
        shutil.copy2(binary,pack/name);write_json(pack/filename,d);shutil.copy2(pack/filename,out/filename)
        details[name]={'sha256':binary_sha,'bytes':binary.stat().st_size,'description':description,'refusal':'PASS'}
        if name==TARGETS[1]: details[name]['contract_probe']=probe
    shutil.copy2(source/'LICENSE',pack/'UPSTREAM-LICENSE')
    names=sorted(p.name for p in pack.iterdir())
    (pack/'SHA256SUMS').write_text(''.join(f'{base.sha256(pack/n)}  {n}\n' for n in names));names.append('SHA256SUMS')
    archive=out/'o2-native-candidates.zip'
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for n in sorted(names):z.write(pack/n,n)
    with zipfile.ZipFile(archive) as z:
        base.require(sorted(z.namelist())==sorted(names) and z.testzip() is None and all(z.read(n)==(pack/n).read_bytes() for n in names),'archive integrity')
    base.require(archive.stat().st_size<20*1024*1024,'archive budget')
    shutil.copy2(pack/'SHA256SUMS',out/'artifact-sha256.txt')
    summary={'status':'NATIVE_PAIR_BUILD_PASS_MODEL_FREE_HOLD_REFERENCE','source':src,'targets':details,'shared_upstream_build':True,
        'archive_sha256':base.sha256(archive),'archive_bytes':archive.stat().st_size,'archive_entries':sorted(names),
        'elapsed_seconds':round(time.monotonic()-start,3),'historical_synthetic_tests_reused':30,
        'model_access':0,'model_inference':0,'independent_admission':False,'r2':'HOLD'}
    write_json(out/'pair-receipt.json',summary);print(json.dumps(summary,sort_keys=True))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
    try:build(a.source.resolve(),a.out.resolve());return 0
    except (RuntimeError,OSError,ValueError,subprocess.TimeoutExpired) as e:
        print(json.dumps({'status':'HOLD_REFERENCE','reason':str(e)}));return 2
if __name__=='__main__':sys.exit(main())
