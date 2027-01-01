"""Trusted checkout only. Offline RC preparation. No package imports or execution."""
import argparse
import hashlib
import os
import json
from pathlib import Path
import subprocess
import sys
from types import FunctionType

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import g21_rc_derivation as delta
from g21_rc_derivation import old
from g21_cpu_delivery import check, identity, inventory, read_checked as original_read

SOURCE = "d24d51cb733d600d963902844037b94882ad5374"
MANIFEST = "d906c95e101053057e434f90205adad44d617145b86c69970954553af4fc4743"
MODEL_GUARD = "ed2d37a36fb611c28c909886e249d39c3758311c5acd68b7baa23e83d90e3d32"
DERIVE = "a74671d2680ba86c710174e9d3ccc94cacbd81d88663291ace1a9760dfdec404"


def windows_read(path, bound, expected, *, retain=False):
    """Match Windows birth time across views. Check both ctimes for drift independently."""
    def sample(info):
        # Keep the original tuple (including ctime) in inventory and custody seals.
        row = identity(info)
        birth = info.st_birthtime_ns
        check(type(birth) is int and birth > 0)
        return row, birth

    named = sample(path.lstat())
    before, birth = named
    check(0 <= before[2] <= bound)
    digest = hashlib.sha256()
    data = bytearray()
    size = 0
    with path.open("rb") as stream:
        opened = sample(os.fstat(stream.fileno()))
        check(opened[0][:4] == before[:4] and opened[1] == birth)
        check(sample(path.lstat()) == named)
        while chunk := stream.read(1024**2):
            size += len(chunk)
            check(size <= before[2])
            digest.update(chunk)
            if retain:
                data.extend(chunk)
        check(sample(os.fstat(stream.fileno())) == opened)
        check(sample(path.lstat()) == named)
    check(sample(path.lstat()) == named and size == before[2] and digest.hexdigest() == expected)
    return data, before


read_checked = windows_read if os.name == "nt" else original_read


def prepare(archive):
    guard = subprocess.check_output(["git","-C",str(HERE.parents[1]),"show",
                                     SOURCE+":.github/genesis/g21_rc_model.py"])
    check(old.sha(guard) == MODEL_GUARD and old.sha(Path(delta.__file__).read_bytes()) == DERIVE)
    # Bind the same verified reader for the parent ZIP without changing historical modules.
    parent = FunctionType(old.prepare.__code__,dict(vars(old),read_checked=read_checked))
    payload = delta.derive(parent(archive),guard,SOURCE)
    check(old.sha(payload["manifest.json"]) == MANIFEST)
    return payload


def verify(root):
    parents = old.parents(root)
    top = identity(root.lstat(),True)[:2]
    raw, manifest_id = read_checked(root/"manifest.json",4*1024**2,MANIFEST,retain=True)
    m = json.loads(raw)
    files = m["files"]
    check(m["source"] == SOURCE and m["model_included"] is False and m["experimental"] is True
          and m["python"] == "3.12.10" and m["engine_archive_sha256"] == old.origin.ARCHIVE_SHA
          and len(files) == 901 and files[delta.ADDED]["sha256"] == MODEL_GUARD
          and delta.REMOVED not in files and {k for k in files if k.endswith(".cmd")} == old.COMMANDS)
    rows = inventory(root, files)
    check(rows["manifest.json"] == manifest_id)
    for name,row in files.items():
        check(rows[name][2] == row["bytes"] <= 128*1024**2)
        _, obj = read_checked(root/name, row["bytes"], row["sha256"])
        check(obj == rows[name])
    check(inventory(root,files) == rows and old.parents(root) == parents
          and identity(root.lstat(),True)[:2] == top)
    return dict(schema="BCE-PORTABLE-CPU-RC-PREP-1",source=SOURCE,manifest_sha256=MANIFEST,
                parent_manifest_sha256=old.MANIFEST, payloads=len(files), unchanged_from_parent=895,
                changed_from_parent=sorted(delta.CHANGED), added=delta.ADDED, omitted=delta.REMOVED,
                engine_archive_sha256=old.origin.ARCHIVE_SHA, model_included=False,
                external_inventory="MATCH", windows="NOT_RUN", rc="HOLD", stable="HOLD")


def build(archive,root):
    # Reuse the exclusive writer. The parent recipe and verifier retain their own pins.
    writer = FunctionType(old.build.__code__,dict(vars(old),MANIFEST=MANIFEST,
                                                  prepare=prepare,verify=verify))
    return writer(archive,root)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(allow_abbrev=False)
    cli.add_argument("root",type=Path)
    cli.add_argument("--base-zip",type=Path)
    args = cli.parse_args()
    try:
        result = build(args.base_zip,args.root) if args.base_zip else verify(args.root)
        print(json.dumps(result,sort_keys=True,indent=2))
    except Exception:
        print("HOLD_RC_DELIVERY",file=sys.stderr)
        raise SystemExit(2)
