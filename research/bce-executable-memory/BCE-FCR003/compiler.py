"""Weight-only exact lifting; no imports from custodian, verifier or model.
Source SINT-1 is a declared exact integer recurrent graph, not an LLM.
"""
from itertools import combinations, product
import wir

Q=8; A=4; LIMIT_ROWS=128

def source_shape(s):
    wir.keys(s,{"schema","alphabet","outputs","initial","gate_weights","gate_bias",
                "transition_weights","transition_bias","output_weights","output_bias"})
    wir.need(s["schema"]=="SINT-1","SOURCE_SCHEMA")
    for k,n in [("alphabet",A),("outputs",Q)]:
        v=s[k];wir.need(type(v) is list and len(v)==n and all(wir.ident(x) for x in v) and len(set(v))==n,"SOURCE_ENUM")
    wir.need(type(s["initial"]) is int and 0<=s["initial"]<Q,"INITIAL")
    g=s["gate_weights"];wir.need(type(g) is list and 32<=len(g)<=LIMIT_ROWS,"ROW_LIMIT");m=len(g)
    def vector(v,n):
        wir.need(type(v) is list and len(v)==n and all(wir.integer(x) and abs(x)<=1024 for x in v),"TENSOR_VECTOR")
    def matrix(v,r,c):
        wir.need(type(v) is list and len(v)==r,"TENSOR_MATRIX")
        for row in v:vector(row,c)
    matrix(g,m,Q+A);vector(s["gate_bias"],m)
    matrix(s["transition_weights"],Q,m);vector(s["transition_bias"],Q)
    matrix(s["output_weights"],Q,Q);vector(s["output_bias"],Q)

def onehot_index(v):
    wir.need(all(x in (0,1) for x in v) and sum(v)==1,"NON_ONEHOT")
    return v.index(1)

class Build:
    def __init__(self,inputs,out):
        self.p={"schema":"WIR-0.1","signature":{"inputs":inputs,"output":out},"domain":{"kind":"typed_total"},
                "guard_root":0,"nodes":[],"result_root":None,"dependency_manifest":[]}
        self.n("literal","Bool",value=True)
    def n(self,op,t,args=(),**extra):
        i=len(self.p["nodes"]);self.p["nodes"].append(dict(id=i,op=op,type=t,args=list(args),**extra));return i
    def finish(self,z):self.p["result_root"]=z;return self.p

def make_bundle(s,T,output,coords=None,affine=None):
    it=["Int",0,7];st=it;at=["Enum","Symbol",s["alphabet"]];ot=["Enum","Output",s["outputs"]]
    b=Build([["state",st],["symbol",at]],st);q=b.n("input",st,name="state");x=b.n("input",at,name="symbol")
    if coords is None:
        z=b.n("lookup",st,[q,x],table=[[[i,a],T[i][j]] for i in range(Q) for j,a in enumerate(s["alphabet"])])
        initial=s["initial"];omap=output
    else:
        inv={c:i for i,c in enumerate(coords)};initial=coords[s["initial"]];omap=[output[inv[c]] for c in range(Q)]
        # 12 booleans per action: 3 rows of a 3x3 matrix + three offsets.
        bt=["Tuple",["Bool"]*12]
        coeff=b.n("lookup",bt,[x],table=[[[a],v] for a,v in zip(s["alphabet"],affine)])
        bits=[]
        for k in range(3):
            if k<2:
                m=b.n("mod",["Int",0,(2**(k+1))-1],[q],k=2**(k+1))
                l=b.n("literal",["Int",0,(2**(k+1))-1],value=2**k)
            else:m=q;l=b.n("literal",it,value=4)
            bits.append(b.n("le","Bool",[l,m]))
        packed=[]
        for r in range(3):
            v=b.n("get","Bool",[coeff],index=9+r)
            for k in range(3):
                c=b.n("get","Bool",[coeff],index=3*r+k)
                y=b.n("and","Bool",[c,bits[k]])
                v=b.n("xor","Bool",[v,y])
            t=["Int",0,2**r];yes=b.n("literal",t,value=2**r);no=b.n("literal",t,value=0)
            packed.append(b.n("select",t,[v,yes,no]))
        p=b.n("add",["Int",0,3],packed[:2]);z=b.n("add",it,[p,packed[2]])
    tr=b.finish(z);rev=wir.digest(tr)
    root=Build([["word",["Word",at,5]]],ot)
    w=root.n("input",["Word",at,5],name="word");start=root.n("literal",st,value=initial)
    stnode=root.n("fold",st,[w,start],target="transition",revision=rev,bound=5)
    result=root.n("lookup",ot,[stnode],table=[[[i],o] for i,o in enumerate(omap)])
    root.p["dependency_manifest"]=[{"id":"transition","revision":rev}]
    result={"schema":"WIR-BUNDLE-0.1","root":"main","programs":{"main":root.finish(result),"transition":tr}}
    wir.check_bundle(result);return result

