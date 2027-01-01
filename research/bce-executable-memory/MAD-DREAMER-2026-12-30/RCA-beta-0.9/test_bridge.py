"""Local deterministic integration tests using real installed AEGIS modules."""
import copy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from bridge import Bridge, ace, apm, akg, ppe, strategy, control, alpha

OWNER = {"project":"rca-beta-fixture","objective":"Inspect two independent evidence needs",
         "revision":"r1","milestone":"owner review","budget":0,
         "allowed":["read","research","test"],"protected":["stable","CI"],
         "requirements":[
             {"id":"A","instruction":"Check A","evidence":"trace A","resource":"a","trigger":"execute"},
             {"id":"B","instruction":"Check B","evidence":"trace B","resource":"b","trigger":"execute"}]}
SCOPE={"project":OWNER["project"],"task_class":"fixture","version":"r1","phase":"execute"}

def finding(n):
    return {"origin":"fixture","finding":n,"locator":"local deterministic "+n}

class Beta(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)
        self.j=ace.Convergence(self.path/"owner.sqlite")
        self.addCleanup(self.j.memory.db.close)
        self.c=strategy.compile_contract(OWNER,{},["a","b"])
        self.qs=[ace.question("R-"+n,n,SCOPE["project"],"inspect","trace",reason="required synthetic evidence",
                             **({"lane":"ppe"} if n=="A" else {})) for n in ("A","B")]
        self.a,self.b=[q["id"] for q in self.qs]
        self.j.start(self.c,self.qs,budget=4,reserve=1)
        self.bridge=self.attach()
        self.bridge.baseline({"value":0},self.proof("baseline",[],0,"base"))
    def attach(self,**kw):
        opts={"verifier_id":"oracle-v1","auto_cap":3,**kw}
        return Bridge(self.j,self.c,SCOPE,self.path/"rca.json",**opts)
    def proof(self,issue,passed,score,ref):
        return lambda candidate: {"verifier_id":"oracle-v1","candidate_digest":alpha.digest(candidate),
          "issue":issue,"verified":True,"score":score,"passed":passed,"refs":[ref],"resolved":issue in passed}
    def auth(self,q,route="inspect",**kw):
        return {"owner_lock":self.c["owner_lock"],"contract_id":self.c["contract_id"],
          "plan_id":self.bridge.plan_id,"scope":SCOPE,"question":q,"strategy":route,"action":"research",
          "receipt":"reviewed fixture permission","cognitive_control":{"provider":"AI-Psychiatry",
              "control":"evidence-check","decision":"CONTINUE","ref":"fixture-control"},**kw}
    def reserve(self,q,route="inspect",**kw):
        return self.bridge.reserve(q,route,self.auth(q,route),**kw)["reservation"]
    def finish(self,q,passed,score,receipt,findings=None,route="inspect",**kw):
        res=self.reserve(q,route,**kw)
        return self.bridge.finish(res,{"score":score},self.proof(q,passed,score,receipt),
                           receipt=receipt,findings=[finding(receipt)] if findings is None else findings)
    def test_real_modules(self):
        root=Path(os.environ["AEGIS_SCRIPTS"]).resolve()
        for mod in (ace,apm,akg,ppe,strategy,control):
            self.assertEqual(Path(mod.__file__).resolve().parent,root)
    def test_complete_two_gates(self):
        x=self.finish(self.a,[self.a],1,"a1")
        self.assertEqual(x["decision"],"CONTINUE")
        self.assertEqual(x["ace"]["reserved_units"],1)
        self.assertEqual(x["rca"]["spent"],1)
        x=self.finish(self.b,[self.a,self.b],2,"b1")
        self.assertEqual(x["decision"],"READY_FOR_AEGIS_REVIEW")
        self.assertFalse(x["final_acceptance"])
        self.assertEqual(x["ace"]["remaining_units"],2)
    def test_no_authority(self):
        auth=self.auth(self.a);auth["receipt"]=""
        with self.assertRaises(ValueError):self.bridge.reserve(self.a,"inspect",auth)
        self.assertEqual(self.bridge.rca.spent,0)
    def test_wrong_owner(self):
        with self.assertRaises(ValueError):self.bridge.reserve(self.a,"inspect",self.auth(self.a,owner_lock="wrong"))
    def test_wrong_strategy(self):
        with self.assertRaises(ValueError):self.bridge.reserve(self.a,"inspect",self.auth(self.a,"another"))
    def test_wrong_scope(self):
        with self.assertRaises(ValueError):self.bridge.reserve(self.a,"inspect",self.auth(self.a,scope={**SCOPE,"task_class":"other"}))
    def test_cognitive_hold(self):
        auth=self.auth(self.a);auth["cognitive_control"]["decision"]="HOLD"
        with self.assertRaises(ValueError):self.bridge.reserve(self.a,"inspect",auth)
        self.assertEqual(self.j.status(self.c)["reserved_units"],0)
    def test_cognitive_recursion(self):
        auth=self.auth(self.a);auth["cognitive_control"]=[auth["cognitive_control"]]*2
        with self.assertRaises(ValueError):self.bridge.reserve(self.a,"inspect",auth)
    def test_pending_rejects_second(self):
        self.reserve(self.a)
        with self.assertRaises(ValueError):self.reserve(self.b)
        self.assertEqual(self.bridge.status()["decision"],"HOLD_RECONCILE")
    def test_wrong_ticket(self):
        res=self.reserve(self.a);res["ticket"]+=1
        with self.assertRaises(ValueError):self.bridge.finish(res,{},self.proof(self.a,[],0,"x"),receipt="x",findings=[])
    def test_unreserved_claim(self):
        res=self.reserve(self.a)
        with self.assertRaises(ValueError):self.bridge.finish(res,{},self.proof(self.a,[self.a,self.b],2,"x"),receipt="x",findings=[finding("x")])
    def test_receipt_mismatch(self):
        res=self.reserve(self.a)
        with self.assertRaises(ValueError):self.bridge.finish(res,{},self.proof(self.a,[self.a],2,"x"),receipt="y",findings=[finding("y")])
    def test_regression_retains_and_pivots(self):
        self.finish(self.a,[self.a],3,"a1")
        x=self.finish(self.b,[self.b],4,"b1")
        self.assertFalse(x["gain"])
        self.assertEqual(self.bridge.rca.best["proof"]["passed"],[self.a])
        x=self.finish(self.b,[self.a,self.b],5,"b2",route="pivot",changed_evidence=["reviewed new trace"])
        self.assertEqual(x["decision"],"READY_FOR_AEGIS_REVIEW")
        self.assertEqual(x["rca"]["spent"],3)
    def test_stagnation_independent(self):
        self.finish(self.a,[],0,"no-gain")
        x=self.finish(self.b,[self.b],1,"b1")
        self.assertEqual(x["rca"]["remaining_mandatory"],[self.a])
        self.assertEqual(x["decision"],"HOLD_UNRESOLVED")
        self.assertTrue(x["gain"])
    def test_block_independent(self):
        res=self.reserve(self.a);self.bridge.block(res,"unavailable A")
        x=self.finish(self.b,[self.b],1,"b1")
        self.assertEqual(x["rca"]["remaining_mandatory"],[self.a])
        self.assertEqual(x["decision"],"HOLD_UNRESOLVED")
    def test_budget_limit(self):
        self.finish(self.a,[],0,"a1")
        self.finish(self.b,[],0,"b1")
        x=self.finish(self.a,[],0,"a2",route="pivot",changed_evidence=["new approach"])
        self.assertEqual(x["decision"],"LIMIT")
        with self.assertRaises(ValueError):self.reserve(self.b,"other")
    def test_resume_no_reset(self):
        self.finish(self.a,[self.a],1,"a1")
        digest=self.bridge.rca.checkpoint_digest
        self.bridge=self.attach(expected_digest=digest)
        self.assertEqual(self.bridge.rca.spent,1)
        self.assertEqual(self.j.status(self.c)["reserved_units"],1)
        self.assertEqual(self.finish(self.b,[self.a,self.b],2,"b1")["decision"],"READY_FOR_AEGIS_REVIEW")
    def test_checkpoint_removal_does_not_reset(self):
        self.finish(self.a,[self.a],1,"a1")
        (self.path/"rca.json").unlink()
        with self.assertRaises(ValueError):self.attach()
    def test_change_mode_does_not_reset(self):
        self.finish(self.a,[self.a],1,"a1")
        with self.assertRaises(ValueError):self.attach(mode="RCA-5",expected_digest=self.bridge.rca.checkpoint_digest)
    def test_resume_pending(self):
        self.reserve(self.a)
        self.bridge=self.attach(expected_digest=self.bridge.rca.checkpoint_digest)
        self.assertEqual(self.bridge.status()["decision"],"HOLD_RECONCILE")
        with self.assertRaises(ValueError):self.reserve(self.b)
    def test_resume_requires_digest(self):
        with self.assertRaises(ValueError):self.attach()
    def test_ace_pending_after_fault(self):
        with patch.object(self.bridge.rca,"reserve",side_effect=OSError("simulated disk fault")):
            with self.assertRaises(OSError):self.reserve(self.a)
        self.assertEqual(self.j.status(self.c)["decision"],"HOLD_PENDING_EFFECT")
        self.assertEqual(self.bridge.status()["decision"],"HOLD_RECONCILE")
    def test_finish_failure_fences(self):
        res=self.reserve(self.a)
        with self.assertRaises(ValueError):
            self.bridge.finish(res,{},self.proof(self.a,[self.a],1,"a1"),receipt="a1",findings=[])
        self.assertEqual(self.j.status(self.c)["decision"],"HOLD_PENDING_EFFECT")
        self.assertEqual(self.bridge.status()["decision"],"HOLD_RECONCILE")
    def test_cancel(self):
        self.assertEqual(self.bridge.cancel()["decision"],"CANCELLED")
        with self.assertRaises(ValueError):self.reserve(self.a)
    def test_cancel_with_pending(self):
        self.reserve(self.a)
        self.assertEqual(self.bridge.cancel()["decision"],"HOLD_RECONCILE")
        self.assertEqual(self.j.status(self.c)["reserved_units"],1)
    def test_memory_scope_and_review(self):
        for scope,label,review in [(SCOPE,"eligible",True),({**SCOPE,"task_class":"other"},"wrong-class",True),
                                    ({**SCOPE,"version":"r2"},"wrong-revision",True),(SCOPE,"draft",False)]:
            rec=apm.record("semantic",scope,label,["fixture "+label]);self.j.memory.put(rec)
            if review:self.j.memory.review(rec["id"],"REVIEWED_HINT","fixture review",owner_confirmed=True)
        ctx=self.bridge.context()
        self.assertEqual(ctx["graph_index"]["memory_records"],1)
        self.assertEqual(ctx["compiled_prompt"]["owner_lock"],self.c["owner_lock"])
        self.assertEqual(ctx["research_control"]["plan_id"],self.bridge.plan_id)
    def test_separate_journal_context(self):
        rec=apm.record("semantic",SCOPE,"secret-local-fixture",["a"]);self.j.memory.put(rec)
        self.j.memory.review(rec["id"],"REVIEWED_HINT","r",owner_confirmed=True)
        with ace.Convergence(self.path/"other.sqlite") as other:
            other.start(self.c,self.qs,budget=4)
            self.assertEqual(other.memory.find(SCOPE,reviewed_only=True),[])
            self.assertEqual(other.status(self.c)["reserved_units"],0)
    def test_ppe_draft_only(self):
        res=self.reserve(self.a)
        self.bridge.finish(res,{"x":1},self.proof(self.a,[self.a],1,"a1"),receipt="a1",findings=[finding("a1")])
        obs={"contract_id":self.c["contract_id"],"revision":"r1","phase":"execute","obligation_id":"R-A",
             "receipt":"a1","delta":"fixture prompt ambiguity","cause":"prompt_ambiguity","material_change":True}
        draft=self.bridge.propose_ppe(res["attempt"],obs,"Review evidence")
        self.assertEqual(draft["status"],"DRAFT_UNTRUSTED")
        self.assertNotIn("ppe_trial",self.bridge.context()["compiled_prompt"])
        with self.assertRaises(ValueError):self.bridge.propose_ppe(res["attempt"],obs,"New guidance")
    def test_ppe_no_uninspected(self):
        res=self.reserve(self.a);self.bridge.block(res,"blocked")
        obs={"phase":"execute"}
        with self.assertRaises(ValueError): self.bridge.propose_ppe(res["attempt"],obs,"candidate")
    def test_existing_ace_gate(self):
        self.j.begin(self.c,self.b,"outside",relevance_reviewed=True)
        with self.assertRaises(ValueError):self.reserve(self.a)
        self.assertEqual(self.bridge.rca.spent,0)
    def test_no_new_journal_on_attach(self):
        with ace.Convergence(self.path/"uninitialized.sqlite") as j:
            with self.assertRaises(ValueError):Bridge(j,self.c,SCOPE,self.path/"other.json",verifier_id="v")

    def test_partial_hold_independent(self):
        c=strategy.compile_contract(OWNER,{},["b"])
        with ace.Convergence(self.path/"partial.sqlite") as j:
            j.start(c,self.qs,budget=3)
            self.c=c;self.j=j
            self.bridge=Bridge(j,c,SCOPE,self.path/"partial.json",verifier_id="oracle-v1")
            self.bridge.baseline({},self.proof("baseline",[],0,"base"))
            with self.assertRaises(ValueError):self.reserve(self.a)
            x=self.finish(self.b,[self.b],1,"b1")
            self.assertEqual(x["rca"]["remaining_mandatory"],[self.a])
            self.assertEqual(x["ace"]["reserved_units"],1)
    def test_ace_budget_shorter_than_rca(self):
        with ace.Convergence(self.path/"short.sqlite") as j:
            j.start(self.c,self.qs,budget=2)
            self.j=j
            self.bridge=Bridge(j,self.c,SCOPE,self.path/"short.json",verifier_id="oracle-v1",auto_cap=5)
            self.bridge.baseline({},self.proof("baseline",[],0,"base"))
            self.finish(self.a,[],0,"a1")
            x=self.finish(self.b,[],0,"b1")
            self.assertEqual(x["decision"],"HOLD_ACE_LIMIT")
            self.assertEqual(x["rca"]["spent"],2)
            with self.assertRaises(ValueError):self.reserve(self.a,"pivot",changed_evidence=["new"])
    def test_off(self):
        with ace.Convergence(self.path/"off.sqlite") as j:
            j.start(self.c,self.qs,budget=2)
            self.j=j
            self.bridge=Bridge(j,self.c,SCOPE,self.path/"off.json",verifier_id="oracle-v1",mode="OFF")
            self.bridge.baseline({},self.proof("baseline",[],0,"base"))
            self.assertEqual(self.bridge.status()["decision"],"OFF")
            with self.assertRaises(ValueError):self.reserve(self.a)
            self.assertEqual(j.status(self.c)["reserved_units"],0)
    def test_dup_ace_finding_not_progress(self):
        self.finish(self.a,[],0,"a1",findings=[finding("same")])
        res=self.reserve(self.a,"pivot",changed_evidence=["new claimed evidence"])
        with self.assertRaises(ValueError):
            self.bridge.finish(res,{"score":1},self.proof(self.a,[self.a],1,"a2"),
                               receipt="a2",findings=[finding("same")])
        self.assertEqual(self.bridge.status()["decision"],"HOLD_RECONCILE")
    def test_optional_no_authority(self):
        self.finish(self.a,[],0,"a1")
        q=ace.question("R-A","new","fixture","optional","trace",required=False,kind="EXPLORE",
                       reason="inspected evidence",parent_ref="a1")
        self.j.add_direction(self.c,q)
        with self.assertRaises(ValueError):self.reserve(q["id"])
    def test_dependency_excludes_memory(self):
        r=apm.record("semantic",SCOPE,"dependent",["fixture"],dependencies=["missing"])
        self.j.memory.put(r);self.j.memory.review(r["id"],"REVIEWED_HINT","review",owner_confirmed=True)
        self.assertEqual(self.bridge.context()["graph_index"]["memory_records"],0)
    def test_context_revision_mismatch(self):
        with self.assertRaises(ValueError):
            Bridge(self.j,self.c,{**SCOPE,"version":"r2"},self.path/"new.json",verifier_id="v")
    def test_independent_ace_resolution_requires_handoff(self):
        aid=self.j.begin(self.c,self.a,"outside",relevance_reviewed=True)["attempt_id"]
        self.j.finish(self.c,aid,outcome="INSPECTED",receipt="other",findings=[finding("other")],resolved=True)
        self.assertEqual(self.bridge.status()["decision"],"HOLD_EVIDENCE_DIVERGENCE")
    def test_mutated_scope_fails_closed(self):
        self.bridge.scope["task_class"]="other"
        with self.assertRaises(ValueError):self.bridge.context()
        self.assertEqual(self.bridge.status()["decision"],"HOLD_RECONCILE")
    def test_mutated_dependencies_fail_closed(self):
        self.bridge.dependencies.append("new")
        with self.assertRaises(ValueError):self.bridge.context()
    def test_recent_checkpoint_sha_required(self):
        old=self.bridge.rca.checkpoint_digest
        self.finish(self.a,[self.a],1,"a1")
        with self.assertRaises(ValueError):self.attach(expected_digest=old)

if __name__=="__main__":unittest.main(verbosity=2)
