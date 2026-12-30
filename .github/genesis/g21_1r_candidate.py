"""Materialize only the corrected experimental gateway over exact G16.9R custody."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import zipfile

BASE_SOURCE = "885f8aa3872c8a1f9fa8f6b7f5e6ae1a91d81c33"
BASE_ZIP_SHA = "8a793045f09f4acd8f6954207dd00ae8fd966e67295e958018da98317129fd6a"
ARCHIVE_SHA = "1210d24cd62458225181108ebd71fb80ae58765ff018ebd0865d6577dce6cd91"
GATEWAY = "docs/nexus-x10/genesis/resource_harness_endpoint.py"
BASE_GATEWAY_SHA = "f11de7fca4be0afe6185649bc9cca8e8882eb7ef342a92fdb7872ddba2ceecf8"
CANDIDATE_GATEWAY_SHA = "fba98858028736be4c9a4a85e9fc97c41225d72500e6d3a044dd7e993e8d5d27"


def require(ok, code):
    if not ok:
        raise ValueError(code)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def extract_verified(zip_path, out):
    require(zip_path.stat().st_size == 40916003 and sha(zip_path) == BASE_ZIP_SHA,
            "HOLD_CANDIDATE_BASE_ZIP")
    out.mkdir(exist_ok=False)
    with zipfile.ZipFile(zip_path) as z:
        members = z.infolist()
        names = [x.filename for x in members]
        require(len(names) == 896 and len(set(n.casefold() for n in names)) == len(names)
                and "manifest.json" in names and GATEWAY in names,
                "HOLD_CANDIDATE_BASE_MEMBERS")
        require(sum(x.file_size for x in members) <= 512*1024**2+4*1024**2,
                "HOLD_CANDIDATE_BASE_BOUND")
        for item in members:
            p = PurePosixPath(item.filename)
            require(not item.is_dir() and not p.is_absolute() and p.as_posix() == item.filename
                    and "\\" not in item.filename and ":" not in item.filename
                    and all(x not in (".","..") and not x.endswith(("."," ")) for x in p.parts)
                    and item.file_size <= 128*1024**2
                    and ((item.external_attr >> 16) & 0o170000) in (0,0o100000),
                    "HOLD_CANDIDATE_BASE_MEMBER")
        require(z.testzip() is None,"HOLD_CANDIDATE_BASE_CRC")
        z.extractall(out)


def materialize(args):
    require(os.name == "nt","HOLD_WINDOWS_REQUIRED")
    require(re.fullmatch(r"[0-9a-f]{40}",args.source) and args.source != BASE_SOURCE,
            "HOLD_CANDIDATE_SOURCE")
    repo=Path(args.repo).absolute()
    replacement=subprocess.check_output(["git","-C",str(repo),"show",args.source+":"+GATEWAY])
    require(hashlib.sha256(replacement).hexdigest()==CANDIDATE_GATEWAY_SHA,"HOLD_CANDIDATE_SOURCE_PIN")
    # Origin ZIP remains untouched; only this fresh owned extraction is modified.
    out=Path(args.out).absolute()
    extract_verified(Path(args.base_zip).absolute(),out)
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(out/"docs/nexus-x10/genesis"))
    import portable_manifest as pm
    base=pm.verify(out)
    require(base["source"]==BASE_SOURCE and base["engine_archive_sha256"]==ARCHIVE_SHA
            and len(base["files"])==895 and base["files"][GATEWAY]["sha256"]==BASE_GATEWAY_SHA,
            "HOLD_CANDIDATE_BASE_MANIFEST")
    target=out/GATEWAY
    require(sha(target)==BASE_GATEWAY_SHA,"HOLD_CANDIDATE_BASE_GATEWAY")
    target.write_bytes(replacement)
    # Regenerate manifest only on the newly owned candidate; all other payloads
    # must be byte-identical to the independently verified original manifest.
    actual=pm.inventory(out)
    expected=dict(base["files"])
    expected[GATEWAY]={"bytes":len(replacement),"sha256":CANDIDATE_GATEWAY_SHA}
    require(actual==expected,"HOLD_CANDIDATE_PAYLOAD_DELTA")
    (out/"manifest.json").unlink()
    candidate=pm.write(out,args.source,base["python"],ARCHIVE_SHA)
    require(candidate["files"]==expected and candidate["model_included"] is False
            and candidate["source"]==args.source and pm.verify(out)==candidate,
            "HOLD_CANDIDATE_MANIFEST")
    result={"base_source":BASE_SOURCE,"base_zip_sha256":BASE_ZIP_SHA,"source":args.source,
            "gateway_sha256":CANDIDATE_GATEWAY_SHA,"manifest_sha256":sha(out/"manifest.json"),
            "files":len(candidate["files"]),"changed_payloads":[GATEWAY],
            "engine_archive_sha256":ARCHIVE_SHA,"model_included":False}
    evidence=Path(args.evidence).absolute()
    require(evidence.parent==out.parent and not evidence.exists(),"HOLD_CANDIDATE_EVIDENCE_PATH")
    with evidence.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,sort_keys=True,separators=(",",":"));f.write("\n")
    print("G211R_CANDIDATE " + json.dumps(result,sort_keys=True,separators=(",",":")),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("repo","source","base-zip","out","evidence"):
        p.add_argument("--"+name,required=True)
    materialize(p.parse_args())


if __name__=="__main__":
    try:main()
    except Exception as exc:
        # Fixed codes only, never raw filesystem or exception text.
        code=str(exc)
        print("G211R_CANDIDATE_HOLD "+(code if re.fullmatch(r"HOLD_[A-Z0-9_]{1,96}",code) else "HOLD_CANDIDATE_PREPARATION"),flush=True)
        raise SystemExit(2)
