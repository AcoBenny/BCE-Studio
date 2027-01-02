"""Private offline gates. No job entry, model fetch, dispatch, retry or disposal authority."""
import hashlib
import re
from types import FunctionType

import g21_cancel_observer as native
import g21_1r_cleanup as cleanup
import g21_cpu_session as auth
from g21_portable_candidate import SOURCE, MANIFEST


def need(ok):
    if not ok:
        raise ValueError("HOLD_PORTABLE_EVIDENCE")


def private_seal(scope):
    from g21_portable_scope import canonical
    return hashlib.sha256(canonical([scope.binding, scope.sequence, scope.head, scope.expected])).digest()


def closed(controller, task):
    """Call on the owner side after the worker has returned. Never log the seal."""
    with controller.lock:
        turn = controller.turn
        need(turn.closed and turn.state == "CUSTODY_CLOSED" and controller.phase == "READY"
             and turn.worker is controller.thread and not controller.busy() and not controller.quarantined
             and controller.store.fd is None and turn.task == task == controller.task["id"]
             and turn.cancel is controller.cancel and turn.fence.attempts == 1
             and controller.task["release"] == "OWNED_JOB_EXIT")
        controller.store.unchanged()
        return private_seal(controller.scope)


def read_private(session=None):
    """Parent reader after external verification. Never call Scope.open or take owner.guard."""
    from g21_portable_scope import Scope, names, ps
    from g21_portable_store import Store

    class Reader(Scope):
        def open(self, *a, **k):
            raise ValueError("HOLD_READER")

        commit = open

        def layout(self):
            need(self.live)
            for path in (self.root,self.meta,self.policy,self.sessions):
                self.acl.verify(path,True)
            guard = self.meta/"owner.guard"
            self.acl.verify(guard,False)
            need(list(ps.signature(guard.lstat())) == self.binding["guard"])
            need(names(self.root,3) == {"ownership","policy","sessions"})
            if session is not None:
                need(session.parent == self.sessions and re.fullmatch("BCE-Genesis-Harness-[0-9a-f]{32}",session.name))
                self.acl.verify(session,True)
            need(names(self.sessions,1) == ({session.name} if session else set()))

    reader = Reader()
    try:
        folders = (reader.root,reader.meta,reader.policy,reader.sessions)
        ids = [reader.acl.pin_dir(folder,reader.stack) for folder in folders]
        reader.volume = ps.product.hd.windows_volume(reader.policy)
        need(ps.product.h.digest(reader.volume))
        guard = list(ps.signature((reader.meta/"owner.guard").lstat()))
        need(guard[2] == 0)
        reader.binding = dict(user=reader.acl.sid,folders=ids,guard=guard,volume=reader.volume)
        reader.live = True
        reader.restore()
        Store(reader)  # checks current inventory against independently decrypted records
        chain = []
        prev = None
        for i in range(reader.sequence+1):
            prev, _ = reader.read(i,prev)
            chain.append(prev)
        reader.check()
        need(chain[-1] == reader.head)
        return reader.expected, tuple(chain), private_seal(reader)
    finally:
        reader.close()


def profile(cap):
    # Bind the original validators privately to this distribution and its actual roster.
    expected = dict(auth.PROFILE,delivery="BCE_PORTABLE_CPU_EXPERIMENTAL",
                    auto_role=False, repeated_turns=True, policy_promotion=False)
    return FunctionType(auth.profile.__code__,dict(vars(auth),PROFILE=expected))(cap)


def preflight(http, port, api, owner, session, expected):
    def checked(status, key, extra=None):
        rc, obj = http(port,"GET","/v1/models",key,extra=extra,timeout=10)
        need(rc == status)
        return obj

    try:
        need(type(port) is int and 0 < port <= 65535 and type(api) is type(owner) is str
             and api and owner and api != owner)
        for status,key,extra,code in (
                (401,None,None,"HOLD_AUTH"), (401,owner,None,"HOLD_AUTH"),
                (403,api,{"Origin":"https://example.invalid"},"HOLD_ORIGIN")):
            need(checked(status,key,extra) == {"error":dict(type="bce_hold",code=code,message=code)})
        need(auth.exact(checked(200,api),auth.CATALOG))
        rc, cap = http(port,"GET","/v1/bce/capabilities",api,timeout=10)
        need(rc == 200 and profile(cap))
        need(session is not None and read_private(session) == expected)
        return "MATCH"
    except Exception:
        return "HOLD"


