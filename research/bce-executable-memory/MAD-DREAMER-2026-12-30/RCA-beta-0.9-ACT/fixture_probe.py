"""Staged plugin executable fixture; not a native ChatGPT session test."""
from pathlib import Path
import hashlib
import json
import os
import secrets
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from activate import select, attach, VERSION
sys.path.insert(0,str(HERE/"RCA-beta-0.9"))
import bridge
from bridge import ace, apm, strategy, alpha

OWNER={"project":"activation-fixture","objective":"two reviewed fixture gates","revision":"r1",
       "milestone":"owner review","budget":0,"allowed":["read","research","test"],"protected":["stable","CI"],
       "requirements":[{"id":n,"instruction":"check "+n,"evidence":"fixture "+n,"resource":n,"trigger":"execute"} for n in ("A","B")]}
SCOPE={"project":OWNER["project"],"task_class":"activation-fixture","version":"r1","phase":"execute"}

def run(selector):
    nonce=secrets.token_hex(16)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)
        with ace.Convergence(path/"owner.sqlite") as j:
            c=strategy.compile_contract(OWNER,{},["A","B"])
            questions=[ace.question("R-"+n,n,SCOPE["project"],"inspect","trace",reason="synthetic predicate") for n in ("A","B")]
            a,b=[q["id"] for q in questions]
            j.start(c,questions,budget=4,reserve=1)
            rec=apm.record("semantic",SCOPE,"local canary "+nonce,["synthetic fixture"])
            j.memory.put(rec);j.memory.review(rec["id"],"REVIEWED_HINT","fixture reviewed",owner_confirmed=True)
            selected,obj=attach(selector,j,c,SCOPE,path/"rca.json",verifier_id="fixture-oracle",auto_cap=3)
            def proof(issue,passed,score,ref):
                return lambda candidate:{"verifier_id":"fixture-oracle","candidate_digest":alpha.digest(candidate),
                    "issue":issue,"verified":True,"score":score,"passed":passed,"refs":[ref],"resolved":issue in passed}
            obj.baseline({"value":0},proof("baseline",[],0,"base"))
            def snapshot():
                st=obj.status()
                return {"rca_spent":st["rca"]["spent"],"rca_cap":st["rca"]["cap"],
                        "ace_reserved":st["ace"]["reserved_units"],"ace_remaining":st["ace"]["remaining_units"],
                        "mandatory_remaining":len(st["rca"]["remaining_mandatory"]),
                        "decision":st["decision"],"best_score":obj.rca.best["proof"]["score"],
                        "final_acceptance":st["final_acceptance"],"checkpoint":st["checkpoint"]}
            steps=[snapshot()]
            def step(q,passed,score,ref,route="inspect",changed_evidence=None):
                auth={"owner_lock":c["owner_lock"],"contract_id":c["contract_id"],"plan_id":obj.plan_id,
                      "scope":SCOPE,"question":q,"strategy":route,"action":"research",
                      "receipt":"synthetic owner receipt", "cognitive_control":{"provider":"AI-Psychiatry","control":"evidence-check",
                      "decision":"CONTINUE","ref":"synthetic control fixture"}}
                r=obj.reserve(q,route,auth,changed_evidence=changed_evidence)["reservation"]
                result=obj.finish(r,{"value":score},proof(q,passed,score,ref),receipt=ref,
                    findings=[{"origin":"fixture","finding":ref,"locator":"synthetic deterministic trace"}])
                steps.append(snapshot())
                return result
            if selected["enabled"]:
                step(a,[a],2,"a1")
                # Higher score but loses mandatory gate A: reject candidate.
                reg=step(b,[b],9,"b1")
                assert not reg["gain"] and obj.rca.best["proof"]["score"]==2
                step(b,[a,b],3,"b2",route="pivot",changed_evidence=["reviewed changed fixture evidence"])
                assert steps[-1]["decision"]=="READY_FOR_AEGIS_REVIEW"
                assert [s["rca_spent"] for s in steps]==[0,1,2,3]
                assert [s["ace_reserved"] for s in steps]==[0,1,2,3]
                assert [s["best_score"] for s in steps]==[0,2,2,3]
            else:
                assert steps[0]["decision"]=="OFF"
            ctx=obj.context()
            own=[r["record"]["lesson"] for r in j.memory.find(SCOPE,reviewed_only=True)]
            assert own==["local canary "+nonce]
            assert ctx["graph_index"]["memory_records"]==1
            return {"evidence_class":"LOCAL_FIXTURE_ONLY","plugin_candidate":VERSION,"pid":os.getpid(),
                    "selector":selected,"steps":steps,"local_memory_records":own,"graph_records":1,
                    "bridge_sha256":hashlib.sha256(Path(bridge.__file__).read_bytes()).hexdigest(),
                    "alpha_sha256":hashlib.sha256(Path(alpha.__file__).read_bytes()).hexdigest(),
                    "host_skill_auto_activation":"NOT_VERIFIED","model_sessions":0,"tokens":"UNKNOWN"}

if __name__=="__main__":
    if len(sys.argv)!=3 or sys.argv[1]!="--fixture" or sys.argv[2] not in ("RCA-AUTO","RCA-OFF"):
        raise SystemExit("fixture-only: --fixture RCA-AUTO or RCA-OFF")
    print(json.dumps(run(sys.argv[2]),sort_keys=True))
