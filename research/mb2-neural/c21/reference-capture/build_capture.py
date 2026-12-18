#!/usr/bin/env python3
"""Future evaluator build, local exact source only. No acquisition or model execution."""
import argparse
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'reference-build'))
import build_reference as base
HERE=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path);p.add_argument('--build',action='store_true');a=p.parse_args()
    source=a.source.resolve();tools,blockers=base.report_preflight(source)
    if blockers: print(json.dumps({'status':'HOLD_REFERENCE','blockers':blockers}));return 2
    try:
        src=base.verify_source(source,tools['git'])
        if not a.build: print(json.dumps({'status':'SOURCE_READY_HOLD_REFERENCE','source':src}));return 0
        base.require(a.out is not None,'fresh --out required');out=a.out.resolve()
        base.require(not out.exists() and not out.is_relative_to(source) and not source.is_relative_to(out) and not out.is_relative_to(HERE.parent),'separate fresh build output required')
        out.mkdir();b=out/'build';t=time.monotonic()
        args=[tools['cmake'],'-S',HERE,'-B',b,'-G','Unix Makefiles',f'-DLLAMA_SOURCE={source}','-DCMAKE_BUILD_TYPE=Release',f'-DCMAKE_C_COMPILER={tools["gcc"]}',f'-DCMAKE_CXX_COMPILER={tools["g++"]}',f'-DCMAKE_MAKE_PROGRAM={tools["make"]}']+[f'-D{k}:BOOL={v}' for k,v in sorted(base.FLAGS.items())]
        base.run(args,timeout=180,logs=out/'configure.txt');cache=b/'CMakeCache.txt';flags=base.verify_cache(cache.read_text())
        base.run([tools['cmake'],'--build',b,'--target','bce-reference-21b1','--parallel','2'],timeout=1800,logs=out/'build.txt')
        base.require(src==base.verify_source(source,tools['git']) and flags==base.verify_cache(cache.read_text()),'build source/cache delta')
        binary=b/'bin'/'bce-reference-21b1';base.require(binary.is_file() and not binary.is_symlink(),'missing capture binary');digest=base.sha256(binary)
        deps=base.verify_dependencies(base.run([tools['ldd'],binary]));description=base.run([binary,'--describe'],timeout=30)
        base.require(description=='BCE21B1_CAPTURE_CANDIDATE_V2 / NOT_CERTIFIED / no model executed' and base.sha256(binary)==digest,'description/digest mismatch')
        probe=base.run([binary,'--contract-probe'],timeout=30)
        base.require(probe=='BCE21B1_MODEL_FREE_CONTRACT_PROBE_PASS / SiLU fused-product / F32 GQA BF16-hint / NOT_CERTIFIED' and base.sha256(binary)==digest,'native model-free contract probe failed')
        receipt={'model_free_contract_probe':probe,'status':'NATIVE_CAPTURE_BUILD_ONLY_HOLD_REFERENCE','source':src,'flags':flags,'binary_sha256':digest,'binary_bytes':binary.stat().st_size,'dependencies':deps,'tools':{k:{'version':base.run([tools[k],'--version']).splitlines()[0],'sha256':base.sha256(Path(tools[k]).resolve())} for k in ('git','cmake','gcc','g++','make','ldd')},'cache_sha256':base.sha256(cache),'compile_commands_sha256':base.sha256(b/'compile_commands.json'),'static_libraries':{str(x.relative_to(b)):base.sha256(x) for x in b.rglob('*.a')},'capture_source_sha256':{x.name:base.sha256(x) for x in (HERE/'CMakeLists.txt',HERE/'capture_core.hpp',HERE/'capture_contract.hpp',HERE/'tokenizer_profile.hpp',HERE/'reference_capture.cpp',HERE/'build_capture.py',HERE/'evaluator_launch.py',HERE/'compare_capture.py',HERE/'contract_verify.py')},'log_sha256':{k:base.sha256(out/k) for k in ('configure.txt','build.txt')},'contract_addendum_sha256':base.sha256(HERE.parent/'REFERENCE-CONTRACT-ADDENDUM.md'),'original_protocol_sha256':base.sha256(HERE.parent/'protocol.md'),'model_execution':False,'independent_admission':False,'elapsed_seconds':round(time.monotonic()-t,3)}
        (out/'capture-build-receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt,sort_keys=True));return 0
    except (RuntimeError,OSError,ValueError,base.subprocess.TimeoutExpired) as e: print(json.dumps({'status':'HOLD_REFERENCE','reason':str(e)}));return 2
if __name__=='__main__':sys.exit(main())
