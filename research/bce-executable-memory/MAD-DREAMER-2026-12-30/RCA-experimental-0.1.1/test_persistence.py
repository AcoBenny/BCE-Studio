import tempfile, unittest
from pathlib import Path
from persistence import PersistentGovernor
class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.p=Path(self.tmp.name)/'state.json'
    def open(self,n=3): return PersistentGovernor(self.p,'contract',n)
    def test_resume(self):
        g=self.open(); g.finish(g.reserve('a'),'ok',1,lambda c,s:c=='ok'); h=self.open(); self.assertEqual((h.spent,h.best),(1,(1,'ok')))
    def test_pending_hold(self):
        self.open().reserve('a'); h=self.open(); self.assertEqual(h.stop,'HOLD_PENDING'); self.assertRaises(RuntimeError,h.reserve,'b')
    def test_lock(self):
        self.open(); self.assertRaises(ValueError,self.open,5)
    def test_queue(self):
        g=self.open(); g.reserve('a'); g.discover('a',['b','c'],1,'fixture'); self.assertEqual(len(self.open().queue),2); self.assertRaises(ValueError,g.discover,'a',['d'],1,'fixture')
    def test_cancel_pending(self):
        g=self.open(); t=g.reserve('a'); g.cancel(); self.assertRaises(RuntimeError,g.finish,t,'x',1,lambda c,s:True)
    def test_invalid_score(self):
        g=self.open(); t=g.reserve('a'); self.assertRaises(ValueError,g.finish,t,'x',float('nan'),lambda c,s:True)
