"""Offline Cloud packaging from a trusted checkout. No download, bundle import or upload."""
import argparse
import hashlib
import io
from pathlib import Path
import sys
import zipfile

HERE = Path(__file__).absolute().parent
sys.path.insert(0, str(HERE))
import g21_lookup_delivery as delivery

NAME = "BCE-Genesis-PortableCPU-44168f9-Windows-x64"
ZIP_SHA = "4254c77ab5fd09ef9415f7dbf1f6ae3d0381ae7693ec9dfaef1076db4b5f1d0b"
MANIFEST = "b682829864b695f628e0ee80753f06a2d72bc67b83524409b1cb759fa486ec53"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def package(base_zip, output):
    # Use the exact Windows materializer. Never zip an arbitrary deployment tree.
    files = delivery.prepare(base_zip)
    manifest = files["manifest.json"]
    delivery.check(len(files) == 902 and digest(manifest) == MANIFEST)
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as bundle:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 0
            info.external_attr = 32
            bundle.writestr(info, files[name])
    data = archive.getvalue()
    delivery.check(digest(data) == ZIP_SHA)
    with zipfile.ZipFile(archive) as bundle:
        delivery.check(bundle.namelist() == sorted(files))
        for name in files:
            delivery.check(bundle.read(name) == files[name])  # includes CRC verification

    items = {NAME + ".zip": data, "manifest.json": manifest,
             "PORTABLE-CPU-RO.md": (HERE.parents[1]/"docs/nexus-x10/PORTABLE-CPU-RO.md").read_bytes()}
    sums = "".join(f"{digest(blob)}  {name}\n" for name, blob in items.items())
    items["SHA256SUMS"] = sums.encode("ascii")
    # New private directory only. A partial write is a hold, never an overwrite.
    parents = delivery.old.parents(output)
    output.mkdir(mode=0o700, exist_ok=False)
    root = delivery.identity(output.lstat(), True)[:2]
    for name, blob in items.items():
        delivery.check(delivery.old.parents(output) == parents and
                       delivery.identity(output.lstat(), True)[:2] == root)
        with (output/name).open("xb") as stream:
            delivery.check(stream.write(blob) == len(blob))
    delivery.check({p.name for p in output.iterdir()} == set(items))
    for name, blob in items.items():
        delivery.read_checked(output/name, len(blob), digest(blob))
    delivery.check(delivery.old.parents(output) == parents and
                   delivery.identity(output.lstat(), True)[:2] == root)
    return sums


if __name__ == "__main__":
    cli = argparse.ArgumentParser(allow_abbrev=False)
    cli.add_argument("base_zip", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    try:
        delivery.check(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode)
        print(package(args.base_zip, args.output), end="")
    except Exception:
        print("HOLD_PACKAGE", file=sys.stderr)
        raise SystemExit(2)
