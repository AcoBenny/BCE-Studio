"""Install only the digest-pinned NumPy wheel in BCE's fresh private CPython.

No pip resolver, entry-point generation, PATH changes or network. The preview
requires NumPy's importable modules and native libraries, not its CLI tools.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import sysconfig
import zipfile

MAX_EXPANDED = 256 * 1024 * 1024
MAX_FILES = 20000
SAFE = re.compile(r"^[A-Za-z0-9._+ -]+$")
RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1,10)), *(f"LPT{i}" for i in range(1,10))}

def plain(path):
    for p in (path, *path.parents):
        try:
            s = p.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(s.st_mode) or getattr(s, "st_file_attributes", 0) & 0x400:
            raise ValueError("linked install path refused")

def parts(name):
    result = name.rstrip("/").split("/")
    if any(not SAFE.fullmatch(p) or p in (".", "..") or p.endswith((".", " "))
           or p.split(".")[0].upper() in RESERVED for p in result):
        raise ValueError("unsafe wheel member")
    return result

def unpack(wheel, target, version, expected_hash):
    """Validated wheel extraction into a fresh private site-packages directory."""
    plain(wheel)
    plain(target)
    with wheel.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected_hash:
            raise ValueError("NumPy wheel SHA256 mismatch")
        f.seek(0)
        with zipfile.ZipFile(f) as z:
            infos = z.infolist()
            if len(infos) > MAX_FILES or sum(i.file_size for i in infos) > MAX_EXPANDED:
                raise ValueError("NumPy wheel expansion bound")
            dist = f"numpy-{version}.dist-info"
            roots = {"numpy", "numpy.libs", dist}
            seen = set()
            planned = []
            for i in infos:
                rel = parts(i.filename)
                mode = (i.external_attr >> 16) & 0o170000
                if mode not in (0, stat.S_IFREG, stat.S_IFDIR) or i.flag_bits & 1:
                    raise ValueError("unsupported wheel member type")
                if rel[0] not in roots:
                    raise ValueError("unexpected NumPy wheel layout")
                key = "/".join(rel).casefold()
                if key in seen:
                    raise ValueError("duplicate wheel member")
                seen.add(key)
                dest = target.joinpath(*rel)
                plain(dest)
                if dest.exists() and not (i.is_dir() and dest.is_dir()):
                    raise FileExistsError("private NumPy destination already exists")
                planned.append((i, dest))
            wheel_meta = z.read(dist + "/WHEEL").decode("utf-8")
            metadata = z.read(dist + "/METADATA").decode("utf-8")
            if "Tag: cp312-cp312-win_amd64" not in wheel_meta.splitlines():
                raise ValueError("NumPy Windows wheel tag mismatch")
            if f"Version: {version}" not in metadata.splitlines() or "Name: numpy" not in metadata.splitlines():
                raise ValueError("NumPy wheel metadata mismatch")
            for i, dest in planned:
                if i.is_dir():
                    dest.mkdir(parents=True, exist_ok=True)
                else:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    plain(dest)
                    with z.open(i) as src, dest.open("xb") as out:
                        while block := src.read(1024 * 1024):
                            out.write(block)
    print("Pinned NumPy wheel extracted to private site-packages", flush=True)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--wheel", type=Path, required=True)
    p.add_argument("--private-python", type=Path, required=True)
    p.add_argument("--lock", type=Path, required=True)
    args = p.parse_args()
    lock = json.loads(args.lock.read_text(encoding="utf-8-sig"))
    root = args.private_python.absolute()
    plain(root)
    if (sys.platform != "win32" or sys.version.split()[0] != lock["python_version"]
            or struct.calcsize("P") != 8 or Path(sys.executable).absolute() != root / "python.exe"
            or Path(sys.base_prefix).absolute() != root or sys.prefix != sys.base_prefix):
        raise ValueError("wrong private Windows CPython interpreter")
    target = Path(sysconfig.get_path("platlib")).absolute()
    if target != root / "Lib" / "site-packages" or not target.is_dir():
        raise ValueError("wrong private site-packages")
    if args.wheel.name != lock["numpy_wheel"]:
        raise ValueError("wrong NumPy wheel filename")
    unpack(args.wheel, target, lock["numpy_version"], lock["numpy_sha256"])

if __name__ == "__main__":
    main()
