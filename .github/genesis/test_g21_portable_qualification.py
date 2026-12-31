"""Private reader and structural fixtures only. No runtime evidence."""
import json
import unittest
from unittest.mock import patch, Mock

from test_g21_portable_store import PortableBase, ps
from test_g21_cancel import evidence
from test_g21_cpu_session import replies
import g21_portable_qualification as q


class Check(PortableBase):
    def setUp(self):
        super().setUp()
        self.open()
        self.gate = q.Sequence()
        self.session = self.create("a")

    def create(self, letter):
        self.s.session = self.s.sessions/("BCE-Genesis-Harness-"+letter*32)
        self.s.session.mkdir()
        return self.s.session

    def start(self, step="fresh"):
        self.gate.advance(step,session=self.session,attestation=dict(
            source=q.SOURCE,manifest=q.MANIFEST,admission=dict(
                ssd="RETURNED", discovery="RETURNED", command="SSD", storage_calls=1, medium="SSD",
                cpu_identity="PRESENT", volume_identity="PRESENT", native_match="MATCH", first_failure="NONE"),
            preflight="MATCH", isolated=True, owner_exclusive=True, model_verified=True))

    def observe(self, stream, seal=None):
        self.complete()
        self.gate.advance("stream" if stream else "unary",session=self.session,
            seal=seal or q.private_seal(self.s),attestation=dict(stream=stream,real_dispatches=1,attempts=1,
            release="OWNED_JOB_EXIT", effect="COMPLETION_OBSERVED", wire_verified=True,
            report_bound=True,promoted=False))

    def exit(self, step, bad=False):
        self.session.rmdir()
        self.s.session = None
        self.s.close()
        trace = dict(calls=1, errors=0, cleanup=True,
            operations={k:"MATCH" if k.endswith(".identity") else "RETURNED" for k in q.cleanup.OPS},
            credentials=dict(api="ABSENT",owner="ABSENT"),
            directories={k:dict(state="ABSENT") for k in ("session","workspace","work","policy")})
        if bad:
            trace["operations"].pop("owner.remove")
        self.gate.advance(step,attestation=dict(cleanup=trace,shutdown=True,exit=0,absent=True))

    def first(self):
        self.start()
        self.observe(False)
        self.observe(True)

    def restart(self):
        self.first()
        self.exit("exit_first")
        self.open()
        self.session = self.create("b")
        self.start("restart")

    def cancel(self, wire, order):
        self.gate.advance("cancel",session=self.session,seal=q.private_seal(self.s),
                          attestation=dict(order=order,wire=wire))

    def test_two_sessions(self):
        self.restart()
        self.lookup()
        self.store.finish(False)
        self.store.close()
        self.cancel(q.WIRE,evidence())
        self.exit("exit_second")
        self.gate.advance("disposed",attestation=dict(package_absent=True,temporary_model_absent=True,
                                                     foreign_data_removed=False))
        projection = self.gate.projection()
        self.assertEqual(list(projection["checks"].values()),["MATCH"]*8)
        self.assertEqual(projection["qualification"],"HOLD")
        for secret in (self.session.name,self.s.head,self.s.volume,str(self.parent),"dpapi"):
            self.assertNotIn(secret,json.dumps(projection))

    def test_no_takeover(self):
        with patch.object(ps,"require_ssd",side_effect=AssertionError), patch.object(
                self.s.acl.__class__,"create_private",side_effect=AssertionError):
            self.start()
            self.assertEqual(self.gate.last[2],q.private_seal(self.s))

    def test_wrong_order_latched(self):
        with self.assertRaises(ValueError):
            self.start("restart")
        with self.assertRaises(ValueError):
            self.start()
        self.assertEqual(self.gate.projection()["checks"]["fresh"],"HOLD")

    def test_private_seal_mismatch(self):
        self.start()
        with self.assertRaises(ValueError):
            self.observe(False, b"wrong")

    def test_cleanup_incomplete(self):
        self.first()
        with self.assertRaises(ValueError):
            self.exit("exit_first",True)

    def test_completion_race(self):
        self.restart()
        self.complete()
        with self.assertRaises(ValueError):
            self.cancel(q.WIRE,evidence())
        self.assertEqual(len(self.s.expected["reports"]),3)

    def test_effect_not_zero(self):
        self.restart()
        with self.assertRaises(ValueError):
            self.cancel(q.WIRE,dict(evidence(),real_dispatches=0))

    def test_no_done(self):
        self.restart()
        with self.assertRaises(ValueError):
            self.cancel(dict(q.WIRE,cancel_error_without_finish_or_done=False),evidence())

    def test_foreign_entry(self):
        (self.s.policy/"ann-policy.stage").touch()
        with self.assertRaises(ValueError):
            self.start()
        self.assertTrue((self.s.policy/"ann-policy.stage").exists())

    def test_preflight_specific_profile(self):
        answers = replies()
        expected = q.read_private(self.session)
        for status in ("HOLD","MATCH"):
            http = Mock(side_effect=list(answers))
            self.assertEqual(q.preflight(http,1234,"api","owner",self.session,expected),status)
            self.assertEqual(http.call_count,5)
            answers[-1][1].update(delivery="BCE_PORTABLE_CPU_EXPERIMENTAL", repeated_turns=True,
                                  policy_promotion=False,auto_role=False)

    def test_auth_failure_short_circuit(self):
        http = Mock(return_value=(200,{}))
        self.assertEqual(q.preflight(http,1234,"api","owner",self.session,None),"HOLD")
        self.assertEqual(http.call_count,1)


