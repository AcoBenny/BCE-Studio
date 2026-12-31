"""Private per-user registration. No path override, takeover, migration or deletion."""
from contextlib import ExitStack
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
import os
from pathlib import Path
import uuid

import g21_policy_store as ps
from portable_manifest import need, safe_chain, unique

MAX_META = 16384
LIMIT = 32
VERSION = "BCE-PORTABLE-CPU-1"


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def known_folder():
    need(os.name == "nt", "HOLD_WINDOWS_REQUIRED")
    shell = C.WinDLL("shell32")
    free = C.WinDLL("ole32").CoTaskMemFree
    free.argtypes, free.restype = [C.c_void_p], None
    get = shell.SHGetKnownFolderPath
    get.argtypes = [C.c_void_p, W.DWORD, W.HANDLE, C.POINTER(C.c_void_p)]
    get.restype = C.c_long
    fid = C.create_string_buffer(uuid.UUID("F1B32785-6FBA-4FCF-9D55-7B8E7F157091").bytes_le)
    out = C.c_void_p()
    try:
        need(get(fid, 0, None, C.byref(out)) == 0 and out.value, "HOLD_LOCALAPPDATA")
        path = Path(C.wstring_at(out))
        safe_chain(path)
        need(path.is_dir() and len(path.drive) == 2, "HOLD_LOCALAPPDATA")
        return path
    finally:
        if out.value:
            free(out)


class Blob(C.Structure):
    _fields_ = [("size", W.DWORD), ("data", C.c_void_p)]


def dpapi(raw, *, decrypt):
    need(os.name == "nt" and 0 < len(raw) <= MAX_META, "HOLD_DPAPI_INPUT")
    crypt = C.WinDLL("crypt32", use_last_error=True)
    fn = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    fn.argtypes = [C.POINTER(Blob), C.c_void_p, C.c_void_p, C.c_void_p,
                   C.c_void_p, W.DWORD, C.POINTER(Blob)]
    fn.restype = W.BOOL
    free = C.WinDLL("kernel32").LocalFree
    free.argtypes, free.restype = [C.c_void_p], C.c_void_p
    buf = C.create_string_buffer(raw)
    source, result = Blob(len(raw), C.addressof(buf)), Blob()
    try:
        # CRYPTPROTECT_UI_FORBIDDEN only. No machine-wide flag.
        need(fn(C.byref(source), None, None, None, None, 1, C.byref(result))
             and result.data and 0 < result.size <= MAX_META, "HOLD_DPAPI")
        return C.string_at(result.data, result.size)
    finally:
        if result.data:
            free(result.data)


def names(path, cap):
    result = set()
    with os.scandir(path) as entries:
        for item in entries:
            need(len(result) < cap, "HOLD_INVENTORY_LIMIT")
            result.add(item.name)
    return result


class Native(ps.PolicyACL):
    def pin_dir(self, folder, stack):
        self.verify(folder, True)
        # OPEN_EXISTING, backup semantics, open reparse point itself, deny delete.
        h = self.create(str(folder), 0x20080, 3, None, 3, 0x02200000, None)
        need(h not in (0, None, C.c_void_p(-1).value), "HOLD_DIRECTORY_HANDLE")
        stack.callback(self.close_checked, h)
        info = self.k.GetFileInformationByHandleEx
        info.argtypes = [W.HANDLE, C.c_int, C.c_void_p, W.DWORD]
        info.restype = W.BOOL
        attrs = (W.DWORD * 2)()
        fid = C.create_string_buffer(24)
        need(info(h, 9, attrs, 8) and attrs[0] & 16 and not attrs[0] & 1024
             and info(h, 18, fid, 24), "HOLD_DIRECTORY_ID")
        current = folder.lstat()
        need(current.st_ino and int.from_bytes(fid.raw[8:], "little") == current.st_ino,
             "HOLD_DIRECTORY_SUBSTITUTED")
        self.verify(folder, True)
        return fid.raw.hex()

    def close_checked(self, h):
        need(self.close(h), "HOLD_HANDLE_CLOSE")

    def read_fd(self, path, *, exclusive=False):
        import msvcrt
        self.verify(path, False)
        before = ps.signature(path.lstat())
        h = self.create(str(path), 0x80000000, 0 if exclusive else 3, None, 3, 0x00200000, None)
        need(h not in (0, None, C.c_void_p(-1).value), "HOLD_OWNER_OR_FILE_BUSY")
        try:
            fd = msvcrt.open_osfhandle(h, os.O_RDONLY | os.O_BINARY)
        except BaseException:
            self.close(h)
            raise
        try:
            checks = self.report_security(fd)
            need(len(checks) == 9 and all(checks.values()) and ps.signature(os.fstat(fd)) == before,
                 "HOLD_PRIVATE_HANDLE")
            return fd
        except BaseException:
            os.close(fd)
            raise


