"""Cloud boundary tests only. Real controller and worker, no model or Windows claims."""
import hashlib
import io
import os
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_g21_policy_store as fixtures
import g21_stream_policy as sp
import g21_integrated as run
from g21_integrated import builder

ps = sp.ps
gateway = fixtures.service.e


class Integrated(unittest.TestCase):
    def setUp(self):
        f = self.f = fixtures.Lifecycle()
        self.addCleanup(f.doCleanups)
        f.setUp()
        self.c = sp.streaming_controller(gateway.Controller)(workspace=f.ws)
        self.messages = {}
        self.enterContext(patch.object(sp,"send",side_effect=self.messages.__setitem__))
        self.audit = self.enterContext(patch.object(sys,"addaudithook"))
        self.exclusive = self.enterContext(patch.object(run,"exclusive_read"))
        self.body,_ = gateway.normalize(dict(model="Rapid",stream=True,context_tokens=512,
            max_tokens=64,threads=2,bce_device="CPU",messages=[dict(role="user",content="fixture")]))

    def open(self):
        self.c.configure(self.f.body,persist=False)
        self.reader = ps.Store(self.f.ws)
        self.store = self.c.store
        self.addCleanup(self.store.close_lock)
        self.path = self.store.path/ps.LOCK

    def turn(self, kind="cancel"):
        self.open()
        pilot = ps.product.pilot
        self.enterContext(patch.object(pilot.pm,"binding",return_value=(None,None,"1"*64)))
        def init_byte(*args):
            self.assertEqual(self.path.read_bytes(),b"")
            self.path.write_bytes(b"0")  # Windows-only initialization boundary
        self.enterContext(patch.object(pilot.pm.PolicyMemory,"_current_scope",side_effect=init_byte))
        self.enterContext(patch.object(pilot.pm.PolicyMemory,"_budget",return_value=1024))
        started = threading.Event()
        def boundary(*args, policy_dir, cancel, **kw):
            if kind == "early":
                cancel.set()
                return dict(status="HOLD_PILOT",release="NOT_STARTED",real_dispatches=0)
            policy = pilot.lookup_policy({},policy_dir,"a"*64,"c"*64,dict,cpu_only=True)
            if kind == "after_lookup":
                cancel.set()
                return dict(policy=policy,status="HOLD_PILOT",release="NOT_STARTED",real_dispatches=0)
            if kind == "raise":
                raise OSError("private")
            started.set()
            if kind == "shutdown":
                self.assertTrue(cancel.wait(3))
                self.store.completed_lock()
            else:
                cancel.set()
            row = dict(policy=policy,release="OWNED_JOB_EXIT",real_dispatches=None,
                       status="HOLD_PILOT",neural_inference="HOLD_UNKNOWN_EFFECT")
            if kind == "race":
                row.update(status="PILOT_COMPLETION_RELEASE_PASS",real_dispatches=1,
                           neural_inference="COMPLETION_OBSERVED",model_sha256=ps.MODEL_SHA,
                           runtime_sha256=pilot.real.SERVER_SHA,volume_sha256="c"*64,
                           hardware_sha256="a"*64,strategy_sha256="1"*64,map_sha256="2"*64,
                           role="Rapid",load_ms=1,wall_us=123,memory={},resource_scope="fixture",
                           completion=dict(tokens_predicted=2,tokens_evaluated=3))
            return row
        bridge = self.enterContext(patch.object(gateway.ResourceBridge,"generate",side_effect=boundary))
        self.assertEqual(self.c.generate(self.body)["status"],"EXECUTION_PENDING")
        if kind == "shutdown":
            self.assertTrue(started.wait(3))
            self.assertIsNotNone(self.store.lock_fd)
            self.c.close()
        self.c.thread.join(5)
        self.assertFalse(self.c.busy())
        bridge.assert_called_once()
        self.assertIsNone(self.store.lock_fd)
        return self.messages["STORE_FINAL"]

    def test_scoped_binding(self):
        base = builder.c
        original = (fixtures.repo/base.GATEWAY).read_bytes()
        for data,pin in [(original,base.CANDIDATE_GATEWAY_SHA),
                         (original.replace(builder.MARKER,base.BINDING+builder.MARKER),base.POLICY_GATEWAY_SHA),
                         (original.replace(builder.MARKER,builder.BINDING+builder.MARKER),builder.BOUND_SHA),
                         (Path(sp.__file__).read_bytes(),builder.STREAM_SHA),
                         (Path(ps.__file__).read_bytes(),base.POLICY_SHA)]:
            self.assertEqual(hashlib.sha256(data).hexdigest(),pin)
        self.assertEqual(type(self.c).__base__,gateway.Controller)
        self.f.configure()
        with self.assertRaisesRegex(ValueError,"POLICY_TURN"):
            self.f.c.generate(self.body)
        with self.assertRaises(ValueError):
            sp.streaming_controller(type(self.f.c))

    def test_reuse_foreign_session_and_untrusted_store(self):
        self.open()
        with self.assertRaises(FileExistsError):
            ps.Store(self.f.ws,create=True)
        with self.assertRaises((ValueError,FileNotFoundError)):
            ps.Store(self.f.workspace("b"))
        with self.assertRaises(ValueError):
            ps.locations(self.f.ws/"other")

    def test_medium_volume(self):
        for medium,volume in (("HDD","c"),("UNKNOWN","c"),("SSD","d")):
            self.f.host.update(storage={"medium":medium},volume_sha256=volume*64)
            with self.assertRaisesRegex(ValueError,"POLICY_SSD"):
                ps.require_ssd(self.f.ws,self.f.root)

    def test_refusal_before_worker(self):
        self.open()
        self.assertEqual(self.c.generate(dict(self.body,authorize=False))["real_dispatches"],0)
        self.assertTrue(self.messages["STORE_FINAL"]["closed"])
        self.assertEqual(self.messages["STORE_FINAL"]["mode"],"HOLD")
        with self.assertRaises(ValueError):
            self.c.generate(self.body)

    def test_cancel_before_lookup(self):
        self.assertEqual(self.turn("early")["mode"],"HOLD")

    def test_after_lookup_before_attempt(self):
        final = self.turn("after_lookup")
        self.assertTrue(final["closed"] and final["lookup"])
        self.assertEqual(final["mode"],"HOLD")

    def test_cancel_after_lookup_retention_only(self):
        final = self.turn()
        self.assertIsNone(self.c.task["real_dispatches"])
        mode,snap = run.retention(self.reader,final)
        self.assertEqual(mode,sp.LOCK_ONLY)
        self.assertEqual(snap,sp.lock_only(self.reader))
        self.exclusive.assert_called_once()
        self.assertEqual(self.reader.inventory(1),[ps.LOCK])
        self.c.close()
        self.c.close()
        self.assertEqual(snap,sp.snapshot(self.reader,mode))

    def test_shutdown_waits_for_worker(self):
        self.assertEqual(self.turn("shutdown")["mode"],sp.LOCK_ONLY)
        self.assertFalse(self.c.quarantined)

    def test_exception_after_lookup(self):
        final = self.turn("raise")
        self.assertTrue(final["closed"])
        self.assertEqual(final["mode"],"HOLD")
        self.assertNotIn("private",repr(final))

    def test_completed_race_requires_report(self):
        final = self.turn("race")
        mode,snap = run.retention(self.reader,final)
        self.assertEqual(mode,sp.REPORT)
        self.assertEqual(snap,self.reader.snapshot())
        with self.assertRaises(ValueError):
            sp.lock_only(self.reader)
        (self.reader.path/snap[1]).rename(self.f.root/"saved")
        with self.assertRaises(ValueError):
            run.retention(self.reader,final)

    def test_unknown_entries_untouched(self):
        final = self.turn()
        for name in ("ann-policy.stage","unknown","temp.part","bce-ann-preflight-"+"a"*32+".json"):
            path = self.store.path/name
            path.write_bytes(b"foreign")
            with self.assertRaises(ValueError):
                run.retention(self.reader,final)
            with self.assertRaises(PermissionError):
                self.audit.call_args.args[0]("os.remove",(str(path),-1))
            self.assertEqual(path.read_bytes(),b"foreign")
            path.rename(self.f.root/name)

    def test_bad_byte(self):
        self.turn()
        self.path.write_bytes(b"1")
        with self.assertRaises(ValueError):
            sp.lock_only(self.reader)

    def test_links_and_replacement(self):
        final = self.turn()
        other = self.f.root/"held"
        os.link(self.path,other)
        with self.assertRaises(ValueError):
            sp.lock_only(self.reader)
        self.path.rename(self.f.root/"previous")
        self.path.symlink_to(other)
        with self.assertRaises(ValueError):
            sp.lock_only(self.reader)
        self.path.rename(self.f.root/"link")
        self.path.write_bytes(b"0")
        with self.assertRaises(ValueError):
            run.retention(self.reader,final)

    def test_acl_and_handle_failure(self):
        final = self.turn()
        with patch.object(self.reader.acl,"verify_data",side_effect=ValueError("owner")):
            with self.assertRaises(ValueError):
                run.retention(self.reader,final)
        self.exclusive.side_effect = ValueError("handle")
        with self.assertRaises(ValueError):
            run.retention(self.reader,final)

    def test_private_receipts(self):
        final = self.turn()
        for bad in (None,{},dict(final,closed=False),dict(final,lookup=1),dict(final,mode=sp.REPORT),
                    dict(final,seal="a"*64),dict(final,stage="lookup"),dict(final,extra="private")):
            with self.assertRaises(ValueError):
                run.retention(self.reader,bad)

    def test_manifest_digest_and_variant(self):
        import portable_manifest as pm
        source = "a"*40
        files = {str(i):{} for i in range(894)}
        for path,pin in [(builder.c.GATEWAY,builder.BOUND_SHA),(builder.c.POLICY,builder.c.POLICY_SHA),
                         (builder.STREAM,builder.STREAM_SHA)]:
            files[path] = dict(sha256=pin)
        m = dict(files=files,source=source,engine_archive_sha256=builder.c.ARCHIVE_SHA,model_included=False)
        with patch.object(pm,"verify",return_value=m),patch.object(builder,"sha",return_value="b"*64):
            self.assertIs(builder.identity(self.f.root,source,"b"*64),m)
            with self.assertRaises(ValueError):
                builder.identity(self.f.root,source,"c"*64)
            files[builder.c.GATEWAY]["sha256"] = builder.c.POLICY_GATEWAY_SHA
            with self.assertRaises(ValueError):
                builder.identity(self.f.root,source,"b"*64)

    def test_leaked_creator(self):
        with patch.object(ps.Store,"close_lock"):
            final = self.turn_with_refused_dispatch()
        self.assertFalse(final["closed"])
        self.assertEqual(final["mode"],"HOLD")
        self.assertIsNotNone(self.store.lock_fd)

    def turn_with_refused_dispatch(self):
        self.open()
        self.c.generate(dict(self.body,authorize=False))
        return self.messages["STORE_FINAL"]

    def test_private_channel_order_and_redaction(self):
        from contextlib import redirect_stdout
        wire = io.BytesIO()
        for name,val in (("G211R_STORE_SETUP",'"configured"'),("BCE_HARNESS_READY",'{"path":"private"}'),
                         ("G211R_SIGNAL","true"),("G211R_STORE_FINAL",'{"seal":"private"}'),
                         ("BCE_HARNESS_EXIT","{}"),("G211R_CLEANUP_OBSERVER","{}"),("G211R_ORDER","{}")):
            wire.write((name+" "+val+chr(10)).encode())
        wire.seek(0)
        records,public = {},io.StringIO()
        with redirect_stdout(public):
            run.collect(wire,records,run.Queue(),run.Queue(),run.Queue())
        self.assertEqual(public.getvalue(),"")
        self.assertTrue(run.bound_pipe(records))
        records["G211R_STORE_FINAL"] = records.pop("G211R_STORE_FINAL")
        self.assertFalse(run.bound_pipe(records))

    def test_pipe_rejects_duplicate_or_oversized_receipts(self):
        for raw in (b"G211R_STORE_FINAL {}\n"*2,b"G211R_STORE_FINAL "+b"x"*8193,
                    b'G211R_STORE_FINAL {"mode":1,"mode":2}\n'):
            records = {}
            run.collect(io.BytesIO(raw),records,run.Queue(),run.Queue(),run.Queue())
            self.assertTrue(records["invalid"])


if __name__ == "__main__":
    unittest.main()
