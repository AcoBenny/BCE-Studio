#!/usr/bin/env python3
"""Verify versioned BCE evidence; never execute archived code or deserialize weights."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile


def digest(b):
    return hashlib.sha256(b).hexdigest()


def git_blob(b):
    return hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()


def checked_bytes(root, path, item):
    target = (root / path).resolve()
    if not target.is_relative_to(root.resolve()) or not target.is_file():
        raise ValueError(f"missing or out-of-root file: {path}")
    b = target.read_bytes()
    if len(b) != item["bytes"] or digest(b) != item["sha256"] or git_blob(b) != item["git_blob"]:
        raise ValueError(f"size/SHA-256/Git blob mismatch: {path}")
    return b


def check_zip(b, members, label):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        names = [i.filename for i in z.infolist() if not i.is_dir()]
        if z.testzip() is not None or len(names) != len(set(names)) or set(names) != set(members):
            raise ValueError(f"CRC/member-set mismatch: {label}")
        for n in names:
            v = z.read(n)
            if len(v) != members[n]["bytes"] or digest(v) != members[n]["sha256"]:
                raise ValueError(f"member mismatch: {label}:{n}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--restore", type=Path, help="optionally reconstruct original owner ZIPs")
    parser.add_argument("--archives-only", action="store_true", help="skip pre-existing individual Git source/receipt files")
    args = parser.parse_args()
    root = args.root.resolve()
    here = root / "research/bce-executable-memory/converter-evidence"
    manifest = json.loads((here / "MANIFEST.json").read_text(encoding="utf-8"))
    seen = set()
    for e in manifest["existing_source_archives"] + manifest["owner_archives_inventory"]:
        if e["retention"] == "exact_binary_parts":
            b = b"".join(checked_bytes(root, part["path"], part) for part in e["parts"])
            if len(b) != e["bytes"] or digest(b) != e["sha256"] or git_blob(b) != e["git_blob"]:
                raise ValueError(f"reassembly mismatch: {e['name']}")
        else:
            b = checked_bytes(root, e["repository_path"], e)
        if e["sha256"] not in seen:
            check_zip(b, e["members"], e["name"])
            seen.add(e["sha256"])
        if args.restore and e in manifest["owner_archives_inventory"]:
            args.restore.mkdir(parents=True, exist_ok=True)
            out = args.restore / e["name"]
            if out.exists():
                if out.read_bytes() != b:
                    raise ValueError(f"refusing to overwrite different bytes: {out}")
            else:
                with out.open("xb") as f:
                    f.write(b)
    log = manifest["actions_decoded_logs"]
    check_zip(checked_bytes(root, log["path"], log), log["members"], log["path"])
    count = 0
    if not args.archives_only:
        for x in manifest["existing_individual_files"]:
            p = (root / x["path"]).resolve()
            if not p.is_relative_to(root) or not p.is_file():
                raise ValueError(f"missing existing source/receipt {x['path']}")
            b = p.read_bytes()
            if len(b) != x["size"] or git_blob(b) != x["sha"]:
                raise ValueError(f"existing Git source/receipt mismatch: {x['path']}")
            count += 1
    print(f"PASS {len(seen)} distinct historical archives + {len(log['members'])} decoded job logs; {count} pre-existing Git source/receipt entries verified.")
    if args.restore:
        print(f"Restored {len(manifest['owner_archives_inventory'])} exact owner ZIPs to {args.restore}")


if __name__ == "__main__":
    main()
