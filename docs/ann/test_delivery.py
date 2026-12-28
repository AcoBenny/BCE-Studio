"""A24-04 simulated Windows jobs, no model download or native inference."""
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import alpha_pilot as a
import test_gpu_offload as fixture
import product_controller as pc


class Delivery(unittest.TestCase):
    def setUp(self):
        suite=fixture.GPU()
        self.addCleanup(suite.doCleanups)
        suite.setUp()
        self.s=suite
        self.c=c=suite.c
        c.dual=True
        c.vulkan=suite.archive
        c.config["archive"]=suite.f.root/"cpu.zip"
        suite.f.patch(a.native,"VULKAN_SHA",new=hashlib.sha256(b"").hexdigest())
        self.body=dict(role="Rapid",authorize=True,context_tokens=256,threads=2)
        def post(port,key,path,body,cancel,job,**kw):
            if path=="/completion" and kw.get("emit"):kw["emit"]("secret")
            return a.local_post(port,key,path,body)
        suite.f.patch(a,"cancellable_post",side_effect=post)

    def compare(self):
        t=self.c.diagnose(self.body)
        self.assertIn("id",t,t)
        self.c.thread.join(5)
        self.assertFalse(self.c.busy())
        return self.c.snapshot(t["id"])

    def test_compare(self):
        t=self.compare()
        self.assertEqual(t["status"],"DIAGNOSTIC_COMPLETE",t)
        p=Path(t["report_path"])
        self.assertEqual(p.name,"REPORT_SHARE.json")
        raw=p.read_text()
        self.assertNotIn("secret",raw)
        self.assertNotIn("Count from",raw)
        self.assertNotIn(".gguf",raw)
        runs=json.loads(raw)["runs"]
        self.assertEqual([x["device"] for x in runs],["CPU","VULKAN"])
        for r in runs:
            self.assertEqual(r["release"],"OWNED_JOB_EXIT")
            self.assertEqual([x["kind"] for x in r["turns"]],["COLD","WARM"])
            self.assertGreater(r["turns"][0]["estimated_kv_bytes"],0)
        self.assertEqual(runs[1]["turns"][1]["backend_layers"],2)
        self.assertFalse(self.s.f.active)

    def test_auto_gpu_without_zip_field(self):
        self.assertEqual(self.s.turn(device="AUTO",gpu_archive="")["device"],"HYBRID")
        self.assertIn("--device",self.s.cmd[0])

    def test_tamper_no_retry(self):
        self.c.vulkan.write_bytes(b"tamper")
        self.assertEqual(self.c.diagnose(self.body)["status"],"HOLD_VULKAN_CUSTODY")
        self.c.vulkan.unlink()
        self.assertEqual(self.c.generate(dict(self.s.body,device="AUTO",gpu_archive=""))["status"],"HOLD_PATH_MISSING")
        self.assertFalse(self.s.cmd)

    def test_requires_authorization(self):
        for bad in (dict(authorize=1),dict(context_tokens=0),dict(threads=True),dict(path="other")):
            self.assertEqual(self.c.diagnose(dict(self.body,**bad))["status"],"HOLD_DIAGNOSTIC_REQUEST")
        self.assertFalse(self.s.cmd)

    def test_wrong_model_binding(self):
        original=a._engine
        def changed(*args,**kw):
            if kw["expected_model"]:kw["expected_model"]="0"*64
            return original(*args,**kw)
        with patch.object(a,"_engine",side_effect=changed):
            t=self.compare()
        self.assertEqual(t["report"]["runs"][1]["hold"],"HOLD_DIAGNOSTIC_MODEL_CHANGED",t)
        self.assertEqual(len(self.s.cmd),1)

    def test_unconfirmed_exit(self):
        def fail(*args,**kw):
            if False:yield
            return dict(reason="HOLD_RELEASE",release="HOLD_RELEASE_UNCONFIRMED",neural_inference="NOT_RUN")
        with patch.object(a,"_engine",fail):
            t=self.compare()
        self.assertTrue(self.c.quarantined)
        self.assertEqual(len(t["report"]["runs"]),1)
        self.assertEqual(self.c.diagnose(self.body)["status"],"HOLD_CONTROLLER_OCCUPIED")

    def test_pressure_no_gpu_retry(self):
        self.s.os.return_value[0]["vram_free"]=100*a.h.MIB
        t=self.compare()
        self.assertEqual(t["status"],"DIAGNOSTIC_PARTIAL",t)
        self.assertEqual(len(self.s.cmd),1)
        self.assertEqual(t["report"]["runs"][1]["hold"],"HOLD_VRAM_RESERVE")
