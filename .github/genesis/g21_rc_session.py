"""Private two-owner coordinator for a future job. No network except authenticated loopback."""
import http.client
from pathlib import Path
import secrets
import os
import subprocess
from types import FunctionType

import g21_rc_protocol as protocol
from g21_rc_protocol import q, need, probe
import g21_lookup_delivery as delivery
import g21_rc_recovery as recovery

# Reuse the historical sequence with the new lineage in private function globals.
class Sequence(q.Sequence):
    advance = FunctionType(q.Sequence.advance.__code__,
                           dict(vars(q),SOURCE=delivery.SOURCE,MANIFEST=delivery.MANIFEST))
    advance.__kwdefaults__ = q.Sequence.advance.__kwdefaults__.copy()


def control_http(port, method, path, key=None, body=None, extra=None, timeout=10):
    """Decode control-plane replies strictly, including null versus missing."""
    headers = {} if key is None else {"Authorization":"Bearer "+key}
    if extra:
        headers.update(extra)
    if body is not None:
        headers["Content-Type"] = "application/json"
        body = probe.canonical(body)
    conn = http.client.HTTPConnection("127.0.0.1",port,timeout=timeout)
    try:
        conn.request(method,path,body,headers)
        response = conn.getresponse()
        raw = response.read(probe.LIMIT+1)
        need(len(raw)<=probe.LIMIT)
        return response.status,protocol.decode(raw)
    finally:
        conn.close()


def terminal_plan(port,key,rid):
    status,row = control_http(port,"GET","/v1/bce/plan",key,extra={"X-BCE-Request-ID":rid})
    need(status==200 and set(row)=={"role","release","real_dispatches","status","plan","authority"}
         and row["authority"] is False and type(row["plan"]) is dict)
    return row


def request(port,key,rid,kind,channel):
    interrupted = kind=="cancel"
    stream = kind!="unary"
    prompt = ("Count from 10 through 59 in English words." if interrupted else probe.PROMPT)
    body = dict(model="Rapid", messages=[dict(role="user",content=prompt)],
                context_tokens=512,threads=2,max_tokens=64,bce_device="CPU",temperature=0,seed=1,stream=stream)
    if stream:
        body["stream_options"] = dict(include_usage=True)
    conn = http.client.HTTPConnection("127.0.0.1",port,timeout=215)
    cancel_http, accepted, sent = None, False, 0
    try:
        conn.request("POST","/v1/chat/completions",probe.canonical(body),{"Authorization":"Bearer "+key,
                     "Content-Type":"application/json","X-BCE-Request-ID":rid})
        res = conn.getresponse()
        need(res.status==200 and res.getheader("X-BCE-Request-ID")==rid and
             res.getheader("Content-Type","").split(";")[0] ==
             ("text/event-stream" if stream else "application/json"))
        if interrupted:
            signal = channel.take("signal",215)
            need(type(signal) is bool)
            if signal:
                sent += 1
                status,reply = control_http(port,"POST","/v1/bce/cancel",key,{"request_id":rid},timeout=30)
                cancel_http = status
                accepted = status==202 and reply==dict(status="STOP_REQUESTED",release="PENDING")
        raw = res.read(probe.LIMIT+1)
        need(len(raw)<=probe.LIMIT)
    finally:
        conn.close()
    return raw,dict(authenticated_stream=stream,cancel_requests=sent,cancel_http=cancel_http,accepted=accepted)


def credentials(row):
    import portable_service as service
    from g21_portable_scope import known_folder
    need(set(row)=={"session_file","owner_file","base_url","models","scope"} and
         row["models"]==["Rapid"] and row["scope"]=="EXPERIMENTAL_COLD_CPU")
    api,owner = Path(row["session_file"]),Path(row["owner_file"])
    need(api.parent==owner.parent and api.parent.parent==known_folder()/"BCE-Genesis-PortableCPU"/"sessions")
    acl = service.WindowsACL()
    port,control,sid = service.read_credential(acl,owner,"OWNER")
    actual,key,other = service.read_credential(acl,api,"API")
    need(actual==port and sid==other and key!=control and row["base_url"]==f"http://127.0.0.1:{port}/v1")
    return api.parent,port,key,control,sid


