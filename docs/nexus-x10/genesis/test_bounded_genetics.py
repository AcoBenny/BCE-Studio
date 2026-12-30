"""G17 finite algebra, proof gate, hostile inputs and economic receipt checks."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

import bounded_genetics as g


class BoundedGeneticsTests(unittest.TestCase):
    def known(self):return g.make_candidate((g.CAP,g.RAM_TRIAL,g.DISK))

    def test_exact_source_pins(self):
        self.assertEqual(g.pins(),g.PINS)

    def test_scalar_domain_strict(self):
        for bad in ([1,1,1,1,0,0],(True,1,1,1,0,0),(1,1,1,2,0,0),
                    (1,1,0,0,0,0),(0,1,1,1,0,0),(1,0,1,1,0,0),
                    (1,1,1,1,-1,0),(1,1,1,1,0,g.LIMIT+1),(1,1,1,1,0)):
            with self.subTest(bad=bad),self.assertRaises(ValueError):g.prepare(bad)

    def test_no_alias_or_effects(self):
        class Trap:
            def __eq__(self,other):raise AssertionError('must not execute equality')
        case=g.prepare((1,1,1,1,0,0))
        for bad in (replace(case,values=(1,1,1,1,0,Trap())),
                    replace(case,host=replace(case.host,storage=Trap())),
                    replace(case,model=replace(case.model,kv=((256,Trap()),)))):
            with self.assertRaises(ValueError):g.guard(bad)

    def test_case_binding_rejects_mutation(self):
        case=g.prepare((1,1,1,1,0,0))
        with self.assertRaisesRegex(ValueError,'HOLD_CASE_BINDING'):
            g.guard(replace(case,values=(2,1,1,1,0,0)))

    def test_dsl_type_and_operators(self):
        for x,t in ((('v','unknown'),'int'),(('i',True),'int'),(('exec',),'int'),
                    (('add',('b',True),g.const(1)),'int'),(g.CAP,'bool'),
                    (('min',g.const(1),g.const(1),g.const(1)),'int'),(['i',1],'int')):
            with self.subTest(x=x),self.assertRaises(ValueError):g.compile_expr(x,t)

    def test_dsl_depth_bound(self):
        expr=g.const(1)
        for _ in range(g.MAX_DEPTH):expr=('add',expr,g.const(1))
        with self.assertRaisesRegex(ValueError,'HOLD_DSL_SHAPE_DEPTH'):g.compile_expr(expr,'int')

    def test_only_proved_normal_forms(self):
        self.assertTrue(g.certify(self.known()))
        self.assertTrue(g.certify(g.make_candidate((g.CAP,g.RAM_CAP,g.DISK))))
        self.assertFalse(g.certify(g.make_candidate((g.CAP,g.RAM_TRIAL,('b',True)))))
        self.assertFalse(g.certify(replace(self.known(),cap_program=(('i',0),))))

    def test_ceil_boundary_full_dictionary(self):
        c=self.known()
        for f in (g.M-1,g.M,g.M+1):
            for k in (g.M-1,g.M,g.M+1):
                lo=(f+g.WORK+k+g.M-1)//g.M*g.M
                for delta in (-1,0,1):
                    x=g.prepare(g.case_at(f,k,lo+delta,g.STORAGE,'ram'))
                    ref=g.reference(x)
                    self.assertEqual(ref,g.direct(x))
                    self.assertEqual(ref,g.candidate_project(x,c))
                    self.assertEqual(ref['fit'],delta>=0)

    def test_storage_guard_mutant_killed(self):
        f,k=g.M,g.M
        x=g.prepare(g.case_at(f,k,2*g.G,g.STORAGE-1,'commit'))
        self.assertFalse(g.reference(x)['fit'])
        bad=g.make_candidate((g.CAP,g.RAM_TRIAL,('b',True)))
        self.assertTrue(g.candidate_project(x,bad)['fit'])
        self.assertFalse(g.certify(bad))

    def test_preferred_is_not_minimum(self):
        f,k=g.G,g.M
        lo=(f+g.WORK+k+g.M-1)//g.M*g.M
        x=g.prepare(g.case_at(f,k,lo,g.STORAGE,'commit'))
        want=g.reference(x)
        self.assertTrue(want['fit'])
        bad=g.make_candidate((g.CAP,('le',g.v('preferred'),g.v('trial')),g.DISK))
        self.assertFalse(g.candidate_project(x,bad)['fit'])

    def test_low_memory_and_high_range(self):
        for values in ((1,1,1,0,0,0),(g.LIMIT,g.LIMIT,g.LIMIT,g.LIMIT,g.LIMIT,g.LIMIT),
                       (1,1,g.LIMIT,g.LIMIT,g.LIMIT,g.LIMIT)):
            c=g.prepare(values)
            self.assertEqual(g.reference(c),g.direct(c))
            self.assertEqual(g.reference(c),g.candidate_project(c,self.known()))

    def test_training_heldout_disjoint_bounded(self):
        a=g.training_values();b=g.held_values(a)
        self.assertLessEqual(len(a),g.MAX_TRAIN)
        self.assertLessEqual(len(b),g.MAX_HELD)
        self.assertFalse(set(a)&set(b))
        self.assertEqual(len(b),len(set(b)))
        self.assertTrue(all(g.domain(x)==x for x in b))

    def test_deterministic_search_and_counterexamples(self):
        cases=tuple(g.prepare(x) for x in g.training_values()[::13])
        expected=tuple(g.reference(x) for x in cases)
        a,ar=g.search(cases,expected);b,br=g.search(cases,expected)
        self.assertEqual(a,b);self.assertEqual(ar,br)
        self.assertTrue(g.certify(a))
        self.assertLessEqual(ar['candidates'],g.MAX_CANDIDATES)
        self.assertGreater(ar['discarded'],0)
        self.assertEqual(ar['discarded']+ar['sampled_survivors'],ar['candidates'])

    def test_revision_and_receipt_tampering(self):
        c=self.known();r=g.plan_receipt(c,g.SOURCE,g.PINS)
        self.assertTrue(g.validate_receipt(r,c,g.SOURCE,g.PINS))
        with self.assertRaisesRegex(ValueError,'HOLD_CANDIDATE_REVISION'):
            g.validate_receipt(r,c,'f'*40,g.PINS)
        with self.assertRaisesRegex(ValueError,'HOLD_CANDIDATE_REVISION'):
            g.validate_receipt(dict(r,authority=True),c,g.SOURCE,g.PINS)
        with self.assertRaisesRegex(ValueError,'HOLD_CANDIDATE_PROOF'):
            g.plan_receipt(c,g.SOURCE,dict(g.PINS,extra='x'))

    def test_source_file_corruption_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            path=root/next(iter(g.PINS));path.parent.mkdir(parents=True)
            path.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'HOLD_SOURCE_REVISION'):g.pins(root)

    def test_economics_refuses_negative_pair(self):
        rows=[]
        for guarded in (False,True):
            for base in ('original','direct'):
                for k in range(2):
                    rows.append(dict(guarded=guarded,baseline=base,rows={base:{'ns':100,'calls':10},
                        'interpreter':{'ns':90 if k==0 else 101,'calls':10}}))
        for result in g.economics(rows,50).values():
            self.assertFalse(result['all_pairs_positive'])
            self.assertIsNone(result['break_even_calls'])

    def test_amortization_strict_integer_boundary(self):
        rows=[dict(guarded=guarded,baseline=base,rows={base:{'ns':100,'calls':10},
                 'interpreter':{'ns':90,'calls':10}}) for guarded in (False,True) for base in ('original','direct')]
        for r in g.economics(rows,50).values():self.assertEqual(r['break_even_calls'],51)

    def test_rollback_no_authority(self):
        self.assertEqual(g.rollback(),{'status':'ORIGINAL_UNCHANGED','candidate_admitted':False,'authority':False})


if __name__=='__main__':unittest.main()
