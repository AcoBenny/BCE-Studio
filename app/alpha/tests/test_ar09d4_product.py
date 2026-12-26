"""Focused source-only AR09d.4 product gates; no real weights or GUI build."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import start_center as center
from synthetic_fixture import fixture, meta, tensor, s, i

class ProductTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.model = self.root / "fixture.gguf"

    def write_model(self, architecture="llama", shards=1):
        self.model.write_bytes(fixture(
            [meta("general.architecture", 8, s(architecture)),
             meta("split.count", 4, i(shards))],
            [tensor("tiny.weight", [32], 0, 0)], 128))

    def test_header_only_no_digest_or_admission(self):
        self.write_model()
        report = center.read_header_preview(self.model)
        self.assertEqual(report["hash_status"], "HEADER_ONLY")
        self.assertEqual(report["decoder_status"], "NOT_VALIDATED")
        self.assertEqual(report["compatibility"], "INSPECTED_CANDIDATE_NOT_CONVERTIBLE")
        self.assertNotIn("sha256", report)
        self.assertEqual(report["tensor_count"], 1)
        self.assertEqual(list(self.root.iterdir()), [self.model])

    def test_eligible_header_still_hashes_and_checks_external_identity(self):
        self.write_model()
        digest = hashlib.sha256(self.model.read_bytes()).hexdigest()
        previews = []
        self.assertEqual(center.preflight_identity(self.model, digest, on_preview=previews.append), digest)
        self.assertEqual(len(previews), 1)
        with self.assertRaisesRegex(ValueError, "mismatch"):
            center.preflight_identity(self.model, "0"*64)

    def test_gemma_and_unknown_never_hash(self):
        for arch in ("gemma4", "other_arch"):
            with self.subTest(arch=arch):
                self.write_model(arch)
                report = center.read_header_preview(self.model)
                self.assertEqual(report["compatibility"], "UNSUPPORTED_ARCHITECTURE")
                with patch.object(center, "local_identity") as hash_file:
                    with self.assertRaisesRegex(ValueError, "Header-only HOLD"):
                        center.preflight_identity(self.model)
                    hash_file.assert_not_called()

    def test_sharded_never_hashes(self):
        self.write_model(shards=2)
        with patch.object(center, "local_identity") as hash_file:
            with self.assertRaisesRegex(ValueError, "UNSUPPORTED_SHARDED"):
                center.preflight_identity(self.model)
            hash_file.assert_not_called()

    def test_malformed_header_never_hashes(self):
        self.model.write_bytes(b"GGUF"+b"x"*100)
        with patch.object(center, "local_identity") as hash_file:
            with self.assertRaisesRegex(ValueError, "preflight refused"):
                center.preflight_identity(self.model)
            hash_file.assert_not_called()

    def test_child_timeout_is_hold(self):
        self.write_model()
        with patch.object(center.subprocess, "run", side_effect=center.subprocess.TimeoutExpired("preview", 120)):
            with self.assertRaisesRegex(ValueError, "preflight refused"):
                center.preflight_identity(self.model)

    def test_updated_manifest_matches_ux_payload(self):
        app = center.APP
        raw_manifest = (app/"ar09-source-manifest.json").read_bytes()
        manifest = json.loads(raw_manifest)
        self.assertEqual(raw_manifest, center.core.canonical(manifest))
        self.assertEqual(manifest["version"], "1.0.0-ar09d4-experimental")
        self.assertEqual(len(manifest["files"]), 82)
        rows = {r["path"]:r for r in manifest["files"]}
        for name in ("arena_converter.py","start_center.py","converter.html","converter.js"):
            raw = (app/name).read_bytes()
            row = rows["app/"+name]
            self.assertEqual((row["bytes"],row["sha256"]), (len(raw),hashlib.sha256(raw).hexdigest()))

if __name__ == "__main__":
    unittest.main()
