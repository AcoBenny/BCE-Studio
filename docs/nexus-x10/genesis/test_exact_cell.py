"""G03 tests: fixed reference values, rejected records, adversarial mutations."""
import copy
import hashlib
import itertools
import json
import unittest
from fractions import Fraction

import exact_cell as c


def sha(s):
    return hashlib.sha256(s.encode("ascii")).hexdigest()


def val(t, value):
    return {"type": t, "value": value}


def spec(t):
    return {"type": t, "shape": []}


def dep(kind="VALUE", name="dep", rev="r1"):
    return {"kind": kind, "id_sha256": sha(name), "revision_sha256": sha(rev)}


def effect(mode="READ", name="effect", rev="r1"):
    return {"mode": mode, "id_sha256": sha(name), "revision_sha256": sha(rev)}


def definition(op="i64.add", *, kind="PURE"):
    # Fixture declares expected identities; actual code custody checked by CI.
    if kind == "PURE":
        domain, ins, out = {
            "i64.add": ("I64_CHECKED_V1", ["I64","I64"], "I64"),
            "i64.sub": ("I64_CHECKED_V1", ["I64","I64"], "I64"),
            "i64.mul": ("I64_CHECKED_V1", ["I64","I64"], "I64"),
            "i64.div_floor": ("I64_CHECKED_V1", ["I64","I64"], "I64"),
            "i64.add_const": ("I64_CHECKED_V1", ["I64"], "I64"),
            "i64.eq": ("I64_CHECKED_V1", ["I64","I64"], "BOOL"),
            "bool.not": ("BOOL_V1", ["BOOL"], "BOOL"),
            "rat.add": ("RAT_I64_NORMAL_V1", ["RAT","RAT"], "RAT"),
            "rat.mul": ("RAT_I64_NORMAL_V1", ["RAT","RAT"], "RAT"),
        }[op]
    else:
        domain, ins, out = (("EXTERNAL_EFFECT_V1", ["REF"], "I64") if kind=="EFFECT"
                            else ("OPAQUE_NEURAL_V1", ["REF"], "REF"))
    return {"schema": c.SCHEMA, "scope": c.SCOPE, "kind":kind,
            "domain": domain, "op":op, "revision_sha256":sha("definition-r1"),
            "code_sha256":sha("fixture-code"), "abi_sha256":sha("fixture-abi"),
            "runtime_sha256":sha("fixture-runtime"), "policy_sha256":sha("fixture-policy"),
            "device":"CPU" if kind!="OPAQUE" else "GPU",
            "inputs":[spec(t) for t in ins], "output":spec(out),
            "parameters":{"constant":val("I64",3)} if op=="i64.add_const" else {}}


def opaque():
    return {k: ("Rapid" if k=="role" else sha(k)) for k in sorted(c.OPAQUE_KEYS)}


def invocation(d, values, *, deps=None, effects=None, opaque_binding=None):
    return {"schema":c.CALL_SCHEMA, "scope":c.SCOPE,
            "definition_sha256":c.definition_id(d), "owner_sha256":sha("owner"),
            "snapshot_sha256":sha("snapshot-r1"),
            "inputs":[{"type":v["type"], "value_sha256":c.value_id(v)} for v in values],
            "dependencies":copy.deepcopy([] if deps is None else deps),
            "effects":copy.deepcopy([] if effects is None else effects),
            "opaque_binding":copy.deepcopy(opaque_binding)}


def current(inv):
    # Test authority fixture ONLY; real owner must obtain independent current refs.
    result={k:copy.deepcopy(inv[k]) for k in
            ("definition_sha256", "owner_sha256", "snapshot_sha256", "dependencies", "effects")}
    return {"schema":c.CONTEXT_SCHEMA, "scope":c.SCOPE, **result}


def evaluate(d, values):
    inv=invocation(d, values)
    return c.reference_evaluate(d, inv, values, current=current(inv))


