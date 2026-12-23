import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import start_center as center
import arena_converter as converter

class UXTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root/"model.gguf"
        self.source.write_bytes(b"GGUF"+b"x"*2_000_000)
        self.workspace = self.root/"workspace"
        self.workspace.mkdir()

    def test_hash_progress_and_external_match(self):
        expected = hashlib.sha256(self.source.read_bytes()).hexdigest()
        samples = []
        self.assertEqual(center.local_identity(self.source,expected,lambda a,b:samples.append((a,b))), expected)
        self.assertEqual(samples[-1],(self.source.stat().st_size,self.source.stat().st_size))
        self.assertTrue(all(a<=b for a,b in samples))

    def test_external_mismatch(self):
        with self.assertRaisesRegex(ValueError,"mismatch"):
            center.local_identity(self.source,"0"*64)

    def test_changed_during_hash(self):
        def mutate(a,b):
            with self.source.open("r+b") as f:
                f.seek(9)
                f.write(b"y")
        with self.assertRaises(ValueError):
            center.local_identity(self.source,progress=mutate)

    def test_non_gguf(self):
        self.source.write_bytes(b"nope")
        with self.assertRaisesRegex(ValueError,"GGUF"):
            center.local_identity(self.source)

    def test_collision_safe_target(self):
        (self.root/"model.bcebrain").write_bytes(b"owned")
        (self.root/"model-1.bcebrain.c14-work").mkdir()
        self.assertEqual(Path(center.suggested_target(self.source,self.workspace)).name,"model-2.bcebrain")
        self.assertEqual((self.root/"model.bcebrain").read_bytes(),b"owned")

    def test_profile_suggestion_no_create(self):
        self.assertEqual(center.profile_suggestion(self.workspace,"gguf"),("4",True))
        self.assertEqual(list(self.workspace.iterdir()),[])

    def test_owned_profile_suggestion_and_refusal(self):
        root=self.workspace/converter.MODES["gguf"]
        profile=root/"alpha";profile.mkdir(parents=True)
        owner=b"BCE-ARENA-CONVERTER-1:gguf\n"
        (root/".arena-owner").write_bytes(owner)
        (profile/".arena-profile").write_bytes(owner)
        (profile/"config.json").write_text(json.dumps({"budget_mib":17}))
        self.assertEqual(center.profile_suggestion(self.workspace,"gguf"),("17",False))
        (profile/".arena-profile").write_bytes(b"foreign")
        with self.assertRaises(ValueError):
            center.profile_suggestion(self.workspace,"gguf")

    def test_diagnostics_no_untrusted_strings(self):
        result=converter.inspection_diagnostics({"decoder_status":"UNSUPPORTED_FEATURE",
          "reasons":["architecture: dense llama only","type: arbitrary private tensor","C:/secret"],
          "conversion_preview":{"eligible":False,"required_ram_bytes":123,"reason":"secret"}})
        self.assertEqual(result["reason_codes"],["ARCHITECTURE_UNSUPPORTED","DECODER_CONSTRAINT","TENSOR_TYPE_UNSUPPORTED"])
        self.assertEqual(result["ram_estimate"],{"eligible":False,"required_ram_bytes":123})
        self.assertNotIn("secret",json.dumps(result))

    def test_no_brain_self_trust(self):
        values=dict(mode="C17 — Brain",workspace=str(self.workspace),input=str(self.root/"x.bcebrain"),
                    profile="alpha",budget="4",digest="",target="",create=False)
        with self.assertRaisesRegex(ValueError,"digest"):
            center.command_for(values)

if __name__=="__main__":
    unittest.main()
