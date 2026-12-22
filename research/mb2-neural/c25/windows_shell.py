"""Arena Start Menu entry over C25B. Windows only for real shell operations.

The C25B root marker and caller's kernel lease are the cooperative ownership
boundary. Receipt binds the link bytes and Windows volume/file identity; native
rename and deletion operate on the very handle that was verified. Unknown
entries, unreceipted candidates and changed links are never adopted or removed.
"""
import contextlib
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess

import install_core as core

LINK = "BCE Studio Arena.lnk"
RECEIPT = "arena-shortcut.json"
PENDING = "BCE Studio Arena.pending.lnk"
MAX_LINK = 1024 * 1024


@contextlib.contextmanager
def checked_link(path):
    """No write/delete sharing; reject reparse points, directories and hardlinks."""
    core.require(os.name == "nt", "Windows shell required")
    import msvcrt
    from ctypes import wintypes as w

    class Info(ctypes.Structure):
        _fields_ = [("attributes", w.DWORD), ("created", w.FILETIME),
                    ("accessed", w.FILETIME), ("written", w.FILETIME),
                    ("volume", w.DWORD), ("size_high", w.DWORD),
                    ("size_low", w.DWORD), ("links", w.DWORD),
                    ("index_high", w.DWORD), ("index_low", w.DWORD)]

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p,
                              w.DWORD, w.DWORD, w.HANDLE]
    k.CreateFileW.restype = w.HANDLE
    k.CloseHandle.argtypes = [w.HANDLE]
    k.GetFileInformationByHandle.argtypes = [w.HANDLE, ctypes.POINTER(Info)]
    k.GetFileInformationByHandle.restype = w.BOOL
    k.SetFileInformationByHandle.argtypes = [w.HANDLE, ctypes.c_int,
                                            ctypes.c_void_p, w.DWORD]
    k.SetFileInformationByHandle.restype = w.BOOL

    core.safe_dir(path.parent)
    handle = k.CreateFileW(str(path), 0x80000000 | 0x10000, 1, None, 3,
                           0x00200000, None)
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        info = Info()
        if not k.GetFileInformationByHandle(handle, ctypes.byref(info)):
            raise ctypes.WinError(ctypes.get_last_error())
        core.require(not info.attributes & (0x10 | 0x400) and info.links == 1
                     and info.size_high == 0 and 0 < info.size_low <= MAX_LINK
                     and (info.index_high or info.index_low), "unsafe shortcut")
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        k.CloseHandle(handle)
        raise
    with os.fdopen(fd, "rb") as stream:
        raw = stream.read(MAX_LINK + 1)
        core.require(len(raw) == info.size_low, "shortcut size changed")
        identity = {"volume": info.volume,
                    "file_id": (info.index_high << 32) | info.index_low,
                    "sha256": hashlib.sha256(raw).hexdigest()}
        yield identity, k, handle


def native_identity(path):
    with checked_link(path) as (identity, _, __):
        return identity


def native_change(path, expected, destination=None):
    """Use verified source handle; never replace an existing destination."""
    from ctypes import wintypes as w
    with checked_link(path) as (actual, k, handle):
        core.require(actual == expected, "shortcut identity mismatch")
        if destination is None:
            # FileDispositionInfo: BOOLEAN DeleteFile.
            flag = ctypes.c_ubyte(1)
            ok = k.SetFileInformationByHandle(handle, 4, ctypes.byref(flag),
                                               ctypes.sizeof(flag))
        else:
            core.safe_dir(destination.parent)
            core.require(path.parent == destination.parent, "cross-directory shortcut")
            # FileRenameInfo: ReplaceIfExists=FALSE, absolute destination.
            class Rename(ctypes.Structure):
                _fields_ = [("flags", w.DWORD), ("root", w.HANDLE),
                            ("length", w.DWORD), ("name", w.WCHAR * 1)]
            name = str(destination).encode("utf-16-le")
            buf = ctypes.create_string_buffer(Rename.name.offset + len(name) + 2
                                              + ctypes.sizeof(Rename))
            header = Rename.from_buffer(buf)
            header.flags = 0
            header.root = None
            header.length = len(name)
            ctypes.memmove(ctypes.addressof(buf) + Rename.name.offset, name, len(name))
            ok = k.SetFileInformationByHandle(handle, 3, buf, len(buf))
        if not ok:
            raise ctypes.WinError(ctypes.get_last_error())


