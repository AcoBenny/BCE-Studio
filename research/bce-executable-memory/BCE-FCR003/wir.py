"""Strict, bounded WIR-0.1 reference evaluator. Python stdlib only.

No filesystem/network/teacher callbacks in the evaluator. Supported full finite
primitive subset is explicit; unsupported types/fields/ops fail closed.
"""
import json
import hashlib
import re

MAX_BYTES = 64 * 1024 * 1024
MAX_NODES = 128
MAX_TABLE = 2048
MAX_STEPS = 100000
LIMIT = 2**31 - 1
ID = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}\Z")
HEX = re.compile(r"[a-f0-9]{64}\Z")

class Reject(ValueError): pass

def need(ok, reason):
    if not ok: raise Reject(reason)

def integer(x): return type(x) is int and -LIMIT <= x <= LIMIT

def keys(x, fields):
    need(type(x) is dict and set(x) == set(fields), "FIELDS")

def ident(x): return type(x) is str and ID.fullmatch(x) is not None

def canonical(x):
    try:
        return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                          allow_nan=False).encode("ascii")
    except (ValueError, TypeError, RecursionError) as e:
        raise Reject("CANONICAL") from e

def digest(x): return hashlib.sha256(canonical(x)).hexdigest()

def parse(raw):
    need(type(raw) is bytes and len(raw) <= MAX_BYTES, "BYTES")
    def pairs(xs):
        d = {}
        for k, v in xs:
            need(k not in d, "DUPLICATE_KEY"); d[k] = v
        return d
    def forbidden(_): raise Reject("NONINTEGER_NUMBER")
    try:
        obj=json.loads(raw.decode("ascii"),object_pairs_hook=pairs,parse_float=forbidden,parse_constant=forbidden)
        need(canonical(obj)==raw,"NONCANONICAL")
        return obj
    except (UnicodeError, ValueError, RecursionError) as e:
        raise Reject(str(e)) from e

# Type syntax: "Bool", ["Int",lo,hi], ["Enum",id,[opaque ASCII identifiers]],
# ["Tuple",[T,...]], ["Vec",n,T], ["Word",Enum,max_len].
def typ(t, depth=0):
    need(depth <= 8,"TYPE_DEPTH")
    if t == "Bool": return
    need(type(t) is list and t and type(t[0]) is str,"TYPE")
    k=t[0]
    if k=="Int":
        need(len(t)==3 and integer(t[1]) and integer(t[2]) and t[1]<=t[2],"INT_TYPE")
    elif k=="Enum":
        need(len(t)==3 and ident(t[1]) and type(t[2]) is list and 0<len(t[2])<=256 and all(ident(v) for v in t[2]) and len(set(t[2]))==len(t[2]),"ENUM_TYPE")
    elif k=="Tuple":
        need(len(t)==2 and type(t[1]) is list and 0<len(t[1])<=32,"TUPLE_TYPE")
        for a in t[1]: typ(a,depth+1)
    elif k in ("Vec","Word"):
        need(len(t)==3,"SEQ_TYPE")
        if k=="Vec":
            need(integer(t[1]) and 0<=t[1]<=128,"VECTOR_BOUND"); typ(t[2],depth+1)
        else:
            need(type(t[1]) is list and t[1][0]=="Enum" and integer(t[2]) and 0<=t[2]<=128,"WORD_BOUND"); typ(t[1],depth+1)
    else: raise Reject("UNSUPPORTED_TYPE")

def val(t,v):
    if t=="Bool": return type(v) is bool
    if t[0]=="Int": return integer(v) and t[1]<=v<=t[2]
    if t[0]=="Enum": return type(v) is str and v in t[2]
    if t[0]=="Tuple": return type(v) is list and len(v)==len(t[1]) and all(val(a,b) for a,b in zip(t[1],v))
    if t[0]=="Vec": return type(v) is list and len(v)==t[1] and all(val(t[2],b) for b in v)
    if t[0]=="Word": return type(v) is list and len(v)<=t[2] and all(val(t[1],b) for b in v)
    return False

def finite(t):
    if t=="Bool": return [False,True]
    if t[0]=="Enum": return t[2]
    if t[0]=="Int" and t[2]-t[1]+1<=MAX_TABLE: return list(range(t[1],t[2]+1))
    raise Reject("LOOKUP_DOMAIN")

EXTRA={"input":{"name"},"literal":{"value"},"get":{"index"},"mod":{"k"},
       "lookup":{"table"},"call":{"target","revision"},"fold":{"target","revision","bound"}}
OPS=set(EXTRA)|{"eq","lt","le","not","and","or","xor","select","add","sub","mul","tuple"}
GUARD_OPS={"input","literal","eq","lt","le","not","and","or","xor","select","tuple","get"}

