"""Focused source integration; fake provider only in tests, not production."""
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import time

import alpha_pilot
import hardware_governor as h
import product_controller as pc
import product_server as ps
import test_alpha_pilot as legacy


class ProductTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.model=self.root/"rapid.gguf";self.model.touch()
        self.archive=self.root/"runtime.zip";self.archive.touch()
        self.c=pc.Controller()
        self.addCleanup(self.c.close)
        self.config=dict(archive=str(self.archive),work_dir=str(self.root),models={"Rapid":str(self.model)})

    def test_request_bound(self):
        for prompt,count in [("",1),("x"*12001,1),("x",129),("x",True)]:
            with self.assertRaises(ValueError):
                alpha_pilot.CompletionRequest(prompt,"Rapid",count).workload()
        self.assertEqual(alpha_pilot.CompletionRequest("question","Mediu",128).workload().prompt_tokens,112)

    def test_missing_role_no_fallback(self):
        self.assertEqual(self.c.generate({})["status"],"HOLD_NOT_CONFIGURED")
        self.assertEqual(self.c.configure(self.config)["status"],"CONFIGURED_NOT_ADMITTED")
        self.assertEqual(self.c.generate(dict(prompt="x",mode="manual",role="Mediu",authorize=True))["status"],"HOLD_SELECTED_ROLE_UNAVAILABLE")
        self.assertEqual(self.c.generate(dict(prompt="x",mode="manual",role="Rapid",authorize=True,device="GPU"))["status"],"HOLD_NO_ENGINE_GPU_ADMISSION")
        self.assertEqual(self.c.generate(dict(prompt="x",mode="manual",role="Rapid"))["status"],"HOLD_EXPLICIT_INFERENCE_AUTHORIZATION")

    def test_selection(self):
        self.assertEqual(pc.choose("x","auto")[0],"Rapid")
        self.assertEqual(pc.choose("x"*300,"auto")[0],"Mediu")
        self.assertEqual(pc.choose("x"*1100,"auto")[0],"Complex")
        self.assertEqual(pc.choose("x","hybrid",allowed=["Rapid"])[0],"Rapid")
        with self.assertRaisesRegex(ValueError,"HOLD_ROUTE_NOT_ALLOWED"):
            pc.choose("x","hybrid",allowed=["Complex"])

    def test_actual_controller_one_worker_and_stop(self):
        self.c.configure(self.config)
        started=threading.Event()
        def execute(*args,**kwargs):
            started.set();kwargs["cancel"].wait(2)
            return dict(status="HOLD_PILOT",reason="HOLD_CANCELLED",release="OWNED_JOB_EXIT",real_dispatches=0)
        with patch.object(self.c.bridge,"generate",side_effect=execute) as mock:
            req=dict(prompt="x",mode="manual",role="Rapid",authorize=True)
            task=self.c.generate(req);self.assertTrue(started.wait(1))
            self.assertEqual(self.c.generate(req)["status"],"HOLD_CONTROLLER_OCCUPIED")
            self.assertEqual(self.c.stop()["status"],"STOP_REQUESTED")
            self.assertEqual(self.c.wait(task["id"],3)["release"],"OWNED_JOB_EXIT")
            self.assertEqual(mock.call_count,1)

    def test_unknown_release_quarantine(self):
        self.c.configure(self.config)
        with patch.object(self.c.bridge,"generate",return_value=dict(status="HOLD_PILOT",release="HOLD_RELEASE_UNCONFIRMED")):
            t=self.c.generate(dict(prompt="x",mode="manual",role="Rapid",authorize=True))
            self.c.wait(t["id"],3)
            self.assertEqual(self.c.status()["status"],"HOLD_RELEASE_UNCONFIRMED")
            self.assertEqual(self.c.configure(self.config)["status"],"HOLD_CONTROLLER_OCCUPIED")

    def test_general_prompt_and_role_via_existing_pilot(self):
        fixture=legacy.AlphaTests()
        fixture.setUp();self.addCleanup(fixture.doCleanups)
        fixture.setup_flow()
        with patch.object(alpha_pilot,"cancellable_post",wraps=alpha_pilot.cancellable_post) as posts:
            result=alpha_pilot.run_pilot("fixture-archive",fixture.path,fixture.root,authorize=True,
                     request=alpha_pilot.CompletionRequest("A different prompt","Complex",7))
        self.assertEqual(result["status"],"PILOT_COMPLETION_RELEASE_PASS",result)
        self.assertEqual(result["role"],"Complex")
        self.assertEqual(posts.call_args_list[-1].args[3]["prompt"],"A different prompt")
        self.assertEqual(posts.call_args_list[-1].args[3]["n_predict"],7)
        self.assertEqual(result["policy_writes"],0)

    def test_cancel_before_load(self):
        event=threading.Event();event.set()
        result=alpha_pilot.run_pilot("no","no",self.root,authorize=True,
                     request=alpha_pilot.CompletionRequest("x"),cancel=event)
        self.assertEqual(result["reason"],"HOLD_CANCELLED")
        self.assertEqual(result["requests_inference"],0)

    def test_partial_governor(self):
        fixture=legacy.AlphaTests();fixture.setUp();self.addCleanup(fixture.doCleanups)
        g=h.Governor({"Rapid":fixture.model},(),"a"*64,partial=True)
        self.assertEqual(g.reserve(mode="manual",workload=alpha_pilot.WORK,role="Mediu",route_name="Mediu-CPU")["status"],"HOLD_NO_ROUTE")
        with self.assertRaises(ValueError):
            h.Governor({"Rapid":fixture.model},(),"a"*64)

    def test_http_actual_loopback_auth_assets_and_shutdown(self):
        server=ps.Server(self.c,token="test-key")
        thread=threading.Thread(target=server.serve_forever)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join,3)
        self.addCleanup(server.shutdown)
        def request(method,path,body=None,token=True,extra=None):
            headers={"Authorization":"Bearer test-key"} if token else {}
            headers.update(extra or {})
            if body is not None:
                headers["Content-Type"]="application/json";body=json.dumps(body)
            conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=3)
            try:
                conn.request(method,path,body,headers);r=conn.getresponse()
                return r.status,r.read()
            finally:conn.close()
        self.assertEqual(request("GET","/")[0],200)
        self.assertEqual(request("GET","/ann_ui.js")[0],200)
        self.assertEqual(request("GET","/api/status",token=False)[0],401)
        self.assertEqual(request("GET","/api/status",extra={"Host":"evil.example"})[0],403)
        self.assertEqual(request("POST","/api/config",self.config,extra={"Origin":"http://evil.example"})[0],403)
        self.assertEqual(json.loads(request("GET","/api/status")[1])["status"],"NOT_CONFIGURED")
        self.assertEqual(request("GET","/v1/models")[0],404)
        self.assertEqual(request("POST","/api/config",self.config)[0],200)
        self.assertEqual(request("POST","/api/generate",dict(prompt="x",mode="manual",role="Rapid"))[0],409)
        self.assertEqual(request("POST","/api/shutdown",{})[0],200)

if __name__=="__main__":
    unittest.main()
