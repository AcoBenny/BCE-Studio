"""Focused contracts only. No Windows process, network or model execution."""
import inspect
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import g21_1r_probe as probe

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"docs/nexus-x10/genesis"))
import resource_harness_endpoint as rh

pilot = rh.pilot
launch = rh.launch
diagnostic = launch.membership.diagnostic
CAP = probe.JOB_CAP
COUNTERS = dict(active_processes=1, job_limit_bytes=CAP, private_bytes=42, peak_job_commit_bytes=84)
HOST = dict(ram_total=16 << 30, ram=12 << 30, commit=10 << 30)


def fixture():
    member = dict(pid=777777, owned_pid=True, state="LIVE", status="HANDLE_VERIFIED",
                  image_basename="llama-server.exe", creation_filetime=999999)
    sample = dict(event="ORIGINAL_SAMPLE_RETURN", status="NATIVE_LIST_OBSERVED", owned_pid=777777,
                  active_before=1, active_after=1, observed_active=1, listed_pids=[777777],
                  listed_after=[777777], list_stable=True, members=[member])
    close = dict(event="ORIGINAL_CLOSE_ENTRY", status="NATIVE_LIST_OBSERVED", active_before=0,
                 active_after=0, listed_pids=[], listed_after=[], list_stable=True, members=[])
    observed = dict(event="OS_JOB_SAMPLE_RETURN", **COUNTERS)
    gate = dict(event="ORIGINAL_REMAINING_FIT_ENTRY", **diagnostic.job_predicates(COUNTERS, CAP))
    return SimpleNamespace(rows=[observed, gate, observed.copy()], sample_count=2,
                           membership=[sample, sample.copy(), close], dropped=0, errors=0, omitted=0)


class Direct(unittest.TestCase):
    def test_exact_bindings(self):
        rh.verify_sources()
        original = pilot.SuspendedProcess
        run = probe.matched_run(rh)
        engine = run.__globals__["_engine"]
        for fn, base, allowed in ((run, pilot.run_pilot, "_engine"), (engine, pilot._engine, "SuspendedProcess")):
            self.assertIs(fn.__code__, base.__code__)
            self.assertIs(fn.__kwdefaults__, base.__kwdefaults__)
            self.assertEqual(fn.__globals__.keys(), base.__globals__.keys())
            self.assertEqual({k for k in fn.__globals__ if fn.__globals__[k] is not base.__globals__[k]}, {allowed})
        self.assertIs(pilot.SuspendedProcess, original)
        self.assertIs(pilot.run_pilot.__globals__["_engine"], pilot._engine)
        before = inspect.getsource(original.__init__)
        after = inspect.getsource(engine.__globals__["SuspendedProcess"].__init__)
        self.assertTrue(launch.only_flag_changed(before, after))
        self.assertFalse(launch.only_flag_changed(before, after.replace("0x4|", "0x0|")))

    def test_four_original_rejections(self):
        for field, value, flag in zip(diagnostic.FIELDS, (2, CAP-1, 0, CAP+1), probe.PREDICATES, strict=True):
            with self.subTest(field=field):
                observer = diagnostic.Observer(pilot)
                data = dict(COUNTERS, **{field:value})
                with self.assertRaisesRegex(ValueError, "HOLD_LIVE_JOB_ACCOUNTING"):
                    probe.profiled(observer, pilot.remaining_fit, HOST, data, CAP)
                row, = observer.rows
                self.assertEqual(row["event"], "ORIGINAL_REMAINING_FIT_ENTRY")
                self.assertEqual({k:row[k] for k in diagnostic.FIELDS}, data)
                self.assertEqual([k for k in probe.PREDICATES if not row[k]], [flag])
                self.assertIsNone(sys.getprofile())

    def test_original_headroom_still_required(self):
        with self.assertRaisesRegex(ValueError, "HOLD_LIVE_JOB_HEADROOM"):
            probe.profiled(diagnostic.Observer(pilot), pilot.remaining_fit, dict(HOST, commit=0), COUNTERS, CAP)
        self.assertIsNone(sys.getprofile())

    def test_existing_profiler_blocks_call(self):
        run = Mock()
        observer = diagnostic.Observer(pilot)
        try:
            sys.setprofile(observer)
            with self.assertRaisesRegex(ValueError, "HOLD_EXISTING_PROFILER"):
                probe.profiled(observer, run)
            self.assertIs(sys.getprofile(), observer)
            run.assert_not_called()
        finally:
            sys.setprofile(None)

    def test_original_precondition_prevents_launch_or_post(self):
        with patch.object(pilot, "cancellable_post") as post, patch.object(pilot.real, "WinJob") as job:
            result = probe.matched_run(rh)(None, None, None, authorize=False)
            self.assertEqual(result["real_dispatches"], 0)
            self.assertTrue(result["status"].startswith("HOLD"))
            job.assert_not_called()
            post.assert_not_called()

    def test_bounded_summary(self):
        row = probe.job_witness(fixture(), launch, CAP)
        self.assertTrue(row["complete"])
        self.assertTrue(row["empty_at_close"])
        self.assertNotRegex(json.dumps(row), "777777|999999|filetime|pid")

    def test_classification_and_missing_reader(self):
        for name, category in (("ConHost.exe","conhost.exe"), ("private.exe","OTHER")):
            obs = fixture()
            obs.membership[0]["members"][0]["image_basename"] = name
            obs.membership[1].update(status="HOLD_MEMBERSHIP_UNVERIFIED", reason="secret")
            row = probe.job_witness(obs, launch, CAP)
            self.assertFalse(row["complete"])
            self.assertEqual(row["membership"][0]["names"], [category])
            self.assertIsNone(row["membership"][1]["live_count"])
            self.assertNotRegex(json.dumps(row), "private.exe|secret|777777")

    def test_missing_ambiguous_or_dropped(self):
        for change in (lambda o:o.rows.pop(1), lambda o:o.membership.pop(),
                       lambda o:o.membership[0].update(list_stable=False),
                       lambda o:o.membership[0].update(owned_pid=123),
                       lambda o:o.membership[-1].update(active_after=1),
                       lambda o:o.rows[0].update(private_bytes=43),
                       lambda o:o.rows[1].update(active_one=False),
                       lambda o:setattr(o,"omitted",1), lambda o:setattr(o,"errors",1),
                       lambda o:setattr(o,"dropped",1)):
            obs = fixture()
            change(obs)
            self.assertFalse(probe.job_witness(obs, launch, CAP)["complete"])

    def test_failed_gate_retained_without_completion(self):
        obs = fixture()
        obs.rows.pop()
        obs.membership.pop(1)
        obs.sample_count = 1
        obs.rows[1].update(active_processes=2, active_one=False)
        row = probe.job_witness(obs, launch, CAP)
        self.assertFalse(row["complete"])
        self.assertFalse(row["remaining_fit"]["active_one"])
        self.assertEqual(row["remaining_fit"]["active_processes"], 2)


if __name__ == "__main__":
    unittest.main()
