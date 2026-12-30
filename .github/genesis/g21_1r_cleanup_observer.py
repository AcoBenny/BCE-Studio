"""Opt-in diagnostic for a future isolated G21.1R owner process. No launch or cleanup authority."""
from contextlib import contextmanager
import dis
import errno
import hashlib
import os
from pathlib import Path
import re
import stat
import sys

PINS = {
    "portable_service": "e4f2d2bd4bd537f3b26c3459fdd3e84a24a5a82d743a7920d7767630079416f6",
    "portable_acl": "3b67c9726519f646f5268920d803086474af61fb161971a38e023934ce14912d",
    "portable_manifest": "adb1c6bf244f75b6248e091da4afee730303b7183f98b87739ba2fe3c673c0cf",
}
CREDENTIALS = {"session.json": "api", "owner.json": "owner"}
LIMIT = 64


def failure(exc):
    if isinstance(exc, OSError):
        return {errno.ENOTEMPTY: "NOT_EMPTY", errno.EACCES: "ACCESS_DENIED",
                errno.ENOENT: "NOT_FOUND"}.get(exc.errno, "OS_ERROR")
    return "CHECK_FAILED"


def presence(path, safe_chain):
    try:
        safe_chain(path)
        path.lstat()
        return "PRESENT"
    except FileNotFoundError:
        return "ABSENT"
    except (OSError, ValueError):
        return "UNKNOWN"


def credential_state(session, safe_chain):
    # Both names are probed independently even when the owner reports a residual.
    return {key: presence(session / name, safe_chain) for name, key in CREDENTIALS.items()}


def owner_evidence(cleanup, session, safe_chain):
    states = credential_state(session, safe_chain)
    absent = all(value == "ABSENT" for value in states.values())
    return dict(credentials=states, absence_confirmed=absent,
                cleanup_confirmed=cleanup == "PASS" and absent)


def directory_state(folder, policy, safe_chain):
    state = presence(folder, safe_chain)
    if state != "PRESENT":
        return {"state": state}
    counts = dict(lock=0, report=0, other=0)
    try:
        safe_chain(folder)
        with os.scandir(folder) as entries:
            for index, entry in enumerate(entries):
                if index == LIMIT:
                    return {"state": "TRUNCATED", **counts}
                kind = "other"
                if policy:
                    info = entry.stat(follow_symlinks=False)
                    if stat.S_ISREG(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 1024:
                        if entry.name == "ann-policy.lock":
                            kind = "lock"
                        elif re.fullmatch(r"bce-ann-preflight-[0-9a-f]{32}\.json", entry.name):
                            kind = "report"
                counts[kind] += 1
        return {"state": "PRESENT", **counts}
    except (OSError, ValueError):
        return {"state": "UNKNOWN"}


class CleanupObserver:
    """Trace original calls only. No replacements, deletion, ACL writes or credential reads."""

    def __init__(self, service, state_parent):
        self.service = service
        self.parent = state_parent
        self.session = None
        self.paths = {}
        self.data = dict(calls=0, errors=0, operations={}, cleanup="UNOBSERVED")

    def __call__(self, frame, event, arg):
        if event != "call":
            return None
        try:
            code = frame.f_code
            caller = frame.f_back
            cleanup = self.service.cleanup.__code__
            acl = self.service.WindowsACL
            if code is cleanup:
                self.data["calls"] += 1
                local = frame.f_locals
                s = local["session"]
                work = s / "workspace"
                if (self.data["calls"] != 1 or s.parent != self.parent
                        or not self.service.SESSION_NAME.fullmatch(s.name)
                        or local["workspace"] != work or set(local["created"]) != set(CREDENTIALS)):
                    self.data["errors"] += 1
                    return None
                self.session = s
                self.paths = {s: "session", work: "workspace", work/"work": "work",
                              work/"policy": "policy", **{s/n: k for n, k in CREDENTIALS.items()}}
                return self._result
            if self.session is None or self.data["calls"] != 1 or caller is None:
                return None
            if caller.f_code is cleanup:
                operations = {acl.verify.__code__: "acl", acl.remove.__code__: "remove",
                              self.service.safe_chain.__code__: "chain", Path.rmdir.__code__: "rmdir"}
                scope = ""
            elif (caller.f_code is acl.remove.__code__ and caller.f_back is not None
                  and caller.f_back.f_code is cleanup):
                operations = {acl.verify.__code__: "acl", acl.identity.__code__: "identity",
                              Path.unlink.__code__: "unlink"}
                scope = self.paths[caller.f_locals["path"]] + "."
            else:
                return None
            if code not in operations:
                return None
            path = frame.f_locals.get("path", frame.f_locals.get("self"))
            target = self.paths[path]
            if scope:
                if scope != target + "." and target != "session":
                    self.data["errors"] += 1
                    return None
                key = scope + ("parent_" if target == "session" else "") + operations[code]
            else:
                key = target + "." + operations[code]
            expected = caller.f_locals["identity"] if code is acl.identity.__code__ else None
            return self._operation(key, expected)
        except Exception:
            self.data["errors"] += 1
            return None

    def _result(self, frame, event, arg):
        if event == "return":
            self.data["cleanup"] = arg if type(arg) is bool else "UNCONFIRMED"
        return self._result

    def _operation(self, key, expected):
        ops = self.data["operations"]
        if key in ops:
            self.data["errors"] += 1
        ops[key] = "ENTERED"

        def observe(frame, event, arg):
            try:
                if event == "exception":
                    ops[key] = failure(arg[1])
                # Python emits return(None) for both normal and exceptional exits.
                # A caught exception inside safe_chain is not a failed operation.
                elif event == "return" and dis.opname[frame.f_code.co_code[frame.f_lasti]] in (
                        "RETURN_VALUE", "RETURN_CONST"):
                    if key.endswith(".identity"):
                        ops[key] = "MATCH" if type(arg) is tuple and arg == expected else "MISMATCH"
                    else:
                        ops[key] = "RETURNED"
            except Exception:
                self.data["errors"] += 1
            return observe
        return observe

    def finish(self):
        if self.session is None or self.data["calls"] != 1:
            return
        safe = self.service.safe_chain
        self.data["credentials"] = credential_state(self.session, safe)
        if self.data["operations"].get("session.acl") != "RETURNED":
            return
        self.data["directories"] = {key: directory_state(path, key == "policy", safe)
                                    for path, key in self.paths.items() if key not in CREDENTIALS.values()}


@contextmanager
def watch(service, bundle, state_parent):
    """Use only inside a verified job-owned launcher around the original main call."""
    if sys.gettrace() is not None or sys.getprofile() is not None:
        raise ValueError("HOLD_EXISTING_OBSERVER")
    if service is not sys.modules.get("portable_service") or not state_parent.is_absolute():
        raise ValueError("HOLD_OBSERVER_SCOPE")
    service.safe_chain(state_parent)
    for name, digest in PINS.items():
        path = bundle / "docs/nexus-x10/genesis" / (name + ".py")
        if Path(sys.modules[name].__file__).resolve() != path.resolve() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("HOLD_OBSERVER_SOURCE")
    observer = CleanupObserver(service, state_parent)
    try:
        sys.settrace(observer)
        yield observer.data
    finally:
        sys.settrace(None)
        try:
            observer.finish()
        except Exception:
            observer.data["errors"] += 1
