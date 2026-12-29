"""G16.2 actual authored fixture computation; policy fixtures never live admission."""
from dataclasses import replace
from pathlib import Path
import hashlib
import json
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import atlas_c17 as a

u=a.placement
m=a.memory
TINY=m.ROOT/'research/mb2-neural/c15/tiny-mixed.bcebrain'
SHA='233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911'
SCALE='ae4de335038fa5174785d13c543ade705c7aa72f4ba9adca3859a0f77ce9d099'
B=a.Binding(SHA,*a.FIXTURES[SHA],a.RUNTIME)
GIB=u.GIB
MIB=u.MIB


def snapshot(**kw):
    d=dict(cpu_sha256='a'*64,hardware_sha256=None,volume_sha256='b'*64,
           ram_total=8*GIB,ram=6*GIB,commit=6*GIB,storage=10*GIB,cores=2,
           sample_ns=time.monotonic_ns(),origin='FIXTURE_ONLY',work_volume_sha256='c'*64)
    return u.Host(**dict(d,**kw))


def contract(binding=B,path=TINY,host=snapshot,**kw):
    args=dict(requested_array_bytes=4*MIB,cache_bytes=0,read_ahead_cap=4,
              project_declared_model=False,prompt='ab',limit=3,cancel=None)
    return a._execute(binding,path,path.parent,get_host=host,fixture=True,**dict(args,**kw))


def output_sha(g):
    return hashlib.sha256(m.canonical({k:g[k] for k in ('prompt_ids','selected_ids','generated_ids','text','stop_reason')})).hexdigest()


