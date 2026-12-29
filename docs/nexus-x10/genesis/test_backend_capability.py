"""Contract fixtures only; hosted native model-free witness is a separate CLI run."""
import hashlib
import os
import tempfile
import time
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
import backend_capability as b
from universal_placement import Host, GIB, MIB

D='d'*64
E='e'*64
F='f'*64

def host(cores=2):
    return Host(D,None,E,8*GIB,7*GIB,8*GIB,20*GIB,cores,time.monotonic_ns(),'OS_OBSERVED',F)

def receipt(threads=2):
    return dict(schema=b.SCHEMA, status='CPU_NATIVE_MODEL_FREE_PASS', archive_sha256=b.ARCHIVE,
                runtime_sha256=b.SERVER, release='b13667',
                options=dict(status='PINNED_RUNTIME_OPTIONS_PASS',version_exit=True),
                guard=dict(status='HOST_JOB_GUARD_PASS',active_processes_after=0,job_limit_bytes=2*GIB,model_loads=0),
                native=dict(status='NATIVE_CPU_ABI_ALLOCATOR_PASS',archive_sha256=b.ARCHIVE,release='b13667',
                            dll_sha256={k:D for k in ('ggml-base.dll','ggml.dll','llama.dll')},
                            devices=[dict(index=0,kind='CPU',memory=dict(status='UNKNOWN'))],
                            requested_bytes=MIB,allocated_bytes=MIB,buffer_clear='RETURNED',buffer_free='RETURNED',
                            backend_free='RETURNED',llama_backend_free='RETURNED',model_loads=0,real_dispatches=0,
                            engine_model_budget='HOLD_MODEL_WORKLOAD_UNQUALIFIED',authority=False),
                profiles=[[c,t] for c in b.CONTEXTS for t in range(1,threads+1)],
                model_downloads=0,model_loads=0,real_dispatches=0,authority=False)

