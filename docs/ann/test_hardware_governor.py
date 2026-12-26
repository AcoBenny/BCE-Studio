"""Synthetic GGUFs and engine-budget fixtures. No actual device/model dispatch."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import tempfile
import time
import unittest

import hardware_governor as h
import model_map as mm
from test_model_map import fixture

G = h.GIB
M = h.MIB
HW = "a" * 64
VOL = "b" * 64
RT = "c" * 64
WORK = h.Workload("d" * 64, 32, 16)


def snapshot(**kwargs):
    return dict(dict(at=time.monotonic(), ram_total=16*G, ram=12*G, commit=12*G,
                vram_total=8*G, vram=7*G, storage=50*G, scope="fixture-engine",
                origin="SYNTHETIC", gpu_scope="ACTUAL_ENGINE_BUDGET", vram_memory_kind="DEDICATED",
                storage_medium="SSD", hardware_sha256=HW, volume_sha256=VOL), **kwargs)


class HardwareTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "model.gguf"
        self.models = {}
        for role in h.ROLES:
            fixture(self.path)
            # Distinct source content for every role, preserving valid metadata.
            with self.path.open("ab") as f:
                f.write(role.encode())
            self.models[role] = h.Model.from_map(mm.build_map(self.path))

    def route(self, role="Rapid", device="GPU", name=None, **kw):
        model = self.models[role]
        schedule = tuple((n, ("CPU" if i == 0 else "GPU") if device == "HYBRID" else device)
                         for i, n in enumerate(model.operators))
        d = dict(name=name or role+"-"+device, role=role, model=model, runtime_sha256=RT,
                 hardware_sha256=HW, volume_sha256=VOL, scope="fixture-engine", workload=WORK,
                 device=device, schedule=schedule, need=(2*G, 2*G, 0 if device=="CPU" else 4*G, M),
                 resident=(G, 0 if device=="CPU" else 3*G, model.file_bytes),
                 io_policy="DIRECT_SLICES", cache_bytes=4*M, prefetch_bytes=M, compute_ms=10,
                 verify_ms=1, moves=(), admitted=True, sample=snapshot)
        return h.Route(**dict(d, **kw))

    def governor(self, *routes):
        return h.Governor(self.models, routes, HW)

    def manual(self, g, role="Rapid", name="Rapid-GPU", workload=WORK):
        return g.reserve(mode="manual", role=role, route_name=name, workload=workload)

    def auto(self, g, complexity="simple", workload=WORK):
        return g.reserve(mode="auto", complexity=complexity, workload=workload)

    def test_map_binding(self):
        m = mm.build_map(self.path)
        m["macro"].pop()
        with self.assertRaisesRegex(ValueError, "MAP_IDENTITY"):
            h.Model.from_map(m)
        with self.assertRaisesRegex(ValueError, "MODEL_MAP"):
            h.Model.from_map(mm.build_map(self.path, full_hash=False))
        fixture(self.path, arch="future", weights=[("tensor", (32,), 2)])
        with self.assertRaisesRegex(ValueError, "MODEL_MAP"):
            h.Model.from_map(mm.build_map(self.path))

    def test_manual_exact(self):
        r = self.route()
        p = self.manual(self.governor(r))
        self.assertEqual(p["status"], "RESERVED_PLAN_ONLY")
        self.assertEqual(p["dispatches"], 0)
        self.assertEqual(p["schedule"], r.schedule)
        self.assertEqual(p["map_sha256"], r.model.map_sha256)
        self.assertEqual(p["runtime_status"], "NOT_DISPATCHED")
        self.assertEqual(p["physical_residency"], "NOT_VERIFIED")
        self.assertEqual(p["margins"]["vram"], 6*G)

    def test_auto_roles(self):
        g = self.governor(*(self.route(role) for role in h.ROLES))
        for complexity, role in h.COMPLEXITY.items():
            p = self.auto(g, complexity)
            self.assertEqual(p["role"], role)
            self.assertEqual(p["model_sha256"], self.models[role].source_sha256)
            self.assertEqual(g.release(p["lease"], confirmed_unloaded=True)["status"], "RELEASED_LOGICAL")

    def test_manual_no_fallback(self):
        g = self.governor(self.route(device="CPU"), self.route(sample=lambda: snapshot(vram=G)))
        self.assertEqual(self.manual(g)["status"], "HOLD_NO_ROUTE")

    def test_auto_no_other_role(self):
        g = self.governor(self.route("Mediu"))
        self.assertEqual(self.auto(g)["status"], "HOLD_NO_ROUTE")

    def test_auto_cost_same_runtime(self):
        p = self.auto(self.governor(self.route(compute_ms=20), self.route(device="CPU", compute_ms=4)))
        self.assertEqual(p["route"], "Rapid-CPU")
        self.assertEqual(p["estimate_ms"], 5)
        self.assertEqual(p["candidate_estimates"], {"Rapid-GPU":21, "Rapid-CPU":5})

    def test_auto_hybrid_transfer_cost(self):
        route = self.route(device="HYBRID", compute_ms=1, moves=(("RAM","VRAM",M,M,1),))
        p = self.auto(self.governor(route, self.route(compute_ms=20)))
        self.assertEqual(p["route"], "Rapid-GPU")

    def test_unknown_estimates(self):
        r = self.route(compute_ms=None)
        self.assertEqual(self.auto(self.governor(r))["status"], "RESERVED_PLAN_ONLY")
        p = self.auto(self.governor(r, self.route(device="CPU", compute_ms=None)))
        self.assertEqual(p["status"], "HOLD_NO_COMPARABLE_ROUTE")

    def test_runtime_ambiguity(self):
        p = self.auto(self.governor(self.route(), self.route(device="CPU", runtime_sha256="e"*64)))
        self.assertEqual(p["status"], "HOLD_RUNTIME_AMBIGUOUS")

    def test_workload_exact(self):
        other = replace(WORK, output_tokens=17)
        self.assertEqual(self.manual(self.governor(self.route()), workload=other)["status"], "HOLD_NO_ROUTE")

    def test_unknown_budget_scope_and_capacity(self):
        for overrides, reason in [
            (dict(at=time.monotonic()-5), "STALE_SAMPLE"),
            (dict(at=time.monotonic()+5), "STALE_SAMPLE"),
            (dict(scope="wrong"), "ENGINE_SCOPE_UNKNOWN"),
            (dict(gpu_scope="OS_ONLY"), "GPU_SCOPE_UNKNOWN"),
            (dict(vram=None), "HOLD_VRAM_TOTAL_UNKNOWN"),
            (dict(vram_total=None), "HOLD_VRAM_TOTAL_UNKNOWN"),
            (dict(vram_total=6*G), "HOLD_VRAM_TOTAL_UNKNOWN"),
            (dict(vram=4*G), "CAPACITY_OR_RESERVE_VRAM"),
            (dict(ram=4*G), "CAPACITY_OR_RESERVE_RAM"),
            (dict(commit=None), "CAPACITY_OR_RESERVE_COMMIT"),
            (dict(storage=0), "CAPACITY_OR_RESERVE_STORAGE"),
            (dict(storage_medium="unknown"), "HOLD_RAM_OR_STORAGE_UNKNOWN"),
            (dict(ram_total=11*G), "HOLD_RAM_OR_STORAGE_UNKNOWN"),
            (dict(hardware_sha256="0"*64), "HOLD_HARDWARE_OR_VOLUME_SCOPE"),
            (dict(volume_sha256="0"*64), "HOLD_HARDWARE_OR_VOLUME_SCOPE")]:
            with self.subTest(overrides=overrides):
                p = self.manual(self.governor(self.route(sample=lambda: snapshot(**overrides))))
                self.assertEqual(p["status"], "HOLD_NO_ROUTE")
                self.assertEqual(p["rejected"]["Rapid-GPU"], reason)

    def test_universal_sizes_and_storage(self):
        for ram, vram, medium in ((64,24,"SSD"),(12,6,"HDD"),(128,48,"SSD")):
            with self.subTest(ram=ram,vram=vram,medium=medium):
                r = self.route(sample=lambda: snapshot(ram_total=ram*G,ram=ram*G,
                    vram_total=vram*G,vram=vram*G,storage_medium=medium))
                self.assertEqual(self.manual(self.governor(r))["status"],"RESERVED_PLAN_ONLY")

    def test_shared_gpu_never_double_counts_ram(self):
        for kind in ("SHARED", "UNKNOWN", None):
            p = self.manual(self.governor(self.route(sample=lambda: snapshot(vram_memory_kind=kind))))
            self.assertEqual(p["rejected"]["Rapid-GPU"],"HOLD_SHARED_OR_UNKNOWN_GPU_MEMORY")

    def test_cpu_no_vram_required(self):
        p = self.manual(self.governor(self.route(device="CPU", sample=lambda: snapshot(vram=None,
                        vram_total=None,gpu_scope="UNOBSERVED"))), name="Rapid-CPU")
        self.assertEqual(p["status"], "RESERVED_PLAN_ONLY")

    def test_zero_storage_still_preserves_floor(self):
        p = self.manual(self.governor(self.route(need=(2*G,2*G,4*G,0),
                                                 sample=lambda: snapshot(storage=0))))
        self.assertEqual(p["rejected"]["Rapid-GPU"], "CAPACITY_OR_RESERVE_STORAGE")

    def test_not_admitted(self):
        p = self.manual(self.governor(self.route(admitted=False)))
        self.assertEqual(p["rejected"]["Rapid-GPU"], "NOT_ADMITTED")

    def test_sample_exception(self):
        def bad():
            raise LookupError("simulated failure")
        p = self.manual(self.governor(self.route(sample=bad)))
        self.assertEqual(p["rejected"]["Rapid-GPU"], "HOLD_INVALID_SAMPLE")

    def test_recheck_no_retry(self):
        samples = iter((snapshot(), snapshot(vram=G)))
        p = self.auto(self.governor(self.route(sample=lambda: next(samples), compute_ms=1),
                                   self.route(device="CPU", compute_ms=50)))
        self.assertEqual(p["status"], "HOLD_PRE_RESERVATION")
        self.assertEqual(p["route"], "Rapid-GPU")
        self.assertEqual(p["dispatches"], 0)

    def test_single_residency_release(self):
        g = self.governor(self.route(), self.route("Complex"))
        p = self.manual(g)
        self.assertEqual(self.auto(g, "complex")["status"], "HOLD_RESIDENT_ACTIVE")
        self.assertEqual(g.release("wrong", confirmed_unloaded=True)["status"], "HOLD_RELEASE_UNCONFIRMED")
        self.assertEqual(g.release(p["lease"], confirmed_unloaded=False)["status"], "HOLD_RELEASE_UNCONFIRMED")
        self.assertEqual(g.release(p["lease"], confirmed_unloaded=True)["status"], "RELEASED_LOGICAL")
        self.assertEqual(self.auto(g, "complex")["status"], "RESERVED_PLAN_ONLY")

    def test_concurrent_reservations(self):
        g = self.governor(self.route())
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _: self.manual(g)["status"], range(2)))
        self.assertCountEqual(outcomes, ["RESERVED_PLAN_ONLY", "HOLD_RESIDENT_ACTIVE"])

    def test_invalid_descriptors(self):
        r = self.route()
        for bad in [replace(r,schedule=r.schedule[:-1]), replace(r,schedule=tuple(reversed(r.schedule))),
                    replace(r,need=(2*G,G,4*G,M)), replace(r,resident=(G,5*G,r.model.file_bytes)),
                    replace(r,cache_bytes=h.MAX_CACHE+1), replace(r,prefetch_bytes=h.MAX_PREFETCH+1),
                    replace(r,io_policy="RESIDENT"), replace(r,hardware_sha256="1"*64),
                    replace(r,model=self.models["Mediu"])]:
            with self.subTest(bad=bad.name), self.assertRaises(ValueError):
                self.governor(bad)

    def test_explicit_controls(self):
        g = self.governor(self.route())
        for options in (dict(mode="auto",complexity="guess"),dict(mode="manual",role="Rapid"),
                        dict(mode="auto",complexity="simple",route_name="Rapid-GPU")):
            with self.assertRaises(ValueError):
                g.reserve(workload=WORK, **options)


if __name__ == "__main__":
    unittest.main()
