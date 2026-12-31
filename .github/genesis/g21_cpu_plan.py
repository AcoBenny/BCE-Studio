"""Static checkout plan for a future, separately authorized qualification. No runner entry."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
ANCHOR = "9208f9e18e3259d96b1483917e09d40a6800d35c"
CANDIDATE = "0ce24026382fe4aa0205f324b584a1f1bd06d406"
DIGEST = "3a00784433353c7739584e7074234f0f837b851be8f93b8a773ad7ae546b7fc6"
LAUNCHER = ".github/genesis/g21_integrated.py"
PAYLOADS = {"docs/nexus-x10/genesis/resource_harness_endpoint.py",
            ".github/genesis/g21_policy_store.py", ".github/genesis/g21_stream_policy.py"}
NEW = {LAUNCHER, ".github/genesis/g21_cpu_session.py", ".github/genesis/g21_cpu_delivery.py"}


def source(path, ref=None):
    if ref:
        return subprocess.check_output(["git", "-C", str(ROOT), "show", ref+":"+path])
    return (ROOT/path).read_bytes()


def plan():
    pending = {LAUNCHER} | PAYLOADS
    pins = {}
    while pending:
        path = pending.pop()
        data = source(path)
        if path not in NEW and data != source(path, CANDIDATE if path in PAYLOADS else ANCHOR):
            raise ValueError("HOLD_HISTORICAL_SOURCE")
        pins[path] = hashlib.sha256(data).hexdigest()
        tree = ast.parse(data)
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [name.name for name in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            for name in names:
                if name.startswith("g21_") and name.isidentifier():
                    dependency = ".github/genesis/"+name+".py"
                    if dependency not in pins:
                        pending.add(dependency)
    if not NEW <= pins.keys() or len(pins) != 15:
        raise ValueError("HOLD_LAUNCHER_CLOSURE")
    return dict(schema="BCE-G21-CPU-SOURCE-PLAN-1", anchor=ANCHOR,
                candidate_source=CANDIDATE, candidate_manifest_sha256=DIGEST,
                external_sources_sha256=pins, payload_sources=sorted(PAYLOADS),
                scope="STATIC_G21_IMPORTS_AND_PAYLOAD_INPUTS_ONLY",
                windows="PARK", authorized_jobs=0, model_acquisition=False, qualification="HOLD")


if __name__ == "__main__":
    print(json.dumps(plan(), sort_keys=True, indent=2))
