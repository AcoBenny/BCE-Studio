"""Public deterministic fixtures; never claim their seed/labels are blind.

Future independent custodian can construct a compatible source privately;
this module deliberately does not seal or authorize a qualification.
"""
import random
import hashlib
import itertools

ALPHABET=["u","v","w","x"]; OUTPUTS=["k0","k1","k2","k3","k4","k5","k6","k7"]

def make_public(family,variant):
    if family not in ("LUT","STRUCT") or variant not in ("A","B"):raise ValueError("fixture")
    seed=int.from_bytes(hashlib.sha256(("FCR003-PUBLIC/"+family+"/"+variant).encode()).digest()[:8],"big")
    rng=random.Random(seed)
    if family=="STRUCT":
        # Three basis toggles, fourth invertible coordinate permutation and offset.
        cols=[1,2,4];rng.shuffle(cols);offset=rng.randrange(8)
        f=lambda s: offset ^ (cols[0] if s&1 else 0) ^ (cols[1] if s&2 else 0) ^ (cols[2] if s&4 else 0)
        ops=[[q^k for q in range(8)] for k in (1,2,4)]+[[f(q) for q in range(8)]]
    else:
        cycle=list(range(8));rng.shuffle(cycle)
        p=[cycle[(cycle.index(q)+1)%8] for q in range(8)];ops=[p]
        for _ in range(3):
            p=list(range(8));rng.shuffle(p);ops.append(p)
    rng.shuffle(ops)
    out=OUTPUTS.copy();rng.shuffle(out)
    truth={"schema":"PUBLIC-ORACLE-1","family":family,"variant":variant,
           "alphabet":ALPHABET.copy(),"outputs":OUTPUTS.copy(),"initial":0,
           "transition":[[p[q] for p in ops] for q in range(8)],"output_map":out}
    return compile_fixture(truth,rng),truth

def compile_fixture(truth,rng):
    # Hidden-state permutation, gate-row permutation, matched dead row.
    basis=list(range(8));rng.shuffle(basis);inv={b:q for q,b in enumerate(basis)}
    gates=[];bias=[];targets=[]
    for i in range(8):
        for j in range(4):
            w=[0]*12;w[i]=w[8+j]=1;gates.append(w);bias.append(-1)
            targets.append(basis[truth["transition"][inv[i]][j]])
    # duplicate an indicator and split its outgoing coefficient 2/-1
    duplicate=0;gates.append(gates[duplicate].copy());bias.append(-1);targets.append(targets[duplicate])
    gates.append([2,-1]+[0]*10);bias.append(0);targets.append(None)
    columns=[]
    for i,t in enumerate(targets):
        v=[0]*8
        if t is not None:v[t]=2 if i==duplicate else (-1 if i==32 else 1)
        columns.append(v)
    order=list(range(len(gates)));rng.shuffle(order)
    tw=[[columns[k][q] for k in order] for q in range(8)]
    ow=[[int(truth["output_map"][inv[i]]==o) for i in range(8)] for o in truth["outputs"]]
    return {"schema":"SINT-1","alphabet":truth["alphabet"].copy(),"outputs":truth["outputs"].copy(),
            "initial":basis[truth["initial"]],"gate_weights":[gates[k] for k in order],
            "gate_bias":[bias[k] for k in order],"transition_weights":tw,"transition_bias":[0]*8,
            "output_weights":ow,"output_bias":[0]*8}

def symmetry(s):
    """Coordinate and gate-row conjugation; source bytes change, behavior does not."""
    order=list(reversed(range(8)));rorder=list(reversed(range(len(s["gate_bias"]))))
    z={**s,"initial":order.index(s["initial"])}
    z["gate_weights"]=[[s["gate_weights"][j][k] for k in order]+s["gate_weights"][j][8:] for j in rorder]
    z["gate_bias"]=[s["gate_bias"][j] for j in rorder]
    z["transition_weights"]=[[s["transition_weights"][i][j] for j in rorder] for i in order]
    z["transition_bias"]=[s["transition_bias"][i] for i in order]
    z["output_weights"]=[[row[k] for k in order] for row in s["output_weights"]]
    return z

def words(alphabet):
    for n in range(6):
        for w in itertools.product(alphabet,repeat=n):yield w

def oracle_eval(o,w):
    q=o["initial"]
    for a in w:q=o["transition"][q][o["alphabet"].index(a)]
    return o["output_map"][q]

def prepare_blind_template():
    return {"status":"DRAFT_NOT_SEALED_NOT_AUTHORIZED","independent_custodian":None,
            "oracle_commitment":None,"private_seed_commitment":None,"source_manifest_sha256":None,
            "scope_authorization":None,"independent_review":None,"isolation_attestation":None,
            "public_fixtures_are_blind":False,"qualification_allowed":False}
