import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import time
from universal_placement import Host, Model, Capability, propose, envelope, GIB, MIB, MAX_AGE_NS, model_from_held, ANN, RACA, RUNTIME_EXPANSION

NOW=10_000_000_000
A='a'*64;B='b'*64;C='c'*64;D='d'*64;E='e'*64;F='f'*64


def host(ram=5*GIB,total=8*GIB,commit=8*GIB,cores=4):
    return Host(A,B,C,total,ram,commit,20*GIB,cores,NOW,'FIXTURE_ONLY',C)


def model(size=256*MIB,sha=D,blocks=()):
    return Model(sha,E,size,blocks,((256,16*MIB),(512,32*MIB),(1024,64*MIB),(2048,128*MIB),(4096,256*MIB)))


def cpu(h):
    return Capability('CPU','CPU',D,h.cpu_sha256,h.volume_sha256,F,NOW,8,(256,512,1024,2048,4096),'FIXTURE_ONLY',h.work_volume_sha256)


def gpu(h,api='Vulkan',free=4*GIB,dev=E):
    return Capability(api,'DEDICATED_SUFFIX',D,h.hardware_sha256,h.volume_sha256,F,NOW,4,(256,512,1024,2048,4096),'FIXTURE_ONLY',h.work_volume_sha256,dev,6*GIB,free,free,True)


def run(h,m,caps,**kw):
    return propose(h,m,caps,prompt_tokens=100,output_tokens=32,fixture=True,now_ns=NOW,**kw)


