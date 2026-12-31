"""Cloud-only tests for the owner witness. No Windows or inference claims."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import g21_real_observer as real
import test_g21_policy_store as fixtures

ps = fixtures.ps


class Evidence(unittest.TestCase):
    def setUp(self):
        self.case = fixtures.Lifecycle()
        self.addCleanup(self.case.doCleanups)
        self.case.setUp()

    def test_owner_and_worker(self):
        with fixtures.run.observer.watch(fixtures.service, fixtures.repo, self.case.root/"state"):
            tracer = sys.gettrace()
            with real.observe(ps) as data, ThreadPoolExecutor(max_workers=1) as pool:
                pool.submit(self.case.observation).result()
            self.assertIs(sys.gettrace(), tracer)
        self.assertIsNone(sys.getprofile())
        self.assertIsNone(threading.getprofile())
        self.assertTrue(real.bounded(data)[1], data)
        self.assertNotIn(str(self.case.root), json.dumps(data))
        self.assertNotIn("c"*64, json.dumps(data))
        for extra in (dict(path="foreign"), dict(first_failure="private"),
                      dict(checks=["ssd","publication"]), dict(native_match=1)):
            with self.assertRaises(ValueError):
                real.bounded(dict(data, **extra))
        for extra in (dict(checks=data["checks"][:-1]), dict(medium="UNKNOWN"),
                      dict(native_match=False), dict(first_failure="observer")):
            self.assertFalse(real.bounded(dict(data, **extra))[1])

    def test_original_ssd_refusal(self):
        for medium in ("HDD","UNKNOWN"):
            self.case.host["storage"]["medium"] = medium
            with real.observe(ps) as data, self.assertRaises(ValueError):
                ps.require_ssd(self.case.root,self.case.root)
            self.assertEqual(data["first_failure"], "medium")
            self.assertEqual(data["medium"],medium)
            self.assertFalse(real.bounded(data)[1])

    def test_volume_refusal(self):
        with patch.object(ps.product.hd,"windows_volume",return_value="d"*64) as native:
            with real.observe(ps) as data, self.assertRaises(ValueError):
                ps.require_ssd(self.case.root,self.case.root)
            native.assert_called_once()
        self.assertEqual(data["first_failure"],"volume_match")
        self.assertFalse(real.bounded(data)[1])

    def test_publish_refusal_precedes_enclosing_failure(self):
        with patch.object(fixtures.FixtureACL, "publish_report", side_effect=OSError("private")):
            with real.observe(ps) as data, self.assertRaises(AssertionError):
                self.case.observation()
        self.assertEqual(data["first_failure"],"handle_rename")
        self.assertNotIn("private",json.dumps(data))
        self.assertFalse(real.bounded(data)[1])

    def test_conflicting_observer(self):
        with real.observe(ps), self.assertRaises(ValueError):
            with real.observe(ps):
                self.fail()


if __name__ == "__main__":
    unittest.main()
