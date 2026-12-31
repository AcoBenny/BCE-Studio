"""Offline materialization and external inventory verification. Never run bundle code."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g21_1r_candidate as origin
from g21_cpu_delivery import COMMANDS, check, identity, inventory, read_checked

SOURCE = "20b8f4e5164a3791da614c9b0a9318e1d4087320"
BASE_MANIFEST = "b9ae3df9513a3ca1c0bdf4208e2ee6dad8671f4254d7c3aa5d4dfecc290e16fe"
MANIFEST = "54f647a6cb33c8818b0dd34a41f76f3616dfdac639c99cd80840de3a4f96dbaa"
PINS = {
    "g21_policy_store":origin.POLICY_SHA,
    "g21_portable_controller":"7582c3a97d3f6b1ce0a9b39d53b137fa50071463168783a17dcad54d0e6afec5",
    "g21_portable_lifecycle":"5864a9dac00d9d2f7162c684513fda3a7785b9e4b568a5f5165579bf31226bed",
    "g21_portable_scope":"41f03c74bd6d9687b15555bf1a04633f14d24533ff39b8ae1a9f0e5fbe1917f2",
    "g21_portable_service":"c93d9647bcf9b33fa28e9e7058d7c6343a9e0a5edcf8b9d9c4523d9b26b1f809",
    "g21_portable_store":"058f6db338603455b478fc6c874a1f8d5fb82a58aa3208786fcc2e9c946a8372",
}
MODULES = "docs/nexus-x10/genesis/"
README = b"""BCE Genesis Portable CPU, experimental Windows x64 only.
Unqualified. No model included. No automatic download, update or policy promotion.
Before any command verify the independent manifest and full inventory from trusted
external tooling. Do not execute a modified package. Never share owner or API files.
Reserved for authorized qualification. Start accepts --rapid and a quoted local GGUF.
Probe takes the private session.json path. Stop takes the separate owner.json path.
Use only these three launchers. Legacy scripts are inert dependencies outside this contract.
Only local Rapid cold CPU on the same verified SSD as private LocalAppData is eligible.
Retained reports stop at 32. On refusal or residue preserve state and stop.
Do not reset permissions, delete unknown files or reuse old credentials.
See the independently verified PORTABLE-CPU.md in the development repository.
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source(path, expected):
    data = subprocess.check_output(["git","-C",str(HERE.parents[1]),"show",SOURCE+":"+path])
    check(sha(data) == expected)
    compile(data, path, "exec")
    return data


def prepare(archive):
    raw, _ = read_checked(archive, 40916003, origin.BASE_ZIP_SHA, retain=True)
    check(len(raw) == 40916003)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = z.namelist()
        check(len(names) == len(set(n.casefold() for n in names)) == 896)
        check(z.testzip() is None)
        base = z.read("manifest.json")
        check(sha(base) == BASE_MANIFEST)
        m = json.loads(base)
        files = m["files"]
        check(m["source"] == origin.BASE_SOURCE and m["engine_archive_sha256"] == origin.ARCHIVE_SHA
              and files[origin.GATEWAY]["sha256"] == origin.BASE_GATEWAY_SHA
              and len(files) == 895 and set(names) == set(files) | {"manifest.json"})
        payload = {}
        for name, row in files.items():
            data = z.read(name)
            check(row == dict(bytes=len(data),sha256=sha(data)))
            payload[name] = data
    payload[origin.GATEWAY] = source(origin.GATEWAY, origin.CANDIDATE_GATEWAY_SHA)
    for module, pin in PINS.items():
        name = MODULES+module+".py"
        check(name not in files)
        payload[name] = source(".github/genesis/"+module+".py", pin)
    for cmd in COMMANDS:
        check(payload[cmd].count(b"portable_harness.py") == 1)
        payload[cmd] = payload[cmd].replace(b"portable_harness.py", b"g21_portable_service.py")
    payload["README.md"] = README
    current = {name:dict(bytes=len(data),sha256=sha(data)) for name,data in payload.items()}
    check({n for n in files if files[n] != current[n]} == COMMANDS | {"README.md",origin.GATEWAY})
    check(len(current) == 901)
    m.update(files=current, source=SOURCE)
    payload["manifest.json"] = (json.dumps(m, sort_keys=True, indent=2)+"\n").encode()
    return payload


def parents(root):
    check(root.is_absolute() and ".." not in root.parts and not str(root).startswith(("//",chr(92)*2)))
    return {p:identity(p.lstat(),True)[:2] for p in reversed(root.parents)}


def verify(root):
    anchors = parents(root)
    directory = identity(root.lstat(),True)[:2]
    raw, mid = read_checked(root/"manifest.json", 4*1024**2, MANIFEST, retain=True)
    m = json.loads(raw)
    files = m["files"]
    check(m["source"] == SOURCE and m["model_included"] is False and m["experimental"] is True
          and m["python"] == "3.12.10" and m["engine_archive_sha256"] == origin.ARCHIVE_SHA
          and len(files) == 901 and COMMANDS <= files.keys() and "runtime/python.exe" in files
          and files[origin.GATEWAY]["sha256"] == origin.CANDIDATE_GATEWAY_SHA
          and all(files[MODULES+n+".py"]["sha256"] == pin for n,pin in PINS.items()))
    before = inventory(root, files)
    check(before["manifest.json"] == mid)
    for name,row in files.items():
        check(before[name][2] == row["bytes"] <= 128*1024**2)
        _, actual = read_checked(root/name, row["bytes"], row["sha256"])
        check(actual == before[name])
    check(inventory(root, files) == before and parents(root) == anchors
          and identity(root.lstat(), True)[:2] == directory)
    return dict(schema="BCE-PORTABLE-CPU-INVENTORY-1", source=SOURCE, manifest_sha256=MANIFEST,
                payloads=len(files), unchanged=890, changed=sorted(COMMANDS | {"README.md",origin.GATEWAY}),
                added=sorted(MODULES+n+".py" for n in PINS), external_inventory="MATCH",
                engine_archive_sha256=origin.ARCHIVE_SHA, model_included=False, windows="NOT_RUN",
                rc="HOLD", stable="HOLD")


def build(archive, root):
    anchors = parents(root)
    payload = prepare(archive)
    check(sha(payload["manifest.json"]) == MANIFEST and parents(root) == anchors)
    root.mkdir(mode=0o700, exist_ok=False)
    created = {root:identity(root.lstat(), True)[:2]}
    for name,data in payload.items():
        target = root/name
        # The trusted manifest is written last. No extraction over existing files.
        for folder in reversed(target.parents):
            if folder == root or root in folder.parents:
                if folder not in created:
                    folder.mkdir(mode=0o700, exist_ok=False)
                    created[folder] = identity(folder.lstat(),True)[:2]
                check(identity(folder.lstat(),True)[:2] == created[folder])
        with target.open("xb") as f:
            check(f.write(data) == len(data))
    check(parents(root) == anchors and identity(root.lstat(),True)[:2] == created[root])
    return dict(verify(root), base_zip_sha256=origin.BASE_ZIP_SHA, base_crc_members=896,
                base_manifest_sha256=BASE_MANIFEST, base_source=origin.BASE_SOURCE)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(allow_abbrev=False)
    cli.add_argument("root",type=Path)
    cli.add_argument("--base-zip",type=Path)
    args = cli.parse_args()
    try:
        result = build(args.base_zip,args.root) if args.base_zip else verify(args.root)
        print(json.dumps(result,sort_keys=True,indent=2))
    except Exception:
        print("HOLD_PORTABLE_DELIVERY",file=sys.stderr)
        raise SystemExit(2)
