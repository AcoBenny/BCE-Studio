"""Assemble the BCE Studio payload from pinned research sources.

The payload is a self-contained directory:

    app/            exact Python modules + launcher (+ engine.exe when supplied)
    runtime/        embedded CPython (Windows embeddable, official archive)
    manifest.bce    integrity inventory (sha256 + size per file)
    PROVENANCE.json pins of every source input
    THIRD_PARTY_NOTICES.txt
    LICENSE.txt     application notice (no public license grant)

Nothing here rewrites a frozen research file: sources are copied byte for byte
after their SHA-256 matches app/pins.json, and the only transformations are the
documented theme injections already used by BCE-023.
"""
import argparse
import hashlib
import json
import shutil
import struct
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESEARCH = ROOT / "research" / "bce-executable-memory"
PINS = ROOT / "app" / "pins.json"
LAUNCHER = ROOT / "app" / "launcher" / "launch.py"
MANIFEST = "manifest.bce"
MANIFEST_MAGIC = "BCEPKG1"


def need(ok, message):
    if not ok:
        raise SystemExit("BUILD HOLD: " + message)


def sha256_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def sha256_file(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def pe64(path):
    with path.open("rb") as handle:
        head = handle.read(64)
        need(len(head) == 64 and head[:2] == b"MZ", "%s is not a PE executable" % path)
        offset = struct.unpack_from("<I", head, 60)[0]
        need(64 <= offset <= 1048576, "%s: bad PE header offset" % path)
        handle.seek(offset)
        need(handle.read(6) == b"PE\x00\x00d\x86", "%s is not a Windows x64 PE" % path)


def stage_app(payload, engine, version):
    pins = json.loads(PINS.read_text())
    app = payload / "app"
    app.mkdir()
    theme = {}
    for name in sorted(pins):
        source = RESEARCH / name
        need(source.is_file(), "missing pinned source " + name)
        raw = source.read_bytes()
        need(sha256_bytes(raw) == pins[name]["sha256"], "pin mismatch " + name)
        theme[name] = raw
    theme_js = theme.pop("BCE-023/theme.js")
    theme_css = theme.pop("BCE-023/theme.css")
    for name, raw in theme.items():
        target = app / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.suffix == ".js":
            raw = raw + b"\n" + theme_js
        if name == "BCE-017/studio.css":
            raw = raw + theme_css
        target.write_bytes(raw)
    for html in app.glob("BCE-*/*.html"):
        need(html.stat().st_size > 0, "empty html " + html.name)
    shutil.copyfile(LAUNCHER, app / "launch.py")
    if engine is not None:
        pe64(engine)
        shutil.copyfile(engine, app / ("engine.exe" if engine.suffix.lower() == ".exe" else "engine.exe"))
    return pins


def stage_runtime(payload, runtime_dir, runtime_zip, runtime_sha256, allow_native_mismatch):
    runtime = payload / "runtime"
    if runtime_zip is not None:
        need(sha256_file(runtime_zip) == runtime_sha256, "runtime ZIP SHA-256 mismatch")
        runtime.mkdir()
        with zipfile.ZipFile(runtime_zip) as archive:
            names = archive.namelist()
            need(len(names) == len({n.lower() for n in names}), "runtime ZIP duplicate names")
            for info in archive.infolist():
                name = info.filename
                need(name and not info.is_dir(), "runtime ZIP directories are not expected")
                need(all(c.isascii() and (c.isalnum() or c in "._-") for c in name),
                     "runtime ZIP path characters: " + name)
                target = runtime / name
                need(not target.exists(), "runtime ZIP duplicate " + name)
                with archive.open(info) as src, target.open("xb") as out:
                    shutil.copyfileobj(src, out)
        need(sha256_file(runtime / "python.exe") is not None, "runtime python.exe missing")
        if not allow_native_mismatch:
            pe64(runtime / "python.exe")
    else:
        need(runtime_dir is not None, "supply --runtime-zip or --runtime-dir")
        shutil.copytree(runtime_dir, runtime)
    return runtime


def write_manifest(payload, version):
    rows = []
    for path in sorted(payload.rglob("*")):
        if path.is_dir():
            continue
        rel = path.relative_to(payload).as_posix()
        if rel == MANIFEST:
            continue
        need(" " not in rel, "payload path contains a space: " + rel)
        rows.append((rel, path.stat().st_size, sha256_file(path)))
    lines = ["%s %s %d" % (MANIFEST_MAGIC, version, len(rows))]
    lines.extend("%s %d %s" % (digest, size, rel) for rel, size, digest in rows)
    (payload / MANIFEST).write_text("\n".join(lines) + "\n", encoding="ascii")
    return len(rows)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--version", default="1.0.0")
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--runtime-zip", type=Path)
    parser.add_argument("--runtime-sha256")
    parser.add_argument("--runtime-dir", type=Path)
    parser.add_argument("--allow-native-mismatch", action="store_true",
                        help="development only: accept a non-Windows runtime tree")
    parser.add_argument("--notices", type=Path)
    args = parser.parse_args(argv)

    need(not args.out.exists(), "output directory already exists: %s" % args.out)
    args.out.mkdir(parents=True)
    pins = stage_app(args.out, args.engine, args.version)
    stage_runtime(args.out, args.runtime_dir, args.runtime_zip, args.runtime_sha256,
                  args.allow_native_mismatch)
    if args.engine is not None:
        # The official interpreter archive carries the Microsoft VC runtime. If the
        # engine was linked dynamically it needs the same DLLs next to itself, so
        # copy them into app/ (the engine's own directory) without renaming.
        for candidate in sorted((args.out / "runtime").glob("vcruntime140*.dll")):
            shutil.copyfile(candidate, args.out / "app" / candidate.name)
    if args.notices is not None:
        shutil.copyfile(args.notices, args.out / "THIRD_PARTY_NOTICES.txt")
    else:
        (args.out / "THIRD_PARTY_NOTICES.txt").write_text(
            (ROOT / "app" / "NOTICES.txt").read_text(encoding="utf-8"), encoding="utf-8")
    shutil.copyfile(ROOT / "app" / "LICENSE.txt", args.out / "LICENSE.txt")
    provenance = {
        "product": "BCE Studio",
        "version": args.version,
        "engine": "Rust native" if args.engine else "Python reference only",
        "engine_sha256": sha256_file(args.engine) if args.engine else None,
        "runtime": "official CPython Windows embeddable" if args.runtime_zip else "development runtime",
        "runtime_zip_sha256": args.runtime_sha256,
        "sources": pins,
        "theme": "BCE-023/theme.js + theme.css appended to delivery assets only",
        "data_policy": "owner-supplied explicit facts and rule templates only; no model service",
    }
    (args.out / "PROVENANCE.json").write_text(
        json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    count = write_manifest(args.out, args.version)
    print(json.dumps({"payload": str(args.out), "version": args.version, "files": count,
                      "bytes": sum(p.stat().st_size for p in args.out.rglob("*") if p.is_file())},
                     sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