def shutdown(port,control,sid):
    status,reply = control_http(port,"POST","/v1/bce/shutdown",control,{"session_id":sid})
    return status==202 and reply==dict(status="STOP_REQUESTED",release="PENDING",session_id=sid)


def owner_env(env):
    # Preserve the actual user profile. No GitHub token or inherited provider credentials.
    names = ("SystemRoot","WINDIR","SystemDrive","COMSPEC","PATHEXT","PROCESSOR_ARCHITECTURE",
             "NUMBER_OF_PROCESSORS","USERPROFILE","LOCALAPPDATA","APPDATA","TEMP","TMP",
             "HOMEDRIVE","HOMEPATH","PROGRAMDATA","ProgramFiles","ProgramFiles(x86)")
    out = {k:env[k] for k in names if k in env}
    system = Path(out["SystemRoot"])/"System32"
    out["PATH"] = os.pathsep.join(map(str,(system,system.parent,system/"Wbem",
                                           system/"WindowsPowerShell"/"v1.0")))
    return out


def child_process(bundle,model,second,launcher,pin,objects):
    from g21_rc_custody import seal
    nonce = secrets.token_hex(32)
    command = [str(bundle/"runtime/python.exe"),"-I","-B","-S",str(launcher),"owner",pin]
    data = probe.canonical([nonce,str(bundle),str(model),second,seal(objects,nonce,second)])+b"\n"
    need(len(data)<=protocol.LIMIT)
    p = subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                         cwd=bundle,close_fds=True,env=owner_env(os.environ))
    try:
        need(p.stdin.write(data)==len(data))
        p.stdin.flush()
        return p,protocol.Channel(p.stdout,nonce)
    except BaseException:
        p.stdin.close()
        p.wait(timeout=100)
        raise


