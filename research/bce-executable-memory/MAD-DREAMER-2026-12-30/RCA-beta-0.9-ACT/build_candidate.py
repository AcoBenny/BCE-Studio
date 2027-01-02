"""Reproducible private release staging; never uploads, installs or modifies base.
Uses exact verified 0.1.1 source + unchanged GitHub Alpha/Beta siblings.
The archive contains existing private manifest metadata; keep it private.
"""
from pathlib import Path
import argparse
import hashlib
import json
import zipfile

HERE=Path(__file__).resolve().parent
PINS=json.loads((HERE/"source-pins.json").read_text())
SKILL="skills/rca-experimental/"
SCHEMA="https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"

def sha(data):return hashlib.sha256(data).hexdigest()

def encode(x):return (json.dumps(x,indent=2,sort_keys=True,ensure_ascii=True)+"\n").encode()

def stage(base,out):
    base=Path(base).resolve();out=Path(out).resolve()
    if out.is_relative_to(base):raise ValueError("archive must be outside installed plugin")
    # Ignore runtime bytecode only; exact versioned source files must match.
    present={str(p.relative_to(base)):p.read_bytes() for p in base.rglob("*")
             if p.is_file() and "__pycache__" not in p.parts}
    if set(present)!=set(PINS["installed_files"]):raise ValueError("base file set drift")
    for p,b in present.items():
        if sha(b)!=PINS["installed_files"][p]:raise ValueError("base source drift: "+p)
    old=json.loads(present[".codex-plugin/plugin.json"])
    if old["name"]!="rca-experimental" or old["version"]!=PINS["base_version"]:
        raise ValueError("base identity drift")
    allowed={"name","version","description","author","keywords","interface"}
    if set(old)!=allowed:raise ValueError("unmapped legacy manifest field")
    new=json.loads(json.dumps(old))
    new["version"]=PINS["candidate_version"]
    new["description"]="Opt-in experimental RCA-AUTO guided research refinement for AEGIS."
    new["interface"]["shortDescription"]="Bounded RCA refinement"
    new["interface"]["longDescription"]=new["description"]
    portable={k:v for k,v in new.items() if k!="interface"}
    portable["$schema"]=SCHEMA
    portable["extensions"]={"com.openai":{"interface":new["interface"]}}
    assert len(new["interface"]["shortDescription"])<=30
    assert old["interface"]["defaultPrompt"]==new["interface"]["defaultPrompt"]
    assert portable["author"]==old["author"]
    files=dict(present)
    files[".codex-plugin/plugin.json"]=encode(new)
    files["plugin.json"]=encode(portable)
    files[SKILL+"SKILL.md"]=(HERE/"ACT_SKILL.md").read_bytes()
    # User's RCA is explicit opt-in. No implicit host activation of this skill.
    files[SKILL+"agents/openai.yaml"]=b"policy:\n  allow_implicit_invocation: false\n"
    for filename in ("activate.py","fixture_probe.py"):
        files[SKILL+filename]=(HERE/filename).read_bytes()
    for rel,expected in PINS["repo_sources"].items():
        data=(HERE.parent/rel).read_bytes()
        if sha(data)!=expected:raise ValueError("repo source drift: "+rel)
        files[SKILL+rel]=data
    # Retain exact original legacy files in original paths. Nested copy is the
    # intentionally unchanged Alpha dependency layout, not a second controller.
    assert files[SKILL+"governor.py"]==files[SKILL+"RCA-experimental-0.1.1/governor.py"]
    assert set(present)<=set(files)
    assert sum(1 for p in files if p.count("/")==2 and p.startswith("skills/") and p.endswith("/SKILL.md"))==1
    out.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in sorted(files.items()):
            info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16
            z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None and set(z.namelist())==set(files)
        assert all(z.read(p)==b for p,b in files.items())
    changed=[p for p in present if files[p]!=present[p]]
    return {"candidate_version":new["version"],"archive_sha256":sha(out.read_bytes()),
            "files":len(files),"existing_preserved":len(present)-len(changed),"changed":sorted(changed),
            "added":sorted(set(files)-set(present)),"file_sha256":{p:sha(b) for p,b in sorted(files.items())},
            "upload":"NOT_RUN","installation":"NOT_RUN","host_activation":"NOT_VERIFIED"}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--base",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    print(json.dumps(stage(a.base,a.out),indent=2))
