"""Focused G08 reference/oracle and receipt boundary controls, not prior suite replay."""
import copy
from pathlib import Path
import tempfile
import time
import unittest

import native_batch_probe as g

class ProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.seed=Path(cls.tmp.name)/"seed.db"
        cls.raw=g.seed(cls.seed)
        _,S,cls.B,_=g.sources_loaded()
        cls.cells=cls.B.read_cells(cls.seed,S.SC)
        _,cls.goals,cls.expected=g.fixture_data()
        r=S.Runtime(cls.seed,S.SC)
        try:
            cls.rows=[cls.B.strict(cls.B.canon(r.query(x,budget=g.BUDGET,
                      learn=False,route="auto",trace=False)),1048576) for x in cls.goals]
        finally:
            r.close()

    def test_reference_individual_and_persistent_exact_each_size(self):
        for size in g.SIZES:
            results=[g.worker(mode,size,self.seed,g.sha(self.raw),time.perf_counter_ns())
                     for mode in ("reference_single","reference_grouped")]
            self.assertEqual(len({r[phase]["semantic_sha256"] for r in results
                                  for phase in ("cold","warm")}),1)
            self.assertEqual(results[0]["cold"]["results"][0]["matches"],[["reach","a0","z0"]])
        self.assertEqual(self.seed.read_bytes(),self.raw)

    def test_reference_source_digest_refusal(self):
        with self.assertRaisesRegex(ValueError,"seed identity"):
            g.worker("reference_single",1,self.seed,"0"*64,time.perf_counter_ns())
        self.assertEqual(self.seed.read_bytes(),self.raw)

    def test_complete_ordered_oracle(self):
        r=g.validate_rows(self.rows,self.goals,self.expected,self.cells,self.B)
        self.assertEqual(len(r["results"]),12)
        self.assertEqual(sum(x["status"]=="UNKNOWN" for x in r["results"]),3)
        self.assertEqual(r["results"][3]["matches"],[["power","c1","245"]])

    def test_reject_partial_reordered_or_fabricated_answer(self):
        altered=copy.deepcopy(self.rows)
        altered[1]["matches"]=[["current","c0","999"]]
        for rows in (self.rows[:-1], list(reversed(self.rows)), altered):
            with self.assertRaises(ValueError):
                g.validate_rows(rows,self.goals,self.expected,self.cells,self.B)

    def test_reject_forged_proof_and_negative_proof(self):
        rows=copy.deepcopy(self.rows)
        rows[0]["proof"][0]["cell"]="0"*64
        with self.assertRaises(ValueError):
            g.validate_rows(rows,self.goals,self.expected,self.cells,self.B)
        rows=copy.deepcopy(self.rows)
        rows[2]["proof"]=rows[0]["proof"]
        with self.assertRaises(ValueError):
            g.validate_rows(rows,self.goals,self.expected,self.cells,self.B)

    def test_batch_shared_cap_and_per_goal_bound(self):
        value={"complete":True,"results":copy.deepcopy(self.rows),
               "work":sum(max(1,r["work"]) for r in self.rows)}
        self.assertEqual(g.batch_rows(value,12),self.rows)
        for change in (lambda x:x.update(complete=False),lambda x:x.update(work=0),
                       lambda x:x["results"].pop(),
                       lambda x:x["results"][0].update(work=g.BUDGET+1),
                       lambda x:x["results"][0].update(work=True)):
            v=copy.deepcopy(value);change(v)
            with self.assertRaises(ValueError):g.batch_rows(v,12)

    def test_no_partial_summary(self):
        with self.assertRaisesRegex(ValueError,"trial count"):g.summarize([])

if __name__=="__main__":
    unittest.main()