def factor(T):
    """Derive, never receive, candidate coordinate map from permutations."""
    tests=[]; permutations=[tuple(T[q][a] for q in range(Q)) for a in range(A)]
    for triple in combinations(range(A),3):
        ps=[permutations[i] for i in triple]; inv=all(p[p[q]]==q for p in ps for q in range(Q))
        commute=all(p[r[q]]==r[p[q]] for p,r in combinations(ps,2) for q in range(Q))
        if not inv or not commute:
            tests.append({"triple":list(triple),"reason":"NOT_COMMUTING_INVOLUTIONS"});continue
        orbit=[]
        for c in range(Q):
            q=0
            for k,p in enumerate(ps):
                if c & (1<<k):q=p[q]
            orbit.append(q)
        if len(set(orbit))!=Q:
            tests.append({"triple":list(triple),"reason":"NOT_FREE_ORBIT"});continue
        coords=[orbit.index(q) for q in range(Q)];all_coeff=[];valid=True
        for perm in permutations:
            f=[coords[perm[q]] for q in orbit];offset=f[0];cols=[f[1<<k]^offset for k in range(3)]
            truth=[]
            for x in range(Q):
                v=offset
                for k,col in enumerate(cols):
                    if x & (1<<k):v^=col
                truth.append(v)
            if truth!=f:valid=False;break
            all_coeff.append([bool(c&(1<<row)) for row in range(3) for c in cols]+[bool(offset&(1<<row)) for row in range(3)])
        tests.append({"triple":list(triple),"reason":"EXACT_AFFINE" if valid else "AFFINE_MISMATCH"})
        if valid:return coords,all_coeff,tests
    return None,None,tests

def extract(s,expected_sha256):
    wir.need(type(expected_sha256) is str and wir.HEX.fullmatch(expected_sha256),"EXPECTED_SHA")
    wir.need(wir.digest(s)==expected_sha256,"SOURCE_SHA_MISMATCH")
    source_shape(s)
    wir.need(len(wir.canonical(s))<=4*1024*1024,"READ_BLOCK")
    # Match exact support; add duplicate gate columns algebraically. A row
    # not provably an indicator is accepted only with zero outgoing column.
    buckets={(i,j):[] for i in range(Q) for j in range(A)};dead=[]
    for r,(weights,bias) in enumerate(zip(s["gate_weights"],s["gate_bias"])):
        nz=[k for k,v in enumerate(weights) if v!=0]
        if len(nz)==2 and nz[0]<Q<=nz[1] and weights[nz[0]]==weights[nz[1]]==1 and bias==-1:
            buckets[(nz[0],nz[1]-Q)].append(r)
        elif all(row[r]==0 for row in s["transition_weights"]):dead.append(r)
        else:raise wir.Reject("UNMATCHED_LIVE_GATE")
    T=[];rows=[]
    for i in range(Q):
        line=[]
        for j in range(A):
            ids=buckets[i,j];wir.need(bool(ids),"MISSING_INDICATOR")
            v=[bias+sum(row[k] for k in ids) for row,bias in zip(s["transition_weights"],s["transition_bias"])]
            q=onehot_index(v);line.append(q);rows.append({"state":i,"symbol":j,"gate_rows":ids,"derived":v})
        T.append(line)
    omap=[s["outputs"][onehot_index([r[i]+b for r,b in zip(s["output_weights"],s["output_bias"])])] for i in range(Q)]
    wir.need(len(set(omap))==Q,"NONBIJECTIVE_OUTPUT")
    table=make_bundle(s,T,omap);coords,affine,drafts=factor(T)
    candidates={"table":{"origin":"WEIGHT_DERIVED_LOOKUP","bundle":table,"sha256":wir.digest(table),"bytes":len(wir.canonical(table))}}
    if coords is not None:
        try:
            structural=make_bundle(s,T,omap,coords,affine)
            candidates["structural"]={"origin":"WEIGHT_DERIVED_STRUCTURAL","bundle":structural,"sha256":wir.digest(structural),"bytes":len(wir.canonical(structural))}
        except wir.Reject as e:drafts.append({"reason":"LOWERING_REJECTED","detail":str(e)})
    return {"schema":"FCR003-EXTRACTION-1","source_sha256":expected_sha256,
            "source_graph":"SINT-1","source_observation_queries":0,"rows":rows,"dead_rows":dead,
            "output_map":omap,"initial":s["initial"],"transition_sha256":wir.digest(T),
            "structural_drafts":drafts,"coordinates":coords,"affine":affine,"candidates":candidates,
            "classification":"AUTHOR_PUBLIC_FIXTURE_ONLY"}
