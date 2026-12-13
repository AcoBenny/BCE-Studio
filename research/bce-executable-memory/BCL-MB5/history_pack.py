"""Bounded byte-preserving export of closed, disposable native history."""

import os
import re
import shutil
import sqlite3
import stat
import tempfile
import time
import zipfile
from contextlib import closing
from pathlib import Path

from common import B, S, FixedRuntime, canonical, check_snapshot, digest, file_sha, millis, require, sha
from coordinator import MARKER, QUERY_BUDGET
from protocol import json_file, ordinary, strict, valid_sha

MAX_FILES = 1024
MAX_MEMBER = 8 * 1024**2
MAX_TOTAL = 128 * 1024**2
MAX_INDEX = 1024**2
INDEX = "index.json"
PROFILE = "bcl-mb5-history-v1"
REV = re.compile(r"rev-([a-f0-9]{64})")
OBJECT = re.compile(r"objects/([a-f0-9]{64})")
PACKET = re.compile(r"([a-f0-9]{64})\.json")


def allowed(name):
    if name in ("CURRENT", "BCL-LAB"):
        return True
    fields = name.split("/")
    return len(fields) == 2 and bool(
        (REV.fullmatch(fields[0]) and fields[1] in ("store.db", "manifest.json"))
        or (fields[0] == "quarantine" and PACKET.fullmatch(fields[1]))
    )


def scan(root):
    require(root.is_dir() and not root.is_symlink() and not root.is_junction(), "Ordinary export root required")
    require(not (root / "writer.lock").exists(), "Lab still has a writer")
    paths = {}
    for path in sorted(root.iterdir()):
        require(not path.is_symlink() and not path.is_junction(), "Archive forbids links")
        if path.is_dir() and (path.name == "quarantine" or REV.fullmatch(path.name)):
            children = list(path.iterdir())
        else:
            children = [path]
        for child in children:
            name = child.relative_to(root).as_posix()
            require(allowed(name) and ordinary(child), "Unsupported history artifact")
            size = child.stat().st_size
            require(name not in paths and 0 < size <= MAX_MEMBER, "Archive file size or collision")
            paths[name] = {"size": size, "sha256": file_sha(child)}
    require({"CURRENT", "BCL-LAB"} <= paths.keys() and len(paths) <= MAX_FILES
            and sum(v["size"] for v in paths.values()) <= MAX_TOTAL, "History inventory limits")
    return paths


def history(root, paths, exe=None):
    require((root / "BCL-LAB").read_bytes() == MARKER, "Explicit disposable marker")
    pointer = (root / "CURRENT").read_bytes()
    require(re.fullmatch(rb"[a-f0-9]{64}\n", pointer) is not None, "Stale or malformed pointer")
    tip = pointer[:-1].decode("ascii")
    revisions = {}
    for name in paths:
        if not name.startswith("rev-"):
            continue
        prefix, leaf = name.split("/")
        if leaf != "manifest.json":
            require(prefix + "/manifest.json" in paths, "Database without a manifest")
            continue
        rid = prefix[4:]
        dbname = prefix + "/store.db"
        require(dbname in paths, "Revision database missing")
        manifest = json_file(root / name, 524288)
        require(type(manifest) is dict and set(manifest) == {"db_sha256", "sources", "parent", "learning"}
                and digest(manifest) == rid and manifest["db_sha256"] == paths[dbname]["sha256"], "Revision binding")
        parent = manifest["parent"]
        require(parent is None or valid_sha(parent), "Invalid revision parent")
        for receipt in manifest["learning"]:
            qid = receipt.get("quarantine_sha256")
            if qid is not None:
                require(valid_sha(qid) and paths.get(f"quarantine/{qid}.json", {}).get("sha256") == qid,
                        "Missing or altered retained quarantine receipt")
        for cell in B.read_cells(root / dbname, S.SC):
            require(manifest["sources"].get(cell), "Missing active provenance")
        if exe:
            db = root / dbname
            with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)) as sqlite:
                require(sqlite.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
                        and not sqlite.execute("PRAGMA foreign_key_check").fetchall(), "SQLite integrity")
            check_snapshot(exe, db, S.SC)
        revisions[rid] = manifest
    rid, chain = tip, set()
    while rid is not None:
        require(rid in revisions and rid not in chain and len(chain) < 512, "Stale pointer or parent closure")
        chain.add(rid)
        revision = revisions[rid]
        rid = revision["parent"]
        if rid in revisions:
            prior = revisions[rid]["learning"]
            require(revision["learning"][:len(prior)] == prior, "Learning prefix rewritten")
    require(chain == revisions.keys(), "Disconnected history outside export profile")
    return tip, len(chain)


