"""Actual C17 fixture computation; not trained-model or physical-SSD qualification."""
import tempfile
import unittest
from pathlib import Path
import shutil
import sys
import neural_memory as m

ROOT=m.ROOT
TINY=ROOT/'research/mb2-neural/c15/tiny-mixed.bcebrain'
SHA='233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911'
WORK=(('ab',3),('a',8),('ab a',8))

class NeuralMemoryTests(unittest.TestCase):
    def generate(self,prompt='ab',limit=3,**kw):
        return m.generate(TINY,SHA,prompt,limit,**kw)
    def test_exact_original_parity(self):
        for prompt,limit in WORK:
            ref=m.ad.generate(TINY,SHA,prompt,limit,trace=True)
            out=self.generate(prompt,limit,trace=True)
            self.assertTrue(m.parity(ref,out['generation']))
            self.assertTrue(out['memory']['released'])
    def test_native_boundaries_real_reads(self):
        r=self.generate(cache_bytes=0)['memory']
        self.assertGreater(r['read_calls'],0)
        self.assertGreater(r['decoded_misses'],0)
        self.assertEqual(r['raw_bytes'],r['decoded_raw_bytes'])
        self.assertEqual(r['reader_tensor_requested_bytes'],r['raw_bytes'])
        self.assertEqual(r['reader_tensor_read_bytes'],r['raw_bytes'])
        self.assertGreater(r['mat_calls'],0)
        self.assertGreater(r['forward_steps'],0)
        self.assertFalse(r['authority'])
    def test_explicit_demand_only(self):
        a=self.generate(cache_bytes=0,read_ahead_cap=1)
        b=self.generate(cache_bytes=0,read_ahead_cap=4)
        self.assertTrue(m.parity(a['generation'],b['generation']))
        self.assertEqual(a['memory']['read_ahead_calls'],0)
        self.assertGreater(b['memory']['read_ahead_calls'],0)
        self.assertGreater(a['memory']['read_calls'],b['memory']['read_calls'])
        self.assertEqual(a['memory']['raw_bytes'],b['memory']['raw_bytes'])
    def test_cache_hit_and_decoded_misses(self):
        r=self.generate(cache_bytes=65536)['memory']
        self.assertGreater(r['cache_hits'],0);self.assertGreater(r['decoded_misses'],0)
        self.assertLessEqual(r['peak_decoded_cache_bytes'],r['admitted_cache_bytes'])
        self.assertTrue(r['released'])
    def test_budget_not_expanded(self):
        for cap in (1,2,4):
            r=self.generate(read_ahead_cap=cap)['memory']
            self.assertLessEqual(r['effective_read_ahead'],r['original_admitted_read_ahead'])
            self.assertLessEqual(r['effective_read_ahead'],cap)
            self.assertLessEqual(r['peak_raw_slab_bytes'],r['admitted_slab_bytes'])
            self.assertLessEqual(r['estimated_array_envelope_bytes'],r['budget_bytes'])
    def test_unsupported_routes_hold(self):
        for mode in ('ANN','Vulkan','CUDA','Metal','UNKNOWN'):
            r=self.generate(route=mode)
            self.assertEqual(r['status'],'HOLD_BACKEND_MEMORY_CONTROL')
            self.assertEqual(r['dispatches'],0)
    def test_invalid_cap_and_budget(self):
        for cap in (0,5,True,None):
            with self.assertRaises(ValueError):self.generate(read_ahead_cap=cap)
        for budget in (0,True,128*1024-1):
            with self.assertRaises(ValueError):self.generate(budget=budget)
    def test_wrong_expected_source_rejected(self):
        with self.assertRaises(ValueError):m.generate(TINY,'0'*64,'ab',3)
    def test_cancellation_releases(self):
        events=[]
        r=self.generate(cancel=lambda:bool(events),on_token=events.append)
        self.assertEqual(r['generation']['stop_reason'],'CANCELLED')
        self.assertTrue(r['memory']['released'])
        self.assertEqual(len(events),1)
    def test_bounded_trace_no_tensor_payload(self):
        r=self.generate()['memory']
        self.assertLessEqual(len(r['samples']),m.MAX_SAMPLES)
        self.assertEqual(len(r['event_sha256']),64)
        self.assertGreater(r['event_count'],len(r['samples']))
        self.assertTrue(all('payload' not in row for row in r['samples']))
        self.assertEqual(r['physical_ssd_io'],'UNOBSERVED')
    def test_pending_raw_identity_and_revision(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'brain.bcebrain';shutil.copyfile(TINY,p)
            d=m.MemoryDecoder(p,SHA,prompt='ab',limit=3)
            with d:
                raw=d.raw('output_norm.weight',0,1)
                bad=bytes([raw[0]^1])+raw[1:]
                with self.assertRaises(ValueError):d.decode(('output_norm.weight',0,1),bad)
            self.assertIsNone(d.pending)
            self.assertTrue(d._closed)
    def test_default_trace_disabled(self):
        self.assertNotIn('logits',self.generate()['generation'])
    def test_event_bound_fail_closed(self):
        old=m.MAX_EVENTS
        try:
            m.MAX_EVENTS=1
            with self.assertRaisesRegex(ValueError,'HOLD_OBSERVATION_BOUND'):self.generate()
        finally:m.MAX_EVENTS=old
    def test_file_revision_rejected_or_native_denial(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'brain.bcebrain';shutil.copyfile(TINY,p)
            d=m.MemoryDecoder(p,SHA,prompt='ab',limit=3)
            with d:
                try:
                    with p.open('r+b') as f:
                        f.seek(-1,2);b=f.read(1);f.seek(-1,2);f.write(bytes([b[0]^1]))
                except PermissionError:
                    # Native exclusive sharing is a valid fail-closed outcome.
                    self.assertEqual(m.sha(p),SHA)
                else:
                    with self.assertRaises(ValueError):d.raw('output_norm.weight',0,1)
            self.assertTrue(d._closed)
    def test_scale_fixture_pressure(self):
        # Original deterministic author-generated fixture, not a trained model.
        sys.path.insert(0,str(ROOT/'research/mb2-neural/c17'))
        try:
            from scale_fixture import build
            # Hosted Windows TEMP can be an alias; use our resolved checkout root
            # and let the original builder reject any remaining linked ancestor.
            with tempfile.TemporaryDirectory(dir=ROOT) as td:
                p,receipt=build(td)
                digest=m.sha(p)
                ref=m.ad.generate(p,digest,'ab',3,cache_bytes=0,trace=True)
                a=m.generate(p,digest,'ab',3,cache_bytes=0,read_ahead_cap=1,trace=True)
                b=m.generate(p,digest,'ab',3,cache_bytes=0,read_ahead_cap=4,trace=True)
                self.assertTrue(m.parity(ref,a['generation']))
                self.assertTrue(m.parity(ref,b['generation']))
                self.assertGreater(a['memory']['read_calls'],b['memory']['read_calls'])
                self.assertEqual(a['memory']['raw_bytes'],b['memory']['raw_bytes'])
                self.assertGreater(b['memory']['raw_bytes'],p.stat().st_size)
                print('G161_SCALE',p.stat().st_size,digest,a['memory']['read_calls'],b['memory']['read_calls'],b['memory']['raw_bytes'],flush=True)
        finally:sys.path.pop(0)
    def test_no_reuse_across_requests(self):
        a=self.generate()['memory'];b=self.generate()['memory']
        self.assertNotEqual(a['session'],b['session'])
        self.assertEqual(a['source_sha256'],b['source_sha256'])
        self.assertEqual(a['raw_bytes'],b['raw_bytes'])

if __name__=='__main__':unittest.main(verbosity=2)
