"""Focused admission/held-source and synthetic lifecycle tests, no model execution."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import backend_bridge as b
import hardware_governor as h
import navigator as n
from cognitive_frames import canonical


class BridgeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.paths = n.fixture_paths(self.root)
        self.store = self.root/"private"
        self.store.mkdir()
        self.runtime = self.root/"runtime.json"
        self.runtime.write_bytes(canonical(["ANN-SYNTHETIC-V1"]))

    def bridge(self, adapter=None, **kw):
        return b.LocalBridge(self.paths,self.store,self.runtime,n.RT,provider=b.SYNTHETIC,
                             adapter=adapter,**kw)

    def prepare(self, bridge):
        return bridge.prepare(mode="manual",role="Rapid",route="Rapid-GPU")

    def loaded(self, bridge):
        self.assertEqual(self.prepare(bridge)["status"],"RESERVED_SIMULATED")
        self.addCleanup(lambda: bridge.stack.close() if bridge.stack else None)
        self.assertEqual(bridge.load()["status"],"LOADED_SIMULATED")

    def test_metadata_probe(self):
        a=b.metadata_probe(self.paths["Rapid"])
        self.assertEqual(a["fingerprint_status"],"HEADER_ONLY")
        self.assertIsNone(a["source_sha256"])
        c=b.metadata_probe(self.paths["Rapid"],True)
        self.assertEqual(c["source_sha256"],n.mm.build_map(self.paths["Rapid"])["source_sha256"])
        self.assertEqual(c["backend_admission"],"NOT_ADMITTED")

    def test_runtime_metadata_probe(self):
        r=b.runtime_probe(self.runtime,n.RT,"LOCAL_GGUF")
        self.assertEqual(r["status"],"METADATA_RUNTIME_MATCH")
        self.assertEqual(r["provider_status"],"HOLD_PROVIDER_NOT_QUALIFIED")
        self.assertEqual(r["backend_admission"],"NOT_ADMITTED")
        with self.assertRaisesRegex(ValueError,"HOLD_RUNTIME_IDENTITY"):
            b.runtime_probe(self.runtime,"0"*64,"LOCAL_GGUF")

    def test_held_map_matches_existing(self):
        with b.HeldFile(self.paths["Rapid"],model=True) as f:
            self.assertEqual(f.model_map,n.mm.build_map(self.paths["Rapid"]))
            f.check(full=True)
            self.assertFalse(f.stream.closed)
        self.assertTrue(f.stream.closed)

    def test_symlink_refused(self):
        path=self.root/"link"
        try:
            path.symlink_to(self.paths["Rapid"])
        except (OSError,NotImplementedError):
            self.skipTest("symlink unavailable")
        with self.assertRaises((ValueError,OSError)):
            with b.HeldFile(path,model=True):
                pass

    def test_lifecycle_and_second_model(self):
        bridge=self.bridge()
        self.loaded(bridge)
        self.assertFalse(bridge.source.stream.closed)
        self.assertFalse(bridge.runtime.stream.closed)
        self.assertEqual(bridge.prepare(mode="manual",role="Mediu",route="Mediu-CPU")["status"],"HOLD_BRIDGE_OCCUPIED")
        self.assertEqual(bridge.generate()["status"],"HOLD_REAL_EXECUTION")
        self.assertFalse(bridge.nav.memory.path.exists())
        self.assertEqual(bridge.unload()["status"],"RELEASED_SIMULATED")
        self.assertTrue(bridge.source.stream.closed)
        self.assertTrue(bridge.runtime.stream.closed)
        self.assertEqual(bridge.prepare(mode="manual",role="Mediu",route="Mediu-CPU")["status"],"RESERVED_SIMULATED")
        self.assertEqual(bridge.unload()["status"],"RELEASED_SIMULATED")

    def test_shared_adapter_single_loaded(self):
        adapter=b.SyntheticBackend()
        first,second=self.bridge(adapter),self.bridge(adapter)
        self.assertEqual(self.prepare(first)["status"],"RESERVED_SIMULATED")
        self.assertEqual(second.prepare(mode="manual",role="Mediu",route="Mediu-CPU")["status"],"RESERVED_SIMULATED")
        self.addCleanup(lambda: first.stack.close() if first.stack else None)
        self.addCleanup(lambda: second.stack.close() if second.stack else None)
        self.assertEqual(first.load()["status"],"LOADED_SIMULATED")
        self.assertEqual(second.load()["status"],"HOLD_PRE_LOAD")
        self.assertEqual(first.unload()["status"],"RELEASED_SIMULATED")
        self.assertEqual(second.unload()["status"],"RELEASED_SIMULATED")

    def test_auto_selection(self):
        bridge=self.bridge()
        p=bridge.prepare(mode="auto",complexity="complex")
        self.assertEqual(p["status"],"RESERVED_SIMULATED")
        self.assertEqual(p["role"],"Complex")
        self.assertEqual(p["selection_origin"],"DECLARED_BASELINE_INSUFFICIENT_HISTORY")
        self.assertEqual(bridge.unload()["status"],"RELEASED_SIMULATED")

    def test_explicit_real_provider_hold(self):
        for provider in b.CATALOG:
            if provider!=b.SYNTHETIC:
                with self.assertRaisesRegex(ValueError,"HOLD_REAL_PROVIDER"):
                    b.LocalBridge(self.paths,self.store,self.runtime,n.RT,provider=provider)
        with self.assertRaisesRegex(ValueError,"UNTRUSTED"):
            self.bridge(adapter=object())

    def test_capability_mismatch(self):
        adapter=b.SyntheticBackend()
        bridge=self.bridge(adapter)
        with patch.object(adapter,"capabilities",return_value=dict(adapter.capabilities(),operations=("generate",))):
            self.assertEqual(self.prepare(bridge)["status"],"HOLD_PREPARE")
        self.assertEqual(bridge.state,"IDLE")
        self.assertIsNone(bridge.nav.governor._active)

    def test_runtime_tamper(self):
        bridge=self.bridge()
        self.runtime.write_bytes(b"tamper")
        self.assertEqual(self.prepare(bridge)["status"],"HOLD_PREPARE")
        self.assertIsNone(bridge.nav.governor._active)

    def test_source_change_after_binding(self):
        bridge=self.bridge()
        with self.paths["Rapid"].open("ab") as stream:
            stream.write(b"x")
        self.assertEqual(self.prepare(bridge)["status"],"HOLD_PREPARE")
        self.assertIsNone(bridge.nav.governor._active)

    def test_mutation_after_reserve(self):
        bridge=self.bridge()
        self.assertEqual(self.prepare(bridge)["status"],"RESERVED_SIMULATED")
        self.addCleanup(lambda: bridge.stack.close() if bridge.stack else None)
        try:
            with self.paths["Rapid"].open("ab") as stream:
                stream.write(b"x")
        except OSError:
            self.skipTest("host denies concurrent write")
        with patch.object(bridge.adapter,"simulate_load",wraps=bridge.adapter.simulate_load) as load:
            self.assertEqual(bridge.load()["status"],"HOLD_PRE_LOAD")
            load.assert_not_called()
        self.assertEqual(bridge.unload()["status"],"RELEASED_SIMULATED")

    def test_replacement_after_reserve(self):
        bridge=self.bridge()
        self.assertEqual(self.prepare(bridge)["status"],"RESERVED_SIMULATED")
        self.addCleanup(lambda: bridge.stack.close() if bridge.stack else None)
        target=self.root/"replacement"
        target.write_bytes(self.paths["Rapid"].read_bytes())
        try:
            os.replace(target,self.paths["Rapid"])
        except OSError:
            self.skipTest("host denies concurrent replacement")
        self.assertEqual(bridge.load()["status"],"HOLD_PRE_LOAD")
        self.assertEqual(bridge.unload()["status"],"RELEASED_SIMULATED")

    def test_engine_binding_negs(self):
        adapter=b.SyntheticBackend()
        bridge=self.bridge(adapter)
        original=adapter.engine_sample
        for changes in (dict(engine_session="wrong"),dict(engine_runtime_sha256="0"*64),
                        dict(engine_model_sha256="0"*64),dict(engine_map_sha256="0"*64),
                        dict(budget_origin="OS_ONLY"),dict(gpu_scope="OS_ONLY"),dict(at=0),
                        dict(vram=None),dict(commit=None)):
            with self.subTest(changes=changes):
                with patch.object(adapter,"engine_sample",side_effect=lambda r:dict(original(r),**changes)):
                    self.assertEqual(self.prepare(bridge)["status"],"HOLD_NO_ROUTE")
                self.assertIsNone(bridge.nav.governor._active)

    def test_budget_recheck_before_load(self):
        adapter=b.SyntheticBackend()
        bridge=self.bridge(adapter)
        self.assertEqual(self.prepare(bridge)["status"],"RESERVED_SIMULATED")
        original=adapter.engine_sample
        with patch.object(adapter,"engine_sample",side_effect=lambda r:dict(original(r),vram=h.GIB)),              patch.object(adapter,"simulate_load",wraps=adapter.simulate_load) as load:
            self.assertEqual(bridge.load()["status"],"HOLD_ACTIVE_BUDGET")
            load.assert_not_called()
        self.assertEqual(bridge.unload()["status"],"RELEASED_SIMULATED")

    def test_active_plan_tampering(self):
        bridge=self.bridge()
        self.assertEqual(self.prepare(bridge)["status"],"RESERVED_SIMULATED")
        bridge.plan["cache_bytes"]=0
        self.assertEqual(bridge.load()["status"],"HOLD_ACTIVE_BINDING")
        self.assertEqual(bridge.unload()["status"],"RELEASED_SIMULATED")

    def test_session_change(self):
        adapter=b.SyntheticBackend()
        bridge=self.bridge(adapter)
        self.assertEqual(self.prepare(bridge)["status"],"RESERVED_SIMULATED")
        original=adapter.session
        adapter.session="0"*32
        self.assertEqual(bridge.load()["status"],"HOLD_PRE_LOAD")
        self.assertEqual(bridge.unload()["status"],"HOLD_UNLOAD_UNKNOWN")
        self.assertEqual(bridge.reconcile_empty()["status"],"HOLD_RECONCILE_UNKNOWN")
        adapter.session=original
        self.assertEqual(bridge.reconcile_empty()["status"],"RECONCILED_SIMULATED_EMPTY")

    def test_uncertain_load_retains_handle_no_replay(self):
        bridge=self.bridge()
        self.assertEqual(self.prepare(bridge)["status"],"RESERVED_SIMULATED")
        original=bridge.adapter.simulate_load
        def uncertain(binding):
            original(binding)
            raise RuntimeError("lost response")
        with patch.object(bridge.adapter,"simulate_load",side_effect=uncertain) as load:
            self.assertEqual(bridge.load()["status"],"HOLD_LOAD_UNKNOWN")
            self.assertEqual(bridge.load()["status"],"HOLD_LOAD_STATE")
            self.assertEqual(load.call_count,1)
        self.assertFalse(bridge.source.stream.closed)
        self.assertEqual(bridge.prepare(mode="auto",complexity="simple")["status"],"HOLD_BRIDGE_OCCUPIED")
        self.assertEqual(bridge.reconcile_empty()["status"],"HOLD_BACKEND_NOT_EMPTY")
        # External trusted synthetic state reconciliation; never retry the lost operation.
        bridge.adapter.loaded=None
        self.assertEqual(bridge.reconcile_empty()["status"],"RECONCILED_SIMULATED_EMPTY")

    def test_uncertain_unload_reconcile(self):
        bridge=self.bridge()
        self.loaded(bridge)
        original=bridge.adapter.simulate_unload
        def uncertain(binding):
            original(binding)
            raise RuntimeError("lost unload response")
        with patch.object(bridge.adapter,"simulate_unload",side_effect=uncertain) as unload:
            self.assertEqual(bridge.unload()["status"],"HOLD_UNLOAD_UNKNOWN")
            self.assertEqual(bridge.unload()["status"],"HOLD_UNLOAD_STATE")
            self.assertEqual(unload.call_count,1)
        self.assertFalse(bridge.runtime.stream.closed)
        self.assertEqual(bridge.reconcile_empty()["status"],"RECONCILED_SIMULATED_EMPTY")

    def test_preexisting_resident(self):
        adapter=b.SyntheticBackend()
        bridge=self.bridge(adapter)
        adapter.loaded={"foreign":"resident"}
        self.assertEqual(self.prepare(bridge)["status"],"HOLD_PREPARE")
        self.assertIsNone(bridge.nav.governor._active)

    def test_real_execution_always_hold(self):
        bridge=self.bridge()
        self.assertEqual(bridge.generate()["status"],"HOLD_REAL_EXECUTION")
        self.loaded(bridge)
        self.assertEqual(bridge.generate()["real_dispatches"],0)
        self.assertEqual(bridge.unload()["status"],"RELEASED_SIMULATED")

    def test_cli_catalog_probe_demo(self):
        def cli(*args):
            r=subprocess.run([sys.executable,"-B",b.__file__,*args],capture_output=True,text=True,check=True)
            return json.loads(r.stdout)
        self.assertEqual(cli("catalog")["providers"]["BCE_C17"]["status"],"HOLD_ORIGINAL_GGUF_UNSUPPORTED")
        self.assertEqual(cli("probe","--model",str(self.paths["Rapid"]))["status"],"METADATA_ONLY")
        r=cli("demo","--provider",b.SYNTHETIC,"--synthetic","--store-dir",str(self.store))
        self.assertEqual(r["status"],"SYNTHETIC_BRIDGE_COMPLETE")
        self.assertEqual(r["generation"]["status"],"HOLD_REAL_EXECUTION")
        self.assertEqual(r["real_dispatches"],0)


if __name__=="__main__":
    unittest.main()
