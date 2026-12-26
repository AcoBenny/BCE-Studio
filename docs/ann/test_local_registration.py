"""Focused registration tests: tiny metadata fixtures, never inference."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import hardware_governor as h
import local_registration as reg
from test_model_map import fixture


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.paths = {r: self.root / (r+".gguf") for r in h.ROLES}
        for role, path in self.paths.items():
            fixture(path, fields={"general.name": (8, role)})
        # Real executable header only; deliberately not an AI runtime.
        self.runtime = Path(sys.executable).resolve()
        with self.runtime.open("rb") as f:
            self.digest = hashlib.file_digest(f, "sha256").hexdigest()
        self.work = h.Workload("a"*64, 32, 16)
        self.metadata = dict(hardware_sha256="b"*64, volume_sha256="c"*64,
                             storage={"medium":"SSD"}, ram={"total_bytes": 4*h.GIB})
        self.host = patch.object(reg.hd, "discover", return_value=self.metadata)
        self.host.start()
        self.addCleanup(self.host.stop)

    def call(self, **kw):
        opts = dict(mode="auto", complexity="simple", policy_dir=self.root)
        opts.update(kw)
        return reg.register(self.paths, self.runtime, self.digest, self.work, **opts)

    def test_explicit_modes_no_fallback_no_admission(self):
        for opts, role in [(dict(), "Rapid"), (dict(complexity="medium"), "Mediu"),
                           (dict(complexity="complex"), "Complex"),
                           (dict(mode="manual", complexity=None, role="Mediu", route="cpu"), "Mediu"),
                           (dict(mode="hybrid", complexity="complex", allowed_routes=["gpu"]), "Complex")]:
            x = self.call(**opts)
            self.assertEqual(x["selected_role"], role)
            self.assertEqual(x["governor"], "HOLD_NO_ROUTE")
            self.assertEqual(x["status"], "HOLD_REAL_PROVIDER_NOT_QUALIFIED")
            self.assertEqual(x["reservation"], "NOT_CREATED")
            self.assertEqual(x["real_dispatches"], 0)
            self.assertFalse(x["authority"])
            self.assertEqual(x["neural_inference"], "NOT_RUN")

    def test_invalid_requests(self):
        for opts in [dict(mode="hybrid"), dict(mode="hybrid", allowed_routes=[]),
                     dict(mode="auto", allowed_routes=["cpu"]), dict(mode="manual"),
                     dict(mode="manual", complexity=None, role="Rapid", route="")]:
            with self.assertRaises(ValueError):
                self.call(**opts)

    def test_unknown_selected_architecture_does_not_fallback(self):
        fixture(self.paths["Rapid"], arch="other")
        x = self.call()
        self.assertEqual(x["selected_role"], "Rapid")
        self.assertEqual(x["status"], "HOLD_SELECTED_MODEL")
        self.assertEqual(x["roles"]["Mediu"]["status"], "MODEL_IDENTIFIED")

    def test_expected_digest_mismatch_and_absent_file(self):
        self.paths["Complex"].unlink()
        x = self.call(expected_models={"Rapid":"0"*64})
        self.assertEqual(x["roles"]["Rapid"]["status"], "HOLD_MODEL_IDENTITY")
        self.assertEqual(x["roles"]["Complex"]["status"], "HOLD_MODEL_IDENTITY")
        self.assertEqual(x["status"], "HOLD_SELECTED_MODEL")

    def test_runtime_mismatch(self):
        self.digest = "0"*64
        x = self.call()
        self.assertEqual(x["status"], "HOLD_RUNTIME")
        self.assertTrue(all(r["policy_status"] == "HOLD_IDENTITY" for r in x["roles"].values()))

    def test_same_file_reused_and_no_registry_writes(self):
        self.paths["Mediu"] = self.paths["Rapid"]
        original = reg.bridge.HeldFile.__enter__
        seen = []
        def enter(obj):
            seen.append(obj.path)
            return original(obj)
        before = set(self.root.iterdir())
        with patch.object(reg.bridge.HeldFile, "__enter__", enter):
            x = self.call()
        self.assertEqual(seen.count(self.paths["Rapid"]), 1)
        self.assertEqual(x["roles"]["Rapid"]["map_sha256"], x["roles"]["Mediu"]["map_sha256"])
        self.assertNotEqual(x["roles"]["Rapid"]["prospective_policy_scope_sha256"],
                            x["roles"]["Mediu"]["prospective_policy_scope_sha256"])
        self.assertEqual(set(self.root.iterdir()), before)
        self.assertEqual((x["registry_writes"], x["policy_reads"], x["policy_writes"]), (0,0,0))
        self.assertNotIn(str(self.root), json.dumps(x))

    def test_policy_scope_stable_and_changes_with_exact_identity(self):
        def scope():
            return self.call()["roles"]["Rapid"]["prospective_policy_scope_sha256"]
        first = scope()
        self.assertEqual(scope(), first)
        fixture(self.paths["Rapid"], fields={"general.name": (8, "changed")})
        second = scope()
        self.assertNotEqual(first, second)
        self.work = h.Workload("d"*64, 32, 16)
        third = scope()
        self.assertNotEqual(second, third)
        self.metadata["hardware_sha256"] = "e"*64
        fourth = scope()
        self.assertNotEqual(third, fourth)
        self.metadata["volume_sha256"] = "f"*64
        self.assertNotEqual(fourth, scope())

    def test_unknown_hardware_and_hdd_store(self):
        self.metadata["storage"]["medium"] = "HDD"
        row = self.call()["roles"]["Rapid"]
        self.assertEqual(row["policy_status"], "HOLD_STORE_SCOPE")
        self.assertNotIn("prospective_policy_scope_sha256", row)
        self.metadata["hardware_sha256"] = None
        self.assertEqual(self.call()["status"], "HOLD_HARDWARE_IDENTITY")

    def test_source_change_after_hash_detected(self):
        def discover(_):
            with self.paths["Rapid"].open("ab") as f:
                f.write(b"x")
            return self.metadata
        with patch.object(reg.hd, "discover", side_effect=discover):
            # No policy dir so mutation occurs after the first held file is hashed.
            x = self.call(policy_dir=None)
        self.assertEqual(x["roles"]["Rapid"]["status"], "HOLD_SOURCE_CHANGED")
        self.assertEqual(x["status"], "HOLD_SELECTED_MODEL")

    def test_policy_volume_mismatch(self):
        folder = self.root / "store"
        folder.mkdir()
        def discover(path):
            return dict(self.metadata, volume_sha256=("e"*64 if path==folder else "c"*64))
        with patch.object(reg.hd,"discover",side_effect=discover):
            x = self.call(policy_dir=folder)
        self.assertEqual(x["roles"]["Rapid"]["policy_status"], "HOLD_STORE_SCOPE")


if __name__ == "__main__":
    unittest.main()
