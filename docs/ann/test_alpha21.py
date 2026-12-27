"""Focused Alpha 2.1 tests; fixtures never confer physical admission."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import product_controller as pc
import product_runtime as runtime
from product_settings import Settings

class Alpha21Tests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.model=self.root/"models"/"one.gguf";self.model.parent.mkdir();self.model.touch()
        self.workspace=self.root/"private"
        self.package=self.root/"package"
        self.archive=runtime.bundled_archive(self.package);self.archive.parent.mkdir(parents=True)
        self.archive.write_bytes(b"fixture, not an engine")
        self.config={"models":{"Rapid":str(self.model)}}
        self.settings=Settings(self.workspace/"settings.json")

    def controller(self):
        c=pc.Controller(self.settings,workspace=self.workspace,runtime_root=self.package)
        self.addCleanup(c.close)
        return c

    def test_missing_and_tampered_runtime(self):
        c=self.controller()
        self.assertEqual(c.configure(self.config)["status"],"HOLD_ARCHIVE_DIGEST")
        self.archive.unlink()
        self.assertEqual(c.configure(self.config)["status"],"HOLD_RUNTIME_MISSING")
        self.assertFalse(self.workspace.exists())

    def test_single_model_default_workspace_and_restore(self):
        with patch.object(runtime,"verify_archive",side_effect=lambda p:p):
            c=self.controller()
            self.assertEqual(c.configure(self.config)["status"],"CONFIGURED_NOT_ADMITTED")
            cfg=c.configuration()["config"]
            self.assertEqual(cfg["archive"],"")
            self.assertEqual(Path(cfg["work_dir"]),self.workspace/"work")
            self.assertEqual(Path(cfg["policy_dir"]),self.workspace/"policy")
            self.assertEqual(list(self.model.parent.iterdir()),[self.model])
            c2=self.controller()
            self.assertEqual(c2.status()["settings"],"RESTORED_NOT_ADMITTED")
            self.assertFalse(c2.status()["active"])
            self.assertEqual(c2.status()["roles"]["Mediu"]["status"],"UNAVAILABLE")

    def test_legacy_work_not_reused(self):
        with patch.object(runtime,"verify_archive",side_effect=lambda p:p):
            c=self.controller()
            r=c.configure(dict(self.config,work_dir=str(self.model.parent),policy_dir=str(self.model.parent)))
            self.assertEqual(r["status"],"CONFIGURED_NOT_ADMITTED")
            self.assertEqual(Path(c.configuration()["config"]["work_dir"]),self.workspace/"work")
            self.assertEqual(list(self.model.parent.iterdir()),[self.model])

    def test_gpu_hold_and_auto_cpu_candidate(self):
        with patch.object(runtime,"verify_archive",side_effect=lambda p:p):
            c=self.controller();c.configure(self.config)
            req=dict(prompt="x"*300,mode="auto",authorize=True)
            self.assertEqual(c.generate(dict(req,device="GPU"))["status"],"HOLD_NO_ENGINE_GPU_ADMISSION")
            with patch.object(c.bridge,"generate",return_value=dict(status="HOLD_PILOT",release="NOT_STARTED",real_dispatches=0)) as run:
                result=c.generate(dict(req,device="AUTO"))
                self.assertEqual(result["selection"],"AUTO_ONLY_CONFIGURED_ROLE")
                self.assertEqual(result["device"],"CPU")
                c.wait(result["id"],3)
                run.assert_called_once()

    def test_custody_parts_fail_closed(self):
        root=self.root/"parts";root.mkdir()
        (root/"cpu.b13667.part.001").write_bytes(b"x")
        with self.assertRaisesRegex(ValueError,"HOLD_RUNTIME_CUSTODY_PARTS"):
            runtime.assemble_custody(root,self.root/"out.zip")