def read_record(root):
    path = root / RECEIPT
    if not os.path.lexists(path):
        return None
    core.require(core.no_link(path).st_size <= 32768, "shortcut receipt size")
    raw = path.read_bytes()
    obj = json.loads(raw)
    core.require(isinstance(obj, dict) and set(obj) == {"contract", "identity"}
                 and core.canonical(obj) == raw, "shortcut receipt schema")
    c, i = obj["contract"], obj["identity"]
    core.require(isinstance(c, dict) and set(c) == {"link", "target", "arguments",
                                                   "version", "digest"}
                 and all(isinstance(v, str) for v in c.values())
                 and core.sha(c["digest"]), "shortcut contract")
    core.version(c["version"])
    core.require(isinstance(i, dict) and set(i) == {"volume", "file_id", "sha256"}
                 and type(i["volume"]) is int and type(i["file_id"]) is int
                 and i["file_id"] > 0 and core.sha(i["sha256"]), "shortcut identity")
    return obj


def locations(root, workspace, programs):
    programs = core.safe_dir(programs)
    for tree in (root, workspace):
        core.require(not programs.is_relative_to(tree) and
                     not tree.is_relative_to(programs), "shell directory overlap")
    return programs / LINK, programs / PENDING


def install(root, workspace, programs, version, digest, python, cli, python_rel,
            launcher_rel, engine, *, make_link, identity=native_identity,
            change=native_change, action="start"):
    core.require(action in ("start", "center"), "shortcut action")
    root = core.checked_root(root)
    link, pending = locations(root, workspace, programs)
    # Pinned digest and explicit engine; Python executes the manifest-owned CLI.
    args = subprocess.list2cmdline(["-B", str(cli), action, "--root", str(root),
                                    "--workspace", str(workspace), "--version", version,
                                    "--digest", digest, "--python-rel", python_rel,
                                    "--launcher-rel", launcher_rel, "--engine", engine])
    contract = {"link": str(link), "target": str(python), "arguments": args,
                "version": version, "digest": digest}
    record = read_record(root)
    if record is None:
        core.require(not os.path.lexists(link) and not os.path.lexists(pending),
                     "unowned shortcut or pending candidate exists")
        # C25B COM writer performs target/arguments/working-directory readback.
        make_link(pending, python, args)
        record = {"contract": contract, "identity": identity(pending)}
        core.write_new(root / RECEIPT, core.canonical(record))
    else:
        core.require(record["contract"] == contract, "shortcut contract mismatch")
    if os.path.lexists(link):
        core.require(not os.path.lexists(pending) and identity(link) == record["identity"],
                     "shortcut ownership mismatch")
        return link
    core.require(os.path.lexists(pending), "owned shortcut missing")
    change(pending, record["identity"], link)
    core.require(identity(link) == record["identity"], "shortcut publication mismatch")
    return link


def remove(root, workspace, programs, version, digest, *, identity=native_identity,
           change=native_change):
    root = core.checked_root(root)
    link, pending = locations(root, workspace, programs)
    record = read_record(root)
    if record is None:
        return False  # Never touch an unrecorded file, even at the reserved name.
    c = record["contract"]
    if c["version"] != version or c["digest"] != digest:
        return False  # An inactive version must not remove another version's entry.
    core.require(c["link"] == str(link), "shortcut location changed")
    survivors = [p for p in (link, pending) if os.path.lexists(p)]
    core.require(len(survivors) <= 1, "ambiguous shortcut state")
    for path in survivors:
        core.require(identity(path) == record["identity"], "shortcut ownership mismatch")
        change(path, record["identity"])
    # Also resumes after interruption between the native deletion and receipt removal.
    core.require(not os.path.lexists(link) and not os.path.lexists(pending),
                 "shortcut still present")
    (root / RECEIPT).unlink()
    return True