class BridgeTests(unittest.TestCase):
    def assert_hold(self,r,h=None):
        with self.assertRaises(ValueError):b._check_witness(r,h or host())

    def test_exact_native_receipt(self):
        r=receipt();self.assertEqual(b._check_witness(r,host()),(2,0))

    def test_cpu_single_core(self):
        self.assertEqual(b._check_witness(receipt(1),host(1)),(1,0))

    def test_missing_native_cpu(self):
        r=receipt();r['native']['devices'][0]['kind']='GPU_DEDICATED';self.assert_hold(r)

    def test_ambiguous_cpu_device(self):
        r=receipt();r['native']['devices'].append(dict(index=1,kind='CPU'));self.assert_hold(r)

    def test_extra_device_not_registered(self):
        r=receipt();r['native']['devices'].append(dict(index=1,kind='GPU_DEDICATED'))
        self.assertEqual(b._check_witness(r,host()),(2,0))

    def test_duplicate_registry_index(self):
        r=receipt();r['native']['devices'].append(dict(index=0,kind='GPU_SHARED'));self.assert_hold(r)

    def test_runtime_and_archive_identity(self):
        for k in ('runtime_sha256','archive_sha256'):
            r=receipt();r[k]=D;self.assert_hold(r)

    def test_native_archive_identity(self):
        r=receipt();r['native']['archive_sha256']=D;self.assert_hold(r)

    def test_missing_dll_digest(self):
        r=receipt();r['native']['dll_sha256'].pop('ggml.dll');self.assert_hold(r)

    def test_guard_not_released(self):
        r=receipt();r['guard']['active_processes_after']=1;self.assert_hold(r)

    def test_guard_not_relaxed(self):
        r=receipt();r['guard']['job_limit_bytes']=128*MIB;self.assert_hold(r)

    def test_native_allocator_not_released(self):
        r=receipt();r['native']['buffer_free']='UNKNOWN';self.assert_hold(r)

    def test_nonexact_profiles(self):
        for method in ('missing','duplicate','extra','bool'):
            r=receipt()
            if method=='missing':r['profiles'].pop()
            elif method=='duplicate':r['profiles'].append(r['profiles'][0])
            elif method=='extra':r['profiles'].append([8192,2])
            else:r['profiles'][0]=[256,True]
            self.assert_hold(r)

    def test_no_inference_authority_or_models(self):
        for k,v in (('authority',True),('model_loads',1),('model_downloads',1),('real_dispatches',1)):
            r=receipt();r[k]=v;self.assert_hold(r)

    def test_bool_is_not_observation(self):
        r=receipt();r['real_dispatches']=False;self.assert_hold(r)

    def test_changed_host_cpu_volume_threads(self):
        h=host()
        for candidate in (replace(h,cpu_sha256=E),replace(h,volume_sha256=D),
                          replace(h,work_volume_sha256=D),replace(h,cores=1)):
            self.assertFalse(b._same_host(h,candidate))

    def test_freshness_and_resource_sample(self):
        h=host();r=receipt();c=b._make_cpu(r,h)
        self.assertIsNone(c.reason(h,time.monotonic_ns(),False))
        self.assertIsNotNone(c.reason(replace(h,sample_ns=h.sample_ns+1),time.monotonic_ns(),False))
        self.assertEqual(c.evidence,'BACKEND_WITNESSED');self.assertIsNone(c.device_sha256)
        self.assertIsNone(c.vram_total)

    def test_guard_host_resource_floors(self):
        h=host()
        for candidate in (replace(h,ram=4*GIB),replace(h,commit=3*GIB),replace(h,storage=512*MIB)):
            with self.assertRaises(ValueError):b._guard_budget(candidate)

    def test_missing_runtime_no_worker(self):
        with tempfile.TemporaryDirectory() as td, patch.object(b,'_probe_cpu') as worker:
            p=Path(td);result=b.bridge(p,p,p)
            self.assertEqual(result['status'],'HOLD_RUNTIME_MISSING');worker.assert_not_called()
            self.assertEqual(result['registered_capabilities'],0)

    def test_unqualified_gpu_not_cpu_fallback(self):
        with tempfile.TemporaryDirectory() as td, patch.object(b,'_probe_cpu') as worker:
            p=Path(td);(p/b.CPU_ASSET).touch()
            result=b.bridge(p,p,p,device='GPU')
            self.assertEqual(result['status'],'HOLD_GPU_BACKEND_UNBOUND');worker.assert_not_called()

    def test_unknown_platform_no_execution(self):
        with tempfile.TemporaryDirectory() as td, patch.object(b,'_probe_cpu') as worker, patch.object(b.platform,'system',return_value='Linux'):
            p=Path(td);(p/b.CPU_ASSET).touch()
            result=b.bridge(p,p,p)
            self.assertEqual(result['status'],'HOLD_PINNED_BUILD_HOST');worker.assert_not_called()

    def test_unknown_or_corrupt_archive_never_executes(self):
        with tempfile.TemporaryDirectory() as td, patch.object(b,'_probe_cpu') as worker, patch.object(b.platform,'system',return_value='Windows'), patch.object(b.platform,'machine',return_value='AMD64'):
            p=Path(td);(p/b.CPU_ASSET).write_bytes(b'wrong')
            result=b.bridge(p,p,p)
            self.assertEqual(result['status'],'HOLD_ARCHIVE_DIGEST');worker.assert_not_called()

    def test_gpu_budget_never_fabricated(self):
        r=receipt();r['native']['devices'].append(dict(index=1,kind='GPU_DEDICATED',memory=dict(status='OBSERVED',free_bytes=4*GIB,total_bytes=8*GIB)))
        c=b._make_cpu(r,host());self.assertEqual(c.api,'CPU');self.assertIsNone(c.engine_free)

    def test_exact_held_model_to_planner_mock_worker(self):
        # Structural GGUF fixture, mocked process only. No native evidence claim.
        b._imports()
        from test_model_map import fixture
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);archive=p/b.CPU_ASSET;archive.write_bytes(b'unit-only')
            model=p/'structural.gguf';fixture(model,fields={'llama.context_length':(4,512)})
            sha=hashlib.sha256(archive.read_bytes()).hexdigest()
            with patch.object(b,'ARCHIVE',sha), patch.object(b,'_windows_x64',return_value=True), patch.object(b.u,'capture_host',side_effect=lambda *_:host(1)), patch.object(b,'_probe_cpu',side_effect=lambda *_:receipt(1)):
                r=b.bridge(p,p,p,model_paths=(model,),prompt_tokens=100,output_tokens=16)
            self.assertEqual(r['registered_capabilities'],1)
            self.assertEqual(r['plan']['selected']['kind'],'CPU')
            self.assertEqual(r['plan']['selected']['threads'],1)
            self.assertEqual(r['plan']['selected']['context'],256)
            self.assertEqual(r['plan']['selected']['model_sha256'],hashlib.sha256(model.read_bytes()).hexdigest())
            self.assertFalse(r['authority']);self.assertEqual(r['real_dispatches'],0)

    def test_identity_change_after_native_worker(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);archive=p/b.CPU_ASSET;archive.write_bytes(b'unit-only')
            sha=hashlib.sha256(archive.read_bytes()).hexdigest()
            with patch.object(b,'ARCHIVE',sha), patch.object(b,'_windows_x64',return_value=True), patch.object(b.u,'capture_host',side_effect=[host(),replace(host(),work_volume_sha256=D)]), patch.object(b,'_probe_cpu',side_effect=lambda *_:receipt()):
                r=b.bridge(p,p,p)
            self.assertEqual(r['status'],'HOLD_HOST_IDENTITY_CHANGED');self.assertEqual(r['registered_capabilities'],0)

    def test_archive_revision_after_worker(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);archive=p/b.CPU_ASSET;archive.write_bytes(b'unit-only')
            sha=hashlib.sha256(archive.read_bytes()).hexdigest()
            def mutate(*_):
                archive.write_bytes(b'unit-else')
                return receipt()
            with patch.object(b,'ARCHIVE',sha), patch.object(b,'_windows_x64',return_value=True), patch.object(b.u,'capture_host',side_effect=lambda *_:host()), patch.object(b,'_probe_cpu',side_effect=mutate):
                r=b.bridge(p,p,p)
            # Windows C13 native descriptor denies competing writes up front.
            # POSIX allows the write; full digest/path recheck must reject it.
            if os.name=='nt':
                self.assertEqual(r['status'],'HOLD_PERMISSIONERROR')
                self.assertEqual(archive.read_bytes(),b'unit-only')
            else:
                self.assertEqual(r['status'],'HOLD_SOURCE_CHANGED')
                self.assertEqual(archive.read_bytes(),b'unit-else')
            self.assertEqual(r['registered_capabilities'],0)

if __name__=='__main__':unittest.main()
