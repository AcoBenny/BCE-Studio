"""New focused report and observer-boundary tests; no backend loading or inference."""
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import hardware_governor as h
import local_preflight as p
import local_registration as reg
import provider_observer as obs
import pilot_qualification as pilot
from test_model_map import fixture


class PreflightTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.model = self.root / "fixture.gguf"
        fixture(self.model)
        self.runtime = Path(sys.executable).resolve()
        with self.runtime.open("rb") as f:
            self.digest = hashlib.file_digest(f, "sha256").hexdigest()
        self.config = dict(schema=p.CONFIG_SCHEMA,
            models={r:dict(path=str(self.model)) for r in h.ROLES},
            runtime=dict(path=str(self.runtime),sha256=self.digest),
            workload=dict(id="a"*64,prompt_tokens=32,output_tokens=16),
            selection=dict(mode="auto",complexity="simple"))
        self.path = self.root/"preflight.json"
        self.host = dict(hardware_sha256="b"*64,volume_sha256="c"*64,
                         storage={"medium":"SSD"},ram={"total_bytes":64*h.GIB},
                         cpu={"model":["fixture"]},accelerators={"api_capabilities":{"CPU":"NOT_QUALIFIED"}})
        patcher = patch.object(reg.hd,"discover",return_value=self.host)
        patcher.start()
        self.addCleanup(patcher.stop)

    def report(self):
        self.path.write_text(json.dumps(self.config))
        return p.preflight(self.path)

    def test_export_and_no_overwrite_no_paths(self):
        envelope = self.report()
        body = envelope["report"]
        self.assertEqual(body["status"],"HOLD_REAL_PROVIDER_NOT_QUALIFIED")
        self.assertEqual(body["observer"]["engine_budget"],"HOLD_NO_AUTHENTICATED_ENGINE_BUDGET")
        self.assertEqual(body["registration"]["selected_host"]["cpu"]["model"],["fixture"])
        self.assertEqual(body["registration"]["policy_reads"],0)
        self.assertEqual(body["registration"]["registry_writes"],0)
        self.assertFalse(body["authority"])
        first = p.export_report(envelope,self.root)
        second = p.export_report(envelope,self.root)
        self.assertNotEqual(first,second)
        self.assertEqual(json.loads(first.read_bytes()),envelope)
        self.assertEqual(envelope["sha256"],h.identity(body))
        self.assertNotIn(str(self.root),first.read_text())
        self.assertNotIn(str(self.runtime),first.read_text())
        with patch.object(p.uuid,"uuid4",return_value=type("Fixed",(),{"hex":first.stem.rsplit("-",1)[1]})()):
            with self.assertRaises(FileExistsError):
                p.export_report(envelope,self.root)
        self.assertEqual(json.loads(first.read_bytes()),envelope)

    def test_manual_hybrid_mode_and_no_fallback(self):
        for selection in (dict(mode="manual",role="Mediu",route="cpu"),
                          dict(mode="hybrid",complexity="complex",allowed_routes=["gpu"])):
            self.config["selection"]=selection
            body=self.report()["report"]
            self.assertEqual(body["registration"]["selected_role"],"Mediu" if selection["mode"]=="manual" else "Complex")
            self.assertEqual(body["registration"]["governor"],"HOLD_NO_ROUTE")

    def test_invalid_claims_and_paths_no_probe(self):
        for key,value in (("engine_budget",{"ram":999}),("observation",{}),("command","run")):
            self.config[key]=value
            with patch.object(reg,"register",side_effect=AssertionError("not allowed")):
                self.assertEqual(self.report()["report"]["status"],"HOLD_PREFLIGHT_CONFIG_OR_INSPECTION")
            del self.config[key]
        self.config["models"]["Rapid"]["path"]="relative.gguf"
        self.assertIsNone(self.report()["report"]["registration"])

    def test_duplicate_oversized_and_invalid_pid(self):
        self.path.write_text('{"schema":"x","schema":"y"}')
        self.assertIsNone(p.preflight(self.path)["report"]["registration"])
        self.path.write_bytes(b"x"*(p.MAX_CONFIG+1))
        self.assertIsNone(p.preflight(self.path)["report"]["registration"])
        self.config["pid"]=True
        self.assertIsNone(self.report()["report"]["registration"])

    def test_invalid_report_digest(self):
        envelope=self.report()
        envelope["report"]["authority"]=True
        with self.assertRaises(ValueError):
            p.export_report(envelope,self.root)

    def test_missing_model_stays_hold_and_exportable(self):
        self.model.unlink()
        x=self.report()
        self.assertEqual(x["report"]["status"],"HOLD_SELECTED_MODEL")
        self.assertTrue(p.export_report(x,self.root).is_file())

    @unittest.skipUnless(platform.system() in ("Linux","Windows"),"process witness unavailable")
    def test_live_existing_python_witness_not_backend(self):
        self.config["pid"]=os.getpid()
        report=self.report()["report"]
        self.assertEqual(report["registration"]["runtime"]["process"]["status"],"PROCESS_IMAGE_FILE_MATCH")
        self.assertEqual(report["observer"]["process_identity"],"IMAGE_FILE_MATCH_ONLY")
        self.assertEqual(report["observer"]["abi"],"HOLD_UNVERIFIED_PROVIDER_ABI")
        self.assertEqual(report["observer"]["lifecycle"],"HOLD_NO_AUTHENTICATED_RESIDENCY_PROOF")
        self.assertFalse(report["authority"])
        self.assertNotIn('"pid"',json.dumps(report))

    def test_process_witness_failure_is_hold(self):
        self.config["pid"]=1
        with patch.object(pilot,"process_witness",side_effect=ValueError("private")):
            report=self.report()["report"]
        self.assertEqual(report["observer"]["process_identity"],"HOLD_PROCESS_WITNESS")
        self.assertNotIn("private",json.dumps(report))

    def observation(self):
        # Fabricated contract-only values. Never a real engine budget or admission.
        self.config["selection"]=dict(mode="hybrid",complexity="simple",allowed_routes=["candidate"])
        self.config["pid"]=42
        witness=dict(status="PROCESS_IMAGE_FILE_MATCH",process_sha256="e"*64,authority=False)
        with patch.object(pilot,"process_witness",return_value=witness):
            snapshot=self.report()["report"]["registration"]
        row=snapshot["roles"]["Rapid"]
        import model_map as mm
        model=h.Model.from_map(mm.build_map(self.model))
        workload=h.Workload(**self.config["workload"])
        route=h.Route(name="candidate",role="Rapid",model=model,runtime_sha256=self.digest,
                      hardware_sha256=row["hardware_sha256"],volume_sha256=row["model_volume_sha256"],
                      scope="fixture-scope",workload=workload,device="CPU",
                      schedule=tuple((node,"CPU") for node in model.operators),
                      need=(h.GIB,h.GIB,0,0),resident=(h.MIB,0,model.file_bytes),
                      io_policy="DIRECT_SLICES",cache_bytes=0,prefetch_bytes=0,
                      compute_ms=None,verify_ms=None,moves=(),admitted=False,sample=lambda:{})
        binding=dict(model_sha256=model.source_sha256,map_sha256=model.map_sha256,
                     runtime_sha256=self.digest,hardware_sha256=route.hardware_sha256,
                     volume_sha256=route.volume_sha256,process_sha256="e"*64,adapter_sha256="f"*64,
                     workload_id=workload.id,scope=route.scope,role=route.role,prompt_tokens=32,
                     output_tokens=16,device="CPU",architecture=row["architecture"],session="d"*64,
                     strategy_sha256=pilot.route_strategy_sha256(route))
        at=time.monotonic()
        observed=dict(protocol=pilot.OBSERVER,binding=dict(binding),origin="LIVE_ENGINE",session=binding["session"],at=at,
            capabilities=dict(provider="LOCAL_GGUF",adapter_sha256=binding["adapter_sha256"],
                              input_format="GGUF_V3_LE",architecture=row["architecture"],device="CPU",
                              abi_status="VERIFIED_BY_PROVIDER_OBSERVER"),
            lifecycle=dict(session=binding["session"],process_sha256=binding["process_sha256"],
                           state="EMPTY",resident_models=0,pending_operations=0,native_lease=None,at=at),
            budget=dict(binding,origin="LIVE_ENGINE",budget_origin="LIVE_ENGINE_BUDGET",
                        engine_session=binding["session"],at=at,ram_total=64*h.GIB,
                        ram=40*h.GIB,commit=40*h.GIB,storage=40*h.GIB,storage_medium="SSD"))
        return snapshot,route,binding,observed

    def test_observer_contract_match_is_not_authority(self):
        snap,route,binding,observed=self.observation()
        x=obs.assess_candidate(snap,route,binding,observed)
        self.assertEqual(x["status"],"OBSERVATION_CONTRACT_MATCH_NOT_ADMITTED")
        self.assertFalse(x["authority"])
        self.assertFalse(route.admitted)

    def test_mismatch_and_unselected_route_hold(self):
        snap,route,binding,observed=self.observation()
        for key in ("process_sha256","model_sha256","map_sha256","runtime_sha256",
                    "hardware_sha256","volume_sha256","workload_id"):
            self.assertEqual(obs.assess_candidate(snap,route,dict(binding,**{key:"0"*64}),observed)["status"],
                             "HOLD_REGISTRATION_OBSERVATION")
        self.assertEqual(obs.assess_candidate(snap,replace(route,name="not-allowed"),binding,observed)["status"],
                         "HOLD_REGISTRATION_OBSERVATION")
        snap["runtime"]["process"]={"status":"NOT_REQUESTED"}
        self.assertEqual(obs.assess_candidate(snap,route,binding,observed)["status"],
                         "HOLD_REGISTRATION_OBSERVATION")

    def test_incomplete_roster_is_not_candidate(self):
        snap,route,binding,observed=self.observation()
        snap["roles"]["Complex"]["status"]="HOLD_MODEL_IDENTITY"
        snap["governor"]="NOT_RUN_INCOMPLETE_IDENTITY"
        self.assertEqual(obs.assess_candidate(snap,route,binding,observed)["status"],
                         "HOLD_REGISTRATION_OBSERVATION")

    def test_unknown_abi_stale_and_resident_hold(self):
        snap,route,binding,observed=self.observation()
        observed["capabilities"]["abi_status"]="UNKNOWN"
        self.assertNotEqual(obs.assess_candidate(snap,route,binding,observed)["status"],
                            "OBSERVATION_CONTRACT_MATCH_NOT_ADMITTED")
        observed["capabilities"]["abi_status"]="VERIFIED_BY_PROVIDER_OBSERVER"
        observed["lifecycle"]["resident_models"]=1
        self.assertFalse(obs.assess_candidate(snap,route,binding,observed)["authority"])
        self.assertEqual(obs.assess_candidate(snap,route,binding,observed)["status"],"HOLD_ENGINE_OBSERVATION")
        observed["lifecycle"]["resident_models"]=0
        observed["budget"]["at"]=observed["at"]=time.monotonic()-5
        observed["lifecycle"]["at"]=observed["at"]
        self.assertEqual(obs.assess_candidate(snap,route,binding,observed)["status"],"HOLD_ENGINE_OBSERVATION")

    def test_cli_exports_hold_not_success(self):
        self.path.write_text(json.dumps(self.config))
        self.assertEqual(p.main(["--config",str(self.path),"--report-dir",str(self.root)]),2)
        self.assertEqual(len(list(self.root.glob("bce-ann-preflight-*.json"))),1)


if __name__=="__main__":
    unittest.main()
