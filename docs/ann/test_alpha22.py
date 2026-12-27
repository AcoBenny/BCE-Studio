"""Owner-feedback regression; native process fixtures never qualify physical inference."""
import io
import json
import platform
from dataclasses import replace
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import alpha_pilot as a
import hardware_discovery as hd
import hardware_governor as h
import product_chat as chat
import product_controller as pc
import test_alpha_pilot as legacy
from test_model_map import fixture
from test_hardware_discovery import HostProbe
from test_product_chat import events


class Recovery(unittest.TestCase):
    def flow(self, **fields):
        f=legacy.AlphaTests();f.setUp();self.addCleanup(f.doCleanups)
        fixture(f.path,arch="gemma4",fields={"gemma4.context_length":(4,4096),**fields})
        f.setup_flow()
        return f

    def test_cpu_identity_missing_gpu(self):
        class Partial(HostProbe):
            def collect(self,folder,run):
                return dict(super().collect(folder,run),devices=None)
        with tempfile.TemporaryDirectory() as td:
            r=hd.discover(td,probe=Partial(medium="UNKNOWN"),run=lambda *_:None,
                          resources=lambda _:dict(ram_total=16*h.GIB,ram=8*h.GIB))
            self.assertIsNone(r["hardware_sha256"])
            self.assertTrue(h.digest(r["cpu_hardware_sha256"]))
            self.assertEqual(a.cpu_identity(r,r)[0],r["cpu_hardware_sha256"])

    def test_native_volume_fallback_not_medium_guess(self):
        class Folder:
            drive="C:"
            def __str__(self):return "C:\\fixture"
        responses=[dict(cpu=[dict(Name="CPU")],gpu=None,machine="real-fixture"),None]
        with patch.object(hd,"windows_volume",return_value="a"*64):
            r=hd.WindowsProbe().collect(Folder(),lambda *_:json.dumps(responses.pop(0)).encode())
        self.assertEqual(r["storage"]["volume_sha256"],"a"*64)
        self.assertNotEqual(r["storage"].get("medium"),"SSD")

    def test_unknown_medium_cpu_owned_job_and_gpu_separate(self):
        f=self.flow();f.host["hardware_sha256"]=None;f.host["storage"]["medium"]="UNKNOWN"
        phases=[]
        r=a.run_pilot("fixture-archive",f.path,f.root,authorize=True,request=a.CompletionRequest("raw"),phase=phases.append)
        self.assertEqual(r["status"],"PILOT_COMPLETION_RELEASE_PASS",r)
        self.assertEqual(r["model_map"]["execution_scope"],"OPAQUE_NATIVE_FULL_MODEL")
        self.assertEqual(r["release"],"OWNED_JOB_EXIT")
        self.assertEqual(phases,["VERIFYING","ADMISSION","LOADING","TOKENIZING","GENERATING","RELEASING","FINISHED"])

    def test_missing_model_volume_no_job(self):
        f=self.flow();f.host["volume_sha256"]=None
        r=a.run_pilot("fixture-archive",f.path,f.root,authorize=True,request=a.CompletionRequest("raw"))
        self.assertEqual(r["reason"],"HOLD_MODEL_VOLUME_IDENTITY",r)
        self.assertNotIn("job",f.events)

    def test_missing_work_volume_no_job(self):
        f=self.flow()
        with patch.object(a.hd,"discover",side_effect=[f.host,dict(f.host,volume_sha256=None)]):
            r=a.run_pilot("fixture-archive",f.path,f.root,authorize=True,request=a.CompletionRequest("raw"))
        self.assertEqual(r["reason"],"HOLD_WORK_VOLUME_IDENTITY",r)
        self.assertNotIn("job",f.events)

    def test_scope_and_ram_floors(self):
        model=h.Model("a"*64,"b"*64,2800*h.MIB,("opaque",))
        host=dict(ram_total=16*h.GIB,ram=8*h.GIB,commit=8*h.GIB)
        b=a.product_budget(model,host,512)
        self.assertTrue(b["fit"]);self.assertLess(b["cap_bytes"],b["preferred_bytes"])
        self.assertEqual(b["ram_floor_bytes"],h.margins(host,True)[1]["ram"])
        self.assertFalse(a.product_budget(model,dict(host,ram=5*h.GIB),512)["fit"])
        self.assertFalse(a.product_budget(model,host,512,100)["fit"])

    def test_context_profiles_bound_and_exact_flags(self):
        req=a.CompletionRequest("raw",output_tokens=1024,context_tokens=2048,threads=4)
        self.assertEqual(req.workload().prompt_tokens,1008)
        self.assertNotEqual(req.workload().id,a.CompletionRequest("raw",output_tokens=1024,context_tokens=4096,threads=4).workload().id)
        flags=a.product_flags(2048,4)
        self.assertEqual(flags[flags.index("--ctx-size")+1],"2048")
        self.assertEqual(flags[flags.index("--threads")+1],"4")
        self.assertEqual(a.real.LOAD_FLAGS[a.real.LOAD_FLAGS.index("--ctx-size")+1],"256")
        for kwargs in ({"context_tokens":999},{"context_tokens":True},{"context_tokens":512,"output_tokens":257},{"threads":0}):
            with self.assertRaises(ValueError):a.CompletionRequest("raw",**kwargs).workload()

    def test_context_runtime_attestation_and_opaque_model(self):
        f=self.flow()
        def get(port,key,path):
            if path=="/health":return 200,b'{"status":"ok"}'
            if path=="/v1/models":return 200,json.dumps({"data":[{"id":f.alias,"meta":{"n_ctx_train":4096}}]}).encode()
            return 404,b''
        with patch.object(a.real,"get",side_effect=get):
            r=a.run_pilot("fixture-archive",f.path,f.root,authorize=True,request=a.CompletionRequest("raw",output_tokens=256,context_tokens=1024))
        self.assertEqual(r["status"],"PILOT_COMPLETION_RELEASE_PASS",r)
        self.assertEqual(r["context_tokens"],1024)

    def test_context_excess_no_dispatch(self):
        f=self.flow()
        fixture(f.path,arch="gemma4",fields={"gemma4.context_length":(4,512)})
        r=a.run_pilot("fixture-archive",f.path,f.root,authorize=True,request=a.CompletionRequest("raw",context_tokens=1024))
        self.assertEqual(r["reason"],"HOLD_MODEL_CONTEXT_UNVERIFIED",r)
        self.assertNotIn("job",f.events)

    def test_expanded_sse_still_bounded(self):
        data={"content":"x"*5000,"stop":True,"tokens_evaluated":3,"tokens_predicted":256}
        req=a.CompletionRequest("raw",context_tokens=1024,output_tokens=256)
        pieces=[]
        r=chat.stream_completion(events(data),pieces.append,lambda:False,time.monotonic()+2,max_chars=8192)
        self.assertEqual(a.validate_completion(r,req.workload())["response"],"x"*5000)
        with self.assertRaisesRegex(ValueError,"HOLD_STREAM_BOUND"):
            chat.stream_completion(events(data),pieces.append,lambda:False,time.monotonic()+2)

    def test_auto_profile_and_no_fit(self):
        model=h.Model("a"*64,"b"*64,2800*h.MIB,("opaque",))
        host=dict(ram_total=16*h.GIB,ram=8*h.GIB,commit=8*h.GIB)
        req=a.CompletionRequest("raw",context_tokens=0,output_tokens=256)
        effective=a.resolve_profile(req,model,4096,host)
        self.assertEqual(effective.context_tokens,512)
        with self.assertRaisesRegex(ValueError,"HOLD_COLD_JOB_HEADROOM"):
            a.resolve_profile(req,model,4096,dict(host,ram=4*h.GIB))
        with self.assertRaisesRegex(ValueError,"HOLD_CONTEXT_AUTO_BOUND"):
            a.resolve_profile(req,model,None,host)

    def test_generic_cpu_scope_stays_hold_for_unknown_medium(self):
        model=h.Model("a"*64,"b"*64,100*h.MIB,("opaque",))
        scope=a.PRODUCT_SCOPE+"512/2/"+"d"*64
        sample=lambda:dict(ram_total=16*h.GIB,ram=12*h.GIB,commit=12*h.GIB,storage=12*h.GIB,at=time.monotonic(),storage_medium="UNKNOWN",hardware_sha256="b"*64,volume_sha256="c"*64,scope=scope)
        route=a.bounded_route(model,"b"*64,"c"*64,h.GIB,sample,scope=scope)
        self.assertTrue(h.fit_route(route,"b"*64)[0])
        self.assertFalse(h.fit_route(replace(route,scope=a.SCOPE),"b"*64)[0])

    @unittest.skipUnless(platform.system()=="Windows","Windows native volume API")
    def test_real_native_volume_identity_model_free(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertTrue(h.digest(hd.windows_volume(Path(td))))
