"""Experimental single-turn Windows policy retention, scoped to one owned hosted job."""
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct

from portable_acl import ACL, WindowsACL
from portable_manifest import need, safe_chain, unique
import product_controller as product

LOCK = "ann-policy.lock"
REPORT = re.compile(r"bce-ann-preflight-[0-9a-f]{32}\.json")
MODEL = "SmolLM2-135M-Instruct-Q8_0.gguf"
MODEL_SHA = "40f7094960b6ede829145d102ca79451b364b27d9d8694d4406e002024cff357"


def locations(workspace):
    run = os.environ["GITHUB_RUN_ID"]
    parent = Path(os.environ["RUNNER_TEMP"])
    need(re.fullmatch(r"[1-9][0-9]{0,19}", run) and os.environ["GITHUB_RUN_ATTEMPT"] == "1"
         and os.environ["GITHUB_REPOSITORY"] == "AcoBenny/BCE-Studio"
         and os.environ["GITHUB_REF"] == "refs/heads/the-impossible-dreams-about-me",
         "HOLD_POLICY_JOB")
    root = parent/("G211R-policy-" + run)
    sid = re.fullmatch(r"BCE-Genesis-Harness-([0-9a-f]{32})", workspace.parent.name)
    need(sid and workspace == root/"state"/workspace.parent.name/"workspace", "HOLD_POLICY_SESSION")
    safe_chain(workspace)
    store = parent/("G211R-retained-" + run + "-" + sid.group(1))
    safe_chain(store)
    return root, store


class PolicyACL(WindowsACL):
    def create_private(self, path):
        # Same protected owner-only descriptor as WindowsACL.new_root, exclusive creation.
        safe_chain(path)
        sd, attrs = self.attributes(True)
        try:
            need(self.mkdir(str(path), C.byref(attrs)), "HOLD_POLICY_CREATE")
        finally:
            self.free(sd)
        self.verify(path, True)

    def create_empty_lock(self, folder):
        """Create only. The original PolicyMemory writer alone initializes the byte."""
        import msvcrt
        self.verify(folder, True)
        path = folder / LOCK
        safe_chain(path)
        # Explicit TokenUser owner, protected single non-inheriting full-access ACE.
        sd, attrs = self.attributes(False)
        try:
            # GENERIC_READ, share READ|WRITE (deny DELETE), CREATE_NEW, NORMAL.
            handle = self.create(str(path), 0x80000000, 3, C.byref(attrs), 1, 0x80, None)
            if handle in (None, C.c_void_p(-1).value):
                if C.get_last_error() in (80, 183):
                    raise FileExistsError("HOLD_POLICY_LOCK_EXISTS")
                raise OSError("HOLD_POLICY_LOCK_CREATE")
        finally:
            self.free(sd)
        try:
            return msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
        except BaseException:
            self.close(handle)
            raise

    def verify_data(self, path):
        # The report can inherit the private directory's single ACE. Locks must
        # additionally pass the original protected-file verifier in Store.
        # Credential files still use the original protected-file verifier.
        safe_chain(path)
        owner, dacl, sd = C.c_void_p(), C.c_void_p(), C.c_void_p()
        status = self.security_info(str(path), 1, 5, C.byref(owner), None, C.byref(dacl), None, C.byref(sd))
        need(status == 0 and owner and dacl and sd, "HOLD_POLICY_ACL_READ")
        try:
            flags, rev = W.WORD(), W.DWORD()
            need(self.control(sd, C.byref(flags), C.byref(rev)) and flags.value & 4
                 and self.string_sid(owner) == self.sid and C.cast(dacl, C.POINTER(ACL)).contents.count == 1,
                 "HOLD_POLICY_ACL")
            ace = C.c_void_p()
            need(self.ace(dacl, 0, C.byref(ace)) and ace, "HOLD_POLICY_ACE")
            kind, inheritance, size, mask = struct.unpack("<BBHI", C.string_at(ace, 8))
            need(kind == 0 and inheritance in (0, 0x10) and size >= 20 and mask == 0x1f01ff
                 and self.string_sid(ace.value+8) == self.sid, "HOLD_POLICY_ACCESS")
        finally:
            self.free(sd)


def signature(s):
    need(stat.S_ISREG(s.st_mode) and not getattr(s, "st_file_attributes", 0) & 1024
         and s.st_nlink == 1 and s.st_ino, "HOLD_POLICY_ENTRY")
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns


