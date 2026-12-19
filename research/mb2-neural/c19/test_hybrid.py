import ast,sys,tempfile,unittest,shutil
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]/'bce-executable-memory/BCE-FCR015';sys.path.insert(0,str(ENGINE));sys.path.insert(0,str(HERE.parent/'c18'))
import hybrid_engine as he
import progressive_compiler as pc
from fixture import make_source,oracle
SOURCE=HERE.parent/'c18/sample-source.json';PROGRAM=HERE.parent/'c18/sample-program.json'
BRAIN=HERE.parent/'c15/tiny-mixed.bcebrain';BSHA='233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911'
class Tests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.db=self.root/'registry.sqlite'
    def tearDown(self):self.tmp.cleanup()
    def test_finite_qualified_and_rollback(self):
        with he.Registry(self.db) as r:
            v=r.activate('finite',SOURCE,he.FINITE_SOURCE,PROGRAM,he.FINITE_PROGRAM)
            out=r.finite(he.FINITE_SOURCE,1,18);self.assertEqual(out['route'],'COGNITIVE_C18');self.assertEqual(out['hypothesis'],1);self.assertIsNone(out['truth'])
            self.assertEqual(r.finite(he.FINITE_SOURCE,8,0)['route'],'UNKNOWN')
            s=make_source('wrong_teacher');p=self.root/'wrong.json';p.write_bytes(pc.canonical(s));sha=pc.digest(s)
            new=r.activate('finite',p,sha)
            self.assertEqual(r.finite(sha,0,24,p)['route'],'NEURAL_FINITE')
            self.assertEqual(r.finite(he.FINITE_SOURCE,0,24)['route'],'UNKNOWN')
            self.assertEqual(r.finite(sha,0,24)['route'],'UNKNOWN')
            r.rollback('finite',v['revision'])
            self.assertEqual(r.finite(he.FINITE_SOURCE,0,24)['route'],'COGNITIVE_C18')
            r.invalidate('finite',v['revision'])
            with self.assertRaises(ValueError):r.rollback('finite',v['revision'])
    def test_incremental_reopen_and_tamper(self):
        with he.Registry(self.db) as r:
            r.activate('text',BRAIN,BSHA)
            a=r.text(BSHA,'ab',3,BRAIN,persist=True);self.assertEqual(a['route'],'NEURAL_C17')
            self.assertEqual(r.text(BSHA,'ab',3,persist=True)['route'],'UNKNOWN')
        with he.Registry(self.db) as r:
            b=r.text(BSHA,'ab',3,BRAIN,persist=True);c=r.text(BSHA,'ab',3,persist=True)
            self.assertEqual(b['route'],'NEURAL_C17');self.assertEqual(c['route'],'EXACT_NEURAL_REUSE')
            self.assertEqual(a['result'],b['result']);self.assertEqual(b['result'],c['result']);self.assertIsNone(c['truth'])
            self.assertEqual(r.text(BSHA,'ab',4,persist=True)['route'],'UNKNOWN')
            self.assertEqual(r.text(BSHA,'ab',3,budget=2*1024**2,persist=True)['route'],'UNKNOWN')
            p=self.root/'tampered.bcebrain';shutil.copyfile(BRAIN,p);raw=bytearray(p.read_bytes());raw[100]^=1;p.write_bytes(raw)
            with self.assertRaises(ValueError):r.text(BSHA,'ab',3,p,persist=True)
    def test_conflict_sticky(self):
        with he.Registry(self.db) as r:
            v=r.activate('text',BRAIN,BSHA)
            a=r.text(BSHA,'ab',3,BRAIN,persist=True);r.text(BSHA,'ab',3,BRAIN,persist=True)
            fake=dict(a['result']);fake['text']='different'
            with patch.object(he,'direct_text',return_value=fake):
                x=r.text(BSHA,'ab',3,BRAIN,audit=True,persist=True)
            self.assertEqual(x['route'],'CONFLICT');self.assertIsNone(x['truth'])
            self.assertEqual(r.text(BSHA,'ab',3,persist=True)['route'],'CONFLICT')
            r.rollback('text',v['revision'])
            self.assertEqual(r.text(BSHA,'ab',3,persist=True)['route'],'CONFLICT')
    def test_forgery(self):
        with he.Registry(self.db) as r:
            s=make_source('wrong_teacher');p=self.root/'wrong.json';p.write_bytes(pc.canonical(s))
            with self.assertRaises(ValueError):r.activate('finite',p,pc.digest(s),PROGRAM,he.FINITE_PROGRAM)
            with self.assertRaises(ValueError):r.activate('finite',SOURCE,he.FINITE_SOURCE,PROGRAM,'0'*64)
            r.activate('text',BRAIN,BSHA);r.text(BSHA,'ab',3,BRAIN,persist=True);r.text(BSHA,'ab',3,BRAIN,persist=True)
            r.db.execute("update c19_entry set body=?",(b'{}',))
            with self.assertRaises(ValueError):r.text(BSHA,'ab',3,persist=True)
    def test_finite_conflict_and_no_truth(self):
        with he.Registry(self.db) as r:
            v=r.activate('finite',SOURCE,he.FINITE_SOURCE,PROGRAM,he.FINITE_PROGRAM)
            actual=r.finite(he.FINITE_SOURCE,0,25)['hypothesis']
            with patch.object(pc,'forward',return_value=1-actual):
                self.assertEqual(r.finite(he.FINITE_SOURCE,0,25,SOURCE,audit=True)['route'],'CONFLICT')
            self.assertEqual(r.finite(he.FINITE_SOURCE,0,25)['route'],'UNKNOWN')
            with self.assertRaises(ValueError):r.rollback('finite',v['revision'])
            self.assertEqual(r.db.execute("select action from c19_event order by id desc").fetchone()[0],'FINITE_CONFLICT')
    def test_text_refusal_and_invalidation(self):
        with he.Registry(self.db) as r:
            v=r.activate('text',BRAIN,BSHA)
            refusal={'status':'GENERATION_REFUSED','stop_reason':'UNSUPPORTED_PIECE'}
            with patch.object(he,'direct_text',return_value=refusal):
                self.assertEqual(r.text(BSHA,'ab',3,BRAIN,persist=True)['route'],'NEURAL_C17')
            self.assertEqual(r.text(BSHA,'ab',3,persist=True)['route'],'UNKNOWN')
            self.assertEqual(r.text(BSHA,'ab',3,BRAIN,persist=True)['route'],'CONFLICT')
            self.assertEqual(r.text(BSHA,'ab',3,BRAIN,persist=True)['route'],'CONFLICT')
            r.invalidate('text',v['revision'])
            self.assertEqual(r.text(BSHA,'ab',3,persist=True)['route'],'UNKNOWN')
            with self.assertRaises(ValueError):r.activate('text',BRAIN,BSHA)
    def test_studio(self):
        tree=ast.parse((ENGINE/'studio.py').read_text());fn=next(x for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and x.name=='operate')
        env={};exec(compile(ast.Module(body=[fn],type_ignores=[]),'studio.py','exec'),env)
        op=env['operate'];op('hybrid-activate',db=self.db,kind='finite',path=SOURCE,expected=he.FINITE_SOURCE,program=PROGRAM,program_sha=he.FINITE_PROGRAM)
        r=op('hybrid-finite',db=self.db,expected=he.FINITE_SOURCE,group=0,x=25)
        self.assertEqual(r['route'],'COGNITIVE_C18');self.assertIsNone(r['truth'])
if __name__=='__main__':unittest.main(verbosity=2)
