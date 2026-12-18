"""Native Windows BCE capture/comparison worker under the named hard watchdog only."""
import argparse,sys,types
from pathlib import Path
sys.dont_write_bytecode=True
import authority as a
import windows_private as wp
def canonical_modules():
    # The historical Linux launcher imports resource unconditionally. Only its
    # SOURCE constant and request validator are used by the pure functions below.
    # Never call the Linux launcher or the Linux-only freeze/main entry point.
    gate=types.ModuleType('evaluator_launch');gate.SOURCE=a.SOURCE;gate.request=a.request
    sys.modules['evaluator_launch']=gate
    sys.path.insert(0,str(a.ROOT/'reference-capture'));sys.path.insert(0,str(a.ROOT/'canonical-evaluation'))
    import capture_bce as b
    import canonical_compare as m
    import compare_capture as c
    return b,m,c
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('capture','compare','group'));p.add_argument('root',type=Path);p.add_argument('paths',nargs='+',type=Path);o=p.parse_args()
    wp.require_watchdog('stage');b,m,c=canonical_modules();root=o.root
    f=a.parse(a.read(root/'freeze.json',65536));case=a.parse(a.read(root/'case.json',65536));a.request(case)
    a.need(f['case_sha256']==a.sha(a.canonical(case)) and f['stage_mapping_sha256']==b.mapping_digest() and f['canonical_toolset_sha256']==b.toolset_digest() and f['bce_runtime_sha256']==b.runtime_digest(),'runtime/case/toolset identity')
    review=a.parse(a.read(root/'python-runtime.json'))
    wp.verify_loaded_modules(review['files'])
    private=wp.Private()
    try:
        if o.mode=='capture':
            a.need(len(o.paths)==1 and f['bce_brain_sha256']==a.BRAIN,'brain identity')
            # Brain is share-locked by the outer native watchdog throughout this worker.
            # Write a bounded exclusive file: no use of historical Linux main.
            target=root/'bce.jsonl'
            import msvcrt,ctypes as C
            from ctypes import wintypes as W
            import os
            h=private.f(private.k,'CreateFileW',W.HANDLE,[W.LPCWSTR,W.DWORD,W.DWORD,C.POINTER(wp.SA),W.DWORD,W.DWORD,W.HANDLE])(str(target),0x40000000,0,C.byref(private.sa),1,0x80,None)
            a.need(h not in (None,C.c_void_p(-1).value),'exclusive BCE capture')
            fd=msvcrt.open_osfhandle(h,os.O_WRONLY|os.O_BINARY)
            with os.fdopen(fd,'wb') as stream:b.run(o.paths[0],f,case,b.Writer(stream))
        elif o.mode=='compare':
            a.need(len(o.paths)==2,'capture pair');result=m.compare(c.read(o.paths[0]),c.read(o.paths[1]),case)
            a.need(result['comparison']=='MATCHED_FROZEN_CASE_ONLY','comparison');private.write(root/'comparison.json',a.canonical(result))
        else:
            a.need(len(o.paths)==3,'teacher group');captures={};ids=None
            for d in o.paths:
                case=a.parse(a.read(d/'case.json'));a.need(case['mode'] not in captures and (ids is None or ids==case['ids']),'same teacher schedule');ids=case['ids'];captures[case['mode']]=(c.read(d/'capture.jsonl'),c.read(d/'bce.jsonl'))
            result=m.compare_campaign(captures,ids);a.need(result['comparison']=='MATCHED_THREE_MODES_ONLY','parity');private.write(root/'group-comparison.json',a.canonical(result))
        wp.verify_loaded_modules(review['files'])
    finally:private.close()
if __name__=='__main__':main()
