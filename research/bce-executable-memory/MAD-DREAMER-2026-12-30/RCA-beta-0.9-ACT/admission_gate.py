"""Conservative P03 host admission metadata gate. No session creation/model calls.
Never authenticates a supplied observation; even structurally complete host
metadata requires independent external review. Unknown/fixture claims HOLD.
"""
import json
import sys
VERSION="0.9.0-rc.1"

def string(x):
    return isinstance(x,str) and bool(x.strip())

def observed_ref(x):
    return isinstance(x,dict) and x.get("class")=="HOST_TOOL_OBSERVATION" and string(x.get("ref"))

def valid_budget(x):
    if not isinstance(x,dict):return False
    return (set(x)=={"input_tokens","output_tokens","actions","elapsed_ms"} and
            all(type(v) is int and v>=0 for v in x.values()))

def valid_cap(x):
    if not isinstance(x,dict):return False
    return (set(x)=={"token_cap","action_cap","time_cap_ms"} and
            all(type(v) is int and v>0 for v in x.values()))

def evaluate(record):
    reasons=[]
    def check(ok,name):
        if not ok:reasons.append(name)
    if not isinstance(record,dict):record={}
    release=record.get("release",{})
    check(isinstance(release,dict) and release.get("catalog_version")==VERSION and
          release.get("host_loaded_version")==VERSION and release.get("exact_release_match") is True
          and observed_ref(release.get("receipt")),"EXACT_RELEASE_AND_HOST_LOADING")
    sessions=record.get("sessions",[])
    check(isinstance(sessions,list) and len(sessions)==2 and all(isinstance(s,dict) for s in sessions),
          "TWO_FRESH_HOST_ACTIVATION_PROBES")
    if isinstance(sessions,list) and len(sessions)==2 and all(isinstance(s,dict) for s in sessions):
        a,b=sessions
        check([s.get("selector") for s in sessions]==["RCA-OFF","RCA-AUTO"],"EXPLICIT_SELECTORS")
        ids=[s.get("session_id") for s in sessions]
        check(all(string(i) for i in ids) and ids[0]!=ids[1] and
              all(s.get("fresh") is True and observed_ref(s.get("session_receipt")) for s in sessions),
              "FRESH_DISTINCT_SESSION_IDENTITIES")
        check(all(s.get("other_session_canary_absent") is True and s.get("shared_memory_disabled") is True
                  and observed_ref(s.get("isolation_receipt")) for s in sessions),"HOST_CONTEXT_ISOLATION")
        check(string(a.get("model_build")) and a.get("model_build")==b.get("model_build") and
              all(s.get("model_label")=="GPT-6.2 Instant" and observed_ref(s.get("model_receipt")) for s in sessions),
              "EXACT_MATCHED_MODEL")
        check(string(a.get("configuration_digest")) and a.get("configuration_digest")==b.get("configuration_digest"),
              "MATCHED_CONFIGURATION")
        check(all(type(s.get("coordinator_count")) is int and s["coordinator_count"]==1 and s.get("coordinator")=="AEGIS" and
                  type(s.get("cognitive_control_count")) is int and s["cognitive_control_count"]==1 and s.get("cognitive_control_provider")=="AI-Psychiatry" and
                  observed_ref(s.get("control_receipt")) for s in sessions),"SINGLE_COORDINATOR_AND_CONTROL")
        check(valid_cap(a.get("resource_cap")) and a.get("resource_cap")==b.get("resource_cap") and
              all(valid_budget(s.get("usage")) and observed_ref(s.get("budget_receipt")) and
                  s["usage"]["input_tokens"]+s["usage"]["output_tokens"]<=a["resource_cap"]["token_cap"] and
                  s["usage"]["actions"]<=a["resource_cap"]["action_cap"] and
                  s["usage"]["elapsed_ms"]<=a["resource_cap"]["time_cap_ms"] for s in sessions),
              "OBSERVED_COMPARABLE_RESOURCE_ENVELOPE")
        check(isinstance(a.get("cycle_counters"),list) and len(a["cycle_counters"])==1 and type(a["cycle_counters"][0]) is int and a["cycle_counters"][0]==0 and observed_ref(a.get("cycle_receipt")),"OFF_NO_CYCLES")
        counters=b.get("cycle_counters");scores=b.get("best_scores")
        check(isinstance(counters,list) and 3<=len(counters)<=4 and
              all(type(x) is int for x in counters) and counters==list(range(len(counters))) and
              b.get("rca_cap")==3 and observed_ref(b.get("cycle_receipt")),"MONOTONIC_BOUNDED_AUTO")
        check(isinstance(scores,list) and isinstance(counters,list) and len(scores)==len(counters) and
              all(type(v) is int for v in scores) and scores==sorted(scores) and
              b.get("regression_rejected") is True and observed_ref(b.get("candidate_receipt")),
              "BEST_CANDIDATE_AND_REGRESSION")
        check(type(b.get("mandatory_remaining")) is int and b["mandatory_remaining"]==0 and b.get("convergence_observed") is True and
              b.get("final_acceptance_by_rca") is False and observed_ref(b.get("convergence_receipt")),
              "CONVERGENCE_AND_OWNER_ACCEPTANCE_BOUNDARY")
    check(type(record.get("p03_session_count")) is int and record["p03_session_count"]==0,"P03_STILL_NOT_RUN")
    return {"decision":"HOLD" if reasons else "READY_FOR_INDEPENDENT_HOST_REVIEW",
            "missing_or_unqualified":reasons,"p03_execution_authorized":False,
            "causal_claim_authorized":False,"assurance":"STRUCTURAL_METADATA_ONLY"}

if __name__=="__main__":
    with open(sys.argv[1]) as f:print(json.dumps(evaluate(json.load(f)),indent=2))
