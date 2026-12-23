"""C25A/B preparation: offline manifest and reversible per-user lifecycle.

Pure filesystem core, not a Windows installer or release admission. Production
caller must supply independently trusted manifest digest, separate app/data roots,
native launch check and authorization. Serialized cooperative local user only.
No downloads, shell commands, registry changes, models or dependency installation.
"""
import contextlib
import contextvars
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat

SCHEMA = "BCE-C25-PACKAGE-1"
MARKER = b"BCE-C25-APP-ROOT-1\n"
_OWNER_HANDLES = contextvars.ContextVar("bce_owner_handles", default={})
RESERVE = 16 * 1024**2
MAX_FILES = 20000
MAX_MANIFEST = 8 * 1024**2
ROLES = {"runtime", "legacy-runtime", "launcher", "notice"}
FORBIDDEN = {".gguf", ".bcebrain", ".safetensors", ".pt", ".pth", ".onnx",
             ".ckpt", ".sqlite", ".db"}
DEVICE = re.compile(r"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])$", re.I)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
            + "\n").encode("ascii")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def version(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9][A-Za-z0-9._-]{0,62}", value)
            and not value.endswith("."), "invalid version")
    return value


def relpath(value):
    require(isinstance(value, str) and 0 < len(value) <= 240, "invalid path")
    path = PurePosixPath(value)
    require(bool(path.parts) and path.as_posix() == value and not path.is_absolute(), "noncanonical path")
    # The actual verified Windows runtime contains exactly fourteen Tcl
    # timezone names with a plus sign. No other path-policy expansion.
    timezone = re.fullmatch(r"runtime/tcl/tcl8\.6/tzdata/(?:Etc/GMT\+(?:[0-9]|1[0-2])|GMT\+0)", value)
    for part in path.parts:
        pattern = r"[A-Za-z0-9_. +-]+" if timezone else r"[A-Za-z0-9_. -]+"
        require(re.fullmatch(pattern, part) and part not in (".", "..")
                and not part.endswith((".", " ")) and not DEVICE.fullmatch(part.split(".")[0].rstrip(" ")),
                "unsafe Windows path")
    require(path.suffix.lower() not in FORBIDDEN, "model or user data forbidden")
    return path


def parse_manifest(raw, expected):
    require(isinstance(raw, bytes) and len(raw) <= MAX_MANIFEST and sha(expected)
            and digest(raw) == expected, "manifest identity mismatch")
    obj = json.loads(raw)
    require(isinstance(obj, dict) and set(obj) == {"schema", "version", "files"}
            and obj["schema"] == SCHEMA and canonical(obj) == raw, "manifest schema")
    version(obj["version"])
    files = obj["files"]
    require(isinstance(files, list) and 0 < len(files) <= MAX_FILES, "file count")
    names = set()
    prefixes = {}
    for item in files:
        require(isinstance(item, dict) and set(item) == {"path", "bytes", "sha256", "role"},
                "file record")
        path = relpath(item["path"])
        require(type(item["bytes"]) is int and 0 <= item["bytes"] <= 2**40
                and sha(item["sha256"]) and isinstance(item["role"], str) and item["role"] in ROLES, "file metadata")
        require(str(path).casefold() not in names, "duplicate Windows path")
        names.add(str(path).casefold())
        for part in (path, *path.parents):
            if str(part) == ".":
                continue
            spelling = str(part)
            require(prefixes.setdefault(spelling.casefold(), spelling) == spelling,
                    "case-colliding path")
    require(not any(str(p).casefold() in names for item in files
                    for p in PurePosixPath(item["path"]).parents if str(p) != "."),
            "file/directory collision")
    require([i["path"] for i in files] == sorted(i["path"] for i in files),
            "manifest order")
    return obj


