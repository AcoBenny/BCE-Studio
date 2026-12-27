"""Focused new Alpha2 feature tests. Native responses and process are fixtures only."""
import http.client
import io
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import alpha_pilot as a
import backend_bridge as bridge
import product_chat as chat
import product_controller as pc
import product_server as ps
import test_alpha_pilot as legacy
from test_model_map import fixture

MESSAGES=[{"role":"system","content":"Be brief."},{"role":"user","content":"One?"},{"role":"assistant","content":"One."},{"role":"user","content":"And two?"}]

class Response(io.BytesIO):
    status=200
    def getheader(self,*_):return "text/event-stream; charset=utf-8"

def events(*rows):
    return Response(b"".join(b"data: "+json.dumps(row).encode()+b"\n\n" for row in rows))

class ChatTests(unittest.TestCase):
    def test_message_order_and_total_bounds(self):
        self.assertEqual(chat.messages(MESSAGES),MESSAGES)
        for value in ([],[MESSAGES[0]],MESSAGES+[MESSAGES[-1]], [{"role":"tool","content":"x"}],
                      [{"role":"user","content":"x"*12001}], [{"role":"user","content":" " }]):
            with self.assertRaises(ValueError):chat.messages(value)

    def test_native_stream_preserves_deltas_and_terminal_metrics(self):
        chunks=[]
        result=chat.stream_completion(events({"content":"ab","stop":False},{"content":"é","stop":False},
             {"content":"","stop":True,"tokens_evaluated":3,"tokens_predicted":2,"stop_type":"eos"}),
             chunks.append,lambda:False,time.monotonic()+2)
        self.assertEqual(chunks,["ab","é"])
        self.assertEqual(a.validate_completion(result)["response"],"abé")

    def test_native_stream_disconnect_cancel_malformed_no_success(self):
        cases=[(events({"content":"part","stop":False}),False,"HOLD_STREAM_INCOMPLETE"),
               (events({"content":"x","stop":False}),True,"HOLD_CANCELLED"),
               (events({"content":"x","stop":"no"}),False,"HOLD_NATIVE_STREAM_CONTRACT"),
               (events({"content":"x"*4097,"stop":False}),False,"HOLD_STREAM_BOUND")]
        for stream,cancelled,reason in cases:
            with self.assertRaisesRegex(ValueError,reason):
                chat.stream_completion(stream,lambda _:None,lambda:cancelled,time.monotonic()+2)

    def flow(self, template=True, arch="llama"):
        f=legacy.AlphaTests();f.setUp();self.addCleanup(f.doCleanups)
        fixture(f.path,arch=arch,fields={"tokenizer.chat_template":(8,"fixture-template")} if template else {})
        f.setup_flow()
        return f

    def test_pilot_templates_and_dispatches_exact_token_ids(self):
        f=self.flow()
        def posts(port,key,path,body,cancel,job,**kw):
            f.events.append(path)
            if path=="/apply-template":
                self.assertEqual(body["messages"],MESSAGES);return {"prompt":"formatted"}
            if path=="/tokenize":
                self.assertTrue(body["parse_special"]);return {"tokens":[1,2,3]}
            self.assertEqual(body["prompt"],[1,2,3]);self.assertTrue(body["stream"])
            kw["emit"]("two")
            return dict(content="two",stop=True,tokens_predicted=1,tokens_evaluated=3)
        seen=[]
        with patch.object(a,"cancellable_post",side_effect=posts):
            r=a.run_pilot("fixture-archive",f.path,f.root,authorize=True,request=a.CompletionRequest(MESSAGES[-1]["content"],"Rapid",8,MESSAGES,True),emit=seen.append)
        self.assertEqual(r["status"],"PILOT_COMPLETION_RELEASE_PASS",r)
        self.assertEqual(seen,["two"])
        self.assertEqual(f.events.count("/completion"),1)

    def test_template_absent_and_overflow_never_dispatch(self):
        f=self.flow(template=False)
        r=a.run_pilot("fixture-archive",f.path,f.root,authorize=True,request=a.CompletionRequest("And two?","Rapid",8,MESSAGES))
        self.assertEqual(r["reason"],"HOLD_MODEL_CHAT_TEMPLATE_MISSING",r)
        self.assertEqual(r["requests_inference"],0)
        fixture(f.path,fields={"tokenizer.chat_template":(8,"fixture-template")})
        def posts(port,key,path,body,**kw):
            if path=="/apply-template":return {"prompt":"formatted"}
            if path=="/tokenize":return {"tokens":list(range(250))}
            self.fail("unexpected completion")
        with patch.object(a,"local_post",side_effect=posts):
            r=a.run_pilot("fixture-archive",f.path,f.root,authorize=True,request=a.CompletionRequest("And two?","Rapid",8,MESSAGES))
        self.assertEqual(r["reason"],"HOLD_PROMPT_TOKEN_BOUND",r)
        self.assertEqual(r["release"],"OWNED_JOB_EXIT")

    def test_unknown_topology_is_opaque_not_structural_or_sharded(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"other.gguf";fixture(p,arch="other")
            with bridge.HeldFile(p,model=True) as source:
                model,scope=a.execution_model(source,product=True)
                self.assertEqual(scope,a.OPAQUE_SCOPE)
                self.assertEqual(model.operators,("owned_native_full_model",))
                with self.assertRaises(ValueError):a.execution_model(source)
                source.has_split_metadata=True
                with self.assertRaisesRegex(ValueError,"HOLD_OPAQUE_MODEL_IDENTITY"):a.execution_model(source,product=True)

    def test_opaque_route_same_guard_and_release(self):
        f=self.flow(arch="other")
        r=a.run_pilot("fixture-archive",f.path,f.root,authorize=True,request=a.CompletionRequest("raw","Rapid",8))
        self.assertEqual(r["status"],"PILOT_COMPLETION_RELEASE_PASS",r)
        self.assertEqual(r["model_map"]["execution_scope"],"OPAQUE_NATIVE_FULL_MODEL")
        self.assertEqual(r["model_map"]["optimization"],"HOLD_NO_OPERATOR_CONTROL")
        self.assertEqual(r["release"],"OWNED_JOB_EXIT")

    def test_actual_loopback_hermes_sse_and_provider_map(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td);model=path/"m.gguf";fixture(model)
            archive=path/"runtime.zip";archive.write_bytes(b"not runtime")
            c=pc.Controller();c.configure(dict(archive=str(archive),work_dir=td,models={"Rapid":str(model)}))
            server=ps.Server(c,token="test",hermes=True)
            th=threading.Thread(target=server.serve_forever);th.start()
            def call(method,url,body=None):
                conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=4)
                try:
                    conn.request(method,url,json.dumps(body) if body is not None else None,{"Authorization":"Bearer test","Content-Type":"application/json"})
                    r=conn.getresponse();return r.status,r.read()
                finally:conn.close()
            try:
                status,body=call("GET","/api/provider");self.assertEqual(status,409)
                self.assertEqual(json.loads(body)["status"],"HOLD_ARCHIVE_DIGEST")
                status,body=call("POST","/api/map",{"role":"Rapid"})
                self.assertEqual(status,200);self.assertIsNone(json.loads(body)["map_sha256"])
                def execute(*args,**kwargs):
                    self.assertEqual(kwargs["request"].messages,MESSAGES)
                    kwargs["emit"]("hello")
                    return dict(status="PILOT_COMPLETION_RELEASE_PASS",release="OWNED_JOB_EXIT",completion=dict(response="hello",tokens_predicted=1,tokens_evaluated=3,finish_reason="stop"))
                with patch.object(c.bridge,"generate",side_effect=execute):
                    status,body=call("POST","/v1/chat/completions",dict(model="Rapid",messages=MESSAGES,stream=True))
                self.assertEqual(status,200)
                self.assertIn(b'"content": "hello"',body);self.assertIn(b"data: [DONE]",body)
                self.assertEqual(c.stop_task("wrong")["status"],"HOLD_TASK_CHANGED")
            finally:
                server.shutdown();th.join(3);server.server_close();c.close()


