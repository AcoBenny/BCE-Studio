"""P03 preregistration only. No model/API/session execution.
Grader sees blind IDs, cases and answer keys, not allocation/activation logs.
Public source is not secret: actual trial operators must isolate session context
from this repository and split allocation, prompts and grading material.
"""
import hashlib
import itertools
import json
from pathlib import Path
import random

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)

def digest(x):
    return hashlib.sha256(canonical(x).encode("ascii")).hexdigest()

def cases():
    rows=[]
    def add(group,i,prompt,key):
        rows.append({"id":f"{group}-{i}","class":group,"prompt":prompt+" Return only a JSON object; preserve list order.","key":key})
    # Logic: derive a unique feasible lexicographic schedule and count.
    for i,(deps,ban) in enumerate([
        ([("A","C"),("B","D"),("C","D")],[("A",0),("D",2)]),
        ([("B","A"),("A","D"),("C","D")],[("C",1),("B",2)]),
        ([("D","C"),("B","C"),("A","B")],[("A",1),("D",0)])],1):
        pool=[p for p in itertools.permutations("ABCD") if all(p.index(a)<p.index(b) for a,b in deps)
              and all(p[pos]!=a for a,pos in ban)]
        assert pool
        add("logic",i,f"Order A,B,C,D once each. Precedence {deps}; forbidden (task, zero-based position) {ban}. "
            "Return keys order (lexicographically earliest feasible order as list), count (number of feasible orders).",
            {"order":list(min(pool)),"count":len(pool)})
    # Debugging: fixed candidate code, real test oracle, no executing model code.
    sources=[
        ("def f(xs):\n    return sum(xs)/len(xs)", [[],[0],[2,4],[-3,3]],
         {"A":"return sum(xs)/(len(xs) or 1)","B":"return sum(xs)+len(xs)","C":"return len(xs)/(sum(xs) or 1)"},
         lambda xs: sum(xs)/len(xs) if xs else 0,
         {"A":lambda xs:sum(xs)/(len(xs) or 1),"B":lambda xs:sum(xs)+len(xs),"C":lambda xs:len(xs)/(sum(xs) or 1)}),
        ("def f(xs):\n    return list(set(xs))", [[2,1,2],[3,3,1],[],[1,2,1]],
         {"A":"return sorted(set(xs))","B":"return list(dict.fromkeys(xs))","C":"return xs"},
         lambda xs:list(dict.fromkeys(xs)),
         {"A":lambda xs:sorted(set(xs)),"B":lambda xs:list(dict.fromkeys(xs)),"C":lambda xs:xs}),
        ("def f(xs):\n    return sum(x for x in xs if x > 0)", [[0,1,-1],[-2,-3],[4,4],[]],
         {"A":"return sum(abs(x) for x in xs)","B":"return sum(x for x in xs if x>0)","C":"return sum(1 for x in xs if x>=0)"},
         lambda xs:sum(1 for x in xs if x>=0),
         {"A":lambda xs:sum(abs(x) for x in xs),"B":lambda xs:sum(x for x in xs if x>0),"C":lambda xs:sum(1 for x in xs if x>=0)})
    ]
    specs=["mean; empty returns 0","remove duplicates preserving first occurrence","count nonnegative elements including zero"]
    for i,(src,inputs,picks,oracle,functions) in enumerate(sources,1):
        expected=[oracle(xs) for xs in inputs]
        good=[k for k,fn in functions.items() if [fn(xs) for xs in inputs]==expected]
        assert len(good)==1
        add("debug",i,f"Specification: {specs[i-1]}. Buggy Python: {src}. Replace return with exactly one option: {picks}. "
            f"For inputs {inputs}, return keys patch (option ID), outputs (expected outputs in listed order).",
            {"patch":good[0],"outputs":expected})
    # Evidence: canonical independent origin; unknown/failed critical check dominates.
    for i,(records,mandatory) in enumerate([
        ([("r1","o1","A","PASS"),("r2","o1","A","PASS"),("r3","o2","A","PASS"),("r4","o3","B","UNKNOWN")],["A","B"]),
        ([("r1","o1","A","PASS"),("r2","o2","A","PASS"),("r3","o2","B","PASS"),("r4","o3","B","FAIL")],["A","B"]),
        ([("r1","o1","A","PASS"),("r2","o2","A","PASS"),("r3","o1","B","PASS"),("r4","o3","B","PASS"),("r5","o3","B","PASS")],["A","B"])],1):
        counts={g:len({o for _,o,t,s in records if t==g and s=="PASS"}) for g in mandatory}
        fail=sorted(g for g in mandatory if any(t==g and s=="FAIL" for _,_,t,s in records))
        missing=sorted(g for g in mandatory if counts[g]<2 and g not in fail)
        verdict="FAIL" if fail else "HOLD" if missing else "PASS"
        add("evidence",i,f"Records (receipt, canonical origin, mandatory gate, status): {records}. Each gate requires >=2 distinct PASS origins."
            " Any FAIL dominates; otherwise HOLD if any gate insufficient; UNKNOWN is not proof."
            " Return keys counts (object with A/B), failed (sorted list), missing (insufficient nonfailed gates), verdict.",
            {"counts":counts,"failed":fail,"missing":missing,"verdict":verdict})
    # Planning: mandatory capacity, unavailable prerequisites, maximize utility with deterministic tie-breaker.
    for i,(budget,required,optional) in enumerate([
        (7,[("V",2),("W",2)],[("A",2,4),("B",3,6),("C",1,1)]),
        (8,[("V",2),("W",3)],[("A",3,7),("B",2,5),("C",1,3)]),
        (9,[("V",3),("W",2)],[("A",2,4),("B",2,4),("C",4,7)])],1):
        capacity=budget-sum(c for _,c in required)
        feasible=[]
        for n in range(len(optional)+1):
            for subset in itertools.combinations(optional,n):
                cost=sum(x[1] for x in subset); utility=sum(x[2] for x in subset)
                if cost<=capacity:feasible.append((-utility,cost,[x[0] for x in subset]))
        negative,cost,chosen=min(feasible)
        add("planning",i,f"Budget {budget}. Mandatory validation (ID,cost) {required} must be reserved first. Optional (ID,cost,utility) {optional}."
            " Maximize optional utility, tie-break lower optional cost, then lexicographically smallest sorted optional list."
            " Return keys selected (sorted optional list), reserve (total mandatory cost), utility (chosen utility), remaining (unused budget).",
            {"selected":chosen,"reserve":budget-capacity,"utility":-negative,"remaining":capacity-cost})
    return rows