STEPS = ("fresh","unary","stream","exit_first","restart","cancel","exit_second","disposed")
WIRE = dict(stage="NONE", authenticated_stream=True, cancel_requests=1, cancel_http=202,
            accepted=True, cancel_error_without_finish_or_done=True, terminal_plan=True)


class Sequence:
    """Check private snapshots in one process. A mismatch latches HOLD. Never serialize this object."""
    def __init__(self):
        self.progress = []
        self.failure = None
        self.last = self.session = self.first = None

    def advance(self, step, *, session=None, seal=None, attestation=None):
        need(self.failure is None and len(self.progress) < len(STEPS))
        self.failure = STEPS[len(self.progress)]
        need(step == self.failure)
        active = step in ("fresh","unary","stream","restart","cancel")
        need(active == (session is not None))
        if step in ("fresh","restart"):
            need(session != self.first and seal is None)
            self.session = session
            if step == "fresh":
                self.first = session
        elif active:
            need(self.session == session and type(seal) is bytes)
        else:
            need(seal is None)
        current = read_private(session)
        inv, chain, digest = current
        reports, lock = inv["reports"], inv["lock"]
        if step == "fresh":
            need(not reports and lock[2] == 0 and len(chain) == 1)
        elif step in ("unary","stream"):
            previous, old_chain, _ = self.last
            need(lock == previous["lock"][:2]+[1] and seal == digest)
            need(chain[:len(old_chain)] == old_chain and len(chain) == (3 if step=="unary" else 4))
            need(len(reports) == len(previous["reports"])+1
                 and all(reports.get(k)==v for k,v in previous["reports"].items()))
        else:
            need(current == self.last)
        if step in ("fresh","restart"):
            need(admission(attestation["admission"]) in ("SSD_SAME_VOLUME","TRIAL_CIM0_SAME_VOLUME"))
            need(auth.exact(attestation,dict(source=SOURCE, manifest=MANIFEST, admission=attestation["admission"],
                  preflight="MATCH", isolated=True, owner_exclusive=True, model_verified=True)))
        elif step in ("exit_first","exit_second"):
            need(set(attestation) == {"cleanup","shutdown","exit","absent"})
            need(cleanup.observation(cleanup.bounded_trace(attestation["cleanup"])) == ("NONE",True))
            need(attestation["shutdown"] is True and attestation["absent"] is True
                 and type(attestation["exit"]) is int and attestation["exit"] == 0)
        elif step == "cancel":
            need(seal == digest and set(attestation) == {"order","wire"})
            need(native.assess(attestation["order"]) == ("NONE",True)
                 and auth.exact(attestation["wire"], WIRE))
        elif step in ("unary","stream"):
            need(auth.exact(attestation,dict(stream=step=="stream", real_dispatches=1, attempts=1,
                 release="OWNED_JOB_EXIT", effect="COMPLETION_OBSERVED", wire_verified=True,
                 report_bound=True, promoted=False)))
        else:
            need(auth.exact(attestation,dict(package_absent=True,temporary_model_absent=True,
                                             foreign_data_removed=False)))
        self.last = current
        self.progress.append(step)
        self.failure = None

    def projection(self):
        return dict(checks={name:"MATCH" if name in self.progress else "HOLD" if name==self.failure
                            else "NOT_OBSERVED" for name in STEPS},
                    scope="STRUCTURAL_ONLY", authority=False, qualification="HOLD")


def admission(row):
    """Functional trial only. Keep an unconfirmed medium distinct from SSD."""
    expected = dict(ssd="RETURNED", discovery="RETURNED", command="SSD", storage_calls=1,
                    medium="SSD", cpu_identity="PRESENT", volume_identity="PRESENT",
                    native_match="MATCH", first_failure="NONE")
    if auth.exact(row,expected):
        return "SSD_SAME_VOLUME"
    expected.update(command="UNSPECIFIED",medium="UNKNOWN")
    return "TRIAL_CIM0_SAME_VOLUME" if auth.exact(row,expected) else "HOLD"


CIM_HOLDS = frozenset(("UNSPECIFIED","SCM","OTHER","INVALID_TYPE","MISSING","CONFLICT"))


