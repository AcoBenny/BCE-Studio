"""B03 policy delta only. No actual recipe execution, assembly, CI or build."""
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import build_governance as g
import install_core as core

class Gate(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.repo=self.root/"repo";self.repo.mkdir()
        self.inputs=self.root/"inputs";self.inputs.mkdir();self.commit="a"*40
        self.evidence_root=self.root/"evidence";self.evidence_root.mkdir()
        for k in g.GATES:(self.evidence_root/k).write_bytes(k.encode())
        self.plan={"schema":"BCE-B03-BUILD-PLAN-1","repository":g.REPOSITORY,
                   "branch":g.BRANCH,"source_commit":self.commit,"event":"workflow_dispatch",
                   "run_attempt":1,"version":"1.0.0-dev","inputs":{}}
        for role in g.INPUTS:
            path=self.inputs/role;path.write_bytes(role.encode())
            self.plan["inputs"][role]={"path":role,"bytes":len(role),"sha256":core.digest(role.encode()),
                                      "version":{"python":"3.12.10","numpy":"2.2.6","pyinstaller":"6.16.0"}.get(role,"reviewed")}
    def git(self, repo,*args):
        return {("branch","--show-current"):g.BRANCH.encode(),("rev-parse","HEAD"):self.commit.encode(),
                ("status","--porcelain=v1","--untracked-files=all"):b""}[args]
    def raw(self, p):
        raw=core.canonical(p);return raw,core.digest(raw)
    def evidence(self, plan_sha):
        return {"schema":"BCE-B03-REVIEWED-BUILD-1","plan_sha256":plan_sha,"source_commit":self.commit,
                "inventory_sha256":"b"*64,"wrapper_sha256":"c"*64,
                "gates":{k:{"exit_code":0,"path":k,"bytes":len(k),"evidence_sha256":core.digest(k.encode())} for k in g.GATES}}
    def test_inert_exact_reviewed_recipe(self):
        raw,sha=self.raw(self.plan)
        with patch.object(g,"git",side_effect=self.git),patch.object(g.assembly,"recipe",return_value={"status":"NOT_RUN"}) as recipe:
            r=g.reviewed_recipe(self.repo,self.inputs,self.root/"out",raw,sha)
            self.assertEqual(r["status"],"REVIEWED_PLAN_ONLY_NOT_RUN")
            recipe.assert_called_once_with(self.repo,self.root/"out",self.inputs/"python")
    def test_deny_unreviewed_dirty_wrong_event_and_tampered_inputs(self):
        raw,sha=self.raw(self.plan)
        with patch.object(g,"git",side_effect=self.git):
            with self.assertRaises(ValueError):g.verify_plan(self.repo,self.inputs,raw,"0"*64)
            for key,val in (("event","push"),("branch","main"),("run_attempt",2)):
                p=dict(self.plan,**{key:val});r,h=self.raw(p)
                with self.assertRaises(ValueError):g.verify_plan(self.repo,self.inputs,r,h)
            (self.inputs/"python").write_bytes(b"tamper")
            with self.assertRaises(ValueError):g.verify_plan(self.repo,self.inputs,raw,sha)
        with patch.object(g,"git",side_effect=lambda r,*a: b"?? unknown" if a[0]=="status" else self.git(r,*a)):
            with self.assertRaises(ValueError):g.verify_plan(self.repo,self.inputs,raw,sha)
    def test_failed_or_unbound_required_gate_blocks_assembly(self):
        raw,sha=self.raw(self.plan);ev=self.evidence(sha)
        def run(e):
            r,h=self.raw(e)
            return g.reviewed_assemble(self.repo,self.inputs,raw,sha,self.evidence_root,r,h,self.root/"payload",
                self.root/"wrapper",b"inventory","b"*64,"c"*64,self.root/"candidate")
        with patch.object(g,"git",side_effect=self.git),patch.object(g.assembly,"assemble",return_value="candidate") as assemble:
            for gate in g.GATES:
                e=copy.deepcopy(ev);e["gates"][gate]["exit_code"]=1
                with self.assertRaises(ValueError):run(e)
            e=copy.deepcopy(ev);del e["gates"]["reference"]
            with self.assertRaises(ValueError):run(e)
            e=dict(ev,source_commit="0"*40)
            with self.assertRaises(ValueError):run(e)
            (self.evidence_root/"reference").write_bytes(b"tamper")
            with self.assertRaises(ValueError):run(ev)
            assemble.assert_not_called()
            (self.evidence_root/"reference").write_bytes(b"reference")
            self.assertEqual(run(ev),"candidate")
            assemble.assert_called_once()
if __name__=="__main__":unittest.main(verbosity=2)
