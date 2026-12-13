"""Native-only MB2 qualification on disposable lab directories."""
import argparse,json,sys,tempfile,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
from native_registry import Store,initialize_lab,FixedRuntime,S,B,C,digest

class NativeTests(unittest.TestCase):
    def test_learning_macro_restore(self):
        with tempfile.TemporaryDirectory() as td:
            p=initialize_lab(Path(td)/'lab')
            with Store(p,EXE) as s:
                old=B.file_state(s.open()[1])
                for source,raw,status in [('unknown','{}','INSUFICIENT'),('voltage-c0',json.dumps(dict(C.SOURCES['voltage-c0']['proposal'],value='25')),'INVALID')]:
                    preview=s.preview_proposal(source,raw)
                    self.assertEqual(preview['record']['status'],status)
                    s.commit_proposal(source,raw,preview['approval'],True)
                    self.assertEqual(B.file_state(s.open()[1]),old)
                seed={'source':'synthetic','rules':['ohm-current'],'facts':[['voltage','c1','12'],['resistance','c1','3']]}
                s.commit(seed,s.preview(seed)['digest'])
                raw=json.dumps(C.SOURCES['power-v1']['proposal'])
                pr=s.preview_proposal('power-v1',raw)
                self.assertEqual(pr['record']['status'],'VALID')
                with self.assertRaises(ValueError):s.commit_proposal('power-v1',raw,pr['approval'],False)
                base=s.commit_proposal('power-v1',raw,pr['approval'],True)
                goal=['power','c1','?v']
                self.assertEqual(s.query(goal)['matches'],[['power','c1','48']])
                cid=s.clues(base,'power')['candidates'][0]['id']
                pr=s.consolidate_preview(base,cid,goal)
                rid=s.consolidate(base,cid,goal,pr['digest'],True)
                witness=s.reuse(rid,cid,goal)
                self.assertTrue(witness['verified'])
            script="import sys,json;from native_registry import Store;from pathlib import Path; s=Store(Path(sys.argv[1]),Path(sys.argv[2])); r=s.reuse(s.open()[0],sys.argv[3],['power','c1','?v']); print(json.dumps(r));s.close()"
            run=subprocess.run([sys.executable,'-B','-c',script,str(p),str(EXE),cid],cwd=Path(__file__).parent,capture_output=True,text=True,check=True,timeout=120)
            fresh=json.loads(run.stdout)
            self.assertEqual(fresh['revision'],rid)
            self.assertEqual(fresh['proof'],witness['proof'])
            self.assertEqual(fresh['matches'],[['power','c1','48']])
            self.assertTrue(fresh['verified'])
            with Store(p,EXE) as s:
                self.assertEqual(s.open()[0],rid)
                dep=pr['dependencies'][1]
                cascade=s.cascade_preview(rid,dep)
                revoked=s.cascade(rid,dep,cascade['digest'],True)
                self.assertEqual(s.registry()['records'][-1]['effective_status'],'REVOKED')
                self.assertFalse(s.query(goal)['verified'])
                with self.assertRaises(ValueError):s.reuse(revoked,cid,goal)
                s.restore(rid,s.restore_preview(rid)['digest'])
                recovered=s.reuse(s.open()[0],cid,goal)
                self.assertTrue(recovered['verified'])
                self.assertEqual(recovered['proof'],witness['proof'])
                self.assertIn(revoked,[x['revision'] for x in s.history()])

    def test_fixed_bulk(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'stage.db'
            r=FixedRuntime(EXE,p,S.SC)
            bodies=[S.clean_fact(['edge',f'x{i}','end']) for i in range(65)]
            calls=[]
            request=r.request
            def observe(req,write=False):
                if req['op']=='add_batch':calls.append(len(req['bodies']))
                return request(req,write)
            with patch.object(r,'request',side_effect=observe):
                r.add_many([(b,digest(b)) for b in bodies])
            self.assertEqual(calls,[32,32,1])
            self.assertEqual(len(r.request({'op':'snapshot'})['cells']),65)

    def test_no_fallback(self):
        with tempfile.TemporaryDirectory() as td:
            p=initialize_lab(Path(td)/'lab')
            with self.assertRaises(ValueError):Store(p,None)
            with Store(p,EXE) as s:
                with self.assertRaises(ValueError):s.bundle_preview({})
                with self.assertRaises(ValueError):s.bundle_import({})

    def test_native_capacity_refuses_macro_preview_without_mutation(self):
        with tempfile.TemporaryDirectory() as td, Store(initialize_lab(Path(td)/'lab'), EXE) as s:
            data={'source':'synthetic capacity premises','rules':['ohm-current','electrical-power'],
                  'facts':[['voltage','c1','12'],['resistance','c1','3']]}
            s.commit(data,s.preview(data)['digest'])
            for first in range(0,252,32):
                data={'source':'synthetic capacity fixtures',
                      'facts':[['edge',f'cap{i}','end'] for i in range(first,min(first+32,252))]}
                s.commit(data,s.preview(data)['digest'])
            rid,db,_=s.open()
            before=B.file_state(db)
            self.assertEqual(s.state()['total'],256)
            goal=['power','c1','?v']
            self.assertTrue(s.query(goal)['verified'])
            cid=s.clues(rid,'power')['candidates'][0]['id']
            with self.assertRaisesRegex(ValueError,'capacity'):
                s.consolidate_preview(rid,cid,goal)
            self.assertEqual(s.open()[0],rid)
            self.assertEqual(B.file_state(s.open()[1]),before)

    def test_transport_failure_refuses_query_without_fallback(self):
        with tempfile.TemporaryDirectory() as td, Store(initialize_lab(Path(td)/'lab'), EXE) as s:
            data={'source':'synthetic fallback control','facts':[['voltage','c1','12']]}
            rid=s.commit(data,s.preview(data)['digest'])
            self.assertTrue(s.query(['voltage','c1','?v'])['verified'])
            before=B.file_state(s.open()[1])
            with patch.object(FixedRuntime,'request',side_effect=S.Hold('test transport unavailable')):
                with self.assertRaisesRegex(ValueError,'test transport unavailable'):
                    s.query(['voltage','c1','?v'])
            self.assertEqual(s.last['op'],'query')
            self.assertEqual(s.last['engine'],'Rust native')
            self.assertEqual(s.open()[0],rid)
            self.assertEqual(B.file_state(s.open()[1]),before)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--exe',type=Path,required=True)
    parser.add_argument('tests',nargs='*')
    args=parser.parse_args(); EXE=args.exe.resolve()
    if not EXE.is_file():parser.error('Existing trusted R2 executable required')
    unittest.main(argv=[sys.argv[0],*args.tests],verbosity=2)
