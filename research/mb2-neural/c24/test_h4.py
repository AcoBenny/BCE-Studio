"""H4 internal source-only controls, committed synthetic fixtures, no conversion."""
import json, os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'bce-executable-memory/BCE-FCR015'))
import hybrid_cost as hc
import hybrid_engine as he
import studio_product as sp
import operation_report as report
A=HERE.parent/'c15/tiny-mixed.bcebrain'
AH='233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911'
F=HERE.parent/'c18/sample-source.json';P=HERE.parent/'c18/sample-program.json'
FIELDS=('status','scope','strategy','prompt_ids','selected_ids','generated_ids','text','stop_reason','context_length','kv_positions','unemitted_byte_count','terminal_selection_count')
def semantic(result):return {k:result[k] for k in FIELDS if k in result}
class H4(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.p=sp.Profile(self.root,'alpha');self.p.create(budget_mib=1)
    def costs(self,out):
        c=out['hybrid_cost']
        self.assertEqual(c['total_ns'],c['unclassified_ns']+sum(c[k+'_ns'] for k in hc.PHASES))
        self.assertEqual(c['index_lookups'],c['index_row_hits']+c['index_row_misses'])
        self.assertLessEqual(c['journal_committed_events'],c['journal_append_attempts'])
        self.assertEqual(c['cost_scope'],'INTERNAL_EXPLORATORY_NOT_23A')
        self.assertEqual(c['cache_state'],'UNKNOWN')
        return c
    def test_paired_repetition_lots(self):
        # Same bounded workload: two observations are required before the third hit.
        # Alternate routes; retain absolute timings only, no 23A or speedup claim.
        setup=sp.activate(self.p,A,AH)
        setup_cost=self.costs(setup)
        self.assertEqual(setup_cost['registry_opens'],1)
        self.assertEqual(setup_cost['journal_committed_events'],1)
        rows=[]
        for i in range(3):
            direct=sp.run(self.p,A,AH,'ab',3)
            hybrid=sp.run(self.p,A,AH,'ab',3,route='C19',persist=True)
            self.assertEqual(semantic(direct['result']),semantic(hybrid['result']))
            d=self.costs(direct);h=self.costs(hybrid)
            self.assertEqual(d['route_policy'],'C17_DIRECT')
            self.assertEqual(d['neural_text_calls'],1);self.assertEqual(d['registry_opens'],0)
            self.assertEqual(h['registry_opens'],2)
            self.assertEqual(h['exact_hits'],int(i==2));self.assertEqual(h['exact_misses'],int(i<2))
            self.assertEqual(h['neural_text_calls'],int(i<2));self.assertEqual(h['neural_calls_avoided'],int(i==2))
            self.assertEqual(h['journal_committed_events'],int(i<2))
            self.assertEqual(hybrid['receipt']['hybrid_cost'],h)
            self.assertIsNone(hybrid['truth'])
            if i==2:self.assertEqual(hybrid['receipt']['evaluated_count'],0)
            rows.extend([dict(case='REPEATED',ordinal=i,receipt_wall_seconds=direct['receipt']['wall_seconds'],**d),dict(case='REPEATED',ordinal=i,receipt_wall_seconds=hybrid['receipt']['wall_seconds'],**h)])
        # New requests: neither exact hit nor avoided calls.
        for i,prompt in enumerate(('a','b')):
            direct=sp.run(self.p,A,AH,prompt,2)
            hybrid=sp.run(self.p,A,AH,prompt,2,route='C19',persist=True)
            self.assertEqual(semantic(direct['result']),semantic(hybrid['result']))
            d=self.costs(direct);h=self.costs(hybrid)
            self.assertEqual(h['exact_misses'],1);self.assertEqual(h['neural_text_calls'],1);self.assertEqual(h['exact_hits'],0)
            rows.extend([dict(case='NEW',ordinal=i,receipt_wall_seconds=direct['receipt']['wall_seconds'],**d),dict(case='NEW',ordinal=i,receipt_wall_seconds=hybrid['receipt']['wall_seconds'],**h)])
        save=os.environ.get('BCE_H4_RECEIPT')
        if save:Path(save).write_text(json.dumps(dict(scope='synthetic same-process exploratory; activation separate; no controlled cache; receipt wall includes outer service receipt; not 23A',activation=dict(receipt_wall_seconds=setup['receipt']['wall_seconds'],**setup_cost),rows=rows),indent=2)+'\n')
    def test_exact_key_and_source_free_count(self):
        sp.activate(self.p,A,AH)
        with self.p.registry() as r:
            for _ in range(2):r.text(AH,'ab',3,A,budget=1024**2,persist=True)
            for prompt,limit,budget in [('a',3,1024**2),('ab',2,1024**2),('ab',3,2*1024**2)]:
                out=r.text(AH,prompt,limit,budget=budget,persist=True)
                self.assertEqual(out['route'],'UNKNOWN')
                self.assertEqual(self.costs(out)['exact_misses'],1)
            out=r.text(AH,'ab',3,budget=1024**2,persist=True)
            self.assertEqual(out['route'],'EXACT_NEURAL_REUSE')
            self.assertEqual(self.costs(out)['neural_calls_avoided'],0) # no supplied Brain
            self.assertEqual(self.costs(out)['exact_hits'],1)
            other=r.text('0'*64,'ab',3,budget=1024**2,persist=True)
            self.assertEqual(other['route'],'UNKNOWN');self.assertEqual(self.costs(other)['exact_hits'],0)
    def test_private_and_profile_isolation(self):
        sp.activate(self.p,A,AH)
        for _ in range(2):sp.run(self.p,A,AH,'ab',3,route='C19',persist=True)
        private=sp.run(self.p,A,AH,'ab',3,route='C19')
        c=self.costs(private)
        self.assertEqual(c['route_policy'],'C19_PRIVATE_DIRECT')
        self.assertEqual(c['index_lookups'],0);self.assertEqual(c['neural_text_calls'],1)
        self.assertEqual(c['journal_committed_events'],0)
        other=sp.Profile(self.root,'other');other.create(budget_mib=1);sp.activate(other,A,AH)
        self.assertEqual(self.costs(sp.run(other,A,AH,'ab',3,route='C19',persist=True))['exact_hits'],0)
        self.assertEqual(self.costs(sp.run(self.p,A,AH,'ab',3,route='C19',persist=True))['exact_hits'],1)
    def test_runtime_change_and_frozen_refuse(self):
        sp.activate(self.p,A,AH)
        for _ in range(2):sp.run(self.p,A,AH,'ab',3,route='C19',persist=True)
        with patch.dict(os.environ,{'OMP_NUM_THREADS':'37'}):
            other=sp.run(self.p,A,AH,'ab',3,route='C19',persist=True)
            self.assertEqual(other['route'],'UNKNOWN');self.assertEqual(self.costs(other)['exact_hits'],0)
        with patch.object(sys,'frozen',True,create=True):
            with self.assertRaises(ValueError) as cm:sp.run(self.p,A,AH,'ab',3,route='C19',persist=True)
        self.assertEqual(cm.exception.receipt['hybrid_cost']['exact_hits'],0)
        with self.assertRaises(ValueError):sp.run(self.p,A,AH,'ab',3,route='GPU')
    def test_conflict_and_cancel_not_hits(self):
        sp.activate(self.p,A,AH)
        with self.p.registry() as r:
            first=r.text(AH,'ab',3,A,budget=1024**2,persist=True)
            r.text(AH,'ab',3,A,budget=1024**2,persist=True)
            fake=dict(first['result'],text='different')
            with patch.object(he,'direct_text',return_value=fake):
                out=r.text(AH,'ab',3,A,budget=1024**2,audit=True,persist=True)
            self.assertEqual(out['route'],'CONFLICT')
            c=self.costs(out);self.assertEqual(c['route_policy'],'C19_AUDIT_DIRECT')
            self.assertEqual(c['neural_text_calls'],1);self.assertEqual(c['exact_hits'],0)
            self.assertEqual(c['journal_committed_events'],1)
            out=r.text(AH,'ab',3,A,budget=1024**2,persist=True)
            self.assertEqual(out['route'],'CONFLICT');self.assertEqual(self.costs(out)['neural_calls_avoided'],0)
        cancelled=sp.run(self.p,A,AH,'ab',3,route='C19',persist=True,cancel=lambda:True)
        self.assertEqual(cancelled['status'],'CANCELLED')
        self.assertEqual(self.costs(cancelled)['neural_text_calls'],0)
    def test_finite_separate_workload(self):
        with self.p.registry() as r:
            r.activate('finite',F,he.FINITE_SOURCE,P,he.FINITE_PROGRAM)
            out=r.finite(he.FINITE_SOURCE,1,18,F,audit=True)
            c=self.costs(out)
            self.assertEqual(out['route'],'COGNITIVE_C18')
            self.assertEqual(c['workload_kind'],'FINITE')
            self.assertEqual(c['finite_program_calls'],1);self.assertEqual(c['finite_oracle_calls'],1)
            self.assertEqual(c['neural_calls_avoided'],0);self.assertIsNone(out['truth'])
    def test_failed_journal_not_counted_as_committed(self):
        sp.activate(self.p,A,AH)
        log=he.Registry.log
        def fail(reg,*a,**kw):
            log(reg,*a,**kw)
            raise RuntimeError('injected journal failure')
        with patch.object(he.Registry,'log',fail):
            with self.assertRaises(RuntimeError) as cm:sp.run(self.p,A,AH,'ab',3,route='C19',persist=True)
        c=cm.exception.receipt['hybrid_cost']
        self.assertEqual(c['journal_append_attempts'],1);self.assertEqual(c['journal_committed_events'],0)
        self.assertEqual(c['neural_text_calls'],1);self.assertEqual(c['exact_hits'],0)
        with self.p.registry() as reg:self.assertEqual(reg.status()['entries'],[])
    def test_report_and_failed_call(self):
        with self.assertRaises(ValueError) as cm:sp.run(self.p,A,'0'*64,'ab',3)
        cost=cm.exception.receipt['hybrid_cost']
        self.assertEqual(cost['exact_hits'],0)
        self.assertEqual(cost['neural_text_calls'],0)
        out=sp.run(self.p,A,AH,'ab',3)
        sanitized=report.redact(out)
        self.assertEqual(sanitized['hybrid_cost'],out['hybrid_cost'])
        self.assertNotIn('text',sanitized['result'])
        self.assertEqual(self.costs(out)['registry_opens'],0)
if __name__=='__main__':unittest.main(verbosity=2)
