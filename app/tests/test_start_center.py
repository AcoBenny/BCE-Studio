"""New Start Center delta: no historical suite replay, no model inference."""
import io
import os
import queue
import sys
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(APP))
import start_center as center

BRAIN = APP.parent/"research/mb2-neural/c15/tiny-mixed.bcebrain"
SHA = "233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911"


class StartCenter(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = self.root/"workspace"
        self.data.mkdir()
        (self.data/"unrelated.txt").write_text("preserve")
        self.v = dict(mode="Symbolic — reference",workspace=str(self.data),
                      input=str(BRAIN),digest=SHA,profile="alpha",budget="4",
                      target="",create=False)

    def test_explicit_mode_and_trust(self):
        cmd = center.command_for(self.v)
        self.assertIn("--supervised",cmd)
        self.assertEqual(cmd[-2:],["--engine","reference"])
        self.assertNotIn("--brain",cmd)
        self.v.update(mode="Hybrid — Brain",create=True)
        cmd = center.command_for(self.v)
        self.assertIn("--create-profile",cmd)
        self.assertIn(SHA,cmd)
        self.assertNotIn("--engine",cmd)
        self.v["digest"] = ""
        with self.assertRaises(ValueError):
            center.command_for(self.v)

    def test_gguf_destination_and_protected_workspace(self):
        source = self.root/"source.gguf"
        source.write_bytes(b"fixture, never executed")
        target = self.root/"target.bcebrain"
        self.v.update(mode="GGUF — prepare Brain",input=str(source),target=str(target))
        cmd = center.command_for(self.v)
        self.assertEqual(cmd[-6:],["--source",str(source),"--source-sha",SHA,"--target",str(target)])
        self.assertFalse(target.exists())
        self.v["target"] = str(self.data/"target.bcebrain")
        with self.assertRaises(ValueError):
            center.command_for(self.v)
        self.v.update(mode="Symbolic — reference",workspace=str(APP))
        with self.assertRaises(ValueError):
            center.command_for(self.v)

    def test_installed_scope_refused(self):
        with patch.object(center.launch,"packaged_core",APP/"launch.py"):
            with self.assertRaises(ValueError):
                center.command_for(self.v)
            with self.assertRaises(SystemExit) as exc, patch("sys.stderr",io.StringIO()):
                center.launch.main(["--data",str(self.data),"--engine","reference",
                                    "--no-browser","--supervised"])
            self.assertEqual(exc.exception.code,2)

    def service(self, values):
        session = center.Session(center.command_for(values))
        def cleanup():
            session.stop()
            if session.proc.poll() is None:
                # Emergency cleanup only for this disposable test child.
                try:
                    session.proc.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    session.proc.kill()
                    session.proc.wait(timeout=5)
            session.finish()
        self.addCleanup(cleanup)
        until = time.monotonic()+25
        while time.monotonic()<until:
            try:
                event,value = session.events.get(timeout=.25)
            except queue.Empty:
                if session.proc.poll() is not None:
                    self.fail(f"child exited {session.proc.returncode}")
                continue
            self.assertEqual(event,"ready",value)
            self.assertTrue(value.startswith("http://127.0.0.1:"))
            return session
        self.fail("readiness timeout")

    def test_real_symbolic_start_and_graceful_stop(self):
        session = self.service(self.v)
        session.stop()
        self.assertEqual(session.proc.wait(timeout=15),0)
        self.assertEqual((self.data/"unrelated.txt").read_text(),"preserve")
        self.assertFalse((self.data/"arena-v1"/".arena-session").exists())

    @unittest.skipUnless(os.name == "nt", "Windows kernel handles required")
    def test_converter_parent_death_signals_without_stdin(self):
        # Both processes are disposable. Wait until the child has registered
        # its handles, then exit its actual parent without sending stop.
        ready = self.root / "control-ready"
        done = self.root / "control-done"
        child = ("import sys,pathlib; sys.path.insert(0,sys.argv[1]); "
                 "from win_supervision import child_stop; "
                 "s=child_stop(list(map(int,sys.argv[-2:]))); "
                 "pathlib.Path(sys.argv[2]).write_text('ready'); "
                 "pathlib.Path(sys.argv[3]).write_text('stop' if s.wait(10) else 'timeout')")
        parent = ("import sys,pathlib,time,os; sys.path.insert(0,sys.argv[1]); "
                  "from win_supervision import Parent; "
                  "p=Parent(); p.spawn([sys.executable,'-I','-B','-c',sys.argv[4],*sys.argv[1:4]],"
                  "stdout=None,stderr=None); "
                  "r=pathlib.Path(sys.argv[2]); end=time.monotonic()+8; "
                  "exec('while not r.exists() and time.monotonic()<end: time.sleep(.05)'); "
                  "os._exit(0 if r.exists() else 2)")
        subprocess.run([sys.executable,"-I","-B","-c",parent,str(APP),str(ready),str(done),child],
                       check=True,timeout=12)
        until = time.monotonic()+12
        while not done.exists() and time.monotonic()<until:
            time.sleep(.05)
        self.assertEqual(done.read_text(),"stop")

    def test_real_c17_start_no_generation_and_graceful_stop(self):
        self.v.update(mode="C17 — Brain",create=True)
        session = self.service(self.v)
        session.stop()
        self.assertEqual(session.proc.wait(timeout=15),0)
        self.assertTrue((self.data/"arena-c17-v1").is_dir())
        self.assertFalse((self.data/"arena-v1").exists())
        self.assertEqual((self.data/"unrelated.txt").read_text(),"preserve")


if __name__ == "__main__":
    unittest.main()