class Diagnostic(PortableBase):
    def exercise(self, media):
        import portable_service as service
        import g21_portable_scope as private
        from types import SimpleNamespace
        import threading
        import sys
        hd = ps.product.hd
        collect = hd.WindowsProbe.collect
        calls = []
        def probe(obj,folder,run):
            return collect(obj,SimpleNamespace(drive="D:"),run)
        def command(args,**kw):
            storage = "Get-Volume -FilePath" in args[-1]
            calls.append(storage)
            data = dict(media=media,bus="private") if storage else dict(cpu=[dict(Name="private")],machine="private",gpu=[])
            return SimpleNamespace(stdout=json.dumps(data).encode())
        def windows_volume(folder):
            return "c"*64
        # Restore the actual discover function behind PortableBase's test double.
        discover = ORIGINAL_DISCOVER
        for obj,key,value in (
            (hd,"discover",discover), (hd.WindowsProbe,"collect",probe),
            (hd,"windows_volume",windows_volume), (hd.platform,"system",lambda:"Windows"),
            (hd,"windows_cpu_fallback",lambda:(None,None)), (hd.subprocess,"run",command),
            (hd.shutil,"which",lambda n:n if n=="powershell.exe" else None)):
            self.enterContext(patch.object(obj,key,value))
        self.enterContext(patch.dict(discover.__kwdefaults__,resources=lambda p:dict(ram_total=100)))
        target = private.Scope()
        self.addCleanup(target.close)
        worker = threading.gettrace()
        with q.setup_trace(service,target,self.model) as observer:
            if media == "SSD":
                target.open(self.package,self.model)
            else:
                with self.assertRaisesRegex(ValueError,"HOLD_POLICY_SSD"):
                    target.open(self.package,self.model)
                self.assertFalse(target.root.exists())
        self.assertIsNone(sys.gettrace())
        self.assertIs(threading.gettrace(),worker)
        self.assertEqual(calls.count(True),1)
        result = observer.receipt()
        self.assertNotIn("private",json.dumps(result))
        return result

    def test_setup_one_command(self):
        row = self.exercise("SSD")
        self.assertEqual(q.admission(row),"SSD_SAME_VOLUME")
        self.assertEqual(q.admission(dict(row,storage_calls=2)),"HOLD")

    def test_setup_unknown_before_any_creation(self):
        row = self.exercise("private")
        self.assertEqual(row["first_failure"],"medium")
        self.assertEqual(row["command"],"MEDIA_UNRECOGNIZED")
        self.assertEqual(row["native_match"],"UNOBSERVED")
        self.assertEqual(q.admission(row),"HOLD")


ORIGINAL_DISCOVER = ps.product.hd.discover


def controller_fixture():
    from test_g21_portable_controller import Repeated
    return Repeated()


class Boundary(unittest.TestCase):
    def test_owner_to_reader(self):
        fixture = controller_fixture()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture.proceed.clear()
        task = fixture.c.generate(fixture.body())
        self.assertTrue(fixture.started.wait(2))
        with self.assertRaises(ValueError):
            q.closed(fixture.c, task["id"])
        fixture.proceed.set()
        fixture.wait()
        with self.assertRaises(ValueError):
            q.closed(fixture.c,"different")
        self.assertEqual(q.closed(fixture.c,task["id"]),q.read_private(fixture.s.session)[2])


class Sources(unittest.TestCase):
    def test_explicit_delivery_and_observer_closure(self):
        import g21_portable_plan as plan
        receipt = json.loads((plan.HERE.parents[1]/"docs/nexus-x10/PORTABLE-CPU-PLAN.json").read_bytes())
        self.assertEqual(receipt,plan.plan())
        self.assertEqual(receipt["jobs_authorized"],0)
        self.assertIsNone(receipt["workflow"])
        for module in (*plan.delivery.PINS,"g21_setup_observer","g21_cancel_observer",
                       "g21_1r_cleanup_observer","g21_portable_candidate","g21_cpu_delivery"):
            self.assertIn(".github/genesis/"+module+".py",receipt["static_sources_sha256"])
