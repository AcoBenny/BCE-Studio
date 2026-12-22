"""AR02c focused binding controls; synthetic PE never executed."""
import copy
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest

import assembly
import install_core as core
import native_admission as n

RECEIPT = Path(__file__).resolve().parents[3]/"docs/converter/mission/AR02B-TARGETED-RUNNER-RECEIPT.json"


class Admission(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.custody = self.root/"custody"
        self.custody.mkdir()
        self.actual = json.loads(RECEIPT.read_bytes())
        # Synthetic PE header: no executable code, not actual qualification.
        pe = bytearray(128)
        pe[:2] = b"MZ"
        struct.pack_into("<I", pe, 60, 64)
        pe[64:68] = b"PE\0\0"
        struct.pack_into("<H", pe, 68, 0x8664)
        struct.pack_into("<H", pe, 88, 0x20b)
        self.exe = bytes(pe)
        self.digest = core.digest(self.exe)
        (self.custody/"engine.exe").write_bytes(self.exe)
        self.q = copy.deepcopy(self.actual)
        for k in ("build", "stage"):
            self.q[k].update(sha256=self.digest, bytes=len(self.exe))
        self.q["paired"]["sha256"] = self.digest
        self.q["recovery"]["exe_sha256"] = self.digest
        self.notice = b"synthetic notices test only\n"
        self.write_fixture()

    def write_fixture(self, rights_change=None, custody_change=None):
        qualification = core.canonical(self.q)
        qsha = core.digest(qualification)
        rights = {"schema": "BCE-AR02C-RIGHTS-1", "scope": n.SCOPE,
                  "exe_sha256": self.digest, "qualification_sha256": qsha,
                  "notices_sha256": core.digest(self.notice), "internal_rights": "REVIEWED",
                  "third_party_notices": "REVIEWED", "windows_runtime_closure": "REVIEWED"}
        custody = {"schema": "BCE-AR02C-CUSTODY-1", "scope": n.SCOPE,
                   "exe_sha256": self.digest, "exe_bytes": len(self.exe),
                   "qualification_sha256": qsha, "readback": "REVIEWED"}
        rights.update(rights_change or {})
        custody.update(custody_change or {})
        data = {"qualification.json": qualification, "rights.json": core.canonical(rights),
                "custody.json": core.canonical(custody), "NOTICES.txt": self.notice}
        review = {"schema": n.SCHEMA, "scope": n.SCOPE, "source_commit": self.q["source"],
                  "exe_sha256": self.digest, "exe_bytes": len(self.exe),
                  "evidence": {k:core.digest(v) for k,v in data.items()}}
        data["admission.json"] = core.canonical(review)
        for name, raw in data.items():
            (self.custody/name).write_bytes(raw)
        self.review = core.digest(data["admission.json"])  # TEST fixture trust only.

    def test_existing_runner_receipt_without_claiming_custody(self):
        b = self.actual["build"]
        n.check_qualification(self.actual, self.actual["source"], b["sha256"], b["bytes"])
        self.assertIn("runner only", self.actual["custody"])

    def test_reviewed_binding_is_not_admission(self):
        plan = n.reviewed_entries(self.custody, self.review)
        self.assertEqual(plan["status"], "REVIEW_BINDINGS_PASS_NOT_ADMITTED")
        self.assertEqual({f["path"] for f in plan["files"]}, {n.PREFIX+k for k in n.ROLES})
        self.assertEqual(plan["entrypoint"], "app/native/engine.exe")
        self.assertEqual({f["component"] for f in plan["inventory_files"]}, {"rust-native"})
        # The public experimental namespace is now exact-name allowlisted;
        # an allowlisted filename is not a complete payload admission.
        self.assertEqual(str(assembly.allowed_file("app/native/engine.exe")).replace("\\", "/"), "app/native/engine.exe")
        for path in ("APP/Native/engine.exe", "app/native", "app/native/extra.exe"):
            with self.assertRaisesRegex(ValueError, "unexpected AR02"):
                assembly.allowed_file(path)
        payload = self.root/"payload"; native = payload/"app/native"
        native.mkdir(parents=True)
        (native/"engine.exe").write_bytes(self.exe)
        with self.assertRaises((ValueError, OSError)):
            assembly.check_native_payload(payload)
        self.assertEqual(str(assembly.allowed_file("app/launch.py")), "app/launch.py")

    def test_missing_and_wrong_independent_digest(self):
        for bad in (None, "0"*64):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                n.reviewed_entries(self.custody, bad)

    def test_changed_binary_and_missing_custody(self):
        path = self.custody/"engine.exe"
        path.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError,"executable identity"):
            n.reviewed_entries(self.custody,self.review)
        path.unlink()
        with self.assertRaisesRegex(ValueError,"custody inventory"):
            n.reviewed_entries(self.custody,self.review)

    def test_link_refused(self):
        os.link(self.custody/"engine.exe", self.root/"alias.exe")
        with self.assertRaises(ValueError):
            n.reviewed_entries(self.custody,self.review)

    def test_wrong_parity_even_with_consistent_binding(self):
        self.q["paired"]["native"]["semantic"] = {"wrong": True}
        self.write_fixture()
        with self.assertRaisesRegex(ValueError,"parity"):
            n.reviewed_entries(self.custody,self.review)

    def test_rights_and_custody_hold(self):
        self.write_fixture(rights_change={"windows_runtime_closure":"HOLD"})
        with self.assertRaisesRegex(ValueError,"rights"):
            n.reviewed_entries(self.custody,self.review)
        self.write_fixture(custody_change={"readback":"HOLD"})
        with self.assertRaisesRegex(ValueError,"custody review"):
            n.reviewed_entries(self.custody,self.review)

    def test_exact_manifest_binding_and_tamper(self):
        payload = self.root/"payload"
        (payload/"app/native").mkdir(parents=True)
        for name in n.ROLES:
            (payload/"app/native"/name).write_bytes((self.custody/name).read_bytes())
        roles = {n.PREFIX+k:v for k,v in n.ROLES.items()}
        manifest = core.make_manifest(payload,"1.0",roles)
        self.assertEqual(n.check_manifest(payload, manifest, core.digest(manifest), self.custody,
                                          self.review)["status"], "REVIEW_BINDINGS_PASS_NOT_ADMITTED")
        with self.assertRaisesRegex(ValueError,"manifest identity"):
            n.check_manifest(payload,manifest,"0"*64,self.custody,self.review)
        (payload/"app/native/engine.exe").write_bytes(b"tamper")
        with self.assertRaisesRegex(ValueError,"manifest bytes changed"):
            n.check_manifest(payload,manifest,core.digest(manifest),self.custody,self.review)

    def test_manifest_extra_native_file_denied(self):
        payload = self.root/"payload"
        (payload/"app/native").mkdir(parents=True)
        for name in n.ROLES:
            (payload/"app/native"/name).write_bytes((self.custody/name).read_bytes())
        (payload/"app/native/extra.exe").write_bytes(b"extra")
        roles = {n.PREFIX+k:v for k,v in n.ROLES.items()}
        roles[n.PREFIX+"extra.exe"] = "runtime"
        manifest = core.make_manifest(payload,"1.0",roles)
        with self.assertRaisesRegex(ValueError,"entries mismatch"):
            n.check_manifest(payload,manifest,core.digest(manifest),self.custody,self.review)


if __name__ == "__main__":
    unittest.main()
