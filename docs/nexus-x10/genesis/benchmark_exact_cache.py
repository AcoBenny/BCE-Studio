"""Fixed G05 hosted scalar corpus; paired alternation, no artificial compute."""
from collections import Counter
import hashlib
import json
from statistics import median
import tempfile
from time import perf_counter_ns

from bounded_registry import Registry
from exact_cache import ExactCache, direct, UNIQUE_TAX_LIMIT, REPEAT_SPEEDUP_MIN
import exact_cell as c

TRIALS=5
N=48
PHASES=("cold","warm_session","warm_reopen")
WORKLOADS=("repeat","unique","shift")

def h(s):return hashlib.sha256(s.encode("ascii")).hexdigest()
OWNER=h("benchmark-owner")
SNAP=h("benchmark-snapshot")
SOURCE=h("benchmark-source")
DEF={"schema":c.SCHEMA,"scope":c.SCOPE,"kind":"PURE","domain":"I64_CHECKED_V1",
     "op":"i64.add","device":"CPU","revision_sha256":h("revision"),
     "code_sha256":h("code"),"abi_sha256":h("abi"),"runtime_sha256":h("runtime"),
     "policy_sha256":h("policy"),"inputs":[{"type":"I64","shape":[]}]*2,
     "output":{"type":"I64","shape":[]},"parameters":{}}

def request(reg,a,b):
    vals=[{"type":"I64","value":a},{"type":"I64","value":b}]
    inv={"schema":c.CALL_SCHEMA,"scope":c.SCOPE,"definition_sha256":c.definition_id(DEF),
         "owner_sha256":OWNER,"snapshot_sha256":reg.snapshot(),
         "inputs":[{"type":v["type"],"value_sha256":c.value_id(v)} for v in vals],
         "dependencies":[reg.dependency("VALUE",SOURCE)],"effects":[],"opaque_binding":None}
    return DEF,inv,vals

def corpus(workload,phase,i):
    if workload=="repeat":
        return i%4,7,None
    if workload=="unique":
        return phase*N+i,7,None
    epoch=phase*3+i//16
    return epoch*10+i%4,7,("epoch-"+str(epoch) if i%16==0 else None)

def arm(workload,probe):
    """Cold includes open/create/setup. Warm session keeps RAM. Warm reopen
    includes close/open/audit and final close. Request/authority, keys, IO,
    admission, invalidation and receipt extraction included in all timed loops.
    Metric sampling and temp-dir lifecycle outside measured wall interval.
    """
    with tempfile.TemporaryDirectory() as t:
        r=None;cache=None;rows=[]
        try:
            for phase,name in enumerate(PHASES):
                t0=perf_counter_ns()
                if phase==0:
                    r=Registry(t,OWNER,initial_snapshot=SNAP)
                    r.register_definition(DEF)
                    r.set_source("VALUE",SOURCE,h("initial"))
                    if probe:cache=ExactCache(r,probe=True)
                elif phase==2:
                    r.close()
                    r=Registry(t,OWNER)
                    if probe:cache=ExactCache(r,probe=True)
                paths=Counter();answers=[]
                for i in range(N):
                    a,b,change=corpus(workload,phase,i)
                    if change is not None:
                        if probe:cache.set_source("VALUE",SOURCE,h(change))
                        else:r.set_source("VALUE",SOURCE,h(change))
                    req=request(r,a,b)
                    out=cache.execute(*req) if probe else direct(r,*req)
                    receipt=out.receipt
                    typed=(receipt["status"],receipt["reason"],receipt["value"]["type"],receipt["value"]["value"])
                    # Independent arithmetic and exact status/type check on EVERY output.
                    if typed!=("EXACT","REFERENCE_EVALUATED","I64",a+b):
                        raise AssertionError((workload,phase,i,typed,a+b))
                    if receipt["invocation_sha256"]!=c.invocation_id(req[0],req[1]):
                        raise AssertionError("request receipt identity mismatch")
                    answers.append(typed)
                    paths[out.path]+=1
                elapsed=perf_counter_ns()-t0
                state=r.storage_state()
                memory=cache.state() if probe else {"ram_entries":0,"history_entries":0,"accounted_python_bytes":0,"accounted_high_water_bytes":0}
                if phase==2:
                    t0=perf_counter_ns()
                    r.close()
                    elapsed+=perf_counter_ns()-t0
                rows.append({"phase":name,"wall_ns":elapsed,"outputs":len(answers),
                    "typed_output_sha256":hashlib.sha256(json.dumps(answers,separators=(",",":")).encode("ascii")).hexdigest(),
                    "paths":dict(paths),"storage":{k:state[k] for k in ("records","logical_bytes","pages","disk_bytes")},
                    "memory":{k:memory[k] for k in ("history_entries","ram_entries","accounted_python_bytes","accounted_high_water_bytes")}})
            return rows
        finally:
            if r is not None:r.close()

