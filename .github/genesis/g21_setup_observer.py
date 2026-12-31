"""Owner-thread diagnostics for the pinned integrated launcher. No probe or disposal authority."""
from contextlib import contextmanager
import dis
import os
import subprocess
import sys

import g21_1r_cleanup_observer as cleanup
import g21_real_observer as real

NA = "UNOBSERVED"
GATES = ("medium", "cpu_identity", "volume_identity", "native_match", "local_path")
COMMANDS = {NA, "UNAVAILABLE", "TIMEOUT", "PROCESS_ERROR", "OUTPUT_LIMIT", "JSON_ABSENT",
            "JSON_INVALID", "MEDIA_ABSENT", "MEDIA_UNRECOGNIZED", "SSD", "HDD"}
PRESENCE = {"ABSENT", "PRESENT", "UNKNOWN"}
CREDENTIAL = {"NOT_CREATED", "REMOVED", "RESIDUAL", "UNKNOWN"}
DIRECTORIES = {"session", "workspace", "policy", "work"}


def check(condition):
    if not condition:
        raise ValueError("HOLD_SETUP_OBSERVATION")


def initial():
    return dict(ssd=NA, discovery=NA, command=NA, storage_calls=0, medium=NA,
                cpu_identity=NA, volume_identity=NA, native_match=NA, local_path=NA,
                configured=False, startup=None)


def bounded(d, stage):
    """Validate the entire projection before logging. Infer no skipped truth values."""
    check(type(d) is dict and set(d) == set(initial()) and type(d["configured"]) is bool)
    check(stage in ("setup", "private_store", "ssd", "configured")
          and d["configured"] == (stage == "configured"))
    check(d["ssd"] in (NA, "RAISED", "RETURNED")
          and d["discovery"] in (NA, "FAILED", "COLLECT_FAILED", "RETURNED")
          and type(d["storage_calls"]) is int and d["storage_calls"] in (0, 1)
          and d["command"] in COMMANDS and bool(d["storage_calls"]) == (d["command"] != NA))
    check(d["medium"] in (NA, "UNKNOWN", "HDD", "SSD")
          and d["cpu_identity"] in (NA, "ABSENT", "PRESENT")
          and d["volume_identity"] in (NA, "ABSENT", "PRESENT")
          and d["native_match"] in (NA, "MATCH", "DIFFERENT", "UNAVAILABLE", "FAILED")
          and d["local_path"] in (NA, "FAILED", "BOUND"))
    check((stage in ("ssd", "configured")) == (d["ssd"] != NA))
    check((d["ssd"] == NA) == (d["discovery"] == NA))
    if d["discovery"] == NA:
        check(not d["storage_calls"])
    if d["discovery"] == "RETURNED":
        expected = d["command"] if d["command"] in ("SSD", "HDD") else "UNKNOWN"
        check(d["medium"] == expected)
    if d["discovery"] == "COLLECT_FAILED":
        # discover() caught the exception and still returned its normalized host.
        check(d["medium"] == "UNKNOWN")
    passed = d["discovery"] in ("RETURNED","COLLECT_FAILED")
    failure = "discovery" if not passed else "NONE"
    for key, success in zip(GATES, ("SSD", "PRESENT", "PRESENT", "MATCH", "BOUND")):
        if key == "local_path":
            check(passed == (d["ssd"] == "RETURNED"))
        check((d[key] != NA) == passed)
        if passed and d[key] != success:
            failure, passed = key, False
    check(passed == d["configured"])
    early = d["startup"]
    if early is not None:
        check(type(early) is dict and set(early) == {"credentials","directories","store","cleanup","disposal"})
        check(type(early["credentials"]) is dict and set(early["credentials"]) == {"api","owner"}
              and all(x in CREDENTIAL for x in early["credentials"].values()))
        check(type(early["directories"]) is dict and set(early["directories"]) == DIRECTORIES
              and all(x in PRESENCE for x in early["directories"].values()))
        check(early["store"] in ("CREATED_EMPTY","CONTAMINATED","UNKNOWN")
              and early["cleanup"] in ("RETURNED_TRUE","RETURNED_FALSE","UNKNOWN")
              and early["disposal"] == "WITHHELD")
        # Owner is written second. A registered owner implies the full two-file path.
        if not passed:
            check("REMOVED" not in early["credentials"].values())
        check(early["credentials"]["owner"] != "REMOVED")
        if early["directories"]["workspace"] == "ABSENT":
            check(all(early["directories"][name] != "PRESENT" for name in ("work","policy")))
        if early["directories"]["session"] == "ABSENT":
            check("RESIDUAL" not in early["credentials"].values()
                  and "PRESENT" not in early["directories"].values())
    if not passed:
        check(early is not None)
    elif early is not None:
        failure = "credential_startup"
    if d["discovery"] == "COLLECT_FAILED":
        failure = "collect"
    if d["ssd"] == NA:
        failure = stage
    return dict(d, first_failure=failure)