def exports(root, zip_path, pack_path, *, fault=None):
    inventory = scan(root)
    tip, count = history(root, inventory)
    require(not zip_path.exists() and not pack_path.exists(), "Use fresh export names")
    started = time.monotonic()
    with tempfile.TemporaryDirectory(dir=pack_path.parent) as temp:
        plain, packed = (Path(temp) / name for name in ("plain.zip", "packed.zip"))
        with zipfile.ZipFile(plain, "x", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for name in inventory:
                archive.write(root / name, name)
        zip_ms = millis(started)
        started = time.monotonic()
        objects = {}
        for name, metadata in inventory.items():
            objects.setdefault(metadata["sha256"], name)
        descriptor = canonical({"schema": PROFILE, "entries": inventory})
        require(len(descriptor) <= MAX_INDEX, "Index size cap")
        with zipfile.ZipFile(packed, "x", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            archive.writestr(INDEX, descriptor)
            for identity, name in sorted(objects.items()):
                archive.write(root / name, f"objects/{identity}")
        if fault is not None:
            fault()
        require(scan(root) == inventory, "History source changed during export")
        for file in (plain, packed):
            with zipfile.ZipFile(file) as archive:
                require(archive.testzip() is None, "Archive CRC verification")
        plain.rename(zip_path)
        packed.rename(pack_path)
        pack_ms = millis(started)
    logical = sum(item["size"] for item in inventory.values())
    return {"source_logical_bytes": logical, "source_allocated_bytes": None,
            "plain_zip_bytes": zip_path.stat().st_size, "pack_bytes": pack_path.stat().st_size,
            "plain_zip_ms": zip_ms, "pack_ms": pack_ms, "index_bytes_uncompressed": len(descriptor),
            "files": len(inventory), "unique_objects": len(objects), "revisions": count,
            "current": tip, "plain_zip_sha256": file_sha(zip_path), "pack_sha256": file_sha(pack_path)}


def archive_members(archive, limit):
    entries = archive.infolist()
    names = [entry.filename for entry in entries]
    require(0 < len(names) <= MAX_FILES + 1 and len(set(name.casefold() for name in names)) == len(names),
            "Duplicate or excessive archive member")
    for entry in entries:
        mode = stat.S_IFMT(entry.external_attr >> 16)
        require(mode in (0, stat.S_IFREG) and not entry.flag_bits & 1 and not entry.is_dir()
                and entry.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                and 0 < entry.file_size <= MAX_MEMBER, "Archive member type or size denied")
    require(sum(entry.file_size for entry in entries) <= limit + MAX_INDEX, "Archive decompression cap")
    return set(names)


def check_index(index, members, limit):
    require(type(index) is dict and set(index) == {"schema", "entries"} and index["schema"] == PROFILE,
            "Archive index format")
    entries = index["entries"]
    require(type(entries) is dict and 0 < len(entries) <= MAX_FILES, "Archive index count")
    hashes = {}
    for filename, item in entries.items():
        require(allowed(filename) and type(item) is dict and set(item) == {"size", "sha256"},
                "Archive index path denied")
        size = item["size"]
        value = item["sha256"]
        require(type(size) is int and 0 < size <= MAX_MEMBER and valid_sha(value)
                and hashes.get(value, size) == size, "Archive index hash or length")
        hashes[value] = size
    require(sum(item["size"] for item in entries.values()) <= limit, "Restore decompression cap")
    require(members == {INDEX, *("objects/" + value for value in hashes)}, "Missing or extra pack object")
    return entries


def bounded_read(archive, name, size):
    require(archive.getinfo(name).file_size == size, "Stored byte length differs")
    with archive.open(name) as stream:
        data = stream.read(size + 1)
    require(len(data) == size, "Truncated archive member")
    return data


def unpack(archive_path, destination, exe, *, packed, limit=MAX_TOTAL, fault=None):
    require(not destination.exists() and not destination.is_symlink() and not destination.is_junction(),
            "Restore requires a fresh directory")
    started = time.monotonic()
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        staged = Path(temporary) / "restored"
        staged.mkdir()
        with zipfile.ZipFile(archive_path) as archive:
            names = archive_members(archive, limit)
            if packed:
                require(INDEX in names and archive.getinfo(INDEX).file_size <= MAX_INDEX
                        and all(name == INDEX or OBJECT.fullmatch(name) for name in names),
                        "Archive index or object path denied")
                raw = bounded_read(archive, INDEX, archive.getinfo(INDEX).file_size)
                index = strict(raw, MAX_INDEX)
                require(raw == canonical(index), "Archive index must be canonical")
                files = check_index(index, names, limit)
            else:
                require(all(allowed(name) for name in names)
                        and sum(archive.getinfo(name).file_size for name in names) <= limit,
                        "Plain ZIP path or decompression cap")
                files = {name: {"size": archive.getinfo(name).file_size} for name in sorted(names)}
            for name, item in files.items():
                member = "objects/" + item["sha256"] if packed else name
                data = bounded_read(archive, member, item["size"])
                require(not packed or sha(data) == item["sha256"], "Pack object SHA-256 differs")
                out = staged / name
                out.parent.mkdir(exist_ok=True)
                with out.open("xb") as stream:
                    stream.write(data)
        inventory = scan(staged)
        require(not packed or inventory == files, "Restored byte inventory differs")
        history(staged, inventory, exe)
        if fault is not None:
            fault()
        require(not destination.exists(), "Restore target appeared")
        staged.rename(destination)
    return {"unpack_and_verify_ms": millis(started), "inventory": inventory}


def query_snapshots(root, exe, goals):
    answers = {}
    started = time.monotonic()
    for revision, goal in goals.items():
        db = root / f"rev-{revision}" / "store.db"
        with tempfile.TemporaryDirectory(dir=root.parent) as temporary:
            copy = Path(temporary) / "query.db"
            shutil.copyfile(db, copy)
            engine = FixedRuntime(exe, copy, S.SC)
            result = engine.request({"op": "query", "goal": goal, "budget": QUERY_BUDGET})
            B.verify(result, goal, B.read_cells(db, S.SC))
            answers[revision] = {key: result[key] for key in ("status", "matches", "proof", "work")}
    return answers, millis(started)
