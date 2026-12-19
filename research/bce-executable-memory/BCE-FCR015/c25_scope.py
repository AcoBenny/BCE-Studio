"""Fixed C25 development scope; not an R1/R2 verdict or a security sandbox."""
import json
from pathlib import Path

NAME = "c25-scope.json"
PRODUCT = frozenset("create settings export restore library remember-brain forget-brain inspect confirm-rights revoke-rights convert archive prepare validate load recover run report".split())
POLICY = {
    "schema": "BCE-C25-SCOPE-1", "status": "EXPERIMENTAL_HOLD_REFERENCE",
    "included": ["C17_CPU", "GGUF_ADMISSION", "BRAIN_CUSTODY", "PROFILE_DATA", "STARTUP_PROBE"],
    "excluded": ["C9_C10", "C19", "COGNITIVE_LEGACY", "GPU", "BUNDLED_MODELS", "LEGACY_SMOKES"],
    "operations": sorted(PRODUCT), "route": "C17",
}
RAW = (json.dumps(POLICY, sort_keys=True, separators=(",", ":"), ensure_ascii=True)+"\n").encode("ascii")


def load(root, inner):
    """Old frozen packages without the marker retain historical behavior."""
    path = Path(root) / NAME
    if NAME not in inner and not path.exists():
        return False
    if NAME not in inner or not path.is_file() or path.read_bytes() != RAW:
        raise ValueError("invalid C25 scope")
    return True


def check_operation(op, kw):
    if not op.startswith("product-") or op[8:] not in PRODUCT:
        raise ValueError("C25: operation excluded")
    if op == "product-run" and kw.get("route", "C17") != "C17":
        raise ValueError("C25: only C17 CPU permitted")
    if op == "product-export" and kw.get("include_history", False):
        raise ValueError("C25: private C19 history export excluded")


def check_cli(args):
    if args and not (len(args) == 2 and args[0] == "--c25-startup-probe"):
        raise ValueError("C25: diagnostic entry excluded")
