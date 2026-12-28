"""G06 paired comparison against original FCR015 goal route; synthetic authoring only."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import tempfile
from time import perf_counter_ns

import carrier_demand as g
import arena_fcr as fcr
from test_carrier_demand import create, snapshot, direct_body, demand, semantic

TRIALS=3
CASES=(("all_producers","ready",1000,"normal","OK",3),
       ("unknown","missing",1000,"normal","UNKNOWN",None),
       ("source_conflict","contradiction",1000,"normal","CONFLICT",None),
       ("alternative_conflict","ready",1000,"conflict","CONFLICT",None),
       ("budget_hold","ready",1,"normal","HOLD",None))

def digest(x):
    return sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")).hexdigest()

def run_arm(w,ref,mode):
    rows=[];receipts=[]
    t0=perf_counter_ns()
    scope=fcr.session(w,False) if mode=="direct" else g.session(w)
    with scope as a:
        for name,fact,budget,variant,status,value in CASES:
            start=perf_counter_ns()
            if mode=="direct":out=a.call("goal",direct_body(ref,fact,budget,variant))
            else:out=a.execute(demand(ref,fact,budget,variant))["original"]
            wall=perf_counter_ns()-start
            r=out["result"]
            if r["status"]!=status or (r.get("value")!=value if status=="OK" else "value" in r):
                raise AssertionError((name,r))
            if out["before"]!=ref or out["second_brain"]!=ref:
                raise AssertionError("revision changed")
            normalized=semantic(out)
            rows.append({"case":name,"status":status,"value":value,"wall_ns":wall,
                         "semantic_sha256":digest(normalized),"original_solver_elapsed_ns":r.get("elapsed_ns"),
                         "original_work":r.get("work"),"original_metrics":r.get("metrics")})
            receipts.append(out)
    return {"wall_ns":perf_counter_ns()-t0,"cases":rows},receipts

def main():
    all_trials=[];sample=None
    with tempfile.TemporaryDirectory() as t:
        w=Path(t)/"workspace";ref=create(w);(w/"cognitive-memory.db").write_bytes(b"untouched C3 sentinel")
        before=snapshot(w)
        for i in range(TRIALS):
            order=("direct","adapter") if i%2==0 else ("adapter","direct")
            arms={};receipts={}
            for mode in order:
                arms[mode],receipts[mode]=run_arm(w,ref,mode)
                if snapshot(w)!=before:raise AssertionError("workspace bytes changed")
            for a,b in zip(receipts["direct"],receipts["adapter"]):
                if semantic(a)!=semantic(b):raise AssertionError("original route semantic mismatch")
            row={"trial":i,"order":order,"snapshot_sha256":digest(before),**arms}
            all_trials.append(row)
            print("G06_BENCH_TRIAL="+json.dumps(row,separators=(",",":"),sort_keys=True),flush=True)
            if sample is None:sample=receipts
        print("G06_SAMPLE_RECEIPTS="+json.dumps(sample,separators=(",",":"),sort_keys=True),flush=True)
    summary={"trials":TRIALS,"cases_per_trial":len(CASES),"paired_receipts":TRIALS*len(CASES),
             "actual_receipts":2*TRIALS*len(CASES),"semantic_parity":"PASS","snapshot_unchanged":True,
             "direct_median_ms":median(x["direct"]["wall_ns"] for x in all_trials)/1e6,
             "adapter_median_ms":median(x["adapter"]["wall_ns"] for x in all_trials)/1e6,
             "paired_adapter_over_direct_median":median(x["adapter"]["wall_ns"]/x["direct"]["wall_ns"] for x in all_trials),
             "scope":"original FCR015 source worker, one finite state8 authoring family; no cache, neural or 10x claim"}
    print("G06_BENCH_SUMMARY="+json.dumps(summary,separators=(",",":"),sort_keys=True),flush=True)

if __name__=="__main__":main()
