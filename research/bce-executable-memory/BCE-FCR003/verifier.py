"""Separate author implementation of an exact certificate checker.

Does not import compiler, WIR evaluator, generator or their helpers. Its scope is
the emitted finite transition bundles. This is not an independent reviewer.
"""
import hashlib
import itertools
import json
from collections import deque

class Invalid(ValueError): pass
def require(x,msg):
    if not x:raise Invalid(msg)
def data(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(x):return hashlib.sha256(data(x)).hexdigest()

def one(n,i):return [int(k==i) for k in range(n)]
def affine(M,b,x):return [sum(c*v for c,v in zip(row,x,strict=True))+offset for row,offset in zip(M,b,strict=True)]
def idx(v):
    require(len(v)==8 and all(type(a) is int and a in (0,1) for a in v) and sum(v)==1,"SOURCE_NOT_ONEHOT")
    return v.index(1)
def source_step(s,q,a):
    h=[max(0,k) for k in affine(s["gate_weights"],s["gate_bias"],one(8,q)+one(4,a))]
    return idx(affine(s["transition_weights"],s["transition_bias"],h))
def source_output(s,q):return s["outputs"][idx(affine(s["output_weights"],s["output_bias"],one(8,q)))]
def eval_word(T,O,initial,ids):
    for j in ids:initial=T[initial][j]
    return O[initial]

def independent_eval(programs,name,args,depth=0):
    require(depth<=2,"DEPTH")
    p=programs[name]; ns=p["nodes"]; ins=p["signature"]["inputs"]; require(len(ins)==len(args) and len(ns)<=128,"SIGNATURE")
    values=dict(zip([x[0] for x in ins],args))
    # Reference evaluator uses recursion over DAG instead of Runner's
    # mutable state and uses independent strict operator field checks.
    cache={}
    meta={"literal":{"value"},"input":{"name"},"mod":{"k"},"get":{"index"},
          "lookup":{"table"},"fold":{"target","revision","bound"}}
    def v(j):
        require(type(j) is int and 0<=j<len(ns),"NODE_INDEX")
        if j in cache:return cache[j]
        n=ns[j];o=n["op"];require(n["id"]==j and all(type(k) is int and 0<=k<j for k in n["args"]),"DAG")
        require(set(n)=={"id","op","type","args"}|meta.get(o,set()),"NODE_FIELDS")
        a=[v(k) for k in n["args"]]
        if o=="literal":x=n["value"]
        elif o=="input":x=values[n["name"]]
        elif o=="le":x=a[0]<=a[1]
        elif o=="and":x=bool(a[0]&a[1])
        elif o=="xor":x=bool(a[0]^a[1])
        elif o=="select":x=a[1] if a[0] else a[2]
        elif o=="add":x=sum(a)
        elif o=="get":x=a[0][n["index"]]
        elif o=="mod":x=a[0] % n["k"]
        elif o=="lookup":
            matches=[r[1] for r in n["table"] if data(r[0])==data(a)]
            require(len(matches)==1,"LOOKUP_MATCH");x=matches[0]
        elif o=="fold":
            word,x=a; require(n["bound"]==5 and len(word)<=5 and n["target"]=="transition" and n["revision"]==sha(programs["transition"]),"FOLD_BIND")
            for token in word:x=independent_eval(programs,"transition",[x,token],depth+1)
        else:raise Invalid("UNSUPPORTED_REFERENCE_OP")
        cache[j]=x;return x
    require(v(p["guard_root"]) is True,"REFERENCE_GUARD")
    return v(p["result_root"])

def prove_bundle(s,report,cname,c):
    b=c["bundle"]; require(c["sha256"]==sha(b) and c["bytes"]==len(data(b)),"ARTIFACT_SHA")
    require(b["schema"]=="WIR-BUNDLE-0.1" and b["root"]=="main" and set(b["programs"])=={"main","transition"},"BUNDLE_SCOPE")
    ps=b["programs"];m=ps["main"];tr=ps["transition"]
    at=["Enum","Symbol",s["alphabet"]];ot=["Enum","Output",s["outputs"]]
    require(m["signature"]=={"inputs":[["word",["Word",at,5]]],"output":ot}
            and tr["signature"]=={"inputs":[["state",["Int",0,7]],["symbol",at]],"output":["Int",0,7]},"SIG")
    require(m["dependency_manifest"]==[{"id":"transition","revision":sha(tr)}] and tr["dependency_manifest"]==[],"DEP_BIND")
    for p in (m,tr):
        require(set(p)=={"schema","signature","domain","guard_root","nodes","result_root","dependency_manifest"} and p["schema"]=="WIR-0.1" and p["domain"]=={"kind":"typed_total"},"PROGRAM_SCOPE")
    require(len(m["nodes"])+len(tr["nodes"])<=128,"NODES")
    # Prove root is the exact bounded transducer skeleton, not a bypassed
    # or word-level lookup purporting to reuse its transition.
    mn=m["nodes"];require(len(mn)==5 and m["guard_root"]==0 and m["result_root"]==4,"ROOT_SHAPE")
    coords=list(range(8)) if cname=="table" else report["coordinates"]
    require(type(coords) is list and sorted(coords)==list(range(8)),"COORDINATES")
    require(c["origin"]==("WEIGHT_DERIVED_LOOKUP" if cname=="table" else "WEIGHT_DERIVED_STRUCTURAL"),"ORIGIN_CLASS")
    require(mn[0]=={"id":0,"op":"literal","type":"Bool","args":[],"value":True} and
            mn[1]=={"id":1,"op":"input","type":["Word",at,5],"args":[],"name":"word"} and
            mn[2]=={"id":2,"op":"literal","type":["Int",0,7],"args":[],"value":coords[s["initial"]]} and
            mn[3]=={"id":3,"op":"fold","type":["Int",0,7],"args":[1,2],"target":"transition","revision":sha(tr),"bound":5},"ROOT_TRANSITION")
    omap=[None]*8
    for q in range(8):omap[coords[q]]=source_output(s,q)
    require(mn[4]=={"id":4,"op":"lookup","type":ot,"args":[3],"table":[[[i],o] for i,o in enumerate(omap)]},"ROOT_OUTPUT")
    # Explicit all-state transition correspondence and product-reachability.
    for q in range(8):
        for j,a in enumerate(s["alphabet"]):
            observed=independent_eval(ps,"transition",[coords[q],a])
            require(type(observed) is int and observed==coords[source_step(s,q,j)],"TRANSITION_MISMATCH")
    q0=s["initial"];queue=deque([(q0,coords[q0])]);seen=set()
    while queue:
        q,p=queue.popleft()
        if (q,p) in seen:continue
        seen.add((q,p));require(omap[p]==source_output(s,q),"PRODUCT_OUTPUT")
        for j,a in enumerate(s["alphabet"]):
            queue.append((source_step(s,q,j),independent_eval(ps,"transition",[p,a])))
    return len(seen),omap

def check(s,report,oracle):
    """Referee-side only: oracle not accessible to extractor. Return explicit failure."""
    try:
        require(report["schema"]=="FCR003-EXTRACTION-1" and report["source_sha256"]==sha(s),"SOURCE_BINDING")
        require(report["source_graph"]=="SINT-1" and report["source_observation_queries"]==0,"ORIGIN_METADATA")
        T=[[source_step(s,q,j) for j in range(4)] for q in range(8)]
        O=[source_output(s,q) for q in range(8)]
        require(report["initial"]==s["initial"] and report["output_map"]==O and report["transition_sha256"]==sha(T),"DERIVATION")
        rows=report["rows"];require(len(rows)==32,"ROWS")
        used=set(); dead=set(report["dead_rows"]);require(len(dead)==len(report["dead_rows"]),"DEAD_DUP")
        for k,r in enumerate(rows):
            i,j=divmod(k,4);ids=r["gate_rows"]
            require(r["state"]==i and r["symbol"]==j and type(ids) is list and ids and len(set(ids))==len(ids),"ROW_ID")
            for z in ids:
                require(type(z) is int and 0<=z<len(s["gate_weights"]) and z not in used and z not in dead,"ROW_INDEX")
                expected=one(8,i)+one(4,j)
                require(s["gate_weights"][z]==expected and s["gate_bias"][z]==-1,"ROW_SUPPORT");used.add(z)
            vec=[b+sum(row[z] for z in ids) for row,b in zip(s["transition_weights"],s["transition_bias"],strict=True)]
            require(r["derived"]==vec==one(8,T[i][j]),"ROW_DERIVATION")
        require(used|dead==set(range(len(s["gate_weights"]))) and all(type(z) is int and all(row[z]==0 for row in s["transition_weights"]) for z in dead),"DEAD_PROOF")
        require(s["alphabet"]==oracle["alphabet"] and s["outputs"]==oracle["outputs"],"ORACLE_INTERFACE")
        # Independent oracle's public output names align state identities.
        require(len(set(O))==8 and len(set(oracle["output_map"]))==8,"ORACLE_STATE")
        translated=[oracle["output_map"].index(o) for o in O]
        require(translated[s["initial"]]==oracle["initial"],"ORACLE_INITIAL")
        for q,j in itertools.product(range(8),range(4)):
            require(translated[T[q][j]]==oracle["transition"][translated[q]][j],"ORACLE_TRANSITION")
        require(set(report["candidates"]) in ({"table"},{"table","structural"}),"CANDIDATE_SET")
        result={}
        for name,c in report["candidates"].items():
            reachable,_=prove_bundle(s,report,name,c)
            n=h=source_ok=truth=0; raw=[]
            for length in range(6):
                for w in itertools.product(range(4),repeat=length):
                    a=[s["alphabet"][j] for j in w]
                    orig=eval_word(T,O,s["initial"],w)
                    gold=eval_word(oracle["transition"],oracle["output_map"],oracle["initial"],w)
                    pred=independent_eval(c["bundle"]["programs"],"main",[a])
                    n+=1;source_ok+=orig==gold;truth+=pred==gold;h+=length>=4 and pred==orig==gold
                    raw.append([a,orig,gold,pred])
            require(n==1365 and source_ok==1365 and truth==1365 and h==1280 and reachable==8,"EXHAUSTIVE")
            result[name]={"transition":{"passed":32,"total":32},"outputs":{"passed":8,"total":8},
                          "reachable_product_pairs":reachable,"source_competence":{"passed":source_ok,"total":n},
                          "exhaustive":{"passed":truth,"total":n},"heldout_length4_5":{"passed":h,"total":1280},
                          "rows_sha256":sha(raw),"rows":raw,"bytes":c["bytes"]}
        return {"status":"AUTHOR_PUBLIC_FIXTURE_PASS","source_sha256":sha(s),"candidates":result,
                "independent_implementation":True,"independent_review":False,"blind":False}
    except (Invalid,KeyError,IndexError,TypeError,ValueError,RecursionError) as e:
        return {"status":"REJECT","reason":str(e),"independent_review":False,"blind":False}
