"""GENESIS G06: one authored state8 evidence-demand family, original FCR015 route."""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
from pathlib import Path
import re
import sys
import threading

import exact_cell as cell

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(REPO/"app"))
import arena_fcr as fcr
import second_brain as sb

SCHEMA="BCE-GENESIS-G06-DEMAND-1"
RECEIPT="BCE-GENESIS-G06-RECEIPT-1"
FAMILY="fcr015-state8-evidence"
IDENT=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}",re.ASCII)
SHA=re.compile(r"[0-9a-f]{64}",re.ASCII)
MAX_ENVELOPE=17000

class DemandError(ValueError):
    """Invalid or unavailable demand; no inferred value or fallback."""

def require(condition,reason):
    if not condition:raise DemandError(reason)

def fields(x,names):
    require(type(x) is dict and x.keys()==names,"DEMAND_FIELDS")

def ident(x):
    require(type(x) is str and IDENT.fullmatch(x) is not None and not x.endswith(".")
            and ".." not in x,"IDENTIFIER")
    return x

def sha(x):
    return type(x) is str and SHA.fullmatch(x) is not None

def arr(x,lo,hi):
    require(type(x) is list and lo<=len(x)<=hi,"DEMAND_LIMIT")

def reference_shape(ref):
    fields(ref,{"schema","namespace","owner_id","revision","provenance","authority"})
    fields(ref["provenance"],{"kind","sha256"})
    require(ref["schema"]==sb.SCHEMA and ref["namespace"]=="fcr015-structured"
            and ref["authority"]=="REFERENCE_ONLY" and sha(ref["owner_id"])
            and sha(ref["revision"]) and ref["provenance"]["kind"]=="fcr015-db-sha256"
            and ref["provenance"]["sha256"]==ref["revision"],"FCR_REFERENCE_SHAPE")
    return ref

def compile_demand(demand):
    """Bounded deterministic lowering; structural only, never establishes authority.

    Exactly one family: unary state8 permutation rules over current signed FCR
    evidence. Every authored rule, alternative producer, binding, seed and
    operator path is preserved in original order. No caller-supplied clues or
    path/model/module/route selectors, cache or writes.
    """
    raw=cell.canonical_bytes(demand)
    require(len(raw)<=MAX_ENVELOPE,"DEMAND_BYTES")
    x=cell.load_canonical(raw)
    fields(x,{"schema","family","goal","rules","operators","bindings","budget","second_brain"})
    require(x["schema"]==SCHEMA and x["family"]==FAMILY,"DEMAND_VERSION_FAMILY")
    ident(x["goal"])
    require(type(x["budget"]) is int and 1<=x["budget"]<=2000,"DEMAND_BUDGET")
    ref=reference_shape(x["second_brain"])
    bindings=x["bindings"];arr(bindings,1,4)
    inputs=set()
    for b in bindings:
        fields(b,{"input","seeds","fact"})
        ident(b["input"]);ident(b["fact"]);arr(b["seeds"],1,8)
        for seed in b["seeds"]:ident(seed)
        require(b["input"] not in inputs,"DUPLICATE_INPUT")
        inputs.add(b["input"])
    tables=x["operators"]
    require(type(tables) is dict and 1<=len(tables)<=8,"OPERATOR_LIMIT")
    for k,t in tables.items():
        ident(k);arr(t,8,8)
        require(all(type(v) is int for v in t) and sorted(t)==list(range(8)),"FINITE_PERMUTATION")
    rules=x["rules"];arr(rules,1,16)
    ids=set();lowered=[]
    for rule in rules:
        fields(rule,{"id","output","input","operators"})
        rid,out,inp=(ident(rule[k]) for k in ("id","output","input"))
        require(rid not in ids and out not in inputs,"RULE_ID_OR_INPUT_OVERRIDE")
        ids.add(rid)
        path=rule["operators"];arr(path,1,8)
        for k in path:
            ident(k);require(k in tables,"UNBOUND_OPERATOR")
        lowered.append([rid,out,"state8",[inp],["state8"],"permute",path])
    body={"program":{"goal":x["goal"],"clues":[],"rules":lowered,"operators":tables,
                     "budget":x["budget"]},"memory":bindings,"second_brain":ref}
    fcr.goal_request(body) # original structural authority remains authoritative
    require(len(fcr.core.canonical({"op":"goal","body":body}))<=MAX_ENVELOPE,"ORIGINAL_ENVELOPE")
    digest=hashlib.sha256(b"GENESIS-G06-DEMAND-1\0"+raw).hexdigest()
    return body,digest