def main():
    all_trials=[]
    for workload in WORKLOADS:
        for i in range(TRIALS):
            order=("direct","cache") if i%2==0 else ("cache","direct")
            arms={}
            for mode in order:arms[mode]=arm(workload,mode=="cache")
            for d,p in zip(arms["direct"],arms["cache"]):
                if d["typed_output_sha256"]!=p["typed_output_sha256"] or d["outputs"]!=N or p["outputs"]!=N:
                    raise AssertionError("paired parity")
                if workload=="unique" and any(k not in ("DIRECT_PROBATION",) for k in p["paths"]):
                    raise AssertionError("one-hit pollution")
                if workload=="unique" and p["storage"]["records"]!=d["storage"]["records"]:
                    raise AssertionError("unique durable pollution")
                if workload=="repeat" and p["phase"]=="warm_session" and p["paths"]!={"RAM_HIT":N}:
                    raise AssertionError("expected warm RAM hits")
            row={"workload":workload,"trial":i,"order":order,**arms}
            all_trials.append(row)
            print("G05_BENCH_TRIAL="+json.dumps(row,separators=(",",":"),sort_keys=True),flush=True)
    stats=[]
    for workload in WORKLOADS:
        group=[r for r in all_trials if r["workload"]==workload]
        for j,phase in enumerate(PHASES):
            d=[r["direct"][j]["wall_ns"] for r in group];p=[r["cache"][j]["wall_ns"] for r in group]
            stats.append({"workload":workload,"phase":phase,"direct_median_ms":median(d)/1e6,
                          "cache_median_ms":median(p)/1e6,
                          "paired_cache_over_direct_median":median(y/x for x,y in zip(d,p)),
                          "paired_direct_over_cache_median":median(x/y for x,y in zip(d,p))})
    unique_ok=all(x["paired_cache_over_direct_median"]<=UNIQUE_TAX_LIMIT for x in stats if x["workload"]=="unique")
    repeat_ok=all(x["paired_direct_over_cache_median"]>=REPEAT_SPEEDUP_MIN for x in stats if x["workload"]=="repeat")
    summary={"trials_per_workload":TRIALS,"outputs_per_phase_per_arm":N,"paired_outputs":len(WORKLOADS)*TRIALS*len(PHASES)*N,
             "outputs_all_arms":2*len(WORKLOADS)*TRIALS*len(PHASES)*N,"parity":"PASS","stats":stats,
             "unique_tax_limit":UNIQUE_TAX_LIMIT,"repeat_speedup_min":REPEAT_SPEEDUP_MIN,
             "unique_gate":unique_ok,"repeat_gate":repeat_ok,"default":"DISABLED",
             "decision":"REVIEW_ONLY" if unique_ok and repeat_ok else "DISABLED_NO_PROMOTION",
             "benchmark_scope":"synthetic checked I64 add, hosted only, no 10x or physical claim"}
    print("G05_BENCH_SUMMARY="+json.dumps(summary,separators=(",",":"),sort_keys=True),flush=True)

if __name__=="__main__":main()
