"""Integration tests: real process persistence, synthetic adapter only."""
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import hardware_governor as h
import navigator as n
import policy_memory as pm


class NavigatorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.paths = n.fixture_paths(self.root)
        self.store = self.root / "private"
        self.store.mkdir()

    def nav(self, adapter=None):
        return n.Navigator(self.paths,self.store,adapter)

    def train(self, nav):
        for dev in ("GPU","GPU","CPU","CPU"):
            self.assertEqual(nav.run(mode="manual",role="Rapid",route="Rapid-"+dev)["status"],"SYNTHETIC_COMPLETE")

    def test_initial_auto_declared_baseline(self):
        a = self.nav().run(mode="auto",complexity="simple")
        self.assertEqual(a["route"],"Rapid-GPU")
        self.assertEqual(a["selection_origin"],"DECLARED_BASELINE_INSUFFICIENT_HISTORY")
        self.assertEqual(a["neural_inference"],"NOT_RUN")
        self.assertEqual(a["real_dispatches"],0)
        self.assertTrue(a["revalidated"])

    def test_explicit_manual_overrides_advice(self):
        nav = self.nav()
        self.train(nav)
        a = nav.run(mode="manual",role="Rapid",route="Rapid-GPU")
        self.assertEqual(a["route"],"Rapid-GPU")
        self.assertEqual(a["selection_origin"],"EXPLICIT_MANUAL")

    def test_auto_three_roles(self):
        nav = self.nav()
        for level, role in h.COMPLEXITY.items():
            a = nav.run(mode="auto",complexity=level)
            self.assertEqual(a["status"],"SYNTHETIC_COMPLETE")
            self.assertEqual(a["role"],role)
            self.assertEqual(a["model_sha256"],nav.models[role].source_sha256)

    def test_preview_no_reservation_and_no_observation(self):
        nav = self.nav()
        preview = nav.governor.preview(complexity="simple",workload=nav.workload)
        self.assertEqual(preview["status"],"CANDIDATES_ONLY")
        candidate = preview["candidates"][0]
        self.assertIsNone(candidate["lease"])
        _,_,key = pm.binding(candidate,n.ORIGIN)
        receipt = dict(lease=None,strategy_sha256=key,origin=n.ORIGIN,status="COMPLETE",
                       exact_equivalent=True,metrics=dict(wall_us=1,read_bytes=0,
                       peak_ram_bytes=None,peak_vram_bytes=None))
        with self.assertRaises(ValueError):
            nav.memory.observe(candidate,receipt,nav.adapter.sample())
        self.assertFalse(nav.memory.path.exists())
        a = nav.governor.reserve(mode="manual",role=candidate["role"],route_name=candidate["route"],workload=nav.workload)
        self.assertEqual(a["status"],"RESERVED_PLAN_ONLY")
        self.assertEqual(pm.binding(a,n.ORIGIN)[2],key)
        self.assertEqual(nav.governor.preview(complexity="simple",workload=nav.workload)["status"],"HOLD_RESIDENT_ACTIVE")
        self.assertEqual(nav.governor.release(a["lease"],confirmed_unloaded=True)["status"],"RELEASED_LOGICAL")

    def test_cold_warm_restart_advice(self):
        nav = self.nav()
        self.train(nav)
        cold,warm = nav.advise("simple"),nav.advise("simple")
        self.assertEqual(cold["route"],"Rapid-CPU")
        self.assertEqual(cold["advice"]["tier"],"STORAGE")
        self.assertGreater(cold["advice"]["storage_read_bytes"],0)
        self.assertEqual(warm["advice"]["tier"],"RAM")
        self.assertEqual(warm["advice"]["storage_read_bytes"],0)
        restarted = self.nav()
        a = restarted.advise("simple")
        self.assertEqual(a["advice"]["strategy_sha256"],cold["advice"]["strategy_sha256"])
        self.assertEqual(a["advice"]["tier"],"STORAGE")
        self.assertEqual(restarted.run(mode="auto",complexity="simple")["route"],"Rapid-CPU")

    def test_advice_invalidated_by_new_resource_budget(self):
        class ShrinkCPU(n.SyntheticAdapter):
            blocked = False
            def routes(self, models, workload):
                routes = super().routes(models,workload)
                def cpu_sample():
                    s = self.sample()
                    if self.blocked:
                        s["ram"] = h.GIB
                    return s
                return [replace(r,sample=cpu_sample) if r.device=="CPU" else r for r in routes]
        adapter = ShrinkCPU()
        nav = self.nav(adapter)
        self.train(nav)
        real = nav.advise
        def advise(x):
            found=real(x)
            adapter.blocked=True
            return found
        with patch.object(nav,"advise",side_effect=advise), patch.object(adapter,"execute",wraps=adapter.execute) as execute:
            a = nav.run(mode="auto",complexity="simple")
            self.assertEqual(a["status"],"HOLD_NO_ROUTE")
            self.assertEqual(a["route"],"Rapid-CPU")
            execute.assert_not_called()
        # The GPU route was available, but no fallback was attempted.
        p = nav.governor.reserve(mode="manual",role="Rapid",route_name="Rapid-GPU",workload=nav.workload)
        self.assertEqual(p["status"],"RESERVED_PLAN_ONLY")

    def test_model_changed_after_advice(self):
        nav=self.nav()
        real=nav.advise
        def changed(x):
            a=real(x)
            with self.paths["Rapid"].open("ab") as f:
                f.write(b"x")
            return a
        with patch.object(nav,"advise",side_effect=changed), patch.object(nav.governor,"reserve",wraps=nav.governor.reserve) as reserve:
            self.assertEqual(nav.run(mode="auto",complexity="simple")["status"],"HOLD_MODEL_CHANGED")
            reserve.assert_not_called()

    def test_mismatched_strategy_preview_no_execution(self):
        nav=self.nav()
        real=nav.advise
        def changed(x):
            a=real(x)
            a["candidate"]["planned_moves"]=(("RAM","VRAM",1,1,1),)
            return a
        with patch.object(nav,"advise",side_effect=changed), patch.object(nav.adapter,"execute",wraps=nav.adapter.execute) as execute:
            a=nav.run(mode="auto",complexity="simple")
            self.assertEqual(a["status"],"HOLD_STRATEGY_CHANGED")
            self.assertNotIn("release",a)
            self.assertIsNone(nav.governor._active)
            execute.assert_not_called()

    def test_trace_equivalence_failure_no_learning(self):
        nav=self.nav()
        real=nav.adapter.execute
        def broken(*args):
            a=real(*args)
            a["visited"]=a["visited"][:-1]
            return a
        with patch.object(nav.adapter,"execute",side_effect=broken):
            a=nav.run(mode="manual",role="Rapid",route="Rapid-CPU")
        self.assertEqual(a["status"],"HOLD_SYNTHETIC_EQUIVALENCE")
        self.assertEqual(a["release"],"RELEASED_LOGICAL")
        self.assertFalse(nav.memory.path.exists())
        self.assertEqual(nav.run(mode="manual",role="Rapid",route="Rapid-CPU")["status"],"SYNTHETIC_COMPLETE")

    def test_observation_failure_no_fallback(self):
        nav=self.nav()
        with patch.object(nav.memory,"observe",side_effect=OSError("interruption")) as observe:
            a=nav.run(mode="auto",complexity="simple")
        self.assertEqual(a["status"],"HOLD_SYNTHETIC_OR_OBSERVATION")
        self.assertEqual(a["release"],"RELEASED_LOGICAL")
        self.assertEqual(observe.call_count,1)

    def test_corrupt_memory_holds_auto(self):
        nav=self.nav()
        nav.memory.path.write_bytes(b"corrupt")
        with patch.object(nav.governor,"reserve",wraps=nav.governor.reserve) as reserve:
            self.assertEqual(nav.run(mode="auto",complexity="simple")["status"],"HOLD_POLICY_MEMORY")
            reserve.assert_not_called()

    def test_role_route_mismatch_no_fallback(self):
        a=self.nav().run(mode="manual",role="Complex",route="Rapid-CPU")
        self.assertEqual(a["status"],"HOLD_NO_ROUTE")

    def test_unknown_gpu_budget_cpu_fit_explicit(self):
        class UnknownGpu(n.SyntheticAdapter):
            def sample(self):
                return dict(super().sample(),gpu_scope="UNOBSERVED",vram=None)
        a=self.nav(UnknownGpu()).run(mode="auto",complexity="simple")
        self.assertEqual(a["route"],"Rapid-CPU")
        self.assertEqual(a["selection_origin"],"DECLARED_BASELINE_INSUFFICIENT_HISTORY")

    def test_no_live_backend(self):
        with self.assertRaisesRegex(ValueError,"HOLD_REAL_BACKEND_UNAVAILABLE"):
            self.nav(object())

    def test_actual_process_restart_cli(self):
        def cli(*args):
            p=subprocess.run([sys.executable,"-B",n.__file__,*args,"--synthetic","--store-dir",str(self.store)],
                             capture_output=True,text=True,check=True)
            return json.loads(p.stdout)
        demo=cli("demo")
        self.assertEqual(demo["status"],"SYNTHETIC_DEMO_COMPLETE")
        self.assertEqual(demo["cold"]["tier"],"STORAGE")
        self.assertEqual(demo["warm"]["tier"],"RAM")
        self.assertEqual(demo["reopened"]["tier"],"STORAGE")
        resumed=cli("run","--mode","auto","--complexity","simple")
        self.assertEqual(resumed["route"],"Rapid-CPU")
        self.assertEqual(resumed["selection_origin"],"PERSISTENT_ADVICE")
        self.assertEqual(resumed["advice"]["tier"],"STORAGE")
        self.assertEqual(resumed["trace_sha256"],demo["resumed"]["trace_sha256"])
        self.assertEqual(resumed["real_dispatches"],0)

    def test_demo_requires_empty_store(self):
        nav=self.nav()
        nav.run(mode="auto",complexity="simple")
        raw=nav.memory.path.read_bytes()
        with self.assertRaisesRegex(ValueError,"EMPTY_STORE"):
            n.demo(self.paths,self.store)
        self.assertEqual(nav.memory.path.read_bytes(),raw)

    def test_cli_requires_explicit_synthetic(self):
        r=subprocess.run([sys.executable,"-B",n.__file__,"run","--store-dir",str(self.store)],
                         capture_output=True,text=True)
        self.assertEqual(r.returncode,2)
        self.assertFalse((self.store/"ann-policy.json").exists())


if __name__ == "__main__":
    unittest.main()
