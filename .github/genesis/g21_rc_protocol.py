"""Private, bounded, ordered owner pipe and wire validators. No launch or log authority."""
import hashlib
import json
from queue import Queue
import re
import threading

import g21_cancel as cancel
import g21_portable_qualification as q
from g21_portable_qualification import need
from g21_1r_cleanup import probe

LIMIT = 8192
MAX = 8
SUCCESS = "PILOT_COMPLETION_RELEASE_PASS"
HEX = re.compile("[0-9a-f]{32}")


def unique(items):
    result = {}
    for key,value in items:
        need(key not in result)
        result[key] = value
    return result


def decode(raw):
    obj = json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    probe.canonical(obj)  # rejects nonfinite numbers
    return obj


def stream_records(pipe):
    with pipe:
        for index in range(MAX+1):
            line = pipe.readline(LIMIT+1)
            if not line:
                return
            need(index < MAX and len(line)<=LIMIT and line.endswith(b"\n"))
            yield decode(line)
    raise ValueError("HOLD_PIPE")


class Emitter:
    def __init__(self, pipe, nonce):
        self.pipe, self.nonce = pipe,nonce
        self.lock = threading.Lock()
        self.index = 0

    def send(self, kind, value):
        with self.lock:
            data = probe.canonical([self.nonce,self.index,kind,value])+b"\n"
            need(self.index < MAX and len(data)<=LIMIT and self.pipe.write(data)==len(data))
            self.pipe.flush()
            self.index += 1


# Private owner failures carry no arbitrary strings, exceptions or generated text.
FAULT_FIELDS = {
    "step": ("OPEN", "JOIN", "RECEIPT"),
    "status": (SUCCESS, "HOLD_PILOT", "HOLD_PORTABLE_CUSTODY", "HOLD_RESOURCE_PLAN",
               "HOLD_CONTROLLER_UNKNOWN", "EXECUTION_PENDING"),
    "reason": ("HOLD_PORTABLE_MEDIUM", "HOLD_PORTABLE_LOOKUP", "HOLD_POLICY_LOOKUP",
               "HOLD_LOCK_FILE", "HOLD_LOCK_IDENTITY", "HOLD_LOCK_CHANGED", "HOLD_LOCK_BYTE",
               "HOLD_STORE_SCOPE", "HOLD_STORE_RAM", "HOLD_POLICY_HARDWARE_OR_VOLUME_CHANGED",
               "HOLD_STORE_CONTINUITY", "HOLD_FOREIGN_STAGE", "HOLD_MEMORY_SCOPE",
               "HOLD_LOOKUP_IO", "HOLD_LOOKUP_MEMORY", "HOLD_LOOKUP_VOLUME",
               "HOLD_LOOKUP_ADMISSION", "HOLD_LOOKUP_BINDING", "HOLD_LOOKUP_HISTORY",
               "HOLD_GOVERNOR_RESERVATION", "HOLD_COLD_JOB_HEADROOM", "HOLD_PLAN_STALE",
               "HOLD_NATIVE_STREAM_CONTRACT", "HOLD_STREAM_INCOMPLETE", "HOLD_STREAM_BOUND",
               "HOLD_STREAM_TIMEOUT", "HOLD_COMPLETION_CONTRACT", "HOLD_CANCELLED",
               "HOLD_MODEL_PROCESS_EXIT", "HOLD_JOB_ASSIGNMENT", "HOLD_LISTENER_OWNER"),
    "release": ("NOT_STARTED", "OWNED_JOB_EXIT", "HOLD_RELEASE_UNCONFIRMED",
                "OWNED_PROCESS_EXIT_UNASSIGNED"),
    "phase": ("READY", "ADMITTING", "QUARANTINED", "STOPPING", "CLOSED"),
    "turn": ("ADMITTING", "LOOKUP_VERIFIED", "RUNNING", "VERIFY_RELEASE",
             "VERIFY_STORAGE", "CUSTODY_CLOSED"),
}


