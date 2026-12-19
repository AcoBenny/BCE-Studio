"""Model-free one-shot build, pinned exact upstream. No O2/O3 entry modified."""
import argparse,json,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/'reference-build'))
import build_reference as base
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    s=a.source.resolve();out=a.out.resolve();tools,blockers=base.report_preflight(s);base.require(not blockers,str(blockers))
    src=base.verify_source(s,tools['git']);out.mkdir();b=out/'build';t=time.monotonic()
    args=[tools['cmake'],'-S',HERE,'-B',b,'-G','Unix Makefiles',f'-DLLAMA_SOURCE={s}','-DCMAKE_BUILD_TYPE=Release',f'-DCMAKE_C_COMPILER={tools["gcc"]}',f'-DCMAKE_CXX_COMPILER={tools["g++"]}',f'-DCMAKE_MAKE_PROGRAM={tools["make"]}']+[f'-D{k}:BOOL={v}' for k,v in sorted(base.FLAGS.items())]
    base.run(args,timeout=180,logs=out/'configure.txt')
    flags=base.verify_cache((b/'CMakeCache.txt').read_text())
    base.run([tools['cmake'],'--build',b,'--target','bce-internal-kq','--parallel','2'],timeout=1200,logs=out/'build.txt')
    base.require(src==base.verify_source(s,tools['git']) and flags==base.verify_cache((b/'CMakeCache.txt').read_text()),'build source/cache delta')
    bin=b/'bin'/'bce-internal-kq';sha=base.sha256(bin);deps=base.verify_dependencies(base.run([tools['ldd'],bin]))
    description=base.run([bin,'--describe'],timeout=30)
    base.require(description=='BCE C21 INTERNAL KQ ROOT CAUSE / NOT_CERTIFIED','description')
    receipt=dict(status='INTERNAL_BUILD_ONLY_NOT_CERTIFIED',source=src,flags=flags,binary_sha256=sha,binary_bytes=bin.stat().st_size,dependencies=deps,elapsed_seconds=round(time.monotonic()-t,3),model_inference=0,source_sha256=base.sha256(HERE/'internal_kq.cpp'))
    (out/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt))
if __name__=='__main__':main()
