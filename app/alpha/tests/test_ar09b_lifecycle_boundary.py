"""Local controls: a lifecycle mutation cannot start before exact draft proof."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import one_click_package as p

class LifecycleAdmission(unittest.TestCase):
    def test_refuses_missing_technical_status(self):
        with tempfile.TemporaryDirectory() as t:
            stage=Path(t);ev=stage/"evidence";ev.mkdir()
            (ev/"package-qualification.json").write_text(json.dumps({"status":"HOLD"}))
            with patch.object(sys,"argv",["test","parent",str(stage),"lifecycle"]):
                with self.assertRaisesRegex(ValueError,"exact technical phase"):
                    p.lifecycle("source",stage,ev)

    def test_refuses_wrong_draft_digest_before_install_access(self):
        with tempfile.TemporaryDirectory() as t:
            stage=Path(t);ev=stage/"evidence";ev.mkdir()
            report={"status":"TECHNICAL_PASS_LIFECYCLE_PENDING","technical_status":"TECHNICAL_PASS",
                    "source_commit":"source","parent":"parent","archive":{"bytes":1,"sha256":"expected"}}
            (ev/"package-qualification.json").write_text(json.dumps(report))
            custody={"status":"DRAFT_CUSTODY_VERIFIED","draft":True,"prerelease":True,
                     "source_commit":"source","archive_sha256":"wrong","bytes":1}
            (ev/"release-custody.json").write_text(json.dumps(custody))
            with patch.object(sys,"argv",["test","parent",str(stage),"lifecycle"]),patch.object(p,"known_folder",side_effect=AssertionError("must not access installation")):
                with self.assertRaisesRegex(ValueError,"verified draft custody"):
                    p.lifecycle("source",stage,ev)

if __name__=="__main__":unittest.main()
