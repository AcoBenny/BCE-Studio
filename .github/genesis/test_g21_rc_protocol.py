"""Private channel, controller and transport fixtures. Never start a process or call a model."""
import io
import json
import sys
import threading
import unittest
from unittest.mock import patch, Mock
from types import SimpleNamespace as NS
import g21_rc_protocol as p
import g21_rc_session as s
import g21_rc_owner as owner
from test_g21_portable_store import PortableBase, ps
from test_g21_cancel import evidence
from test_g21_policy_store import service, repo
ORIGINAL_DISCOVER = ps.product.hd.discover

TASK = "a"*32
RID = "b"*32
TEXT = "private-fixture"
USE = dict(prompt_tokens=5,completion_tokens=2,total_tokens=7)
ADMIT = dict(ssd="RETURNED", discovery="RETURNED", command="SSD", storage_calls=1, medium="SSD",
             cpu_identity="PRESENT",volume_identity="PRESENT",native_match="MATCH",first_failure="NONE")


def chunk(task,delta,finish=None):
    return dict(id="chatcmpl-"+task,object="chat.completion.chunk",model="Rapid",created=1,
                usage=None,choices=[dict(index=0,delta=delta,finish_reason=finish)])


def payload(task,kind):
    if kind=="unary":
        return p.probe.canonical(dict(id="chatcmpl-"+task,object="chat.completion",model="Rapid",
            choices=[dict(index=0,message=dict(role="assistant",content=TEXT),finish_reason="stop")],usage=USE))
    rows = [chunk(task,dict(role="assistant")),chunk(task,dict(content=TEXT))]
    if kind=="cancel":
        rows.append(dict(error=dict(type="bce_hold",code="HOLD_CANCELLED",message="HOLD_CANCELLED")))
    else:
        rows.extend([chunk(task,{},"stop"),dict(rows[0],choices=[],usage=USE)])
    return b"".join(b"data: "+p.probe.canonical(r)+b"\n\n" for r in rows)+(b"" if kind=="cancel" else b"data: [DONE]\n\n")


def terminal(cancelled):
    h = p.probe
    return dict(status="HOLD_PILOT" if cancelled else p.SUCCESS,role="Rapid",release="OWNED_JOB_EXIT",
                real_dispatches=None if cancelled else 1,plan=dict(model_sha256=h.MODEL_SHA,map_sha256=h.MAP_SHA,
                runtime_archive_sha256=h.ARCHIVE_SHA,runtime_sha256=h.SERVER_SHA,context=512,threads=2,
                cap_bytes=h.JOB_CAP,native_completion_attempts=1,native_worker_released=True,release="OWNED_JOB_EXIT"))


