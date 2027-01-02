"""Execute only two local synthetic probes from the exact staged archive."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent

def run(archive,aegis,receipt):
    archive=Path(archive)
    expected=receipt["file_sha256"]
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=receipt["archive_sha256"]:
        raise ValueError("archive identity drift")
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        with zipfile.ZipFile(archive) as z:
            if len(z.namelist())!=len(expected) or set(z.namelist())!=set(expected):
                raise ValueError("archive member drift")
            for name,digest in expected.items():
                target=(root/name).resolve()
                if not target.is_relative_to(root):raise ValueError("unsafe archive member")
                data=z.read(name)
                if hashlib.sha256(data).hexdigest()!=digest:raise ValueError("member drift")
                target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
        script=root/"skills/rca-experimental/fixture_probe.py"
        env={**os.environ,"AEGIS_SCRIPTS":str(Path(aegis).resolve())}
        runs=[]
        for selector in ("RCA-AUTO","RCA-OFF"):
            cp=subprocess.run([sys.executable,"-I",str(script),"--fixture",selector],
                              env=env,capture_output=True,text=True,check=True)
            runs.append(json.loads(cp.stdout))
        a,b=runs
        if a["pid"]==b["pid"] or a["local_memory_records"]==b["local_memory_records"]:
            raise RuntimeError("local isolation failure")
        if a["local_memory_records"][0] in json.dumps(b) or b["local_memory_records"][0] in json.dumps(a):
            raise RuntimeError("local canary cross leak")
        for r in runs:r["local_memory_records"]=["opaque synthetic canary withheld"]
        return {"qualification":"LOCAL_EXECUTOR_ONLY","fresh_processes":2,"separate_fixture_sqlite_stores":2,
                "canary_cross_leak":False,"chatgpt_session_isolation":"NOT_VERIFIED",
                "runs":runs,"model_sessions":0,"p03_sessions":0}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--aegis",required=True);a=p.parse_args()
    print(json.dumps(run(a.archive,a.aegis,json.loads((HERE/"package-receipt.json").read_text())),indent=2))