class Scope:
    def __init__(self):
        self.acl = Native()
        self.root = known_folder() / "BCE-Genesis-PortableCPU"
        self.meta = self.root / "ownership"
        self.policy = self.root / "policy"
        self.sessions = self.root / "sessions"
        self.protect = dpapi
        self.stack = ExitStack()
        self.live = False
        self.session = None

    def open(self, package, model):
        need(not self.live, "HOLD_SCOPE_BUSY")
        for path in (package, model, self.root):
            safe_chain(path)
        need(not self.root.is_relative_to(package) and not package.is_relative_to(self.root)
             and not model.is_relative_to(package) and not model.is_relative_to(self.root), "HOLD_OVERLAP")
        self.volume = ps.require_ssd(self.root.parent, model.parent)
        try:
            self.root.lstat()
        except FileNotFoundError:
            fresh = True
        else:
            fresh = False
        try:
            folders = [self.root, self.meta, self.policy, self.sessions]
            ids = []
            for folder in folders:
                if fresh:
                    self.acl.create_private(folder)
                ids.append(self.acl.pin_dir(folder, self.stack))
                need(ps.product.hd.windows_volume(folder) == self.volume, "HOLD_VOLUME_CHANGED")
            guard = self.meta / "owner.guard"
            if fresh:
                os.close(self.acl.create_report(guard))
            fd = self.acl.read_fd(guard, exclusive=True)
            self.stack.callback(os.close, fd)
            self.guard = fd
            key = ps.signature(os.fstat(fd))
            need(key[2] == 0, "HOLD_OWNER_GUARD")
            self.binding = dict(user=self.acl.sid, folders=ids, guard=list(key), volume=self.volume)
            self.live = True
            self.layout()
            if fresh:
                need(not names(self.policy, 1) and names(self.meta, 1) == {"owner.guard"},
                     "HOLD_STORE_CONTINUITY")
                fd = self.acl.create_empty_lock(self.policy)
                try:
                    lock = ps.signature(os.fstat(fd))
                    need(lock[2] == 0 and lock == ps.signature((self.policy/ps.LOCK).lstat()),
                         "HOLD_NEW_LOCK")
                finally:
                    os.close(fd)
                self.acl.verify(self.policy/ps.LOCK, False)
                self.sequence, self.head = -1, None
                self.commit(dict(lock=list(lock[:3]), reports={}))
            self.restore()
            return self
        except BaseException:
            self.close()
            raise

    def layout(self):
        need(self.live and list(ps.signature(os.fstat(self.guard))) == self.binding["guard"],
             "HOLD_OWNER_GUARD")
        for folder in (self.root, self.meta, self.sessions, self.policy):
            self.acl.verify(folder, True)
        need(names(self.root, 3) == {"ownership", "policy", "sessions"}
             and names(self.sessions, 1) == ({self.session.name} if self.session else set()),
             "HOLD_FOREIGN_STATE")

    def entries(self, index):
        return {"owner.guard"} | {f"r{i:02}.dpapi" for i in range(index+1)}

    def read(self, i, prev):
        path = self.meta / f"r{i:02}.dpapi"
        self.acl.verify(path, False)
        raw, (sig, sha) = ps.read_entry(path, self.acl, MAX_META)
        row = json.loads(self.protect(raw, decrypt=True), object_pairs_hook=unique)
        need(row.get("version") == VERSION, "HOLD_MIGRATION_REQUIRED")
        need(row == dict(version=VERSION, binding=self.binding, previous=prev, index=i,
                         file=list(sig[:2]), inventory=row["inventory"]), "HOLD_STORE_CONTINUITY")
        return sha.hex(), row["inventory"]

    def restore(self):
        self.layout()
        files = names(self.meta, LIMIT+3)
        seq = len(files)-2
        need(0 <= seq <= LIMIT+1 and files == self.entries(seq), "HOLD_STORE_CONTINUITY")
        prev = None
        for i in range(seq+1):
            prev, inventory = self.read(i, prev)
        self.sequence, self.head, self.expected = seq, prev, inventory

    def check(self):
        old = self.sequence, self.head, self.expected
        self.restore()
        need((self.sequence, self.head, self.expected) == old, "HOLD_STORE_CONTINUITY")

    def commit(self, inventory):
        self.layout()
        i = self.sequence+1
        need(i <= LIMIT+1 and names(self.meta, LIMIT+3) == self.entries(i-1), "HOLD_REGISTRATION")
        stage, target = self.meta/f"r{i:02}.part", self.meta/f"r{i:02}.dpapi"
        fd = self.acl.create_report(stage)
        try:
            sig = ps.signature(os.fstat(fd))
            data = canonical(dict(version=VERSION, binding=self.binding, previous=self.head, index=i,
                                  file=list(sig[:2]), inventory=inventory))
            raw = self.protect(data, decrypt=False)
            need(sig[2] == 0 and 0 < len(raw) <= MAX_META and os.write(fd, raw) == len(raw),
                 "HOLD_REGISTRATION_WRITE")
            os.fsync(fd)
            checks = self.acl.report_security(fd)
            os.lseek(fd, 0, os.SEEK_SET)
            need(len(checks) == 9 and all(checks.values()) and os.read(fd, MAX_META+1) == raw
                 and ps.signature(os.fstat(fd))[:2] == sig[:2], "HOLD_REGISTRATION_HANDLE")
            self.acl.publish_report(fd, target)
        finally:
            os.close(fd)
        sha, observed = self.read(i, self.head)
        need(sha == hashlib.sha256(raw).hexdigest() and observed == inventory, "HOLD_REGISTRATION")
        self.sequence, self.head, self.expected = i, sha, observed

    def close(self):
        self.live = False
        self.stack.close()
