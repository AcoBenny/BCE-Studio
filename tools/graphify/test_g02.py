import unittest
import g02

class G02(unittest.TestCase):
    def test_nested_and_independent_coverage(self):
        facts = g02.extract("app/a.py", b"def outer():\n    class Inner:\n        def x(self):\n            return f()\n")
        rows = {"app/a.py":{"facts":facts}}
        graph = {"nodes":[{"id":"a","label":"outer()","source_file":"app/a.py","source_location":"L1"},{"id":"x","label":".x()","source_file":"app/a.py","source_location":"L3"}],"links":[]}
        _, coverage, _ = g02.links_and_coverage(rows,graph)
        self.assertEqual((coverage["total"],coverage["matched"]),(3,2))
        self.assertEqual(facts["symbols"][-1]["qualified"],"outer.Inner.x")
        self.assertEqual(facts["calls"][0]["target"],"f")

    def test_incremental_reconciliation(self):
        def row(p,b):
            return dict(path=p,blob=b,mode="100644")
        a,b,c = row("a","1"),row("b","2"),row("c","3")
        old,_ = g02.reconcile([a,b],{},lambda r:r["blob"])
        seen=[]
        new,counts = g02.reconcile([a,c],old,lambda r:seen.append(r["path"]) or r["blob"])
        self.assertEqual((seen,counts),(["c"],dict(parsed=1,reused=1,removed=1)))
        self.assertNotIn("b",new)
        modified = row("a","4")
        _,counts = g02.reconcile([modified,c],new,lambda r:r["blob"])
        self.assertEqual(counts,dict(parsed=1,reused=1,removed=0))

    def test_global_cross_layer_recomputed_after_removal(self):
        sources = {
            "app/a.html": b'<button id="go"></button><script src="a.js"></script>',
            "app/a.js": b'$("go").onclick = () => call("run"); function call(op){return request("/api/" + op)}',
            "app/s.py": b'def server(adapter):\n    routes = {"/api/" + op: op for op in adapter.operations}\n',
            "app/adapter.py": b'OPS = {"run"}\nclass Adapter:\n    operations = OPS\n'}
        records = {p:{"facts":g02.extract(p,raw)} for p,raw in sources.items()}
        graph = {"nodes":[],"links":[]}
        links,_,_ = g02.links_and_coverage(records,graph)
        self.assertEqual({e["relation"] for e in links["cross"]},
                         {"html_asset","dom_id","http_dispatch","adapter_operation"})
        records.pop("app/adapter.py")
        links,_,_ = g02.links_and_coverage(records,graph)
        self.assertNotIn("adapter_operation",{e["relation"] for e in links["cross"]})

    def test_scope_and_parse_failure(self):
        self.assertTrue(g02.extra("app/converter.html"))
        self.assertFalse(g02.extra("research/model.json"))
        self.assertFalse(g02.extra("app/../secret.json"))
        self.assertEqual(g02.extract("app/a.py",b"def :")["status"],"PARSE_ERROR")

if __name__ == "__main__":
    unittest.main()
