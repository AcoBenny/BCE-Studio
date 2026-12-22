"""AR04/05: source-only Main Brain route to original FCR015 and Carrier goals."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

APP = Path(__file__).resolve().parent
REPO = APP.parent
ROOT = REPO / "research" / "bce-executable-memory"
sys.path.insert(0, str(APP))
sys.path.insert(0, str(REPO / "research" / "mb2-neural" / "c25"))
import install_core as core
import second_brain as sb

NAME = "arena-fcr-v1"
MARKER = b"BCE-ARENA-FCR015-1\n"
BACKEND = "FCR015 structured (source)"
HANDLER = "BCE-FCR015/studio.py:operate -> FCR014/pilot.py -> FCR013/product.py"
FILES = frozenset("BCE-FCR"+p for p in (
    "003/compiler.py", "003/wir.py", "004/codec.py", "004/lift.py", "005/common.py",
    "006/env6.py", "006/grammar.py", "006/learn6.py", "006/lift6.py",
    "008/experiment.py", "012/prototype.py", "013/product.py", "014/pilot.py",
    "015/c25_scope.py", "015/studio.py"))
CAP = 64 * 1024 * 1024
GOAL_HANDLER = "BCE-FCR015/studio.py:operate(goal) -> execute_goal -> carrier_spark.solve_memory"
GOAL_FILES = frozenset("BCE-FCR015/"+p for p in
                       ("carrier_spark.py","cer_foundation.py","cognitive_ops.py"))

def goal_pins():
    """Optional narrow goal extension; the historical 15-file pin remains unchanged."""
    path=APP/"fcr-goal-pins.json"
    core.require(core.no_link(path).st_size<=4096,"goal pin cap")
    pins=json.loads(path.read_bytes())
    core.require(type(pins) is dict and set(pins)==GOAL_FILES,"goal source inventory")
    for rel,row in pins.items():
        p=ROOT/rel
        core.safe_dir(p.parent)
        core.require(type(row) is dict and set(row)=={"size","sha256"} and
                     core.no_link(p).st_size<=128*1024 and
                     core.file_hash(p)==(row["size"],row["sha256"]),"goal source pin mismatch")
    return sb.key(pins)

def goal_available():
    try:return goal_pins()
    except (OSError,ValueError,TypeError,KeyError):return None


def verify():
    core.require(not (REPO/"installer"/"install_core.py").exists(), "FCR015 source mode only")
    pinpath = APP/"fcr-pins.json"
    core.require(core.no_link(pinpath).st_size <= 8192, "FCR pin cap")
    pins = json.loads(pinpath.read_bytes())
    core.require(type(pins) is dict and set(pins)==FILES, "FCR source inventory")
    for rel, row in pins.items():
        p = ROOT/rel
        core.safe_dir(p.parent)
        core.require(core.no_link(p).st_size <= 128*1024 and
                     core.file_hash(p)==(row["size"],row["sha256"]), "FCR source pin mismatch")
    return sb.key(pins)

def available():
    try:
        verify()
        return True
    except (OSError,ValueError,TypeError,KeyError):
        return False

def inventory(root):
    core.safe_dir(root)
    for p in root.iterdir():
        core.require(p.name in (".arena-owner",".arena-lease","memory.db","memory.db.lock"),
                     "FCR unexpected entry; preserve for manual recovery")
        cap = CAP if p.name=="memory.db" else 128
        core.require(core.no_link(p).st_size<=cap, "FCR entry limit")

def owner_for(root):
    return sb.Owner("fcr015-structured",root,((root/".arena-owner",MARKER),))

def revision(root):
    inventory(root)
    p=root/"memory.db"
    if not os.path.lexists(p):
        return sb.key({"format":"FCR015","state":"empty"})
    before=core.no_link(p)
    size, digest=core.file_hash(p)
    after=core.no_link(p)
    core.require(os.path.samestat(before,after) and before.st_mtime_ns==after.st_mtime_ns
                 and size<=CAP, "FCR revision changed")
    return digest

def ref(owner):
    d=revision(owner.root)
    return owner.ref(d,"fcr015-db-sha256" if (owner.root/"memory.db").exists() else
                     "fcr015-empty",d)

def name(v):
    core.require(type(v) is str and 0<len(v)<=128 and not any(ord(c)<32 for c in v),
                 "FCR invalid name")

def packet(p):
    core.require(type(p) is dict and set(p)<= {"nodes","edges","facts"} and bool(p),
                 "FCR structured import fields")
    for k, limit in (("nodes",128),("edges",256),("facts",256)):
        rows=p.get(k,[])
        core.require(type(rows) is list and len(rows)<=limit,"FCR import cap")
        for r in rows:
            if k=="nodes":
                name(r)
            elif k=="edges":
                core.require(type(r) is list and len(r)==2,"FCR edge")
                for x in r:name(x)
            else:
                core.require(type(r) is dict and set(r)=={"node","source","fact","revision","sign"},
                             "FCR provenance fields")
                for x in ("node","source","fact"):name(r[x])
                core.require(type(r["revision"]) is int and 0<=r["revision"]<2**31 and
                             type(r["sign"]) is int and r["sign"] in (-1,1),"FCR evidence value")

def goal_request(body):
    """Only finite state8 programs deriving inputs from current FCR evidence.
    No caller-supplied factual clues, C3 mutation/cache, arbitrary paths or models.
    """
    core.require(set(body)=={"program","memory","second_brain"},"goal envelope")
    p,m=body["program"],body["memory"]
    core.require(type(p) is dict and set(p)=={"goal","clues","rules","operators","budget"}
                 and p["clues"]==[] and type(p["budget"]) is int and 1<=p["budget"]<=2000,
                 "finite evidence-only program")
    def ident(x):
        name(x)
        core.require(len(x)<=64,"goal identifier")
    ident(p["goal"])
    core.require(type(m) is list and 1<=len(m)<=4,"goal memory bindings")
    inputs=set()
    for b in m:
        core.require(type(b) is dict and set(b)=={"input","seeds","fact"}
                     and type(b["seeds"]) is list and 1<=len(b["seeds"])<=8,
                     "goal binding")
        ident(b["input"]);ident(b["fact"])
        for seed in b["seeds"]:ident(seed)
        core.require(b["input"] not in inputs,"duplicate goal input")
        inputs.add(b["input"])
    tables=p["operators"]
    core.require(type(tables) is dict and 1<=len(tables)<=8,"goal operators")
    for k,t in tables.items():
        ident(k)
        core.require(type(t) is list and len(t)==8 and all(type(v) is int for v in t)
                     and sorted(t)==list(range(8)),"state8 permutation")
    rules=p["rules"]
    core.require(type(rules) is list and 1<=len(rules)<=16,"goal rule limit")
    ids=set()
    for r in rules:
        core.require(type(r) is list and len(r)==7,"goal rule")
        rid,out,unit,args,units,op,param=r
        ident(rid);ident(out)
        core.require(rid not in ids and out not in inputs and unit=="state8" and
                     type(args) is list and len(args)==1 and units==["state8"] and
                     op=="permute" and type(param) is list and 1<=len(param)<=8,
                     "goal rule domain")
        ident(args[0])
        for k in param:
            ident(k);core.require(k in tables,"unbound goal operator")
        ids.add(rid)

def request(op, body):
    core.require(type(body) is dict,"FCR request")
    if op=="import":
        core.require(set(body)=={"packet","confirm","second_brain"} and body["confirm"] is True,
                     "FCR explicit import approval")
        packet(body["packet"])
    elif op=="query":
        core.require(set(body)=={"seeds","fact","limit","second_brain"} and
                     type(body["seeds"]) is list and 1<=len(body["seeds"])<=8 and
                     type(body["limit"]) is int and 1<=body["limit"]<=128,"FCR query fields")
        for s in body["seeds"]:name(s)
        name(body["fact"])
    elif op=="goal":
        goal_request(body)
    else:
        core.require(op=="verify" and not body,"FCR operation not admitted")

class Adapter:
    operations=("import","query","goal")
    def __init__(self, owner, pins):
        self.owner=owner
        self.pins=pins
        self.held=False
        receipt=self._execute("verify",{})
        core.require(receipt["source_sha256"]==pins and receipt["before"]==receipt["after"]==ref(owner),
                     "FCR startup identity changed")
    def state(self):
        core.require(not self.held,"FCR recovery review required")
        return {"mode":"fcr015","engine":BACKEND,"status":"STRUCTURED_EXPERIMENTAL",
                "source_sha256":self.pins,"initialized":(self.owner.root/"memory.db").exists(),
                "second_brain":ref(self.owner),"goal_source_sha256":goal_available(),"native_fallback":False}
    def _execute(self,op,body):
        self.owner.check()
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(("PYTHON","FCR"))}
        raw=core.canonical({"op":op,"body":body})
        core.require(len(raw)<=17000,"FCR request limit")
        try:
            # A fresh pycache prefix prevents reuse of stale bytecode for pinned sources.
            with tempfile.TemporaryDirectory(prefix="bce-fcr-cache-") as cache:
                proc=subprocess.run([sys.executable,"-I","-B","-X","pycache_prefix="+cache,
                                     str(APP/"arena_fcr.py"),str(self.owner.root)],input=raw,
                                    stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,
                                    env=env,cwd=APP,shell=False)
        except subprocess.TimeoutExpired as exc:
            self.held=True
            raise ValueError("FCR worker timeout; inspect store before reopening") from exc
        self.owner.check()
        inventory(self.owner.root)
        core.require(proc.returncode==0 and len(proc.stdout)<=262144,"FCR worker refused")
        return json.loads(proc.stdout)
    def call(self,op,body):
        request(op,body)
        before=self.state()["second_brain"]
        sb.require_current(body["second_brain"],before)
        if op=="goal":goal_identity=goal_pins()
        if op in ("query","goal"):
            core.require((self.owner.root/"memory.db").exists(),"FCR import first")
        out=self._execute(op,body)
        after=self.state()["second_brain"]
        core.require(out["source_sha256"]==self.pins and out["before"]==before and
                     out["after"]==after,"FCR worker identity changed")
        if op in ("query","goal"):core.require(before==after,"FCR read changed revision")
        if op=="goal":
            core.require(out["goal_source_sha256"]==goal_identity==goal_pins(),"goal source changed")
            return {"mode":"fcr015","handler":GOAL_HANDLER,"source_sha256":self.pins,
                    "goal_source_sha256":goal_identity,"before":before,
                    "second_brain":after,"result":out["result"]}
        return {"mode":"fcr015","handler":HANDLER,"source_sha256":self.pins,
                "before":before,"second_brain":after,"result":out["result"]}

@contextmanager
def session(workspace,create):
    pins=verify()
    w=sb.external_directory(workspace)
    core.require(not w.is_relative_to(REPO) and not REPO.is_relative_to(w),
                 "workspace overlaps application")
    root=w/NAME
    if create:
        root.mkdir()
        core.write_new(root/".arena-owner",MARKER)
    core.safe_dir(root)
    owner=owner_for(root)
    inventory(root)
    with core.lease(root/".arena-lease"):
        owner.check()
        inventory(root)
        yield Adapter(owner,pins)

def worker(root, incoming):
    pins=verify()
    core.require(root.name==NAME,"FCR root")
    owner=owner_for(root)
    before=ref(owner)
    core.require(type(incoming) is dict and set(incoming)=={"op","body"},"FCR envelope")
    op,body=incoming["op"],incoming["body"]
    request(op,body)
    if op!="verify":sb.require_current(body["second_brain"],before)
    # Fresh process avoids the shared studio/core/runtime module names of R2/C3.
    sys.path.insert(0,str(ROOT/"BCE-FCR015"))
    import studio
    core.require(Path(studio.__file__).resolve()==ROOT/"BCE-FCR015"/"studio.py","FCR studio identity")
    for rel in FILES:
        module=Path(rel).stem
        loaded=sys.modules.get(module)
        core.require(loaded is not None and Path(loaded.__file__).resolve()==ROOT/rel,
                     "FCR import closure mismatch")
    studio.HOME=root
    db=root/"memory.db"
    if db.exists():core.require(studio.pilot.IDENTITY(db,deep=True)=="unified","FCR database identity")
    if op=="verify":result={"verified":True}
    elif op=="import":
        with tempfile.TemporaryDirectory(prefix="bce-fcr-packet-") as tmp:
            path=Path(tmp)/"packet.json"
            path.write_bytes(core.canonical(body["packet"]))
            result=studio.operate("import",packet=str(path))
    elif op=="goal":
        core.require(db.exists(),"FCR import first")
        goal_identity=goal_pins()
        import carrier_spark
        for rel in GOAL_FILES:
            loaded=sys.modules.get(Path(rel).stem)
            core.require(loaded is not None and Path(loaded.__file__).resolve()==ROOT/rel,
                         "goal import closure mismatch")
        with tempfile.TemporaryDirectory(prefix="bce-fcr-goal-") as tmp:
            path=Path(tmp)/"program.json";target=Path(tmp)/"output.json"
            path.write_bytes(core.canonical({**body["program"],"memory":body["memory"]}))
            result=studio.operate("goal",path=str(path),target=str(target))
        core.require(result.get("status") in ("OK","UNKNOWN","CONFLICT","HOLD"),
                     "unexpected goal status")
    else:
        core.require(db.exists(),"FCR import first")
        result=studio.operate("ask",seed=body["seeds"],fact=body["fact"],word=None,limit=body["limit"])
    after=ref(owner)
    return {"source_sha256":pins,"before":before,"after":after,"result":result,
            **({"goal_source_sha256":goal_identity} if op=="goal" else {})}

if __name__=="__main__":
    try:
        raw=sys.stdin.buffer.read(17001)
        core.require(len(raw)<=17000,"FCR envelope cap")
        out=core.canonical(worker(Path(sys.argv[1]),json.loads(raw)))
        core.require(len(out)<=262144,"FCR receipt cap")
        sys.stdout.buffer.write(out)
    except Exception as exc:
        # Never disclose paths or raw source data to HTTP clients.
        print(type(exc).__name__,file=sys.stderr)
        raise SystemExit(2)
