"""G16.9R portable Windows entrypoint; no network acquisition or global Python."""
import argparse
import os
from pathlib import Path
import platform
import struct
import sys

HERE=Path(__file__).absolute().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE))
import portable_manifest as pm

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--probe',type=Path);mode.add_argument('--stop',type=Path);mode.add_argument('--native-check',action='store_true')
    p.add_argument('--headless',action='store_true')
    p.add_argument('--state-parent',type=Path)
    p.add_argument('--port',type=int,default=0)
    for role in ('rapid','mediu','complex'):p.add_argument('--'+role)
    a=p.parse_args(argv)
    try:
        pm.need(os.name=='nt' and platform.machine().lower() in ('amd64','x86_64') and struct.calcsize('P')==8
                and sys.version_info[:2]==(3,12),'HOLD_WINDOWS_PYTHON_312_X64')
        pm.need(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site,'HOLD_ISOLATED_RUNTIME')
        pm.need(Path(sys.executable).absolute()==ROOT/'runtime'/'python.exe','HOLD_BUNDLED_PYTHON_REQUIRED')
        pm.need(type(a.port) is int and 0<=a.port<=65535,'HOLD_PORT')
        m=pm.verify(ROOT)
        from portable_service import client_probe,owner_stop,run
        if a.probe or a.stop:
            pm.need(not (a.rapid or a.mediu or a.complex or a.state_parent or a.port or a.headless),'HOLD_MODE_ARGUMENTS')
            return client_probe(a.probe) if a.probe else owner_stop(a.stop)
        if a.native_check:pm.need(not (a.rapid or a.mediu or a.complex or a.port),'HOLD_MODE_ARGUMENTS')
        # Never inherit a token from an unrelated harness.
        os.environ.pop('BCE_HARNESS_TOKEN',None)
        return run(a,m)
    except Exception as exc:
        import re
        message=str(exc);print(message if re.fullmatch(r'HOLD_[A-Z0-9_]{1,96}',message) else 'HOLD_DELIVERY_STARTUP',file=sys.stderr,flush=True)
        return 2

if __name__=='__main__':raise SystemExit(main())