def fault_fields(row):
    return {k: row[k] if type(row.get(k)) is str and row[k] in allowed else "UNOBSERVED"
            for k,allowed in FAULT_FIELDS.items()}


class Channel:
    def __init__(self, pipe, nonce):
        self.queue = Queue(MAX+1)
        self.index,self.nonce,self.failed = 0,nonce,False
        self.bad_frame = False
        self.fault = None
        self.failure = None
        self.tail = None
        def read():
            try:
                for row in stream_records(pipe):
                    need(type(row) is list and len(row)==4)
                    self.queue.put(row)
            except Exception:
                self.bad_frame = True
            finally:
                self.queue.put(None)
        self.reader = threading.Thread(target=read,daemon=True)
        self.reader.start()

    def live(self):
        need(not self.failed and self.tail is None and not self.bad_frame and self.reader.is_alive() and self.queue.empty())

    def take(self, kind, timeout=90):
        need(not self.failed)
        self.failed = True
        need(self.tail is None or (self.tail != "END" and self.tail == kind))
        def require(ok, label):
            if not ok:
                self.failure = label
                need(False)
        require(not self.bad_frame, "FRAME")
        self.failure = self.failure or "TIMEOUT"
        row = self.queue.get(timeout=timeout)
        require(row is not None, "EOF")
        require(row[0]==self.nonce, "NONCE")
        require(type(row[1]) is int and row[1]==self.index, "INDEX")
        # A valid negative receipt stops qualification. Only the authenticated
        # exit and cleanup pair may follow. Never resynchronize a corrupt stream.
        if kind in ("turn","opened") and row[2]=="fault":
            detail = row[3]
            require(type(detail) is dict and detail==fault_fields(detail) and detail["step"]!="UNOBSERVED", "FAULT_SCHEMA")
            self.fault = fault_fields(detail)
            self.failure = "OWNER_FAULT"
            self.tail = "BCE_HARNESS_EXIT"
            self.index += 1
            self.failed = False
            raise ValueError("HOLD_OWNER_FAULT")
        require(row[2]==kind, "KIND")
        if self.tail is not None:
            self.tail = "cleanup" if kind=="BCE_HARNESS_EXIT" else "END"
        else:
            self.failure = None
        self.index += 1
        self.failed = False
        return row[3]

    def end(self):
        need(self.tail in (None,"END"))
        self.reader.join(5)
        need(not self.reader.is_alive() and not self.failed and not self.bad_frame and self.queue.get_nowait() is None)


def content(text, finish, usage):
    need(type(text) is str and text.strip() and len(text.encode())<=probe.LIMIT and finish in ("length","stop"))
    p,n = usage["prompt_tokens"],usage["completion_tokens"]
    need(type(p) is type(n) is int and p>0 and 1<=n<=64 and p+n<=512
         and q.auth.exact(usage,dict(prompt_tokens=p,completion_tokens=n,total_tokens=p+n)))
    return hashlib.sha256(probe.canonical([text,finish,usage])).hexdigest()


def wire(raw, streaming, interrupted):
    need(len(raw)<=probe.LIMIT)
    if not streaming:
        obj = decode(raw)
        ch, = obj["choices"]
        need(not interrupted and obj["object"]=="chat.completion" and obj["model"]=="Rapid"
             and ch["index"]==0 and ch["message"]["role"]=="assistant" and "error" not in obj)
        return obj["id"],content(ch["message"]["content"],ch["finish_reason"],obj["usage"])
    values = []
    for line in raw.splitlines():
        if line in (b"",b": waiting"):
            continue
        need(line.startswith(b"data: ") and len(values)<512)
        values.append(line[6:])
    if interrupted:
        cancel.cancelled_stream(raw)
        for value in values:
            decode(value)
        return decode(values[0])["id"],None
    need(len(values)>=5 and values[-1]==b"[DONE]")
    data = [decode(v) for v in values[:-1]]
    task = data[0]["id"]
    for row in data:
        need(row["id"]==task and row["object"]=="chat.completion.chunk" and row["model"]=="Rapid"
             and "error" not in row)
    need(data[-1]["choices"]==[])
    pieces = []
    for i,row in enumerate(data[:-1]):
        choice, = row["choices"]
        delta = choice["delta"]
        need(row["usage"] is None and type(choice["index"]) is int and choice["index"]==0)
        if i==len(data)-2:
            need(delta=={})
            stop = choice["finish_reason"]
        else:
            need(choice["finish_reason"] is None)
            if not i:
                need(delta=={"role":"assistant"})
            else:
                need(set(delta)=={"content"} and type(delta["content"]) is str and delta["content"])
                pieces.append(delta["content"])
    return task,content("".join(pieces),stop,data[-1]["usage"])


