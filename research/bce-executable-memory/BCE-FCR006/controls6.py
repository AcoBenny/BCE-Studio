from env6 import ARMS,check,sha,dump
from grammar import factor,execute,decode,load_library
from run6 import child
from learn6 import train
from source6 import draw
from lift6 import extract
from replay6 import replay
import unittest,codec


class Red(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = draw('00'*32)

    def test_factor_entire_permutation_domain(self):
        for i in range(40320):
            c = codec.unrank(i)
            pool = {}
            root = factor(c,pool)
            nodes = list(pool)
            self.assertEqual([execute(nodes,root,k) for k in range(8)],c)

    def test_source_swap(self):
        with self.assertRaises(ValueError):
            extract(dict(source=self.tasks[1]['source'],digest=sha(self.tasks[0]['source'])))

    def test_leak(self):
        s = self.tasks[1]['source']
        with self.assertRaises(ValueError):
            extract(dict(source=s,digest=sha(s),oracle={}))

    def test_bad_program(self):
        for raw in (b'',bytes([8,1,1,1,1]),bytes([9,255,255,255,1]),bytes(10),bytes([16]*9)):
            with self.assertRaises(ValueError):
                decode(raw,'recursive',([],[]))

    def test_revision(self):
        with self.assertRaises(ValueError):
            train(dict(machine={},arm='rank',state={},revision=sha([])))
        with self.assertRaises(ValueError):
            replay(dict(archive={},revision=sha([])))

    def test_definition(self):
        for lib in (b'1',bytes([0,255,255]),bytes([2,0,0]),bytes(51)):
            with self.assertRaises(ValueError):
                load_library(lib,'recursive')

    def test_prefix_and_prior_only(self):
        for a in ARMS:
            state = dict(n=0,library='',pending={})
            for t in self.tasks:
                o = t['oracle']
                m = dict(q=o['initial'],cols=list(map(list,zip(*o['transition']))))
                r = train(dict(machine=m,state=state,revision=sha(state),arm=a))
                env = load_library(bytes.fromhex(state['library']),a)
                self.assertEqual(decode(bytes.fromhex(r['code']),a,env),(m['q'],m['cols']))
                state = r['state']

    def test_filtered(self):
        m = []
        tasks = child('source6','00'*32,m)
        self.assertEqual(tasks,self.tasks)
        codes = []
        for t in tasks:
            o = t['oracle']
            codes.append((bytes([o['initial']])+b''.join(codec.rank(c).to_bytes(2,'little')
                          for c in zip(*o['transition']))).hex())
        a = dict(arm='rank',codes=codes,library='')
        rows = child('replay6',dict(archive=a,revision=sha(a)),m)['results']
        self.assertEqual(len(child('score6',dict(tasks=tasks,rows=rows,commit=sha(tasks),causal=True),m)),128)