def setup_trace(service, scope, model):
    """Adapt only the observer's caller bindings. Use as a context manager on the owner."""
    from contextlib import contextmanager
    import sys
    import g21_setup_observer as d
    import g21_portable_scope as private

    class Setup(d.Owner):
        def enter(self, site, frame):
            caller, v = frame.f_back, frame.f_locals
            if site == "ssd":
                need(caller.f_code is private.Scope.open.__code__ and caller.f_locals["self"] is scope
                     and v["path"] == scope.root.parent and v["model_parent"] == model.parent
                     and self.d["ssd"] == d.NA)
                self.d["ssd"] = "ENTERED"
                return True
            if self.d["ssd"] != "ENTERED":
                return False
            if site in ("native","discovery"):
                if caller.f_code is not self.require:
                    return False
                need(v["folder"] == (model.parent if site=="native" else scope.root.parent))
                need(site not in self.counts)
                self.counts[site] = 1
                return True
            return site in ("collect","identity","command","json") and super().enter(site,frame)

        progress = (0, False)

        def leave(self, site, frame, result):
            if site == "command":
                self.progress = storage_prefix(frame.f_locals.get("marks",b""))
            if (site == "json" and self.d["command"] == d.NA
                    and frame.f_locals.get("storage") is True and type(result) is dict
                    and result.get("media") in CIM_HOLDS):
                self.d["command"] = result["media"]
            super().leave(site, frame, result)

        def receipt(self):
            data = self.d
            need(not self.failed and data["ssd"] in ("RETURNED","RAISED")
                 and data["discovery"] in ("RETURNED","COLLECT_FAILED","FAILED")
                 and data["storage_calls"] in (0,1) and data["command"] in (d.COMMANDS | CIM_HOLDS)
                 and bool(data["storage_calls"]) == (data["command"] != d.NA))
            failure = {"FAILED":"discovery","COLLECT_FAILED":"collect"}.get(data["discovery"],"NONE")
            for key, expected, allowed in (
                ("medium","UNKNOWN" if data["command"]=="UNSPECIFIED" else "SSD",("SSD","HDD","UNKNOWN")),
                ("cpu_identity","PRESENT",("PRESENT","ABSENT")),
                ("volume_identity","PRESENT",("PRESENT","ABSENT")),
                ("native_match","MATCH",("MATCH","UNAVAILABLE","DIFFERENT","FAILED"))):
                if failure == "NONE":
                    need(data[key] in allowed)
                    if data[key] != expected:
                        failure = key
                elif key == "medium" and failure == "collect":
                    need(data[key] == "UNKNOWN")
                else:
                    need(data[key] == d.NA)
            need((failure == "NONE") == (data["ssd"] == "RETURNED"))
            if data["discovery"] == "RETURNED":
                media = data["command"] if data["command"] in ("SSD","HDD") else "UNKNOWN"
                need(media == data["medium"])
            return dict({k:data[k] for k in ("ssd","discovery","command","storage_calls",
                        "medium","cpu_identity","volume_identity","native_match")}, first_failure=failure)

    @contextmanager
    def watch():
        previous = sys.gettrace()
        need(previous is None or isinstance(previous,d.cleanup.CleanupObserver))
        observer = Setup(service,private.ps,scope.sessions,previous)
        try:
            sys.settrace(observer.trace)
            yield observer
        finally:
            sys.settrace(previous)
    return watch()


# Only an ordered prefix and a validated refusal bit cross the private pipe.
OPERATIONS = ("startup","storage_import","folder","get_volume","get_partition",
              "get_disk","get_physical_disk","unique_id","media_type","json")
CODES = "SIFVPDHUMJ"
FRAMES = tuple((k+suffix+";").encode() for k in CODES for suffix in "+-")


def storage_prefix(raw):
    if type(raw) is not bytes or len(raw)>64:
        return -1,False
    for i,frame in enumerate(FRAMES):
        if not raw or len(raw)<3 and frame.startswith(raw):
            return i,False
        if not raw.startswith(frame):
            for k in "FVPDU":
                if i == 2*CODES.index(k)+(1 if k=="F" else 2) and raw==(k+"!;").encode():
                    return i,True
            return -1,False
        raw = raw[3:]
    return (len(FRAMES),False) if not raw else (-1,False)


def storage_report(count, refused, command):
    need(type(count) is int and -1<=count<=len(FRAMES) and type(refused) is bool)
    need(not refused or (count in (5,8,10,12,16) and command=="PROCESS_ERROR"))
    i = max(count,0)//2
    gate = ("folder" if count==5 else OPERATIONS[i-1]) if refused else "NONE"
    return dict(frames=count, last_return=OPERATIONS[i-1] if i else "UNOBSERVED",
                first_unconfirmed=OPERATIONS[i] if i<len(OPERATIONS) else "NONE",
                entered=OPERATIONS[i] if count>0 and count%2 else "UNOBSERVED",
                rejected=gate)
