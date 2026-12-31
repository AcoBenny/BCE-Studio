"""Generate the private qualification checkout list. No workflow or runtime capability."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import g21_portable_candidate as delivery


def plan():
    root = HERE.parents[1]
    pending = set(delivery.PINS) | {"g21_portable_plan","g21_portable_qualification","g21_cancel","g21_1r_cleanup_observer"}
    seen = {}
    while pending:
        module = pending.pop()
        if module in seen:
            continue
        if not (module.startswith("g21_") and module.isidentifier()):
            raise ValueError("HOLD_CHECKOUT")
        raw = (HERE/(module+".py")).read_bytes()
        seen[module] = hashlib.sha256(raw).hexdigest()
        for item in ast.walk(ast.parse(raw)):
            imports = []
            if isinstance(item,ast.Import):
                imports = [n.name for n in item.names]
            if isinstance(item,ast.ImportFrom):
                imports = [item.module or ""]
            pending.update(n for n in imports if n.startswith("g21_"))
    for name,pin in delivery.PINS.items():
        delivery.check(seen[name] == pin)
    path = root/delivery.origin.GATEWAY
    delivery.check(delivery.sha(path.read_bytes()) == delivery.origin.CANDIDATE_GATEWAY_SHA)
    pins = {".github/genesis/"+name+".py":pin for name,pin in seen.items()}
    pins[delivery.origin.GATEWAY] = delivery.origin.CANDIDATE_GATEWAY_SHA
    for name,pin in pins.items():
        if name not in {".github/genesis/"+x+".py" for x in
                        ("g21_portable_qualification","g21_portable_plan","g21_portable_candidate")}:
            raw = subprocess.check_output(["git","-C",str(root),"show",delivery.SOURCE+":"+name])
            delivery.check(delivery.sha(raw) == pin)
    return dict(schema="BCE-PORTABLE-CPU-PLAN-1", payload_source=delivery.SOURCE,
                manifest_sha256=delivery.MANIFEST, static_sources_sha256=pins,
                sessions=[["UNARY","STREAM"],["CANCEL_ACTIVE_STREAM"]],
                max_requests=3, max_cancel=1, retry=False, jobs_authorized=0,
                workflow=None, windows="PARK", qualification="HOLD", authority=False)


if __name__ == "__main__":
    print(json.dumps(plan(),sort_keys=True,indent=2))
