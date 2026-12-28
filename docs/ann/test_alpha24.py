"""A24-01. Real controller and engine lifecycle, simulated Windows Job and HTTP."""
import unittest
from unittest.mock import patch
import threading
import alpha_pilot as a
import product_controller as pc
import test_alpha22


class SessionTests(unittest.TestCase):
    def setUp(self):
        suite=test_alpha22.Recovery()
        self.addCleanup(suite.doCleanups)
        self.f=suite.flow(**{"tokenizer.chat_template":(8,"fixture-template")})
        self.c=pc.Controller()
        self.addCleanup(self.c.close)
        self.c.config=dict(archive="fixture-archive",models={"Rapid":self.f.path},
                           work=self.f.root,policy=None)
        self.body=dict(prompt="first",role="Rapid",authorize=True,persistent=True)

    def turn(self, **kw):
        t=self.c.generate(dict(self.body,**kw))
        self.assertIn("id",t,t)
        self.c.thread.join(3)
        self.assertFalse(self.c.busy())
        return self.c.wait(t["id"],1)

    def test_reuse_and_stop(self):
        first=self.turn()
        self.assertEqual(first["status"],"SESSION_COMPLETION_RESIDENT",first)
        second=self.turn(prompt="different",max_tokens=32)
        self.assertEqual((first["load_kind"],second["load_kind"],second["turn"]),("COLD","WARM",2))
        self.assertEqual(second["load_ms"],0)
        self.assertGreaterEqual(second["turn_ms"],0)
        self.assertEqual(self.f.events.count("resume"),1)
        self.assertEqual(self.f.events.count("/completion"),2)
        self.assertEqual(self.f.active,1)
        self.assertEqual(self.c.stop()["release"],"OWNED_JOB_EXIT")
        self.assertEqual(self.f.active,0)

    def test_changed_gguf(self):
        self.turn()
        with self.f.path.open("ab") as out:out.write(b"changed")
        t=self.turn()
        self.assertEqual(t["reason"],"HOLD_SOURCE_CHANGED",t)
        self.assertEqual(t["release"],"OWNED_JOB_EXIT")
        self.assertNotIn("completion",t)
        self.assertEqual(self.f.events.count("/completion"),1)

    def test_ownership_loss(self):
        self.turn()
        with patch.object(a,"listener_is_owned",return_value=False):
            t=self.turn()
        self.assertEqual(t["reason"],"HOLD_LISTENER_OWNER")
        self.assertFalse(self.f.active)
        self.assertEqual(self.f.events.count("/completion"),1)

    def test_headroom_loss(self):
        self.turn()
        self.f.memory["ram"]=1
        self.assertEqual(self.turn()["reason"],"HOLD_LIVE_JOB_HEADROOM")
        self.assertFalse(self.f.active)
        self.assertEqual(self.f.events.count("/completion"),1)

    def test_profile_switch_and_cold(self):
        self.turn()
        self.assertEqual(self.turn(threads=1)["load_kind"],"COLD")
        self.assertEqual(self.turn(persistent=False)["status"],"PILOT_COMPLETION_RELEASE_PASS")
        self.assertEqual(self.f.events.count("resume"),3)
        self.assertFalse(self.f.active)

    def test_expire(self):
        self.c.IDLE_SECONDS=.15
        self.turn()
        self.c.idle_timer.join(2)
        self.assertFalse(self.f.active)
        self.assertEqual(self.c.status()["task"]["release"],"OWNED_JOB_EXIT")

    def test_unconfirmed_exit_blocks_reuse(self):
        self.turn()
        with patch.object(a.SuspendedProcess,"wait",side_effect=OSError):
            self.assertEqual(self.c.stop()["status"],"HOLD_RELEASE_UNCONFIRMED")
        self.assertTrue(self.c.quarantined)
        self.assertNotIn("id",self.c.generate(self.body))

    def test_busy_and_stop_warm(self):
        self.turn()
        ready=threading.Event()
        resume=threading.Event()
        def block(*args):
            ready.set()
            resume.wait(2)
            return {"tokens":[1]}
        with patch.object(a,"local_post",side_effect=block):
            self.c.generate(self.body)
            self.assertTrue(ready.wait(2))
            self.assertNotIn("id",self.c.generate(self.body))
            self.c.stop()
            resume.set()
            self.c.thread.join(3)
        self.assertFalse(self.f.active)
        self.assertEqual(self.f.events.count("/completion"),1)

    def test_explicit_opt_in_and_shutdown(self):
        for v in (1,"true",None):
            self.assertNotIn("id",self.c.generate(dict(self.body,persistent=v)))
        self.turn()
        self.c.close()
        self.assertFalse(self.f.active)
        self.assertFalse(self.c.status()["resident"])

    def test_chat_templated_again_on_warm_stream(self):
        rendered=[]
        def post(port,key,path,body,cancel,job,**kw):
            if path=="/apply-template":
                rendered.append(body["messages"][-1]["content"])
                return {"prompt":"formatted"}
            if path=="/tokenize":
                return {"tokens":[1,len(rendered)]}
            self.assertEqual(body["prompt"],[1,len(rendered)])
            self.assertFalse(body["cache_prompt"])
            kw["emit"](rendered[-1])
            return dict(content=rendered[-1],stop=True,tokens_predicted=1,tokens_evaluated=2)
        with patch.object(a,"cancellable_post",side_effect=post):
            for text in ("one","two"):
                result=self.turn(prompt=text,messages=[dict(role="user",content=text)],stream=True)
                self.assertEqual(result["stream_text"],text,result)
        self.assertEqual(rendered,["one","two"])
        self.assertEqual(self.f.events.count("resume"),1)

    def test_runtime_changed(self):
        self.turn()
        self.f.runtime.write_bytes(b"bad")
        result=self.turn()
        self.assertEqual(result["reason"],"HOLD_SOURCE_CHANGED")
        self.assertEqual(self.f.events.count("/completion"),1)
        self.assertEqual(result["release"],"OWNED_JOB_EXIT")

    def test_default_cold_does_not_retain(self):
        del self.body["persistent"]
        self.assertEqual(self.turn()["status"],"PILOT_COMPLETION_RELEASE_PASS")
        self.assertEqual(self.f.active,0)
