"""Focused new model-free Windows adapter checks; no native execution here."""
import unittest
from pathlib import Path
import authority as a
import prepare_windows as gen
import campaign as core
import windows_campaign
import windows_worker
import windows_private
HERE=Path(__file__).resolve().parent
class Adapter(unittest.TestCase):
    def test_native_target_inventory(self):
        src=(HERE/'CMakeLists.txt').read_text()
        for t in ('bce-operational-tokenizer','bce-operational-capture','bce-operational-guardian','bce-synthetic-guardian','bce-operational-fixture','bce-operational-watchdog'):
            self.assertIn('add_executable('+t,src)
    def test_guardian_and_ancestry(self):
        g=(HERE/'guardian.cpp').read_text();c=(HERE/'custody.hpp').read_text()
        for term in ('FILE_SHARE_READ','FILE_FLAG_OPEN_REPARSE_POINT','SE_DACL_PROTECTED','CREATE_NEW'):self.assertIn(term,c)
        self.assertLess(g.index('AssignProcessToJobObject'),g.index('ResumeThread'))
        self.assertIn('verify_modules', (HERE/'operational_source.hpp').read_text())
    def test_watchdog_tree(self):
        s=(HERE/'watchdog.cpp').read_text()
        self.assertLess(s.index('AssignProcessToJobObject'),s.index('ResumeThread'))
        for term in ('JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE','JOB_OBJECT_LIMIT_ACTIVE_PROCESS','TerminateJobObject','ActiveProcesses==0','brain identity','1800000','BCE_WATCHDOG_JOB'):self.assertIn(term,s)
    def test_portable_generation(self):
        g=gen.generate();self.assertEqual(len(g),3)
        self.assertNotIn('llama_model_load_from_file(',g['capture_windows.cpp'])
        self.assertNotIn('/proc/self/fd/',g['capture_windows.cpp'])
    def test_scope_and_campaign(self):
        s=(HERE/'windows_campaign.py').read_text()
        for term in ('wp.require_watchdog','O3_ONE_OFFLINE_CPU_CAMPAIGN','clock.begin()','a.freeze','len(bindings)==90','worker.canonical_modules','runtime_check','group-comparison.json'):self.assertIn(term,s)
        self.assertIn('standalone O3 capture forbidden',(HERE/'windows_entry.py').read_text())
    def test_non_windows_refusal(self):
        import sys
        if sys.platform!='win32':
            with self.assertRaises(a.Hold):windows_private.require_watchdog()
    def test_toolset(self):self.assertTrue(a.valid(a.toolset_digest()))
if __name__=='__main__':unittest.main(verbosity=2)
