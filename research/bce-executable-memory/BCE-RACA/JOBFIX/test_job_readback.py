"""Focused portable tests, not Windows Job execution."""
import json
import unittest
from pathlib import Path
from unittest.mock import patch
import managed_winjob as J
import gguf_manager as G
import test_gguf as fixture

class JobReadback(unittest.TestCase):
    def fields(self, cap):
        return {'flags':J.FLAGS,'active_processes':1,'process_commit_bytes':cap,'job_commit_bytes':cap,
                'process_user_ticks':7200*10_000_000,'job_user_ticks':7200*10_000_000}
    def test_rounding_never_increases_budget(self):
        for page in (4096,65536):
            for n in (4889820265,5132487516,2**32,2**32+1):
                cap=J.align_limit(n,page);self.assertLessEqual(cap,n);self.assertLess(n-cap,page);self.assertEqual(cap%page,0)
    def test_invalid_budget(self):
        for n,p in ((0,4096),(100,4096),(2**32,0),(2**32,5000),(True,4096)):
            with self.assertRaises(ValueError):J.align_limit(n,p)
    def test_exact_readback(self):
        n=4889820265;cap=J.align_limit(n,4096);v=self.fields(cap);r=J.verify(v,v.copy(),n,4096);self.assertEqual(r['mismatches'],[]);self.assertEqual(r['requested_commit_bytes'],n)
    def test_each_field_remains_enforced(self):
        v=self.fields(2**32)
        for k in v:
            bad=v.copy();bad[k]=0
            with self.assertRaises(J.JobReadbackError) as ctx:J.verify(v,bad,2**32,4096)
            self.assertIn(k,ctx.exception.job_readback['mismatches'])
    def test_upward_rounding_rejected(self):
        v=self.fields(2**32);bad=v.copy();bad['job_commit_bytes']+=4096
        with self.assertRaises(J.JobReadbackError):J.verify(v,bad,2**32,4096)
    def test_breakaway_rejected(self):
        v=self.fields(2**32);bad=v.copy();bad['flags']|=0x800
        with self.assertRaises(J.JobReadbackError):J.verify(v,bad,2**32,4096)
    def test_managed_failure_receipt(self):
        t=fixture.Tests();t.setUp()
        try:
            ids=t.import_both();v=self.fields(2**32);bad=v.copy();bad['job_commit_bytes']-=4096
            try:J.verify(v,bad,2**32,4096)
            except J.JobReadbackError as exc:
                with patch.object(G,'Owned',side_effect=exc):
                    with self.assertRaises(J.JobReadbackError):t.b.start(ids[0])
            r=json.loads((Path(t.b.last_report)/'admission.json').read_text());self.assertFalse(r['native_launch']);self.assertTrue(r['launch_attempted']);self.assertEqual(r['job_readback']['mismatches'],['job_commit_bytes']);self.assertEqual(r['job_readback']['observed'],bad);self.assertIsNone(t.b.proc)
        finally:t.tearDown()
if __name__=='__main__':unittest.main()