class Trial:
    sequence_steps = q.STEPS
    budget = None
    objects = None

    def __init__(self):
        self.sequence = Sequence()
        self.requests,self.tasks,self.keys,self.sessions = set(),set(),set(),set()
        self.stage = "initial"
        self.refusal = None
        self.exits = []
        self.native = "NOT_OBSERVED"
        self.effect = "UNOBSERVED"
        self.release = "UNOBSERVED"
        self.race = "NOT_OBSERVED"
        self.diagnostic = []
        self.storage = []
        self.failed_turn = None

    def advance_turn(self,channel,session,port,key,kind):
        need(kind in ("unary","stream","cancel"))
        self.stage = kind+"_request"
        rid = secrets.token_hex(16)
        need(rid not in self.requests and len(self.requests)<3
             and ("unary","stream","cancel")[len(self.requests)]==kind
             and self.sequence.failure is None and q.STEPS[len(self.sequence.progress)]==kind)
        if self.budget is not None:
            self.budget.check(420)
            channel.live()
        self.requests.add(rid)
        raw,wire = request(port,key,rid,kind,channel)
        self.stage = kind+"_custody"
        try:
            private = channel.take("turn")
        except Exception:
            # Assess the bounded HTTP bytes independently of owner custody.
            # A syntactically complete reply alone cannot qualify a turn.
            self.failed_turn = dict(channel=channel.failure, owner=channel.fault,
                                    wire="UNCONFIRMED")
            if kind!="cancel":
                try:
                    protocol.wire(raw,kind=="stream",False)
                    self.failed_turn["wire"] = "COMPLETE_FORMAT_ONLY"
                except Exception:
                    pass
            raise
        terminal = terminal_plan(port,key,rid)
        interrupted = kind=="cancel" and terminal["status"]!="PILOT_COMPLETION_RELEASE_PASS"
        if kind!="cancel":
            need(private["order"] is None)
        elif not interrupted:
            # Even a client cancellation response may race a successful native
            # completion. Check custody and the report before interpreting the wire.
            protocol.plan(terminal,False)
            need(set(private)=={"request","task","seal","content","report","order"} and
                 private["request"]==rid and protocol.HEX.fullmatch(private["task"])
                 and private["task"] not in self.tasks and private["report"] is not None)
            prior = self.sequence.last
            now = q.read_private(session)
            new, = now[0]["reports"].keys()-prior[0]["reports"].keys()
            need(now[0]["lock"]==prior[0]["lock"] and len(now[0]["reports"])==3
                 and now[0]["reports"][new][-1]==private["report"]
                 and all(now[0]["reports"].get(k)==v for k,v in prior[0]["reports"].items())
                 and now[1][:-1]==prior[1] and now[2].hex()==private["seal"])
            self.race = "COMPLETION_REPORT_MATCH"
            raise ValueError("HOLD_COMPLETION_RACE")
        self.stage = kind+"_wire_and_binding"
        seal = protocol.checked_turn(private,rid,self.tasks,session,self.sequence.last,
                                     kind!="unary",interrupted,raw,terminal)
        if kind=="cancel":
            # checked_turn has matched the wire task, independent seal,
            # null dispatch count, native event order and release.
            self.release = "OWNED_JOB_EXIT"
            self.native = "ORDER_MATCH"
            self.effect = "HOLD_UNKNOWN_EFFECT"
            need(wire["accepted"])
            wire.update(stage="NONE",cancel_error_without_finish_or_done=True,terminal_plan=True)
            att = dict(order=private["order"],wire=wire)
        else:
            att = dict(stream=kind=="stream", real_dispatches=terminal["real_dispatches"],
                       attempts=terminal["plan"]["native_completion_attempts"],release=terminal["release"],
                       effect="COMPLETION_OBSERVED",wire_verified=True,report_bound=True,promoted=False)
        self.stage = kind+"_retention"
        self.sequence.advance(kind,session=session,seal=seal,attestation=att)

    def session(self,bundle,model,second,launcher,pin):
        import portable_service as service
        from g21_1r_cleanup_observer import credential_state,presence
        need(len(self.exits)==int(second) and self.sequence.failure is None
             and len(self.sequence.progress)==(4 if second else 0))
        self.stage = "restart" if second else "fresh"
        before = recovery.offline()
        need(before==recovery.result("REVALIDATE_ON_RESTART",credentials=recovery.ABSENT,count=2)
             if second else before==recovery.result("ROOT_ABSENT",credentials=recovery.ABSENT))
        if second:
            need(q.read_private()==self.sequence.last)
        if self.budget is not None:
            self.budget.check(650)
        child,channel = child_process(bundle,model,second,launcher,pin,self.objects)
        control = session = None
        stopped = False
        early = False
        ok = False
        state = dict(shutdown=False,exit_zero=False,cleanup_18=False,absent=False)
        self.exits.append(state)
        try:
            diagnosis,frames,refused = channel.take("admission")
            self.diagnostic.append(sanitized(diagnosis))
            self.storage.append(q.storage_report(frames,refused,diagnosis["command"]))
            if q.admission(diagnosis) not in ("SSD_SAME_VOLUME","TRIAL_CIM0_SAME_VOLUME"):
                self.stage = "admission_"+diagnosis["first_failure"]
                early = self.diagnostic[-1].get("ssd")=="RAISED"
                raise ValueError("HOLD_ADMISSION")
            if second:
                need(self.diagnostic[0]==self.diagnostic[1])
            self.stage = "storage_markers"
            need(frames==len(q.FRAMES) and not refused)
            self.stage = "credentials"
            session,port,key,control,sid = credentials(channel.take("BCE_HARNESS_READY",215))
            self.stage = "open_restart" if second else "open_fresh"
            opened = channel.take("opened")
            need(sid not in self.sessions and self.keys.isdisjoint([key,control]))
            need(key!=control and session.name=="BCE-Genesis-Harness-"+sid)
            self.keys.update((key,control))
            self.sessions.add(sid)
            snapshot = q.read_private(session)
            need(opened==snapshot[2].hex() and q.preflight(control_http,port,key,control,session,snapshot)=="MATCH")
            self.sequence.advance("restart" if second else "fresh",session=session,attestation=dict(
                source=delivery.SOURCE,manifest=delivery.MANIFEST,admission=diagnosis,preflight="MATCH",
                isolated=True,owner_exclusive=True,model_verified=True))
            need(self.sequence.last==snapshot)
            for kind in (("cancel",) if second else ("unary","stream")):
                self.advance_turn(channel,session,port,key,kind)
            ok = True
        finally:
            if ok:
                self.stage = "exit_second" if second else "exit_first"
            if control is not None and child.poll() is None:
                try:
                    # Claim the only shutdown attempt before sending HTTP.
                    child.stdin.write(b"S")
                    child.stdin.flush()
                    stopped = shutdown(port,control,sid)
                except Exception:
                    stopped = False
            state["shutdown"] = stopped
            # EOF without a bound owner credential lets the private owner request
            # its original authenticated shutdown. Never resend a control request.
            if control is None:
                child.stdin.close()
            try:
                rc = child.wait(timeout=100)
            finally:
                child.stdin.close()
            state["exit_zero"] = rc==0
            if early:
                seen = channel.take("early")
                trace = q.cleanup.bounded_trace(channel.take("cleanup"))
                channel.end()
                need(rc==2 and trace["calls"]==trace["errors"]==0 and trace["operations"]=={})
                self.refusal = recovery.refusal(before=before,after=recovery.offline(),
                    retained=second and q.read_private()==self.sequence.last,**seen)
            elif session is not None:
                credentials_after = credential_state(session, service.safe_chain)
                directory_after = presence(session, service.safe_chain)
                state["absent"] = (all(v=="ABSENT" for v in credentials_after.values())
                                   and directory_after=="ABSENT")
                if not ok:
                    state.update(credentials=credentials_after,directory=directory_after)
                # Never consume more frames after a transport or identity fault.
                if getattr(channel,"failed",False):
                    need(not ok)
                else:
                    row = channel.take("BCE_HARNESS_EXIT")
                    trace = q.cleanup.bounded_trace(channel.take("cleanup"))
                    channel.end()
                    state["cleanup_18"] = q.cleanup.observation(trace)==("NONE",True)
                    if ok:
                        need(row==dict(status="PASS",release="OWNED_JOB_EXIT",cleanup="PASS"))
                        self.sequence.advance(self.stage,attestation=dict(
                            cleanup=trace,exit=rc,shutdown=stopped,absent=state["absent"]))

    def projection(self):
        return dict(self.sequence.projection(),first_unconfirmed=self.stage,failed_turn=self.failed_turn,
                    native=self.native,release=self.release,effect=self.effect,race=self.race,
                    real_dispatches=None if self.native=="ORDER_MATCH" else "UNOBSERVED",
                    startup=self.refusal,owners=self.exits,diagnostic=self.diagnostic,storage=self.storage)