class ObservationTests(unittest.TestCase):
    def test_exact_scope_digest_release_and_advisory_only(self):
        import product_observations as po
        import local_preflight as export
        import hardware_governor as h
        with tempfile.TemporaryDirectory() as td:
            identity={k:"a"*64 for k in po.SCOPE[:-1]};identity["role"]="Rapid"
            row=dict(identity,schema="BCE-ANN-MEASURED-OBSERVATION-1",origin="MEASURED_NOT_EQUIVALENCE",
                     authority=False,policy_promotion=False,release="OWNED_JOB_EXIT",wall_us=500000,
                     tokens={"tokens_predicted":5})
            for record in (row,row,dict(row,model_sha256="b"*64),dict(row,release="NOT_STARTED")):
                export.export_report(dict(report=record,sha256=h.identity(record)),td)
            Path(td,"bce-ann-preflight-corrupt.json").write_text("{}")
            # Simulate Windows DirEntry.stat lacking file identity: path stat must
            # supply the actual device/inode, while fstat checks the held descriptor.
            from contextlib import nullcontext
            from types import SimpleNamespace
            with po.os.scandir(td) as entries:
                candidates=[SimpleNamespace(name=e.name,path=e.path,
                    stat=lambda size=e.stat(follow_symlinks=False).st_size, **kw:
                        SimpleNamespace(st_mode=0o100600,st_dev=0,st_ino=0,st_size=size))
                    for e in entries]
            with patch.object(po.os,"scandir",return_value=nullcontext(iter(candidates))):
                result=po.baseline(td,identity)
            self.assertEqual(result["count"],1)
            self.assertEqual(result["median_tokens_per_second"],10)
            self.assertFalse(result["authority"])
            self.assertFalse(result["promotion"])

if __name__=="__main__":unittest.main()
