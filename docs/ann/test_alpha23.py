"""Owner feedback regressions. Fixtures prove control flow, not physical inference."""
from dataclasses import replace
import hashlib
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import platform

import alpha_pilot as a
import backend_bridge as b
import hardware_governor as h
import product_controller as pc
import test_alpha22 as prev


class Recovery(unittest.TestCase):
    def flow(self):
        f=prev.Recovery();self.addCleanup(f.doCleanups)
        base=f.flow()
        base.memory=dict(ram_total=16*h.GIB,ram=8*h.GIB,commit=12*h.GIB)
        original=a.execution_model
        def model(source,**kw):
            m,scope=original(source,**kw)
            return replace(m,file_bytes=2710*h.MIB),scope
        p=patch.object(a,"execution_model",side_effect=model);p.start();self.addCleanup(p.stop)
        return base

    def test_startup_cushion_handles_small_realistic_drop(self):
        f=self.flow()
        def memory():
            return dict(f.memory,ram=f.memory["ram"]-(64*h.MIB if f.active else 0))
        with patch.object(a.real,"host_memory",side_effect=memory):
            r=a.run_pilot("fixture-archive",f.path,f.root,authorize=True,request=a.CompletionRequest("raw"))
        self.assertEqual(r["status"],"PILOT_COMPLETION_RELEASE_PASS",r)
        self.assertEqual(r["diagnostics"]["revalidation"]["stage"],"BEFORE_RESUME")
        self.assertEqual(r["diagnostics"]["revalidation"]["status"],"ACTIVE_FIT_ONLY")
        self.assertEqual(r["release"],"OWNED_JOB_EXIT")
        d=r["diagnostics"]["budget"]
        self.assertGreaterEqual(d["available_after_floors_bytes"]-d["cap_bytes"],a.STARTUP_CUSHION)
        self.assertEqual(f.events.count("/completion"),1)

    def test_larger_drop_precise_hold_no_resume(self):
        f=self.flow()
        def memory():
            return dict(f.memory,ram=f.memory["ram"]-(512*h.MIB if f.active else 0))
        with patch.object(a.real,"host_memory",side_effect=memory):
            r=a.run_pilot("fixture-archive",f.path,f.root,authorize=True,request=a.CompletionRequest("raw"))
        self.assertEqual(r["reason"],"HOLD_GOVERNOR_REVALIDATION",r)
        self.assertEqual(r["diagnostics"]["revalidation"],
                         dict(stage="BEFORE_RESUME",status="HOLD_ACTIVE_BUDGET",reason="CAPACITY_OR_RESERVE_RAM"))
        self.assertEqual(r["release"],"OWNED_JOB_EXIT")
        self.assertNotIn("resume",f.events)
        self.assertNotIn("/completion",f.events)

    def test_minimum_and_reserves_not_reduced(self):
        m=h.Model("a"*64,"b"*64,2710*h.MIB,("opaque",))
        mem=dict(ram_total=16*h.GIB,ram=8*h.GIB,commit=12*h.GIB)
        d=a.product_budget(m,mem,256)
        self.assertEqual(d["ram_floor_bytes"],h.margins(mem,True)[1]["ram"])
        self.assertEqual(d["minimum_bytes"],3222*h.MIB)
        self.assertFalse(a.product_budget(m,dict(mem,ram=6*h.GIB),256)["fit"])
        self.assertFalse(a.product_budget(m,mem,256,d["available_after_floors_bytes"]//h.MIB)["fit"])

    def test_hash_progress_matches_exact_digest_and_cancel(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"test.bin";data=b"z"*(2*b.gg.HASH_CHUNK+7);p.write_bytes(data)
            events=[]
            with b.HeldFile(p,progress=lambda done,total:events.append((done,total))) as held:
                self.assertEqual(held.sha256,hashlib.sha256(data).hexdigest())
                held.check(full=True)
            self.assertEqual(events[0],(0,len(data)))
            self.assertEqual(events[-1],(len(data),len(data)))
            self.assertEqual(events.count((len(data),len(data))),2)
            stop=threading.Event()
            def progress(done,total):
                if done>0:stop.set()
                a.check_cancel(stop)
            with self.assertRaisesRegex(ValueError,"HOLD_CANCELLED"):
                with b.HeldFile(p,progress=progress):self.fail("cancel missed")

    def test_activity_hash_and_no_fake_reasoning(self):
        f=self.flow();activity=[]
        r=a.run_pilot("fixture-archive",f.path,f.root,authorize=True,request=a.CompletionRequest("raw"),activity=activity.append)
        self.assertEqual(r["status"],"PILOT_COMPLETION_RELEASE_PASS",r)
        self.assertTrue(any(x.get("step")=="MODEL_SHA256" and x["bytes_done"]==x["bytes_total"] for x in activity))
        self.assertNotIn("reasoning_summary",r["completion"])
        native=dict(content="answer",tokens_predicted=1,tokens_evaluated=3,stop=True,reasoning_summary="Explicit provider summary")
        self.assertEqual(a.validate_completion(native)["reasoning_summary"],"Explicit provider summary")
        native["reasoning_summary"]="x"*8193
        self.assertNotIn("reasoning_summary",a.validate_completion(native))

    def test_cpu_telemetry_counter_math(self):
        self.assertIsNone(a.real.cpu_percent(None,(1,2)))
        self.assertEqual(a.real.cpu_percent((100,200),(150,300)),50.0)
        self.assertIsNone(a.real.cpu_percent((100,200),(250,300)))

    @unittest.skipUnless(platform.system()=="Windows","Windows native telemetry")
    def test_windows_host_cpu_ram_model_free(self):
        first=a.real.host_cpu_ticks();time.sleep(.1);second=a.real.host_cpu_ticks()
        self.assertIsNotNone(a.real.cpu_percent(first,second))
        mem=a.real.host_memory()
        self.assertGreater(mem["ram_total"],0);self.assertLessEqual(mem["ram"],mem["ram_total"])

    def test_controller_activity_and_terminal_idle(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td);model=folder/"model.gguf";model.touch();archive=folder/"engine.zip";archive.touch()
            c=pc.Controller();self.addCleanup(c.close)
            c.configure(dict(archive=str(archive),work_dir=td,models={"Rapid":str(model)}))
            started=threading.Event();finish=threading.Event()
            def fake(*args,**kw):
                kw["phase"]("VERIFYING")
                kw["activity"](dict(step="MODEL_SHA256",bytes_done=5,bytes_total=10))
                started.set();finish.wait(3)
                kw["phase"]("HOLD")
                return dict(status="HOLD_PILOT",reason="HOLD_FIXTURE",release="NOT_STARTED",real_dispatches=0)
            with patch.object(c.bridge,"generate",side_effect=fake):
                t=c.generate(dict(prompt="hi",role="Rapid",authorize=True))
                try:
                    self.assertTrue(started.wait(2))
                    s=c.status()["task"];self.assertEqual(s["activity"]["bytes_done"],5)
                    self.assertEqual(s["stream_text"],"");self.assertGreaterEqual(s["elapsed_ms"],0)
                finally:finish.set()
                out=c.wait(t["id"],3)
            self.assertEqual(out["status"],"HOLD_PILOT");self.assertFalse(c.status()["active"])
            self.assertEqual(out["activity"],{});self.assertNotIn("completion",out)
