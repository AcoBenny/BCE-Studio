"""Read-only external verification before any bundle import. No admission or launch."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys

SOURCE = "0ce24026382fe4aa0205f324b584a1f1bd06d406"
MANIFEST = "3a00784433353c7739584e7074234f0f837b851be8f93b8a773ad7ae546b7fc6"
ARCHIVE = "1210d24cd62458225181108ebd71fb80ae58765ff018ebd0865d6577dce6cd91"
COMMANDS = {f"{verb}_BCE_Genesis_Harness.cmd" for verb in ("Start", "Probe", "Stop")}


def check(condition):
    if not condition:
        raise ValueError("HOLD_DELIVERY")


def identity(s, directory=False):
    check(not getattr(s, "st_file_attributes", 0) & 1024 and s.st_ino != 0)
    if directory:
        check(stat.S_ISDIR(s.st_mode))
    else:
        check(stat.S_ISREG(s.st_mode) and s.st_nlink == 1)
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def read_checked(path, bound, expected, *, retain=False):
    before = identity(path.lstat())
    check(0 <= before[2] <= bound)
    with path.open("rb") as stream:
        check(identity(os.fstat(stream.fileno())) == before)
        h = hashlib.sha256()
        size = 0
        data = bytearray()
        while chunk := stream.read(1024**2):
            size += len(chunk)
            check(size <= before[2])
            h.update(chunk)
            if retain:
                data.extend(chunk)
        check(identity(os.fstat(stream.fileno())) == before)
    check(identity(path.lstat()) == before and size == before[2]
          and h.hexdigest() == expected)
    return data, before


def inventory(root, files):
    expected = set(files) | {"manifest.json"}
    dirs = {p.as_posix() for name in expected for p in PurePosixPath(name).parents if p.parts}
    pending = [root]
    found = {}
    while pending:
        parent = pending.pop()
        for child in parent.iterdir():
            key = child.relative_to(root).as_posix()
            check(key not in found and (key in dirs or key in expected))
            found[key] = identity(child.lstat(), key in dirs)
            if key in dirs:
                pending.append(child)
    check(found.keys() == expected | dirs)
    return found


def verify(root, source, digest):
    check(source == SOURCE and digest == MANIFEST)
    check(root.is_absolute() and ".." not in root.parts and not str(root).startswith(("//", "\\\\")))
    chain = [*reversed(root.parents), root]
    anchors = [identity(p.lstat(), True)[:2] for p in chain]
    raw, manifest_id = read_checked(root/"manifest.json", 4*1024**2, MANIFEST, retain=True)
    # The exact trusted byte digest precedes parsing, path traversal and imports.
    m = json.loads(raw)
    files = m["files"]
    check(m["source"] == SOURCE and m["experimental"] is True and m["model_included"] is False
          and m["python"] == "3.12.10" and m["engine_archive_sha256"] == ARCHIVE
          and len(files) == 897 and COMMANDS <= files.keys() and "runtime/python.exe" in files)
    before = inventory(root, files)
    check(before["manifest.json"] == manifest_id)
    for name, row in files.items():
        check(before[name][2] == row["bytes"] <= 128*1024**2)
        _, file_id = read_checked(root/name, row["bytes"], row["sha256"])
        check(file_id == before[name])
    check(inventory(root, files) == before and anchors == [identity(p.lstat(), True)[:2] for p in chain])
    return dict(manifest_sha256=MANIFEST, source=SOURCE, files=len(files), commands=len(COMMANDS),
                scope="EXTERNAL_INVENTORY_ONLY", runtime="NOT_RUN", portable_rc="HOLD")


if __name__ == "__main__":
    try:
        check(len(sys.argv) == 2)
        print(json.dumps(verify(Path(sys.argv[1]), SOURCE, MANIFEST), sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError):
        print("HOLD_DELIVERY")
        raise SystemExit(2)
