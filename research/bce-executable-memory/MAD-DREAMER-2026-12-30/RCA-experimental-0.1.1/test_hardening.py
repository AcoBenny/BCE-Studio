import unittest,tempfile
from pathlib import Path
from persistence import PersistentGovernor
class Hardening(unittest.TestCase):
 def test_rollback(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'state'; g=PersistentGovernor(p,'x'); old=p.read_bytes(); g.reserve('a'); p.write_bytes(old)
   with self.assertRaises(ValueError): PersistentGovernor(p,'x')
 def test_depth(self):
  with tempfile.TemporaryDirectory() as d:
   g=PersistentGovernor(Path(d)/'state','x',5)
   for i in range(3):
    t=g.reserve(str(i),i)
    if i<2: g.discover(str(i),[str(i+1)],i+1,'e')
    else:
     with self.assertRaises(ValueError): g.discover('2',['3'],1,'e')
    g.finish(t,i,i,lambda c,s:True)
