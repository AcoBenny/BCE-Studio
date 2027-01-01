"""Offline static closure of the trusted launcher. No workflow or marker."""
import ast
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def plan():
    inventory = json.loads((HERE.parents[1]/"docs/nexus-x10/PORTABLE-CPU-DISCOVERY-INVENTORY.json").read_bytes())
    pending = {"g21_rc_trust","g21_rc_launcher","g21_rc_plan","g21_rc_derivation","g21_rc_model"}
    pins = {}
    while pending:
        mod = pending.pop()
        if mod+".py" in pins:
            continue
        if not (mod.isidentifier() and mod.startswith("g21_")):
            raise ValueError("HOLD_DEPENDENCY")
        raw = (HERE/(mod+".py")).read_bytes()
        pins[mod+".py"] = hashlib.sha256(raw).hexdigest()
        for item in ast.walk(ast.parse(raw)):
            modules = ([x.name for x in item.names] if isinstance(item,ast.Import) else
                       [item.module or ""] if isinstance(item,ast.ImportFrom) else [])
            pending.update(m for m in modules if m.startswith("g21_"))
    return dict(schema="BCE-RC-PRIVATE-PLAN-1",source=inventory["source"],
                manifest=inventory["manifest_sha256"],inputs=pins,workflow=None,
                jobs_authorized=0,retry=False,timeout_minutes=30,requests=["unary","stream","cancel"],
                sessions=2,max_cancel=1,windows="PARK",qualification="HOLD",authority=False)


if __name__=="__main__":
    print(json.dumps(plan(),sort_keys=True,indent=2))
