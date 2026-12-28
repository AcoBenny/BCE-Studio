"""G06: tests actual original FCR015 source worker in disposable workspaces."""
import copy
import hashlib
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

import carrier_demand as g
import exact_cell as c
import arena_fcr as fcr

def h(s):return hashlib.sha256(s.encode("ascii")).hexdigest()

SHIFT=list(range(1,8))+[0]
IDENTITY=list(range(8))

def packet():
    def fact(node,source,name,sign=1,rev=1):
        return {"node":node,"source":source,"fact":name,"revision":rev,"sign":sign}
    return {"nodes":["a","b","c"],"edges":[["a","b"],["a","c"]],
            "facts":[fact("b","lab-a","ready"),fact("c","lab-a","ready"),
                     fact("b","lab-a","negative",-1),fact("c","lab-a","negative",-1),
                     fact("b","lab-a","multi"),fact("c","lab-b","multi"),
                     fact("b","lab-a","contradiction"),fact("c","lab-b","contradiction",-1)]}

def create(workspace,initial=None):
    workspace.mkdir()
    with fcr.session(workspace,True) as a:
        out=a.call("import",{"packet":packet() if initial is None else initial,"confirm":True,
                              "second_brain":a.state()["second_brain"]})
    return out["second_brain"]

def snapshot(w):
    return {p.relative_to(w).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in w.rglob("*") if p.is_file()}

def direct_body(ref,fact="ready",budget=1000,variant="normal"):
    # Independently authored original format: no G06 lowering dependency.
    rules=[["step1","mid","state8",["input"],["state8"],"permute",["shift"]],
           ["step2","result","state8",["mid"],["state8"],"permute",["shift"]],
           ["alternative","result","state8",["input"],["state8"],"permute",
            ["shift","shift"] if variant=="normal" else ["identity"]]]
    return {"program":{"goal":"result","clues":[],"rules":rules,
                       "operators":{"shift":SHIFT.copy(),"identity":IDENTITY.copy()},"budget":budget},
            "memory":[{"input":"input","seeds":["a"],"fact":fact}],"second_brain":copy.deepcopy(ref)}

def demand(ref,fact="ready",budget=1000,variant="normal"):
    return {"schema":g.SCHEMA,"family":g.FAMILY,"goal":"result",
            "rules":[{"id":"step1","output":"mid","input":"input","operators":["shift"]},
                     {"id":"step2","output":"result","input":"mid","operators":["shift"]},
                     {"id":"alternative","output":"result","input":"input",
                      "operators":["shift","shift"] if variant=="normal" else ["identity"]}],
            "operators":{"shift":SHIFT.copy(),"identity":IDENTITY.copy()},
            "bindings":[{"input":"input","seeds":["a"],"fact":fact}],"budget":budget,
            "second_brain":copy.deepcopy(ref)}

def semantic(receipt):
    out=copy.deepcopy(receipt)
    # Only original solver wall clock is nondeterministic; preserve all other fields.
    out["result"].pop("elapsed_ns",None)
    return out