def _check_bundle(bundle):
    keys(bundle,{"schema","root","programs"})
    need(bundle["schema"]=="WIR-BUNDLE-0.1" and ident(bundle["root"]),"BUNDLE_SCHEMA")
    ps=bundle["programs"]
    need(type(ps) is dict and 0<len(ps)<=16 and bundle["root"] in ps and all(ident(k) for k in ps),"PROGRAMS")
    need(len(canonical(bundle))<=MAX_BYTES,"BUNDLE_SIZE")
    sigs={}; deps={}; hashes={i:digest(p) for i,p in ps.items()}
    for i,p in ps.items():
        keys(p,{"schema","signature","domain","guard_root","nodes","result_root","dependency_manifest"})
        need(p["schema"]=="WIR-0.1" and p["domain"]=={"kind":"typed_total"},"PROGRAM_SCHEMA")
        s=p["signature"]; keys(s,{"inputs","output"})
        need(type(s["inputs"]) is list and len(s["inputs"])<=8,"INPUTS")
        names={}
        for q in s["inputs"]:
            need(type(q) is list and len(q)==2 and ident(q[0]) and q[0] not in names,"INPUT_NAME")
            typ(q[1]); names[q[0]]=q[1]
        typ(s["output"]); sigs[i]=(names,s["output"])
        m=p["dependency_manifest"]; need(type(m) is list and len(m)<=16,"DEPENDENCIES")
        dep={}
        for d in m:
            keys(d,{"id","revision"})
            need(ident(d["id"]) and d["id"] in hashes and d["id"]!=i and d["id"] not in dep and d["revision"]==hashes[d["id"]],"STALE_DEPENDENCY")
            dep[d["id"]]=d["revision"]
        deps[i]=dep
    visiting=set(); done=set()
    def visit(i):
        need(i not in visiting,"CYCLE")
        if i in done:return
        visiting.add(i)
        for t in deps[i]: visit(t)
        visiting.remove(i);done.add(i)
    visit(bundle["root"]); need(done==set(ps),"UNREACHABLE_PROGRAM")
    total_nodes=total_tables=0
    for i,p in ps.items():
        names,out=sigs[i]; ns=p["nodes"]; used=set(); ts=[]
        need(type(ns) is list and 0<len(ns)<=MAX_NODES,"NODE_LIMIT")
        total_nodes+=len(ns)
        for idx,n in enumerate(ns):
            need(type(n) is dict and type(n.get("op")) is str and n["op"] in OPS,"OP")
            op=n["op"];keys(n,{"id","op","type","args"}|EXTRA.get(op,set()))
            need(type(n["id"]) is int and n["id"]==idx and type(n["args"]) is list and len(n["args"])<=32 and all(type(a) is int and 0<=a<idx for a in n["args"]),"TOPOLOGY")
            t=n["type"];typ(t); a=[ts[j] for j in n["args"]]
            def eqargs(x): need(a==x,"ARG_TYPES")
            if op=="input": need(not a and n["name"] in names and t==names[n["name"]],"INPUT_TYPE")
            elif op=="literal": need(not a and val(t,n["value"]),"LITERAL")
            elif op=="eq": need(len(a)==2 and a[0]==a[1] and t=="Bool","EQ")
            elif op in ("lt","le"):
                need(len(a)==2 and all(type(x) is list and x[0]=="Int" for x in a) and t=="Bool","COMPARE")
            elif op=="not": eqargs(["Bool"]); need(t=="Bool","NOT")
            elif op in ("and","or","xor"): eqargs(["Bool","Bool"]);need(t=="Bool","BOOL")
            elif op=="select": need(len(a)==3 and a[0]=="Bool" and a[1]==a[2]==t,"SELECT")
            elif op in ("add","sub","mul","mod"):
                need(len(a)==(1 if op=="mod" else 2) and all(type(x) is list and x[0]=="Int" for x in a) and type(t) is list and t[0]=="Int","ARITH")
                if op=="mod":
                    k=n["k"];need(integer(k) and k>0,"MOD"); lo,hi=0,k-1
                elif op=="add":lo,hi=a[0][1]+a[1][1],a[0][2]+a[1][2]
                elif op=="sub":lo,hi=a[0][1]-a[1][2],a[0][2]-a[1][1]
                else:
                    v=[x*y for x in a[0][1:] for y in a[1][1:]];lo,hi=min(v),max(v)
                need(t[1]<=lo<=hi<=t[2],"UNPROVEN_RANGE")
            elif op=="tuple":need(t==["Tuple",a],"TUPLE")
            elif op=="get":
                need(len(a)==1 and type(a[0]) is list and a[0][0] in ("Tuple","Vec") and type(n["index"]) is int,"GET")
                j=n["index"]; k=a[0]; bound=len(k[1]) if k[0]=="Tuple" else k[1]
                need(0<=j<bound and t==(k[1][j] if k[0]=="Tuple" else k[2]),"GET_INDEX")
            elif op=="lookup":
                # Canonical enumeration of scalar Bool/Int/Enum key product.
                from itertools import product
                need(1<=len(a)<=4 and type(n["table"]) is list,"TABLE")
                domains=[finite(x) for x in a]; count=1
                for d in domains: count*=len(d);need(count<=MAX_TABLE,"TABLE_LIMIT")
                total_tables+=count
                need(len(n["table"])==count,"TABLE_TOTAL")
                for row,key in zip(n["table"],product(*domains)):
                    need(type(row) is list and len(row)==2 and canonical(row[0])==canonical(list(key)) and val(t,row[1]),"TABLE_ROW")
            elif op in ("call","fold"):
                d=n["target"]; need(ident(d) and d in deps[i] and n["revision"]==deps[i][d],"CALL_BINDING");used.add(d)
                sig,res=sigs[d]; expected=list(sig.values())
                if op=="call":need(a==expected and t==res,"CALL_TYPE")
                else:
                    need(len(a)==2 and type(a[0]) is list and a[0][0]=="Word" and type(n["bound"]) is int and 0<=a[0][2]<=n["bound"]<=128 and expected==[a[1],a[0][1]] and res==a[1]==t,"FOLD_TYPE")
            ts.append(t)
        need(used==set(deps[i]),"UNUSED_DEPENDENCY")
        g,z=p["guard_root"],p["result_root"];need(type(g) is int and type(z) is int and 0<=g<len(ns) and 0<=z<len(ns) and ts[g]=="Bool" and ts[z]==out,"ROOTS")
        seen=set()
        def guard(j):
            if j in seen:return
            seen.add(j);need(ns[j]["op"] in GUARD_OPS,"GUARD_PARTIAL")
            for x in ns[j]["args"]:guard(x)
        guard(g)
    need(total_nodes<=MAX_NODES and total_tables<=MAX_TABLE,"BUNDLE_BUDGET")
    # Cap expanded static program size across invocation sites (fold bounded
    # dynamic steps separately by MAX_STEPS).
    def expanded(i):
        p=ps[i]; count=len(p["nodes"])
        for n in p["nodes"]:
            if n["op"] in ("fold","call"):
                count+=expanded(n["target"])
                need(count<=MAX_NODES,"EXPANDED_NODES")
        return count
    expanded(bundle["root"])
    return hashes