class Protocol(unittest.TestCase):
    def channel(self,*frames):
        return p.Channel(io.BytesIO(b"".join(p.probe.canonical(r)+b"\n" for r in frames)),"private")

    def test_negative_turn_keeps_only_exit_evidence(self):
        fault = p.fault_fields(dict(step="RECEIPT", status="HOLD_PORTABLE_CUSTODY",
                                    phase="QUARANTINED", reason=TEXT, task=TASK))
        c = self.channel(["private",0,"fault",fault],
                         ["private",1,"BCE_HARNESS_EXIT",{}],["private",2,"cleanup",{}])
        with self.assertRaisesRegex(ValueError,"HOLD_OWNER_FAULT"):
            c.take("turn")
        self.assertEqual(c.fault["status"],"HOLD_PORTABLE_CUSTODY")
        self.assertNotIn(TEXT,json.dumps(c.fault))
        self.assertNotIn(TASK,json.dumps(c.fault))
        self.assertEqual(c.take("BCE_HARNESS_EXIT"),{})
        self.assertEqual(c.take("cleanup"),{})
        c.end()
        self.assertEqual(c.failure,"OWNER_FAULT")

    def test_corrupt_or_unexpected_turn_is_terminal(self):
        fault = p.fault_fields(dict(step="JOIN"))
        for frames, label in (([], "EOF"), ([["other",0,"fault",fault]], "NONCE"),
                              ([["private",1,"fault",fault]], "INDEX"),
                              ([["private",0,"cleanup",{}]], "KIND"),
                              ([["private",0,"fault",dict(fault,reason=TEXT)]],"FAULT_SCHEMA")):
            c = self.channel(*frames)
            with self.assertRaises(ValueError):
                c.take("turn")
            self.assertTrue(c.failed)
            self.assertEqual(c.failure,label)
            with self.assertRaises(ValueError):
                c.take("BCE_HARNESS_EXIT")

    def test_fault_never_accepts_another_turn(self):
        c = self.channel(["private",0,"fault",p.fault_fields(dict(step="JOIN"))],
                         ["private",1,"turn",{}])
        with self.assertRaises(ValueError):
            c.take("turn")
        with self.assertRaises(ValueError):
            c.take("turn")
        self.assertTrue(c.failed)

    def test_roundtrip(self):
        buffer = io.BytesIO()
        emitter = p.Emitter(buffer,"private")
        emitter.send("ready",{"ok":True})
        buffer.seek(0)
        channel = p.Channel(buffer,"private")
        self.assertEqual(channel.take("ready"),{"ok":True})
        channel.end()

    def test_nonce_sequence_type(self):
        for row in (["foreign",0,"ready",1],["private",True,"ready",1],["private",1,"ready",1],
                    ["private",0,"exit",1]):
            with self.assertRaises(ValueError):
                self.channel(row).take("ready")

    def test_trailing_and_duplicate(self):
        row = ["private",0,"ready",True]
        channel = self.channel(row,row)
        self.assertTrue(channel.take("ready"))
        with self.assertRaises(ValueError):
            channel.end()
        with self.assertRaises(ValueError):
            p.decode(b'{"x":0,"x":1}')

    def test_missing_oversize(self):
        for raw in (b"",b"x"*8193,b"[]",b"null\n"):
            with self.assertRaises(ValueError):
                p.Channel(io.BytesIO(raw),"private").take("ready")

    def test_capture_filter(self):
        record = Mock()
        capture = owner.Capture(record)
        with self.assertRaises(ValueError):
            capture.write("unexpected private\n")
        record.assert_not_called()

    def test_wire_agrees(self):
        want = ("chatcmpl-"+TASK,p.content(TEXT,"stop",USE))
        for kind in ("unary","stream"):
            self.assertEqual(p.wire(payload(TASK,kind),kind=="stream",False),want)
        self.assertEqual(p.wire(payload(TASK,"cancel"),True,True)[1],None)

    def test_wire_rejects(self):
        stream = payload(TASK,"stream")
        for raw in (stream[:-10],stream.replace(b"[DONE]",b"null"),stream.replace(b'"total_tokens":7',b'"total_tokens":6'),
                    stream.replace(TASK.encode(),RID.encode(),1),stream+stream):
            with self.assertRaises((ValueError,TypeError)):
                p.wire(raw,True,False)
        with self.assertRaises(ValueError):
            p.wire(payload(TASK,"cancel")+b"data: [DONE]\n\n",True,True)

    def test_unknown_effect_not_success(self):
        row = terminal(True)
        p.plan(row,True)
        for key,value in (("real_dispatches",0),("release","HOLD"),("role","Complex")):
            with self.assertRaises(ValueError):
                p.plan(dict(row,**{key:value}),True)
        row["plan"]["native_completion_attempts"] = True
        with self.assertRaises(ValueError):
            p.plan(row,True)

    def test_wire_private_substitution(self):
        private = dict(request=RID,task=TASK,seal="00",content="invalid",report="private",order=None)
        for change,tasks in (({"request":TASK},set()),({}, {TASK}),({},set()),({"extra":True},set())):
            with self.assertRaises(ValueError):
                p.checked_turn(dict(private,**change),RID,tasks,None,None,False,False,
                               payload(TASK,"unary"),terminal(False))

    def test_once_only_cancel(self):
        for signal in (True,False):
            conn = Mock()
            res = conn.getresponse.return_value
            res.status = 200
            res.read.return_value = b"fixture"
            def send(*a):
                rid = a[-1]["X-BCE-Request-ID"]
                res.getheader.side_effect = lambda name,*x:rid if name=="X-BCE-Request-ID" else "text/event-stream"
            conn.request.side_effect = send
            channel = Mock()
            channel.take.return_value = signal
            with patch.object(s.http.client,"HTTPConnection",return_value=conn), patch.object(
                    s,"control_http",return_value=(202,dict(status="STOP_REQUESTED",release="PENDING"))) as http:
                _,wire = s.request(1234,"private",RID,"cancel",channel)
            self.assertEqual(http.call_count,int(signal))
            self.assertEqual(wire["accepted"],signal)
            conn.request.assert_called_once()
            conn.close.assert_called_once()

    def test_sanitized(self):
        for row in (dict(ADMIT,ssd="RAISED"),dict(ADMIT,medium="UNKNOWN"),dict(ADMIT,extra=TEXT),dict(ADMIT,command=TEXT),dict(ADMIT,storage_calls=True)):
            with self.assertRaises(ValueError):
                s.sanitized(row)


