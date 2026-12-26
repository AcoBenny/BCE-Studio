"""Synthetic policy receipts from Governor plans; no real inference or hardware measurements."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import hardware_governor as h
import model_map as mm
import policy_memory as p
import test_hardware_governor as hw
from test_model_map import fixture


class PolicyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folder = self.root / "private"
        self.folder.mkdir()
        self.models = {}
        for role in h.ROLES:
            path = self.root / (role + ".gguf")
            fixture(path)
            with path.open("ab") as f:
                f.write(role.encode())
            self.models[role] = h.Model.from_map(mm.build_map(path))
        self.memory = p.PolicyMemory(self.folder, hw.VOL)

    def plan(self, role="Rapid", device="GPU", **kwargs):
        r = hw.HardwareTests.route(self, role, device, **kwargs)
        g = h.Governor(self.models, (r,), hw.HW)
        result = g.reserve(mode="manual", role=role, route_name=r.name, workload=r.workload)
        self.assertEqual(result["status"], "RESERVED_PLAN_ONLY")
        return result

    def receipt(self, plan, wall=100, origin="SYNTHETIC", **kwargs):
        _, _, key = p.binding(plan, origin)
        return dict(dict(lease=plan["lease"], strategy_sha256=key, origin=origin, status="COMPLETE",
                    exact_equivalent=True, metrics={"wall_us":wall,"read_bytes":10,
                    "peak_ram_bytes":None,"peak_vram_bytes":None}), **kwargs)

    def observe(self, plan, wall=100, origin="SYNTHETIC", mem=None):
        return (mem or self.memory).observe(plan, self.receipt(plan, wall, origin), hw.snapshot())

    def lookup(self, plan, origin="SYNTHETIC", mem=None):
        return (mem or self.memory).lookup(plan, origin, hw.snapshot())

    def test_empty_cold_warm_restart(self):
        plan = self.plan()
        self.assertEqual(self.lookup(plan)["tier"], "EMPTY")
        self.observe(plan)
        first = self.lookup(plan)
        self.assertEqual(first["tier"], "STORAGE")
        self.assertGreater(first["storage_read_bytes"], 0)
        warm = self.lookup(plan)
        self.assertEqual(warm["tier"], "RAM")
        self.assertEqual(warm["storage_read_bytes"], 0)
        restarted = self.lookup(plan, mem=p.PolicyMemory(self.folder, hw.VOL))
        self.assertEqual(restarted["entry"], first["entry"])
        self.assertEqual(restarted["tier"], "STORAGE")

    def test_zero_cache(self):
        plan = self.plan()
        m = p.PolicyMemory(self.folder, hw.VOL, cache_cap=0)
        self.observe(plan, mem=m)
        self.assertEqual(self.lookup(plan, mem=m)["tier"], "STORAGE")
        self.assertEqual(self.lookup(plan, mem=m)["ram_cached_bytes"], 0)
        self.assertEqual(self.lookup(plan, mem=m)["tier"], "STORAGE")

    def test_recommend_requires_two_per_candidate(self):
        gpu, cpu = self.plan(), self.plan(device="CPU")
        self.observe(gpu, 20)
        self.observe(cpu, 100)
        self.assertEqual(self.memory.recommend([gpu,cpu],"SYNTHETIC",hw.snapshot())["status"],
                         "HOLD_INSUFFICIENT_OBSERVATIONS")
        self.observe(self.plan(), 25)
        self.observe(self.plan(device="CPU"), 90)
        result = self.memory.recommend([gpu,cpu],"SYNTHETIC",hw.snapshot())
        self.assertEqual(result["status"], "ADVISORY_POLICY")
        self.assertEqual(result["strategy_sha256"], p.binding(gpu,"SYNTHETIC")[2])
        self.assertFalse(result["authority"])
        self.assertEqual(result["median_low_wall_us"][result["strategy_sha256"]],20)

    def test_identity_change_misses(self):
        plan = self.plan()
        self.observe(plan)
        for k in p.SCOPE_FIELDS:
            other = dict(plan, **{k:"e"*64})
            with self.subTest(field=k):
                if k in ("hardware_sha256", "volume_sha256"):
                    with self.assertRaisesRegex(ValueError, "HARDWARE_OR_VOLUME_CHANGED"):
                        self.lookup(other)
                else:
                    self.assertEqual(self.lookup(other)["status"], "MISS")
        for kwargs in ({"prompt_tokens":33},{"output_tokens":17},{"role":"Mediu"},{"route":"other"},
                       {"scope":"new-engine"},{"planned_moves":(("RAM","VRAM",1,1,1),)},
                       {"cache_bytes":0},{"schedule":tuple(reversed(plan["schedule"]))}):
            self.assertEqual(self.lookup(dict(plan, **kwargs))["status"], "MISS")
        self.assertEqual(self.lookup(plan)["status"], "HIT")

    def test_origin_isolated(self):
        plan = self.plan()
        self.observe(plan)
        self.assertEqual(self.lookup(plan, "MEASURED")["status"], "MISS")
        self.observe(plan, origin="MEASURED")  # synthetic fixture only; namespace discrimination
        self.assertEqual(self.lookup(plan,"MEASURED")["status"], "HIT")
        self.assertNotEqual(p.binding(plan,"SYNTHETIC")[2],p.binding(plan,"MEASURED")[2])

    def test_no_cross_scope_ranking(self):
        with self.assertRaisesRegex(ValueError, "INCOMPARABLE"):
            self.memory.recommend([self.plan(),self.plan("Complex")],"SYNTHETIC",hw.snapshot())

    def test_incremental_invalidation(self):
        gpu,cpu,other = self.plan(),self.plan(device="CPU"),self.plan("Complex")
        for item in (gpu,cpu,other):
            self.observe(item)
        self.assertEqual(self.memory.invalidate(gpu,"SYNTHETIC",hw.snapshot())["removed"],1)
        self.assertEqual(self.lookup(gpu)["status"],"MISS")
        self.assertEqual(self.lookup(cpu)["status"],"HIT")
        self.observe(self.plan())
        self.assertEqual(self.memory.invalidate(gpu,"SYNTHETIC",hw.snapshot(),whole_scope=True)["removed"],2)
        self.assertEqual(self.lookup(other)["status"],"HIT")

    def test_duplicate_event_and_bounded_window(self):
        plan = self.plan()
        self.observe(plan)
        self.assertEqual(self.observe(plan)["status"],"DUPLICATE_RETAINED_EVENT")
        for i in range(10):
            self.observe(self.plan(),i+1)
        data = self.lookup(plan)["entry"]["samples"]
        self.assertEqual(len(data),p.MAX_SAMPLES)
        self.assertEqual(data[-1]["metrics"]["wall_us"],10)

    def test_eviction_count_and_disk_bound(self):
        plans = [self.plan(name=f"route-{i}") for i in range(p.MAX_ENTRIES+3)]
        for plan in plans:
            self.observe(plan)
        self.assertEqual(self.lookup(plans[0])["status"],"MISS")
        self.assertEqual(self.lookup(plans[-1])["status"],"HIT")
        body = p._decode(self.memory.path.read_bytes())
        self.assertEqual(len(body["records"]),p.MAX_ENTRIES)
        self.assertLessEqual(self.memory.path.stat().st_size,p.MAX_RECORD)

    def test_byte_budget_eviction(self):
        # Exercise byte bound independently of entry count using a reduced fixture cap.
        with patch.object(p,"MAX_RECORD",3500):
            plans = [self.plan(name=f"byte-{i}") for i in range(10)]
            for plan in plans:
                self.observe(plan)
            self.assertLessEqual(self.memory.path.stat().st_size,3500)
            self.assertEqual(self.lookup(plans[-1])["status"],"HIT")
            self.assertEqual(self.lookup(plans[0])["status"],"MISS")

    def test_atomic_interruption_restart(self):
        plan = self.plan()
        self.observe(plan)
        committed = self.memory.path.read_bytes()
        new = self.plan()
        with patch.object(p.os,"replace",side_effect=OSError("interrupted before replace")):
            with self.assertRaises(OSError):
                self.observe(new)
        self.assertEqual(self.memory.path.read_bytes(),committed)
        self.assertTrue(self.memory.stage.exists())
        m = p.PolicyMemory(self.folder,hw.VOL)
        self.assertEqual(len(self.lookup(plan,mem=m)["entry"]["samples"]),1)
        self.assertFalse(m.stage.exists())
        self.observe(new,mem=m)
        self.assertEqual(len(self.lookup(plan,mem=m)["entry"]["samples"]),2)

    def test_first_write_interrupted(self):
        plan = self.plan()
        self.memory.stage.write_bytes(b"partial")
        m = p.PolicyMemory(self.folder,hw.VOL)
        self.assertEqual(self.lookup(plan,mem=m)["status"],"MISS")
        self.assertFalse(m.stage.exists())

    def test_corruption_fail_closed(self):
        plan = self.plan()
        self.observe(plan)
        body,_tier,_reads = self.memory._read(p.MAX_RECORD)
        raw = self.memory.path.read_bytes()
        envelope = json.loads(raw)
        envelope["body"]["sequence"] += 1
        self.memory.path.write_text(json.dumps(envelope))
        damaged = self.memory.path.read_bytes()
        with self.assertRaises(ValueError):
            self.lookup(plan)
        with self.assertRaises(ValueError):
            self.observe(self.plan())
        self.assertEqual(self.memory.path.read_bytes(),damaged)
        self.assertTrue(body["records"])

    def test_oversized_store(self):
        self.memory.path.write_bytes(b"x"*(p.MAX_RECORD+1))
        with self.assertRaisesRegex(ValueError,"HOLD_STORE_FILE"):
            self.lookup(self.plan())

    def test_lock_contention_and_multi_instance_freshness(self):
        plan = self.plan()
        m = p.PolicyMemory(self.folder,hw.VOL)
        with self.memory._locked():
            with self.assertRaises(OSError):
                self.lookup(plan,mem=m)
        self.observe(plan)
        self.lookup(plan,mem=m)
        self.observe(self.plan())
        self.assertEqual(len(self.lookup(plan,mem=m)["entry"]["samples"]),2)

    def test_refuse_noncompletion_or_wrong_binding(self):
        plan = self.plan()
        for kwargs in (dict(status="RESERVED_PLAN_ONLY"),dict(exact_equivalent=False),
                       dict(lease="wrong"),dict(strategy_sha256="e"*64),
                       dict(metrics={"wall_us":1,"prompt":"secret"}),dict(prompt="secret")):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.memory.observe(plan,self.receipt(plan,**kwargs),hw.snapshot())
        self.assertFalse(self.memory.path.exists())

    def test_privacy_and_canonical_snapshot(self):
        plan = self.plan(name="PRIVATE-ROUTE",scope="PRIVATE-SCOPE",
                         sample=lambda: hw.snapshot(scope="PRIVATE-SCOPE"))
        self.observe(plan)
        raw = self.memory.path.read_bytes()
        self.assertNotIn(b"PRIVATE-ROUTE",raw)
        self.assertNotIn(b"PRIVATE-SCOPE",raw)
        self.assertNotIn(plan["lease"].encode(),raw)
        self.assertNotIn(b"tensor",raw)
        self.assertEqual(p._encode(p._decode(raw)),raw)

    def test_resource_holds(self):
        plan = self.plan()
        for kwargs in (dict(ram=0),dict(storage_medium="unknown"),dict(volume_sha256="e"*64),
                       dict(at=0),dict(storage=0)):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.memory.observe(plan,self.receipt(plan),hw.snapshot(**kwargs))
        self.assertFalse(self.memory.path.exists())

    def test_symlink_stage_refused(self):
        target = self.root / "unrelated"
        target.write_text("owner data")
        try:
            self.memory.stage.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("symlink not available")
        with self.assertRaisesRegex(ValueError,"HOLD_STAGE_FILE"):
            self.lookup(self.plan())
        self.assertEqual(target.read_text(),"owner data")


if __name__ == "__main__":
    unittest.main()
