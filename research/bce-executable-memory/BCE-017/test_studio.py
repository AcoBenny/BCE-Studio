import json, tempfile, unittest
from pathlib import Path
from studio import Store, B

class StudioTests(unittest.TestCase):
    def test_import_query_revoke(self):
        with tempfile.TemporaryDirectory() as td:
            with Store(Path(td)/'data',None) as s:
                self.assertEqual(s.state()['active'],0)
                data={'source':'User-owned test records','facts':[['edge','a','b'],['edge','b','c']]}
                before=s.state()['revision'];p=s.preview(data)
                self.assertEqual(s.state()['revision'],before)
                with self.assertRaises(ValueError):s.commit(data,'0'*64)
                s.commit(data,p['digest']);self.assertEqual(s.state()['active'],2)
                self.assertEqual(s.query(['edge','a','b'])['status'],'OK')
                self.assertEqual(s.query(['edge','a','c'])['status'],'UNKNOWN')
                with self.assertRaises(ValueError):s.commit(data,p['digest'])
                rid=s.state()['cells'][0]['id'];s.revoke(rid,s.state()['revision'])
                self.assertEqual(s.state()['active'],1)
            with Store(Path(td)/'data',None) as s:self.assertEqual(s.state()['active'],1)
    def test_validation(self):
        with tempfile.TemporaryDirectory() as td:
            with Store(Path(td)/'data',None) as s:
                for facts in [[['resistance','r','0']],[['edge','?x','b']],[['bad','a','b']],[['voltage','a','2/4']]]:
                    with self.assertRaises(ValueError):s.preview({'source':'own','facts':facts})
                with self.assertRaises(ValueError):s.preview({'source':'','facts':[['edge','a','b']]})
                with self.assertRaises(FileExistsError):Store(Path(td)/'data',None)
                self.assertEqual(s.state()['active'],0)
    def test_stage_failure_and_integrity(self):
        with tempfile.TemporaryDirectory() as td:
            with Store(Path(td)/'data',None) as s:
                base=s.state()['revision'];data={'source':'User-owned','facts':[['edge','a','b'],['edge','b','c']]};preview=s.preview(data);original=s.call
                def fail(db,req,write=False):
                    if req.get('body',{}).get('atom')==['edge','b','c']:raise ValueError('injected test failure')
                    return original(db,req,write)
                s.call=fail
                with self.assertRaises(ValueError):s.commit(data,preview['digest'])
                s.call=original;self.assertEqual(s.state()['revision'],base);self.assertEqual(s.state()['active'],0)
                s.commit(data,preview['digest']);self.assertEqual(s.state()['active'],2)
                other={'source':'Other owner data','facts':[['edge','c','d']]};p=s.preview(other);s.revoke(s.state()['cells'][0]['id'],s.state()['revision'])
                with self.assertRaises(ValueError):s.commit(other,p['digest'])
                rid,db,m=s.open();raw=db.read_bytes();db.write_bytes(raw+b'x')
                with self.assertRaises(ValueError):s.state()
                db.write_bytes(raw);self.assertEqual(s.state()['active'],1)
    def test_missing_native(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'data'
            with self.assertRaises(ValueError):Store(p,Path(td)/'not-an-executable')
            self.assertFalse((p/'CURRENT').exists());self.assertFalse((p/'writer.lock').exists())
if __name__=='__main__':unittest.main(verbosity=2)
