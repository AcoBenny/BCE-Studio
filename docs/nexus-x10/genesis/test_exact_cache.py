"""G05 scoped reference cache tests; no G03/G04 test-suite replay."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import exact_cell as c
from bounded_registry import Registry, RegistryError, DB, wire
from exact_cache import ExactCache, CacheError, direct, subject_id

def h(s):return hashlib.sha256(s.encode("ascii")).hexdigest()
OWNER=h("owner")
SNAP=h("snapshot")

def definition(tag="default"):
    return {"schema":c.SCHEMA,"scope":c.SCOPE,"kind":"PURE","domain":"I64_CHECKED_V1",
            "op":"i64.add","device":"CPU","revision_sha256":h(tag),
            "code_sha256":h("code"),"abi_sha256":h("abi"),"runtime_sha256":h("runtime"),
            "policy_sha256":h("policy"),"inputs":[{"type":"I64","shape":[]}]*2,
            "output":{"type":"I64","shape":[]},"parameters":{}}

def request(reg,d,a=2,b=3,deps=(),owner=None,snapshot=None):
    vals=[{"type":"I64","value":a},{"type":"I64","value":b}]
    inv={"schema":c.CALL_SCHEMA,"scope":c.SCOPE,"definition_sha256":c.definition_id(d),
         "owner_sha256":owner or OWNER,"snapshot_sha256":snapshot or reg.snapshot(),
         "inputs":[{"type":v["type"],"value_sha256":c.value_id(v)} for v in vals],
         "dependencies":sorted(deps,key=lambda p:(p["kind"],p["id_sha256"])),
         "effects":[],"opaque_binding":None}
    return d,inv,vals

class Base(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.r=Registry(self.tmp.name,OWNER,initial_snapshot=SNAP)
        self.d=definition()
        self.r.register_definition(self.d)
        self.cache=ExactCache(self.r,probe=True)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.close)

    def close(self):self.r.close()
    def req(self,a=2,b=3,deps=(),**kwargs):return request(self.r,self.d,a,b,deps,**kwargs)
    def admit(self,req):
        self.assertEqual(self.cache.execute(*req).path,"DIRECT_PROBATION")
        self.assertEqual(self.cache.execute(*req).path,"DIRECT_ADMITTED")
        out=self.cache.execute(*req)
        self.assertEqual(out.path,"RAM_HIT")
        self.assertEqual(out.receipt,direct(self.r,*req).receipt)
        return out
    def source(self,name,kind="VALUE"):
        key=h(name);self.cache.set_source(kind,key,h("observation"))
        return self.r.dependency(kind,key)

class Positive(Base):
    def test_default_is_direct_and_no_persistence(self):
        cache=ExactCache(self.r)
        req=self.req()
        before=self.r.storage_state()["records"]
        for _ in range(3):self.assertEqual(cache.execute(*req).path,"DIRECT")
        self.assertEqual(self.r.storage_state()["records"],before)
        self.assertEqual(cache.state()["history_entries"],0)

    def test_two_sight_admission_and_ram_hit_exact(self):
        req=self.req(-19,3)
        self.assertEqual(self.admit(req).receipt["value"]["value"],-16)
        self.assertEqual(self.cache.state()["ram_entries"],1)

    def test_ram_hit_does_not_invoke_oracle(self):
        req=self.req()
        self.admit(req)
        with patch.object(c,"reference_evaluate",side_effect=AssertionError("oracle executed")):
            out=self.cache.execute(*req)
        self.assertEqual(out.path,"RAM_HIT")
        self.assertEqual(out.receipt["value"]["value"],5)

    def test_persistent_hit_does_revalidate_after_reopen(self):
        req=self.req()
        self.admit(req)
        self.close()
        self.r=Registry(self.tmp.name,OWNER)
        self.cache=ExactCache(self.r,probe=True)
        with patch.object(c,"reference_evaluate",wraps=c.reference_evaluate) as oracle:
            out=self.cache.execute(*req)
            self.assertGreaterEqual(oracle.call_count,1)
        self.assertEqual(out.path,"DURABLE_REVALIDATED")
        self.assertEqual(self.cache.execute(*req).path,"RAM_HIT")

    def test_repeat_and_unique_full_receipt_parity(self):
        for i in [3,0,-1,3,7,-1,0,3,7,10,-10,100,100,100]:
            req=self.req(i,2)
            self.assertEqual(self.cache.execute(*req).receipt,direct(self.r,*req).receipt)

    def test_return_mutation_does_not_corrupt_ram(self):
        req=self.req()
        out=self.admit(req)
        out.receipt["value"]["value"]=900
        self.assertEqual(self.cache.execute(*req).receipt["value"]["value"],5)

    def test_distinct_inputs_order_and_definition(self):
        a,b=self.req(1,2),self.req(2,1)
        self.assertNotEqual(subject_id(*a[:2]),subject_id(*b[:2]))
        self.admit(a)
        self.assertEqual(self.cache.execute(*b).path,"DIRECT_PROBATION")
        d=definition("different")
        self.r.register_definition(d)
        req=request(self.r,d,1,2)
        self.assertEqual(self.cache.execute(*req).path,"DIRECT_PROBATION")

    def test_memory_eviction_hydrates_from_registry(self):
        self.cache=ExactCache(self.r,probe=True,entries=1)
        a,b=self.req(1,2),self.req(3,4)
        self.admit(a);self.admit(b)
        self.assertEqual(self.cache.state()["ram_entries"],1)
        self.assertEqual(self.cache.execute(*a).path,"DURABLE_REVALIDATED")

class Invalidation(Base):
    def test_source_change_and_aba_no_stale_hit(self):
        dep=self.source("src")
        req=self.req(deps=[dep]);self.admit(req)
        self.cache.set_source("VALUE",dep["id_sha256"],h("new"))
        out=self.cache.execute(*req)
        self.assertEqual(out.receipt["status"],"HOLD")
        self.assertEqual(out.path,"DIRECT_INELIGIBLE")
        self.cache.set_source("VALUE",dep["id_sha256"],h("observation"))
        fresh=self.r.dependency("VALUE",dep["id_sha256"])
        self.assertNotEqual(dep,fresh)
        self.assertEqual(self.cache.execute(*self.req(deps=[fresh])).path,"DIRECT_PROBATION")

    def test_direct_registry_mutation_cannot_return_stale_ram(self):
        dep=self.source("src")
        req=self.req(deps=[dep]);self.admit(req)
        self.r.set_source("VALUE",dep["id_sha256"],h("changed"))
        self.assertEqual(self.cache.execute(*req).receipt["status"],"HOLD")

    def test_absence_range_retired_on_new_value(self):
        deps=[self.source("absence","ABSENCE"),self.source("range","RANGE")]
        req=self.req(deps=deps);self.admit(req)
        self.source("new producer")
        with self.assertRaises(RegistryError):self.cache.execute(*req)
        self.assertEqual(self.cache.state()["ram_entries"],0)
        for dep in deps:
            self.cache.set_source(dep["kind"],dep["id_sha256"],h("observation"))
        fresh=[self.r.dependency(dep["kind"],dep["id_sha256"]) for dep in deps]
        self.assertEqual(self.cache.execute(*self.req(deps=fresh)).path,"DIRECT_PROBATION")

    def test_snapshot_aba_changes_subject_and_revokes(self):
        req=self.req();self.admit(req);old=self.r.snapshot()
        self.cache.rotate_snapshot(h("new"))
        self.cache.rotate_snapshot(SNAP)
        self.assertNotEqual(self.r.snapshot(),old)
        self.assertEqual(self.cache.execute(*req).receipt["status"],"HOLD")
        self.assertEqual(self.cache.execute(*self.req()).path,"DIRECT_PROBATION")

    def test_revoked_definition_refuses(self):
        req=self.req();self.admit(req)
        self.cache.revoke_definition(c.definition_id(self.d))
        self.assertEqual(self.cache.state()["ram_entries"],0)
        with self.assertRaises(RegistryError):self.cache.execute(*req)

    def test_delete_revokes_persistent_and_memory_descendant(self):
        req=self.req();self.admit(req);key=subject_id(*req[:2])
        child=self.req(8,3,[self.r.dependency("VALUE",key)])
        self.admit(child)
        self.assertTrue(self.cache.delete(*req[:2]))
        self.assertEqual(self.cache.state()["ram_entries"],0)
        self.assertEqual(self.cache.state()["history_entries"],0)
        with self.assertRaises(RegistryError):self.cache.execute(*child)
        self.close()
        self.r=Registry(self.tmp.name,OWNER)
        self.cache=ExactCache(self.r,probe=True)
        self.assertEqual(self.cache.execute(*req).path,"DIRECT_PROBATION")
        self.assertEqual(self.cache.execute(*req).path,"DIRECT_ADMITTED")

    def test_delete_clears_probation(self):
        req=self.req()
        self.assertEqual(self.cache.execute(*req).path,"DIRECT_PROBATION")
        self.assertFalse(self.cache.delete(*req[:2]))
        self.assertEqual(self.cache.execute(*req).path,"DIRECT_PROBATION")

class Adversarial(Base):
    def test_foreign_owner_and_snapshot_hold_no_admission(self):
        for req in (self.req(owner=h("foreign")),self.req(snapshot=h("foreign"))):
            for _ in range(2):
                out=self.cache.execute(*req)
                self.assertEqual(out.path,"DIRECT_INELIGIBLE")
                self.assertEqual(out.receipt["status"],"HOLD")
        self.assertEqual(self.cache.state()["history_entries"],0)

    def test_wrong_value_for_cached_invocation(self):
        req=self.req();self.admit(req)
        vals=[{"type":"I64","value":99},req[2][1]]
        out=self.cache.execute(req[0],req[1],vals)
        self.assertEqual(out.receipt["status"],"HOLD")
        self.assertEqual(out.path,"DIRECT_INELIGIBLE")

    def test_overflow_never_admitted(self):
        req=self.req(c.MAX_I64,1)
        for _ in range(3):
            self.assertEqual(self.cache.execute(*req).receipt["status"],"HOLD")
        self.assertEqual(self.cache.state()["history_entries"],0)

    def test_wrong_type_and_malformed_invocation(self):
        req=self.req()
        req[1]["unexpected"]="extra"
        with self.assertRaises(c.ContractError):self.cache.execute(*req)
        req=self.req()
        bad=[{"type":"I64","value":True},req[2][1]]
        with self.assertRaises(c.ContractError):self.cache.execute(req[0],req[1],bad)

    def test_neural_and_effect_definition_rejected(self):
        for kind,domain in (("OPAQUE","OPAQUE_NEURAL_V1"),("EFFECT","EXTERNAL_EFFECT_V1")):
            d=definition();d["kind"]=kind;d["domain"]=domain
            if kind=="OPAQUE":d["output"]={"type":"REF","shape":[]}
            with self.assertRaises(RegistryError):self.r.register_definition(d)
        self.assertEqual(self.cache.state()["history_entries"],0)

    def test_forged_ram_result_with_recomputed_value_digest(self):
        req=self.req();out=self.admit(req);key=subject_id(*req[:2])
        rev,_=self.cache._ram[key]
        forged=out.receipt
        forged["value"]["value"]=99;forged["value_sha256"]=c.value_id(forged["value"])
        c.result_id(req[0],req[1],forged) # shape valid, but not G04 observation
        self.cache._ram[key]=(rev,wire(forged))
        with self.assertRaisesRegex(CacheError,"RAM_RECEIPT_CORRUPT"):self.cache.execute(*req)
        self.assertNotIn(key,self.cache._ram)
        self.assertEqual(self.cache.execute(*req).path,"DURABLE_REVALIDATED")

    def test_bad_ram_bytes_fail_closed(self):
        req=self.req();self.admit(req);key=subject_id(*req[:2])
        rev,_=self.cache._ram[key];self.cache._ram[key]=(rev,b"{not canonical")
        with self.assertRaises(CacheError):self.cache.execute(*req)

    def test_source_subject_collision_no_overwrite(self):
        req=self.req();key=subject_id(*req[:2])
        original=self.r.set_source("VALUE",key,h("source"))
        with self.assertRaisesRegex(CacheError,"SOURCE_CACHE_COLLISION"):self.cache.execute(*req)
        self.assertEqual(self.r.dependency("VALUE",key)["revision_sha256"],original)

    def test_direct_cell_revocation_prevents_hit(self):
        req=self.req();self.admit(req);key=subject_id(*req[:2])
        self.r.revoke_cell(key)
        self.assertEqual(self.cache.execute(*req).path,"DIRECT_PROBATION")

    def test_foreign_delete_rejected(self):
        req=self.req();self.admit(req)
        other=self.req(owner=h("foreign"))
        with self.assertRaises(RegistryError):self.cache.delete(*other[:2])
        self.assertEqual(self.cache.execute(*req).path,"RAM_HIT")

    def test_unexpected_failure_not_silently_admitted(self):
        req=self.req()
        self.cache.execute(*req)
        with patch.object(self.r,"publish",side_effect=RegistryError("CORRUPT")):
            with self.assertRaisesRegex(RegistryError,"CORRUPT"):self.cache.execute(*req)

class Bounds(unittest.TestCase):
    def test_unique_pollution_no_durable_rows(self):
        with tempfile.TemporaryDirectory() as t,Registry(t,OWNER,initial_snapshot=SNAP) as r:
            d=definition();r.register_definition(d);cache=ExactCache(r,probe=True,history=8)
            start=r.storage_state()["records"]
            for i in range(100):
                self.assertEqual(cache.execute(*request(r,d,i)).path,"DIRECT_PROBATION")
            self.assertEqual(r.storage_state()["records"],start)
            self.assertEqual(cache.state()["ram_entries"],0)
            self.assertLessEqual(cache.state()["history_entries"],8)
            self.assertEqual(cache.execute(*request(r,d,0)).path,"DIRECT_PROBATION")

    def test_accounted_memory_and_entry_caps(self):
        with tempfile.TemporaryDirectory() as t,Registry(t,OWNER,initial_snapshot=SNAP) as r:
            d=definition();r.register_definition(d);cache=ExactCache(r,probe=True,history=7,entries=3,memory_bytes=3000)
            for i in range(40):
                req=request(r,d,i);cache.execute(*req);cache.execute(*req)
                s=cache.state()
                self.assertLessEqual(s["ram_entries"],3);self.assertLessEqual(s["history_entries"],7)
                self.assertLessEqual(s["accounted_python_bytes"],3000)
                self.assertLessEqual(s["accounted_high_water_bytes"],3000)
            print("G05_MEMORY_ACCOUNTING",cache.state())

    def test_durable_record_cap_explicit_direct_and_rollback(self):
        with tempfile.TemporaryDirectory() as t,Registry(t,OWNER,initial_snapshot=SNAP,rows=8) as r:
            d=definition();r.register_definition(d);cache=ExactCache(r,probe=True)
            for i in range(3):
                req=request(r,d,i);cache.execute(*req)
                self.assertEqual(cache.execute(*req).path,"DIRECT_ADMITTED")
            req=request(r,d,99);cache.execute(*req)
            self.assertEqual(cache.execute(*req).path,"DIRECT_CAPACITY")
            self.assertEqual(cache.execute(*req).receipt["value"]["value"],102)
            self.assertEqual(r.storage_state()["records"],8)
            self.assertEqual(cache.execute(*request(r,d,0)).path,"RAM_HIT")

    def test_actual_disk_page_cap_explicit_direct(self):
        with tempfile.TemporaryDirectory() as t,Registry(t,OWNER,initial_snapshot=SNAP,pages=16,rows=512,logical_bytes=524288) as r:
            d=definition();r.register_definition(d);cache=ExactCache(r,probe=True)
            observed=False
            for i in range(100):
                req=request(r,d,i);cache.execute(*req)
                if cache.execute(*req).path=="DIRECT_CAPACITY":
                    observed=True;break
            self.assertTrue(observed)
            self.assertLessEqual((Path(t)/DB).stat().st_size,16*4096)
            self.assertEqual(cache.execute(*request(r,d,0)).receipt["value"]["value"],3)
            print("G05_DISK_BOUND",r.storage_state())

    def test_invalid_caps(self):
        with tempfile.TemporaryDirectory() as t,Registry(t,OWNER,initial_snapshot=SNAP) as r:
            for opts in ({"history":0},{"entries":65},{"memory_bytes":262145},{"probe":1}):
                with self.assertRaises(RegistryError):ExactCache(r,**opts)

if __name__=="__main__":unittest.main()
