"""Contract tests with synthetic receipts only. No ANN dispatch, model or archive."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
from threading import Thread
import unittest
from unittest.mock import patch

import atlas_dynamic as D


class DynamicTests(unittest.TestCase):
    def setUp(self):
        self.b = D.Binding("1"*64, "2"*64, D.SERVER, "3"*64, "4"*64)
        self.a = dict(status="VERIFIED_STRUCTURAL_ONLY", runtime_status="NOT_ADMITTED",
                      source_sha256=self.b.model_sha256, map_sha256=self.b.map_sha256,
                      architecture="llama", tensor_count=12, macro_count=3)
        self.m = dict(private_bytes=90, working_set_bytes=70, peak_working_set_bytes=80,
                      peak_process_commit_bytes=95, peak_job_commit_bytes=100,
                      job_limit_bytes=128, active_processes=1)
        self.r = dict(vars(self.b), schema="BCE-ANN-ALPHA-PILOT-1",
            provider=D.PROVIDER, origin="LOCAL_OWNER_PRODUCT", phase="FINISHED",
            status="PILOT_COMPLETION_RELEASE_PASS", release="OWNED_JOB_EXIT",
            neural_inference="COMPLETION_OBSERVED", process_witness="PROCESS_IMAGE_FILE_MATCH",
            resource_scope="ENFORCED_OS_JOB_CAP_NOT_ENGINE_ALLOCATOR",
            authority=False, requests_inference=1, real_dispatches=1, policy_writes=0,
            model_downloads=0, context_tokens=256, max_tokens=4, cap_bytes=128,
            model_map=dict(map_sha256=self.b.map_sha256, architecture="llama",
                           topology_status="STRUCTURAL_TEMPLATE", execution_scope="STRUCTURAL_FULL_MODEL",
                           tensor_count=12, macro_nodes=3),
            memory=self.m, completion=dict(tokens_predicted=2,tokens_evaluated=3,
                response="SECRET_RESPONSE", reasoning_summary="SECRET_REASONING"),
            wall_us=1000, load_ms=0, diagnostics=dict(budget=dict(
                context_tokens=256, backend=D.PROVIDER,
                estimate_kind="FULL_CONTEXT_F16_ENVELOPE", estimated_kv_bytes=12345)))
        self.c = D._Collector()
        self.c.phase("VERIFYING")
        self.c.activity({"step":"MODEL_SHA256","bytes_done":10,"bytes_total":10,"path":"SECRET_PATH"})
        self.c.activity({"process":self.m, "prompt":"SECRET_PROMPT"})

    def project(self, **kw):
        if self.c.closed and "collector" not in kw:
            self.c = D._Collector()
        return D._project(kw.get("binding",self.b), kw.get("atlas",self.a),
                          kw.get("receipt",self.r), kw.get("collector",self.c),
                          verified=kw.get("verified",True))

    def held(self, result):
        self.assertTrue(result["status"].startswith("HOLD"))
        self.assertEqual(result["observations"],{})
        self.assertEqual(result["estimates"],{})
        self.assertEqual(result["real_trace"],"NOT_RUN")
        self.assertFalse(result["authority"])

    def test_exact_pins(self):
        root=Path(D.__file__).resolve().parents[3]
        for path, digest in D.SOURCE_PINS.items():
            with self.subTest(path=path):
                self.assertEqual(hashlib.sha256((root/path).read_bytes()).hexdigest(),digest)

    def test_not_authorized(self):
        self.assertEqual(D.run_local_cpu(self.b,None,None,None)["status"],"NOT_RUN_NOT_AUTHORIZED")

    def test_no_windows(self):
        with patch.object(D.platform,"system",return_value="Linux"):
            self.assertEqual(D.run_local_cpu(self.b,None,None,None,authorize=True)["status"],
                             "NOT_RUN_WINDOWS_X64_REQUIRED")

    def test_no_inputs(self):
        with patch.object(D.platform,"system",return_value="Windows"), patch.object(D.platform,"machine",return_value="AMD64"):
            self.assertEqual(D.run_local_cpu(self.b,"absent.zip","absent.gguf",".",authorize=True)["status"],
                             "NOT_RUN_EXISTING_LOCAL_INPUTS_REQUIRED")

    def test_pair_required(self):
        for name in ("model_sha256","map_sha256","hardware_sha256","volume_sha256"):
            with self.subTest(name=name):
                self.assertFalse(replace(self.b,**{name:"?"}).valid())
                self.held(self.project(binding=replace(self.b,**{name:"?"})))

    def test_wrong_role_runtime(self):
        self.assertFalse(replace(self.b, role="Deep").valid())
        self.assertFalse(replace(self.b, runtime_sha256="5"*64).valid())

    def test_scoped_projection(self):
        r=self.project()
        self.assertEqual(r["status"],"PASS_SCOPED")
        self.assertEqual(r["observations"]["tokens_predicted"],2)
        self.assertEqual(r["observations"]["os_process_job_memory"],self.m)
        self.assertEqual(r["estimates"]["kv_cache_bytes"]["bytes"],12345)
        self.assertEqual(r["real_trace"],"NOT_RUN")
        self.assertEqual(r["real_dispatches"],0)
        self.assertEqual(r["evidence_class"],"SYNTHETIC_CONTRACT_ONLY")
        self.assertEqual(r["release"],"NOT_STARTED")
        self.assertFalse(r["authority"])

    def test_identity_mismatches(self):
        for k in vars(self.b):
            with self.subTest(k=k):
                self.held(self.project(receipt=dict(self.r,**{k:"wrong"})))

    def test_status_release_provenance(self):
        for k,v in (("schema","wrong"),("provider","VULKAN"),("origin","REMOTE"),
                    ("phase","RESIDENT"),("status","SESSION_COMPLETION_RESIDENT"),
                    ("release","HOLD_RELEASE_UNCONFIRMED"),("process_witness","UNKNOWN"),
                    ("resource_scope","ALLOCATOR"),("neural_inference","ATTEMPTED"),
                    ("authority",True),("requests_inference",True),("real_dispatches",None),
                    ("policy_writes",1),("model_downloads",1),("context_tokens",512),("max_tokens",5)):
            with self.subTest(k=k):
                self.held(self.project(receipt=dict(self.r,**{k:v})))

    def test_atlas_header_or_mutation_hold(self):
        self.held(self.project(atlas=dict(self.a,status="HEADER_ONLY")))
        self.held(self.project(atlas=dict(self.a,source_sha256="a"*64)))
        self.held(self.project(verified=False))

    def test_map_summary(self):
        for k,v in (("tensor_count",True),("macro_nodes",4),("map_sha256","bad"),
                    ("architecture","unknown"),("topology_status","OPAQUE"),
                    ("execution_scope","OPAQUE_NATIVE_FULL_MODEL")):
            with self.subTest(k=k):
                self.held(self.project(receipt=dict(self.r,model_map=dict(self.r["model_map"],**{k:v}))))

    def test_no_guessed_metrics(self):
        r=self.project(receipt=dict(self.r,diagnostics={"budget":dict(
            estimated_kv_bytes=99, estimate_kind="LEGACY_UNKNOWN_GEOMETRY")}))
        self.assertEqual(r["estimates"],{})
        self.assertEqual(r["capabilities"]["kv_cache_actual"],"OPAQUE")
        self.assertEqual(r["capabilities"]["process_vram"],"OPAQUE")
        self.assertEqual(r["capabilities"]["operators"],"UNSUPPORTED")
        self.assertEqual(r["capabilities"]["transfers"],"UNSUPPORTED")

    def test_wrong_estimate_binding(self):
        b=self.r["diagnostics"]["budget"]
        for k,v in (("context_tokens",512),("backend","GPU"),("estimated_kv_bytes",True)):
            r=self.project(receipt=dict(self.r,diagnostics={"budget":dict(b,**{k:v})}))
            self.assertEqual(r["estimates"],{})

    def test_missing_and_invalid_counters_hold(self):
        for field in ("tokens_predicted","tokens_evaluated"):
            for value in (None,True,-1,0,999):
                self.held(self.project(receipt=dict(self.r,completion=dict(self.r["completion"],**{field:value}))))
        self.held(self.project(receipt=dict(self.r,wall_us=None)))
        self.held(self.project(receipt=dict(self.r,load_ms=-1)))

    def test_memory_boundary(self):
        for k,v in (("private_bytes",129),("active_processes",2),("job_limit_bytes",127),
                    ("peak_job_commit_bytes",129),("working_set_bytes",81),("private_bytes",True)):
            self.held(self.project(receipt=dict(self.r,memory=dict(self.m,**{k:v}))))

    def test_wrong_sample_cap_dropped(self):
        self.c.activity({"process":dict(self.m,job_limit_bytes=129)})
        r=self.project()
        self.assertEqual(r["status"],"PASS_SCOPED_PARTIAL")
        self.assertEqual(r["callback_invalid"],1)

    def test_privacy(self):
        self.c.activity({"gpu_os":[{"name":"SECRET_GPU","vram_free":999}]})
        self.c.activity({"step":"SECRET_UNKNOWN","diagnostics":{"password":"SECRET"}})
        self.assertNotIn("SECRET",json.dumps(self.project()))

    def test_session_unique_and_closed(self):
        other=D._Collector()
        r=self.project()
        self.assertNotEqual(other.session,r["session"])
        self.assertEqual(r["session"],self.c.session)
        self.assertEqual(r["capabilities"]["native_session_id"],"UNSUPPORTED")
        size=len(self.c.events)
        self.c.phase("FINISHED")
        self.assertEqual(len(self.c.events),size)

    def test_session_replay_hold(self):
        self.assertEqual(self.project()["status"],"PASS_SCOPED")
        r=self.project(collector=self.c)
        self.assertEqual(r["status"],"HOLD_SESSION_REUSE")
        self.held(r)

    def test_callback_cap_concurrency(self):
        c=D._Collector()
        def f():
            for _ in range(200): c.phase("LOADING")
        ts=[Thread(target=f) for _ in range(4)]
        for t in ts: t.start()
        for t in ts: t.join()
        r=self.project(collector=c)
        self.assertEqual(r["status"],"PASS_SCOPED_PARTIAL")
        self.assertEqual(len(r["observations"]["callbacks"]),D.MAX_EVENTS)
        self.assertEqual(r["callback_dropped"],800-D.MAX_EVENTS)

    def test_time_cap(self):
        self.c.start-=D.MAX_NS+100
        self.c.phase("LOADING")
        self.assertEqual(self.project()["callback_dropped"],1)

    def test_malformed_callbacks(self):
        for e in ({}, {"step":[]}, {"step":"MODEL_SHA256","bytes_done":3,"bytes_total":2},
                  {"step":"ENGINE_SHA256","bytes_done":True,"bytes_total":2},
                  {"process":{}},None):
            self.c.activity(e)
        self.c.phase([])
        self.assertEqual(self.project()["callback_invalid"],7)

    def test_attempt_unknown_not_zero_or_success(self):
        r=D._empty("HOLD_INVOCATION",attempted=True)
        self.assertIsNone(r["real_dispatches"])
        self.assertEqual(r["real_trace"],"HOLD")
        self.assertEqual(r["release"],"UNVERIFIED")
        self.assertEqual(r["observations"],{})

    def test_overhead_evidence_separate(self):
        r=D.overhead()
        self.assertEqual(r["real_backend_overhead"],"NOT_RUN")
        self.assertEqual(r["real_trace"],"NOT_RUN")
        for count in (D.MAX_EVENTS,2048):
            p=r["profiles"][str(count)]
            self.assertEqual(len(p["repeats"]),5)
            for s in p["repeats"]:
                self.assertEqual(s["delta_ns"],s["instrumented_ns"]-s["baseline_ns"])
                self.assertEqual(s["dropped"],count-D.MAX_EVENTS)


if __name__=="__main__":
    unittest.main()
