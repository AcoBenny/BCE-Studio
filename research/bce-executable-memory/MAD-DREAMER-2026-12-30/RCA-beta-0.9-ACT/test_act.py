"""Structural and local packaging tests; synthetic host-shaped metadata is NOT host evidence."""
import copy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
import zipfile
from activate import select
from build_candidate import stage, PINS
from admission_gate import evaluate
HERE=Path(__file__).resolve().parent

class Selector(unittest.TestCase):
    def test_auto(self):self.assertEqual(select("RCA-AUTO")["cap"],3)
    def test_off(self):
        for x in ["RCA-0","RCA-OFF"]:self.assertFalse(select(x)["enabled"])
    def test_modes(self):
        for i in range(11):self.assertEqual(select(f"RCA-{i}")["cap"],i)
        self.assertEqual(select("RCA")["cap"],3)
    def test_caps(self):
        for cap in (1,5,10):self.assertEqual(select("RCA-AUTO",auto_cap=cap)["cap"],cap)
        for cap in (0,11,True,3.0):
            with self.assertRaises(ValueError):select("RCA-AUTO",auto_cap=cap)
    def test_bad_selectors(self):
        for x in ("RCA-11","RCA-AUTO RCA-OFF","AGD","",None,"RCA-03"):
            with self.assertRaises(ValueError):select(x)
    def test_no_host_claim(self):self.assertEqual(select("RCA-AUTO")["host_activation"],"NOT_VERIFIED")

class Package(unittest.TestCase):
    def setUp(self):
        self.base=Path(os.environ["RCA_INSTALLED_BASE"])
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)
    def test_reproducible_archive(self):
        x=stage(self.base,self.path/"a.zip");y=stage(self.base,self.path/"b.zip")
        self.assertEqual(x,y)
        self.assertEqual(x["archive_sha256"],json.loads((HERE/"package-receipt.json").read_text())["archive_sha256"])
    def test_preserve_shape(self):
        x=stage(self.base,self.path/"a.zip")
        self.assertEqual(x["existing_preserved"],6)
        self.assertEqual(len(x["changed"]),2)
        self.assertEqual(x["upload"],"NOT_RUN")
        with zipfile.ZipFile(self.path/"a.zip") as z:
            p=json.loads(z.read("plugin.json"));old=json.loads(z.read(".codex-plugin/plugin.json"))
            self.assertEqual(p["name"],old["name"]);self.assertEqual(p["version"],old["version"])
            self.assertEqual(p["extensions"]["com.openai"]["interface"],old["interface"])
            self.assertTrue(z.read("skills/rca-experimental/agents/openai.yaml").endswith(b"false\n"))
    def test_drift_fails_closed(self):
        import shutil
        altered=self.path/"altered"
        shutil.copytree(self.base,altered,ignore=shutil.ignore_patterns("__pycache__"))
        (altered/"skills/rca-experimental/governor.py").write_text("changed")
        with self.assertRaises(ValueError):stage(altered,self.path/"a.zip")
    def test_staged_observations(self):
        x=json.loads((HERE/"staged-probe-results.json").read_text())
        self.assertEqual(x["qualification"],"LOCAL_EXECUTOR_ONLY")
        a,b=x["runs"]
        self.assertEqual([s["rca_spent"] for s in a["steps"]],[0,1,2,3])
        self.assertEqual([s["ace_reserved"] for s in a["steps"]],[0,1,2,3])
        self.assertEqual([s["best_score"] for s in a["steps"]],[0,2,2,3])
        self.assertEqual([s["rca_spent"] for s in b["steps"]],[0])
        self.assertEqual(x["chatgpt_session_isolation"],"NOT_VERIFIED")
        self.assertFalse(x["canary_cross_leak"])

