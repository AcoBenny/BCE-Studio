import copy
import unittest
import itertools
import compiler, wir, verifier, custodian

class VerticalSlice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src,cls.oracle=custodian.make_public('STRUCT','A')
        cls.report=compiler.extract(cls.src,wir.digest(cls.src))
    def test_public_fixture(self):
        checked=verifier.check(self.src,self.report,self.oracle)
        self.assertEqual(checked['status'],'AUTHOR_PUBLIC_FIXTURE_PASS')
        self.assertEqual(checked['candidates']['table']['exhaustive']['passed'],1365)
        self.assertEqual(checked['candidates']['structural']['heldout_length4_5']['passed'],1280)
    def test_source_mismatch(self):
        b,_=custodian.make_public('STRUCT','B')
        with self.assertRaises(wir.Reject):compiler.extract(b,wir.digest(self.src))
        self.assertEqual(verifier.check(b,self.report,self.oracle)['status'],'REJECT')
    def test_wrong_oracle(self):
        b,o=custodian.make_public('STRUCT','B')
        self.assertEqual(verifier.check(b,compiler.extract(b,wir.digest(b)),self.oracle)['status'],'REJECT')
    def test_symmetry(self):
        y=custodian.symmetry(self.src)
        self.assertNotEqual(wir.digest(y),wir.digest(self.src))
        a=compiler.extract(y,wir.digest(y));self.assertEqual(verifier.check(y,a,self.oracle)['status'],'AUTHOR_PUBLIC_FIXTURE_PASS')
    def test_parser(self):
        for raw in [b'{"x":1,"x":2}',b'{"x":1.0}',b'{"x":NaN}',b'{ "x":1}',b'\xff']:
            with self.subTest(raw=raw),self.assertRaises(wir.Reject):wir.parse(raw)
        self.assertEqual(wir.parse(b'{"x":1}'),{"x":1})
    def test_bad_live_gate(self):
        s=copy.deepcopy(self.src);i=next(i for i,row in enumerate(s['gate_weights']) if any(s['transition_weights'][q][i] for q in range(8)))
        s['gate_weights'][i][0]+=3
        with self.assertRaises(wir.Reject):compiler.extract(s,wir.digest(s))
    def test_missing_source(self):
        with self.assertRaises(wir.Reject):compiler.extract(self.src,None)
    def test_invalid_state(self):
        s=copy.deepcopy(self.src);s['transition_bias'][0]=2
        with self.assertRaises(wir.Reject):compiler.extract(s,wir.digest(s))
    def test_tamper_row_receipt(self):
        r=copy.deepcopy(self.report);r['rows'][0]['derived'][0]+=1
        self.assertEqual(verifier.check(self.src,r,self.oracle)['status'],'REJECT')
    def test_tamper_dead_receipt(self):
        r=copy.deepcopy(self.report);r['dead_rows']=[]
        self.assertEqual(verifier.check(self.src,r,self.oracle)['status'],'REJECT')
    def test_stale_dependency(self):
        b=copy.deepcopy(self.report['candidates']['table']['bundle']);b['programs']['main']['dependency_manifest'][0]['revision']='0'*64
        with self.assertRaises(wir.Reject):wir.Runner(b)
    def test_rehashed_wrong_program(self):
        r=copy.deepcopy(self.report);c=r['candidates']['table'];b=c['bundle'];n=b['programs']['transition']['nodes'][-1]
        n['table'][0][1]=(n['table'][0][1]+1)%8
        rev=wir.digest(b['programs']['transition']);b['programs']['main']['dependency_manifest'][0]['revision']=rev;b['programs']['main']['nodes'][3]['revision']=rev
        c['sha256']=wir.digest(b);c['bytes']=len(wir.canonical(b));wir.check_bundle(b)
        self.assertEqual(verifier.check(self.src,r,self.oracle)['status'],'REJECT')
    def test_guard_invalid(self):
        r=wir.Runner(self.report['candidates']['table']['bundle'])
        for w in [['bogus'],['u']*6,42,[],['u']]:
            self.assertEqual(r.run({'word':w})['status'],'OK' if w in ([],['u']) else 'ABSTAIN')
    def test_hidden_runtime_and_cycle(self):
        for field in ('teacher','callback','unknown'):
            b=copy.deepcopy(self.report['candidates']['table']['bundle']);b['programs']['transition']['nodes'][1][field]='x'
            with self.assertRaises(wir.Reject):wir.Runner(b)
        b=copy.deepcopy(self.report['candidates']['table']['bundle']);b['programs']['transition']['nodes'][1]['args']=[1]
        with self.assertRaises(wir.Reject):wir.Runner(b)
    def test_incomplete_table(self):
        b=copy.deepcopy(self.report['candidates']['table']['bundle']);b['programs']['transition']['nodes'][-1]['table'].pop()
        rev=wir.digest(b['programs']['transition']);b['programs']['main']['dependency_manifest'][0]['revision']=rev;b['programs']['main']['nodes'][3]['revision']=rev
        with self.assertRaises(wir.Reject):wir.Runner(b)
    def test_type_confusion(self):
        b=copy.deepcopy(self.report['candidates']['table']['bundle']);b['programs']['main']['nodes'][2]['value']=True
        with self.assertRaises(wir.Reject):wir.Runner(b)
    def test_guard_false(self):
        b=copy.deepcopy(self.report['candidates']['table']['bundle']);b['programs']['main']['nodes'][0]['value']=False
        self.assertEqual(wir.Runner(b).run({'word':[]})['status'],'ABSTAIN')
    def test_blind_is_not_sealed(self):
        self.assertFalse(custodian.prepare_blind_template()['qualification_allowed'])
        self.assertEqual(custodian.prepare_blind_template()['status'],'DRAFT_NOT_SEALED_NOT_AUTHORIZED')
    def test_mutation_after_check(self):
        b=copy.deepcopy(self.report['candidates']['table']['bundle']);r=wir.Runner(b);v=r.run({'word':['u']})
        b['programs']['main']['nodes'][0]['value']=False
        self.assertEqual(v,r.run({'word':['u']}))
    def test_candidate_budget(self):
        s=copy.deepcopy(self.src)
        s['gate_weights'] += [s['gate_weights'][0]]*128
        with self.assertRaises(wir.Reject):compiler.extract(s,wir.digest(s))
    def test_source_sham(self):
        s,o=custodian.make_public('LUT','B')
        r=compiler.extract(s,wir.digest(s))
        self.assertEqual(verifier.check(s,r,self.oracle)['status'],'REJECT')
        self.assertEqual(verifier.check(s,r,o)['status'],'AUTHOR_PUBLIC_FIXTURE_PASS')

if __name__=='__main__':unittest.main(verbosity=2)
