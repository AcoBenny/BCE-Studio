"""G07 focused tests; no previous suite replay."""
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import bounded_registry as g04
import exact_cell as c
import ripple_invalidation as ripple
from test_bounded_registry import h, OWNER, SNAP, definition, request, publish, BAD


class RippleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "registry"
        self.root.mkdir()
        self.r = g04.Registry(self.root, OWNER, initial_snapshot=SNAP)
        self.addCleanup(lambda: self.r.close())
        self.d = definition()
        self.r.register_definition(self.d)

    def source(self, name, kind="VALUE", obs="A"):
        key = h(name)
        self.r.set_source(kind, key, h(obs))
        return self.r.dependency(kind, key)

    def change(self, name, obs="B", kind="VALUE", dep=None):
        return {"kind": kind, "key": h(name), "observation": None if obs is None else h(obs),
                "expected_revision": None if dep is None else dep["revision_sha256"]}

    def apply(self, changes, **kwargs):
        options = {"source_scope": ripple.SCOPE, "expected_snapshot": self.r.snapshot(), **kwargs}
        return ripple.apply_delta(self.r, changes=changes, **options)

    def cell(self, name, deps=(), a=2, b=3):
        return publish(self.r, name, self.d, deps, a, b)

    def dep(self, key):
        return self.r.dependency("VALUE", key)

    def miss(self, key):
        with self.assertRaises(g04.RegistryError):
            self.r.read(key)

    def reopen(self):
        self.r.close()
        self.r = g04.Registry(self.root, OWNER)

    def image(self):
        # Complete bounded logical state, including monotonic clock and tombstones.
        return tuple(tuple(tuple(row) for row in self.r._db.execute("SELECT * FROM " + table +
                     " ORDER BY " + order)) for table, order in
                     (("meta","id"),("defs","id"),("facts","kind,key"),
                      ("cells","subject"),("edges","subject,kind,key")))

    def reject_unchanged(self, changes, reason, **opts):
        before = self.image()
        with self.assertRaisesRegex(g04.RegistryError, reason):
            self.apply(changes, **opts)
        self.assertEqual(self.image(), before)

    def test_exact_transitive_diamond_and_unrelated(self):
        s = self.source("s")
        a = self.cell("a", [s], 8, 2)
        b = self.cell("b", [self.dep(a)], 10, 4)
        d = self.cell("d", [self.dep(a)], 10, 6)
        e = self.cell("e", [self.dep(b), self.dep(d)], 14, 16)
        u = self.cell("u", a=-5, b=3)
        self.assertEqual(self.r.read(e)["value"]["value"], 30)
        receipt = self.apply([self.change("s", dep=s)])
        self.assertEqual(receipt["invalidated"], sorted([a,b,d,e]))
        self.assertEqual(receipt["nodes"], 5)
        self.assertEqual(receipt["stream_rows"], 5)
        for key in (a,b,d,e): self.miss(key)
        self.reopen()
        for key in (a,b,d,e): self.miss(key)
        self.assertEqual(self.r.read(u)["value"]["value"], -2)
        new = self.r.dependency("VALUE",h("s"))
        self.assertNotEqual(new,s)
        a = self.cell("a",[new],9,2)
        self.assertEqual(self.r.read(a)["value"]["value"],11)

    def test_alternative_producer_retires_absence_and_range(self):
        p = self.source("producer-one")
        n = self.source("no-other-producer","ABSENCE")
        rg = self.source("all-producers-range","RANGE")
        a = self.cell("result",[p,n,rg],1,2)
        child = self.cell("downstream",[self.dep(a)],3,4)
        untouched = self.cell("producer-only",[p],1,0)
        old = request(self.r,self.d,[p,n,rg],1,2)
        # New alternative producer is an actual new G04 VALUE observation.
        receipt = self.apply([self.change("producer-two", "different")])
        self.assertEqual(set(receipt["invalidated"]),{a,child})
        self.assertEqual({(k,key) for k,key,_ in receipt["retired_negatives"]},
                         {("ABSENCE",n["id_sha256"]),("RANGE",rg["id_sha256"])})
        for key in (a,child): self.miss(key)
        self.assertEqual(self.r.read(untouched)["value"]["value"],1)
        for dep in (n,rg):
            with self.assertRaises(g04.RegistryError):
                self.r.dependency(dep["kind"],dep["id_sha256"])
        with self.assertRaises(g04.RegistryError): self.r.publish(a,*old)
        # No synthesized absence or resolution from producer count.
        self.assertNotIn("value",receipt)

    def test_multi_root_union_and_negative_retired_once(self):
        a,b = self.source("a"),self.source("b")
        n = self.source("n","ABSENCE")
        key = self.cell("result",[a,b,n])
        out = self.apply([self.change("b",dep=b),self.change("a",dep=a)])
        self.assertEqual(out["invalidated"],[key])
        self.assertEqual(len(out["source_revisions"]),2)
        self.assertEqual(len(out["retired_negatives"]),1)
        self.assertEqual(out["stream_rows"],4)
        self.miss(key)

    def test_aba_revisions_not_reusable(self):
        a = self.source("a")
        prior = request(self.r,self.d,[a])
        key = self.cell("cell",[a])
        self.apply([self.change("a","B",dep=a)])
        b = self.r.dependency("VALUE",h("a"))
        self.apply([self.change("a","A",dep=b)])
        anew = self.r.dependency("VALUE",h("a"))
        self.assertEqual(len({a["revision_sha256"],b["revision_sha256"],anew["revision_sha256"]}),3)
        self.reject_unchanged([self.change("a",dep=a)],"STALE_SOURCE_REVISION")
        with self.assertRaises(g04.RegistryError): self.r.publish(key,*prior)
        self.miss(key)

    def test_retire_reactivate_aba_and_tombstone_guard(self):
        a = self.source("a")
        k = self.cell("cell",[a])
        retired = self.apply([self.change("a",None,dep=a)])["source_revisions"][0][2]
        self.miss(k)
        self.reject_unchanged([self.change("a","A")],"STALE_SOURCE_REVISION")
        self.apply([self.change("a","A",dep={"revision_sha256":retired})])
        self.assertNotEqual(a,self.r.dependency("VALUE",h("a")))

    def test_noop_preserves_revision_clock_and_negatives(self):
        a = self.source("a")
        n = self.source("n","RANGE")
        key = self.cell("key",[a,n])
        before = self.image()
        receipt = self.apply([self.change("a","A",dep=a)])
        self.assertEqual(receipt["source_revisions"],[("VALUE",h("a"),a["revision_sha256"])])
        self.assertEqual(receipt["invalidated"],[])
        self.assertEqual(receipt["stream_rows"],0)
        self.assertEqual(self.image(),before)
        self.assertEqual(self.r.read(key)["value"]["value"],5)

    def test_negative_reattest_separate_transaction(self):
        a = self.source("a")
        n = self.source("n","ABSENCE")
        self.reject_unchanged([self.change("a",dep=a),self.change("n",kind="ABSENCE",dep=n)],
                              "NEGATIVE_REATTEST_SEPARATELY")
        out = self.apply([self.change("a",dep=a)])
        retired = out["retired_negatives"][0][2]
        self.apply([self.change("n","A","ABSENCE",{"revision_sha256":retired})])
        self.assertNotEqual(self.r.dependency("ABSENCE",h("n")),n)

    def test_explicit_range_revision_invalidates_only_dependents(self):
        n = self.source("n","RANGE")
        a = self.source("a","ABSENCE")
        k = self.cell("k",[n])
        u = self.cell("u",[a])
        self.apply([self.change("n",kind="RANGE",dep=n)])
        self.miss(k)
        self.assertEqual(self.r.read(u)["value"]["value"],5)

    def test_missing_dependency_no_receipt_and_missing_retire_refused(self):
        missing = {"kind":"ABSENCE","id_sha256":h("m"),"revision_sha256":h("fake")}
        with self.assertRaises(g04.RegistryError): self.r.publish(h("x"),*request(self.r,self.d,[missing]))
        self.reject_unchanged([self.change("m",None,"ABSENCE")],"UNKNOWN_SOURCE")

    def test_cycles_rejected_and_valid_graph_still_invalidates(self):
        src = self.source("source")
        a = self.cell("a",[src])
        b = self.cell("b",[self.dep(a)])
        before = self.image()
        for dependency in (self.dep(a),self.dep(b)):
            with self.assertRaisesRegex(g04.RegistryError,"CYCLE"):
                self.r.publish(a,*request(self.r,self.d,[dependency]))
            self.assertEqual(self.image(),before)
        self.assertEqual(set(self.apply([self.change("source",dep=src)])["invalidated"]),{a,b})

    def test_fanout_boundary_and_atomic_hold(self):
        s = self.source("s")
        keys = [self.cell("k"+str(i),[s]) for i in range(3)]
        changes = [self.change("s",dep=s)]
        self.reject_unchanged(changes,"RIPPLE_FANOUT_CAP",fanout=2)
        self.assertEqual(self.apply(changes,fanout=3)["invalidated"],sorted(keys))

    def test_stream_counts_duplicate_edges(self):
        s = self.source("s")
        a = self.cell("a",[s])
        b = self.cell("b",[s])
        d = self.cell("d",[self.dep(a),self.dep(b)])
        changes = [self.change("s",dep=s)]
        self.reject_unchanged(changes,"RIPPLE_STREAM_CAP",stream=3)
        out = self.apply(changes,stream=4)
        self.assertEqual(out["stream_rows"],4)
        self.assertEqual(set(out["invalidated"]),{a,b,d})

    def test_negative_scan_stream_bound(self):
        for i in range(3): self.source("n"+str(i),"ABSENCE")
        changes = [self.change("new")]
        self.reject_unchanged(changes,"RIPPLE_STREAM_CAP",stream=2)
        out = self.apply(changes,stream=3)
        self.assertEqual(len(out["retired_negatives"]),3)

    def test_node_cap_includes_negative_roots(self):
        s = self.source("s")
        self.source("n","RANGE")
        a = self.cell("a",[s])
        b = self.cell("b",[self.dep(a)])
        changes = [self.change("s",dep=s)]
        self.reject_unchanged(changes,"RIPPLE_NODE_CAP",nodes=3)
        self.assertEqual(self.apply(changes,nodes=4)["nodes"],4)

    def test_injected_failure_after_drop_and_first_revision_rolls_back(self):
        a,b = self.source("a"),self.source("b")
        n = self.source("n","ABSENCE")
        key = self.cell("key",[a,b,n])
        before = self.image()
        orig = self.r._write_fact
        changes = [self.change("a",dep=a),self.change("b",dep=b)]
        def fail(k, key, origin, active, obs):
            revision = orig(k,key,origin,active,obs)
            if origin == "SOURCE" and key == h("b"):
                raise g04.RegistryError("INJECTED_AFTER_WRITE")
            return revision
        with patch.object(self.r,"_write_fact",side_effect=fail):
            self.reject_unchanged(changes,"INJECTED_AFTER_WRITE")
        self.reopen()
        self.assertEqual(self.image(),before)
        self.assertEqual(self.r.read(key)["value"]["value"],5)
        self.assertEqual(self.apply(changes)["invalidated"],[key])

    def test_budget_failure_after_full_plan_rolls_back(self):
        a = self.source("a")
        k = self.cell("k",[a])
        before = self.image()
        budget = self.r._budget
        def fail():
            budget()
            raise g04.RegistryError("INJECTED_COMMIT_GATE")
        with patch.object(self.r,"_budget",side_effect=fail):
            self.reject_unchanged([self.change("a",dep=a)],"INJECTED_COMMIT_GATE")
        self.reopen()
        self.assertEqual(self.image(),before)
        self.assertEqual(self.r.read(k)["value"]["value"],5)

    def test_bad_second_change_no_partial_first_change(self):
        a,b = self.source("a"),self.source("b")
        self.reject_unchanged([self.change("a",dep=a), self.change("b")],"STALE_SOURCE_REVISION")
        self.assertEqual(self.r.dependency("VALUE",h("a")),a)

    def test_scope_and_snapshot_guard(self):
        changes = [self.change("a")]
        self.reject_unchanged(changes,"HOLD_UNPROVEN_SOURCE_COMPLETENESS",source_scope="FCR015")
        self.reject_unchanged(changes,"STALE_SNAPSHOT",expected_snapshot=h("wrong"))

    def test_forged_source_cell_and_duplicate_change(self):
        k = self.cell("derived")
        self.reject_unchanged([self.change("derived",dep=self.dep(k))],"SOURCE_CELL_COLLISION")
        a = self.change("a")
        self.reject_unchanged([a,copy.deepcopy(a)],"DUPLICATE_CHANGE")

    def test_bounds_and_malformed(self):
        before = self.image()
        for inp, opts in (
            ([],{}), ([self.change(str(i)) for i in range(17)],{}),
            ([self.change("a")],{"fanout":True}),
            ([self.change("a")],{"stream":513}),
            ([self.change("a")],{"nodes":0}),
            ([{"kind":"VALUE"}],{}),
            ([{**self.change("a"),"observation":"bad"}],{}),
            ([{**self.change("a"),"path":"FCR.db"}],{}),
        ):
            with self.assertRaises(BAD): self.apply(inp,**opts)
            self.assertEqual(self.image(),before)

    def test_actual_original_fcr_fixture_not_modified_on_refusal_or_apply(self):
        # Reuse G06 fixture construction only, not its suite. Actual original
        # FCR import happens before G07. No FCR receipt becomes a G04 source.
        from test_carrier_demand import create, snapshot
        original = Path(self.tmp.name)/"original"
        ref = create(original)
        self.assertTrue(ref["revision"])
        before = snapshot(original)
        self.assertTrue(before)
        self.reject_unchanged([self.change("external")],"HOLD_UNPROVEN_SOURCE_COMPLETENESS",
                              source_scope="FCR015")
        self.apply([self.change("local")])
        self.assertEqual(snapshot(original),before)


if __name__ == "__main__":
    unittest.main()
