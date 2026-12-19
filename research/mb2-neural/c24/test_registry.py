"""H1 targeted P/N controls; public committed fixtures, no conversion."""
import hashlib, os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]/'bce-executable-memory/BCE-FCR015'
sys.path[:0]=[str(ENGINE),str(HERE.parent/'c18')]
import hybrid_engine as he
import studio_product as sp
import progressive_compiler as pc
from fixture import make_source
A=HERE.parent/'c15/tiny-mixed.bcebrain'
S=HERE.parent/'c14/tiny-decoder.bcebrain'
F=HERE.parent/'c18/sample-source.json'
P=HERE.parent/'c18/sample-program.json'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
AH=digest(A)
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.p=sp.Profile(self.root,'test');self.p.create(budget_mib=1)
    def tearDown(self):self.tmp.cleanup()
    def test_explicit(self):
        out=sp.run(self.p,A,AH,'ab',3,route='C19',persist=True)
        self.assertEqual(out['route'],'UNKNOWN')
        self.assertFalse(self.p.db.exists())
        v=sp.activate(self.p,A,AH)
        self.assertEqual(v['status'],'ACTIVATED_EXPERIMENTAL')
        self.assertEqual(sp.run(self.p,A,AH,'ab',3,route='C19',persist=True)['generation'],v['generation'])
    def test_structural_only(self):
        with self.p.registry() as r:
            with self.assertRaises(ValueError):r.activate('text',S,digest(S))
            self.assertEqual(r.status()['heads'],[])
    def test_text_reselection(self):
        with self.p.registry() as r:
            v=r.activate('text',A,AH)
            def complete(*a,**k):
                with self.p.registry() as other:other.rollback('text',v['revision'])
                return {'status':'EXPERIMENTAL_GENERATION','stop_reason':'TOKEN_LIMIT'}
            with patch.object(he,'direct_text',side_effect=complete):
                out=r.text(AH,'ab',3,A,persist=True)
            self.assertEqual(out['route'],'UNKNOWN')
            self.assertNotIn('result',out);self.assertEqual(r.status()['entries'],[])
    def test_finite_aba_conflict(self):
        f=self.root/'b.json';f.write_bytes(pc.canonical(make_source('wrong_teacher')))
        with self.p.registry() as r:
            a=r.activate('finite',F,he.FINITE_SOURCE,P,he.FINITE_PROGRAM)
            def conflict(*args):
                with self.p.registry() as other:
                    other.activate('finite',f,digest(f));other.rollback('finite',a['revision'])
                return 0
            with patch.object(pc,'forward',side_effect=conflict):
                self.assertEqual(r.finite(he.FINITE_SOURCE,1,18,F,audit=True)['route'],'UNKNOWN')
            self.assertEqual(r.finite(he.FINITE_SOURCE,1,18)['route'],'COGNITIVE_C18')
    def test_persistent_generation_and_backup(self):
        a=sp.activate(self.p,A,AH)
        for _ in range(2):sp.run(self.p,A,AH,'ab',3,route='C19',persist=True)
        with self.p.registry() as r:
            self.assertEqual(r.head('text',AH)['generation'],a['generation'])
            b=r.rollback('text',a['revision'])
            self.assertGreater(b['generation'],a['generation'])
            self.assertEqual(r.text(AH,'ab',3,budget=1024**2,persist=True)['route'],'EXACT_NEURAL_REUSE')
        archive=self.root/'profile.zip';e=self.p.export(archive,include_history=True)
        other=sp.Profile(self.root,'restored');other.restore(archive,e['sha256'])
        with other.registry() as r:
            self.assertIsNone(r.head('text',AH))
            self.assertEqual(r.text(AH,'ab',3,budget=1024**2,persist=True)['route'],'UNKNOWN')
            self.assertGreater(r.invalidate('text',a['revision'])['generation'],b['generation'])
            self.assertIsNone(r.head('text',AH))
            with self.assertRaises(ValueError):r.rollback('text',a['revision'])
        with self.p.registry() as r:self.assertEqual(r.head('text',AH)['generation'],b['generation'])
    def test_old_stamp_preserved(self):
        with patch.object(he,'runtime',return_value='old-stamp'):
            with self.p.registry() as r:
                a=r.activate('text',A,AH)
                r.text(AH,'ab',3,A,persist=True)
        with self.p.registry() as r:
            self.assertIsNone(r.head('text',AH))
            with self.assertRaises(ValueError):r.rollback('text',a['revision'])
            b=r.activate('text',A,AH)
            self.assertNotEqual(a['revision'],b['revision'])
            self.assertGreater(b['generation'],a['generation'])
            self.assertEqual(len(r.status()['revisions']),2)
            self.assertEqual(r.status()['entries'],[{'state':'PENDING','total':1}])
            self.assertEqual(r.text(AH,'ab',3,persist=True)['route'],'UNKNOWN')
    def test_stale_cancel_and_expected_generation(self):
        with self.p.registry() as r:
            a=r.activate('text',A,AH)
            def complete(*args,**kw):
                with self.p.registry() as other:other.rollback('text',a['revision'])
                return {'status':'CANCELLED','stop_reason':'CANCELLED'}
            with patch.object(he,'direct_text',side_effect=complete):
                out=r.text(AH,'ab',3,A,persist=True)
                self.assertEqual(out['route'],'UNKNOWN')
                self.assertNotIn('result',out)
            self.assertEqual(r.text(AH,'ab',3,A,expected_generation=a['generation'],persist=True)['route'],'UNKNOWN')
    def test_service_preflight_reselection(self):
        a=sp.activate(self.p,A,AH)
        original=sp.measured
        def race(fn):
            with self.p.registry() as r:r.rollback('text',a['revision'])
            return original(fn)
        with patch.object(sp,'measured',side_effect=race):
            out=sp.run(self.p,A,AH,'ab',3,route='C19',persist=True)
        self.assertEqual(out['route'],'UNKNOWN');self.assertNotIn('result',out)
    def test_frozen_refusal(self):
        with patch.object(sys,'frozen',True,create=True):
            with self.assertRaises(ValueError):sp.activate(self.p,A,AH)
            with self.assertRaises(ValueError):sp.run(self.p,A,AH,'ab',3,route='C19',persist=True)
        self.assertFalse(self.p.db.exists())
    def test_cancelled_audit_keeps_verified(self):
        with self.p.registry() as r:
            r.activate('text',A,AH)
            r.text(AH,'ab',3,A,persist=True);r.text(AH,'ab',3,A,persist=True)
            stop=[]
            out=r.text(AH,'ab',3,A,audit=True,cancel=lambda:bool(stop),on_token=lambda event:stop.append(True),persist=True)
            self.assertEqual(out['status'],'CANCELLED')
            self.assertEqual(r.text(AH,'ab',3,persist=True)['route'],'EXACT_NEURAL_REUSE')
    def test_registry_export_rejects_unknown_schema(self):
        sp.activate(self.p,A,AH)
        with self.p.registry() as r:r.db.execute('create table rogue (payload text)')
        dst=self.root/'bad.zip'
        with self.assertRaises(ValueError):self.p.export(dst,include_history=True)
        self.assertFalse(dst.exists())
    def test_real_brain_aba_and_u2_restart(self):
        path=os.environ.get('BCE_H1_REAL_BRAIN')
        if not path:self.skipTest('private existing Brain unavailable')
        b=Path(path);bh='2d11b4f9070fd2ab0093015424e5c745b3988a066e5143ae214509c1d1ac0875'
        self.assertEqual(digest(b),bh)
        with self.p.registry() as r:
            a=r.activate('text',A,AH)
            def completion(*args,**kwargs):
                with self.p.registry() as other:
                    v=other.activate('text',b,bh)
                    self.assertGreater(v['generation'],a['generation'])
                    back=other.rollback('text',a['revision'])
                    self.assertGreater(back['generation'],v['generation'])
                return {'status':'EXPERIMENTAL_GENERATION','stop_reason':'TOKEN_LIMIT'}
            with patch.object(he,'direct_text',side_effect=completion):
                self.assertEqual(r.text(AH,'ab',3,A,persist=True)['route'],'UNKNOWN')
            self.assertEqual(r.status()['entries'],[])
            self.assertEqual(sp.run(self.p,b,bh,'Once',3,route='C19',persist=True)['route'],'UNKNOWN')
            self.assertEqual(r.head('text',AH)['id'],a['revision'])
        # Reopen profile, check Brain custody and actual cancellation/restart.
        p=sp.Profile(self.root,'test')
        self.assertEqual(sp.load(p,b,bh)['status'],'LOADED_EXPERIMENTAL')
        stopped=[]
        cut=sp.run(p,b,bh,'Once',3,cancel=lambda:bool(stopped),on_token=lambda event:stopped.append(True))
        self.assertEqual(cut['status'],'CANCELLED')
        self.assertTrue(stopped)
        out=sp.run(p,b,bh,'Once',3)
        self.assertEqual(out['route'],'NEURAL_C17')
        self.assertEqual(out['receipt']['reason_code'],'OK')
        self.assertFalse(out['resource_plan']['reasons'])
        self.assertEqual(digest(b),bh)
        print('U2 real restart:',out['result']['stop_reason'],out['receipt']['selected_count'],out['resource_plan']['estimated_array_bytes'],out['resource_plan']['kv_bytes'])
if __name__=='__main__':unittest.main(verbosity=2)