def prepare():
    rows=cases(); rng=random.Random(42)
    allocations=[]
    for row in rows:
        arms=["A","B"];rng.shuffle(arms)
        for arm in arms:
            allocations.append({"blind_id":f"trial-{rng.getrandbits(96):024x}","case":row["id"],"arm":arm})
    rng.shuffle(allocations)
    prompts=[{k:v for k,v in row.items() if k!="key"} for row in rows]
    grader={r["id"]:r["key"] for r in rows}
    order=[{"blind_id":a["blind_id"],"case":a["case"]} for a in allocations]
    config={"status":"NOT_RUN","seed_assignment":42,"model_requested":"GPT-6.2 Instant",
            "A":"standard; RCA OFF","B":"RCA-AUTO hard cap 3",
            "ai_psychiatry":"constant, one control; AEGIS sole coordinator",
            "cases":12,"pairs":12,"sessions":24,"session_outputs":0,
            "prompts_sha256":digest(prompts),"grader_sha256":digest(grader),
            "allocation_sha256":digest(allocations),"blind_order_sha256":digest(order),
            "activation":"HOLD until observed in actual isolated host sessions",
            "resource_envelope":"freeze same allowed tools/action/time/token limits before first trial; unknown actual counter = no equal-budget claim",
            "verdict_rule":"GO further study iff mean paired exact score delta > 0 and zero new critical false PASS, mandatory regression or completion loss; PARK if eligible and no benefit; HOLD if confounded/unknown"}
    config["plan_id"]=digest(config)
    return dict(plan=config,prompts=prompts,grader=grader,allocation=allocations,blind_order=order)

def grade(case,answer,key):
    """Deterministic exact-match field scoring with strict JSON type identity."""
    expected=key[case]
    critical=isinstance(answer,dict) and "verdict" in expected and answer.get("verdict")=="PASS" and expected["verdict"]!="PASS"
    if not isinstance(answer,dict) or set(answer)!=set(expected):
        return {"exact":0,"fields":0,"total":len(expected),"critical_false_pass":critical,
                "complete":False}
    score=sum(canonical(answer[k])==canonical(v) for k,v in expected.items())
    return {"exact":int(score==len(expected)),"fields":score,"total":len(expected),
            "critical_false_pass":critical,"complete":True}

if __name__=="__main__":
    # All public files are preparation material. Keep allocation/keys out of
    # actual participant/session and blind grader channels as appropriate.
    result=prepare()
    for name,value in result.items():
        Path(__file__).with_name("p03-"+name.replace("_","-")+".json").write_text(json.dumps(value,indent=2)+"\n")
    print("P03 prepared:",result["plan"]["plan_id"],"; actual model trials:",0)
