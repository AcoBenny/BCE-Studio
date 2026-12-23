import io
import json
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import os
import threading
import time
import unittest
from unittest.mock import patch
import zipfile

from alpha import telemetry as tm
import arena_service

class Adapter:
    mode="gguf"
    operations={"inspect","convert","run"}
    def call(self, operation, body):
        if operation=="convert":
            raise ValueError("private/path SECRET")
        if operation=="run":
            return {"status":"OK","result":{"text":"PRIVATE OUTPUT"}}
        return {"decoder_status":"UNSUPPORTED_FEATURE","rights_status":"RIGHTS_UNAVAILABLE",
                "reason_codes":["ARCHITECTURE_UNSUPPORTED","PRIVATE REASON"],
                "source_sha256":"PRIVATE HASH","ram_estimate":{"required_ram_bytes":123},
                "receipt":{"prompt":"PRIVATE PROMPT"}}
    def redact(self, receipt): return {}

def upstream(_store,port):
    class Base(BaseHTTPRequestHandler):
        def allowed(self): return True
        def authorized(self): return self.headers.get("X-BCE-Session")=="secret"
        def send(self,data,code=200,typ="application/json"):
            raw=data if isinstance(data,bytes) else json.dumps(data).encode()
            self.send_response(code);self.send_header("Content-Type",typ)
            self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
        def log_message(self,*a): pass
    return HTTPServer(("127.0.0.1",port),Base)

class DiagnosticsTests(unittest.TestCase):
    def test_metric_semantics(self):
        for v in (None,float("nan"),-1,True,"private"):
            self.assertEqual(tm.metric(v),{"status":"UNAVAILABLE","value":None})
        self.assertEqual(tm.metric(0),{"status":"OBSERVED","value":0})
        self.assertEqual(tm.metric(8,"ESTIMATED")["status"],"ESTIMATED")
        self.assertEqual(tm.delta(9,8)["status"],"UNAVAILABLE")

    def test_actual_process_observation(self):
        mon=tm.OperationMonitor("c17","run")
        mon.phase("REQUEST_DECODE");time.sleep(.03);mon.phase("ADAPTER_EXECUTION")
        r=mon.finish("COMPLETED")
        self.assertGreater(r["wall_seconds"]["value"],0)
        self.assertEqual(r["process_cpu_seconds"]["status"],"OBSERVED")
        self.assertGreaterEqual(r["sample_count"],1)
        self.assertEqual(r["observations"]["rss_bytes"]["sampled_max"]["status"],"OBSERVED")
        self.assertEqual(r["process_tree_peak"]["status"],"UNAVAILABLE")
        self.assertEqual([x["name"] for x in r["phases"]],["REQUEST_DECODE","ADAPTER_EXECUTION"])

    def test_no_sampler_available(self):
        def unavailable(*a,**k): raise OSError("private")
        r=tm.OperationMonitor("gguf","inspect",sampler_factory=unavailable).finish("REFUSED")
        self.assertEqual(r["sample_count"],0)
        self.assertEqual(r["observations"]["rss_bytes"]["last"]["status"],"UNAVAILABLE")
        self.assertEqual(r["wall_seconds"]["status"],"OBSERVED")
        self.assertNotIn("private",json.dumps(r).replace("private_bytes",""))

    def test_bounded_history(self):
        h=tm.OperationHistory()
        for i in range(40): h.append({"sequence":i})
        with zipfile.ZipFile(io.BytesIO(h.archive())) as z:
            self.assertEqual(z.namelist(),["diagnostics.json"])
            self.assertIsNone(z.testzip())
            r=json.loads(z.read("diagnostics.json"))
        self.assertEqual(len(r["operations"]),32)
        self.assertEqual(r["operations"][0]["sequence"],8)

    def test_estimates_and_redaction(self):
        r=tm.OperationMonitor("gguf","inspect").finish("COMPLETED",{
            "decoder_status":"UNSUPPORTED_FEATURE","rights_status":"RIGHTS_UNAVAILABLE",
            "reason_codes":["ARCHITECTURE_UNSUPPORTED","SECRET"],
            "receipt":{"resource_plan":{"kv_bytes":123,"path":"SECRET"},"prompt":"SECRET"},
            "ram_estimate":{"required_ram_bytes":456,"available_ram_bytes":999}})
        self.assertEqual(r["outcome"],"ADMISSION_HELD")
        self.assertEqual(r["estimates"]["kv_bytes"],{"status":"ESTIMATED","value":123})
        self.assertEqual(r["reason_codes"],["ARCHITECTURE_UNSUPPORTED"])
        self.assertNotIn("SECRET",json.dumps(r))

class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.h=arena_service.converter_server(Adapter(),0,upstream,b"",b"",b"")
        self.t=threading.Thread(target=self.h.serve_forever,daemon=True);self.t.start()
        self.addCleanup(self.close)
    def close(self):
        self.h.shutdown();self.h.server_close();self.t.join()
    def request(self, path, body=None, auth=True):
        c=http.client.HTTPConnection("127.0.0.1",self.h.server_port,timeout=5)
        headers={"X-BCE-Session":"secret" if auth else "wrong"}
        if body is not None:
            headers.update({"Origin":f"http://127.0.0.1:{self.h.server_port}","Content-Type":"application/json"})
        c.request("GET" if body is None else "POST",path,body,headers)
        r=c.getresponse();raw=r.read();out=(r.status,r.getheader("Content-Type"),raw);c.close();return out
    def test_inspection_success_held_and_export_auth(self):
        status,_,raw=self.request("/converter/inspect",b"{}")
        self.assertEqual(status,200)
        self.assertEqual(json.loads(raw)["operation_diagnostics"]["outcome"],"ADMISSION_HELD")
        self.assertEqual(self.request("/converter-diagnostics",auth=False)[0],403)
        status,typ,raw=self.request("/converter-diagnostics")
        self.assertEqual((status,typ),(200,"application/zip"))
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            data=z.read("diagnostics.json")
            self.assertNotIn(b"PRIVATE",data)
            self.assertNotIn(b"secret",data)
            self.assertEqual(len(json.loads(data)["operations"]),1)
    def test_refused_and_malformed_requests_observed(self):
        for path,body in (("/converter/convert",b"{}"),("/converter/inspect",b"{")):
            status,_,raw=self.request(path,body)
            self.assertEqual(status,400)
            r=json.loads(raw)["operation_diagnostics"]
            self.assertEqual(r["outcome"],"REFUSED")
            self.assertNotIn("SECRET",json.dumps(r))
        self.assertEqual(len(r["phases"]),1)
    def test_unauthorized_not_recorded(self):
        self.assertEqual(self.request("/converter/run",b"{}",False)[0],403)
        _,_,raw=self.request("/converter-diagnostics")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            self.assertEqual(json.loads(z.read("diagnostics.json"))["operations"],[])
    def test_run_output_not_in_diagnostics(self):
        _,_,raw=self.request("/converter/run",b'{"prompt":"PRIVATE PROMPT"}')
        data=json.loads(raw)
        self.assertEqual(data["result"]["text"],"PRIVATE OUTPUT")
        self.assertNotIn("PRIVATE",json.dumps(data["operation_diagnostics"]))

if __name__=="__main__": unittest.main()