def no_link(path, directory=False):
    st = path.lstat()
    require(not stat.S_ISLNK(st.st_mode) and not getattr(st, "st_file_attributes", 0) & 0x400,
            "link or reparse point")
    require(stat.S_ISDIR(st.st_mode) if directory else
            (stat.S_ISREG(st.st_mode) and st.st_nlink == 1), "unexpected file type")
    return st


def safe_dir(path):
    path = Path(path).absolute()
    for part in reversed((path, *path.parents)):
        no_link(part, directory=True)
    return path


def file_hash(path):
    st = no_link(path)
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    require(no_link(path).st_size == st.st_size, "size changed")
    return st.st_size, h.hexdigest()


def raise_walk_error(error):
    """Never interpret an unreadable subtree as an empty directory."""
    raise error


def verify_payload(root, manifest):
    root = safe_dir(root)
    expected = {i["path"]: (i["bytes"], i["sha256"]) for i in manifest["files"]}
    directories = {str(p) for name in expected for p in PurePosixPath(name).parents
                   if str(p) != "."}
    observed = set()
    for parent, dirs, files in os.walk(root, followlinks=False, onerror=raise_walk_error):
        for d in dirs:
            p = Path(parent) / d
            no_link(p, directory=True)
            require(p.relative_to(root).as_posix() in directories,
                    "unexpected directory: " + p.relative_to(root).as_posix())
        for f in files:
            p = Path(parent) / f
            name = p.relative_to(root).as_posix()
            require(name in expected and file_hash(p) == expected[name],
                    "unexpected or changed file: " + name)
            observed.add(name)
    require(observed == set(expected), "missing package file")


def make_manifest(source, ver, roles):
    """Draft an exact byte inventory from an explicitly reviewed path/role map.

    This does not discover licenses, attest provenance or authorize distribution.
    """
    source = safe_dir(source)
    version(ver)
    require(isinstance(roles, dict) and 0 < len(roles) <= MAX_FILES, "role map")
    files = []
    for name in sorted(roles):
        path = relpath(name)
        target = source / path
        safe_dir(target.parent)
        size, checksum = file_hash(target)
        files.append({"path": name, "bytes": size, "sha256": checksum, "role": roles[name]})
    raw = canonical({"schema": SCHEMA, "version": ver, "files": files})
    verify_payload(source, parse_manifest(raw, digest(raw)))
    return raw


def init(root):
    root = Path(root).absolute()
    safe_dir(root.parent)
    root.mkdir()  # exclusive; never adopt a preexisting folder
    (root / ".bce-owner").write_bytes(MARKER)
    (root / "versions").mkdir()
    return root


def checked_root(root):
    root = safe_dir(root)
    marker = root / ".bce-owner"
    st = no_link(marker)
    # Windows byte-range locks prohibit reading the locked byte through a
    # second handle, even in this process. Verify the same held lease handle.
    handle = _OWNER_HANDLES.get().get(root)
    if handle is None:
        raw = marker.read_bytes()
    else:
        held = os.fstat(handle.fileno())
        require(os.path.samestat(st, held) and held.st_nlink == 1, "owner identity changed")
        handle.seek(0)
        raw = handle.read(len(MARKER) + 1)
    require(raw == MARKER, "unowned application root")
    safe_dir(root / "versions")
    return root


@contextlib.contextmanager
def lease(path):
    """Persistent lease file; kernel releases the lock on process exit."""
    if not os.path.lexists(path):
        try:
            with path.open("xb") as f:
                f.write(b"\0")
        except FileExistsError:
            pass
    no_link(path)
    with path.open("r+b") as f:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield f
        finally:
            if os.name == "nt":
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(f, fcntl.LOCK_UN)


@contextlib.contextmanager
def locked(root):
    root = checked_root(root)
    if os.path.lexists(root / ".operation-lock"):
        raise FileExistsError("legacy operation lock requires manual recovery")
    with lease(root / ".bce-owner") as handle:
        token = _OWNER_HANDLES.set({**_OWNER_HANDLES.get(), root: handle})
        try:
            checked_root(root)
            yield root
        finally:
            _OWNER_HANDLES.reset(token)


