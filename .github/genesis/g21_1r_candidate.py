"""Materialize the pinned gateway and optional experimental policy adapter on fresh G16.9R custody."""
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


POLICY_SOURCE = ".github/genesis/g21_policy_store.py"
POLICY = "docs/nexus-x10/genesis/g21_policy_store.py"
POLICY_SHA = "ed3786ac96130ab438b48f66b809f89e5edffdc9bf563e75257cc3e00bfd353c"
POLICY_GATEWAY_SHA = "138648a305247ea4e299e2324085257ca211a40217246970c0a5dcd7c7e06386"
BINDING = b"from g21_policy_store import scoped_controller\nController = scoped_controller(Controller)\n"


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


def policy_identity(bundle, source, manifest_sha):
    import portable_manifest as pm
    m = pm.verify(bundle)
    require(re.fullmatch(r"[a-f0-9]{40}", source) and source != BASE_SOURCE and m["source"] == source
            and sha(bundle/"manifest.json") == manifest_sha and len(m["files"]) == 896
            and m["engine_archive_sha256"] == ARCHIVE_SHA and m["model_included"] is False
            and m["files"][GATEWAY]["sha256"] == POLICY_GATEWAY_SHA
            and m["files"][POLICY]["sha256"] == POLICY_SHA, "HOLD_POLICY_MANIFEST")
    return m


def materialize(args):
    require(os.name == "nt","HOLD_WINDOWS_REQUIRED")
    return prepare_inventory(args)


def prepare_inventory(args):
    require(re.fullmatch(r"[0-9a-f]{40}",args.source) and args.source != BASE_SOURCE,
            "HOLD_CANDIDATE_SOURCE")
    repo=Path(args.repo).absolute()
    replacement=subprocess.check_output(["git","-C",str(repo),"show",args.source+":"+GATEWAY])
    require(hashlib.sha256(replacement).hexdigest()==CANDIDATE_GATEWAY_SHA,"HOLD_CANDIDATE_SOURCE_PIN")
    payloads = {GATEWAY:replacement}
    if args.policy:
        adapter = subprocess.check_output(["git","-C",str(repo),"show",args.source+":"+POLICY_SOURCE])
        require(hashlib.sha256(adapter).hexdigest() == POLICY_SHA, "HOLD_POLICY_PIN")
        marker = b"if __name__=='__main__':raise SystemExit(main())"
        require(replacement.count(marker) == 1, "HOLD_GATEWAY_SHAPE")
        payloads[GATEWAY] = replacement.replace(marker, BINDING + marker)
        require(hashlib.sha256(payloads[GATEWAY]).hexdigest() == POLICY_GATEWAY_SHA, "HOLD_POLICY_GATEWAY")
        payloads[POLICY] = adapter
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
    target.write_bytes(payloads[GATEWAY])
    if args.policy:
        with (out/POLICY).open("xb") as f:
            f.write(payloads[POLICY])
    # Regenerate manifest only on the newly owned candidate; all other payloads
    # must be byte-identical to the independently verified original manifest.
    actual=pm.inventory(out)
    expected=dict(base["files"])
    for key, raw in payloads.items():
        expected[key] = {"bytes":len(raw), "sha256":hashlib.sha256(raw).hexdigest()}
    require(actual==expected,"HOLD_CANDIDATE_PAYLOAD_DELTA")
    (out/"manifest.json").unlink()
    candidate=pm.write(out,args.source,base["python"],ARCHIVE_SHA)
    require(candidate["files"]==expected and candidate["model_included"] is False
            and candidate["source"]==args.source and pm.verify(out)==candidate,
            "HOLD_CANDIDATE_MANIFEST")
    result={"base_source":BASE_SOURCE,"base_zip_sha256":BASE_ZIP_SHA,"source":args.source,
            "gateway_sha256":expected[GATEWAY]["sha256"],"manifest_sha256":sha(out/"manifest.json"),
            "files":len(candidate["files"]),"changed_payloads":list(payloads),
            "engine_archive_sha256":ARCHIVE_SHA,"model_included":False}
    if args.policy:
        require(policy_identity(out, args.source, result["manifest_sha256"]) == candidate, "HOLD_POLICY_RECHECK")
        result["policy_sha256"] = POLICY_SHA
    evidence=Path(args.evidence).absolute()
    require(evidence.parent==out.parent and not evidence.exists(),"HOLD_CANDIDATE_EVIDENCE_PATH")
    with evidence.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,sort_keys=True,separators=(",",":"));f.write("\n")
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("repo","source","base-zip","out","evidence"):
        p.add_argument("--"+name,required=True)
    p.add_argument("--policy", action="store_true")
    result = materialize(p.parse_args())
    print("G211R_CANDIDATE " + json.dumps(result,sort_keys=True,separators=(",",":")),flush=True)


if __name__=="__main__":
    try:main()
    except Exception as exc:
        # Fixed codes only, never raw filesystem or exception text.
        code=str(exc)
        print("G211R_CANDIDATE_HOLD "+(code if re.fullmatch(r"HOLD_[A-Z0-9_]{1,96}",code) else "HOLD_CANDIDATE_PREPARATION"),flush=True)
        raise SystemExit(2)
