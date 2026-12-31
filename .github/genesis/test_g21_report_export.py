"""Focused Cloud fixtures for publication guards. No Windows ACL qualification."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import g21_report_qualification as q
from g21_report_qualification import ps
from test_g21_policy_store import FixtureACL


class TestReport(unittest.TestCase):
    def setUp(self):
        self.parent = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.folder = self.parent/"private"
        self.folder.mkdir()
        self.store = object.__new__(ps.Store)
        self.store.creator = True
        self.store.path = self.folder
        self.store.root = self.parent
        self.store.acl = FixtureACL()
        self.store.lock_fd = None
        self.store.directory = self.store.acl.identity(self.folder)[:2]
        self.env = q.fixture()
        self.pub = ps.ReportPublisher(self.store)
        self.original = ps.product.export.export_report

    def tearDown(self):
        self.assertIsNone(self.pub.fd)
        self.assertIs(ps.product.export.export_report,self.original)
        self.assertIs(self.original.__globals__["os"],os)
        self.assertIs(ps.product.Controller._observe.__globals__["export"],ps.product.export)

    def publish(self):
        return self.pub.export_report(self.env,self.folder)

    def test_original_and_candidate(self):
        control = self.parent/"original"
        control.mkdir()
        baseline = q.Visibility()
        original = baseline.write(self.original,self.env,control)
        obs = q.Visibility()
        final = obs.write(self.pub.export_report,self.env,self.folder)
        self.assertEqual(baseline.visible,dict(empty=True,writer_return=True))
        self.assertEqual(obs.visible,dict(empty=False,writer_return=False))
        self.assertEqual(final.read_bytes(),original.read_bytes())
        self.assertEqual(q.inspect_fixture(self.store.acl,final,self.env,obs.open_id)[1],original.read_bytes())
        self.assertEqual(list(self.folder.iterdir()),[final])
        self.assertTrue(self.pub.synced and self.pub.published)
        self.assertEqual(json.loads(final.read_bytes())["report"]["origin"],"TEST_FIXTURE_NO_INFERENCE")
        with self.assertRaises(ValueError):
            self.publish()

    def test_setup_classification_is_single_pass_and_redacted(self):
        for medium,cpu,volume,label in (
            ("UNKNOWN","x","y","ssd_medium_unconfirmed"),
            ("SSD","x","y","cpu_identity_unconfirmed"),
            ("SSD","a"*64,"y","volume_identity_unconfirmed"),
            ("SSD","a"*64,"b"*64,"volume_match_unconfirmed")):
            host=dict(storage=dict(medium=medium),cpu_hardware_sha256=cpu,volume_sha256=volume)
            obj=q.Qualification()
            with self.subTest(label=label), patch.object(ps.product.hd,"discover",return_value=host) as detect, \
                    patch.object(ps.product.hd,"windows_volume",return_value=None), \
                    patch.object(q.owner,"private_scope",side_effect=lambda: ps.require_ssd(self.folder,self.parent)):
                with self.assertRaises(ValueError):
                    obj.execute()
                detect.assert_called_once()
                self.assertEqual(obj.receipt()["first_failure"],label)
                self.assertNotIn(str(self.parent),json.dumps(obj.receipt()))
                self.assertNotIn("a"*64,json.dumps(obj.receipt()))

    def test_control_directory_failure(self):
        obj=q.Qualification()
        with patch.object(q.owner,"private_scope",return_value=(self.store,"unused")), \
                patch.object(sys,"addaudithook"), \
                patch.object(self.store.acl,"create_private",side_effect=PermissionError("private")):
            with self.assertRaises(PermissionError):
                obj.execute()
            self.assertEqual(obj.receipt()["first_failure"],"control_directory")
            self.assertEqual(obj.checks,["private_scope_ssd","mutation_guard"])
            self.assertEqual(obj.receipt()["decision"],"HOLD")

    def test_bad_digest(self):
        self.env["sha256"]="f"*64
        with self.assertRaises(ValueError):
            self.publish()
        self.assertEqual(list(self.folder.iterdir()),[])

    def test_bound(self):
        self.env["report"]["oversize"]="x"*ps.product.export.MAX_REPORT
        self.env["sha256"]=ps.product.h.identity(self.env["report"])
        with self.assertRaises(ValueError):
            self.publish()
        self.assertFalse(self.pub.published)

    def test_foreign(self):
        unknown=self.folder/"foreign"
        unknown.write_bytes(b"untouched")
        with self.assertRaises(ValueError):
            self.publish()
        self.assertEqual(unknown.read_bytes(),b"untouched")
        self.assertIsNone(self.pub.stage)

    def test_foreign_scope(self):
        with self.assertRaises(ValueError):
            self.pub.export_report(self.env,self.parent)
        self.store.creator=False
        with self.assertRaises(ValueError):
            ps.ReportPublisher(self.store)

    def test_sync_failure(self):
        with patch.object(os,"fsync",side_effect=OSError), self.assertRaises(OSError):
            self.publish()
        self.assertTrue(self.pub.stage.exists())
        self.assertFalse(self.pub.target.exists())

    def test_ownership_or_access_failure(self):
        for key in self.store.acl.report_security(None):
            checks=self.store.acl.report_security(None)
            checks[key]=False
            with self.subTest(key=key), patch.object(self.store.acl,"report_security",return_value=checks):
                self.pub=ps.ReportPublisher(self.store)
                with self.assertRaisesRegex(ValueError,"HOLD_REPORT_ACL"):
                    self.publish()
                self.assertFalse(self.pub.target.exists())
                self.assertIsNone(self.pub.fd)
                self.pub.stage.rename(self.parent/key)

    def test_substitute_before_publication(self):
        def replace(fd):
            self.pub.stage.rename(self.parent/"held")
            self.pub.stage.write_bytes(b"foreign")
            return FixtureACL.report_security(self.store.acl,fd)
        with patch.object(self.store.acl,"report_security",side_effect=replace), self.assertRaises(ValueError):
            self.publish()
        self.assertFalse(self.pub.target.exists())
        self.assertEqual(self.pub.stage.read_bytes(),b"foreign")

    def test_bad_staged_data(self):
        def corrupt(fd):
            os.lseek(fd,0,os.SEEK_SET)
            os.write(fd,b"!")
            return FixtureACL.report_security(self.store.acl,fd)
        with patch.object(self.store.acl,"report_security",side_effect=corrupt), self.assertRaises(ValueError):
            self.publish()
        self.assertFalse(self.pub.target.exists())

    def test_racing_destination(self):
        previous=self.store.acl.publish_report
        def race(fd,target):
            target.write_bytes(b"other")
            previous(fd,target)
        with patch.object(self.store.acl,"publish_report",side_effect=race), self.assertRaises(FileExistsError):
            self.publish()
        self.assertEqual(self.pub.target.read_bytes(),b"other")
        self.assertTrue(self.pub.stage.exists())

    def test_reject_duplicate_and_unbound_content(self):
        for raw in (b'{"report":1,"report":2}', b'{"report":{},"sha256":"bogus"}'):
            with self.assertRaises(ValueError):
                ps.validate_envelope(raw,self.env)
        altered=dict(self.env["report"],test_only=False)
        valid=dict(report=altered,sha256=ps.product.h.identity(altered))
        with self.assertRaises(ValueError):
            ps.validate_envelope(json.dumps(valid).encode(),self.env)

    def test_post_publish_change(self):
        previous=self.store.acl.publish_report
        def alter(fd,target):
            previous(fd,target)
            target.write_bytes(b"changed")
        with patch.object(self.store.acl,"publish_report",side_effect=alter), self.assertRaises(ValueError):
            self.publish()
        self.assertEqual(self.pub.target.read_bytes(),b"changed")


if __name__=="__main__":
    unittest.main()