class Trace(PortableBase):
    def test_observers_composed(self):
        # Trace the actual Scope.open and original discover code. Inject only platform outputs.
        hd = ps.product.hd
        actual = hd.WindowsProbe.collect
        def probe(obj,folder,run):
            return actual(obj,NS(drive="D:"),run)
        def native(folder):
            return "c"*64
        calls = []
        def command(args,**kw):
            disk = "Get-Volume -FilePath" in args[-1]
            calls.append(disk)
            data = dict(media="SSD") if disk else dict(cpu=[dict(Name=TEXT)],machine=TEXT,gpu=[])
            return NS(stdout=json.dumps(data).encode())
        for obj,key,value in ((hd,"discover",ORIGINAL_DISCOVER),(hd.WindowsProbe,"collect",probe),
             (hd,"windows_volume",native),(hd.platform,"system",lambda:"Windows"),
             (hd,"windows_cpu_fallback",lambda:(None,None)),(hd.subprocess,"run",command),
             (hd.shutil,"which",lambda n:n if n=="powershell.exe" else None)):
            self.enterContext(patch.object(obj,key,value))
        self.enterContext(patch.dict(ORIGINAL_DISCOVER.__kwdefaults__,resources=lambda p:dict(ram_total=100)))
        emit = Mock()
        with p.q.cleanup.observer.watch(service,repo,self.parent) as data:
            with patch.object(service.e.launch.membership,"MemberReader",lambda runtime:None):
                with p.q.native.observe(service.e,lambda _:None) as order:
                    visitor = threading.gettrace()
                    with owner.observe_main(service,self.model,emit,order):
                        self.open()
                    self.assertIs(threading.gettrace(),visitor)
        self.assertEqual(data["errors"],0)
        self.assertEqual(calls.count(True),1)
        emit.assert_called_once_with("admission",[ADMIT,0,False])
        self.assertIsNone(sys.gettrace())
        self.assertIsNone(threading.gettrace())


class Sessions(PortableBase):
    def setUp(self):
        super().setUp()
        self.t = s.Trial()
        self.turns = []
        self.failure = ""
        self.enterContext(patch.object(s,"child_process",self.child))
        self.enterContext(patch.object(s,"credentials",lambda _:self.creds))
        self.enterContext(patch.object(s,"shutdown",self.stop))
        self.enterContext(patch.object(s,"request",self.send))
        self.enterContext(patch.object(s,"terminal_plan",lambda *a:terminal(self.cancel)))
        self.enterContext(patch.object(p.q,"preflight",return_value="MATCH"))

    def child(self,bundle,model,second,launcher,pin,objects):
        self.open()
        sid = ("b" if second else "a")*32
        self.s.session = self.s.sessions/("BCE-Genesis-Harness-"+sid)
        self.s.session.mkdir()
        self.creds = (self.s.session,1234,"old" if self.failure=="reuse" else "api"+sid,"owner"+sid,sid)
        self.rows = dict(admission=[ADMIT,20,False],BCE_HARNESS_READY={},opened=p.q.private_seal(self.s).hex())
        self.proc = Mock()
        self.proc.poll.return_value = None
        self.proc.wait.return_value = 0
        return self.proc,NS(take=lambda key,*x:self.rows.pop(key), end=lambda:self.assertFalse(self.rows))

    def stop(self,*args):
        self.s.session.rmdir()
        self.s.session = None
        self.s.close()
        trace = dict(calls=1,errors=0,cleanup=True,
            operations={k:"MATCH" if k.endswith(".identity") else "RETURNED" for k in p.q.cleanup.OPS},
            credentials=dict(api="ABSENT",owner="ABSENT"),
            directories={k:dict(state="ABSENT") for k in ("session","workspace","work","policy")})
        if self.failure=="residue":
            trace["operations"]["work.rmdir"]="NOT_EMPTY"
        self.rows.update(BCE_HARNESS_EXIT=dict(status="PASS",release="OWNED_JOB_EXIT",cleanup="PASS"),cleanup=trace)
        return self.failure!="shutdown"

    def send(self,port,key,rid,kind,channel):
        self.turns.append(kind)
        task = str(len(self.turns))*32
        self.cancel = kind=="cancel" and self.failure!="race"
        if self.cancel:
            self.lookup()
            self.store.finish(False)
            self.store.close()
        else:
            self.complete()
        self.rows["turn"] = dict(request=rid,task=task,seal=p.q.private_seal(self.s).hex(),
            order=evidence() if kind=="cancel" else None,
            content=None if self.cancel else p.content(TEXT,"stop",USE),
            report=None if self.cancel else self.store.published[1][-1])
        if self.failure=="substitute":
            self.rows["turn"]["report"] = "alien"
        return payload(task,"stream" if self.failure=="race" and kind=="cancel" else kind),dict(
            authenticated_stream=kind!="unary",cancel_requests=int(self.cancel),
            cancel_http=202 if self.cancel else None,accepted=self.cancel)

    def first(self):
        self.t.session(self.package,self.model,False,None,None)

    def second(self):
        self.t.session(self.package,self.model,True,None,None)

    def test_two_sessions_private(self):
        self.first()
        self.second()
        report = self.t.projection()
        self.assertEqual(self.turns,["unary","stream","cancel"])
        self.assertEqual(len(self.s.expected["reports"]),2)
        self.assertEqual(report["native"],"ORDER_MATCH")
        self.assertEqual(report["checks"]["exit_second"],"MATCH")
        self.assertEqual(report["checks"]["disposed"],"NOT_OBSERVED")
        self.assertEqual(report["qualification"],"HOLD")
        for value in (TEXT,str(self.parent),self.s.head,*self.t.tasks,*self.t.keys,*self.t.requests):
            self.assertNotIn(value,json.dumps(report))

    def test_failed_stream_retains_first_success_and_separate_absence(self):
        child = self.child
        def start(*args):
            proc,channel = child(*args)
            take = channel.take
            def read(kind,*rest):
                if kind=="turn" and len(self.turns)==2:
                    channel.failed,channel.failure,channel.fault = True,"EOF",None
                    raise ValueError("HOLD_MISSING_TURN")
                return take(kind,*rest)
            channel.take = read
            return proc,channel
        with patch.object(s,"child_process",start),self.assertRaisesRegex(ValueError,"HOLD_MISSING_TURN"):
            self.first()
        row = self.t.projection()
        self.assertEqual(row["checks"]["unary"],"MATCH")
        self.assertEqual(row["checks"]["stream"],"NOT_OBSERVED")
        self.assertEqual(row["failed_turn"],dict(channel="EOF",owner=None,wire="COMPLETE_FORMAT_ONLY"))
        self.assertEqual(row["qualification"],"HOLD")
        self.assertTrue(row["owners"][0]["absent"])
        self.assertFalse(row["owners"][0]["cleanup_18"])
        self.assertNotIn(TEXT,json.dumps(row))

    def test_shutdown_refusal(self):
        self.failure="shutdown"
        with self.assertRaises(ValueError):
            self.first()
        self.assertFalse(self.t.exits[0]["shutdown"])

    def test_residue(self):
        self.failure="residue"
        with self.assertRaises(ValueError):
            self.first()
        self.assertFalse(self.t.exits[0]["cleanup_18"])

    def test_completion_wins(self):
        self.failure="race"
        self.first()
        with self.assertRaisesRegex(ValueError,"HOLD_COMPLETION_RACE"):
            self.second()
        self.assertEqual(self.t.race,"COMPLETION_REPORT_MATCH")
        self.assertEqual(self.t.effect,"UNOBSERVED")
        self.assertEqual(len(self.s.expected["reports"]),3)
        self.assertEqual(self.t.projection()["checks"]["cancel"],"NOT_OBSERVED")

    def test_foreign_report(self):
        self.failure="substitute"
        with self.assertRaises(ValueError):
            self.first()
        self.assertEqual(self.turns,["unary"])
        self.assertTrue(self.t.exits[0]["shutdown"])

    def test_repeat_key(self):
        self.failure="reuse"
        self.first()
        with self.assertRaises(ValueError):
            self.second()
        self.assertEqual(self.turns,["unary","stream"])


