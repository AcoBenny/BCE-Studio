"""Visible implementer controls; not independent qualification."""
import json, tempfile, unittest
from pathlib import Path
from registry import Store, initialize_lab, C, B

class RegistryTests(unittest.TestCase):
    def test_persistence_and_negative_learning(self):
        with tempfile.TemporaryDirectory() as d:
            p=initialize_lab(Path(d)/'lab')
            with Store(p) as s:
                _,db,_=s.open()
                original=B.sha(B.file_state(db))
                raw='{}'
                preview=s.preview_proposal('unregistered-source',raw)
                self.assertEqual(preview['record']['status'],'INSUFICIENT')
                s.commit_proposal('unregistered-source',raw,preview['approval'],True)
                self.assertEqual(B.sha(B.file_state(s.open()[1])),original)
                bad=dict(C.SOURCES['voltage-c0']['proposal'],value='25')
                raw=json.dumps(bad)
                preview=s.preview_proposal('voltage-c0',raw)
                self.assertEqual(preview['record']['status'],'INVALID')
                s.commit_proposal('voltage-c0',raw,preview['approval'],True)
                self.assertEqual(B.sha(B.file_state(s.open()[1])),original)
                raw=json.dumps(C.SOURCES['voltage-c0']['proposal'])
                preview=s.preview_proposal('voltage-c0',raw)
                self.assertEqual(preview['record']['status'],'VALID')
                with self.assertRaises(ValueError):
                    s.commit_proposal('voltage-c0',raw,preview['approval'],False)
                with self.assertRaises(ValueError):
                    s.commit_proposal('voltage-c0',raw,'0'*64,True)
                s.commit_proposal('voltage-c0',raw,preview['approval'],True)
                result=s.query(['voltage','c0','?v'])
                self.assertTrue(result['verified'])
                self.assertEqual(result['matches'],[['voltage','c0','24']])
                cid=preview['record']['cell_id']
                revision=s.open()[0]
            with Store(p) as s:
                self.assertEqual(s.open()[0],revision)
                self.assertEqual([x['effective_status'] for x in s.registry()['records']],['INSUFICIENT','INVALID','VALID'])
                self.assertTrue(s.query(['voltage','c0','?v'])['verified'])
                s.revoke(cid,revision)
                self.assertEqual(s.registry()['records'][-1]['effective_status'],'REVOKED')
                self.assertFalse(s.query(['voltage','c0','?v'])['verified'])

    def test_history_restore_preserves_learning(self):
        with tempfile.TemporaryDirectory() as d:
            p=initialize_lab(Path(d)/'lab')
            with Store(p) as s:
                first=s.open()[0]
                raw=json.dumps(C.SOURCES['voltage-c0']['proposal'])
                preview=s.preview_proposal('voltage-c0',raw)
                s.commit_proposal('voltage-c0',raw,preview['approval'],True)
                self.assertEqual(len(s.history()),2)
                restore=s.restore_preview(first)
                s.restore(first,restore['digest'])
                self.assertEqual(len(s.history()),3)
                self.assertEqual(s.registry()['records'][0]['effective_status'],'REVOKED')
                self.assertFalse(s.query(['voltage','c0','?v'])['verified'])

    def test_stale_preview_and_lab_boundary(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):Store(Path(d))
            p=initialize_lab(Path(d)/'lab')
            with Store(p) as s:
                a=s.preview_proposal('unregistered','{}')
                b=s.preview_proposal('other','{}')
                s.commit_proposal('other','{}',b['approval'],True)
                with self.assertRaises(ValueError):
                    s.commit_proposal('unregistered','{}',a['approval'],True)
                self.assertEqual(len(s.registry()['records']),1)

if __name__=='__main__':unittest.main(verbosity=2)