def check_bundle(bundle):
    try:
        return _check_bundle(bundle)
    except Reject:
        raise
    except (TypeError, KeyError, IndexError, AttributeError, RecursionError, ValueError) as e:
        raise Reject("MALFORMED_BUNDLE") from e

class Runner:
    def __init__(self,bundle):
        self.hashes=check_bundle(bundle)
        # Freeze caller-owned mutable data; execution sees only verified bytes.
        self.bundle=parse(canonical(bundle));self.steps=0
    def run(self,inputs):
        self.steps=0
        try:return {"status":"OK","value":self._eval(self.bundle["root"],inputs)}
        except Reject as e:return {"status":"ABSTAIN","reason":str(e)}
    def _eval(self,i,inputs):
        p=self.bundle["programs"][i]; expected=dict(p["signature"]["inputs"])
        need(type(inputs) is dict and set(inputs)==set(expected) and all(val(t,inputs[k]) for k,t in expected.items()),"INPUT_DOMAIN")
        ns=p["nodes"]; memo={}
        def ev(j):
            if j in memo:return memo[j]
            self.steps+=1;need(self.steps<=MAX_STEPS,"STEP_BUDGET")
            n=ns[j];o=n["op"];a=[ev(k) for k in n["args"]]
            if o=="input":v=inputs[n["name"]]
            elif o=="literal":v=n["value"]
            elif o=="eq":v=a[0]==a[1]
            elif o=="lt":v=a[0]<a[1]
            elif o=="le":v=a[0]<=a[1]
            elif o=="not":v=not a[0]
            elif o=="and":v=a[0] and a[1]
            elif o=="or":v=a[0] or a[1]
            elif o=="xor":v=a[0]!=a[1]
            elif o=="select":v=a[1] if a[0] else a[2]
            elif o=="add":v=a[0]+a[1]
            elif o=="sub":v=a[0]-a[1]
            elif o=="mul":v=a[0]*a[1]
            elif o=="mod":v=a[0]%n["k"]
            elif o=="tuple":v=a
            elif o=="get":v=a[0][n["index"]]
            elif o=="lookup":
                v=next((x for k,x in n["table"] if k==a),None)
                need(v is not None,"LOOKUP")
            elif o in ("call","fold"):
                d=n["target"];names=[r[0] for r in self.bundle["programs"][d]["signature"]["inputs"]]
                if o=="call":v=self._eval(d,dict(zip(names,a)))
                else:
                    word,v=a;need(len(word)<=n["bound"],"FOLD_BOUND")
                    for token in word:v=self._eval(d,dict(zip(names,[v,token])))
            else:raise Reject("OP")
            need(val(n["type"],v),"RESULT_TYPE");memo[j]=v;return v
        need(ev(p["guard_root"]) is True,"GUARD_FALSE")
        return ev(p["result_root"])
