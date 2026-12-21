"""B03 distribution delta: synthetic reviewed inputs, no CI/build/assembly."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import assembly
import build_governance as gov
import distribution_entry as entry
import install_core as core


class Distribution(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root/"repo"; self.repo.mkdir()
        self.stage = self.root/"stage"; self.stage.mkdir()
        self.commit = "a"*40
        for name in ("inputs", "evidence", "payload"):
            (self.stage/name).mkdir()
        self.env = {"GITHUB_ACTIONS":"true", "GITHUB_REPOSITORY":gov.REPOSITORY,
            "GITHUB_REF":entry.REF, "GITHUB_EVENT_NAME":"workflow_dispatch",
            "GITHUB_RUN_ATTEMPT":"1", "RUNNER_OS":"Windows", "RUNNER_ARCH":"X64",
            "GITHUB_WORKFLOW_REF":gov.REPOSITORY+"/"+entry.WORKFLOW+"@"+entry.REF,
            "GITHUB_SHA":self.commit, "GITHUB_WORKFLOW_SHA":self.commit, "GITHUB_RUN_ID":"12"}
        self.plan = {"schema":"BCE-B03-BUILD-PLAN-1", "repository":gov.REPOSITORY,
            "branch":gov.BRANCH, "source_commit":self.commit, "event":"workflow_dispatch",
            "run_attempt":1, "version":"1.0.0-dev", "inputs":{}}
        for role in gov.INPUTS:
            raw = role.encode()
            (self.stage/"inputs"/role).write_bytes(raw)
            self.plan["inputs"][role] = {"path":role, "bytes":len(raw), "sha256":core.digest(raw),
                "version":{"python":"3.12.10","numpy":"2.2.6","pyinstaller":"6.16.0"}.get(role,"reviewed")}
        inventory = b"synthetic inventory bytes"
        wrapper = b"synthetic prebuilt wrapper bytes"
        (self.stage/"inventory.json").write_bytes(inventory)
        (self.stage/assembly.WRAPPER).write_bytes(wrapper)
        self.inventory_sha, self.wrapper_sha = core.digest(inventory),core.digest(wrapper)
        self.plan_sha = self.write("plan",self.plan)
        self.evidence = {"schema":"BCE-B03-REVIEWED-BUILD-1", "plan_sha256":self.plan_sha,
            "source_commit":self.commit, "inventory_sha256":self.inventory_sha,
            "wrapper_sha256":self.wrapper_sha, "gates":{}}
        for gate in gov.GATES:
            raw = gate.encode()
            (self.stage/"evidence"/gate).write_bytes(raw)
            self.evidence["gates"][gate] = {"exit_code":0, "path":gate, "bytes":len(raw),
                "evidence_sha256":core.digest(raw)}
        self.evidence_sha = self.write("evidence",self.evidence)
        self.provenance = {"schema":"BCE-B03-PREBUILT-PROVENANCE-1", "repository":gov.REPOSITORY,
            "branch":gov.BRANCH, "source_commit":self.commit, "plan_sha256":self.plan_sha,
            "evidence_sha256":self.evidence_sha, "inventory_sha256":self.inventory_sha,
            "wrapper_sha256":self.wrapper_sha, "gate_python_sha256":"b"*64,
            "producer":{"kind":"WINDOWS_NATIVE_OFFLINE","id":"synthetic-fixture"},
            "checkout_action_sha":entry.CHECKOUT, "scope":entry.STATUS}
        self.provenance_sha = self.write("provenance",self.provenance)
        for key,value in (("plan_sha256",self.plan_sha),("evidence_sha256",self.evidence_sha),
                          ("provenance_sha256",self.provenance_sha),("gate_python_sha256","b"*64)):
            self.env[entry.APPROVALS[key]] = value
        self.addCleanup(patch.stopall)
        patch.object(entry,"verify_gate_runtime").start()
        patch.object(gov,"git",side_effect=self.git).start()

    def write(self, name, obj):
        raw = core.canonical(obj)
        (self.stage/(name+".json")).write_bytes(raw)
        return core.digest(raw)

    def git(self, repo, *args):
        return {("branch","--show-current"):gov.BRANCH.encode(), ("rev-parse","HEAD"):self.commit.encode(),
                ("status","--porcelain=v1","--untracked-files=all"):b"",
                ("ls-files","-v","-z"):b"H source.py\0",
                ("ls-files","--others","--ignored","--exclude-standard","-z"):b""}[args]

    def test_inert_dispatch_config_and_fixed_context(self):
        spec = json.loads(Path(__file__).with_name("b03-reviewed-distribution.yml.in").read_bytes())
        self.assertEqual(spec["on"],{"workflow_dispatch":{}})
        self.assertEqual(spec["permissions"],{"contents":"read"})
        self.assertFalse(spec["concurrency"]["cancel-in-progress"])
        job=spec["jobs"]["reviewed-distribution"]
        self.assertEqual(job["environment"],"bce-b03-reviewed-distribution")
        self.assertEqual(job["steps"][0]["uses"],"actions/checkout@"+entry.CHECKOUT)
        self.assertEqual(job["steps"][0]["with"]["ref"],entry.REF)
        self.assertFalse(job["steps"][0]["with"]["persist-credentials"])
        self.assertFalse(job["steps"][0]["with"]["clean"])
        self.assertEqual(len(job["steps"]),2)
        self.assertIn("distribution_entry.py --stage",job["steps"][1]["run"])
        self.assertIn("--assemble-reviewed",job["steps"][1]["run"])
        self.assertEqual(entry.dispatch(self.env)["source_commit"],self.commit)
        for key,value in (("GITHUB_EVENT_NAME","push"),("GITHUB_REF","refs/heads/main"),
                          ("GITHUB_RUN_ATTEMPT","2"),("GITHUB_REPOSITORY","other/repo"),
                          ("GITHUB_WORKFLOW_REF","other"),("GITHUB_WORKFLOW_SHA","0"*40),
                          ("RUNNER_OS","Linux"),("RUNNER_ARCH","ARM64")):
            with self.assertRaises(ValueError):
                entry.dispatch(dict(self.env,**{key:value}))

    def test_readonly_preflight_reuses_real_review_gates(self):
        with patch.object(assembly,"verify_payload",return_value=b"synthetic manifest") as verify, \
             patch.object(assembly,"assemble") as assemble:
            result = entry.execute(self.repo,self.stage,self.env)
            self.assertEqual(result["status"],"REVIEWED_STAGE_ONLY_NOT_RUN")
            verify.assert_called_once()
            assemble.assert_not_called()
        self.assertEqual({p.name for p in self.stage.iterdir()},entry.STAGED)

    def test_provenance_and_approval_mismatch_refuse_before_assembly(self):
        with patch.object(assembly,"assemble") as assemble:
            env=dict(self.env);del env[entry.APPROVALS["provenance_sha256"]]
            with self.assertRaises(ValueError):
                entry.execute(self.repo,self.stage,env,assemble_reviewed=True)
            bad=dict(self.provenance,source_commit="0"*40)
            sha=self.write("provenance",bad)
            env=dict(self.env,**{entry.APPROVALS["provenance_sha256"]:sha})
            with self.assertRaises(ValueError):
                entry.execute(self.repo,self.stage,env,assemble_reviewed=True)
            self.write("provenance",self.provenance)
            (self.stage/"inventory.json").write_bytes(b"tamper")
            with self.assertRaises(ValueError):
                entry.execute(self.repo,self.stage,self.env,assemble_reviewed=True)
            assemble.assert_not_called()
        self.assertFalse((self.stage/".b03-lease").exists())

    def test_required_evidence_bytes_gate_and_preserve_unknown_stage(self):
        (self.stage/"unknown.txt").write_text("preserve")
        with patch.object(assembly,"assemble") as assemble:
            with self.assertRaises(ValueError):
                entry.execute(self.repo,self.stage,self.env,assemble_reviewed=True)
            self.assertEqual((self.stage/"unknown.txt").read_text(),"preserve")
            (self.stage/"unknown.txt").unlink()  # test-owned synthetic file
            (self.stage/"evidence"/"reference").write_bytes(b"tamper")
            with self.assertRaises(ValueError):
                entry.execute(self.repo,self.stage,self.env,assemble_reviewed=True)
            assemble.assert_not_called()
        self.assertFalse((self.stage/"candidate").exists())

    def test_hidden_checkout_and_failed_readback_are_not_admitted(self):
        for hidden in (b"S source.py\0", b"h source.py\0"):
            with patch.object(gov,"git",side_effect=lambda r,*a: hidden if a==("ls-files","-v","-z") else self.git(r,*a)), \
                 patch.object(assembly,"assemble") as assemble:
                with self.assertRaises(ValueError):
                    entry.execute(self.repo,self.stage,self.env,assemble_reviewed=True)
                assemble.assert_not_called()
        with patch.object(gov,"git",side_effect=lambda r,*a: b"ignored.py\0" if a[:2]==("ls-files","--others") else self.git(r,*a)), \
             patch.object(assembly,"assemble") as assemble:
            with self.assertRaises(ValueError):
                entry.execute(self.repo,self.stage,self.env,assemble_reviewed=True)
            assemble.assert_not_called()
        def simulated_assembly(*args):
            args[-1].mkdir()
            return "c"*64
        with patch.object(assembly,"assemble",side_effect=simulated_assembly) as assemble, \
             patch.object(assembly,"verify_candidate",return_value=({"source_commit":"0"*40},b"untrusted")):
            with self.assertRaises(ValueError):
                entry.execute(self.repo,self.stage,self.env,assemble_reviewed=True)
            self.assertTrue((self.stage/"candidate").exists())
            self.assertFalse((self.stage/"distribution-receipt.json").exists())
            with self.assertRaises(ValueError):
                entry.execute(self.repo,self.stage,self.env,assemble_reviewed=True)
            assemble.assert_called_once()


    def test_single_reviewed_handoff_and_create_only_custody_receipt(self):
        manifest=b"synthetic manifest";sha="c"*64
        def simulated_assembly(*args):
            args[-1].mkdir()  # synthetic empty marker only, no assembly
            return sha
        obj={"source_commit":self.commit,"status":entry.STATUS,"version":self.plan["version"],
             "inventory_sha256":self.inventory_sha,"wrapper_sha256":self.wrapper_sha,
             "manifest_sha256":core.digest(manifest)}
        with patch.object(assembly,"assemble",side_effect=simulated_assembly) as assemble, \
             patch.object(assembly,"verify_candidate",return_value=(obj,manifest)) as verify:
            result=entry.execute(self.repo,self.stage,self.env,assemble_reviewed=True)
            self.assertEqual(result["publication"],"NOT_RELEASED")
            self.assertEqual(result["candidate_sha256"],sha)
            self.assertEqual(json.loads((self.stage/"distribution-receipt.json").read_bytes()),result)
            verify.assert_called_once_with(self.stage/"candidate",sha)
            assemble.assert_called_once()
            with self.assertRaises(ValueError):
                entry.execute(self.repo,self.stage,self.env,assemble_reviewed=True)
            assemble.assert_called_once()

if __name__ == "__main__":
    unittest.main(verbosity=2)
