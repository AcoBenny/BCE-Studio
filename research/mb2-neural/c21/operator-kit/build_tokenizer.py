#!/usr/bin/env python3
"""Offline build candidate from already-local pinned source; never acquires sources."""
import argparse, json, sys, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'reference-build'))
import build_reference as base
DESCRIPTION='BCE21B1_PREFREEZE_TOKENIZER_ONLY_V1 / MODEL_FREE / NOT_CERTIFIED'
def source_hashes():
    paths=['operator-kit/CMakeLists.txt','operator-kit/tokenizer_probe.cpp',
           'operator-kit/build_tokenizer.py','reference-capture/tokenizer_profile.hpp',
           'reference-capture/capture_core.hpp','reference-build/build_reference.py']
    return {p:base.sha256(HERE.parent/p) for p in paths}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path)
    p.add_argument('--build',action='store_true');a=p.parse_args()
    source=a.source.resolve();tools,blockers=base.report_preflight(source)
    if blockers: print(json.dumps({'status':'HOLD_REFERENCE','blockers':blockers}));return 2
    try:
        src=base.verify_source(source,tools['git']);hashes=source_hashes()
        if not a.build: print(json.dumps({'status':'SOURCE_READY_HOLD_REFERENCE','source':src}));return 0
        base.require(a.out is not None,'fresh --out required');out=a.out.resolve()
        base.require(not out.exists() and not out.is_relative_to(source) and not source.is_relative_to(out)
                     and not out.is_relative_to(HERE.parent),'separate fresh build output required')
        out.mkdir(mode=0o700);b=out/'build';t=time.monotonic()
        args=[tools['cmake'],'-S',HERE,'-B',b,'-G','Unix Makefiles',f'-DLLAMA_SOURCE={source}',
              '-DCMAKE_BUILD_TYPE=Release',f'-DCMAKE_C_COMPILER={tools["gcc"]}',
              f'-DCMAKE_CXX_COMPILER={tools["g++"]}',f'-DCMAKE_MAKE_PROGRAM={tools["make"]}']+[f'-D{k}:BOOL={v}' for k,v in sorted(base.FLAGS.items())]
        base.run(args,timeout=180,logs=out/'configure.txt');cache=b/'CMakeCache.txt';flags=base.verify_cache(cache.read_text())
        base.run([tools['cmake'],'--build',b,'--target','bce-prefreeze-tokenizer','--parallel','2'],timeout=1800,logs=out/'build.txt')
        base.require(src==base.verify_source(source,tools['git']) and flags==base.verify_cache(cache.read_text())
                     and hashes==source_hashes(),'source/cache delta')
        binary=b/'bin'/'bce-prefreeze-tokenizer';base.require(binary.is_file() and not binary.is_symlink(),'binary missing')
        digest=base.sha256(binary);deps=base.verify_dependencies(base.run([tools['ldd'],binary]))
        description=base.run([binary,'--describe'],timeout=30)
        base.require(description==DESCRIPTION and base.sha256(binary)==digest,'description/digest mismatch')
        receipt={'schema':'BCE21B1_TOKENIZER_BUILD_V1','status':'NATIVE_TOKENIZER_BUILD_ONLY_HOLD_REFERENCE',
                 'source':src,'flags':flags,'binary_sha256':digest,'binary_bytes':binary.stat().st_size,
                 'dependencies':deps,'tools':{k:{'version':base.run([v,'--version']).splitlines()[0],
                     'sha256':base.sha256(Path(v).resolve())} for k,v in tools.items()},
                 'cache_sha256':base.sha256(cache),'compile_commands_sha256':base.sha256(b/'compile_commands.json'),
                 'static_libraries':{str(x.relative_to(b)):base.sha256(x) for x in b.rglob('*.a')},
                 'source_sha256':hashes,'description':description,'model_execution':False,'independent_admission':False,
                 'log_sha256':{k:base.sha256(out/k) for k in ('configure.txt','build.txt')},
                 'elapsed_seconds':round(time.monotonic()-t,3)}
        (out/'tokenizer-build-receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
        print(json.dumps({'status':receipt['status'],'binary_sha256':digest}));return 0
    except (RuntimeError,OSError,ValueError,base.subprocess.TimeoutExpired):
        print(json.dumps({'status':'HOLD_REFERENCE','reason':'offline build failed; inspect private build logs; no retry'}));return 2
if __name__=='__main__':sys.exit(main())
