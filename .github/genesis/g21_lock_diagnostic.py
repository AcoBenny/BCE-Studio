"""One Windows lock observation. No plan, inference, model, export or deletion."""
import json
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/p) for p in (".github/genesis", "docs/nexus-x10/genesis", "docs/ann")]
import g21_policy_store as ps
import policy_memory as pm

# Only these pinned Python call sites are traced. Keep the original short circuits.
VERIFY = ps.WindowsACL.verify.__code__
DATA = ps.PolicyACL.verify_data.__code__
SID = ps.WindowsACL.string_sid.__code__
SIGN = ps.signature.__code__
READ = ps.read_entry.__code__
INVENTORY = ps.Store.inventory.__code__
IDENTITY = ps.WindowsACL.identity.__code__
NEED = ps.need.__code__
CHAIN = ps.safe_chain.__code__
SAMPLES = ("path_before", "handle_before", "handle_after", "path_after")
FIELDS = ("volume", "inode", "size", "mtime")


def difference(actual, expected):
    return next((k for k,a,b in zip(FIELDS[:len(expected)], actual, expected, strict=True) if a != b), None)


def entry_fault(s):
    if not stat.S_ISREG(s.st_mode):
        return "regular"
    if getattr(s, "st_file_attributes", 0) & 1024:
        return "reparse"
    if s.st_nlink != 1:
        return "link_count"
    return "inode_present"


def ace_fault(v, directory):
    if "kind" not in v:
        return "ace_read"
    if v["kind"] != 0:
        return "ace_type"
    if (v["inherit"] != 3 if directory else v["inheritance"] not in (0, 0x10)):
        return "ace_inheritance"
    if v["size"] < 20:
        return "ace_size"
    if v["mask"] != 0x1f01ff:
        return "ace_mask"
    return "ace_sid"


class Observer:
    """Capture only comparisons and fixed labels, never security descriptors or paths."""
    def __init__(self):
        self.passed = []
        self.failure = None
        self.stage = "scope"
        self.sample = 0
        self.delta = None
        self.owner = None
        self.invalid = False

    def mark(self, label, ok):
        if self.failure is None:
            if ok:
                self.passed.append(label)
            else:
                self.failure = label

    def acl(self, caller, code, ok):
        directory = caller.f_code is VERIFY
        prefix = "directory." if directory else "lock."
        v = caller.f_locals
        if code in ("HOLD_OWNER_ACL_READ","HOLD_POLICY_ACL_READ"):
            if not ok:
                for key in ("owner","dacl","sd"):
                    if v["status"] == 0 and not v[key]:
                        return self.mark(prefix+key+"_present", False)
            self.mark(prefix+"security_info", ok)
        elif code == "HOLD_OWNER_ACL_PROTECTED":
            self.mark(prefix+"protected_dacl", ok)
        elif code in ("HOLD_OWNER_ACL_COUNT","HOLD_POLICY_ACL"):
            # Only a successful control/DACL test can reach string_sid(owner).
            # A matching owner is required to evaluate the single-ACE condition.
            if self.owner is None:
                self.mark(prefix+"dacl_control", False)
            elif not self.owner:
                self.mark(prefix+"owner_sid", False)
            else:
                self.mark(prefix+"ace_count", ok)
        elif code in ("HOLD_OWNER_ACE","HOLD_POLICY_ACE","HOLD_POLICY_ACCESS"):
            label = "ace_access" if "kind" in v else "ace_read"
            self.mark(prefix+(label if ok else ace_fault(v, directory)), ok)
        elif code == "HOLD_OWNER_PATH":
            self.mark(prefix+"type", ok)
        else:
            self.invalid = True

    def check(self, caller, code, ok):
        site = caller.f_code
        if site in (VERIFY, DATA):
            self.acl(caller, code, ok)
        elif site is SID and not ok:
            self.mark(self.stage+".sid_conversion", False)
        elif site is CHAIN and not ok:
            self.mark(self.stage+".chain", False)
        elif site is INVENTORY:
            v = caller.f_locals
            if code == "HOLD_POLICY_DIRECTORY_CHANGED":
                self.mark("directory."+(self.delta or "identity"), ok)
            elif code == "HOLD_POLICY_RESIDUE":
                self.mark("inventory."+("limit" if len(v["names"]) >= v["count"] else "name"), ok)
            elif code == "HOLD_POLICY_INVENTORY":
                self.mark("inventory."+("count" if len(v["names"]) != v["count"] else "lock"), ok)
            else:
                self.invalid = True
        elif site is SIGN and not ok:
            self.mark(SAMPLES[self.sample]+"."+entry_fault(caller.f_locals["s"]), False)
        elif site is READ:
            if code == "HOLD_POLICY_SIZE":
                self.mark("lock.size", ok)
            elif code in ("HOLD_POLICY_HANDLE","HOLD_POLICY_CHANGED"):
                if not ok and self.sample == 3 and "raw" in caller.f_locals and self.delta is None:
                    self.mark("read.length", False)
                else:
                    self.mark(SAMPLES[self.sample-1]+"."+(self.delta or "identity"), ok)
            else:
                self.invalid = True
        elif site is gate.__code__ and code == "HOLD_POLICY_LOCK":
            self.mark("lock.byte", ok)

    def trace(self, frame, event, arg):
        site = frame.f_code
        if site not in (NEED,SID,SIGN,IDENTITY,VERIFY,DATA,READ,INVENTORY):
            return None
        try:
            frame.f_trace_lines = False
            parent = frame.f_back
            if event == "call":
                if site is NEED:
                    self.check(parent, frame.f_locals["code"], bool(frame.f_locals["ok"]))
                elif site in (VERIFY,DATA):
                    self.owner = None
                    self.stage = "directory" if site is VERIFY else "lock"
                elif site is SIGN:
                    self.stage = SAMPLES[self.sample]
            elif event == "return" and arg is not None:
                if site is SID and parent.f_code in (VERIFY,DATA) and "ace" not in parent.f_locals:
                    self.owner = arg == parent.f_locals["self"].sid
                    prefix = "directory." if parent.f_code is VERIFY else "lock."
                    if parent.f_code is DATA:
                        self.mark(prefix+"dacl_present", True)
                    # Report a mismatch only if the original enclosing need rejects it.
                    if self.owner:
                        self.mark(prefix+"owner_sid", True)
                elif site is IDENTITY and parent.f_code is INVENTORY:
                    self.delta = difference(arg[:2], parent.f_locals["self"].directory)
                elif site is SIGN and parent.f_code is READ:
                    self.delta = difference(arg, parent.f_locals["before"]) if self.sample else None
                    self.mark(SAMPLES[self.sample]+".ordinary", True)
                    self.sample += 1
                    self.stage = ("lock", "read", "path_after", "byte")[self.sample-1]
            if event == "exception" and site in (DATA,VERIFY,READ,INVENTORY) and not self.failure:
                if isinstance(arg[1], OSError):
                    self.mark(self.stage+".os_error", False)
            if event == "return" and site is DATA and self.failure is None:
                self.stage = "open_handle"
            if event == "return" and site is VERIFY and self.failure is None:
                self.stage = "inventory"
        except Exception:
            self.invalid = True
        return self.trace

    def result(self, error):
        fault = self.failure
        if self.invalid or (fault and error is None):
            fault = "observer"
        elif error is not None and not fault:
            fault = self.stage+".exception"
        elif not fault and (self.sample != 4 or self.passed[-1:] != ["lock.byte"]):
            fault = "incomplete"
        category = ("NONE" if error is None else "DENIED" if isinstance(error, PermissionError)
                    else "OS" if isinstance(error, OSError) else "REJECTED" if isinstance(error, ValueError)
                    else "UNCONFIRMED")
        return dict(passed=self.passed, first_failure=fault or "NONE", error=category,
                    decision="HOLD" if fault else "NOT_REPRODUCED")


