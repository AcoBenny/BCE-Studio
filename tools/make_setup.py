"""Build the deliverable package: payload ZIP + 64-byte footer, optionally
appended to the native Windows setup executable.

Container layout (identical on every platform):

    [ setup.exe bytes (optional) ][ payload zip (stored) ][ 64-byte footer ]

Footer: magic "BCEPKG01" | container version | flags | zip offset | zip length |
sha256 of the payload ZIP.
"""
import argparse
import hashlib
import json
import struct
import sys
import zipfile
from pathlib import Path

MAGIC = b"BCEPKG01"
CONTAINER_VERSION = 1
FIXED_TIME = (2026, 1, 1, 0, 0, 0)


def need(ok, message):
    if not ok:
        raise SystemExit("PACKAGE HOLD: " + message)


def build_payload_zip(payload, out_path):
    files = sorted(p for p in payload.rglob("*") if p.is_file())
    need(files, "payload is empty")
    need(any(p.name == "manifest.bce" for p in files), "payload manifest missing")
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_STORED) as archive:
        for path in files:
            rel = path.relative_to(payload).as_posix()
            need(" " not in rel, "payload path contains a space: " + rel)
            info = zipfile.ZipInfo(rel, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = 3
            info.external_attr = (0o100644 & 0xFFFF) << 16
            archive.writestr(info, path.read_bytes())
    return out_path


def container(zip_path, setup_exe, out_path):
    raw = zip_path.read_bytes()
    digest = hashlib.sha256(raw).digest()
    prefix = setup_exe.read_bytes() if setup_exe is not None else b""
    footer = MAGIC + struct.pack("<II", CONTAINER_VERSION, 0) + \
        struct.pack("<QQ", len(prefix), len(raw)) + digest
    need(len(footer) == 64, "footer must be 64 bytes")
    with out_path.open("wb") as out:
        if setup_exe is not None:
            need(prefix[:2] == b"MZ", "setup executable is not a PE image")
            out.write(prefix)
        out.write(raw)
        out.write(footer)
    return hashlib.sha256(out_path.read_bytes()).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--payload", type=Path, required=True)
    parser.add_argument("--setup", type=Path, help="native setup executable to embed the payload into")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--zip-out", type=Path)
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args(argv)
    need(not args.out.exists(), "output already exists: %s" % args.out)
    zip_path = args.zip_out or args.out.with_suffix(".payload.zip")
    need(not zip_path.exists() or args.zip_out is None, "payload zip already exists")
    build_payload_zip(args.payload, zip_path)
    digest = container(zip_path, args.setup, args.out)
    receipt = {
        "artifact": args.out.name,
        "sha256": digest,
        "bytes": args.out.stat().st_size,
        "payload_zip_sha256": hashlib.sha256(zip_path.read_bytes()).hexdigest(),
        "payload_files": len([p for p in args.payload.rglob("*") if p.is_file()]),
        "setup_template": args.setup.name if args.setup else None,
        "setup_template_sha256": hashlib.sha256(args.setup.read_bytes()).hexdigest() if args.setup else None,
    }
    if args.receipt:
        args.receipt.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    print(json.dumps(receipt, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
