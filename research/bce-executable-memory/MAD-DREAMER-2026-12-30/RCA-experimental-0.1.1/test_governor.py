import unittest
from governor import Governor
class Tests(unittest.TestCase):
    def test_limits(self):
        for n in range(11):
            g=Governor(n)
            for i in range(n): g.finish(g.reserve(str(i)),i,i,lambda c,s:True)
            with self.assertRaises(RuntimeError): g.reserve('extra')
    def test_invalid(self):
        for n in (-1,11,True,1.5):
            with self.assertRaises(ValueError): Governor(n)
    def test_pending(self):
        g=Governor(); g.reserve('a')
        with self.assertRaises(RuntimeError): g.reserve('b')
    def test_retention(self):
        g=Governor(); g.finish(g.reserve('a'),'good',2,lambda c,s:True)
        g.finish(g.reserve('b'),'bad',1,lambda c,s:True)
        g.finish(g.reserve('c'),'fake',99,lambda c,s:False)
        self.assertEqual(g.best,(2,'good')); self.assertEqual(g.stop,'NO_PROGRESS')
    def test_depth_duplicate(self):
        g=Governor(); g.finish(g.reserve('a',2),1,1,lambda c,s:True)
        for issue,depth in [('a',0),('b',3)]:
            with self.assertRaises(ValueError): g.reserve(issue,depth)
    def test_cancel(self):
        g=Governor(); g.cancel()
        with self.assertRaises(RuntimeError): g.reserve('a')
if __name__=='__main__': unittest.main()
