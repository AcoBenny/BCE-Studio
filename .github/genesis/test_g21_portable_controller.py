"""Cloud-only controller fixtures. No socket, model, native process or real dispatch."""
from contextlib import contextmanager, redirect_stdout
import io
import threading
import time
from types import SimpleNamespace as NS
from unittest.mock import patch, Mock

from test_g21_portable_store import PortableBase, ps, VOL, CPU
import g21_portable_controller as pc
import g21_portable_service as service

gw = pc.gateway


class Repeated(PortableBase):
    def setUp(self):
        super().setUp()
        self.open()
        self.s.session = self.s.sessions/("BCE-Genesis-Harness-"+"a"*32)
        work = self.s.session/"workspace"
        work.mkdir(parents=True)
        self.enterContext(patch.object(ps.product.runtime, "verify_archive", return_value=self.parent/"a.zip"))
        self.source = NS(initial=(1,2), sha256="b"*64, model_map={"map_sha256":"2"*64},
                         has_chat_template=True, has_split_metadata=False)
        self.enterContext(patch.object(gw,"HeldFile")).return_value.__enter__.return_value = self.source
        self.c = pc.Controller(workspace=work, runtime_root=self.package, scope=self.s)
        self.addCleanup(self.c.close)
        self.c.configure(dict(models={"Rapid":str(self.model)}))
        self.started, self.proceed = threading.Event(), threading.Event()
        self.addCleanup(self.proceed.set)
        self.proceed.set()
        self.process = Mock()
        self.mode = "complete"

        @contextmanager
        def prepare(archive, model, workspace, intent, cancel, state):
            state["plan"] = dict(sample_ns=time.monotonic_ns())
            yield (dict(context=512,threads=2,volume_sha256=VOL,work_volume_sha256=VOL,
                        model_sha256="b"*64,cap_bytes=800*1024**2), self.source, None)

        # Original ResourceBridge, per-instance bindings, policy lookup and export.
        # Replace only planner and native boundaries with explicit test doubles.
        def engine(*args, policy_dir, cancel, **kw):
            if self.mode == "early":
                return dict(status="HOLD_PILOT", real_dispatches=0, release="NOT_STARTED")
            pol = lookup_policy(self.row(None), policy_dir, CPU, VOL, dict, cpu_only=True)
            SuspendedProcess()
            self.c.turn.fence.attempts = 1
            self.started.set()
            if not self.proceed.wait(4):
                raise TimeoutError
            row = self.row(pol)
            if self.mode == "unknown":
                raise ValueError("private")
            if self.mode == "cancel":
                row.update(status="HOLD_PILOT",real_dispatches=None,neural_inference="HOLD_UNKNOWN_EFFECT")
                row.pop("completion")
            else:
                row.update(status=pc.SUCCESS, real_dispatches=1, neural_inference="COMPLETION_OBSERVED")
            return row
            yield  # original generator protocol

        self.enterContext(patch.object(gw, "prepare", prepare))
        self.enterContext(patch.object(gw.launch, "detached_class", return_value=self.process))
        self.enterContext(patch.object(gw.pilot, "_engine", engine))
        self.enterContext(patch.object(gw.NativeFence,"check_result",lambda *a:None))

    def body(self, stream=False):
        return gw.normalize(dict(model="Rapid",stream=stream,context_tokens=512,max_tokens=64,
                            threads=2,bce_device="CPU",messages=[dict(role="user",content="fixture")]))[0]

    def wait(self):
        self.c.thread.join(6)
        self.assertFalse(self.c.busy())
        self.assertIsNone(self.c.store.fd)
        return self.c.snapshot(self.c.task["id"])

    def test_unary_stream(self):
        original = gw.pilot.lookup_policy
        for stream in (False, True):
            task = self.c.generate(self.body(stream))
            self.assertIn("id",task)
            self.assertEqual(self.wait()["status"],pc.SUCCESS)
            self.assertEqual(self.c.turn.timeline,["ADMITTING","LOOKUP_VERIFIED","RUNNING",
                "COMPLETING","FINALIZING","VERIFY_RELEASE","VERIFY_STORAGE","CUSTODY_CLOSED"])
        self.assertEqual(self.process.call_count,2)
        self.assertEqual(len(self.s.expected["reports"]),2)
        self.assertIs(original, gw.pilot.lookup_policy)

    def test_cancel_overlap_then_new_turn(self):
        self.proceed.clear()
        self.mode = "cancel"
        task = self.c.generate(self.body(True))
        self.assertTrue(self.started.wait(2))
        self.assertEqual(self.c.stop_task("wrong")["status"],"HOLD_TASK_CHANGED")
        self.assertFalse(self.c.cancel.is_set())
        self.assertEqual(self.c.stop_task(task["id"])["status"],"STOP_REQUESTED")
        self.assertNotIn("id",self.c.generate(self.body()))
        self.assertIsNotNone(self.c.store.fd)
        self.proceed.set()
        result = self.wait()
        self.assertEqual(result["neural_inference"],"HOLD_UNKNOWN_EFFECT")
        self.assertIsNone(result["real_dispatches"])
        self.assertEqual(self.c.phase,"READY")
        self.assertFalse(self.s.expected["reports"])
        self.mode = "complete"
        self.assertNotEqual(self.c.generate(self.body())["id"],task["id"])
        self.assertEqual(self.wait()["status"],pc.SUCCESS)

    def test_shutdown_completion_wins(self):
        self.proceed.clear()
        self.c.generate(self.body(True))
        self.assertTrue(self.started.wait(2))
        closer = threading.Thread(target=self.c.close)
        closer.start()
        self.assertTrue(self.c.cancel.wait(2))
        self.assertTrue(closer.is_alive())
        self.assertIsNotNone(self.c.store.fd)
        self.proceed.set()
        closer.join(6)
        self.assertFalse(closer.is_alive())
        self.assertEqual(self.wait()["status"],pc.SUCCESS)
        self.assertEqual(self.c.phase,"CLOSED")
        self.assertNotIn("id",self.c.generate(self.body()))
        self.assertEqual(len(self.s.expected["reports"]),1)

    def test_http_done_is_not_custody_and_replay_refused(self):
        server = object.__new__(gw.Server)
        server.controller = self.c
        server.gate = threading.RLock()
        server.blocked, server.active, server.used = False, None, set()
        self.proceed.clear()
        self.mode = "cancel"
        lease, _ = server.start(self.body(True), "a"*32)
        self.assertTrue(self.started.wait(2))
        self.assertFalse(server.cancel("b"*32))
        self.assertTrue(server.cancel("a"*32))
        server.done(lease)
        self.assertIsNone(server.active)
        self.assertEqual(server.start(self.body(), "b"*32), (None,"HOLD_CONTROLLER_OCCUPIED"))
        self.proceed.set()
        self.wait()
        with self.assertRaisesRegex(ValueError, "HOLD_REQUEST_ID_REUSE"):
            server.start(self.body(), "a"*32)
        self.process.assert_called_once()

    def test_bad_lookup_prevents_launch(self):
        self.host["storage"]["medium"] = "UNKNOWN"
        self.c.generate(self.body())
        self.wait()
        self.assertTrue(self.c.turn.lookup_failed)
        self.assertEqual(self.c.phase,"QUARANTINED")
        self.process.assert_not_called()

    def test_replaced_model(self):
        self.source.initial = (2,3)
        self.c.generate(self.body())
        self.wait()
        self.process.assert_not_called()
        self.assertTrue(self.c.quarantined)

    def test_unknown_release(self):
        self.mode = "unknown"
        self.c.generate(self.body())
        self.assertEqual(self.wait()["status"],"HOLD_PORTABLE_CUSTODY")
        self.assertTrue(self.c.quarantined)
        self.assertNotIn("id",self.c.generate(self.body()))
        self.process.assert_called_once()

    def test_bad_export(self):
        with patch.object(self.c.store, "observe", return_value="HOLD"):
            self.c.generate(self.body())
            self.assertNotIn("completion",self.wait())
            self.assertTrue(self.c.quarantined)

    def test_refusals(self):
        self.assertEqual(self.c.generate(dict(self.body(),threads=3))["status"],"HOLD_RESOURCE_INTENT")
        self.assertIsNone(self.c.store.fd)
        self.mode = "early"
        self.c.generate(self.body())
        self.assertEqual(self.wait()["real_dispatches"],0)
        self.assertEqual(self.c.phase,"READY")
        self.process.assert_not_called()

    def test_limits(self):
        for delta in (dict(device="GPU"),dict(role="Complex"),dict(persistent=True)):
            self.assertNotIn("id",self.c.generate(dict(self.body(),**delta)))
        with patch.object(pc.shutil,"disk_usage",return_value=NS(free=0)):
            self.assertEqual(self.c.generate(self.body())["status"],"HOLD_STORAGE_BUDGET")
        with patch.object(pc,"LIMIT",0):
            self.assertEqual(self.c.generate(self.body())["status"],"HOLD_REPORT_QUOTA")
        self.assertIsNone(self.c.store.fd)
        self.process.assert_not_called()

    def test_probe_sanitized(self):
        cap = dict(delivery="BCE_PORTABLE_CPU_EXPERIMENTAL", schema="BCE-GENESIS-G16.8R-1",
                   roles=["Rapid"],device="CPU",stream=True,tools="UNSUPPORTED",persistent=False,
                   repeated_turns=True,policy_promotion=False,stopping=False,admission="ORIGINAL_PER_REQUEST")
        api = Mock()
        api.read_credential.return_value = (1,"private","id")
        for accepted in (True,False):
            cap["repeated_turns"] = accepted
            api.call.side_effect = [(200,dict(object="list",data=[dict(id="Rapid")])), (200,cap)]
            with redirect_stdout(io.StringIO()) as out:
                if accepted:
                    self.assertEqual(service.probe(api,"path"),0)
                else:
                    with self.assertRaises(ValueError):
                        service.probe(api,"path")
            self.assertNotIn("private",out.getvalue())