def plan(row, interrupted):
    p = row["plan"]
    expected = dict(model_sha256=probe.MODEL_SHA,map_sha256=probe.MAP_SHA,
                    runtime_archive_sha256=probe.ARCHIVE_SHA,runtime_sha256=probe.SERVER_SHA,
                    context=512,threads=2,cap_bytes=probe.JOB_CAP,native_completion_attempts=1,
                    native_worker_released=True,release="OWNED_JOB_EXIT")
    need(q.auth.exact({k:p[k] for k in expected},expected))
    need(row["role"]=="Rapid" and row["release"]=="OWNED_JOB_EXIT" and
         row["status"]==("HOLD_PILOT" if interrupted else SUCCESS) and
         q.auth.exact(row["real_dispatches"],None if interrupted else 1))


def owner_turn(server, index, order):
    """Call after joining the worker and after HTTP lease closure. Private values only."""
    with server.gate, server.controller.lock:
        ctrl = server.controller
        request,task = server.last
        need(server.active is None and not server.blocked and request in server.used
             and len(server.used)==index and ctrl.turn.worker is ctrl.thread)
        seal = q.closed(ctrl,task)
        row = ctrl.snapshot(task)
        cancelled = row["status"] != SUCCESS
        plan(dict(row,plan=row["diagnostics"]["resource_plan"]),cancelled)
        need(row["streaming"] is (index==2 or order is not None))
        digest = report = None
        if cancelled:
            need(order is not None and ctrl.store.published is None and ctrl.turn.cancel.is_set()
                 and row["neural_inference"]=="HOLD_UNKNOWN_EFFECT")
        else:
            obj = row["completion"]
            p,n = obj["tokens_evaluated"],obj["tokens_predicted"]
            digest = content(obj["response"],obj["finish_reason"],
                             dict(prompt_tokens=p,completion_tokens=n,total_tokens=p+n))
            name,record = ctrl.store.published
            need(ctrl.scope.expected["reports"][name]==record
                 and row["observation_export"]=="OBSERVATION_SAVED_NOT_PROMOTED")
            report = record[-1]
        return dict(request=request,task=task,seal=seal.hex(),content=digest,report=report,
                    order=q.native.validate(order) if order is not None else None)


def checked_turn(private,rid,tasks,session,prior,stream,interrupted,raw,terminal):
    need(set(private)=={"request","task","seal","content","report","order"} and private["request"]==rid)
    task = private["task"]
    need(HEX.fullmatch(task) and task not in tasks)
    tasks.add(task)
    plan(terminal,interrupted)
    response, digest = wire(raw,stream,interrupted)
    need(response=="chatcmpl-"+task and digest==private["content"])
    snapshot = q.read_private(session)
    need(snapshot[2].hex()==private["seal"])
    if interrupted:
        need(snapshot==prior and private["report"] is None and
             q.native.assess(private["order"])==("NONE",True))
    else:
        new, = snapshot[0]["reports"].keys()-prior[0]["reports"].keys()
        need(snapshot[0]["reports"][new][-1]==private["report"])
    return snapshot[2]
