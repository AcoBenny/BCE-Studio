from common import sha, check
import generate, discover, runtime, judge, campaign
import unittest, copy, tempfile
from pathlib import Path


class Controls(unittest.TestCase):
    def setUp(self):
        self.tasks = generate.generate('00'*32)
        self.s = self.tasks[0]['views'][2]
        self.p = dict(source=self.s,digest=sha(self.s),bank=[],revision=sha([]))
        self.r = discover.learn(self.p)

    def test_isolated_roles(self):
        m = []
        task = campaign.call('generate','00'*32,m)[0]
        r = campaign.call('discover',self.p,m)
        replay = campaign.call('runtime',dict(bank=[],revision=sha([]),programs=r['programs']),m)
        result = campaign.call('judge',dict(source=self.s,oracle=task['oracle'],report=r,
                              frozen=sha(r),replay=replay),m)
        self.assertEqual(result['words'],1365)

    def test_source_digest(self):
        with self.assertRaises(ValueError):
            discover.learn(dict(self.p,source=self.tasks[1]['views'][2]))

    def test_leak(self):
        with self.assertRaises(ValueError):
            discover.learn(dict(self.p,oracle={}))

    def test_negative_rail(self):
        self.s['right'][0][-1]=1
        with self.assertRaises(ValueError):
            discover.learn(dict(self.p,digest=sha(self.s)))

    def test_sham(self):
        other = self.tasks[1]
        judge.reference(other['views'][2],other['oracle'])
        with self.assertRaises(ValueError):
            judge.reference(other['views'][2],self.tasks[0]['oracle'])

    def test_frozen_mutation(self):
        altered = copy.deepcopy(self.r)
        altered['programs']['warm']=''
        with self.assertRaisesRegex(ValueError,'frozen'):
            judge.score(dict(oracle=self.tasks[0]['oracle'],source=self.s,report=altered,frozen=sha(self.r)))

    def test_corrupt_bank(self):
        with self.assertRaises(ValueError):
            runtime.replay(dict(bank=[[1]],revision=sha([])))
        with self.assertRaises(ValueError):
            discover.learn(dict(self.p,bank=[[0]*8]*8,revision=sha([[0]*8]*8)))

    def test_depth_and_trailing(self):
        for raw in (b'R\0'+bytes([16]*5),b'R\0'+bytes(5),b'R\0'+bytes([32]*4),
                    b'R\0'+bytes([255]*4),b'R\0'+bytes([230]*4)):
            with self.assertRaises(ValueError):
                runtime.decode(raw.hex(),[])

    def test_novel_recombination(self):
        bank = [list(c) for t in self.tasks[:2] for c in zip(*t['oracle']['transition'])]
        for t in self.tasks[2:]:
            outputs = []
            for s in t['views']:
                r = discover.learn(dict(source=s,digest=sha(s),bank=bank,revision=sha(bank)))
                outputs.append(r['programs'])
                for h in r['programs'].values():
                    self.assertEqual(runtime.decode(h,bank)[1],t['oracle']['transition'])
                self.assertEqual(runtime.decode('5200'+''.join(r['trees']),[])[1],t['oracle']['transition'])
            self.assertEqual(outputs[0],outputs[1])
            self.assertEqual(outputs[1],outputs[2])

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'lock'
            campaign.write(p,{})
            with self.assertRaises(FileExistsError):
                campaign.write(p,{})