class Owner(PortableBase):
    def exercise(self, accepted):
        import portable_service as original
        self.open()
        events = []

        class FakeACL:
            def new_root(self, parent):
                session = parent/("BCE-Genesis-Harness-"+"a"*32)
                session.mkdir()
                return session

            def write(self, path, value):
                events.append("created")
                path.touch(exist_ok=False)
                return path.stat().st_ino

            def remove(self, path, identity):
                if path.stat().st_ino != identity:
                    raise ValueError
                path.unlink()
                events.append("removed")

            def verify(self, path, directory):
                if not directory or not path.is_dir():
                    raise ValueError

        class FakeServer:
            origin = "fixture"
            def __init__(self,*args):
                pass
            def serve_forever(self, **kw):
                events.append("served")
            def begin_stop(self):
                pass
            def server_close(self):
                events.append("closed")

        self.enterContext(patch.object(service,"ROOT",self.package))
        self.enterContext(patch.object(original,"ROOT",self.package))
        self.enterContext(patch.object(original,"WindowsACL",FakeACL))
        self.enterContext(patch.object(original,"DeliveryServer",FakeServer))
        self.enterContext(patch.object(original.runtime,"verify_archive",return_value=self.parent/"a.zip"))
        held = self.enterContext(patch.object(gw,"HeldFile"))
        held.return_value.__enter__.return_value = NS(initial=(1,2),sha256="b"*64,
            model_map={"map_sha256":"2"*64},has_chat_template=accepted,has_split_metadata=False)
        import contextlib
        with redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = service.serve(original,gw,self.s,self.model,dict(engine_archive_sha256=gw.backend.ARCHIVE),0)
        self.assertIsNone(self.s.session)
        self.assertFalse(list(self.s.sessions.iterdir()))
        self.assertEqual(code,0 if accepted else 2)
        self.assertEqual(events,["created","created","served","closed","removed","removed"] if accepted else [])

    def test_owner_route(self):
        self.exercise(True)

    def test_config_refusal_no_orphan(self):
        self.exercise(False)
