"""A24-02 numeric fixtures and simulated engine. No weights or host claims."""
import io
import json
from unittest.mock import patch
import struct
import unittest

import alpha_pilot as a
import backend_bridge as bridge
import hardware_governor as h
import test_alpha22

BASE={"arch":"llama","block_count":32,"embedding_length":4096,
      "attention.head_count":32,"attention.head_count_kv":8}
GEMMA={"arch":"gemma4","block_count":32,"embedding_length":2048,
       "attention.head_count":8,"attention.head_count_kv":2,
       "attention.key_length":512,"attention.value_length":512,
       "attention.key_length_swa":256,"attention.value_length_swa":256}


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.model=h.Model("a"*64,"b"*64,2800*h.MIB,("opaque",))
        self.host=dict(ram_total=16*h.GIB,ram=8*h.GIB,commit=8*h.GIB)

    def test_gqa_and_context(self):
        self.assertEqual(a.kv_bytes(BASE,4096),512*h.MIB)
        self.assertEqual(a.kv_bytes(BASE,2048),256*h.MIB)
        self.assertEqual(a.kv_bytes({**BASE,"attention.head_count_kv":32},4096),2048*h.MIB)

    def test_asymmetric_and_arrays(self):
        geo={**BASE,"attention.key_length":64,"attention.value_length":128,
             "attention.head_count_kv":(2,8)*16}
        self.assertEqual(a.kv_bytes(geo,4096),384*h.MIB)

    def test_gemma_no_unproven_sharing(self):
        self.assertEqual(a.kv_bytes(GEMMA,4096),512*h.MIB)
        self.assertEqual(a.kv_bytes({**GEMMA,"attention.key_length_swa":1024,
                                   "attention.value_length_swa":1024},4096),1024*h.MIB)

    def test_unknown_not_zero_or_discounted(self):
        for geo in (None,{"arch":"unknown"},dict(BASE,block_count=True),
                    {**BASE,"attention.head_count_kv":(8,2)},
                    {**BASE,"attention.head_count_kv":3},
                    {**GEMMA,"attention.value_length_swa":None}):
            budget=a.product_budget(self.model,self.host,4096,geometry=geo)
            self.assertIsNone(budget["estimated_kv_bytes"])
            self.assertEqual(budget["minimum_bytes"],(2800+512+3840)*h.MIB)
            self.assertFalse(budget["fit"])

    def test_extreme_metadata_and_wrong_context(self):
        with self.assertRaisesRegex(ValueError,"HOLD_KV_SIZE"):
            a.kv_bytes({**BASE,"attention.head_count":2**31,"attention.head_count_kv":2**31,
                        "attention.key_length":2**31,"attention.value_length":2**31},4096)
        with self.assertRaisesRegex(ValueError,"HOLD_CONTEXT_PROFILE"):
            a.product_budget(self.model,self.host,0,geometry=BASE)

    def test_explicit_cap_and_floors(self):
        budget=a.product_budget(self.model,self.host,4096,geometry=BASE)
        self.assertEqual(budget["minimum_bytes"],3824*h.MIB)
        self.assertTrue(budget["fit"])
        self.assertEqual(budget["allocator_estimate"],"NOT_MEASURED")
        for cap in (3823,8192):
            self.assertFalse(a.product_budget(self.model,self.host,4096,cap,geometry=BASE)["fit"])
        for key in ("ram","commit"):
            host=dict(self.host,**{key:budget[key+"_floor_bytes"]+3824*h.MIB+a.STARTUP_CUSHION-1})
            self.assertFalse(a.product_budget(self.model,host,4096,geometry=BASE)["fit"])

    def test_auto_uses_same_geometry(self):
        req=a.CompletionRequest("x"*2200,context_tokens=0)
        self.assertEqual(a.resolve_profile(req,self.model,4096,self.host,geometry=BASE).context_tokens,4096)
        with self.assertRaisesRegex(ValueError,"HOLD_COLD_JOB_HEADROOM"):
            a.resolve_profile(req,self.model,4096,self.host)

    def test_genuine_uint32_array_encoding(self):
        name=b"gemma4.attention.head_count_kv"
        suite=test_alpha22.Recovery()
        self.addCleanup(suite.doCleanups)
        f=suite.flow(**{name.decode():(9,[""])})
        original=struct.pack("<IIQQ",9,8,1,0)
        data=f.path.read_bytes().replace(name+original,name+struct.pack("<IIQII",9,4,2,2,4))
        stream=io.BytesIO(data)
        report=bridge.gg._parse(stream,len(stream.getvalue()))
        geo=bridge.kv_geometry(stream,len(stream.getvalue()),report)
        self.assertEqual(geo["attention.head_count_kv"],(2,4))

    def test_held_gguf_to_controller_budget(self):
        suite=test_alpha22.Recovery()
        self.addCleanup(suite.doCleanups)
        f=suite.flow(**{"gemma4."+k:(4,v) for k,v in GEMMA.items() if k!="arch"})
        def get(port,key,path):
            if path=="/health":
                return 200,b'{"status":"ok"}'
            if path=="/v1/models":
                return 200,json.dumps({"data":[{"id":f.alias,"meta":{"n_ctx_train":4096}}]}).encode()
            return 404,b""
        with patch.object(a.real,"get",side_effect=get):
            result=a.run_pilot("fixture-archive",f.path,f.root,authorize=True,
                               request=a.CompletionRequest("raw",context_tokens=4096))
        self.assertEqual(result["status"],"PILOT_COMPLETION_RELEASE_PASS",result)
        budget=result["diagnostics"]["budget"]
        self.assertEqual(budget["estimated_kv_bytes"],512*h.MIB)
        self.assertEqual(result["memory"]["job_limit_bytes"],budget["cap_bytes"])
        self.assertNotEqual(result["memory"]["private_bytes"],budget["estimated_kv_bytes"])

    def test_warm_controller_keeps_estimate_separate_from_live_sample(self):
        import product_controller as pc
        suite=test_alpha22.Recovery()
        self.addCleanup(suite.doCleanups)
        f=suite.flow(**{"gemma4."+k:(4,v) for k,v in GEMMA.items() if k!="arch"})
        controller=pc.Controller()
        self.addCleanup(controller.close)
        controller.config=dict(archive="fixture-archive",models={"Rapid":f.path},work=f.root,policy=None)
        for kind in ("COLD","WARM"):
            task=controller.generate(dict(prompt=kind,role="Rapid",authorize=True,persistent=True))
            controller.thread.join(3)
            result=controller.wait(task["id"],1)
            self.assertEqual(result["load_kind"],kind)
            diag=result["diagnostics"]
            self.assertEqual(diag["budget"]["estimated_kv_bytes"],32*h.MIB)
            self.assertEqual(diag["budget"]["cap_bytes"],result["memory"]["job_limit_bytes"])
            self.assertEqual(result["memory"]["private_bytes"],128*h.MIB)
        self.assertEqual(f.events.count("resume"),1)
        self.assertTrue(diag["budget"]["at_admission"])
        self.assertEqual(controller.stop()["release"],"OWNED_JOB_EXIT")
