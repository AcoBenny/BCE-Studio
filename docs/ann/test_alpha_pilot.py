"""Focused new pilot control-flow checks only; no native process or real token generation."""
import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import alpha_pilot as a
import hardware_governor as h
import model_map as mm
from test_model_map import fixture
from test_pilot_qualification import native_fixture


class AlphaTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.path=self.root/"fixture.gguf"
        fixture(self.path)
        self.model=h.Model.from_map(mm.build_map(self.path))
        self.runtime=self.root/"llama-server.exe"
        self.runtime.write_bytes(native_fixture("PE"))
        self.digest=hashlib.sha256(self.runtime.read_bytes()).hexdigest()
        self.memory=dict(ram_total=32*h.GIB,ram=24*h.GIB,commit=24*h.GIB)
        self.host=dict(hardware_sha256="b"*64,cpu_hardware_sha256="d"*64,volume_sha256="c"*64,storage={"medium":"SSD"},cpu={"logical_cpus":8})
        self.events=[]
        self.active=0
        self.alias=None

    def patch(self, obj, name, **kwargs):
        p=patch.object(obj,name,**kwargs)
        r=p.start();self.addCleanup(p.stop)
        return r

    def setup_flow(self, *, bad_response=False, wrong_alias=False, assign_fail=False):
        self.patch(a.platform,"system",return_value="Windows")
        self.patch(a.platform,"machine",return_value="AMD64")
        self.patch(a.native,"extract_verified",return_value=self.root)
        self.patch(a.real,"SERVER_SHA",new=self.digest)
        self.patch(a.hd,"discover",return_value=self.host)
        self.patch(a.real,"host_memory",return_value=self.memory)
        self.patch(a.shutil,"disk_usage",return_value=SimpleNamespace(free=20*h.GIB))
        self.patch(a,"listener_is_owned",return_value=True)
        self.patch(a.pilot,"process_witness",return_value={"status":"PROCESS_IMAGE_FILE_MATCH"})
        outer=self
        class Job:
            def __init__(self,cap):
                self.cap=cap;self.handle=1;outer.events.append("job")
            def limits(self):
                return SimpleNamespace(JobMemoryLimit=self.cap,ProcessMemoryLimit=self.cap,
                    BasicLimitInformation=SimpleNamespace(LimitFlags=0x2000|0x100|0x200|0x8,ActiveProcessLimit=1))
            def active(self): return outer.active
            def assign(self,pid):
                outer.events.append("assign")
                if assign_fail: raise ValueError("HOLD_JOB_ASSIGN")
                outer.active=1
            def sample(self):
                return dict(active_processes=outer.active,job_limit_bytes=self.cap,private_bytes=128*h.MIB,
                            peak_job_commit_bytes=200*h.MIB)
            def kill(self,*_): outer.events.append("kill");outer.active=0;return True
            def close(self): outer.events.append("close-job")
        class Proc:
            def __init__(self,cmd,folder,env):
                self.pid=77;outer.events.append("create-suspended");outer.alias=cmd[cmd.index("--alias")+1]
            def resume(self): outer.events.append("resume")
            def alive(self): return bool(outer.active)
            def terminate(self): outer.events.append("terminate-suspended");outer.active=0
            def wait(self): outer.events.append("wait");return 1
            def close(self): outer.events.append("close-process")
        self.patch(a.real,"WinJob",new=Job)
        self.patch(a,"SuspendedProcess",new=Proc)
        def get(port,key,path):
            if path=="/health": return 200,b'{"status":"ok"}'
            if path=="/v1/models": return 200,json.dumps({"data":[{"id":"wrong" if wrong_alias else self.alias}]}).encode()
            return 404,b''
        self.patch(a.real,"get",side_effect=get)
        def post(port,key,path,body):
            self.events.append(path)
            if path=="/tokenize": return {"tokens":[1,2,3]}
            return {"content":"4","tokens_predicted":5 if bad_response else 1,"tokens_evaluated":3,"stop":True}
        self.patch(a,"local_post",side_effect=post)

    def test_explicit_authorization_gate(self):
        result=a.run_pilot("missing","missing",self.root)
        self.assertEqual(result["reason"],"HOLD_EXPLICIT_INFERENCE_AUTHORIZATION")
        self.assertEqual(result["requests_inference"],0)

    def test_dynamic_cap_from_actual_headroom(self):
        cap=a.job_cap(self.model,self.memory)
        self.assertGreater(cap,self.model.file_bytes)
        with self.assertRaises(ValueError):
            a.job_cap(self.model,dict(self.memory,ram=100*h.MIB))
        with self.assertRaises(ValueError):
            a.job_cap(self.model,self.memory,1)

    def test_completion_shape_and_bound(self):
        good=dict(content="4",tokens_predicted=1,tokens_evaluated=3,stop=True)
        self.assertEqual(a.validate_completion(good)["tokens_predicted"],1)
        for key,value in (("content",""),("tokens_predicted",5),("tokens_predicted",True),
                          ("tokens_evaluated",33),("stop",False)):
            with self.assertRaises(ValueError):
                a.validate_completion(dict(good,**{key:value}))

    def test_loaded_headroom_rejects_pressure(self):
        cap=2*h.GIB
        actual=dict(active_processes=1,job_limit_bytes=cap,private_bytes=cap,peak_job_commit_bytes=cap)
        a.remaining_fit(self.memory,actual,cap)
        with self.assertRaises(ValueError):
            a.remaining_fit(dict(self.memory,ram=1*h.GIB),actual,cap)
        with self.assertRaises(ValueError):
            a.remaining_fit(self.memory,dict(actual,active_processes=2),cap)

    def test_order_and_single_completion_control_flow(self):
        self.setup_flow()
        result=a.run_pilot("fixture-archive",self.path,self.root,authorize=True)
        self.assertEqual(result["status"],"PILOT_COMPLETION_RELEASE_PASS",result)
        self.assertEqual(result["requests_inference"],1)
        self.assertEqual(result["real_dispatches"],1)
        self.assertEqual(result["policy_writes"],0)
        self.assertFalse(result["authority"])
        self.assertEqual(self.events.count("/completion"),1)
        self.assertLess(self.events.index("assign"),self.events.index("resume"))
        self.assertLess(self.events.index("resume"),self.events.index("/completion"))
        self.assertLess(self.events.index("/completion"),self.events.index("kill"))
        self.assertEqual(result["policy_observation"],"HOLD_NO_INDEPENDENT_EXACT_EQUIVALENCE")

    def test_assign_failure_never_resumes_or_dispatches(self):
        self.setup_flow(assign_fail=True)
        result=a.run_pilot("fixture-archive",self.path,self.root,authorize=True)
        self.assertEqual(result["status"],"HOLD_PILOT")
        self.assertNotIn("resume",self.events)
        self.assertNotIn("/completion",self.events)
        self.assertIn("terminate-suspended",self.events)

    def test_wrong_alias_never_dispatches_and_releases(self):
        self.setup_flow(wrong_alias=True)
        result=a.run_pilot("fixture-archive",self.path,self.root,authorize=True)
        self.assertEqual(result["reason"],"HOLD_MODEL_ALIAS")
        self.assertEqual(result["release"],"OWNED_JOB_EXIT")
        self.assertEqual(result["requests_inference"],0)
        self.assertNotIn("/completion",self.events)

    def test_invalid_completion_unknown_effect_no_replay(self):
        self.setup_flow(bad_response=True)
        result=a.run_pilot("fixture-archive",self.path,self.root,authorize=True)
        self.assertEqual(result["neural_inference"],"HOLD_UNKNOWN_EFFECT")
        self.assertIsNone(result["real_dispatches"])
        self.assertEqual(self.events.count("/completion"),1)
        self.assertEqual(result["release"],"OWNED_JOB_EXIT")


if __name__=="__main__":
    unittest.main()
