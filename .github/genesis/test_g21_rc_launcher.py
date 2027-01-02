"""Cloud-only admission, plan and negative custody controls."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock
import g21_rc_launcher as launcher
import g21_rc_plan
import g21_rc_session as s
import g21_rc_protocol as protocol
from test_g21_portable_store import PortableBase
from g21_rc_custody import Custody, MODEL


def fixture_case(root):
    case = object.__new__(Custody)
    case.root,case.repo,case.budget = root,launcher.REPO,Mock()
    case.objects = {}
    case.check = Mock(return_value=1)
    case.transition = Mock()
    case.confirm = Mock()
    return case
from test_g21_rc_protocol import ADMIT


class Entry(unittest.TestCase):
    def test_pins(self):
        raw,pin = launcher.read_pin(launcher.PLAN,65536)
        plan = protocol.decode(raw)
        self.assertEqual(plan,g21_rc_plan.plan())
        self.assertEqual(launcher.check_checkout(pin),plan["inputs"])
        self.assertEqual(len(plan["inputs"]),35)
        self.assertEqual(plan["jobs_authorized"],0)
        self.assertIsNone(plan["workflow"])
        with self.assertRaises(ValueError):
            launcher.check_checkout("0"*64)

    def test_head_pin_required(self):
        for invalid in ("HEAD","f"*39,"../bad",None):
            with self.assertRaises(ValueError):
                launcher.lineage(invalid,"private")

    def test_unrelated_origin_rejected(self):
        with patch.object(launcher.subprocess,"check_output",return_value=b"https://github.com/other/repo"):
            with self.assertRaises(ValueError):
                launcher.lineage("a"*40,"private")

    def test_bad_checkout_before_import(self):
        with patch.object(launcher.importlib,"import_module") as loader:
            delivery = Mock()
            delivery.verify.return_value = {"manifest_sha256":"old"}
            with self.assertRaises(ValueError):
                launcher.load_package(Path("bad"),{},delivery)
            loader.assert_not_called()

    def test_no_program_from_fixture(self):
        with patch.object(launcher,"lineage"),patch.object(launcher,"bootstrap",side_effect=ValueError("private")):
            result,finalize = launcher.qualify(None,None,expected_head=None)
        self.assertIsNone(finalize)
        self.assertEqual(result,dict(first_unconfirmed="bootstrap",authority=False,qualification="HOLD"))

    def test_swap_before_restart(self):
        with patch.object(launcher,"lineage"),patch.object(launcher,"bootstrap",side_effect=[1,2]), patch.object(
                s.Trial,"session") as session:
            result,finalize = launcher.qualify(fixture_case(Path("/fixture")),None,expected_head=None)
            session.assert_called_once()
            self.assertIsNone(finalize)
            self.assertEqual(result["first_unconfirmed"],"restart_identity")

    def test_pinned_input_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/"source"
            src.write_bytes(b"fixture")
            (src.parent/"other").hardlink_to(src)
            with self.assertRaises(ValueError):
                launcher.read_pin(src,12)

    def test_task_order_single_use(self):
        trial = s.Trial()
        with patch.object(s,"request",side_effect=ValueError) as send:
            with self.assertRaises(ValueError):
                trial.advance_turn(None,None,None,None,"cancel")
            send.assert_not_called()

class Disposal(PortableBase):
    def test_after_disposal_never_authorizes(self):
        trial = s.Trial()
        trial.sequence.progress = list(s.q.STEPS[:-1])
        self.open()
        self.complete()
        self.complete()
        self.s.close()
        snapshot = s.q.read_private()
        trial.sequence.last = snapshot
        with tempfile.TemporaryDirectory() as tmp, patch.object(launcher,"lineage"), patch.object(launcher,"bootstrap",return_value=1), \
             patch.object(s,"Trial",return_value=trial),patch.object(trial,"session"):
            case = fixture_case(Path(tmp))
            pre,after = launcher.qualify(case,None,expected_head=None)
            self.assertEqual(pre["checks"]["disposed"],"NOT_OBSERVED")
            receipt = after({"fixture":True})
            case.confirm.assert_called_once()
            self.assertEqual(receipt["checks"]["disposed"],"MATCH")
            self.assertFalse(receipt["authority"])
            self.assertEqual(receipt["qualification"],"HOLD")
            with self.assertRaises(ValueError):
                after(lambda _:True)

    def test_disposal_refused_on_residue(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(launcher,"lineage"), patch.object(launcher,"bootstrap",return_value=1), \
             patch.object(s.Trial,"session"), patch.object(s.q,"read_private",return_value=None):
            trial = self.enterContext(patch.object(s,"Trial")).return_value
            trial.sequence_steps = s.q.STEPS
            trial.sequence.progress = list(s.q.STEPS[:-1])
            trial.sequence.failure = trial.sequence.last = None
            p = Path(tmp)/MODEL
            p.touch()
            pre,after = launcher.qualify(fixture_case(Path(tmp)),None,expected_head=None)
            with self.assertRaises(ValueError):
                after(lambda _:True)
            self.assertTrue(p.exists())


class Startup(PortableBase):
    def test_early_hold_preserves_absence(self):
        trial = s.Trial()
        row = dict(ADMIT,medium="UNKNOWN",command="MEDIA_UNRECOGNIZED",first_failure="medium",
                   ssd="RAISED",cpu_identity="UNOBSERVED",volume_identity="UNOBSERVED",native_match="UNOBSERVED")
        pipe = Mock()
        pipe.take.side_effect = [[row,20,False],dict(entered_session=False,writes=0,attempts=0,accepted=False),
                                 dict(calls=0,errors=0,cleanup="UNOBSERVED",operations={})]
        child = Mock()
        child.wait.return_value=2
        with patch.object(s,"child_process",return_value=(child,pipe)), patch.object(s,"request") as req:
            with self.assertRaisesRegex(ValueError,"HOLD_ADMISSION"):
                trial.session(self.package,self.model,False,None,None)
            req.assert_not_called()
        receipt = trial.projection()
        self.assertEqual(receipt["first_unconfirmed"],"admission_medium")
        self.assertEqual(receipt["startup"]["full_cleanup"],"NOT_RUN")
        self.assertEqual(receipt["startup"]["credentials"],dict(api="NOT_CREATED",owner="NOT_CREATED"))
        self.assertFalse(receipt["owners"][0]["cleanup_18"])
        self.assertEqual(receipt["qualification"],"HOLD")

    def test_second_refusal_requires_continuity(self):
        before = s.recovery.result("REVALIDATE_ON_RESTART",credentials=s.recovery.ABSENT,count=2)
        for retained,expected in [(False,"UNCONFIRMED"),(True,"BEFORE_SESSION")]:
            result = s.recovery.refusal(before=before,after=before,entered_session=False,
                       writes=0,attempts=0,accepted=False,retained=retained)
            self.assertEqual(result["scope"],expected)


class PinnedViews(unittest.TestCase):
    def read(self, **drift):
        import io
        import stat
        from types import SimpleNamespace
        base = dict(st_ino=8, st_dev=3, st_mode=stat.S_IFREG, st_nlink=1, st_size=3,
                    st_birthtime_ns=10, st_ctime_ns=10, st_mtime_ns=14)
        named = SimpleNamespace(**base)
        opened = dict(base, st_ctime_ns=24)
        stream = io.BytesIO(b"pin")
        stream.fileno = lambda: 5
        path = Mock()
        path.open.return_value = stream
        path.is_symlink.return_value = False
        path.is_file.return_value = True
        path.lstat.side_effect = [named,named,named,SimpleNamespace(**(base | drift.get("path",{})))]
        fd = [SimpleNamespace(**(opened | drift.get(k,{}))) for k in ("open","close")]
        with patch.object(launcher,"os",SimpleNamespace(name="nt",fstat=Mock(side_effect=fd))):
            return launcher.read_pin(path,3)

    def test_same_object_different_stable_ctimes(self):
        self.assertEqual(self.read()[0],b"pin")

    def test_reject_substitution_and_clock_drift(self):
        for view,field in (("path","st_ctime_ns"),("close","st_ctime_ns"),
                           ("open","st_birthtime_ns"),("open","st_ino"),("open","st_nlink")):
            with self.subTest(view=view,field=field), self.assertRaises(ValueError):
                self.read(**{view:{field:99}})