def gate(store):
    # Same lock-only checks as OwnedController._record, before any report export.
    store.inventory(1)
    raw, _ = ps.read_entry(store.path/ps.LOCK, store.acl, 1)
    ps.need(raw == b"0", "HOLD_POLICY_LOCK")


def observe(store, observer):
    ps.need(sys.gettrace() is None and sys.getprofile() is None, "HOLD_TRACE")
    observer.stage = "inventory"
    try:
        sys.settrace(observer.trace)
        gate(store)
    finally:
        sys.settrace(None)


def deny_mutation(event, args):
    # PolicyMemory._locked can otherwise remove a preexisting stage.
    if event in ("os.remove", "os.rename", "os.rmdir", "os.chmod", "os.chown", "os.truncate"):
        raise PermissionError("HOLD_MUTATION")


def run(o):
    env = os.environ
    ps.need(os.name == "nt" and sys.version_info[:2] == (3,12)
            and env["GITHUB_REPOSITORY"] == "AcoBenny/BCE-Studio"
            and env["GITHUB_REF"] == "refs/heads/the-impossible-dreams-about-me"
            and env["GITHUB_RUN_ATTEMPT"] == "1" and env["GITHUB_RUN_ID"].isascii()
            and env["GITHUB_RUN_ID"].isdigit() and env["G211R_HOST"] == "github-hosted"
            and pm is ps.product.pilot.pm, "HOLD_SCOPE")
    root = Path(env["RUNNER_TEMP"])/("G211R-policy-"+env["GITHUB_RUN_ID"])
    ps.safe_chain(root)
    o.stage = "private_scope"
    acl = ps.PolicyACL()
    acl.create_private(root)
    state = root/"state"
    state.mkdir()
    session = acl.new_root(state)
    workspace = session/"workspace"
    workspace.mkdir()
    store = ps.Store(workspace, create=True)
    o.mark("private_scope", True)
    o.stage = "ssd"
    volume = ps.require_ssd(store.path, root)
    o.mark("ssd", True)
    o.stage = "memory"
    memory = pm.PolicyMemory(store.path, volume)
    ps.need(memory.lock_path == store.path/ps.LOCK, "HOLD_BINDING")
    sys.addaudithook(deny_mutation)
    store.inventory(0)
    o.mark("empty", True)
    o.stage = "acquire"
    with memory._locked():
        o.mark("acquire", True)
        o.stage = "release"
    o.mark("release", True)
    observe(store, o)


if __name__ == "__main__":
    observer = Observer()
    try:
        run(observer)
    except Exception as exc:
        receipt = observer.result(exc)
    else:
        receipt = observer.result(None)
    print("G211R_LOCK " + json.dumps(receipt, sort_keys=True, separators=(",",":")), flush=True)
    # A reproduced rejection and a non-reproduction both leave qualification on HOLD.
    raise SystemExit(2 if receipt["decision"] == "HOLD" else 0)
