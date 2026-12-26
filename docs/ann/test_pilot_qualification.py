"""New pilot property tests. No real neural runtime load or redundant synthetic demo."""
from dataclasses import replace
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import struct
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import backend_bridge as b
import hardware_governor as h
import pilot_qualification as p
from test_model_map import fixture
import model_map as mm


def native_fixture(format, arch="x86_64"):
    if format=="PE":
        machine=0xaa64 if arch=="arm64" else 0x8664
        raw=bytearray(512)
        raw[:2]=b"MZ"
        struct.pack_into("<I",raw,60,64)
        raw[64:68]=b"PE\0\0"
        struct.pack_into("<HHIIIHH",raw,68,machine,1,0,0,0,112,2)
        struct.pack_into("<H",raw,88,0x20b)
        return bytes(raw)
    if format=="MACH_O":
        return struct.pack("<IIIIIIIIII",0xfeedfacf,0x100000c if arch=="arm64" else 0x1000007,
                           0,2,1,8,0,0,0,8)
    raise AssertionError(format)


class PilotTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.model_file=self.root/"model.gguf"
        fixture(self.model_file)
        self.model=h.Model.from_map(mm.build_map(self.model_file))
        self.runtime=Path(sys.executable).resolve()
        with self.runtime.open("rb") as f:
            self.digest=hashlib.file_digest(f,"sha256").hexdigest()

    def test_real_native_artifact(self):
        # Actual currently running Python executable; not an AI backend.
        with b.HeldFile(self.runtime,runtime_max_bytes=b.gg.MAX_FILE) as rt:
            r=p.artifact_probe(rt,self.digest)
            if platform.system() in p.HOST_FORMAT:
                self.assertEqual(r["status"],"NATIVE_HEADER_MATCH")
            self.assertEqual(r["abi"],"NOT_VERIFIED")
            self.assertFalse(r["authority"])

    @unittest.skipUnless(platform.system() in ("Linux","Windows"),"process witness host not supported")
    def test_real_process_witness(self):
        with b.HeldFile(self.runtime,runtime_max_bytes=b.gg.MAX_FILE) as rt:
            r=p.process_witness(os.getpid(),rt)
            self.assertEqual(r["status"],"PROCESS_IMAGE_FILE_MATCH")
            self.assertTrue(h.digest(r["process_sha256"]))
            self.assertEqual(r["resident_models"],"UNKNOWN")

    @unittest.skipUnless(platform.system() in ("Linux","Windows"),"process witness host not supported")
    def test_wrong_process_image_rejected(self):
        file=self.root/"unrelated"
        file.write_bytes(b"not actual running image")
        with b.HeldFile(file) as rt:
            with self.assertRaises((ValueError,OSError)):
                p.process_witness(os.getpid(),rt)

    def test_pid_reuse_guard(self):
        with b.HeldFile(self.runtime,runtime_max_bytes=b.gg.MAX_FILE) as rt:
            with patch.object(p,"linux_birth",side_effect=["a"*64,"b"*64]):
                with self.assertRaisesRegex(ValueError,"HOLD_PROCESS_CHANGED"):
                    p.process_witness(1,rt,system="Linux")

    def test_windows_pe_arm_and_x64_headers(self):
        for arch in ("x86_64","arm64"):
            raw=native_fixture("PE",arch)
            result=p.native_header(io.BytesIO(raw),len(raw))
            self.assertEqual(result["architecture"],arch)
            self.assertTrue(p.native_match(result,"Windows",arch))
            self.assertFalse(p.native_match(result,"Linux",arch))
            self.assertFalse(p.native_match(result,"Windows","x86"))

    def test_mac_thin_header_only(self):
        raw=native_fixture("MACH_O","arm64")
        result=p.native_header(io.BytesIO(raw),len(raw))
        self.assertEqual(result["format"],"MACH_O")
        self.assertTrue(p.native_match(result,"Darwin","arm64"))

    def test_malformed_headers_hold(self):
        raw=native_fixture("PE")
        for data in (b"bad!",raw[:60],raw[:120],raw[:89],b"\x7fELF"+b"\0"*60,
                     b"\xca\xfe\xba\xbe"+b"\0"*60):
            with self.subTest(data=data[:4]):
                with self.assertRaises(ValueError):
                    p.native_header(io.BytesIO(data),len(data))

    def test_runtime_digest_required(self):
        with b.HeldFile(self.runtime,runtime_max_bytes=b.gg.MAX_FILE) as rt:
            with self.assertRaisesRegex(ValueError,"HOLD_RUNTIME_IDENTITY"):
                p.artifact_probe(rt,"0"*64)

    def test_large_runtime_envelope_explicit(self):
        path=self.root/"large"
        with path.open("wb") as f:
            f.truncate(b.MAX_RUNTIME+1)
        with self.assertRaisesRegex(ValueError,"HOLD_FILE_SIZE"):
            with b.HeldFile(path):
                pass
        with b.HeldFile(path,runtime_max_bytes=b.gg.MAX_FILE) as rt:
            self.assertEqual(rt.initial[2],b.MAX_RUNTIME+1)

    def test_model_full_identity_and_export_hold(self):
        with patch.object(p.hd,"discover",return_value={"identity_status":"HOLD_PARTIAL_IDENTITY"}):
            result=p.qualify(self.root,provider="LOCAL_GGUF",runtime=self.runtime,runtime_sha256=self.digest,
                             model=self.model_file,full_hash=True,model_sha256=self.model.source_sha256)
            self.assertEqual(result["checks"]["model"]["status"],"FULL_MAP_MATCH")
            self.assertEqual(result["status"],"HOLD_REAL_PROVIDER_NOT_QUALIFIED")
            self.assertEqual(result["reservation"],"NOT_CREATED")
            self.assertEqual(result["real_dispatches"],0)
            r=p.qualify(self.root,model=self.model_file,full_hash=True,model_sha256="0"*64)
            self.assertEqual(r["checks"]["model"]["status"],"HOLD_MODEL_METADATA")

    def test_no_model_or_provider_no_authority(self):
        with patch.object(p.hd,"discover",return_value={}):
            r=p.qualify(self.root)
        self.assertEqual(r["provider_protocol"],"HOLD_NO_LIVE_OBSERVER")
        self.assertEqual(r["lifecycle"],"HOLD_NO_AUTHENTICATED_RESIDENCY_PROOF")
        self.assertEqual(r["checks"]["runtime"]["status"],"NOT_REQUESTED")

    def test_create_only_report(self):
        out=self.root/"pilot.json"
        with patch.object(p.hd,"discover",return_value={}),patch("builtins.print"):
            args=["--folder",str(self.root),"--output",str(out)]
            self.assertEqual(p.main(args),2)
            payload=json.loads(out.read_text())
            self.assertEqual(payload["real_dispatches"],0)
            original=out.read_bytes()
            p.main(args)
            self.assertEqual(out.read_bytes(),original)

    def observation(self):
        # Contract values are intentionally fabricated for validator-only testing.
        # Even a complete shape can never qualify or reserve a real backend.
        digest=lambda label:h.identity(label)
        model=self.model
        workload=h.Workload(digest("W"),32,16)
        route=h.Route(name="candidate",role="Rapid",model=model,runtime_sha256=digest("R"),
                      hardware_sha256=digest("H"),volume_sha256=digest("V"),scope="reviewed-scope",
                      workload=workload,device="CPU",schedule=tuple((x,"CPU") for x in model.operators),
                      need=(h.GIB,h.GIB,0,0),resident=(h.MIB,0,model.file_bytes),
                      io_policy="DIRECT_SLICES",cache_bytes=0,prefetch_bytes=0,compute_ms=None,
                      verify_ms=None,moves=(),admitted=False,sample=lambda:{})
        binding=dict(model_sha256=model.source_sha256,map_sha256=model.map_sha256,
                     runtime_sha256=route.runtime_sha256,hardware_sha256=route.hardware_sha256,
                     volume_sha256=route.volume_sha256,process_sha256=digest("P"),adapter_sha256=digest("A"),
                     workload_id=workload.id,scope=route.scope,role=route.role,prompt_tokens=32,
                     output_tokens=16,device="CPU",architecture="llama",session=digest("session"),
                     strategy_sha256=p.route_strategy_sha256(route))
        at=time.monotonic()
        observed=dict(protocol=p.OBSERVER,binding=dict(binding),origin="LIVE_ENGINE",session=binding["session"],at=at,
                      capabilities=dict(provider="LOCAL_GGUF",adapter_sha256=binding["adapter_sha256"],
                                        input_format="GGUF_V3_LE",architecture="llama",device="CPU",
                                        abi_status="VERIFIED_BY_PROVIDER_OBSERVER"),
                      lifecycle=dict(session=binding["session"],process_sha256=binding["process_sha256"],
                                     state="EMPTY",resident_models=0,pending_operations=0,native_lease=None,at=at),
                      budget=dict(binding,origin="LIVE_ENGINE",budget_origin="LIVE_ENGINE_BUDGET",
                                  engine_session=binding["session"],at=at,ram_total=64*h.GIB,
                                  ram=40*h.GIB,commit=40*h.GIB,storage=40*h.GIB,storage_medium="SSD"))
        return binding,route,observed

    def test_matching_observation_never_grants_admission(self):
        binding,route,obs=self.observation()
        result=p.assess_engine_observation(binding,route,obs)
        self.assertEqual(result["status"],"OBSERVATION_CONTRACT_MATCH_NOT_ADMITTED")
        self.assertFalse(result["authority"])
        self.assertFalse(route.admitted)

    def test_observation_identity_and_abi_rejects_mismatch(self):
        for section,key,value in (("binding","runtime_sha256","0"*64),
                                  ("capabilities","abi_status","UNVERIFIED"),
                                  ("budget","hardware_sha256","0"*64),
                                  ("budget","budget_origin","OS_ONLY"),
                                  ("lifecycle","session","other"),
                                  ("lifecycle","resident_models",1),
                                  ("lifecycle","pending_operations",1),
                                  ("lifecycle","at",0)):
            binding,route,obs=self.observation()
            obs[section][key]=value
            with self.subTest(section=section,key=key):
                self.assertEqual(p.assess_engine_observation(binding,route,obs)["status"],
                                 "HOLD_ENGINE_OBSERVATION")

    def test_route_strategy_changes_hold(self):
        binding,route,obs=self.observation()
        new=replace(route,need=(2*h.GIB,2*h.GIB,0,0))
        self.assertEqual(p.assess_engine_observation(binding,new,obs)["reason"],"HOLD_ROUTE_BINDING")

    def test_engine_fit_actual_budget_required(self):
        for value in (None,0):
            binding,route,obs=self.observation()
            obs["budget"]["commit"]=value
            self.assertEqual(p.assess_engine_observation(binding,route,obs)["status"],"HOLD_ENGINE_FIT")

    def test_stale_observation_rejects(self):
        binding,route,obs=self.observation()
        obs["at"]=obs["budget"]["at"]=obs["lifecycle"]["at"]=time.monotonic()-3
        self.assertEqual(p.assess_engine_observation(binding,route,obs)["reason"],"HOLD_OBSERVATION_STALE")


if __name__=="__main__":
    unittest.main()