class WorkerBinding(unittest.TestCase):
    def prepared(self):
        from test_g21_portable_controller import Repeated
        f = Repeated()
        self.addCleanup(f.doCleanups)
        f.setUp()
        f.proceed.clear()
        task = f.c.generate(f.body())["id"]
        self.assertTrue(f.started.wait(2))
        server = NS(gate=threading.RLock(), controller=f.c,last=(RID,task),used={RID},
                    blocked=False,active=None)
        return f,server

    def test_http_closed_while_worker_owns_handle(self):
        f,server = self.prepared()
        with self.assertRaises(ValueError):
            p.owner_turn(server,1,None)
        self.assertIsNotNone(f.c.store.fd)
        f.proceed.set()
        f.wait()
        f.c.task["diagnostics"]["resource_plan"] = terminal(False)["plan"]
        f.c.task["completion"].update(response=TEXT,finish_reason="stop")
        private = p.owner_turn(server,1,None)
        self.assertEqual(private["task"],server.last[1])
        self.assertEqual(private["report"],f.c.store.published[1][-1])
        self.assertNotIn(TEXT,json.dumps(private))

    def test_unknown_release(self):
        f,server = self.prepared()
        f.mode = "unknown"
        f.proceed.set()
        f.wait()
        self.assertTrue(f.c.quarantined)
        with self.assertRaises(ValueError):
            p.owner_turn(server,1,None)

    def test_concurrent_stop_withholds_new_receipt(self):
        f,server = self.prepared()
        closer = threading.Thread(target=f.c.close)
        closer.start()
        self.assertTrue(f.c.cancel.wait(2))
        self.assertNotIn("id",f.c.generate(f.body(True)))
        f.proceed.set()
        closer.join(5)
        self.assertFalse(closer.is_alive())
        with self.assertRaises(ValueError):
            p.owner_turn(server,1,None)