def returned(frame):
    return dis.opname[frame.f_code.co_code[frame.f_lasti]] in ("RETURN_VALUE", "RETURN_CONST")


class Owner:
    def __init__(self, service, policy, state, previous):
        self.service, self.state, self.previous = service, state, previous
        self.ssd = real.Witness(policy)
        hd = policy.product.hd
        self.config = service.e.Controller.configure.__code__
        self.require = policy.require_ssd.__code__
        self.clean = service.cleanup.__code__
        self.sites = {self.config:"configure", self.require:"ssd", hd.discover.__code__:"discovery",
                      hd.WindowsProbe.collect.__code__:"collect", hd.command.__code__:"command",
                      hd.parse_json.__code__:"json", policy.product.h.digest.__code__:"identity",
                      hd.windows_volume.__code__:"native", policy.product.local_path.__code__:"path",
                      service.WindowsACL.write.__code__:"write", service.WindowsACL.remove.__code__:"remove",
                      self.clean:"cleanup"}
        self.d = initial()
        self.stage = self.store = self.session = None
        self.writes, self.removed = {}, {}
        self.failed = self.collect_failed = False
        self.counts = {}

    def trace(self, frame, event, arg):
        # Chain the pinned cleanup trace, including its frame-specific return handler.
        prior = self.previous(frame, event, arg) if self.previous else None
        site = self.sites.get(frame.f_code)
        if not site or self.failed:
            return prior
        try:
            if not self.enter(site, frame):
                return prior
        except Exception:
            self.failed = True
            return prior

        def observe(f, e, value):
            nonlocal prior
            if prior:
                prior = prior(f,e,value)
            try:
                if e == "exception" and site == "command":
                    exc = value[1]
                    self.d["command"] = ("TIMEOUT" if isinstance(exc,subprocess.TimeoutExpired)
                                         else "UNAVAILABLE" if isinstance(exc,FileNotFoundError)
                                         else "PROCESS_ERROR")
                if e == "return":
                    self.leave(site,f,value)
            except Exception:
                self.failed = True
            return observe
        return observe

    def enter(self, site, frame):
        caller = frame.f_back
        code = caller.f_code
        v, d = frame.f_locals, self.d
        if site == "configure":
            session = v["self"].workspace.parent
            check(session.parent == self.state and self.service.SESSION_NAME.fullmatch(session.name))
            self.session = session
        elif site == "ssd":
            check(code is self.config and v["model_parent"] == self.state.parent)
            self.store = caller.f_locals["self"].store
            check(self.store.creator and v["path"] == self.store.path)
            d["ssd"] = "ENTERED"
        elif site == "path":
            if code is not self.config:
                return False
            check(d["ssd"] == "RETURNED" and v["value"] == str(self.store.path) and v["directory"] is True)
        elif site in ("identity","native","discovery"):
            if code is not self.require:
                return False
            if site == "discovery":
                check(v["folder"] == self.store.path)
            if site == "identity":
                site = "cpu_identity" if d["cpu_identity"] == NA else "volume_identity"
            if site == "native":
                check(v["folder"] == self.state.parent)
        elif site in ("collect","command","json"):
            if d["ssd"] != "ENTERED":
                return False
            if site != "collect":
                script = caller.f_locals.get("script")
                if type(script) is not str or "Get-Volume -FilePath" not in script:
                    return False
                if site == "command":
                    check(v["name"] == "powershell.exe" and v["args"][-1] == script)
                    d["storage_calls"] += 1
        elif site == "write":
            path = v["path"]
            check(path.parent == self.session and path.name in cleanup.CREDENTIALS
                  and path.name not in self.writes)
            self.writes[path.name] = None
            return True
        elif site == "remove":
            path = v["path"]
            check(code is self.clean and path.parent == self.session and path.name in cleanup.CREDENTIALS
                  and path.name not in self.removed)
            return True
        elif site == "cleanup":
            check(v["session"] == self.session and v["workspace"] == self.session/"workspace")
            check(set(v["created"]) <= set(cleanup.CREDENTIALS))
        self.counts[site] = self.counts.get(site,0) + 1
        check(self.counts[site] == 1)
        return True

    def leave(self, site, frame, result):
        v, d, ok = frame.f_locals, self.d, returned(frame)
        if site == "configure":
            ctrl = v["self"]
            self.stage = ctrl.stage
            d["configured"] = bool(ok and self.stage == "configured" and ctrl.store is self.store
                                   and ctrl.config["policy"] == self.store.path)
        elif site == "command":
            if result is None and d["command"] == NA:
                d["command"] = "UNAVAILABLE" if not v.get("exe") else "OUTPUT_LIMIT"
            elif result is not None and not result.strip():
                d["command"] = "JSON_ABSENT"
        elif site == "json" and d["command"] == NA:
            if type(result) is not dict:
                d["command"] = "JSON_INVALID"
            else:
                media = result.get("media")
                d["command"] = (media if media in ("SSD","HDD") else
                                "MEDIA_ABSENT" if media in (None,"") else "MEDIA_UNRECOGNIZED")
        elif site == "collect":
            self.collect_failed = not ok
        elif site == "discovery":
            d["discovery"] = ("FAILED" if not ok or type(result) is not dict else
                              "COLLECT_FAILED" if self.collect_failed else "RETURNED")
        elif site == "identity":
            key = "cpu_identity" if d["cpu_identity"] == NA else "volume_identity"
            check(ok and type(result) is bool)
            d[key] = "PRESENT" if result else "ABSENT"
        elif site == "native":
            d["native_match"] = ("FAILED" if not ok else "UNAVAILABLE" if result is None else
                                 "MATCH" if result == frame.f_back.f_locals["volume"] else "DIFFERENT")
        elif site == "ssd":
            d["ssd"] = "RETURNED" if ok else "RAISED"
            if d["discovery"] in ("RETURNED","COLLECT_FAILED"):
                self.ssd.record("ssd",v,result)
                proof = self.ssd.data
                d["medium"] = proof["medium"]
                for key in ("cpu_identity","volume_identity"):
                    if d[key] != NA:
                        check(proof[key] == (d[key] == "PRESENT"))
                check(proof["native_match"] == ok)
        elif site == "path":
            d["local_path"] = "BOUND" if ok and result == self.store.path else "FAILED"
        elif site == "write" and ok:
            check(type(result) is tuple and len(result) == 4)
            self.writes[v["path"].name] = result
        elif site == "remove" and ok:
            self.removed[v["path"].name] = v["identity"]
        elif site == "cleanup" and len(v["created"]) < 2:
            d["startup"] = self.startup(v["created"],result if ok else None)

    def startup(self, created, result):
        safe = self.service.safe_chain
        session, work = self.session, self.session/"workspace"
        states = cleanup.credential_state(session,safe)
        for name, key in cleanup.CREDENTIALS.items():
            state = states[key]
            if state == "PRESENT":
                states[key] = "RESIDUAL"
            elif state == "ABSENT" and name not in self.writes and name not in created:
                states[key] = "NOT_CREATED"
            elif (state == "ABSENT" and self.writes.get(name) is not None
                  and self.writes[name] == created.get(name) == self.removed.get(name)):
                states[key] = "REMOVED"
            else:
                states[key] = "UNKNOWN"
        dirs = {key:cleanup.presence(path,safe) for key,path in
                (("session",session),("workspace",work),("policy",work/"policy"),("work",work/"work"))}
        store = "UNKNOWN"
        if self.store is not None and self.store.creator:
            try:
                s = self.store
                s.acl.verify(s.path,True)
                check(s.acl.identity(s.path)[:2] == s.directory)
                with os.scandir(s.path) as entries:
                    dirty = next(entries,None) is not None
                if dirty:
                    store = "CONTAMINATED"
                else:
                    s.inventory(0)
                    store = "CREATED_EMPTY"
            except (OSError,ValueError):
                pass
        return dict(credentials=states,directories=dirs,store=store,disposal="WITHHELD",
                    cleanup="RETURNED_TRUE" if result is True else "RETURNED_FALSE" if result is False else "UNKNOWN")

    def receipt(self):
        check(not self.failed and self.counts.get("cleanup") == 1)
        bounded(self.d,self.stage)
        return self.d


@contextmanager
def watch(service, policy, state):
    previous = sys.gettrace()
    check(previous is None or isinstance(previous,cleanup.CleanupObserver))
    observer = Owner(service,policy,state,previous)
    try:
        sys.settrace(observer.trace)
        yield observer
    finally:
        sys.settrace(previous)
