"""Real localhost HTTP transport; explicit no-model original and fixture branches.

Fixture completions are protocol test data, never native inference evidence.
"""
import http.client
import json
import os
from pathlib import Path
import tempfile
import socket
import threading
import time
import unittest
import uuid

import harness_endpoint as e

TOKEN = "fixture_" + "a"*40
REQ = {"model":"Rapid", "messages":[{"role":"user","content":"hello"}]}


class FixtureController:
    """An explicitly synthetic, deterministic transport double."""
    def __init__(self):
        self.lock = threading.RLock()
        self.calls = []
        self.stops = []
        self.statuses = ("Rapid","Mediu","Complex")
        self.finish = threading.Event()
        self.finish.set()
        self.started = threading.Event()
        self.task = None
        self.mode = "PASS"
        self.bad = None

    def status(self):
        return {"roles":{r:{"status":"CONFIGURED_NOT_ADMITTED" if r in self.statuses else "UNAVAILABLE"}
                         for r in e.ROLES}}

    def busy(self):
        with self.lock:
            return self.task is not None and not self.finish.is_set()

    def generate(self, body):
        with self.lock:
            self.calls.append(body)
            if self.mode == "REFUSE":
                return dict(status="HOLD_HOST_RESERVE",real_dispatches=0)
            if self.mode == "UNKNOWN":
                return dict(status="HOLD_UNKNOWN_EFFECT",real_dispatches=None)
            self.task = dict(id=uuid.uuid4().hex,role=body["role"],status="EXECUTION_PENDING",stream_text="")
            self.started.set()
            return dict(self.task)

    def snapshot(self, task):
        with self.lock:
            assert self.task["id"] == task
            if self.finish.is_set():
                status = self.mode
                if status == "PASS":
                    row = dict(self.task,status="PILOT_COMPLETION_RELEASE_PASS",stream_text="actual fixture text",
                        release="OWNED_JOB_EXIT",real_dispatches=1,neural_inference="COMPLETION_OBSERVED",
                        context_tokens=self.calls[-1]["context_tokens"] or 256,
                        completion=dict(response="actual fixture text",tokens_evaluated=5,tokens_predicted=3,finish_reason="stop"))
                    if self.bad:
                        row.update(self.bad)
                    return row
                return dict(self.task,status="HOLD_PILOT",stream_text="",release="OWNED_JOB_EXIT")
            return dict(self.task,stream_text="actual ")

    def stop_task(self, task):
        with self.lock:
            assert self.task["id"] == task
            self.stops.append(task)
            self.mode = "HOLD"
            self.finish.set()
            return {"status":"STOP_REQUESTED","release":"PENDING"}


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.c = FixtureController()
        self.s = e.Server(self.c,TOKEN)
        self.worker = threading.Thread(target=self.s.serve_forever, kwargs={"poll_interval":.02})
        self.worker.start()

    def tearDown(self):
        self.c.finish.set()
        self.s.shutdown()
        self.s.server_close()
        self.worker.join(5)
        self.assertFalse(self.worker.is_alive())

    def request(self, method, path, body=None, headers=None, raw=None):
        h = {"Authorization":"Bearer "+TOKEN}
        if headers is not None:
            h.update(headers)
        if body is not None or raw is not None:
            h["Content-Type"]="application/json"
        data = raw if raw is not None else json.dumps(body).encode() if body is not None else None
        conn = http.client.HTTPConnection("127.0.0.1",self.s.server_port,timeout=5)
        try:
            conn.request(method,path,body=data,headers=h)
            resp=conn.getresponse()
            result=(resp.status,dict(resp.getheaders()),resp.read())
            return result
        finally:
            conn.close()

    def post(self, body, **kwargs):
        return self.request("POST","/v1/chat/completions",body,**kwargs)

    def code(self, reply):
        return json.loads(reply[2])["error"]["code"]

    def wait_stopped(self):
        end=time.monotonic()+3
        while not self.c.stops and time.monotonic()<end:
            time.sleep(.02)
        self.assertEqual(len(self.c.stops),1)

    def test_auth_and_origin(self):
        for headers,wanted in (({"Authorization":"Bearer wrong"},401),({"Host":"evil.local"},403),
                               ({"Origin":"https://evil.local"},403)):
            self.assertEqual(self.post(REQ,headers=headers)[0],wanted)
        self.assertEqual(self.c.calls,[])

    def test_models_and_capabilities(self):
        self.c.statuses=("Rapid","Complex")
        rows=json.loads(self.request("GET","/v1/models")[2])["data"]
        self.assertEqual([x["id"] for x in rows],["Rapid","Complex"])
        self.assertTrue(all(x["admission"]=="CONFIGURED_NOT_ADMITTED" for x in rows))
        caps=json.loads(self.request("GET","/v1/bce/capabilities")[2])
        self.assertEqual(caps["roles"],["Rapid","Complex"])
        self.assertEqual(caps["tools"],"UNSUPPORTED")
        self.assertFalse(caps["native_model_admitted"])
        self.assertEqual(self.c.calls,[])

    def test_each_role_exact_no_conversion_or_gpu(self):
        for role in e.ROLES:
            reply=self.post(dict(REQ,model=role,max_completion_tokens=16,temperature=0,seed=1,n=1))
            self.assertEqual(reply[0],200)
            data=json.loads(reply[2])
            self.assertEqual(data["model"],role)
            self.assertEqual(data["usage"]["total_tokens"],8)
            self.assertEqual(data["choices"][0]["message"]["content"],"actual fixture text")
            call=self.c.calls[-1]
            self.assertEqual(call["role"],role)
            self.assertEqual(call["device"],"CPU")
            self.assertFalse(call["persistent"])
            self.assertEqual(call["context_tokens"],0)
            self.assertTrue(call["authorize"])

    def test_unavailable_no_fallback(self):
        self.c.statuses=("Rapid",)
        self.assertEqual(self.code(self.post(dict(REQ,model="Mediu"))),"HOLD_SELECTED_ROLE_UNAVAILABLE")
        self.assertEqual(self.c.calls,[])

    def test_tools_and_unknown_options_hold(self):
        for field in ("tools","tool_choice","functions","function_call","parallel_tool_calls"):
            self.assertEqual(self.code(self.post(dict(REQ,**{field:[]}))),"HOLD_TOOL_CALLING_UNSUPPORTED")
        for field in ("top_p","device","persistent","response_format","gpu_archive","model_path"):
            self.assertEqual(self.code(self.post(dict(REQ,**{field:1}))),"HOLD_REQUEST_FIELD")
        self.assertEqual(self.c.calls,[])

    def test_bounds_and_conflicting_fields(self):
        for changes in ({"max_tokens":True},{"max_tokens":0},{"max_tokens":129,"context_tokens":256},
                        {"max_tokens":4,"max_completion_tokens":4},{"threads":9},{"context_tokens":1025},
                        {"stream":"true"},{"stream_options":{"include_usage":True}},{"model":"Auto"},
                        {"temperature":0.1},{"seed":True},{"n":2},{"messages":[{"role":"tool","content":"x"}]},
                        {"messages":[{"role":"user","content":"x"*12001}]}):
            self.assertEqual(self.post(dict(REQ,**changes))[0],400,changes)
        self.assertEqual(self.c.calls,[])

    def test_duplicate_json_and_nonfinite(self):
        for raw in (b'{"model":"Rapid","model":"Complex","messages":[]}',
                    b'{"model":"Rapid","messages":[],"temperature":NaN}',
                    b'{"model":"Rapid","messages":[{"role":"user","role":"assistant","content":"x"}]}'):
            self.assertEqual(self.post(None,raw=raw)[0],400)
        self.assertEqual(self.c.calls,[])

    def test_oversized_body_and_route(self):
        self.assertEqual(self.post(None,raw=b"x"*(e.MAX_BODY+1))[0],400)
        self.assertEqual(self.request("POST","/api/config",REQ)[0],404)
        self.assertEqual(self.request("GET","/v1/models?x=1")[0],404)
        self.assertEqual(self.c.calls,[])

    def test_duplicate_header(self):
        conn=http.client.HTTPConnection("127.0.0.1",self.s.server_port,timeout=5)
        try:
            conn.putrequest("GET","/v1/models")
            conn.putheader("Authorization","Bearer "+TOKEN)
            conn.putheader("Authorization","Bearer "+TOKEN)
            conn.endheaders()
            r=conn.getresponse()
            self.assertEqual(r.status,403)
            r.read()
        finally:conn.close()

    def test_stream_real_http_events_and_usage(self):
        status,headers,raw=self.post(dict(REQ,stream=True,stream_options={"include_usage":True}))
        self.assertEqual(status,200)
        self.assertTrue(headers["Content-Type"].startswith("text/event-stream"))
        vals=[x[6:] for x in raw.decode().splitlines() if x.startswith("data: ")]
        self.assertEqual(vals[-1],"[DONE]")
        events=[json.loads(x) for x in vals[:-1]]
        self.assertEqual(events[0]["choices"][0]["delta"],{"role":"assistant"})
        self.assertEqual("".join(x["choices"][0]["delta"].get("content","") for x in events if x["choices"]),"actual fixture text")
        self.assertEqual(events[-2]["choices"][0]["finish_reason"],"stop")
        self.assertEqual(events[-1]["usage"]["completion_tokens"],3)

    def test_stream_nonconfirmed_release_no_done(self):
        self.c.bad={"release":"HOLD_RELEASE_UNCONFIRMED"}
        raw=self.post(dict(REQ,stream=True))[2]
        self.assertIn(b"HOLD_COMPLETION_CUSTODY",raw)
        self.assertNotIn(b"[DONE]",raw)
        self.assertTrue(self.s.blocked)

    def test_stream_mismatch_no_done(self):
        self.c.bad={"stream_text":"different"}
        raw=self.post(dict(REQ,stream=True))[2]
        self.assertIn(b"HOLD_STREAM_COMPLETION",raw)
        self.assertNotIn(b"[DONE]",raw)

    def test_backend_refusal_and_unknown_effect(self):
        self.c.mode="REFUSE"
        self.assertEqual(self.code(self.post(REQ)),"HOLD_HOST_RESERVE")
        self.c.mode="UNKNOWN"
        self.assertEqual(self.code(self.post(REQ)),"HOLD_DISPATCH_UNKNOWN")
        self.assertEqual(self.code(self.post(REQ)),"HOLD_GATEWAY_UNKNOWN")
        self.assertEqual(len(self.c.calls),2)

    def test_premature_terminal_counter_refusal(self):
        self.c.bad={"context_tokens":0}
        self.assertEqual(self.code(self.post(REQ)),"HOLD_CONTEXT_BINDING")
        self.assertTrue(self.s.blocked)

    def test_request_id_reuse(self):
        rid=uuid.uuid4().hex
        self.assertEqual(self.post(REQ,headers={"X-BCE-Request-ID":rid})[0],200)
        self.assertEqual(self.code(self.post(REQ,headers={"X-BCE-Request-ID":rid})),"HOLD_REQUEST_ID_REUSE_OR_CAPACITY")
        self.assertEqual(len(self.c.calls),1)

    def test_explicit_cancellation_matching_id_and_busy(self):
        rid=uuid.uuid4().hex
        self.c.finish.clear()
        responses=[]
        worker=threading.Thread(target=lambda:responses.append(self.post(REQ,headers={"X-BCE-Request-ID":rid})))
        worker.start()
        self.assertTrue(self.c.started.wait(2))
        try:
            self.assertEqual(self.code(self.request("POST","/v1/bce/cancel",{"request_id":uuid.uuid4().hex})),"HOLD_REQUEST_NOT_ACTIVE")
            self.assertEqual(self.code(self.post(REQ)),"HOLD_CONTROLLER_OCCUPIED")
            self.assertEqual(self.request("POST","/v1/bce/cancel",{"request_id":rid})[0],202)
            worker.join(3)
            self.assertFalse(worker.is_alive())
            self.assertEqual(self.code(responses[0]),"HOLD_CANCELLED")
            self.assertEqual(len(self.c.stops),1)
            self.assertEqual(self.request("POST","/v1/bce/cancel",{"request_id":rid})[0],409)
        finally:
            self.c.finish.set()
            worker.join(3)

    def disconnected(self, stream):
        self.c.finish.clear()
        conn=http.client.HTTPConnection("127.0.0.1",self.s.server_port,timeout=3)
        conn.request("POST","/v1/chat/completions",body=json.dumps(dict(REQ,stream=stream)),
            headers={"Authorization":"Bearer "+TOKEN,"Content-Type":"application/json"})
        self.assertTrue(self.c.started.wait(2))
        try:
            if stream:
                response=conn.getresponse()
                self.assertEqual(response.status,200)
                self.assertIn(b"assistant",response.readline())
                response.close()
            # Ensure full close even when HTTPResponse temporarily owns socket.
            if conn.sock is not None:
                conn.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        finally:
            conn.close()
        self.wait_stopped()

    def test_stream_disconnect(self):
        self.disconnected(True)

    def test_nonstream_disconnect(self):
        self.disconnected(False)


