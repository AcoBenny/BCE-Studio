import copy, unittest, tempfile
from pathlib import Path
import audit, batch, lift, codec
from audit import sha


class Controls(unittest.TestCase):
    def setUp(self):
        items = iter(audit.fixtures())
        _, self.s, self.o = next(items)
        _, self.post, _ = next(items)
        self.r = lift.extract(self.s,sha(self.s))
        self.machine,_ = audit.reference(self.s,self.o)

    def test_salt_and_opening(self):
        packet = {'x':1}
        salt = bytes(32)
        seal = audit.commitment(packet,salt)
        with self.assertRaises(ValueError):
            audit.commitment(packet,b'')
        for p,k in [({},salt),(packet,bytes(range(32)))]:
            with self.assertRaises(ValueError):
                audit.inspect_freeze(p,k,seal,sha(self.r),self.r)
        self.assertIn('HOLD',audit.inspect_freeze(packet,salt,seal,sha(self.r),self.r))

    def test_repair_after_freeze(self):
        seal = audit.commitment({},bytes(32))
        with self.assertRaises(ValueError):
            audit.inspect_freeze({},bytes(32),seal,sha(self.r),{})

    def test_wrong_source(self):
        with self.assertRaises(ValueError):
            lift.extract(self.post,sha(self.s))

    def test_invalid_graph(self):
        for s,x in [(self.s,-1),(self.post,2),(self.s,True)]:
            s['matrix'][0][0]=x
            with self.assertRaises(ValueError):
                lift.extract(s,sha(s))

    def test_metadata(self):
        self.s['oracle']=self.o
        with self.assertRaises(ValueError):
            lift.extract(self.s,sha(self.s))

    def test_wrong_truth(self):
        wrong = copy.deepcopy(self.o)
        wrong['transition'][0][0] ^= 1
        with self.assertRaises(ValueError):
            audit.reference(self.s,wrong)

    def test_rehashed_false_program(self):
        self.r['programs']['P']='50'+'00'*9
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            batch.publish(Path(d),self.r,self.machine,self.s)

    def test_cache_corrupt(self):
        with tempfile.TemporaryDirectory() as d:
            batch.publish(Path(d),self.r,self.machine,self.s)
            (Path(d)/self.r['semantic']).write_bytes(b'bad')
            with self.assertRaises(ValueError):
                batch.publish(Path(d),self.r,self.machine,self.s)

    def test_revision(self):
        self.s['core']['alphabet'].reverse()
        self.r['source']=sha(self.s)
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            batch.publish(Path(d),self.r,self.machine,self.s)

    def test_program_guards(self):
        p = bytes.fromhex(self.r['programs']['P'])
        for bad in (p[:-1],p+b'0',b'?',b'P'+b'\xff'*9,p[:-1]+b'\x80'):
            with self.assertRaises(ValueError):
                codec.decode(bad)
        for w in ([0]*6,[True],[-1],[4],''):
            with self.assertRaises(ValueError):
                codec.play(self.machine,w)

    def test_non_permutation_fallback(self):
        t = [[0]*4 for _ in range(8)]
        r = lift.propose(0,t)
        self.assertEqual(r['selected'],'T')
        self.assertEqual(codec.decode(bytes.fromhex(r['programs']['T'])),(0,t))

    def test_near_cycle(self):
        t = [[(i+j+1)%8 for j in range(4)] for i in range(8)]
        t[0][3],t[1][3] = t[1][3],t[0][3]
        r = lift.propose(0,t)
        self.assertNotIn('C',r['programs'])
        self.assertIn('shift witness',[x[0] for x in r['rejected']])

    def test_rank(self):
        for n in range(40320):
            self.assertEqual(codec.rank(codec.unrank(n)),n)
