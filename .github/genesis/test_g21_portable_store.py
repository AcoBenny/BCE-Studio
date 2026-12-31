"""Filesystem fixtures only. DPAPI, Windows sharing and descriptors remain unqualified."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_g21_policy_store import FixtureACL, ps
import g21_portable_scope as scope
import g21_portable_store as storage

VOL = "c"*64
CPU = "a"*64


class ACL(FixtureACL):
    sid = "fixture"

    def create_private(self, path):
        path.mkdir()

    def pin_dir(self, folder, stack):
        self.verify(folder, True)
        return str(folder.stat().st_ino)

    def read_fd(self, path, *, exclusive=False):
        self.verify(path, False)
        return os.open(path, os.O_RDONLY)


class PortableBase(unittest.TestCase):
    def setUp(self):
        self.parent = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.package = self.parent/"distribution"
        self.package.mkdir()
        self.model = self.parent/"fixture.gguf"
        self.model.touch()
        self.host = dict(storage=dict(medium="SSD"), volume_sha256=VOL, cpu_hardware_sha256=CPU)
        self.enterContext(patch.object(scope, "known_folder", return_value=self.parent))
        self.enterContext(patch.object(scope, "Native", ACL))
        self.enterContext(patch.object(scope, "dpapi", lambda raw, **kw:raw))
        self.enterContext(patch.object(ps.product.hd, "discover", return_value=self.host))
        self.enterContext(patch.object(ps.product.hd, "windows_volume", return_value=VOL))
        pilot = storage.pilot
        self.enterContext(patch.object(pilot.pm,"binding",return_value=(None,None,"1"*64)))
        self.enterContext(patch.object(pilot.pm.PolicyMemory,"_current_scope",return_value=None))
        self.enterContext(patch.object(pilot.pm.PolicyMemory,"_budget",return_value=1024))
        # Emulate only the Windows first-byte step on Linux, inside original lock acquisition.
        locked = pilot.pm.PolicyMemory._locked
        def enter(memory):
            path = memory.lock_path
            if not path.stat().st_size:
                path.write_bytes(b"0")
            return locked(memory)
        self.enterContext(patch.object(pilot.pm.PolicyMemory, "_locked", enter))

    def open(self):
        self.s = scope.Scope().open(self.package, self.model)
        self.addCleanup(self.s.close)
        self.store = storage.Store(self.s)
        self.addCleanup(self.store.close)
        self.lock = self.s.policy/ps.LOCK

    def lookup(self):
        self.store.begin()
        return self.store.lookup(self.row(None), self.store.path, CPU, VOL, dict, cpu_only=True)

    def row(self, policy):
        return dict(policy=policy, volume_sha256=VOL, hardware_sha256=CPU, model_sha256="b"*64,
                    runtime_sha256=storage.pilot.real.SERVER_SHA, strategy_sha256="1"*64,
                    map_sha256="2"*64, role="Rapid", load_ms=1, wall_us=123, memory={},
                    resource_scope="fixture", release="OWNED_JOB_EXIT",
                    completion=dict(tokens_predicted=2,tokens_evaluated=3))

    def complete(self):
        row = self.row(self.lookup())
        self.store.observe(ps.product.Controller._observe, {"policy":self.s.policy}, row)
        self.store.finish(True)
        self.store.close()


class Persistence(PortableBase):
    def test_two_reports_restart_cancel(self):
        self.open()
        first = self.lock.stat().st_ino
        self.assertEqual(self.lock.read_bytes(), b"")
        self.complete()
        self.complete()
        expected = self.s.expected
        self.assertEqual(len(expected["reports"]), 2)
        self.s.close()
        self.open()
        self.assertEqual(self.lookup()["status"], "MISS")
        self.store.finish(False)
        self.assertEqual(self.s.expected, expected)
        self.assertEqual((self.lock.stat().st_ino, self.lock.read_bytes()), (first, b"0"))

    def test_unregistered_existing(self):
        p = self.parent/"BCE-Genesis-PortableCPU"
        p.mkdir()
        with self.assertRaises((ValueError, FileNotFoundError)):
            self.open()
        self.assertFalse(list(p.iterdir()))

    def test_abandoned_session(self):
        self.open()
        self.s.close()
        path = self.s.sessions/"old"
        path.mkdir()
        (path/"owner.json").touch()
        with self.assertRaises(ValueError):
            self.open()
        self.assertTrue((path/"owner.json").exists())

    def test_replaced_registration(self):
        self.open()
        self.s.close()
        p = self.s.meta/"r00.dpapi"
        saved = self.parent/"old"
        p.rename(saved)
        p.write_bytes(saved.read_bytes())
        with self.assertRaises(ValueError):
            self.open()

    def test_missing_last_record(self):
        self.open()
        self.complete()
        self.s.close()
        (self.s.meta/"r02.dpapi").rename(self.parent/"old")
        with self.assertRaises(ValueError):
            self.open()

    def test_reject_acl_failure(self):
        self.open()
        with patch.object(self.s.acl, "verify", side_effect=ValueError), self.assertRaises(ValueError):
            self.store.begin()

    def test_wrong_volume(self):
        with patch.object(ps.product.hd, "windows_volume", return_value="b"*64), self.assertRaises(ValueError):
            self.open()

    def test_non_ssd(self):
        for medium in ("HDD","UNKNOWN"):
            self.host["storage"]["medium"] = medium
            with self.assertRaises(ValueError):
                self.open()
        self.assertFalse((self.parent/"BCE-Genesis-PortableCPU").exists())

    def test_swap_lock(self):
        self.open()
        self.complete()
        self.lock.rename(self.parent/"old")
        self.lock.write_bytes(b"0")
        with self.assertRaises(ValueError):
            self.store.begin()

    def test_lock_byte(self):
        self.open()
        self.lock.write_bytes(b"1")
        with self.assertRaises(ValueError):
            self.store.begin()

    def test_hardlink(self):
        self.open()
        os.link(self.lock, self.parent/"other")
        with self.assertRaises(ValueError):
            self.store.begin()

    def test_foreign_stage_and_link(self):
        self.open()
        for name in ("ann-policy.stage", "foreign", "ann-policy.json", "interrupted.part", "link"):
            p = self.store.path/name
            if name == "link":
                p.symlink_to(self.model)
            else:
                p.touch()
            with self.assertRaises(ValueError):
                self.store.begin()
            p.rename(self.parent/name)

    def test_between_check_and_lookup(self):
        self.open()
        self.store.begin()
        p = self.store.path/"ann-policy.stage"
        def race(*args):
            p.write_bytes(b"foreign")
            return 1024
        with patch.object(storage.pilot.pm.PolicyMemory, "_budget", side_effect=race), self.assertRaises(ValueError):
            self.store.lookup(self.row(None), self.store.path, CPU, VOL, dict, cpu_only=True)
        self.assertEqual(p.read_bytes(), b"foreign")

    def test_stage_inside_lock(self):
        self.open()
        p = self.store.path/"ann-policy.stage"
        def race(*args):
            p.touch()
            return None
        with patch.object(storage.pilot.pm.PolicyMemory,"_locked",
                          lambda obj: (race(), obj.stage.lstat())[1]), self.assertRaises(ValueError):
            self.lookup()
        self.assertTrue(p.exists())

    def test_missing_report(self):
        self.open()
        self.lookup()
        with self.assertRaises(ValueError):
            self.store.finish(True)

    def test_extra_report(self):
        self.open()
        self.complete()
        self.lookup()
        p = next(self.s.policy.glob("*.json"))
        q = self.s.policy/("bce-ann-preflight-"+"0"*32+".json")
        q.write_bytes(p.read_bytes())
        with self.assertRaises(ValueError):
            self.store.finish(False)
        self.assertTrue(q.exists())

    def test_full_quota(self):
        self.open()
        for _ in range(32):
            self.complete()
        self.assertEqual(len(self.s.expected["reports"]), 32)
        with self.assertRaisesRegex(ValueError, "QUOTA"):
            self.store.begin()
        self.assertIsNone(self.store.fd)

    def test_owner_busy(self):
        self.open()
        with patch.object(ACL, "read_fd", side_effect=PermissionError), self.assertRaises(PermissionError):
            scope.Scope().open(self.package, self.model)
        self.store.unchanged()

    def test_corrupt_or_revoked_registration(self):
        self.open()
        self.s.close()
        with patch.object(scope, "dpapi", side_effect=ValueError("revoked")), self.assertRaises(ValueError):
            self.open()
        (self.s.meta/"r00.dpapi").write_bytes(b"bad")
        with self.assertRaises(ValueError):
            self.open()

    def test_interrupted_publication(self):
        self.open()
        self.lookup()
        with patch.object(self.s.acl, "publish_report", side_effect=OSError), self.assertRaisesRegex(ValueError, "HOLD_PUBLICATION"):
            self.store.observe(ps.product.Controller._observe, {"policy":self.s.policy},
                               self.row(self.store.lookup_result))
        self.store.close()
        self.s.close()
        with self.assertRaises(ValueError):
            self.open()
        self.assertEqual(len(list(self.s.policy.glob("*.part"))), 1)