class OriginalNoModel(unittest.TestCase):
    def test_real_original_controller_http_no_model(self):
        controller=e.Controller()
        server=e.Server(controller,TOKEN)
        worker=threading.Thread(target=server.serve_forever,kwargs={"poll_interval":.02})
        worker.start()
        try:
            conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=3)
            conn.request("GET","/v1/models",headers={"Authorization":"Bearer "+TOKEN})
            response=conn.getresponse()
            self.assertEqual(json.loads(response.read())["data"],[])
            conn.close()
            conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=3)
            conn.request("POST","/v1/chat/completions",json.dumps(REQ),
                         {"Authorization":"Bearer "+TOKEN,"Content-Type":"application/json"})
            response=conn.getresponse()
            self.assertEqual(response.status,409)
            self.assertEqual(json.loads(response.read())["error"]["code"],"HOLD_SELECTED_ROLE_UNAVAILABLE")
            conn.close()
            self.assertIsNone(controller.task)
            self.assertFalse(controller.busy())
            print("G166R_ORIGINAL_NO_MODEL=PASS dispatches=0",flush=True)
        finally:
            server.shutdown()
            server.server_close()
            worker.join(5)
            controller.close()

    @unittest.skipUnless(os.name=="nt","Real Windows admission refusal only")
    def test_real_original_invalid_runtime_refused(self):
        # Intentionally invalid local test bytes, never downloaded weights.
        # The legacy test-only workspace=None path lets us reach the exact
        # original archive verification gate; the production launcher validates
        # configured archives even earlier.
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            directory=Path(tmp).resolve()
            archive=directory/"bad.zip"
            model=directory/"bad.gguf"
            archive.write_bytes(b"not the pinned CPU archive")
            model.write_bytes(b"not a trained model")
            controller=e.Controller()
            config=controller.configure(dict(archive=str(archive),models={"Rapid":str(model)},
                                               work_dir=str(directory),policy_dir=""),persist=False)
            self.assertIn("roles",config)
            server=e.Server(controller,TOKEN)
            worker=threading.Thread(target=server.serve_forever,kwargs={"poll_interval":.02})
            worker.start()
            try:
                conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=15)
                conn.request("POST","/v1/chat/completions",json.dumps(REQ),
                             {"Authorization":"Bearer "+TOKEN,"Content-Type":"application/json"})
                response=conn.getresponse()
                self.assertEqual(response.status,409)
                self.assertEqual(json.loads(response.read())["error"]["code"],"HOLD_PILOT")
                conn.close()
                t=controller.task
                self.assertEqual(t["reason"],"HOLD_ARCHIVE_DIGEST")
                self.assertEqual(t["real_dispatches"],0)
                self.assertEqual(t["release"],"NOT_STARTED")
                self.assertIsNone(t.get("completion"))
                self.assertFalse(controller.busy())
                self.assertFalse(controller.quarantined)
                print("G166R_ORIGINAL_ARCHIVE_REFUSAL=PASS dispatches=0",flush=True)
            finally:
                server.shutdown()
                server.server_close()
                worker.join(5)
                controller.close()


if __name__ == "__main__":
    unittest.main()
