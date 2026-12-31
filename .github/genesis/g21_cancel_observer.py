"""One private streaming owner. Observe original code objects without replacing calls."""
from contextlib import contextmanager
import threading
from types import CodeType

ORDER = ("lease", "template", "tokens", "completion", "native_post", "reader",
         "nonterminal_content", "cancel_request", "event_set", "native_cancel",
         "native_return", "process_exit", "empty_job", "handles_closed", "task_exit")
EXTRA = {"live_at_cancel", "stop_requested", "terminal_sse", "reader_exit"}
ERRORS = set(ORDER) | EXTRA | {"observer", "duplicate", "NONE", "binding", "unconfirmed"}
EFFECTS = {"HOLD_UNKNOWN_EFFECT", "COMPLETION_OBSERVED", "NOT_RUN", "ATTEMPTED", "UNOBSERVED"}
STATUSES = {"HOLD_PILOT", "HOLD_RESOURCE_PLAN", "HOLD_CONTROLLER_UNKNOWN",
            "PILOT_COMPLETION_RELEASE_PASS", "UNOBSERVED"}


def check(condition, label):
    if not condition:
        raise ValueError(label)


def validate(d):
    check(type(d) is dict and set(d) == {"events","fault","attempts","real_dispatches","effect",
                                         "status","owned_exit","task_bound","signal_count"}, "observer")
    events = d["events"]
    check(type(events) is list and len(events) <= len(ORDER)+len(EXTRA)
          and all(type(e) is str and e in ORDER+tuple(EXTRA) for e in events)
          and len(set(events)) == len(events) and d["fault"] in ERRORS
          and d["effect"] in EFFECTS and d["status"] in STATUSES
          and all(type(d[k]) is bool for k in ("owned_exit","task_bound"))
          and all(type(d[k]) is int and 0 <= d[k] <= 2 for k in ("attempts","signal_count"))
          and (d["real_dispatches"] is None or
               (type(d["real_dispatches"]) is int and d["real_dispatches"] in (0,1))), "observer")
    return d


def ordered(events, names):
    return all(name in events for name in names) and [e for e in events if e in names] == list(names)


def assess(d):
    validate(d)
    events = d["events"]
    release = d["owned_exit"] and d["task_bound"] and ordered(events, ORDER[-4:])
    if d["fault"] != "NONE":
        return d["fault"], release
    for i, name in enumerate(ORDER):
        if not ordered(events, ORDER[:i+1]):
            return name, release
    for name in ("live_at_cancel","stop_requested","reader_exit"):
        if name not in events:
            return name, release
    if "terminal_sse" in events:
        return "terminal_sse", release
    if not ordered(events, ("event_set","live_at_cancel","native_return")):
        return "live_at_cancel", release
    if not ordered(events, ("event_set","reader_exit","native_return")):
        return "reader_exit", release
    if not (release and d["attempts"] == d["signal_count"] == 1 and d["status"] == "HOLD_PILOT"
            and d["effect"] == "HOLD_UNKNOWN_EFFECT" and d["real_dispatches"] is None):
        return "unconfirmed", release
    return "NONE", release


def nested(code, name):
    found, = [c for c in code.co_consts if isinstance(c, CodeType) and c.co_name == name]
    return found


