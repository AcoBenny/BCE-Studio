import unittest
from warm_counter_probe import Ledger, snapshot, integer_value, evidence, NAMES


def metrics(p='0',d='0',extra=''):
    return (f'# TYPE {NAMES[0]} counter\n{NAMES[0]} {p}\n# TYPE {NAMES[1]} counter\n{NAMES[1]} {d}\n'+extra).encode()


def row():
    return dict(cache_prompt=False,cache_n=0,prompt_n=3,predicted_n=1,prompt_tokens=[1,2,3],generated_tokens=[9])


class CounterTests(unittest.TestCase):
    def test_exact_native_schema(self):
        self.assertEqual(snapshot(200,metrics('1.2e1','4.0')),(12,4))
        self.assertEqual(snapshot(200,metrics()),(0,0))
    def test_http_and_missing(self):
        for status,data in ((503,metrics()),(200,b''),(200,metrics().replace(NAMES[1].encode(),b'unknown'))):
            with self.assertRaises(ValueError):snapshot(status,data)
    def test_fraction_bounds_and_nan(self):
        for raw in ('1.1','-1','NaN','inf','1e99','1025','1x','1 2'):
            with self.assertRaises(ValueError):integer_value(raw)
    def test_duplicates_and_types(self):
        for data in (metrics(extra=f'{NAMES[0]} 0\n'),metrics().replace(b'counter',b'gauge'),metrics(extra=f'# TYPE {NAMES[1]} counter\n')):
            with self.assertRaises(ValueError):snapshot(200,data)
    def test_label_and_alias_hold(self):
        for data in (metrics().replace((NAMES[0]+' 0').encode(),(NAMES[0]+'{slot="0"} 0').encode()),metrics(extra='llamacpp:prompt_tokens 0\n')):
            with self.assertRaises(ValueError):snapshot(200,data)
    def test_idle_native_gauge(self):
        self.assertEqual(snapshot(200,metrics(extra='# TYPE llamacpp:requests_processing gauge\nllamacpp:requests_processing 0\n')),(0,0))
        with self.assertRaises(ValueError):snapshot(200,metrics(extra='# TYPE llamacpp:requests_processing gauge\nllamacpp:requests_processing 1\n'))
    def test_warm_exact_ledger(self):
        l=Ledger()
        for i in range(3):
            l.guard((3*i,i));l.before_post((3*i,i));l.accept((3*(i+1),i+1),row())
        self.assertEqual(l.total,(9,3));self.assertEqual(len(l.rows),3)
        with self.assertRaises(ValueError):l.guard((9,3))
    def test_cold_nonzero_and_replay(self):
        l=Ledger()
        with self.assertRaises(ValueError):l.guard((1,0))
        l.guard((0,0))
        with self.assertRaises(ValueError):l.guard((0,0))
        l.before_post((0,0))
        with self.assertRaises(ValueError):l.before_post((0,0))
    def test_external_activity_and_reset(self):
        l=Ledger();l.guard((0,0))
        with self.assertRaises(ValueError):l.before_post((1,0))
        l.before_post((0,0));l.accept((3,1),row())
        for bad in ((0,0),(4,1),(3,2),(2,1)):
            with self.assertRaises(ValueError):l.guard(bad)
        self.assertEqual(l.total,(3,1))
    def test_invalid_delta_no_commit(self):
        l=Ledger();l.guard((0,0));l.before_post((0,0))
        for bad in ((0,0),(3,2),(4,1)):
            with self.assertRaises(ValueError):l.accept(bad,row())
        bad=row();bad['cache_prompt']=True
        with self.assertRaises(ValueError):l.accept((3,1),bad)
        self.assertEqual(l.total,(0,0));self.assertEqual(l.rows,[])
    def test_native_evidence_no_other_content(self):
        e=evidence(200,metrics(extra='irrelevant_metric 123\n'))
        self.assertFalse(any('irrelevant_metric' in line for line in e['native_lines']))
        self.assertEqual(len(e['sha256']),64)

if __name__=='__main__':unittest.main()