def sanitized(row):
    import g21_setup_observer as d
    allowed = dict(ssd=("RETURNED","RAISED"),discovery=("RETURNED","COLLECT_FAILED","FAILED"),
                   command=d.COMMANDS | q.CIM_HOLDS,medium=("SSD","HDD","UNKNOWN",d.NA),
                   cpu_identity=("PRESENT","ABSENT",d.NA),volume_identity=("PRESENT","ABSENT",d.NA),
                   native_match=("MATCH","UNAVAILABLE","DIFFERENT","FAILED",d.NA),
                   first_failure=("NONE","medium","discovery","collect","cpu_identity","volume_identity","native_match"))
    need(type(row) is dict and set(row)==set(allowed)|{"storage_calls"} and
         type(row["storage_calls"]) is int and row["storage_calls"] in (0,1)
         and all(type(row[k]) is str and row[k] in options for k,options in allowed.items()))
    need(bool(row["storage_calls"])==(row["command"]!=d.NA))
    failure = {"FAILED":"discovery","COLLECT_FAILED":"collect"}.get(row["discovery"],"NONE")
    if row["discovery"]=="RETURNED":
        need(row["medium"]==(row["command"] if row["command"] in ("SSD","HDD") else "UNKNOWN"))
    for name,value in (("medium","UNKNOWN" if row["command"]=="UNSPECIFIED" else "SSD"),("cpu_identity","PRESENT"),
                       ("volume_identity","PRESENT"),("native_match","MATCH")):
        if failure=="NONE":
            need(row[name]!=d.NA)
            if row[name]!=value:
                failure = name
        elif failure=="collect" and name=="medium":
            need(row[name]=="UNKNOWN")
        else:
            need(row[name]==d.NA)
    need(row["first_failure"]==failure and (row["ssd"]=="RETURNED")==(failure=="NONE"))
    return dict(row)
