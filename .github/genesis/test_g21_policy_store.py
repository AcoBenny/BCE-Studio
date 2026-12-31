"""Cloud filesystem fixtures. No Windows ACL, model or inference qualification here."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

repo = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(repo/"docs/nexus-x10/genesis"), str(Path(__file__).resolve().parent)]
import portable_service as service
import g21_policy_store as ps
import g21_1r_cleanup as run
import g21_owned_lock as owner
from test_g21_lock_diagnostic import DescriptorFixture


class FixtureACL(ps.WindowsACL):
    def __init__(self):
        pass

    def verify(self, path, directory):
        ps.safe_chain(path)
        ps.need(path.is_dir() if directory else path.is_file(), "fixture type")

    def create_private(self, path):
        path.mkdir()

    def create_empty_lock(self, folder):
        return os.open(folder/ps.LOCK, os.O_CREAT | os.O_EXCL | os.O_RDONLY, 0o600)

    def create_report(self, stage):
        self.stage = stage
        return os.open(stage, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)

    def report_security(self, fd):
        # Linux fixture for the descriptor boundary only.
        return dict.fromkeys(("owner_sid","dacl_present","protected","single_ace","allow",
                              "explicit","size","full_access","trustee"), True)

    def publish_report(self, fd, target):
        # Fixture no-replace semantics only. Windows uses a handle rename.
        ps.need(ps.signature(os.fstat(fd)) == ps.signature(self.stage.lstat()), "fixture identity")
        os.link(self.stage, target)
        self.stage.unlink()

    def verify_data(self, path):
        self.verify(path, False)


class Lifecycle(unittest.TestCase):
    def setUp(self):
        parent = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, GITHUB_RUN_ID="123", RUNNER_TEMP=str(parent),
                          GITHUB_REF="refs/heads/the-impossible-dreams-about-me",
                          GITHUB_REPOSITORY="AcoBenny/BCE-Studio", GITHUB_RUN_ATTEMPT="1"))
        self.root = parent/"G211R-policy-123"
        self.ws = self.workspace("a")
        self.body = {"models":{"Rapid":str(self.root/ps.MODEL)}}
        (self.root/ps.MODEL).touch()
        self.enterContext(patch.object(ps, "PolicyACL", FixtureACL))
        self.enterContext(patch.object(ps.product.runtime, "verify_archive", return_value=self.root/"base.zip"))
        self.host = dict(storage=dict(medium="SSD"), volume_sha256="c"*64, cpu_hardware_sha256="a"*64)
        self.enterContext(patch.object(ps.product.hd, "discover", return_value=self.host))
        self.enterContext(patch.object(ps.product.hd, "windows_volume", return_value="c"*64))
        self.c = ps.scoped_controller(service.e.Controller)(workspace=self.ws)

    def workspace(self, sid):
        ws = self.root/"state"/("BCE-Genesis-Harness-"+sid*32)/"workspace"
        ws.mkdir(parents=True)
        return ws

    def configure(self):
        self.c.configure(self.body, persist=False)
        return self.c.store

    def observation(self):
        store = self.configure()
        store.prepare_lock()
        self.addCleanup(store.close_lock)
        (store.path/ps.LOCK).write_bytes(b"0")
        self.row = dict(policy=dict(storage_verified=True,status="MISS"),volume_sha256="c"*64,
                        hardware_sha256="a"*64, model_sha256=ps.MODEL_SHA,
                        runtime_sha256=ps.product.pilot.real.SERVER_SHA,strategy_sha256="1"*64,
                        map_sha256="2"*64,role="Rapid",load_ms=1,wall_us=123,memory={},
                        resource_scope="fixture",release="OWNED_JOB_EXIT",
                        completion=dict(tokens_predicted=2,tokens_evaluated=3))
        self.assertEqual(self.c._observe(self.c.config, self.row), "OBSERVATION_SAVED_NOT_PROMOTED",
                         self.c.evidence)
        return store

    def cleanup(self):
        session = self.ws.parent
        acl = FixtureACL()
        created = {}
        for name in ("api.json", "owner.json"):
            (session/name).touch()
            created[name] = acl.identity(session/name)
        result = service.cleanup(acl,session,created,self.ws)
        for name in created:
            self.assertFalse((session/name).exists())
        return result

    def prepared(self):
        store = self.configure()
        store.prepare_lock()
        self.addCleanup(store.close_lock)
        return store, store.path/ps.LOCK

    def test_empty_to_one_byte(self):
        store, path = self.prepared()
        first = store.check_lock(0)
        owner.refuse_existing(store)
        self.assertEqual(path.read_bytes(), b"")
        self.assertEqual(store.check_lock(0), first)
        path.write_bytes(b"0")
        self.assertEqual(store.completed_lock()[0][:2], first[:2])
        store.close_lock()
        self.assertIsNone(store.lock_fd)
        with self.assertRaises(ValueError):
            store.prepare_lock()

    def test_no_attachment_by_reader(self):
        self.configure()
        reader = ps.Store(self.ws)
        with self.assertRaisesRegex(ValueError,"LOCK_SCOPE"):
            reader.prepare_lock()
        self.assertEqual(reader.inventory(0), [])

    def test_preexisting_lock(self):
        store = self.configure()
        path = store.path/ps.LOCK
        path.write_bytes(b"untouched")
        before = store.acl.identity(path)
        with self.assertRaises(ValueError):
            store.prepare_lock()
        self.assertEqual(store.acl.identity(path),before)
        self.assertEqual(path.read_bytes(),b"untouched")

    def test_unknown_before_create(self):
        store = self.configure()
        foreign = store.path/"foreign"
        foreign.touch()
        with self.assertRaises(ValueError):
            store.prepare_lock()
        self.assertTrue(foreign.exists())
        self.assertFalse((store.path/ps.LOCK).exists())

    def test_reject_replacement_between_phases(self):
        store, path = self.prepared()
        # The Linux fixture allows replacement while open, unlike the Windows guard.
        path.rename(self.root/"original")
        path.write_bytes(b"0")
        with self.assertRaises(ValueError):
            store.completed_lock()
        self.assertEqual((self.root/"original").read_bytes(),b"")

    def test_wrong_byte(self):
        store, path = self.prepared()
        with self.assertRaises(ValueError):
            store.completed_lock()
        path.write_bytes(b"1")
        with self.assertRaisesRegex(ValueError,"HOLD_POLICY_LOCK$"):
            store.completed_lock()
        path.write_bytes(b"00")
        with self.assertRaisesRegex(ValueError,"LOCK_OBJECT"):
            store.completed_lock()

    def test_failure_closes_creation_handle(self):
        store = self.configure()
        with patch.object(store.acl,"verify_data",side_effect=PermissionError), self.assertRaises(PermissionError):
            store.prepare_lock()
        self.assertIsNone(store.lock_fd)
        self.assertEqual((store.path/ps.LOCK).read_bytes(),b"")

    def test_recheck_protected_file_after_write(self):
        store, path = self.prepared()
        path.write_bytes(b"0")
        verify = store.acl.verify
        def deny_file(p, directory):
            if not directory:
                raise PermissionError
            verify(p,directory)
        with patch.object(store.acl,"verify",side_effect=deny_file), self.assertRaises(PermissionError):
            store.completed_lock()

    def test_controller_rejects_foreign_before_dispatch(self):
        store = self.configure()
        (store.path/ps.LOCK).touch()
        with patch.object(service.e.Controller,"generate") as dispatch:
            with self.assertRaises(ValueError):
                self.c.generate({"role":"Rapid"})
            dispatch.assert_not_called()
        self.assertIsNone(store.lock_fd)

    def test_controller_prepares_before_dispatch_and_closes(self):
        store = self.configure()
        def boundary(body):
            self.assertEqual(store.check_lock(0)[2],0)
            raise RuntimeError("fixture boundary")
        with patch.object(service.e.Controller,"generate",side_effect=boundary), self.assertRaises(RuntimeError):
            self.c.generate({"role":"Rapid"})
        self.assertIsNone(store.lock_fd)

    def test_observer_contract(self):
        store, path = self.prepared()
        path.write_bytes(b"0")
        obj = owner.Qualification()
        with patch.object(store, "acl", DescriptorFixture()):
            owner.diagnostic.observe(store, obj.observer)
        owner.require_trace(obj.observer)
        obj.observer.passed.pop()
        with self.assertRaises(ValueError):
            owner.require_trace(obj.observer)
        self.assertEqual(obj.receipt(True)["decision"], "HOLD")

    def test_retention_and_original_cleanup(self):
        store = self.observation()
        self.assertFalse(store.path.is_relative_to(self.root))
        self.assertEqual(self.c.config["policy"],store.path)
        self.assertEqual(self.c.config["work"],self.ws/"work")
        before = store.snapshot(self.row)
        self.assertTrue(self.cleanup())
        self.assertFalse(self.ws.parent.exists())
        self.assertEqual(store.snapshot(),before)

    def test_preexisting_store_and_concurrent_session(self):
        first = self.observation()
        before = first.snapshot()
        second = ps.Store(self.workspace("b"),create=True)
        self.assertNotEqual(first.path, second.path)
        self.assertEqual(second.inventory(0), [])
        with self.assertRaises(FileExistsError):
            ps.Store(self.ws,create=True)
        with self.assertRaises(ValueError):
            ps.Store(self.ws)
        self.assertEqual(first.snapshot(),before)

    def test_forbid_redirect_and_persistence(self):
        with self.assertRaises(ValueError):
            self.c.configure(dict(self.body,policy_dir=str(self.root)),persist=False)
        with self.assertRaises(ValueError):
            self.c.configure(self.body)
        with self.assertRaises(ValueError):
            ps.locations(self.root/"foreign"/self.ws.parent.name/"workspace")
        with patch.dict(os.environ,GITHUB_RUN_ATTEMPT="2"), self.assertRaises(ValueError):
            ps.locations(self.ws)

    def test_wrong_volume_and_unconfirmed_ssd(self):
        with patch.object(ps.product.hd,"windows_volume",return_value="d"*64), self.assertRaises(ValueError):
            ps.require_ssd(self.ws,self.root)
        self.host["storage"]["medium"] = "UNKNOWN"
        with self.assertRaises(ValueError):
            self.configure()

    def test_store_replaced(self):
        store = self.configure()
        store.path.rename(self.root.parent/"old")
        store.path.mkdir()
        with self.assertRaisesRegex(ValueError,"DIRECTORY_CHANGED"):
            store.inventory(0)

    def test_turn_limit(self):
        self.configure()
        self.c.used = True
        with self.assertRaises(ValueError):
            self.c.generate(dict(role="Rapid"))

    def test_forbid_extra_entries(self):
        store = self.observation()
        for name in ("other", "bce-ann-preflight-"+"a"*32+".json"):
            path = store.path/name
            path.write_bytes(b"foreign")
            with self.assertRaises(ValueError):
                store.snapshot()
            self.assertEqual(path.read_bytes(),b"foreign")
            path.rename(self.root/name)

    def test_report_digest_and_binding(self):
        store = self.observation()
        with self.assertRaisesRegex(ValueError,"REPORT_BINDING"):
            store.snapshot(dict(self.row,wall_us=124))
        report = next(store.path.glob("*.json"))
        envelope = json.loads(report.read_bytes())
        envelope["report"]["wall_us"] = 124
        report.write_text(json.dumps(envelope))
        with self.assertRaisesRegex(ValueError,"REPORT"):
            store.snapshot()

    def test_replaced_same_bytes(self):
        store = self.observation()
        before = store.snapshot()
        lock = store.path/ps.LOCK
        lock.rename(self.root/"old")
        lock.write_bytes(b"0")
        self.assertNotEqual(before,store.snapshot())
        self.assertEqual(self.c.seal,store.seal(before))
        self.assertNotEqual(self.c.seal,store.seal(store.snapshot()))

    def test_acl_denial_links_and_lock_content(self):
        store = self.observation()
        lock = store.path/ps.LOCK
        with patch.object(store.acl,"verify_data",side_effect=PermissionError), self.assertRaises(PermissionError):
            store.snapshot()
        lock.write_bytes(b"1")
        with self.assertRaisesRegex(ValueError,"POLICY_LOCK"):
            store.snapshot()
        lock.write_bytes(b"0")
        (self.root/"extra").hardlink_to(lock)
        with self.assertRaisesRegex(ValueError,"POLICY_ENTRY"):
            store.snapshot()
        lock.rename(self.root/"moved")
        lock.symlink_to(self.root/"extra")
        with self.assertRaises(ValueError):
            store.snapshot()

    def test_original_refusal(self):
        store = self.observation()
        before = store.snapshot()
        foreign = self.ws/"policy"/"unknown"
        foreign.write_bytes(b"foreign")
        self.assertFalse(self.cleanup())
        self.assertEqual(foreign.read_bytes(),b"foreign")
        self.assertEqual(store.snapshot(),before)

    def test_dispose_preflight(self):
        store = self.observation()
        before = store.snapshot()
        self.assertTrue(self.cleanup())
        (self.root/"bundle").mkdir()
        for name in ("bundle/manifest.json","candidate-evidence.json","base.zip"):
            (self.root/name).touch()
        manifest = {"files":{}}
        owned = run.temporary_inventory(self.root,manifest)
        foreign = self.root/"state"/"unknown"
        foreign.touch()
        with self.assertRaises(ValueError):
            run.dispose(self.root,manifest,owned)
        self.assertTrue(foreign.exists())
        foreign.rename(self.root.parent/"foreign")
        model = self.root/ps.MODEL
        model.rename(self.root.parent/"original")
        model.touch()
        with self.assertRaises(ValueError):
            run.dispose(self.root,manifest,owned)
        self.assertTrue(model.exists())
        model.rename(self.root.parent/"replacement")
        (self.root.parent/"original").rename(model)
        run.dispose(self.root,manifest,owned)
        self.assertFalse(self.root.exists())
        self.assertEqual(before,store.snapshot())


if __name__ == "__main__":
    unittest.main()
