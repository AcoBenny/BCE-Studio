import json, tempfile, unittest
from pathlib import Path
import converter as c

class Protocol(unittest.TestCase):
    def setUp(self):
        self.rows=c.fixtures(); self.fit=[r for r in self.rows if r['phase']!='test']; self.test=[r for r in self.rows if r['phase']=='test']
        self.oracle={r['id']:r['oracle'] for r in self.rows}
    def clean(self,r):
        y=self.oracle[r['id']]; return {'free':y,'restricted':y}
    def observations(self,rows,teacher=None): return {r['id']:(teacher or self.clean)(c.visible(r)) for r in rows}
    def freeze(self,teacher=None): return c.select([c.visible(r) for r in self.fit],self.observations(self.fit,teacher))[0]
    def final(self):
        a=c.qualify(self.freeze(),self.test,self.observations(self.test)); a['evidence_kind']='synthetic_fixture'; return a
    def test_numeric_input_disjoint(self):
        for task in c.OPS:
            g=[r for r in self.rows if r['task']==task]; self.assertEqual(len(g),60); self.assertEqual(len({tuple(r['x']) for r in g}),60)
    def test_prompt_disjoint(self): self.assertEqual(len({r['prompt'] for r in self.rows}),len(self.rows))
    def test_templates_disjoint(self):
        for task in c.OPS:
            for i,p in enumerate(c.PHASES): self.assertEqual({r['template'] for r in self.rows if r['task']==task and r['phase']==p},{i})
    def test_fact_unknown(self): self.assertEqual(len({r['country'] for r in self.test if r['task']=='fact' and not r['seen']}),6)
    def test_two_hop_prompt(self):
        for r in self.rows:
            if r['task']=='compose': self.assertTrue(any(v in r['prompt'].lower() for v in ('final number','resolve','final numeric value')))
    def test_parse_number(self): self.assertEqual(c.parse(' 42\nextra','copy'),'42')
    def test_parse_article(self): self.assertEqual(c.parse(' the city of Paris. France','fact'),'paris')
    def test_parse_truncated(self): self.assertIsNone(c.parse(' 4','copy'))
    def test_parse_decimal_refusal(self): self.assertIsNone(c.parse(' 3.14\n','copy'))
    def test_parse_eos(self): self.assertEqual(c.parse(' 4','copy',True),'4')
    def test_parse_reject_intermediate(self): self.assertIsNone(c.parse(' X\n','compose'))
    def test_parse_reject_embedded(self): self.assertIsNone(c.parse(' answer is 42\n','copy'))
    def test_parse_out_of_range(self): self.assertIsNone(c.parse(' 64\n','copy'))
    def test_clean_selection(self): self.assertEqual(self.freeze()['programs'],c.TARGET)
    def test_no_oracle_in_selection(self):
        with self.assertRaises(ValueError): c.select(self.fit,self.observations(self.fit))
    def test_no_test_in_selection(self):
        with self.assertRaises(ValueError): c.select([c.visible(r) for r in self.test],self.observations(self.test))
    def test_missing_observations(self):
        with self.assertRaises(ValueError): c.select([c.visible(r) for r in self.fit],{})
    def test_restricted_only_rejected(self):
        a=self.freeze(lambda r:{'free':None,'restricted':self.oracle[r['id']]}); self.assertEqual(a,{'programs':{},'facts':{}})
    def test_fit_gate_not_aggregate(self):
        def bad(r):
            v=self.clean(r)
            if r['id'] in ('copy-0','copy-1'): v['restricted']=None
            return v
        self.assertNotIn('copy',self.freeze(bad)['programs'])
    def test_heldout_failure_no_reselection(self):
        def bad(r): return {'free':None,'restricted':None} if r['task']=='copy' else self.clean(r)
        a=c.qualify(self.freeze(),self.test,self.observations(self.test,bad)); self.assertNotIn('copy',a['programs'])
    def test_consistent_wrong_facts_rejected(self):
        def bad(r): return {'free':'london','restricted':'london'} if r['task']=='fact' else self.clean(r)
        self.assertEqual(c.qualify(self.freeze(bad),self.test,self.observations(self.test,bad))['facts'],{})
    def test_factual_template_failure(self):
        obs=self.observations(self.test); obs['fact-0-3']['free']=None
        self.assertNotIn('France',c.qualify(self.freeze(),self.test,obs)['facts'])
    def test_clean_replay(self):
        a=self.final(); self.assertEqual(len(a['facts']),12)
        for r in self.test:
            y=c.evaluate(a,r['task'],r.get('x'),r.get('country'),allow_fixture=True)
            self.assertEqual(y,None if r['task']=='fact' and not r['seen'] else r['oracle'])
    def test_fixture_not_production(self): self.assertIsNone(c.evaluate(self.final(),'copy',[1]))
    def test_scope_and_identity(self):
        a=self.final()
        for task,x in [('copy',[True]),('copy',[64]),('copy',[1,2]),('sequence',[1,2,4]),('lookup',[1,2,2]),('lookup',[1,1,0]),('compose',[1,2,0,2,0]),('unsupported',[1])]: self.assertIsNone(c.evaluate(a,task,x,allow_fixture=True))
        a['revision']='changed'; self.assertIsNone(c.evaluate(a,'copy',[1],allow_fixture=True))
    def test_full_fixture_run(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'evidence'; r=c.run(self.clean,out); self.assertEqual((r['covered'],r['correct'],r['heldout']),(96,96,108)); self.assertEqual(r['evidence_kind'],'synthetic_fixture'); self.assertEqual(c.sha(json.loads((out/'frozen.json').read_text())),r['frozen_sha'])
            with self.assertRaises(FileExistsError): c.run(self.clean,out)

if __name__=='__main__': unittest.main(verbosity=2)
