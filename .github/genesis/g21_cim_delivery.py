"""Portable CPU typed CIM derivative. No Windows execution or supply."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from types import FunctionType

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g21_cim_delta as recipe
from g21_rc_delivery import check, delta, identity, inventory, old, read_checked

SOURCE = "5e648ea07d21e35fad7f79f0be2760d8520ab21b"
MANIFEST = "89d22955ce1bda818f11f8febb7e1757d6cffa491b4869515d16d82eebbc313a"
RECIPE = "ab0d5fc2808513cee69551032e8b223ea1c7304ce84e42a0b8ea1d44acfed019"


def prepare(archive):
    raw = subprocess.check_output(["git","--no-replace-objects","-C",str(HERE.parents[1]),
                                   "show",SOURCE+":.github/genesis/g21_cim_delta.py"],
                                  timeout=20, stderr=subprocess.DEVNULL)
    check(old.sha(raw) == RECIPE and raw == Path(recipe.__file__).read_bytes())
    payload = recipe.derive(recipe.parent.prepare(archive), SOURCE)
    check(old.sha(payload["manifest.json"]) == MANIFEST)
    return payload


def verify(root):
    # Reuse every RC tree and digest check, with this derivative's two fixed pins.
    from g21_rc_delivery import verify as verifier
    bound = FunctionType(verifier.__code__,dict(verifier.__globals__,SOURCE=SOURCE,MANIFEST=MANIFEST))
    result = bound(root)
    result.update(schema="BCE-PORTABLE-CPU-CIM-1", parent_manifest_sha256=recipe.parent.MANIFEST,
                  unchanged_from_parent=901-len(recipe.CHANGED), changed_from_parent=sorted(recipe.CHANGED),
                  added=[], omitted=[], storage_timeout_seconds=30, recipe_sha256=RECIPE)
    return result


def build(archive, root):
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
        print("HOLD_CIM_DELIVERY",file=sys.stderr)
        raise SystemExit(2)
