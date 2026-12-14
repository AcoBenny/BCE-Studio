import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import startup_capture as SC
import report_tools as R
import test_reports as T
import test_gguf as F
import gguf_manager as G

class Capture(unittest.TestCase):
    def test_missing_empty_present(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); self.assertEqual(SC.log_info(p,SC.NAMES[0])['status'],'MISSING')
            (p/SC.NAMES[0]).touch(); self.assertEqual(SC.log_info(p,SC.NAMES[0])['status'],'EMPTY')
            (p/SC.NAMES[1]).write_bytes(b'unknown argument\n'); self.assertEqual(SC.log_info(p,SC.NAMES[1],True)['tail'],'unknown argument\n')
    def test_bounded_tail_and_link_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/SC.NAMES[0]).write_bytes(b'abcdef'); (p/SC.NAMES[1]).symlink_to(p/SC.NAMES[0])
            with patch.object(SC,'CAP',3):
                self.assertEqual(SC.log_info(p,SC.NAMES[0],True),{'status':'PRESENT','bytes':6,'tail':'def','truncated':True})
            self.assertEqual(SC.log_info(p,SC.NAMES[1],True)['status'],'REFUSED')
    def test_diagnostic_no_clipboard_and_no_key(self):
        t=T.Reports();t.setUp()
        try:
            (t.gguf/'session.key').write_text('must-not-read');(t.gguf/SC.NAMES[1]).write_text('fixture stderr');(t.gguf/SC.NAMES[2]).unlink()
            b=t.a('gguf','diagnostic');r=json.loads(b['text']);self.assertEqual(b['name'],'BCE-startup-diagnostic.json');self.assertEqual(r['logs'][SC.NAMES[2]]['status'],'MISSING');self.assertEqual(r['logs'][SC.NAMES[1]]['tail'],'fixture stderr');self.assertNotIn('must-not-read',b['text'])
        finally:t.tearDown()
    def test_empty_log_is_not_copy_success(self):
        t=T.Reports();t.setUp()
        try:
            (t.gguf/SC.NAMES[2]).write_text('  ')
            with self.assertRaisesRegex(ValueError,'gol'):t.a('gguf','log')
        finally:t.tearDown()
    def test_failed_launch_records_log_presence(self):
        t=F.Tests();t.setUp()
        try:
            ids=t.import_both()
            def fail(args,*rest):
                folder=Path(args[args.index('--log-file')+1]).parent;(folder/SC.NAMES[1]).write_text('fixture failure');raise ValueError('test start')
            with patch.object(G,'Owned',side_effect=fail),self.assertRaisesRegex(ValueError,'test start'):t.b.start(ids[0])
            r=json.loads((Path(t.b.last_report)/'admission.json').read_text());self.assertEqual(r['startup_logs'][SC.NAMES[1]]['status'],'PRESENT');self.assertFalse(r['native_launch']);self.assertTrue(r['launch_attempted'])
        finally:t.tearDown()
if __name__=='__main__':unittest.main()