class Real(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.w=Path(cls.tmp.name)/"workspace"
        cls.ref=create(cls.w)
        (cls.w/"cognitive-memory.db").write_bytes(b"untouched C3 sentinel")
        cls.before=snapshot(cls.w)

    def tearDown(self):
        self.assertEqual(snapshot(self.w),self.before)
        self.assertFalse((self.w/fcr.NAME/"cognitive-memory.db").exists())

    def pair(self,fact="ready",budget=1000,variant="normal"):
        with fcr.session(self.w,False) as a:
            direct=a.call("goal",direct_body(self.ref,fact,budget,variant))
        with g.session(self.w) as a:
            self.assertEqual(a.current_reference(),self.ref)
            out=a.execute(demand(self.ref,fact,budget,variant))
        self.assertEqual(out["authority"],"REFERENCE_ONLY")
        self.assertEqual(semantic(out["original"]),semantic(direct))
        self.assertEqual(out["original"]["before"],out["original"]["second_brain"])
        return out["original"]["result"]

    def test_positive_all_producers_finite_witness_dedup(self):
        r=self.pair()
        self.assertEqual((r["status"],r["value"]),("OK",3))
        self.assertEqual(r["origins"],[h("lab-a")])
        self.assertEqual(r["metrics"]["duplicate_clues"],1)
        self.assertEqual(r["metrics"]["sparks"],3)
        self.assertEqual(r["metrics"]["producers"],3)
        self.assertEqual({x["rule"] for x in r["proof"]["result"]},{"step2","alternative"})
        self.assertIn(r["witness"]["result"]["rule"],{"step2","alternative"})
        self.assertEqual({tuple(x["evidence"]["path"]) for x in r["memory_evidence"]},{("a","b"),("a","c")})
        self.assertEqual(r["admitted_neural_cells"],0)

    def test_negative_sign_maps_to_zero(self):
        r=self.pair("negative")
        self.assertEqual((r["status"],r["value"]),("OK",2))
        self.assertEqual({x["evidence"]["sign"] for x in r["memory_evidence"]},{-1})

    def test_distinct_origins_preserved(self):
        r=self.pair("multi")
        self.assertEqual(r["status"],"OK")
        self.assertEqual(set(r["origins"]),{h("lab-a"),h("lab-b")})

    def test_late_alternative_conflict_not_pruned(self):
        r=self.pair(variant="conflict")
        self.assertEqual(r["status"],"CONFLICT")
        self.assertNotIn("value",r)
        self.assertEqual(r["node"],"result")

    def test_source_conflict_shape_preserved(self):
        r=self.pair("contradiction")
        self.assertEqual(r["status"],"CONFLICT")
        self.assertNotIn("value",r)
        self.assertEqual({x["sign"] for x in r["memory_evidence"]},{-1,1})

    def test_unknown_not_fabricated(self):
        r=self.pair("missing")
        self.assertEqual(r["status"],"UNKNOWN")
        self.assertNotIn("value",r)

    def test_budget_exhaustion_no_partial_value(self):
        for budget in (1,35):
            r=self.pair(budget=budget)
            self.assertEqual(r["status"],"HOLD")
            self.assertNotIn("value",r)
            self.assertLessEqual(r["work"],budget)

    def test_grounded_and_ungrounded_cycles(self):
        for grounded in (False,True):
            x=demand(self.ref)
            x["rules"]=[{"id":"loop1","output":"mid","input":"result","operators":["identity"]},
                        {"id":"loop2","output":"result","input":"mid","operators":["identity"]}]
            if grounded:x["rules"].append({"id":"ground","output":"mid","input":"input","operators":["identity"]})
            body={"program":{"goal":"result","clues":[],"rules":[
                ["loop1","mid","state8",["result"],["state8"],"permute",["identity"]],
                ["loop2","result","state8",["mid"],["state8"],"permute",["identity"]]],
                "operators":{"shift":SHIFT.copy(),"identity":IDENTITY.copy()},"budget":1000},
                "memory":[{"input":"input","seeds":["a"],"fact":"ready"}],"second_brain":self.ref}
            if grounded:body["program"]["rules"].append(["ground","mid","state8",["input"],["state8"],"permute",["identity"]])
            with fcr.session(self.w,False) as a:direct=a.call("goal",body)
            with g.session(self.w) as a:r=a.execute(x)["original"]
            self.assertEqual(semantic(r),semantic(direct))
            z=r["result"]
            self.assertEqual(z["status"],"OK" if grounded else "UNKNOWN")
            if grounded:
                self.assertEqual(z["value"],1)
                self.assertEqual(z["witness"]["mid"]["rule"],"ground")
                self.assertEqual({p["rule"] for p in z["proof"]["mid"]},{"ground","loop1"})
            else:self.assertNotIn("value",z)

    def test_four_bindings_preserve_original_order_and_evidence(self):
        x=demand(self.ref);body=direct_body(self.ref)
        for i in range(3):
            b={"input":"extra"+str(i),"seeds":["a"],"fact":"ready"}
            x["bindings"].append(copy.deepcopy(b));body["memory"].append(b)
        with fcr.session(self.w,False) as a:direct=a.call("goal",body)
        with g.session(self.w) as a:r=a.execute(x)["original"]
        self.assertEqual(semantic(r),semantic(direct))
        self.assertEqual(r["result"]["status"],"OK")
        self.assertEqual({e["input"] for e in r["result"]["memory_evidence"]},{"input","extra0","extra1","extra2"})

    def test_forged_current_ref_refused_before_dispatch(self):
        with g.session(self.w) as a:
            for field in ("owner_id","revision"):
                x=demand(self.ref);x["second_brain"][field]=h("foreign")
                if field=="revision":x["second_brain"]["provenance"]["sha256"]=h("foreign")
                with patch.object(a._original,"call",side_effect=AssertionError("dispatched")):
                    with self.assertRaises(ValueError):a.execute(x)

    def test_invalid_request_refused_before_dispatch(self):
        with g.session(self.w) as a:
            bad=demand(self.ref);bad["clues"]=[["input","state8",7,"fake",1]]
            with patch.object(a._original,"call",side_effect=AssertionError("dispatched")):
                with self.assertRaises(ValueError):a.execute(bad)

    def test_original_goal_pin_absence_or_corruption_fails_closed(self):
        with tempfile.TemporaryDirectory() as t,g.session(self.w) as a:
            p=Path(t)
            with patch.object(fcr,"APP",p):
                with self.assertRaisesRegex(g.DemandError,"FCR_SOURCE_UNAVAILABLE"):a.execute(demand(self.ref))
                (p/"fcr-goal-pins.json").write_text("{}",encoding="utf-8")
                with self.assertRaisesRegex(g.DemandError,"FCR_SOURCE_UNAVAILABLE"):a.execute(demand(self.ref))

    def test_session_after_exit_and_foreign_thread_refused(self):
        failures=[]
        with g.session(self.w) as a:
            def attempt():
                try:a.execute(demand(self.ref))
                except BaseException as e:failures.append(type(e))
            t=threading.Thread(target=attempt);t.start();t.join(5)
            self.assertFalse(t.is_alive())
            self.assertEqual(failures,[g.DemandError])
        with self.assertRaisesRegex(g.DemandError,"SESSION_NOT_LIVE"):a.execute(demand(self.ref))
        with self.assertRaisesRegex(g.DemandError,"SESSION_NOT_LIVE"):a.current_reference()

    def test_corrupted_original_receipt_rejected(self):
        with g.session(self.w) as a:
            actual=a.execute(demand(self.ref))["original"]
            for key in ("source_sha256","goal_source_sha256","second_brain"):
                fake=copy.deepcopy(actual);fake[key]=h("wrong")
                with patch.object(a._original,"call",return_value=fake):
                    with self.assertRaisesRegex(g.DemandError,"ORIGINAL_RECEIPT_IDENTITY"):a.execute(demand(self.ref))
            fake=copy.deepcopy(actual);fake["result"]["admitted_neural_cells"]=1
            with patch.object(a._original,"call",return_value=fake):
                with self.assertRaisesRegex(g.DemandError,"NEURAL_NOT_ADMITTED"):a.execute(demand(self.ref))

class Structure(unittest.TestCase):
    def setUp(self):
        # A shape-only placeholder for lowering tests; never used as authority.
        self.ref={"schema":g.sb.SCHEMA,"namespace":"fcr015-structured","owner_id":h("owner"),
                  "revision":h("revision"),"provenance":{"kind":"fcr015-db-sha256","sha256":h("revision")},
                  "authority":"REFERENCE_ONLY"}
        self.x=demand(self.ref)

    def test_lowering_identical_to_independent_original_format(self):
        body,digest=g.compile_demand(self.x)
        self.assertEqual(body,direct_body(self.ref))
        self.assertEqual(digest,g.compile_demand(copy.deepcopy(self.x))[1])
        body["program"]["rules"][0][-1][0]="changed"
        self.assertEqual(self.x["rules"][0]["operators"],["shift"])

    def test_order_and_budget_bind_identity(self):
        _,ident=g.compile_demand(self.x)
        for change in (lambda x:x["rules"].reverse(),lambda x:x.update(budget=500),
                       lambda x:x["bindings"][0].update(seeds=["a","b"])):
            y=copy.deepcopy(self.x);change(y)
            self.assertNotEqual(g.compile_demand(y)[1],ident)

    def test_reject_raw_clues_path_model_cache_fields(self):
        for key in ("clues","path","workspace","model","route","refs","cache_mode","ram_budget","program"):
            y=copy.deepcopy(self.x);y[key]="not accepted"
            with self.assertRaises(ValueError):g.compile_demand(y)

    def test_reject_path_like_names(self):
        for s in ("../a","a/b","C:\\model","\\\\host","/tmp/x",".","a..b","a."):
            y=copy.deepcopy(self.x);y["bindings"][0]["seeds"]=[s]
            with self.assertRaises(ValueError):g.compile_demand(y)

    def test_wrong_version_family_and_ref_shape(self):
        for field,value in (("schema","wrong"),("family","neural")):
            y=copy.deepcopy(self.x);y[field]=value
            with self.assertRaises(ValueError):g.compile_demand(y)
        for key,val in (("namespace","arena-r2"),("authority","OWNER"),("owner_id","wrong")):
            y=copy.deepcopy(self.x);y["second_brain"][key]=val
            with self.assertRaises(ValueError):g.compile_demand(y)

    def test_invalid_permutation_bool_and_unbound(self):
        for values in ([0]*8,[True]+list(range(1,8)),list(range(7))):
            y=copy.deepcopy(self.x);y["operators"]["shift"]=values
            with self.assertRaises(ValueError):g.compile_demand(y)
        y=copy.deepcopy(self.x);y["rules"][0]["operators"]=["absent"]
        with self.assertRaises(ValueError):g.compile_demand(y)

    def test_rule_duplicate_and_input_overwrite(self):
        for key,value in (("id","step1"),("output","input")):
            y=copy.deepcopy(self.x);y["rules"][1][key]=value
            with self.assertRaises(ValueError):g.compile_demand(y)

    def test_duplicate_input_and_binding_count(self):
        for n in (2,5):
            y=copy.deepcopy(self.x);y["bindings"]=[copy.deepcopy(y["bindings"][0]) for _ in range(n)]
            with self.assertRaises(ValueError):g.compile_demand(y)

    def test_invalid_budget_bool_bounds(self):
        for v in (0,2001,True,"100"):
            y=copy.deepcopy(self.x);y["budget"]=v
            with self.assertRaises(ValueError):g.compile_demand(y)

    def test_oversized_and_invalid_json_type(self):
        for v in ("x"*30000,3.14,object()):
            y=copy.deepcopy(self.x);y["goal"]=v
            with self.assertRaises(ValueError):g.compile_demand(y)

    def test_count_caps(self):
        for field,val in (("rules",[self.x["rules"][0]]*17),
                          ("operators",{str(i):SHIFT for i in range(9)})):
            y=copy.deepcopy(self.x);y[field]=val
            with self.assertRaises(ValueError):g.compile_demand(y)
        y=copy.deepcopy(self.x);y["bindings"][0]["seeds"]=["a"]*9
        with self.assertRaises(ValueError):g.compile_demand(y)

class Stateful(unittest.TestCase):
    def test_revision_change_original_import_stale_then_current(self):
        with tempfile.TemporaryDirectory() as t:
            w=Path(t)/"workspace";old=create(w)
            with fcr.session(w,False) as a:
                new=a.call("import",{"packet":{"facts":[{"node":n,"source":"lab-a","fact":"ready",
                    "revision":2,"sign":-1} for n in ("b","c")]},"confirm":True,"second_brain":old})["second_brain"]
            self.assertNotEqual(new,old)
            before=snapshot(w)
            with g.session(w) as a:
                with self.assertRaises(ValueError):a.execute(demand(old))
                self.assertEqual(a.current_reference(),new)
                r=a.execute(demand(new))["original"]["result"]
                self.assertEqual((r["status"],r["value"]),("OK",2))
                self.assertEqual({x["evidence"]["revision"] for x in r["memory_evidence"]},{2})
            self.assertEqual(snapshot(w),before)

    def test_foreign_workspace_and_empty_store_refused(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);a=root/"a";b=root/"b";empty=root/"empty"
            first=create(a);second=create(b)
            self.assertNotEqual(first["owner_id"],second["owner_id"])
            before=snapshot(b)
            with g.session(b) as s:
                with self.assertRaises(ValueError):s.execute(demand(first))
            self.assertEqual(snapshot(b),before)
            empty.mkdir()
            with fcr.session(empty,True):pass
            before=snapshot(empty)
            with g.session(empty) as s:
                with self.assertRaises(g.DemandError):s.current_reference()
                with self.assertRaises(g.DemandError):s.execute(demand(second))
            self.assertEqual(snapshot(empty),before)

    def test_incomplete_original_scope_hold(self):
        with tempfile.TemporaryDirectory() as t:
            w=Path(t)/"workspace"
            nodes=["a"]+["n"+str(i) for i in range(127)]
            ref=create(w,{"nodes":nodes,"edges":[["a",n] for n in nodes[1:]],"facts":[
                {"node":"n0","source":"lab-a","fact":"ready","revision":1,"sign":1}]})
            with fcr.session(w,False) as a:
                ref=a.call("import",{"packet":{"nodes":["extra"],"edges":[["a","extra"]]},
                                    "confirm":True,"second_brain":ref})["second_brain"]
            before=snapshot(w)
            with fcr.session(w,False) as a:direct=a.call("goal",direct_body(ref))
            with g.session(w) as a:r=a.execute(demand(ref))["original"]
            self.assertEqual(semantic(r),semantic(direct))
            self.assertEqual(r["result"]["status"],"HOLD")
            self.assertEqual(r["result"]["reason"],"incomplete memory scope")
            self.assertNotIn("value",r["result"])
            self.assertEqual(snapshot(w),before)

if __name__=="__main__":unittest.main()
