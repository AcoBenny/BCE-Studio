"""Diagnostic-only contracts. Do not simulate native qualification."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import native_preflight_economics as d


class EconomicsTests(unittest.TestCase):
    def test_exact_nested_accounting(self):
        ticks=iter([0,2,7,10])
        l=d.Ledger(lambda:next(ticks))
        sentinel=object()
        self.assertIs(l.call('root',lambda:l.call('nested',lambda:sentinel)),sentinel)
        self.assertEqual(l.rows['root']['exclusive_ns'],5)
        self.assertEqual(l.rows['nested']['inclusive_ns'],5)
        self.assertEqual(d.verify_ledger(l.rows,'root'),10)

    def test_original_exception_propagates(self):
        l=d.Ledger()
        exc=ValueError('HOLD_EXACT')
        def bad():raise exc
        with self.assertRaises(ValueError) as cm:l.call('root',bad)
        self.assertIs(cm.exception,exc)
        self.assertEqual(l.rows['root']['errors'],1)
        d.verify_ledger(l.rows,'root')

    def test_wrapped_once(self):
        l=d.Ledger();seen=[]
        value=object()
        def f(a,*,b):seen.append((a,b));return value
        self.assertIs(l.wrap('root',f)(3,b=4),value)
        self.assertEqual(seen,[(3,4)])

    def test_invalid_clock_balance_refused(self):
        with self.assertRaisesRegex(ValueError,'HOLD_PHASE_ACCOUNTING'):
            d.verify_ledger({'root':dict(calls=1,inclusive_ns=10,exclusive_ns=9,errors=0)},'root')

    def test_transport_preserves_interpreter_flags_and_arguments(self):
        b=Path('C:/repo/backend_capability.py')
        args=[sys.executable,'-I','-B',str(b),'--worker','archive','stage','4']
        observed=d.traced_argv(args,b,Path('C:/source root'))
        self.assertEqual(observed[:3],args[:3])
        self.assertEqual(observed[3],str(d.HERE))
        self.assertEqual(observed[4:],['--worker',str(Path('C:/source root')),*args[5:]])

    def test_transport_rejects_different_worker_or_flags(self):
        b=Path('C:/repo/backend_capability.py')
        for args in ([sys.executable,'-B','-I',str(b),'--worker','a','s','4'],
            [sys.executable,'-I','-B','other','--worker','a','s','4']):
            with self.assertRaisesRegex(ValueError,'HOLD_PROBE_TRANSPORT'):
                d.traced_argv(args,b,Path('C:/root'))

    def test_command_separation(self):
        self.assertEqual(d.command_phase('powershell.exe',['-Command','Get-CimInstance Win32_Processor']),'powershell_cpu_gpu_identity')
        self.assertEqual(d.command_phase('powershell.exe',['-Command','Get-Volume -FilePath']),'powershell_storage_inventory')
        self.assertEqual(d.command_phase('nvidia-smi',[]),'nvidia_metadata_command')

    def test_receipt_exclusive_and_bounded(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'row'
            d.write_receipt(p,{'authority':False})
            self.assertEqual(d.read_receipt(p),{'authority':False})
            with self.assertRaises(FileExistsError):d.write_receipt(p,{})
            p.write_bytes(b' '* (d.MAX_RECEIPT+1))
            with self.assertRaisesRegex(ValueError,'HOLD_PHASE_RECEIPT_BOUND'):d.read_receipt(p)

    def test_refusal_status_preserved(self):
        actual=dict(status='HOLD_PREFLIGHT_JOB_GUARD',registered_capabilities=0,authority=False,
            model_downloads=0,model_loads=0,real_dispatches=0,physical_qualification='NOT_RUN')
        self.assertEqual(d.scope(actual)['status'],actual['status'])
        actual['model_loads']=1
        with self.assertRaisesRegex(ValueError,'HOLD_DIAGNOSTIC_SCOPE'):d.scope(actual)

    def fixture_rows(self):
        return [dict(schema=d.SCHEMA,mode=m,authority=False,owned_session_removed=True,
            result=dict(registered_capabilities=1,exact_scope={'same':True}),
            phases={'bridge_root':dict(calls=1,inclusive_ns=10,exclusive_ns=10,errors=0)} if m.endswith('-traced') else {},
            children=[{'worker':{}}] if m.endswith('-traced') else []) for m in d.ROWS]

    def test_summary_never_promotes_authority(self):
        r=d.summarize(self.fixture_rows())
        self.assertTrue(r['exact_scope_parity'])
        self.assertEqual(r['scoped_passes'],4)
        self.assertIs(r['authority'],False)
        self.assertEqual(r['product_decision'],'NO_CHANGE')
        self.assertEqual(r['prior_refusal_cause'],'UNKNOWN_NOT_RECORDED')

    def test_missing_trace_and_refusal_not_pass(self):
        rows=self.fixture_rows()
        rows[1]['children']=[]
        rows[1]['result']['registered_capabilities']=0
        r=d.summarize(rows)
        self.assertFalse(r['instrumentation_complete'])
        self.assertFalse(r['exact_scope_parity'])
        self.assertEqual(r['scoped_passes'],3)

    def test_differing_scope_not_parity(self):
        rows=self.fixture_rows()
        rows[-1]['result']['exact_scope']['same']=False
        self.assertFalse(d.summarize(rows)['exact_scope_parity'])

    def test_incomplete_trial_matrix_refused(self):
        with self.assertRaisesRegex(ValueError,'HOLD_PHASE_MATRIX'):d.summarize(self.fixture_rows()[:-1])


if __name__=='__main__':unittest.main()