def synthetic_shape():
    # Fabricated values exercise only schema validation; never a host receipt.
    receipt={"class":"HOST_TOOL_OBSERVATION","ref":"synthetic test value"}
    base={"fresh":True,"session_receipt":receipt,"other_session_canary_absent":True,"shared_memory_disabled":True,
          "isolation_receipt":receipt,"model_build":"test-only-model","model_label":"GPT-6.2 Instant","model_receipt":receipt,
          "configuration_digest":"test-only-config","coordinator_count":1,"coordinator":"AEGIS",
          "cognitive_control_count":1,"cognitive_control_provider":"AI-Psychiatry","control_receipt":receipt,
          "resource_cap":{"token_cap":100,"action_cap":10,"time_cap_ms":2000},
          "usage":{"input_tokens":10,"output_tokens":10,"actions":2,"elapsed_ms":20},"budget_receipt":receipt,
          "cycle_receipt":receipt}
    a={**copy.deepcopy(base),"selector":"RCA-OFF","session_id":"fixture-A","cycle_counters":[0]}
    b={**copy.deepcopy(base),"selector":"RCA-AUTO","session_id":"fixture-B","cycle_counters":[0,1,2,3],
       "rca_cap":3,"best_scores":[0,2,2,3],"regression_rejected":True,"candidate_receipt":receipt,
       "mandatory_remaining":0,"convergence_observed":True,"final_acceptance_by_rca":False,
       "convergence_receipt":receipt}
    return {"release":{"catalog_version":"0.9.0-rc.1","host_loaded_version":"0.9.0-rc.1",
                      "exact_release_match":True,"receipt":receipt},"sessions":[a,b],"p03_session_count":0}

class Admission(unittest.TestCase):
    def test_actual_observed_hold(self):
        actual=json.loads((HERE/"host-observations.json").read_text())
        self.assertEqual(evaluate(actual)["decision"],"HOLD")
    def test_complete_metadata_requires_review(self):
        r=evaluate(synthetic_shape())
        self.assertEqual(r["decision"],"READY_FOR_INDEPENDENT_HOST_REVIEW")
        self.assertFalse(r["p03_execution_authorized"]);self.assertFalse(r["causal_claim_authorized"])
    def test_unknown_usage(self):
        x=synthetic_shape();x["sessions"][0]["usage"]["input_tokens"]="UNKNOWN"
        self.assertIn("OBSERVED_COMPARABLE_RESOURCE_ENVELOPE",evaluate(x)["missing_or_unqualified"])
    def test_overbudget(self):
        x=synthetic_shape();x["sessions"][1]["usage"]["output_tokens"]=100
        self.assertIn("OBSERVED_COMPARABLE_RESOURCE_ENVELOPE",evaluate(x)["missing_or_unqualified"])
    def test_same_session(self):
        x=synthetic_shape();x["sessions"][1]["session_id"]=x["sessions"][0]["session_id"]
        self.assertIn("FRESH_DISTINCT_SESSION_IDENTITIES",evaluate(x)["missing_or_unqualified"])
    def test_fixture_not_host(self):
        x=synthetic_shape();x["release"]["receipt"]["class"]="LOCAL_FIXTURE_ONLY"
        self.assertEqual(evaluate(x)["decision"],"HOLD")
    def test_counter_reset(self):
        x=synthetic_shape();x["sessions"][1]["cycle_counters"]=[0,1,0,1]
        self.assertIn("MONOTONIC_BOUNDED_AUTO",evaluate(x)["missing_or_unqualified"])
    def test_regression(self):
        x=synthetic_shape();x["sessions"][1]["best_scores"]=[0,2,1,3]
        self.assertIn("BEST_CANDIDATE_AND_REGRESSION",evaluate(x)["missing_or_unqualified"])
    def test_multiple_controls(self):
        x=synthetic_shape();x["sessions"][1]["cognitive_control_count"]=2
        self.assertIn("SINGLE_COORDINATOR_AND_CONTROL",evaluate(x)["missing_or_unqualified"])
    def test_bool_counter_rejected(self):
        x=synthetic_shape();x["sessions"][0]["cycle_counters"]=[False]
        self.assertIn("OFF_NO_CYCLES",evaluate(x)["missing_or_unqualified"])
    def test_p03_not_run(self):
        x=synthetic_shape();x["p03_session_count"]=1
        self.assertIn("P03_STILL_NOT_RUN",evaluate(x)["missing_or_unqualified"])

if __name__=="__main__":unittest.main()
