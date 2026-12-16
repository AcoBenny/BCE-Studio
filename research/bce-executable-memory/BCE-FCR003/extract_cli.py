"""Public/source-only extractor process. No oracle, no blind seal claim."""
import json
import os
import sys
from pathlib import Path
import wir
import compiler

def main():
    allowed={str(Path("source.json").resolve()),str(Path("source_manifest.json").resolve())}
    denied=[];reads=[]
    def audit(event,args):
        if event=="open":
            if isinstance(args[0],(str,bytes,os.PathLike)):
                p=os.path.abspath(os.fsdecode(args[0]))
                if p in allowed:reads.append(os.path.basename(p));return
            denied.append(event);raise PermissionError("EXTRACT_READ_DENIED")
        if event.startswith(("socket.","subprocess.","os.system","os.exec","os.spawn","ctypes.")):
            denied.append(event);raise PermissionError("EXTRACT_EFFECT_DENIED")
    sys.addaudithook(audit)
    sm=wir.parse(Path("source_manifest.json").read_bytes());wir.keys(sm,{"schema","source_sha256"})
    wir.need(sm["schema"]=="FCR003-SOURCE-MANIFEST-1","SOURCE_MANIFEST")
    raw=Path("source.json").read_bytes();wir.need(len(raw)<=4*1024*1024,"READ_CAP")
    result=compiler.extract(wir.parse(raw),sm["source_sha256"])
    print(json.dumps({"extraction":result,"audit":{"allowed_reads":reads,"denied":denied,"os_sandbox":False}},sort_keys=True,separators=(",",":")))
if __name__=="__main__":main()