class UniversalTests(unittest.TestCase):
    def test_cpu_only_low_resources_context(self):
        h=host();r=run(h,(model(),),(cpu(h),))
        self.assertEqual(r['selected']['kind'],'CPU');self.assertEqual(r['selected']['context'],256)
        self.assertEqual(r['selected']['threads'],4);self.assertFalse(r['authority'])
    def test_very_low_resource_holds_floors(self):
        h=host(1536*MIB,2*GIB,3*GIB,2);r=run(h,(model(32*MIB),),(cpu(h),))
        self.assertIsNone(r['selected'])
        self.assertEqual(r['status'],'HOLD_NO_FEASIBLE_VERIFIED_CAPABILITY')
    def test_model_alternative_explicit_only(self):
        h=host();m=(model(6*GIB),model(128*MIB,sha=F));c=(cpu(h),)
        self.assertIsNone(run(h,m,c)['selected'])
        r=run(h,m,c,allow_model_alternatives=True);self.assertTrue(r['model_alternative_selected'])
        self.assertEqual(r['selected']['model_sha256'],F)
    def test_device_policy_no_silent_fallback(self):
        h=host();self.assertIsNone(run(h,(model(),),(cpu(h),),device='GPU')['selected'])
    def test_vendor_neutral_dedicated_suffix(self):
        h=host(7*GIB,8*GIB);m=model(4*GIB,blocks=(768*MIB,)*4)
        for api in ('Vulkan','CUDA','ROCm','Metal','DirectML'):
            r=run(h,(m,),(gpu(h,api),),device='GPU')
            self.assertEqual(r['selected']['api'],api);self.assertGreater(r['selected']['layers'],0)
            self.assertLessEqual(r['selected']['vr_need'],3*GIB)
    def test_lower_vram_chooses_fewer_layers(self):
        h=host(7*GIB,8*GIB);m=model(3*GIB,blocks=(512*MIB,)*5)
        a=run(h,(m,),(gpu(h,free=4*GIB),),device='GPU')['selected'];b=run(h,(m,),(gpu(h,free=2500*MIB),),device='GPU')['selected']
        self.assertLess(b['max_layers'],a['max_layers']);self.assertLessEqual(b['layers'],b['max_layers'])
    def test_gpu_unknown_or_shared_not_double_counted(self):
        h=host();m=model(512*MIB,blocks=(128*MIB,)*3)
        for cap in (replace(gpu(h),kind='SHARED'),replace(gpu(h),engine_free=None),replace(gpu(h),evidence='OS_ONLY')):
            r=run(h,(m,),(cap,cpu(h)));self.assertEqual(r['selected']['kind'],'CPU');self.assertEqual(len(r['rejected']),1)
    def test_wrong_device_or_runtime_binding(self):
        h=host();m=model(512*MIB,blocks=(128*MIB,)*3)
        for cap in (replace(gpu(h),host_sha256=A),replace(gpu(h),runtime_sha256='bad'),replace(gpu(h),volume_sha256=D),replace(gpu(h),work_volume_sha256=D),replace(gpu(h),static_suffix=False)):
            self.assertIsNone(run(h,(m,),(cap,))['selected'])
    def test_stale_host_and_capability(self):
        h=host();m=model();c=cpu(h)
        with self.assertRaises(ValueError):propose(h,(m,),(c,),prompt_tokens=100,output_tokens=32,fixture=True,now_ns=NOW+MAX_AGE_NS+1)
        self.assertIsNone(run(h,(m,),(replace(c,sample_ns=NOW-1),))['selected'])
    def test_context_no_truncation_or_thread_overcommit(self):
        h=host(6*GIB,8*GIB,8*GIB,2);c=cpu(h)
        self.assertIsNone(run(h,(model(),),(c,),threads=3)['selected'])
        self.assertIsNone(propose(h,(model(),),(c,),prompt_tokens=250,output_tokens=32,context=256,fixture=True,now_ns=NOW)['selected'])
        r=propose(h,(model(),),(c,),prompt_tokens=250,output_tokens=32,fixture=True,now_ns=NOW);self.assertEqual(r['selected']['context'],512)
    def test_deterministic_multi_device_and_neutral_ranking(self):
        h=host(7*GIB,8*GIB);m=model(2*GIB,blocks=(256*MIB,)*6);x=gpu(h,dev=E);y=gpu(h,dev=F)
        a=run(h,(m,),(x,y,cpu(h)));b=run(h,(m,),(y,cpu(h),x))
        self.assertEqual(a['selected'],b['selected']);self.assertEqual(a['performance'],'NOT_MEASURED')
    def test_model_map_invalid_and_roster_limits(self):
        h=host();m=model(128*MIB,blocks=(256*MIB,))
        with self.assertRaises(ValueError):run(h,(m,),(cpu(h),))
        with self.assertRaises(ValueError):run(h,(model(),),(cpu(h),cpu(h)))
    def test_a24_exact_known_kv_budget(self):
        h=host();m=model();p=envelope(m,16*MIB,h)
        self.assertEqual(p['minimum_bytes'],784*MIB);self.assertEqual(p['preferred_bytes'],1040*MIB)
        self.assertEqual(p['floors']['ram'],3*GIB);self.assertEqual(p['startup_cushion_bytes'],256*MIB)
    def test_fixtures_never_live_authority(self):
        h=replace(host(),origin='OS_OBSERVED',sample_ns=time.monotonic_ns());r=propose(h,(model(),),(cpu(h),),prompt_tokens=100,output_tokens=32)
        self.assertIsNone(r['selected']);self.assertFalse(r['authority'])
        with self.assertRaises(ValueError):propose(h,(model(),),(cpu(h),),prompt_tokens=100,output_tokens=32,now_ns=NOW)
    def test_multiple_resources_pressure_hold(self):
        for h in (host(commit=2*GIB),replace(host(),storage=128*MIB),replace(host(),storage=RUNTIME_EXPANSION)):
            self.assertIsNone(run(h,(model(),),(cpu(h),))['selected'])

    def test_exact_original_held_map_and_budget_parity(self):
        sys.path.insert(0,str(ANN));sys.path.insert(0,str(RACA))
        try:
            import alpha_pilot as pilot
            import gpu_offload as vk
            from backend_bridge import HeldFile
            from test_model_map import fixture
            with tempfile.TemporaryDirectory() as td:
                path=Path(td)/'structural-fixture.gguf';fixture(path,fields={'llama.context_length':(4,512)})
                with HeldFile(path,model=True) as held:
                    m=model_from_held(held);h=host(7*GIB,8*GIB)
                    self.assertEqual(m.source_sha256,held.sha256);self.assertEqual(len(m.blocks),2)
                    self.assertEqual(tuple(c for c,_ in m.kv),(256,512))
                    for c,kv in m.kv:
                        original=pilot.product_budget(SimpleNamespace(file_bytes=m.file_bytes),h.budget(),c,geometry=held.kv_geometry)
                        ours=envelope(m,kv,h)
                        self.assertEqual((ours['minimum_bytes'],ours['preferred_bytes'],ours['cap_bytes'],ours['fit']),tuple(original[k] for k in ('minimum_bytes','preferred_bytes','cap_bytes','fit')))
                        layout=vk.placement(held.model_map,held.kv_geometry,kv,4*GIB)
                        original=pilot.product_budget(SimpleNamespace(file_bytes=m.file_bytes),h.budget(4*GIB),c,geometry=held.kv_geometry,layout=layout)
                        ours=envelope(m,kv,h,layout['weight_bytes'],layout['kv_gpu_bytes'],layout['kv_cpu_bytes'],4*GIB)
                        self.assertEqual((ours['minimum_bytes'],ours['preferred_bytes'],ours['cap_bytes'],ours['fit'],ours['vr_need']),tuple(original[k] for k in ('minimum_bytes','preferred_bytes','cap_bytes','fit'))+(layout['vram_need'],))
        finally:sys.path.pop(0);sys.path.pop(0)

if __name__=='__main__':unittest.main()