def read_entry(path, acl, limit):
    safe_chain(path)
    before = signature(path.lstat())
    need(0 < before[2] <= limit, "HOLD_POLICY_SIZE")
    acl.verify_data(path)
    with path.open("rb") as f:
        need(signature(os.fstat(f.fileno())) == before, "HOLD_POLICY_HANDLE")
        raw = f.read(limit+1)
        need(signature(os.fstat(f.fileno())) == before, "HOLD_POLICY_CHANGED")
    need(len(raw) == before[2] and signature(path.lstat()) == before, "HOLD_POLICY_CHANGED")
    return raw, (before, hashlib.sha256(raw).digest())


class Store:
    def __init__(self, workspace, *, create=False):
        self.lock_fd = None
        self.lock_identity = None
        self.creator = create
        self.root, self.path = locations(workspace)
        self.acl = PolicyACL()
        self.acl.verify(workspace.parent, True)
        if create:
            self.acl.create_private(self.path)
        self.acl.verify(self.path, True)
        self.directory = self.acl.identity(self.path)[:2]
        need(self.directory[1] and self.path.stat().st_dev == workspace.stat().st_dev,
             "HOLD_POLICY_VOLUME")
        self.inventory(0)

    def inventory(self, count):
        self.acl.verify(self.path, True)
        need(self.acl.identity(self.path)[:2] == self.directory, "HOLD_POLICY_DIRECTORY_CHANGED")
        names = []
        with os.scandir(self.path) as entries:
            for entry in entries:
                need(len(names) < count <= 2 and (entry.name == LOCK or REPORT.fullmatch(entry.name)),
                     "HOLD_POLICY_RESIDUE")
                names.append(entry.name)
        need(len(names) == count and (not count or LOCK in names), "HOLD_POLICY_INVENTORY")
        return names

    def prepare_lock(self):
        need(self.creator and self.lock_fd is None and self.lock_identity is None,
             "HOLD_POLICY_LOCK_SCOPE")
        self.inventory(0)
        self.lock_fd = self.acl.create_empty_lock(self.path)
        try:
            created = signature(os.fstat(self.lock_fd))
            need(created[2] == 0, "HOLD_POLICY_LOCK_NOT_EMPTY")
            self.lock_identity = created[:2]
            self.check_lock(0)
        except BaseException:
            self.close_lock()
            raise

    def check_lock(self, size):
        need(self.lock_fd is not None and size in (0, 1), "HOLD_POLICY_LOCK_SCOPE")
        self.inventory(1)
        path = self.path / LOCK
        self.acl.verify(path, False)
        held = signature(os.fstat(self.lock_fd))
        need(held[:2] == self.lock_identity and held[2] == size
             and signature(path.lstat()) == held, "HOLD_POLICY_LOCK_OBJECT")
        if size == 0:
            self.acl.verify_data(path)
            need(os.read(self.lock_fd, 1) == b"" and signature(os.fstat(self.lock_fd)) == held
                 and signature(path.lstat()) == held, "HOLD_POLICY_LOCK_NOT_EMPTY")
        return held

    def completed_lock(self):
        # Size and mtime legitimately change when _locked initializes the byte.
        held = self.check_lock(1)
        raw, record = read_entry(self.path / LOCK, self.acl, 1)
        need(raw == b"0", "HOLD_POLICY_LOCK")
        need(record[0] == held == self.check_lock(1), "HOLD_POLICY_LOCK_CHANGED")
        return record

    def close_lock(self):
        if self.lock_fd is not None:
            fd, self.lock_fd = self.lock_fd, None
            os.close(fd)

    def seal(self, snapshot):
        # Private pipe only. Bind the parent's independently opened files to the
        # exact directory and objects observed by the controller at export.
        return hashlib.sha256(repr((self.directory, snapshot)).encode("ascii")).hexdigest()

    def snapshot(self, result=None):
        names = self.inventory(2)
        report = self.path/next(n for n in names if n != LOCK)
        self.acl.verify(self.path/LOCK, False)
        lock, lock_id = read_entry(self.path/LOCK, self.acl, 1)
        need(lock == b"0", "HOLD_POLICY_LOCK")
        raw, report_id = read_entry(report, self.acl, product.export.MAX_REPORT)
        data = json.loads(raw, object_pairs_hook=unique)
        row = data["report"]
        need(set(data) == {"report","sha256"} and product.h.identity(row) == data["sha256"]
             and row["model_sha256"] == MODEL_SHA and row["runtime_sha256"] == product.pilot.real.SERVER_SHA
             and row["role"] == "Rapid" and row["release"] == "OWNED_JOB_EXIT"
             and row["origin"] == "MEASURED_NOT_EQUIVALENCE" and row["authority"] is False
             and row["policy_promotion"] is False, "HOLD_POLICY_REPORT")
        if result is not None:
            expected = {k:result[k] for k in ("model_sha256","map_sha256","runtime_sha256",
                        "strategy_sha256","hardware_sha256","volume_sha256","role","load_ms",
                        "wall_us","memory","resource_scope","release") if k in result}
            expected.update(schema="BCE-ANN-MEASURED-OBSERVATION-1", origin="MEASURED_NOT_EQUIVALENCE",
                            authority=False, policy_promotion=False,
                            tokens={k:result["completion"][k] for k in ("tokens_predicted","tokens_evaluated")})
            need(row == expected, "HOLD_POLICY_REPORT_BINDING")
        baseline = product.pilot.observations.baseline(self.path, row)
        need(baseline["status"] == "ADVISORY_MEASURED_HISTORY" and baseline["count"] == 1
             and not baseline["partial"] and baseline["authority"] is False, "HOLD_POLICY_HISTORY")
        need(set(self.inventory(2)) == set(names), "HOLD_POLICY_CHANGED")
        return lock_id, report.name, report_id


