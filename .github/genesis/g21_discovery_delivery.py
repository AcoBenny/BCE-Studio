"""Portable CPU system Storage derivative. No Windows execution or supply."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from types import FunctionType

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g21_discovery_delta as recipe
from g21_rc_delivery import check, delta, identity, inventory, old, read_checked

SOURCE = "d401b556cfc27c9e157309931746e8d74de8afa1"
MANIFEST = "bbe6df078fa8df57080c25767b618f380664d78748330fef679e275935d0c501"
RECIPE = "ea6b7643eac0af9d8ce65622f6e259b3725ca09bc5ad84ed86cf1f5fe0c97ec0"


def prepare(archive):
    raw = subprocess.check_output(["git","--no-replace-objects","-C",str(HERE.parents[1]),
                                   "show",SOURCE+":.github/genesis/g21_discovery_delta.py"],
                                  timeout=20, stderr=subprocess.DEVNULL)
    check(old.sha(raw) == RECIPE and raw == Path(recipe.__file__).read_bytes())
    payload = recipe.derive(recipe.parent.prepare(archive), SOURCE)
    check(old.sha(payload["manifest.json"]) == MANIFEST)
    return payload


def verify(root):
    # Reuse every RC tree and digest check, with this derivative's two fixed pins.
    verifier = recipe.parent.verify
    bound = FunctionType(verifier.__code__,dict(verifier.__globals__,SOURCE=SOURCE,MANIFEST=MANIFEST))
    result = bound(root)
    result.update(schema="BCE-PORTABLE-CPU-DISCOVERY-1", parent_manifest_sha256=recipe.parent.MANIFEST,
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
        print("HOLD_DISCOVERY_DELIVERY",file=sys.stderr)
        raise SystemExit(2)