def write_new(path, raw):
    with path.open("xb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())


def partial_payload(root, manifest, source=None):
    """Preflight every survivor; a staged partial file must match source prefix."""
    root = safe_dir(root)
    expected = {i["path"]: i for i in manifest["files"]}
    directories = {str(p) for name in expected for p in PurePosixPath(name).parents
                   if str(p) != "."}
    for parent, dirs, files in os.walk(root, followlinks=False, onerror=raise_walk_error):
        for d in dirs:
            path = Path(parent) / d
            no_link(path, directory=True)
            require(path.relative_to(root).as_posix() in directories, "unknown directory")
        for f in files:
            path = Path(parent) / f
            name = path.relative_to(root).as_posix()
            require(name in expected, "unknown file")
            item = expected[name]
            size, checksum = file_hash(path)
            if (size, checksum) == (item["bytes"], item["sha256"]):
                continue
            require(source is not None and size < item["bytes"], "changed file")
            with path.open("rb") as left, (source / name).open("rb") as right:
                for block in iter(lambda: left.read(1024 * 1024), b""):
                    require(block == right.read(len(block)), "changed partial file")


def remove_payload(root):
    for parent, dirs, files in os.walk(root, topdown=False, followlinks=False, onerror=raise_walk_error):
        for name in files:
            (Path(parent) / name).unlink()
        Path(parent).rmdir()

def verify_installed(root, ver, expected):
    directory = safe_dir(root / "versions" / version(ver))
    require({p.name for p in directory.iterdir()} == {"manifest.json", "payload"},
            "unexpected version entries")
    p = directory / "manifest.json"
    require(no_link(p).st_size <= MAX_MANIFEST, "manifest size")
    manifest = parse_manifest(p.read_bytes(), expected)
    require(manifest["version"] == ver, "version mismatch")
    verify_payload(directory / "payload", manifest)
    return directory, manifest


def active(root):
    root = checked_root(root)
    path = root / "active.json"
    if not os.path.lexists(path):
        return None
    require(no_link(path).st_size <= 1024, "active pointer size")
    raw = path.read_bytes()
    obj = json.loads(raw)
    require(isinstance(obj, dict) and set(obj) == {"version", "manifest_sha256"}
            and canonical(obj) == raw and sha(obj["manifest_sha256"]), "active pointer")
    version(obj["version"])
    return obj


def stage(root, source, raw, expected, *, cancelled=lambda: False, progress=None):
    manifest = parse_manifest(raw, expected)
    source = safe_dir(source)
    with locked(root) as root:
        require(not source.is_relative_to(root) and not root.is_relative_to(source),
                "source and application root overlap")
        dest = root / "versions" / manifest["version"]
        # Explicit casefold check also exercises Windows collision on Linux.
        require(not any(p.name.casefold() == dest.name.casefold()
                        for p in dest.parent.iterdir()), "version already exists")
        verify_payload(source, manifest)
        require(shutil.disk_usage(root).free >= sum(i["bytes"] for i in manifest["files"])
                + len(raw) + RESERVE, "insufficient disk")
        require(not cancelled(), "cancelled")
        # Deterministic private candidate keyed to the trusted manifest.
        candidate = root / (".stage-" + expected)
        if os.path.lexists(candidate):
            safe_dir(candidate)
            require({p.name for p in candidate.iterdir()} <= {"manifest.json", "payload"},
                    "unknown staging entry")
            receipt = candidate / "manifest.json"
            if os.path.lexists(receipt):
                require(no_link(receipt).st_size <= len(raw) and raw.startswith(receipt.read_bytes()),
                        "staging receipt mismatch")
                if os.path.lexists(candidate / "payload"):
                    require(receipt.read_bytes() == raw, "incomplete staging receipt")
            if os.path.lexists(candidate / "payload"):
                require(os.path.lexists(receipt), "unowned staging payload")
                partial_payload(candidate / "payload", manifest, source)
                remove_payload(candidate / "payload")
            if os.path.lexists(receipt):
                receipt.unlink()
            candidate.rmdir()
        candidate.mkdir()
        write_new(candidate / "manifest.json", raw)
        payload = candidate / "payload"
        payload.mkdir()
        copied = 0
        total = sum(item["bytes"] for item in manifest["files"])
        last_report = 0
        try:
            if progress is not None:
                progress(copied, total)
            for item in manifest["files"]:
                require(not cancelled(), "cancelled")
                src = source / item["path"]
                no_link(src)
                target = payload / item["path"]
                target.parent.mkdir(parents=True, exist_ok=True)
                with src.open("rb") as f, target.open("xb") as out:
                    remaining = item["bytes"]
                    while True:
                        require(not cancelled(), "cancelled")
                        block = f.read(1024 * 1024)
                        if not block:
                            break
                        require(len(block) <= remaining, "source grew during copy")
                        remaining -= len(block)
                        out.write(block)
                        copied += len(block)
                        if progress is not None and (copied-last_report >= 8*1024*1024 or copied == total):
                            progress(copied,total)
                            last_report = copied
                    require(remaining == 0, "source shrank during copy")
                    out.flush()
                    os.fsync(out.fileno())
            if progress is not None:
                progress(copied,total)
            verify_payload(payload, manifest)
            require(not cancelled(), "cancelled")
            require(not os.path.lexists(dest), "version already exists")
            candidate.rename(dest)
        except Exception:
            # Preserve unexpected or modified content rather than deleting it.
            partial_payload(payload, manifest, source)
            remove_payload(payload)
            (candidate / "manifest.json").unlink()
            candidate.rmdir()
            raise
        return dest


def activate(root, ver, expected, launch_check):
    """Caller supplies real launch check for Windows; False/exception preserves pointer."""
    with locked(root) as root:
        previous = active(root)
        directory, _ = verify_installed(root, ver, expected)
        require(launch_check(directory / "payload") is True, "launch check failed")
        verify_installed(root, ver, expected)
        require(active(root) == previous, "active pointer changed")
        obj = {"version": ver, "manifest_sha256": expected}
        tmp = root / ".active-pending"
        if os.path.lexists(tmp):
            require(no_link(tmp).st_size <= len(canonical(obj)) and canonical(obj).startswith(tmp.read_bytes()),
                    "pending activation identity mismatch")
            tmp.unlink()
        fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(canonical(obj))
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, root / "active.json")
        finally:
            if os.path.lexists(tmp):
                os.unlink(tmp)
        return previous