class Positive(unittest.TestCase):
    def test_pure_integer_cases(self):
        for op, args, expected in [
            ("i64.add", [3,4],7),("i64.sub",[3,4],-1),("i64.mul",[-7,6],-42),
            ("i64.div_floor",[-7,3],-3),("i64.div_floor",[7,-3],-3),
            ("i64.add_const",[11],14),
        ]:
            with self.subTest(op=op,args=args):
                r=evaluate(definition(op),[val("I64",x) for x in args])
                self.assertEqual((r["status"],r["value"]),("EXACT",val("I64",expected)))

    def test_checked_integer_boundary(self):
        cases=[(c.MIN_I64,0,c.MIN_I64),(c.MAX_I64,0,c.MAX_I64),(-1,1,0)]
        for a,b,want in cases:
            self.assertEqual(evaluate(definition(),[val("I64",a),val("I64",b)])["value"],val("I64",want))

    def test_bool_output_not_integer(self):
        r=evaluate(definition("i64.eq"),[val("I64",5),val("I64",5)])
        self.assertEqual(r["value"],val("BOOL",True))
        self.assertIs(type(r["value"]["value"]),bool)
        self.assertEqual(evaluate(definition("bool.not"),[val("BOOL",True)])["value"],val("BOOL",False))

    def test_rational_canonical(self):
        a,b=val("RAT",[1,6]),val("RAT",[-1,3])
        self.assertEqual(evaluate(definition("rat.add"),[a,b])["value"],val("RAT",[-1,6]))
        self.assertEqual(evaluate(definition("rat.mul"),[a,b])["value"],val("RAT",[-1,18]))
        self.assertEqual(evaluate(definition("rat.add"),[a,val("RAT",[-1,6])])["value"],val("RAT",[0,1]))

    def test_rational_reduction_before_bound(self):
        m=c.MAX_I64
        r=evaluate(definition("rat.mul"),[val("RAT",[m,1]),val("RAT",[1,m])])
        self.assertEqual(r["value"],val("RAT",[1,1]))

    def test_independent_integer_cases(self):
        ops={"i64.add":lambda a,b:a+b,"i64.sub":lambda a,b:a-b,"i64.mul":lambda a,b:a*b,
             "i64.div_floor":lambda a,b:a//b}
        count=0
        for op, oracle in ops.items():
            d=definition(op)
            for a,b in itertools.product(range(-5,6),[-7,-1,0,1,7]):
                if op=="i64.div_floor" and b==0: continue
                r=evaluate(d,[val("I64",a),val("I64",b)])
                self.assertEqual(r["value"],val("I64",oracle(a,b)))
                count+=1
        self.assertEqual(count,209)

    def test_independent_rational_cases(self):
        # Direct rational cross-multiply oracle, independent of production Fraction.
        count=0
        for a,b in itertools.product([(0,1),(1,3),(-1,2),(2,5)],repeat=2):
            for op in ("rat.add","rat.mul"):
                r=evaluate(definition(op),[val("RAT",list(a)),val("RAT",list(b))])
                self.assertEqual(r["status"],"EXACT")
                n,d=r["value"]["value"]
                x,y = (a[0]*b[1]+b[0]*a[1],a[1]*b[1]) if op=="rat.add" else (a[0]*b[0],a[1]*b[1])
                self.assertEqual(n*y,x*d)
                self.assertTrue(d>0)
                count+=1
        self.assertEqual(count,32)

    def test_reference_witness_and_recompute(self):
        d=definition(); vals=[val("I64",1),val("I64",2)]; inv=invocation(d,vals)
        r=c.reference_evaluate(d,inv,vals,current=current(inv))
        self.assertTrue(c.verify_reference_result(d,inv,vals,current=current(inv),result=r))
        self.assertEqual(r["authority"],c.AUTHORITY)
        self.assertEqual(c.validate_result(d,inv,r),r)
        self.assertEqual(len(c.result_id(d,inv,r)),64)

    def test_non_value_statuses_are_not_results(self):
        d=definition(); vals=[val("I64",1),val("I64",2)]; inv=invocation(d,vals)
        for status,reason,refs in [
            ("UNKNOWN","INSUFFICIENT_EVIDENCE",[]),
            ("CONFLICT","INCOMPATIBLE_EVIDENCE",sorted([sha("one"),sha("two")])),
            ("HOLD","CAPABILITY_UNAVAILABLE",[]),
            ("FAILED","UNKNOWN_EFFECT",[]),
        ]:
            r=c.status_receipt(d,inv,status,reason,refs)
            self.assertEqual(r["status"],status)
            self.assertIsNone(r["value"]); self.assertIsNone(r["value_sha256"])
            self.assertFalse(c.verify_reference_result(d,inv,vals,current=current(inv),result=r))

    def test_opaque_descriptive_observation(self):
        d=definition("model.generate",kind="OPAQUE"); vals=[val("REF",sha("request"))]
        inv=invocation(d,vals,opaque_binding=opaque())
        r=c.opaque_observation(d,inv,val("REF",sha("response")),[sha("declared-receipt")])
        self.assertEqual(r["status"],"NEURAL")
        self.assertEqual(r["authority"],c.AUTHORITY)
        self.assertEqual(r["reason"],"OPAQUE_OBSERVATION_UNVERIFIED")
        self.assertFalse(c.verify_reference_result(d,inv,vals,current=current(inv),result=r))


class WireAndIdentity(unittest.TestCase):
    def test_wire_c13_convention_and_key_permutation(self):
        expected=b'{"a":1,"z":"\\u00e9"}'
        self.assertEqual(c.canonical_bytes({"z":"é","a":1}),expected)
        self.assertEqual(c.load_canonical(expected),{"a":1,"z":"é"})
        self.assertEqual(c.canonical_bytes({"a":1,"z":"é"}),expected)

    def test_type_and_delimiter_attack(self):
        # Demonstrate the defective untyped/concatenated schemes, then actual controls.
        self.assertEqual(str(1),str("1"))
        self.assertEqual("ab"+"c","a"+"bc")
        self.assertNotEqual(c.canonical_bytes(["ab","c"]),c.canonical_bytes(["a","bc"]))
        self.assertNotEqual(c.value_id(val("I64",1)),c.value_id(val("BOOL",True)))
        self.assertNotEqual(c.value_id(val("I64",1)),c.value_id(val("RAT",[1,1])))

    def test_definition_all_identity_components(self):
        d=definition(); base=c.definition_id(d)
        for field in ("revision_sha256","code_sha256","abi_sha256","runtime_sha256","policy_sha256"):
            mutant=copy.deepcopy(d); mutant[field]=sha("altered-"+field)
            self.assertNotEqual(c.definition_id(mutant),base)
        self.assertEqual(c.definition_id(dict(reversed(list(d.items())))),base)
        self.assertNotEqual(c.definition_id(definition("i64.sub")),base)

    def test_parameter_identity(self):
        d=definition("i64.add_const"); mutant=copy.deepcopy(d)
        mutant["parameters"]["constant"]=val("I64",4)
        self.assertNotEqual(c.definition_id(d),c.definition_id(mutant))

    def test_ordered_inputs_even_for_add(self):
        d=definition(); a=val("I64",1); b=val("I64",2)
        i,j=invocation(d,[a,b]),invocation(d,[b,a])
        self.assertNotEqual(c.invocation_id(d,i),c.invocation_id(d,j))
        self.assertEqual(c.reference_evaluate(d,i,[a,b],current=current(i))["value"],
                         c.reference_evaluate(d,j,[b,a],current=current(j))["value"])

    def test_owner_revision_dependency_identity(self):
        d=definition(); vals=[val("I64",1),val("I64",2)]
        base=invocation(d,vals,deps=[dep("ABSENCE")])
        key=c.invocation_id(d,base)
        for k in ("owner_sha256","snapshot_sha256"):
            m=copy.deepcopy(base); m[k]=sha("other")
            self.assertNotEqual(c.invocation_id(d,m),key)
        for kind in ("VALUE","RANGE"):
            m=copy.deepcopy(base); m["dependencies"]=[dep(kind)]
            self.assertNotEqual(c.invocation_id(d,m),key)
        m=copy.deepcopy(base); m["dependencies"][0]["revision_sha256"]=sha("r2")
        self.assertNotEqual(c.invocation_id(d,m),key)

    def test_effect_order_and_revision_identity(self):
        d=definition("external.read",kind="EFFECT"); vals=[val("REF",sha("arg"))]
        effects=[effect("READ","a"),effect("WRITE","b")]
        a=invocation(d,vals,effects=effects); b=invocation(d,vals,effects=effects[::-1])
        self.assertNotEqual(c.invocation_id(d,a),c.invocation_id(d,b))
        b=copy.deepcopy(a); b["effects"][0]["revision_sha256"]=sha("r2")
        self.assertNotEqual(c.invocation_id(d,a),c.invocation_id(d,b))

    def test_opaque_all_binding_fields_required_and_hashed(self):
        d=definition("model.generate",kind="OPAQUE"); vals=[val("REF",sha("request"))]
        inv=invocation(d,vals,opaque_binding=opaque()); key=c.invocation_id(d,inv)
        for k in c.OPAQUE_KEYS:
            m=copy.deepcopy(inv)
            m["opaque_binding"][k]="Mediu" if k=="role" else sha("different")
            self.assertNotEqual(c.invocation_id(d,m),key)
            del m["opaque_binding"][k]
            with self.assertRaises(c.ContractError):
                c.invocation_id(d,m)

    def test_domains_separated(self):
        v=val("I64",1)
        self.assertEqual(c.value_id(v),hashlib.sha256(b"GENESIS-VALUE-1\x00"+c.canonical_bytes(v)).hexdigest())
        self.assertNotEqual(c.value_id(v),hashlib.sha256(c.canonical_bytes(v)).hexdigest())

    def test_result_binding_changes_by_owner(self):
        d=definition(); vals=[val("I64",1),val("I64",2)]; a=invocation(d,vals)
        r=c.reference_evaluate(d,a,vals,current=current(a))
        b=copy.deepcopy(a); b["owner_sha256"]=sha("other-owner")
        with self.assertRaises(c.ContractError):
            c.validate_result(d,b,r)


class NegativeAndAdversarial(unittest.TestCase):
    def test_reject_duplicate_nested_keys_and_noncanonical(self):
        for raw in [b'{"x":{"a":1,"a":2}}',b'{"x":1,"x":2}',b'{ "a":1}',b'{"z":0,"a":1}',
                    b'-0',b'[1.0]',b'[1e0]',b'[NaN]',b'[Infinity]',b'[-Infinity]',
                    b'{"a":"\\ud800"}', b'\xff', b'{']:
            with self.subTest(raw=raw):
                with self.assertRaises(c.ContractError): c.load_canonical(raw)

    def test_adversarial_resource_bounds(self):
        cyclic=[]; cyclic.append(cyclic)
        over_depth=0
        for _ in range(c.MAX_DEPTH+2): over_depth=[over_depth]
        # All maps/strings individually within caps; aggregate byte ceiling rejects.
        over_bytes=[{"k"+str(j):"漢"*85 for j in range(32)} for _ in range(3)]
        for value in [cyclic,over_depth,[0]*(c.MAX_CONTAINER+1),"x"*(c.MAX_TEXT+1),
                      over_bytes,[list(range(64)) for _ in range(64)],1<<10000]:
            with self.subTest(kind=type(value).__name__):
                with self.assertRaises(c.ContractError): c.canonical_bytes(value)
        with self.assertRaises(c.ContractError): c.load_canonical(b" "* (c.MAX_RECORD_BYTES+1))
        with self.assertRaises(c.ContractError): c.load_canonical(b"["*4000+b"0"+b"]"*4000)

    def test_reject_duck_types_and_bad_unicode(self):
        class Pretend(dict): pass
        for v in [Pretend(a=1),set(),(1,2),1.0,float("nan"),"\ud800"]:
            with self.assertRaises(c.ContractError): c.canonical_bytes(v)

    def test_typed_values_reject_wrong_semantics(self):
        for v in [val("I64",True),val("I64",1.0),val("I64",c.MAX_I64+1),
                  val("BOOL",1),val("RAT",[2,4]),val("RAT",[0,2]),val("RAT",[1,0]),
                  val("RAT",[1,-2]),val("RAT",[True,1]),val("REF","not-a-digest"),val("OTHER",0)]:
            with self.assertRaises(c.ContractError): c.value_id(v)

    def test_bad_definition_or_version(self):
        d=definition()
        for field,value in [
            ("schema","BCE-GENESIS-CELL-0"),("scope","ORIGINAL_BCE"),("kind","UNKNOWN"),
            ("domain","FLOAT"),("op","os.system"),("code_sha256","f"*63),
            ("device","GPU"),("output",spec("BOOL")),("parameters",{"unused":val("I64",1)}),
        ]:
            m=copy.deepcopy(d);m[field]=value
            with self.subTest(field=field):
                with self.assertRaises(c.ContractError): c.definition_id(m)
        m=copy.deepcopy(d);m["extra"]=1
        with self.assertRaises(c.ContractError): c.definition_id(m)
        m=copy.deepcopy(d);m["inputs"][0]["shape"]=[2]
        with self.assertRaises(c.ContractError): c.definition_id(m)

    def test_dependency_duplicates_order_limits(self):
        d=definition(); vals=[val("I64",1),val("I64",2)]
        for deps in [[dep(),dep(rev="r2")],[dep("VALUE"),dep("ABSENCE")],
                     [dep(name="d"+str(i)) for i in range(c.MAX_DEPENDENCIES+1)]]:
            inv=invocation(d,vals,deps=deps)
            with self.assertRaises(c.ContractError): c.invocation_id(d,inv)
        inv=invocation(d,vals,deps=[dep("ABSENCE"),dep("RANGE"),dep("VALUE")])
        self.assertEqual(len(c.invocation_id(d,inv)),64)

    def test_bad_invocation_binding_and_inputs(self):
        d=definition(); vals=[val("I64",1),val("I64",2)]; inv=invocation(d,vals)
        for field,value in [("schema","obsolete"),("definition_sha256",sha("wrong")),
                            ("owner_sha256",""),("inputs",[]),("scope","app")]:
            m=copy.deepcopy(inv);m[field]=value
            with self.assertRaises(c.ContractError): c.invocation_id(d,m)
        m=copy.deepcopy(inv);m["inputs"][0]["type"]="BOOL"
        with self.assertRaises(c.ContractError): c.invocation_id(d,m)

    def test_foreign_stale_and_negative_dependency_hold(self):
        d=definition(); vals=[val("I64",2),val("I64",3)]
        inv=invocation(d,vals,deps=[dep("ABSENCE"),dep("RANGE")])
        for k in ("owner_sha256","snapshot_sha256","definition_sha256"):
            ctx=current(inv);ctx[k]=sha("foreign")
            r=c.reference_evaluate(d,inv,vals,current=ctx)
            self.assertEqual((r["status"],r["reason"],r["value"]),("HOLD","CURRENT_SCOPE_MISMATCH",None))
        for index in (0,1):
            ctx=current(inv);ctx["dependencies"][index]["revision_sha256"]=sha("new")
            r=c.reference_evaluate(d,inv,vals,current=ctx)
            self.assertEqual(r["reason"],"CURRENT_SCOPE_MISMATCH")
        ctx=current(inv);ctx["dependencies"]=[]
        self.assertEqual(c.reference_evaluate(d,inv,vals,current=ctx)["status"],"HOLD")

    def test_current_definition_binds_code_runtime_and_policy(self):
        d=definition(); vals=[val("I64",1),val("I64",2)]; a=invocation(d,vals)
        for key in ("code_sha256","abi_sha256","runtime_sha256","policy_sha256","revision_sha256"):
            m=copy.deepcopy(d);m[key]=sha("forged")
            x=invocation(m,vals)
            self.assertEqual(c.reference_evaluate(m,x,vals,current=current(a))["status"],"HOLD")

    def test_input_content_mismatch_not_cache_hit(self):
        d=definition(); vals=[val("I64",2),val("I64",3)]; inv=invocation(d,vals)
        for bad in ([val("I64",2),val("I64",4)],vals[::-1],[val("BOOL",True),vals[1]]):
            r=c.reference_evaluate(d,inv,bad,current=current(inv))
            self.assertEqual(r["reason"],"INPUT_IDENTITY_MISMATCH")
            self.assertIsNone(r["value"])

    def test_integer_overflow_and_zero_are_hold(self):
        for op,a,b,reason in [
            ("i64.add",c.MAX_I64,1,"DOMAIN_OVERFLOW"),
            ("i64.sub",c.MIN_I64,1,"DOMAIN_OVERFLOW"),
            ("i64.mul",c.MAX_I64,2,"DOMAIN_OVERFLOW"),
            ("i64.div_floor",c.MIN_I64,-1,"DOMAIN_OVERFLOW"),
            ("i64.div_floor",3,0,"DOMAIN_ZERO_DIVISOR"),
        ]:
            r=evaluate(definition(op),[val("I64",a),val("I64",b)])
            self.assertEqual((r["status"],r["reason"],r["value"]),("HOLD",reason,None))

    def test_rational_overflow(self):
        r=evaluate(definition("rat.add"),[val("RAT",[c.MAX_I64,1]),val("RAT",[1,1])])
        self.assertEqual((r["status"],r["reason"]),("HOLD","DOMAIN_OVERFLOW"))
        r=evaluate(definition("rat.mul"),[val("RAT",[1,c.MAX_I64]),val("RAT",[1,2])])
        self.assertEqual((r["status"],r["reason"]),("HOLD","DOMAIN_OVERFLOW"))

    def test_nonpure_cannot_dispatch_or_be_exact(self):
        vals=[val("REF",sha("arg"))]
        for kind,kwargs in [("EFFECT",{"effects":[effect()]}),("OPAQUE",{"opaque_binding":opaque()})]:
            d=definition("external.call",kind=kind);inv=invocation(d,vals,**kwargs)
            r=c.reference_evaluate(d,inv,vals,current=current(inv))
            self.assertEqual((r["status"],r["reason"]),("HOLD","NON_PURE_NOT_EXECUTED"))
            with self.assertRaises(c.ContractError): c.status_receipt(d,inv,"EXACT","REFERENCE_EVALUATED")
        d=definition();vals=[val("I64",1),val("I64",2)];inv=invocation(d,vals)
        with self.assertRaises(c.ContractError): c.opaque_observation(d,inv,val("REF",sha("bad")),[sha("receipt")])

    def test_invalid_effect_or_opaque_metadata(self):
        d=definition("external.call",kind="EFFECT");vals=[val("REF",sha("arg"))]
        for effects in [[],[effect(),effect(rev="r2")],[effect("EXECUTE")]]:
            with self.assertRaises(c.ContractError):
                c.invocation_id(d,invocation(d,vals,effects=effects))
        d=definition();vals=[val("I64",1),val("I64",2)]
        with self.assertRaises(c.ContractError): c.invocation_id(d,invocation(d,vals,effects=[effect()]))

    def test_no_value_on_unknown_and_conflict_requires_two(self):
        d=definition();vals=[val("I64",1),val("I64",2)];inv=invocation(d,vals)
        for refs in [[],[sha("a")],[sha("a"),sha("a")]]:
            with self.assertRaises(c.ContractError): c.status_receipt(d,inv,"CONFLICT","INCOMPATIBLE_EVIDENCE",refs)
        r=c.status_receipt(d,inv,"UNKNOWN","INSUFFICIENT_EVIDENCE")
        r["value"]=val("I64",0); r["value_sha256"]=c.value_id(r["value"])
        with self.assertRaises(c.ContractError): c.validate_result(d,inv,r)

    def test_forged_result_digest_is_not_proof(self):
        d=definition(); vals=[val("I64",2),val("I64",3)]; inv=invocation(d,vals)
        r=c.reference_evaluate(d,inv,vals,current=current(inv))
        altered=copy.deepcopy(r); altered["value"]=val("I64",999)
        with self.assertRaises(c.ContractError): c.validate_result(d,inv,altered)
        altered["value_sha256"]=c.value_id(altered["value"])
        # Contemporary self-consistent forgery passes only structural validation.
        self.assertEqual(c.validate_result(d,inv,altered),altered)
        self.assertFalse(c.verify_reference_result(d,inv,vals,current=current(inv),result=altered))
        altered["authority"]="TRUSTED_PRODUCTION"
        with self.assertRaises(c.ContractError): c.validate_result(d,inv,altered)

    def test_detached_result_prevents_mutable_alias(self):
        d=definition("rat.mul"); vals=[val("RAT",[1,2]),val("RAT",[3,5])]
        inv=invocation(d,vals)
        r=c.reference_evaluate(d,inv,vals,current=current(inv))
        r["value"]["value"][0]=100
        fresh=c.reference_evaluate(d,inv,vals,current=current(inv))
        self.assertEqual(fresh["value"],val("RAT",[3,10]))

    def test_adversarial_invalid_current_not_valid_hold(self):
        d=definition(); vals=[val("I64",1),val("I64",2)];inv=invocation(d,vals)
        ctx=current(inv);del ctx["owner_sha256"]
        with self.assertRaises(c.ContractError): c.reference_evaluate(d,inv,vals,current=ctx)

if __name__ == "__main__":
    unittest.main(verbosity=2)