class _DemandSession:
    """Lease-scoped, single-thread caller; created only by session()."""
    def __init__(self,original):
        require(type(original) is fcr.Adapter,"ORIGINAL_ADAPTER")
        self._original=original
        self._thread=threading.get_ident()
        self._closed=False

    def _live(self):
        require(not self._closed and threading.get_ident()==self._thread,"SESSION_NOT_LIVE")
        return self._original

    def current_reference(self):
        original=self._live()
        state=original.state()
        require(state["initialized"],"FCR_IMPORT_REQUIRED")
        return cell.load_canonical(cell.canonical_bytes(reference_shape(state["second_brain"])))

    def execute(self,demand):
        original=self._live()
        body,identification=compile_demand(demand)
        state=original.state()
        require(state["initialized"] and sha(state["source_sha256"])
                and sha(state["goal_source_sha256"]),"FCR_SOURCE_UNAVAILABLE")
        # Never populate current from the caller itself. The original route
        # separately validates owner/current before worker and checks after.
        sb.require_current(body["second_brain"],state["second_brain"])
        result=original.call("goal",body)
        fields(result,{"mode","handler","source_sha256","goal_source_sha256","before","second_brain","result"})
        require(result["mode"]=="fcr015" and result["handler"]==fcr.GOAL_HANDLER
                and result["source_sha256"]==state["source_sha256"]
                and result["goal_source_sha256"]==state["goal_source_sha256"]
                and result["before"]==result["second_brain"]==state["second_brain"],"ORIGINAL_RECEIPT_IDENTITY")
        r=result["result"]
        require(type(r) is dict and r.get("schema")=="BCE-C2"
                and r.get("status") in ("OK","UNKNOWN","CONFLICT","HOLD"),"ORIGINAL_RESULT")
        if "admitted_neural_cells" in r:
            require(type(r["admitted_neural_cells"]) is int and r["admitted_neural_cells"]==0,"NEURAL_NOT_ADMITTED")
        if r["status"]=="OK":
            require(type(r.get("value")) is int and 0<=r["value"]<8 and r.get("unit")=="state8"
                    and type(r.get("witness")) is dict and type(r.get("proof")) is dict
                    and type(r.get("origins")) is list and all(sha(o) for o in r["origins"])
                    and r["origins"]==sorted(set(r["origins"])), "FINITE_RECEIPT")
        else:
            require("value" not in r,"NON_VALUE_STATUS")
        # Entire original result unmodified, including early HOLD/CONFLICT
        # shapes, work/metrics, proof, witness, memory evidence and elapsed_ns.
        return {"schema":RECEIPT,"family":FAMILY,"demand_sha256":identification,
                "authority":"REFERENCE_ONLY","original":result}

@contextmanager
def session(trusted_workspace):
    """Trusted local caller chooses an existing workspace outside application.
    No create/import/mutation API. Request body accepts no filesystem path.
    Original session holds its cooperative lease for the complete G06 scope.
    """
    require(Path(fcr.__file__).resolve()==REPO/"app"/"arena_fcr.py"
            and Path(sb.__file__).resolve()==REPO/"app"/"second_brain.py","ORIGINAL_MODULE_LOCATION")
    with fcr.session(trusted_workspace,False) as original:
        adapter=_DemandSession(original)
        try:
            yield adapter
        finally:
            adapter._closed=True