def deactivate(root, ver, expected):
    """Explicit uninstall preparation; no deletion of application or user files."""
    with locked(root) as root:
        require(active(root) == {"version": version(ver), "manifest_sha256": expected},
                "active identity mismatch")
        verify_installed(root, ver, expected)
        (root / "active.json").unlink()


def uninstall_inactive(root, ver, expected):
    """Never remove an active version or unknown/user-owned files."""
    with locked(root) as root:
        current = active(root)
        require(current is None or current["version"].casefold() != version(ver).casefold(),
                "active version cannot be removed")
        directory = root / "versions" / ver
        receipt = root / (".remove-" + ver + ".json")
        if not os.path.lexists(receipt):
            directory, manifest = verify_installed(root, ver, expected)
            (directory / "manifest.json").rename(receipt)
        else:
            require(no_link(receipt).st_size <= MAX_MANIFEST, "removal receipt size")
            manifest = parse_manifest(receipt.read_bytes(), expected)
            require(manifest["version"] == ver, "removal version mismatch")
        if os.path.lexists(directory):
            safe_dir(directory)
            require({p.name for p in directory.iterdir()} <= {"payload"},
                    "unknown removal entries")
            payload = directory / "payload"
            if os.path.lexists(payload):
                partial_payload(payload, manifest)
                remove_payload(payload)
            directory.rmdir()
        receipt.unlink()
