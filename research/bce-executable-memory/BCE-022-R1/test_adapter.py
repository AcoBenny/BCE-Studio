import unittest
from pathlib import Path
from unittest.mock import patch
from prepare_r1 import build
build()
from adapter_r1 import NativeRuntime,S,Hold
class AdapterTest(unittest.TestCase):
    def test_grouping(self):
        items=[(b,S.digest(b)) for b in [S.clean_fact(['edge',f'n{i}','end']) for i in range(65)]]
        runtime=NativeRuntime(Path('fixture'),Path('fixture.db'),S.SC)
        with patch('adapter_r1.run_session',side_effect=lambda argv,reqs,**kw:{'status':'OK','values':[{'id':S.digest(r['body'])} for r in reqs]}) as m:
            runtime.add_many(items);self.assertEqual([len(x.args[1]) for x in m.call_args_list],[32,32,1]);self.assertEqual(runtime.calls,65)
    def test_fail_no_replay(self):
        runtime=NativeRuntime(Path('fixture'),Path('fixture.db'),S.SC);b=S.clean_fact(['edge','x','end'])
        with patch('adapter_r1.run_session',return_value={'status':'HOLD','reason':'fixture'}) as m:
            with self.assertRaises(Hold):runtime.add_many([(b,S.digest(b))])
            self.assertEqual(m.call_count,1)
    def test_wrong_identity(self):
        runtime=NativeRuntime(Path('fixture'),Path('fixture.db'),S.SC);b=S.clean_fact(['edge','x','end'])
        with patch('adapter_r1.run_session',return_value={'status':'OK','values':[{'id':'wrong'}]}) as m:
            with self.assertRaises(Hold):runtime.add_many([(b,S.digest(b))])
            self.assertEqual(m.call_count,1)
    def test_cap(self):
        runtime=NativeRuntime(Path('fixture'),Path('fixture.db'),S.SC);runtime.calls=1100
        with patch('adapter_r1.run_session') as m:
            with self.assertRaises(Hold):runtime.request({'op':'hello'})
            self.assertFalse(m.called)
if __name__=='__main__':unittest.main(verbosity=2)
