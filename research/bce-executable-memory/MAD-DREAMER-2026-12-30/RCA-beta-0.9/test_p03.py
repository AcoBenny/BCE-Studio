import unittest
from p03 import prepare, grade, digest

class P03(unittest.TestCase):
    def setUp(self):self.p=prepare()
    def test_reproducibility(self):self.assertEqual(self.p,prepare())
    def test_pairs_and_blind_ids(self):
        a=self.p["allocation"];self.assertEqual(len(a),24)
        self.assertEqual(len({x["blind_id"] for x in a}),24)
        for case in self.p["grader"]:
            self.assertEqual({x["arm"] for x in a if x["case"]==case},{"A","B"})
    def test_blind_order(self):
        self.assertTrue(all(set(x)=={"blind_id","case"} for x in self.p["blind_order"]))
        self.assertTrue(all("key" not in x for x in self.p["prompts"]))
    def test_four_classes(self):
        from collections import Counter
        self.assertEqual(Counter(x["class"] for x in self.p["prompts"]),{x:3 for x in ("logic","debug","evidence","planning")})
    def test_frozen_hashes(self):
        for k in ("prompts","grader","allocation","blind_order"):
            self.assertEqual(self.p["plan"][k+"_sha256"],digest(self.p[k]))
    def test_oracle_and_false_pass(self):
        for cid,key in self.p["grader"].items():
            self.assertEqual(grade(cid,key,self.p["grader"])["exact"],1)
        cid="evidence-1";bad={**self.p["grader"][cid],"verdict":"PASS"}
        self.assertTrue(grade(cid,bad,self.p["grader"])["critical_false_pass"])
    def test_malformed_false_pass(self):
        self.assertTrue(grade("evidence-1",{"verdict":"PASS"},self.p["grader"])["critical_false_pass"])
    def test_bool_not_number(self):
        key=self.p["grader"]["logic-1"];bad={**key,"count":True}
        self.assertEqual(grade("logic-1",bad,self.p["grader"])["exact"],0)
    def test_not_run(self):
        self.assertEqual(self.p["plan"]["status"],"NOT_RUN")
        self.assertEqual(self.p["plan"]["session_outputs"],0)
if __name__=="__main__":unittest.main()
