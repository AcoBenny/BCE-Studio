"""B02.3 delta only: real GGUF inspection/rights + HTTP, conversion dispatch spies.

No model download, container build, actual conversion, or prior test replay.
"""
from contextlib import contextmanager, closing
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
from unittest.mock import patch

APP = Path(__file__).resolve().parents[1]
REPO = APP.parent
sys.path[:0] = [str(APP), str(REPO/"research/mb2-neural/c25"),
                str(REPO/"research/bce-executable-memory/BCE-FCR015")]
import arena_converter as ac
import studio_product as sp
from operation_report import redact

BRAIN = REPO/"research/mb2-neural/c15/tiny-mixed.bcebrain"
SOURCE = sp.rights.FIXTURE_SOURCE
RESULT_SHA = "1"*64


class GGUFIntegration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.workspace = root/"workspace"; self.workspace.mkdir()
        (self.workspace/"keep").write_text("owner data")
        self.source = root/"tiny.gguf"
        self.assertEqual(sp.fixture_source(BRAIN, self.source), SOURCE)
        self.target = root/"out.bcebrain"

    @contextmanager
    def adapter(self, create=True):
        target = ac.selected_target(self.workspace,self.source,self.target)
        with ac.session(self.workspace,"gguf","alpha",create,1,sp,self.source,SOURCE) as p:
            yield ac.ConversionAdapter(sp,p,self.source,SOURCE,target,redact)

    def grant(self, a):
        i=a.call("inspect",{})
        self.assertEqual(i["rights_status"],"RIGHTS_CONFIRMATION_REQUIRED")
        return a.call("confirm-rights",{"inspection":i["inspection"],
              "evidence":i["rights_evidence_digest"],"attestation":sp.rights.ATTESTATION})

    def payload(self, i):
        return {"inspection":i["inspection"],"grant":i["rights_grant_id"],"confirm":True}

    def result(self, i):
        return {"status":"CONTAINER_PASS","sha256":RESULT_SHA,
                "validation":{"status":"DECODER_SCHEMA_PASS","sha256":RESULT_SHA,"source_sha256":SOURCE,"plan_id":i["plan_id"]}}

    def test_real_inspection_rights_restart_and_revocation(self):
        with self.adapter() as a:
            i=a.call("inspect",{})
            self.assertEqual(i["sha256"],SOURCE)
            self.assertEqual(i["decoder_status"],"SCHEMA_PASS")
            with self.assertRaises(ValueError):
                a.call("confirm-rights",{"inspection":i["inspection"],"evidence":"0"*64,
                                        "attestation":sp.rights.ATTESTATION})
            g=self.grant(a)
            self.assertEqual(g["rights_status"],"LOCAL_RIGHTS_CONFIRMED")
            self.assertFalse(self.target.exists())
        with self.adapter(False) as a:
            i=a.call("inspect",{})
            self.assertEqual(i["rights_grant_id"],g["rights_grant_id"])
            r=a.call("revoke-rights",{"inspection":i["inspection"],"confirm":True})
            self.assertEqual(r["rights_status"],"RIGHTS_CONFIRMATION_REQUIRED")
            with self.assertRaises(ValueError):a.call("convert",self.payload(g))
        self.assertFalse((self.workspace/"arena-v1").exists())
        self.assertFalse((self.workspace/"arena-hybrid-v1").exists())
        self.assertEqual((self.workspace/"keep").read_text(),"owner data")

    def test_bound_new_resume_recover_dispatch_no_build(self):
        with self.adapter() as a:
            with patch.object(sp,"convert") as convert:
                with self.assertRaises(ValueError):a.call("convert",{})
                convert.assert_not_called()
            g=self.grant(a);payload=self.payload(g)
            with patch.object(sp,"convert",return_value=self.result(g)) as convert:
                out=a.call("convert",payload)
                self.assertEqual(out["brain_sha256"],RESULT_SHA)
                convert.assert_called_once_with(a.profile,self.source,self.target,SOURCE,
                    resume_only=False,expected_profile=sp.key(a.profile.config()),expected_rights=g["rights_grant_id"])
            self.assertFalse(self.target.exists())  # spy, not a build
            wrong=self.result(g);wrong["validation"]["sha256"]="2"*64
            with patch.object(sp,"convert",return_value=wrong):
                with self.assertRaises(ValueError):a.call("convert",payload)
            self.assertIsNone(a.state()["handoff"])
            stage=Path(str(self.target)+".c14-work");stage.mkdir()
            (stage/"data").write_bytes(b"synthetic dispatch only")
            (stage/"journal.json").write_bytes(b"{}")
            with patch.object(sp,"convert",return_value=self.result(g)) as convert:
                with self.assertRaises(ValueError):a.call("convert",payload)
                convert.assert_not_called()
                a.call("resume",payload)
                self.assertTrue(convert.call_args.kwargs["resume_only"])
            # Simulate the published dual-link shape; recovery spy only.
            os.link(stage/"data",self.target)
            with patch.object(sp,"recover",return_value=dict(self.result(g),status="RECOVERED_PUBLISHED")) as recover:
                out=a.call("recover",payload)
                self.assertEqual(out["brain_sha256"],RESULT_SHA)
                recover.assert_called_once_with(a.profile,self.source,self.target,SOURCE,
                    expected_profile=sp.key(a.profile.config()),expected_rights=g["rights_grant_id"])
            self.assertTrue((stage/"data").exists())

    def test_protected_paths_unknown_stage_and_unbound_source(self):
        with self.assertRaises(ValueError):
            ac.selected_target(self.workspace,self.source,self.workspace/"bad.bcebrain")
        with self.assertRaises(ValueError):
            ac.selected_target(self.workspace,self.source,APP/"bad.bcebrain")
        with self.adapter() as a:
            g=self.grant(a);payload=self.payload(g)
            stage=Path(str(self.target)+".c14-work");stage.mkdir()
            (stage/"owner.txt").write_text("preserve")
            with patch.object(sp,"convert") as convert:
                for op in ("convert","resume"):
                    with self.assertRaises(ValueError):a.call(op,payload)
                convert.assert_not_called()
            self.assertEqual((stage/"owner.txt").read_text(),"preserve")
            a.expected="0"*64
            with self.assertRaises(ValueError):a.call("inspect",{})
            self.assertIsNone(a.inspected)

    def test_http_selected_source_admission(self):
        cmd=[sys.executable,"-B",str(APP/"launch.py"),"--data",str(self.workspace),
             "--product-mode","gguf","--source",str(self.source),"--source-sha",SOURCE,
             "--target",str(self.target),"--profile","alpha","--create-profile","--budget-mib","1","--no-browser"]
        proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        lines=queue.Queue()
        def drain():
            for line in proc.stdout:lines.put(line)
            lines.put(None)
        thread=threading.Thread(target=drain,daemon=True);thread.start()
        log=[]
        try:
            while True:
                line=lines.get(timeout=20)
                if line is None:self.fail("launcher failed: "+"".join(log))
                log.append(line)
                m=re.fullmatch(r"BCE READY http://127\.0\.0\.1:(\d+)/\s*",line)
                if m:break
            port=int(m[1]);token=None
            def request(path,data=None,authorized=True):
                headers={}
                if authorized and token:headers["X-BCE-Session"]=token
                if data is not None:headers.update({"Content-Type":"application/json","Origin":f"http://127.0.0.1:{port}"})
                with closing(http.client.HTTPConnection("127.0.0.1",port,timeout=15)) as conn:
                    conn.request("GET" if data is None else "POST",path,
                                 json.dumps(data) if data is not None else None,headers)
                    r=conn.getresponse();return r.status,r.read()
            status,page=request("/");self.assertEqual(status,200)
            self.assertIn(b"Prepare a Brain from GGUF",page)
            token=re.search(rb'name="bce-session" content="([A-Za-z0-9_-]{43})"',page)[1].decode()
            code,raw=request("/converter-state");self.assertEqual(code,200)
            self.assertEqual(json.loads(raw)["mode"],"gguf")
            self.assertEqual(request("/converter/inspect",{},False)[0],403)
            self.assertEqual(request("/converter/inspect",{"source":str(self.source)})[0],400)
            self.assertEqual(request("/converter/run",{})[0],404)
            self.assertEqual(request("/converter/restore",{})[0],404)
            code,raw=request("/converter/inspect",{});self.assertEqual(code,200,raw)
            i=json.loads(raw);self.assertEqual(i["sha256"],SOURCE)
            self.assertEqual(request("/converter/convert",{"inspection":i["inspection"],"confirm":True,"grant":"0"*64})[0],400)
            code,raw=request("/converter/confirm-rights",{"inspection":i["inspection"],
                  "evidence":i["rights_evidence_digest"],"attestation":sp.rights.ATTESTATION})
            self.assertEqual(code,200,raw);g=json.loads(raw)
            self.assertEqual(g["rights_status"],"LOCAL_RIGHTS_CONFIRMED")
            self.assertEqual(request("/converter/convert",dict(self.payload(g),target=str(self.target)))[0],400)
            self.assertEqual(request("/converter/revoke-rights",{"inspection":g["inspection"],"confirm":True})[0],200)
            self.assertFalse(self.target.exists())
        finally:
            if proc.poll() is None:
                if os.name=="nt":proc.terminate()
                else:proc.send_signal(signal.SIGINT)
                try:proc.wait(timeout=10)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
            thread.join(2);proc.stdout.close()

if __name__=="__main__":unittest.main(verbosity=2)
