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


class FixtureACL(ps.WindowsACL):
    def __init__(self):
        pass

    def verify(self, path, directory):
        ps.safe_chain(path)
        ps.need(path.is_dir() if directory else path.is_file(), "fixture type")

    def create_private(self, path):
        path.mkdir()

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
