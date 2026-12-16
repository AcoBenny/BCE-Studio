"""Public replay receipt. Invoked in a temp dir without compiler/source files."""
import json
import os
import sys
import hashlib
from itertools import product
from pathlib import Path
import wir

def main():
    allowed={str(Path("bundle.json").resolve()),str(Path("rows.json").resolve())}
    denied=[]
    def guard(event,args):
        if event=="open":
            path=args[0]
            if isinstance(path,(str,bytes,os.PathLike)):
                p=os.path.abspath(os.fsdecode(path))
                if p not in allowed:
                    denied.append([event,p]);raise PermissionError("REPLAY_FILE_DENIED")
            elif type(path) is int:
                denied.append([event,"fd"]);raise PermissionError("REPLAY_FD_DENIED")
        if event.startswith(("socket.","subprocess.","os.system","os.exec","os.spawn","ctypes.")):
            denied.append([event,"blocked"]);raise PermissionError("REPLAY_EFFECT_DENIED")
    sys.addaudithook(guard)
    b=wir.parse(Path("bundle.json").read_bytes());expected=wir.parse(Path("rows.json").read_bytes())
    # rows only input; result expected is withheld by parent audit.
    r=wir.Runner(b)
    rows=[[w,r.run({"word":w})] for w in expected]
    print(json.dumps({"rows":rows,"rows_sha256":wir.digest(rows),"count":len(rows),"denied_effects":denied,
                      "audit":"PYTHON_AUDIT_HOOK_NOT_OS_SANDBOX","teacher_available":False},sort_keys=True,separators=(",",":")))
if __name__=="__main__":main()