def require_ssd(path, model_parent):
    host = product.hd.discover(path)
    volume = host.get("volume_sha256")
    need(host["storage"]["medium"] == "SSD" and product.h.digest(host.get("cpu_hardware_sha256"))
         and product.h.digest(volume) and product.hd.windows_volume(model_parent) == volume,
         "HOLD_POLICY_SSD")
    return volume


def scoped_controller(base):
    class OwnedController(base):
        store = None
        used = False
        evidence = "NOT_STARTED"
        seal = None

        def configure(self, body, *, persist=True):
            with self.lock:
                root, _ = locations(self.workspace)
                need(self.store is None and not persist and self.settings is None
                     and body == {"models":{"Rapid":str(root/MODEL)}}, "HOLD_POLICY_CONFIG")
                # Retain original workspace, overlap, model and archive checks. Only the
                # policy destination changes before the server can accept a request.
                result = super().configure(body, persist=False)
                need(result["status"] == "CONFIGURED_NOT_ADMITTED"
                     and self.config["work"] == self.workspace/"work"
                     and self.config["policy"] == self.workspace/"policy", "HOLD_POLICY_BINDING")
                self.evidence = "HOLD_PRIVATE_STORE"
                self.store = Store(self.workspace, create=True)
                self.evidence = "HOLD_SSD_SCOPE"
                self.volume = require_ssd(self.store.path, root)
                self.evidence = "HOLD_BEFORE_TURN"
                self.config = dict(self.config, policy=product.local_path(str(self.store.path), True))
                return result

        def generate(self, body):
            with self.lock:
                need(self.store is not None and not self.used and self.config["policy"] == self.store.path
                     and not body.get("stream") and body.get("role") == "Rapid", "HOLD_POLICY_TURN")
                self.used = True
                self.evidence = "HOLD_LOCK_IDENTITY"
                self.store.prepare_lock()
                try:
                    return super().generate(body)
                finally:
                    # An admitted turn owns the handle through asynchronous observation.
                    if not self.busy():
                        self.store.close_lock()

        def close(self):
            status = super().close()
            if self.store is not None:
                self.store.close_lock()
            print("G211R_POLICY_STORAGE " + json.dumps({"status":self.evidence,"seal":self.seal}), flush=True)
            return status

        def _observe(self, config, result):
            # Reject storage failures separately so native release and original
            # cleanup can still be attested. The parent requires the storage receipt.
            self.evidence = "HOLD_LOOKUP"
            try:
                return self._record(config, result)
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                return self.evidence
            finally:
                self.store.close_lock()

        def _record(self, config, result):
            need(config["policy"] == self.store.path and result["policy"]["storage_verified"] is True
                 and result["policy"]["status"] == "MISS" and result["volume_sha256"] == self.volume,
                 "HOLD_POLICY_LOOKUP")
            self.evidence = "HOLD_LOCK_IDENTITY"
            before = self.store.completed_lock()
            self.evidence = "HOLD_EXPORT"
            outcome = super()._observe(config, result)
            need(outcome == "OBSERVATION_SAVED_NOT_PROMOTED", "HOLD_POLICY_EXPORT")
            self.evidence = "HOLD_REPORT_CUSTODY"
            retained = self.store.snapshot(result)
            need(retained[0] == before, "HOLD_POLICY_LOCK_CHANGED")
            self.seal = self.store.seal(retained)
            self.evidence = "SSD_LOOKUP_AND_EXPORT_VERIFIED"
            return outcome

    return OwnedController
