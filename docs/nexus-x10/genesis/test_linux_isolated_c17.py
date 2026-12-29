"""G16.4 native worker and adversarial contract checks; no new trained model."""
import copy
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import linux_isolated_c17 as x


class IsolatedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract=x.qualification_probe(authorize=True)
        cls.live=x.run(x.TINY,x.TINY.parent,authorize=True)

    def test_native_parent_readback_and_refusals(self):
        r=self.contract
        self.assertEqual(r['status'],'PASS_SCOPED_ISOLATED_CONTRACT')
        self.assertTrue(r['parent_limit_readback'])
        self.assertEqual(r['native_witness'],dict(oversize_mmap='ENOMEM',fork='EAGAIN',parent_death_signal=9))
        self.assertEqual(r['worker']['address_space_bytes'],x.CAP)
        self.assertEqual(r['worker']['nproc'],0)
        self.assertEqual(r['worker']['core_bytes'],0)
        self.assertTrue(0<r['worker']['rss_bytes']<=x.CAP)
        self.assertTrue(0<r['worker']['vm_peak_bytes']<=x.CAP)

    def test_exact_atlas_fixture_parity_and_release(self):
        r=self.contract
        a=r['atlas'];o=a['observations'];m=o['logical_memory']
        self.assertEqual(r['release'],'OWNED_PIDFD_CHILD_EXIT')
        self.assertEqual(a['release'],'READER_KV_CACHE_RELEASED')
        self.assertEqual(o['output_sha256'],x.OUTPUT)
        self.assertEqual((o['mapped_event_count'],m['read_calls'],m['raw_bytes']),(452,84,237472))
        self.assertEqual(a['binding']['artifact_sha256'],x.SHA)
        self.assertIsNone(o['os_host_budget_at_admission'])
        self.assertEqual(a['real_trace'],'NOT_RUN')
        self.assertEqual(r['real_dispatches'],0)

    def test_actual_linux_missing_commit_fail_closed(self):
        r=self.live
        self.assertEqual(r['status'],'HOLD_C17_HOST_OR_SOURCE_PREFLIGHT')
        self.assertEqual(r['atlas']['failure_code'],'HOLD_HOST_RESOURCE_OR_VOLUME')
        self.assertFalse(r['atlas']['backend_invoked'])
        self.assertEqual(r['real_dispatches'],0)
        self.assertIsNone(r['host_launch_guard']['original_commit'])
        self.assertEqual(r['release'],'OWNED_PIDFD_CHILD_EXIT')
        self.assertTrue(r['parent_limit_readback'])
        self.assertEqual(r['atlas']['observations'],{})

    def test_authorize_and_precancel(self):
        self.assertEqual(x.run(x.TINY,x.TINY.parent)['status'],'NOT_RUN_NOT_AUTHORIZED')
        self.assertEqual(x.qualification_probe()['status'],'NOT_RUN_NOT_AUTHORIZED')
        r=x.run(x.TINY,x.TINY.parent,authorize=True,cancel=lambda:True)
        self.assertEqual((r['status'],r['worker_started']),('HOLD_WORKER_CANCELLED',False))

    def test_invalid_or_tampered_fixture(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'wrong.bcebrain'
            for data in (b'x',x.TINY.read_bytes()[:-1]+b'\x00'):
                # ensure the same-size mutation differs
                if data==x.TINY.read_bytes():data=data[:-1]+b'\xff'
                p.write_bytes(data)
                r=x.run(p,Path(td),authorize=True)
                self.assertEqual((r['status'],r['worker_started']),('HOLD_ISOLATED_FIXTURE',False))
            r=x.run(p.with_suffix('.missing'),Path(td),authorize=True)
            self.assertEqual(r['status'],'HOLD_ISOLATED_INPUT')

    def test_native_cancellation_owned_exit(self):
        count=0
        def cancel():
            nonlocal count
            count+=1
            return count>=2
        r=x.qualification_probe(authorize=True,cancel=cancel)
        self.assertEqual(r['status'],'HOLD_WORKER_CANCELLED')
        self.assertTrue(r['worker_started'])
        self.assertEqual(r['release'],'OWNED_CHILD_EXIT')
        self.assertEqual(r['observations'],{})
        # Cancellation releases the cooperating launch lock.
        lock=x.acquire_slot();os.close(lock)

    def test_concurrent_slot_denial_and_release(self):
        lock=x.acquire_slot()
        try:
            r=x.qualification_probe(authorize=True)
            self.assertEqual((r['status'],r['worker_started']),('HOLD_ISOLATED_BUSY',False))
        finally:os.close(lock)
        lock=x.acquire_slot();os.close(lock)

    def test_pressure_guard_rejects_before_worker(self):
        x.host_guard(x.TINY.parent) # load pinned original module
        import cog004_resources as cog
        with patch.object(cog,'sample',return_value=dict(ram_total=8*2**30,ram=1,storage=10*2**30,commit=None)):
            r=x.run(x.TINY,x.TINY.parent,authorize=True)
            self.assertEqual((r['status'],r['worker_started']),('HOLD_WORKER_RAM_OR_STORAGE',False))
        with patch.object(cog,'sample',return_value=dict(ram_total=8*2**30,ram=7*2**30,storage=1,commit=None)):
            r=x.run(x.TINY,x.TINY.parent,authorize=True)
            self.assertEqual((r['status'],r['worker_started']),('HOLD_WORKER_RAM_OR_STORAGE',False))

    def test_frame_bounds_and_duplicate_refusal(self):
        for raw in (b'{"x":1,"x":2}',b'{"x":NaN}',b'[]',b' '* (x.MAX_FRAME+1)):
            with self.assertRaises((ValueError,TypeError)):x.decode(raw)
        with self.assertRaisesRegex(ValueError,'HOLD_FRAME_BOUND'):x.encode({'x':'a'*x.MAX_FRAME})

    def test_result_binding_and_parity_attack(self):
        r=self.contract
        v=dict(r['worker'],atlas=r['atlas'],nonce='a'*32)
        ready={k:v[k] for k in ('nonce','pid','start_ticks','script_sha256')}
        x.validate_result(v,ready,'CONTRACT')
        for field in ('nonce','pid','script_sha256','start_ticks'):
            attack=dict(v,**{field:None})
            with self.assertRaisesRegex(ValueError,'HOLD_WORKER_RESULT_BINDING'):x.validate_result(attack,ready,'CONTRACT')
        attack=copy.deepcopy(v);attack['atlas']['observations']['output_sha256']='f'*64
        with self.assertRaisesRegex(ValueError,'HOLD_ATLAS_PARITY'):x.validate_result(attack,ready,'CONTRACT')

    def test_no_contract_promotion_into_live(self):
        r=self.contract
        self.assertFalse(r['authority']);self.assertEqual(r['trained_model'],'NOT_RUN')
        self.assertEqual(r['atlas']['evidence_class'],'AUTHORED_FIXTURE_CONTRACT_ONLY')
        v=dict(r['worker'],atlas=r['atlas'],nonce='a'*32,mode='LIVE')
        ready={k:v[k] for k in ('nonce','pid','start_ticks','script_sha256')}
        with self.assertRaisesRegex(ValueError,'HOLD_LIVE_RESULT'):x.validate_result(v,ready,'LIVE')

    def test_inherited_lower_cap_not_raised(self):
        code="""import os,resource,sys
sys.path.insert(0,sys.argv[1])
import linux_isolated_c17 as x
resource.setrlimit(resource.RLIMIT_AS,(x.CAP//2,x.CAP//2))
try:x.native_limits(os.getppid())
except ValueError as exc:
 assert str(exc)=='HOLD_INHERITED_LIMIT'
 assert resource.getrlimit(resource.RLIMIT_AS)==(x.CAP//2,x.CAP//2)
else:raise AssertionError('lower inherited cap accepted')
"""
        result=subprocess.run([sys.executable,'-I','-S','-B','-c',code,str(x.HERE)],capture_output=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr.decode())


if __name__=='__main__':unittest.main(verbosity=2)