class C17Tests(unittest.TestCase):
    def test_profile_separate_fp32(self):
        r=u.propose_c17(snapshot(),requested_array_bytes=4*MIB,fixture=True)
        self.assertEqual(r['status'],'PLAN_ONLY');p=r['selected']
        self.assertEqual(p['kv_dtype'],'FP32');self.assertEqual(p['model_resident_bytes'],'OPAQUE')
        self.assertEqual(p['process_cap'],'NOT_ENFORCED');self.assertFalse(r['authority'])
        self.assertEqual(r['real_dispatches'],0)

    def test_low_resource_cap_adaptation(self):
        room=2*MIB
        h=snapshot(ram=3*GIB+u.CPU_WORKSPACE+u.STARTUP_CUSHION+room,commit=6*GIB)
        p=u.propose_c17(h,requested_array_bytes=4*MIB,fixture=True)['selected']
        self.assertEqual(p['array_budget_bytes'],room)
        self.assertEqual(p['requested_array_bytes'],4*MIB)
        self.assertEqual(contract(host=lambda:h)['status'],'PASS_C17_FIXTURE_CONTRACT')

    def test_floor_holds(self):
        for h in (snapshot(ram=3*GIB),snapshot(commit=2*GIB),snapshot(storage=128*MIB),snapshot(ram_total=2*GIB,ram=2*GIB)):
            r=u.propose_c17(h,requested_array_bytes=4*MIB,fixture=True)
            self.assertIsNone(r['selected']);self.assertEqual(r['status'],'HOLD_C17_HOST_RESERVE')

    def test_stale_unknown_or_fixture_as_live_hold(self):
        for h in (snapshot(commit=None),snapshot(volume_sha256=None),snapshot(sample_ns=time.monotonic_ns()-3_000_000_000)):
            with self.assertRaises(ValueError):u.propose_c17(h,requested_array_bytes=4*MIB,fixture=True)
        with self.assertRaises(ValueError):u.propose_c17(snapshot(),requested_array_bytes=4*MIB)

    def test_invalid_budget_values(self):
        for cap in (True,0,m.ad.MIN_BUDGET-1,m.ad.MAX_BUDGET+1):
            with self.assertRaises(ValueError):u.propose_c17(snapshot(),requested_array_bytes=cap,fixture=True)

    def test_public_no_authorization_or_unknown_model(self):
        self.assertEqual(a.dynamic.run_c17_cpu(B,TINY,TINY.parent)['status'],'NOT_RUN_NOT_AUTHORIZED')
        foreign=replace(B,artifact_sha256='f'*64)
        r=a.dynamic.run_c17_cpu(foreign,TINY,TINY.parent,authorize=True)
        self.assertEqual(r['status'],'HOLD_C17_TRAINED_MODEL_UNQUALIFIED');self.assertEqual(r['real_dispatches'],0)

    def test_public_binding_mismatch(self):
        for b in (replace(B,runtime_sha256='f'*64),replace(B,role='Complex'),replace(B,map_sha256='f'*64),replace(B,model_sha256='f'*64),dict(vars(B))):
            r=a.dynamic.run_c17_cpu(b,TINY,TINY.parent,authorize=True)
            self.assertTrue(r['status'].startswith('HOLD_'));self.assertFalse(r['backend_invoked'])

    def test_public_options_and_missing_no_dispatch(self):
        r=a.dynamic.run_c17_cpu(B,TINY.with_name('absent.bcebrain'),TINY.parent,authorize=True)
        self.assertEqual(r['status'],'NOT_RUN_EXISTING_C17_INPUT_REQUIRED')
        for kw in (dict(limit=5),dict(read_ahead_cap=5),dict(cache_bytes=True),dict(prompt='x'*257),dict(project_declared_model=1)):
            self.assertEqual(a.dynamic.run_c17_cpu(B,TINY,TINY.parent,authorize=True,**kw)['status'],'HOLD_C17_OPTIONS')

    def test_exact_held_map(self):
        with m.bc.BrainReader(TINY,SHA) as reader:
            before=reader.stats()['tensor_read_bytes']
            mapping,nodes=a._held_map(reader,B,False)
            self.assertEqual(mapping['map_sha256'],B.map_sha256)
            self.assertEqual(len(nodes),7);self.assertEqual(len(mapping['tensors']),21)
            self.assertEqual(reader.stats()['tensor_read_bytes'],before)
            self.assertEqual(a._span(mapping,'output_norm.weight',0,1)['offset'],reader.index['output_norm.weight']['file_offset'])

    def test_wrong_map_source_and_rows_hold(self):
        with m.bc.BrainReader(TINY,SHA) as reader:
            for b in (replace(B,map_sha256='f'*64),replace(B,model_sha256='f'*64),replace(B,artifact_sha256='f'*64)):
                with self.assertRaises(ValueError):a._held_map(reader,b,False)
            mapping,_=a._held_map(reader,B,False)
            for start,n in ((-1,1),(0,0),(0,2),(True,1)):
                with self.assertRaises(ValueError):a._span(mapping,'output_norm.weight',start,n)

    def test_unprojected_general_type_contract_hold(self):
        # Adversarial report variant, not an actual new GGUF model.
        original=a.atlas.mm._parse_ann_header
        def declared(stream,size):
            r=original(stream,size)
            r['metadata_fields']['general.type']={'type':'STRING'}
            return r
        with m.bc.BrainReader(TINY,SHA) as reader:
            with patch.object(a.atlas.mm,'_parse_ann_header',side_effect=declared):
                with self.assertRaisesRegex(ValueError,'HOLD_GENERAL_TYPE_UNPROJECTED'):
                    a._held_map(reader,B,False)

    def test_actual_original_parity_and_release(self):
        r=contract()
        self.assertEqual(r['status'],'PASS_C17_FIXTURE_CONTRACT');self.assertFalse(r['authority'])
        self.assertEqual(r['real_dispatches'],0);self.assertEqual(r['real_trace'],'NOT_RUN')
        o=r['observations'];mem=o['logical_memory']
        ref=m.ad.generate(TINY,SHA,'ab',3,cache_bytes=0)
        self.assertEqual(o['output_sha256'],output_sha(ref));self.assertEqual(o['mapped_event_count'],mem['event_count'])
        self.assertEqual(mem['read_calls'],ref['resources']['tensor_reads']);self.assertEqual(mem['raw_bytes'],ref['resources']['tensor_bytes_read'])
        self.assertEqual(r['release'],'READER_KV_CACHE_RELEASED')
        self.assertEqual(r['binding']['model_sha256'],B.model_sha256)
        self.assertEqual(r['binding']['map_sha256'],B.map_sha256)
        self.assertEqual(r['binding']['session'],r['session'])
        self.assertEqual(o['allocated_kv_array_bytes'],r['estimates']['placement']['estimated_kv_bytes'])
        self.assertNotIn('text',o);self.assertNotIn('samples',mem);self.assertIsNone(o['os_host_budget_at_admission'])

    def test_cap_1_vs_4_and_cache(self):
        x=contract(read_ahead_cap=1);y=contract();z=contract(cache_bytes=65536)
        for r in (x,y,z):self.assertEqual(r['status'],'PASS_C17_FIXTURE_CONTRACT')
        xo,yo,zo=(r['observations'] for r in (x,y,z))
        self.assertEqual(xo['output_sha256'],yo['output_sha256']);self.assertEqual(zo['output_sha256'],yo['output_sha256'])
        xm,ym,zm=(o['logical_memory'] for o in (xo,yo,zo))
        self.assertGreater(xm['read_calls'],ym['read_calls']);self.assertEqual(xm['raw_bytes'],ym['raw_bytes'])
        self.assertGreater(zm['cache_hits'],0)

    def test_host_revision_and_pressure_before_kv(self):
        for second in (snapshot(cpu_sha256='f'*64),snapshot(work_volume_sha256='f'*64),snapshot(commit=2*GIB)):
            vals=iter((snapshot(),second));r=contract(host=lambda:next(vals))
            self.assertEqual(r['status'],'HOLD_C17_EXECUTION_OR_IDENTITY')
            self.assertEqual(r['real_dispatches'],0);self.assertEqual(r['release'],'READER_KV_CACHE_RELEASED')

    def test_no_midturn_budget_shrink(self):
        vals=iter((snapshot(),snapshot(ram=3*GIB+u.CPU_WORKSPACE+u.STARTUP_CUSHION+2*MIB)))
        r=contract(host=lambda:next(vals))
        self.assertEqual(r.get('failure_code'),'HOLD_C17_BUDGET_CHANGED');self.assertEqual(r['real_dispatches'],0)

    def test_cancellation_and_context(self):
        r=contract(cancel=lambda:True)
        self.assertEqual(r['status'],'HOLD_C17_NO_CONSUMER');self.assertEqual(r['release'],'READER_KV_CACHE_RELEASED')
        r=contract(limit=512)
        self.assertEqual(r['status'],'HOLD_C17_EXECUTION_OR_IDENTITY');self.assertEqual(r['real_dispatches'],0)

    def test_file_tampering_and_held_size(self):
        with tempfile.TemporaryDirectory(dir=m.ROOT) as td:
            p=Path(td)/'bad.bcebrain';raw=TINY.read_bytes()
            p.write_bytes(raw[:-1]+bytes([raw[-1]^1]));r=contract(path=p)
            self.assertTrue(r['status'].startswith('HOLD_'));self.assertEqual(r['release'],'READER_KV_CACHE_RELEASED')
            p.write_bytes(raw+b'!')
            r=contract(path=p);self.assertEqual(r.get('failure_code'),'HOLD_C17_FIXTURE_SIZE')
            self.assertEqual(r['real_dispatches'],0)

    def test_corrupted_event_fails_closed(self):
        original=a._span
        def wrong(*args):
            r=original(*args);return dict(r,offset=r['offset']+1)
        with patch.object(a,'_span',side_effect=wrong):
            r=contract()
        self.assertEqual(r.get('failure_code'),'HOLD_C17_READ_MAP')
        self.assertEqual(r['release'],'READER_KV_CACHE_RELEASED');self.assertEqual(r['observations'],{})

    def test_unknown_event_fails_closed(self):
        original=a._Decoder.event
        def wrong(self,kind,**fields):
            return original(self,'UNKNOWN',**fields)
        with patch.object(a._Decoder,'event',wrong):
            r=contract()
        self.assertEqual(r.get('failure_code'),'HOLD_C17_EVENT_KIND');self.assertEqual(r['release'],'READER_KV_CACHE_RELEASED')

    def test_provider_revision_fails_closed(self):
        original=a._provider_id()
        with patch.object(a,'_provider_id',side_effect=[original,'f'*64]):
            r=contract()
        self.assertEqual(r.get('failure_code'),'HOLD_C17_RELEASE_OR_PROVIDER_REVISION')
        self.assertEqual(r['observations'],{})

    def test_sessions_distinct_and_opaque(self):
        r=contract();s=contract()
        self.assertNotEqual(r['session'],s['session'])
        self.assertEqual(r['capabilities']['physical_ssd_io'],'UNOBSERVED')
        self.assertEqual(r['capabilities']['gpu_transfer'],'UNSUPPORTED')
        self.assertEqual(r['capabilities']['model_ram_actual'],'OPAQUE')
        self.assertEqual(r['trained_model_qualification'],'NOT_RUN')

    def test_original_scale_fixture_exact(self):
        sys.path.insert(0,str(m.ROOT/'research/mb2-neural/c17'))
        try:
            from scale_fixture import build
            with tempfile.TemporaryDirectory(dir=m.ROOT) as td:
                p,_=build(td)
                self.assertEqual(m.sha(p),SCALE)
                b=a.Binding(SCALE,*a.FIXTURES[SCALE],a.RUNTIME)
                r=contract(binding=b,path=p)
                self.assertEqual(r['status'],'PASS_C17_FIXTURE_CONTRACT')
                ref=m.ad.generate(p,SCALE,'ab',3,cache_bytes=0)
                o=r['observations'];self.assertEqual(o['output_sha256'],output_sha(ref))
                self.assertEqual(o['map']['tensor_count'],39);self.assertEqual(o['map']['macro_count'],11)
                self.assertEqual(o['logical_memory']['raw_bytes'],11233280)
                print('G162_SCALE',o['logical_memory']['read_calls'],o['logical_memory']['raw_bytes'],o['mapped_event_count'],flush=True)
        finally:sys.path.pop(0)


if __name__=='__main__':unittest.main(verbosity=2)
