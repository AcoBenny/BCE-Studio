"""Plan one local native operational build from already available exact upstream.
No acquisition, installation, compilation, workflow modification or model execution.
"""
import argparse,json,sys
from pathlib import Path
import authority
import prepare_windows
HERE=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True,type=Path);p.add_argument('--out',required=True,type=Path);args=p.parse_args()
    source=args.source.resolve();out=args.out.resolve()
    authority.need(not out.exists() and not out.is_relative_to(source) and not source.is_relative_to(out) and not out.is_relative_to(authority.ROOT),'fresh external build output')
    sys.path.insert(0,str(HERE.parent/'windows-native'));sys.path.insert(0,str(authority.ROOT/'reference-build'))
    import build_windows,build_reference
    build_windows.verify_source(source)
    generated=out/'generated';out.mkdir();generated.mkdir()
    contents=prepare_windows.generate()
    for name,c in contents.items():(generated/name).write_bytes(c.encode())
    configure=['cmake','-S',str(HERE),'-B',str(out/'build'),'-G','Ninja','-DCMAKE_BUILD_TYPE=Release','-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded',build_windows.cmake_path_arg('LLAMA_SOURCE',source),build_windows.cmake_path_arg('GENERATED',generated)]
    configure += [f'-D{k}:BOOL={v}' for k,v in sorted(build_reference.FLAGS.items())]
    print(json.dumps({'status':'HOLD_REFERENCE','source_verified':True,'native_execution':False,'toolset_sha256':authority.toolset_digest(),'generated_sha256':{k:authority.sha(v.encode()) for k,v in contents.items()},'configure_argv':configure,'build_argv':['cmake','--build',str(out/'build'),'--target','bce-operational-tokenizer','bce-operational-capture','bce-operational-guardian','bce-synthetic-guardian','bce-operational-fixture','bce-operational-watchdog','--parallel','2']},sort_keys=True))
if __name__=='__main__':main()
