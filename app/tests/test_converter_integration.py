"""B02.2 delta only: real C17/C19 adapters with committed tiny synthetic Brain."""
import contextlib
import http.client
import json
import os
from pathlib import Path
import queue
import re
import signal
import subprocess
import sys
import tempfile
import threading
import unittest

APP = Path(__file__).resolve().parents[1]
BRAIN = APP.parent / "research/mb2-neural/c15/tiny-mixed.bcebrain"
SHA = "233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911"


class Integration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.workspace = Path(tmp.name)
        (self.workspace / "owner.txt").write_text("preserve")

    def args(self, mode, profile="alpha", create=True, sha=SHA):
        cmd = [sys.executable, "-B", str(APP/"launch.py"), "--data", str(self.workspace),
               "--product-mode", mode, "--brain", str(BRAIN), "--brain-sha", sha,
               "--profile", profile, "--budget-mib", "1", "--no-browser"]
        return cmd + (["--create-profile"] if create else [])

    @contextlib.contextmanager
    def server(self, mode, profile="alpha", create=True):
        proc = subprocess.Popen(self.args(mode, profile, create), stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)
        lines = queue.Queue()
        def drain():
            for line in proc.stdout: lines.put(line)
            lines.put(None)
        thread = threading.Thread(target=drain, daemon=True);thread.start()
        log = []
        try:
            while True:
                line = lines.get(timeout=20)
                if line is None: self.fail("launcher failed: " + "".join(log))
                log.append(line)
                m = re.fullmatch(r"BCE READY http://127\.0\.0\.1:(\d+)/\s*", line)
                if m:break
            port = int(m[1])
            def request(path, data=None, token=None, origin=None, raw=None):
                headers = {}
                if token: headers["X-BCE-Session"] = token
                if data is not None or raw is not None:
                    headers.update({"Content-Type":"application/json","Origin":origin or f"http://127.0.0.1:{port}"})
                with contextlib.closing(http.client.HTTPConnection("127.0.0.1", port, timeout=15)) as conn:
                    conn.request("GET" if data is None and raw is None else "POST", path,
                                 raw if raw is not None else (json.dumps(data) if data is not None else None), headers)
                    r=conn.getresponse();return r.status,r.read(),dict(r.getheaders())
            status,page,headers=request("/")
            self.assertEqual(status,200)
            self.assertIn(b"BCE Arena",page)
            self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
            token=re.search(rb'name="bce-session" content="([A-Za-z0-9_-]{43})"',page)[1].decode()
            def call(path, data=None, **kw):
                status,body,_=request(path,data,token=kw.pop("token",token),**kw)
                return status,json.loads(body)
            yield call
        finally:
            if proc.poll() is None:
                if os.name=="nt":proc.terminate()
                else:proc.send_signal(signal.SIGINT)
                try:proc.wait(timeout=10)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
            thread.join(2);proc.stdout.close()

    def test_c17_direct_and_separate_storage(self):
        with self.server("c17") as call:
            code,state=call("/converter-state");self.assertEqual(code,200)
            self.assertEqual(state["mode"],"c17")
            self.assertEqual(call("/converter/validate",{})[0],200)
            code,out=call("/converter/run",{"prompt":"ab","limit":3,"persist":False})
            self.assertEqual(code,200,out)
            self.assertEqual(out["route"],"NEURAL_C17")
            self.assertEqual(out["result"]["selected_ids"],[9,3,5])
            self.assertIsNone(out["truth"])
            self.assertEqual(out["hybrid_cost"]["neural_text_calls"],1)
            self.assertEqual(out["hybrid_cost"]["registry_opens"],0)
            self.assertEqual(call("/converter/activate",{"confirm":True})[0],404)
        self.assertFalse((self.workspace/"arena-v1").exists())
        self.assertFalse((self.workspace/"arena-hybrid-v1").exists())
        self.assertFalse((self.workspace/"arena-c17-v1/alpha/c19-registry.sqlite").exists())
        self.assertEqual((self.workspace/"owner.txt").read_text(),"preserve")

    def test_hybrid_explicit_activation_persistence_restart_and_profile_isolation(self):
        payload={"prompt":"ab","limit":3,"persist":True}
        with self.server("hybrid") as call:
            self.assertEqual(call("/converter/registry",{})[1]["status"],"ACTIVATION_REQUIRED")
            self.assertEqual(call("/converter/run",payload)[1]["route"],"UNKNOWN")
            self.assertEqual(call("/converter/activate",{"confirm":False})[0],400)
            code,out=call("/converter/activate",{"confirm":True});self.assertEqual(code,200,out)
            rev=out["revision"]
            first=call("/converter/run",payload)[1];self.assertEqual(first["observation_state"],"PENDING",first)
            private=call("/converter/run",dict(payload,persist=False))[1]
            self.assertEqual(private["hybrid_cost"]["index_lookups"],0)
            second=call("/converter/run",payload)[1];self.assertEqual(second["observation_state"],"VERIFIED",second)
            third=call("/converter/run",payload)[1];self.assertEqual(third["route"],"EXACT_NEURAL_REUSE",third)
            self.assertEqual(third["hybrid_cost"]["neural_calls_avoided"],1)
            self.assertIsNone(third["truth"])
            self.assertEqual(call("/converter/rollback",{"revision":rev,"confirm":True})[0],200)
        with self.server("hybrid",create=False) as call:
            self.assertEqual(call("/converter/run",payload)[1]["route"],"EXACT_NEURAL_REUSE")
            self.assertEqual(call("/converter/invalidate",{"revision":rev,"confirm":True})[0],200)
            self.assertEqual(call("/converter/run",payload)[1]["route"],"UNKNOWN")
        with self.server("hybrid",profile="beta") as call:
            self.assertEqual(call("/converter/run",payload)[1]["route"],"UNKNOWN")
        self.assertFalse((self.workspace/"arena-v1").exists())
        self.assertFalse((self.workspace/"arena-c17-v1").exists())

    def test_http_and_schema_exclusions(self):
        with self.server("c17") as call:
            self.assertEqual(call("/converter-state",token="bad")[0],403)
            self.assertEqual(call("/converter/run",{},origin="https://invalid.example")[0],403)
            self.assertEqual(call("/converter/run",raw=b'{"prompt":"a","prompt":"b","limit":3,"persist":false}')[0],400)
            for bad in [{"prompt":"a","limit":3,"persist":True},
                        {"prompt":"a","limit":True,"persist":False},
                        {"prompt":"a","limit":3,"persist":False,"path":str(BRAIN)},
                        {"prompt":"a","limit":3,"persist":False,"route":"C19"}]:
                self.assertEqual(call("/converter/run",bad)[0],400)
            for path in ("/state","/converter/restore","/converter/cli","/converter/convert","/query"):
                self.assertEqual(call(path,{} if path!="/state" else None)[0],404)

    def test_unowned_workspace_and_wrong_sha_fail_closed(self):
        root=self.workspace/"arena-c17-v1";root.mkdir()
        (root/"owner.txt").write_text("foreign")
        p=subprocess.run(self.args("c17"),capture_output=True,text=True,timeout=20)
        self.assertEqual(p.returncode,2,p.stdout+p.stderr)
        self.assertEqual((root/"owner.txt").read_text(),"foreign")
        p=subprocess.run(self.args("hybrid",sha="0"*64),capture_output=True,text=True,timeout=20)
        self.assertEqual(p.returncode,2,p.stdout+p.stderr)
        self.assertNotIn("BCE READY",p.stdout)
        self.assertFalse((self.workspace/"arena-hybrid-v1/alpha/c19-registry.sqlite").exists())

if __name__=="__main__":unittest.main(verbosity=2)
