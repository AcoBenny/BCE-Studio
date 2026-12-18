"""Model-free adapter integration, using one existing tiny synthetic comparison."""
import unittest
import windows_worker as worker
import authority as a
class Fix(unittest.TestCase):
    def test_actual_portable_comparator(self):
        b,m,c=worker.canonical_modules()
        from test_canonical import pair
        ids=[1,3]
        refs,candidate=pair('trace-off',ids)
        result=m.compare(refs,candidate,dict(mode='trace-off',ids=ids))
        self.assertEqual(result['comparison'],'MATCHED_FROZEN_CASE_ONLY')
        self.assertFalse(result['independence_certified'])
        with self.assertRaises(a.Hold):m.gate.request(dict(mode='trace-off',ids=[512]))
    def test_native_digest(self):
        self.assertTrue(a.valid(a.native_source_digest()))
if __name__=='__main__':unittest.main(verbosity=2)
