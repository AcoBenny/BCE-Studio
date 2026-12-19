"""H2 focused state-machine controls; injected decoder outcomes, real SQLite.
No models, Brain conversion, native windows, or historical suite replay.
"""
import ast, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'bce-executable-memory/BCE-FCR015'))
import hybrid_engine as he

SOURCE='a'*64
X=dict(status='EXPERIMENTAL_GENERATION',stop_reason='TOKEN_LIMIT',text='x')
Y=dict(X,text='y')
REFUSAL=dict(status='GENERATION_REFUSED',stop_reason='UNSUPPORTED_PIECE',text='partial')
TEMP=dict(status='REFUSED',stop_reason='RESOURCE_LOW')
CANCEL=dict(status='EXPERIMENTAL_GENERATION',stop_reason='CANCELLED',text='partial')

class H2(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.r=he.Registry(Path(self.tmp.name)/'registry.sqlite')
        # Seed the already-qualified H1 boundary, without opening any model.
        with self.r.tx():
            self.rev=self.r.db.execute("insert into c19_version(kind,source,stamp,valid) values('text',?,?,1)",(SOURCE,self.r.stamp)).lastrowid
            self.r.db.execute("insert into c19_head values('text',?)",(self.rev,))
            self.generation=self.r.log(self.rev,'ACTIVATE')
        self.addCleanup(self.tmp.cleanup);self.addCleanup(self.r.db.close)
    def run_result(self,result,audit=False,prompt='test'):
        with patch.object(he,'verify_brain'),patch.object(he,'direct_text',return_value=result):
            return self.r.text(SOURCE,prompt,3,'injected',audit=audit,persist=True)
    def entry(self):
        return dict(self.r.db.execute('select * from c19_entry').fetchone())
    def test_pending_refusal_sticky(self):
        self.run_result(X)
        out=self.run_result(REFUSAL)
        self.assertEqual(out['route'],'CONFLICT')
        self.assertNotIn('result',out)
        self.assertEqual(self.entry()['state'],'CONFLICT')
        self.assertEqual(he.decode(self.entry()['conflict'],self.entry()['conflict_sha']),REFUSAL)
        self.r.rollback('text',self.rev)
        self.assertEqual(self.run_result(X)['route'],'CONFLICT')
    def test_refusal_first(self):
        out=self.run_result(REFUSAL)
        self.assertEqual(out['observation_state'],'REFUSED')
        self.assertEqual(self.entry()['state'],'REFUSED')
        self.run_result(REFUSAL)
        self.assertEqual(self.entry()['count'],1)
        self.assertEqual(self.run_result(X)['route'],'CONFLICT')
        self.assertEqual(self.run_result(X)['route'],'CONFLICT')
    def test_cancel_and_transient_do_not_confirm_or_conflict(self):
        self.assertEqual(self.run_result(X)['observation_state'],'PENDING')
        old=self.entry()
        self.assertEqual(self.run_result(CANCEL)['status'],'CANCELLED')
        self.run_result(TEMP)
        self.assertEqual(self.entry(),old)
        self.assertEqual(self.run_result(X)['observation_state'],'VERIFIED')
        verified=self.entry()
        self.run_result(TEMP,audit=True)
        self.assertEqual(self.entry(),verified)
        with patch.object(he,'direct_text',side_effect=RuntimeError('injected')):
            with patch.object(he,'verify_brain'):
                with self.assertRaises(RuntimeError): self.r.text(SOURCE,'test',3,'injected',audit=True,persist=True)
        self.assertEqual(self.entry(),verified)
        self.assertEqual(self.r.text(SOURCE,'test',3,persist=True)['route'],'EXACT_NEURAL_REUSE')
    def test_provisional_and_exact(self):
        first=self.run_result(X)
        self.assertEqual(first['observation_state'],'PENDING')
        self.assertTrue(first['provisional']);self.assertIsNone(first['truth'])
        self.assertEqual(self.r.text(SOURCE,'test',3,persist=True)['route'],'UNKNOWN')
        second=self.run_result(X)
        self.assertEqual(second['observation_state'],'VERIFIED')
        self.assertFalse(second['provisional'])
        hit=self.r.text(SOURCE,'test',3,persist=True)
        self.assertEqual(hit['route'],'EXACT_NEURAL_REUSE')
        self.assertEqual(hit['observation_state'],'VERIFIED')
        self.assertIsNone(hit['truth'])
    def test_conflict_verified_refusal(self):
        self.run_result(X);self.run_result(X)
        out=self.run_result(REFUSAL,audit=True)
        self.assertEqual(out['route'],'CONFLICT')
        self.assertNotIn('result',out)
    def test_generation_changed_and_preview(self):
        events=[]
        def complete(*a,**kw):
            kw['on_token']({'index':1,'piece':'x'})
            self.r.rollback('text',self.rev)
            kw['on_token']({'index':2,'piece':'y'})
            return X
        with patch.object(he,'verify_brain'),patch.object(he,'direct_text',side_effect=complete):
            out=self.r.text(SOURCE,'test',3,'injected',on_token=events.append,persist=True)
        self.assertEqual(out['route'],'UNKNOWN');self.assertNotIn('result',out)
        self.assertEqual(events,[{'index':1,'piece':'x','provisional':True}])
        self.assertEqual(self.r.status()['entries'],[])
    def test_cancellation_before_observation_commit(self):
        stop=[]
        def complete(*a,**kw):
            stop.append(True)
            return X
        with patch.object(he,'verify_brain'),patch.object(he,'direct_text',side_effect=complete):
            out=self.r.text(SOURCE,'test',3,'injected',cancel=lambda:bool(stop),persist=True)
        self.assertEqual(out['route'],'CANCELLED')
        self.assertNotIn('result',out)
        self.assertEqual(self.r.status()['entries'],[])
    def test_transaction_failure_preserves_pending(self):
        self.run_result(X)
        before=self.entry()
        with patch.object(self.r,'log',side_effect=RuntimeError('injected journal failure')):
            with self.assertRaises(RuntimeError):self.run_result(REFUSAL)
        self.assertEqual(self.entry(),before)
        self.assertEqual(self.run_result(REFUSAL)['route'],'CONFLICT')
        self.assertEqual(self.r.status()['events'],3)
    def test_reopen_refusal_and_distinct_key(self):
        self.run_result(REFUSAL)
        with he.Registry(Path(self.tmp.name)/'registry.sqlite') as reopened:
            self.assertEqual(reopened.text(SOURCE,'test',3,persist=True)['route'],'UNKNOWN')
            with patch.object(he,'verify_brain'),patch.object(he,'direct_text',return_value=X):
                self.assertEqual(reopened.text(SOURCE,'different',3,'injected',persist=True)['observation_state'],'PENDING')
                self.assertEqual(reopened.text(SOURCE,'test',3,'injected',persist=True)['route'],'CONFLICT')
        self.assertEqual(self.r.status()['entries'],[{'state':'CONFLICT','total':1},{'state':'PENDING','total':1}])
    def test_report_and_studio_label(self):
        import operation_report
        out=self.run_result(X)
        report=operation_report.redact(out)
        self.assertEqual(report['observation_state'],'PENDING')
        self.assertIs(report['provisional'],True)
        self.assertNotIn('text',report['result'])
        studio=(HERE.parents[1]/'bce-executable-memory/BCE-FCR015/studio.py').read_text()
        ast.parse(studio)
        self.assertIn('Provisional observation — not confirmed',studio)
        self.assertIn('Conflict — answer withheld',studio)
        self.assertIn("if op=='hybrid-text':",studio)
        self.assertIn("if route=='C17':",(HERE.parents[1]/'bce-executable-memory/BCE-FCR015/studio_product.py').read_text())
    def test_corrupt_state_refused(self):
        self.run_result(X)
        self.r.db.execute("update c19_entry set state='REFUSED'")
        with self.assertRaises(ValueError):self.r.text(SOURCE,'test',3,persist=True)

if __name__=='__main__':unittest.main(verbosity=2)