class Witness:
    def __init__(self, gateway, signal):
        self.gateway, self.signal = gateway, signal
        pilot, cold = gateway.pilot, gateway.cold
        self.reader = gateway.launch.membership.MemberReader(pilot.real)
        self.server = self.controller = self.lease = self.cancel = None
        self.fence = self.job = self.proc = None
        self.data = dict(events=[], fault="NONE", attempts=0, signal_count=0, task_bound=False,
                         owned_exit=False, status="UNOBSERVED", effect="UNOBSERVED", real_dispatches=None)
        self.stream = pilot.chat.stream_completion.__code__
        self.post = pilot.cancellable_post.__code__
        self.execute = cold.Controller._execute.__code__
        self.monitor = nested(self.post, "monitor")
        self.call = nested(self.post, "call")
        self.cancelled = nested(self.call, "<lambda>")
        self.sites = {
            gateway.Server.start.__code__: "start", gateway.NativeFence.post.__code__: "fence",
            self.post: "post", self.stream: "reader", nested(self.execute, "emit"): "piece",
            cold.Server.cancel.__code__: "cancel", threading.Event.set.__code__: "set",
            threading.Event.is_set.__code__: "seen", pilot.SuspendedProcess.wait.__code__: "wait",
            pilot.real.WinJob.close.__code__: "empty", pilot.SuspendedProcess.close.__code__: "closed",
            self.execute: "task", cold.Handler.turn.__code__: "turn",
        }

    def mark(self, name):
        events = self.data["events"]
        check(name not in events, "duplicate")
        events.append(name)

    def fail(self, label):
        if self.data["fault"] == "NONE":
            self.data["fault"] = label if label in ERRORS else "observer"

    def trace(self, frame, event, result):
        try:
            site = self.sites.get(frame.f_code)
            if not site:
                return None
            if event == "call":
                if site in ("set","seen") and frame.f_locals["self"] is not self.cancel:
                    return None
                frame.f_trace_lines = site == "reader"
            if event == "line":
                row = frame.f_locals.get("event")
                if type(row) is dict and row.get("stop") is True and "terminal_sse" not in self.data["events"]:
                    self.mark("terminal_sse")
                    self.fail("terminal_sse")
            elif event in ("call","return"):
                self.visit(site, frame, event, result)
        except Exception as exc:
            self.fail(exc.args[0] if type(exc) is ValueError and exc.args else "observer")
        return self.trace

    def visit(self, site, frame, event, result):
        v, caller = frame.f_locals, frame.f_back
        obj = v.get("self")
        d = self.data
        enter = event == "call"
        if site == "start" and not enter:
            lease, hold = result
            check(lease and not hold and obj.active is lease and obj.last == (v["request_id"],lease.task)
                  and lease.request == v["request_id"] and v["body"]["stream"] is True, "lease")
            self.server, self.lease, self.controller = obj, lease, obj.controller
            self.cancel = self.controller.cancel
            check(self.controller.task["id"] == lease.task and not self.cancel.is_set(), "lease")
            self.mark("lease")
        elif site == "fence":
            path = v["path"]
            if path == "/apply-template" and not enter:
                check(obj.template and result and v["cancel"] is self.cancel, "template")
                self.fence = obj
                self.mark("template")
            elif path == "/tokenize" and not enter:
                check(obj is self.fence and obj.tokens and result, "tokens")
                self.mark("tokens")
            elif path == "/completion" and enter:
                d["attempts"] = min(2, d["attempts"]+1)
                check(obj is self.fence and caller.f_code is self.gateway.pilot._engine.__code__
                      and caller.f_locals["assigned"] and obj.job is v["job"] is caller.f_locals["job"]
                      and v["cancel"] is self.cancel is caller.f_locals["cancel"]
                      and obj.tokens == v["body"]["prompt"] and obj.request.stream, "completion")
                self.job, self.proc = obj.job, caller.f_locals["proc"]
                self.mark("completion")
        elif site == "post" and v["path"] == "/completion":
            if enter:
                check(caller.f_code is self.gateway.NativeFence.post.__code__
                      and caller.f_locals["self"] is self.fence and self.fence.attempts == 1
                      and v["job"] is self.job and v["cancel"] is self.cancel, "native_post")
                self.mark("native_post")
            else:
                self.mark("native_return")
        elif site == "reader":
            if enter:
                check(caller.f_code is self.call and caller.f_back.f_code is self.post
                      and caller.f_back.f_locals["job"] is self.job
                      and caller.f_locals["cancel"] is self.cancel, "reader")
                self.mark("reader")
            else:
                self.mark("reader_exit")
        elif site == "piece" and enter and not d["signal_count"]:
            row = caller.f_locals.get("event")
            check(caller.f_code is self.stream and type(row) is dict and row.get("stop") is False
                  and v["piece"] and row["content"] == v["piece"] and obj is self.controller
                  and v["taskid"] == self.lease.task and not self.cancel.is_set(), "nonterminal_content")
            self.mark("nonterminal_content")
            if d["fault"] == "NONE" and d["events"] == list(ORDER[:7]):
                d["signal_count"] = 1
                self.signal(True)
        elif site == "turn":
            if enter:
                check(v["lease"] is self.lease and obj.server is self.server and v["stream"], "binding")
            elif not d["signal_count"]:
                self.signal(False)
        elif site == "cancel":
            if enter:
                check(obj is self.server and obj.active is self.lease and v["request_id"] == self.lease.request
                      and not self.lease.cancelled and not self.lease.sealed
                      and caller.f_code is self.gateway.cold.Handler.do_POST.__code__, "cancel_request")
                check(d["signal_count"] == 1 and "reader_exit" not in d["events"]
                      and "native_return" not in d["events"], "cancel_request")
                self.mark("cancel_request")
            elif result is True:
                self.mark("stop_requested")
        elif site == "set" and not enter:
            ctrl = self.gateway.cold.Controller
            abort = caller.f_back.f_back
            check(caller.f_code is ctrl.stop.__code__ and caller.f_locals["self"] is self.controller
                  and caller.f_back.f_code is ctrl.stop_task.__code__
                  and caller.f_back.f_locals["taskid"] == self.lease.task
                  and abort.f_code is self.gateway.cold.Server.abort.__code__
                  and abort.f_locals["lease"] is self.lease and self.lease.cancelled
                  and abort.f_back.f_code is self.gateway.cold.Server.cancel.__code__
                  and obj is self.cancel and obj.is_set() and self.controller.cancel is obj, "event_set")
            check("cancel_request" in d["events"] and "reader_exit" not in d["events"]
                  and "native_return" not in d["events"], "event_set")
            self.mark("event_set")
            check(self.proc.alive() and self.job.active() == 1
                  and self.gateway.launch.membership.job_ids(self.job) == [self.proc.pid], "live_at_cancel")
            self.mark("live_at_cancel")
        elif site == "seen" and not enter and result is True and "native_cancel" not in d["events"]:
            if ((caller.f_code is self.cancelled and caller.f_back.f_code is self.stream)
                    or (caller.f_code is self.monitor and caller.f_locals["job"] is self.job)):
                self.mark("native_cancel")
        elif site == "wait" and not enter and obj is self.proc and obj is not None:
            check(type(result) is int and not obj.alive(), "process_exit")
            self.mark("process_exit")
        elif site == "empty" and enter and obj is self.job and obj is not None:
            check(self.gateway.launch.empty_row(self.reader.snapshot(obj)), "empty_job")
            self.mark("empty_job")
        elif site == "closed" and not enter and obj is self.proc and obj is not None:
            check(not obj.process and not obj.thread and not self.job.handle and not self.job.process,
                  "handles_closed")
            self.mark("handles_closed")
        elif site == "task" and not enter:
            row = obj.task
            check(obj is self.controller and row["id"] == v["taskid"] == self.lease.task
                  and v["cancel"] is self.cancel and self.server.last == (self.lease.request,self.lease.task)
                  and row["streaming"] and not v["persistent"], "binding")
            d["task_bound"] = True
            d["owned_exit"] = row.get("release") == "OWNED_JOB_EXIT"
            if row.get("status") in STATUSES:
                d["status"] = row["status"]
            if row.get("neural_inference") in EFFECTS:
                d["effect"] = row["neural_inference"]
            d["real_dispatches"] = row["real_dispatches"]
            self.mark("task_exit")


@contextmanager
def observe(gateway, signal):
    check(threading.gettrace() is None and threading.getprofile() is None, "observer")
    witness = Witness(gateway, signal)
    try:
        threading.settrace(witness.trace)
        yield witness.data
    finally:
        threading.settrace(None)
