"""Minimal ANN project memory; standard library only."""
import argparse
import json
import re
import html
import os
import tempfile
from pathlib import Path
from collections import deque

BRANCH = "research/bce-adaptive-neural-navigator"
STATES = {
    "task": {"planned", "partial", "in_progress", "done", "blocked", "parked"},
    "decision": {"approved", "superseded", "rejected"},
    "idea": {"active", "parked", "approved", "rejected"},
    "note": {"active", "superseded"},
    "evidence": {"active", "stale"},
}

def validate(d):
    if d.get("version") != 1 or d.get("namespace") != "bce-ann" or d.get("branch") != BRANCH:
        raise ValueError("Wrong memory identity")
    rows = d["records"]
    ids = set()
    for r in rows:
        i = r["id"]
        if not re.fullmatch(r"[A-Z0-9][A-Z0-9a-z-]*", i) or i in ids:
            raise ValueError("Invalid or duplicate ID")
        ids.add(i)
        if r["status"] not in STATES.get(r["type"], set()):
            raise ValueError("Invalid status")
        if not isinstance(r["summary"], str) or not r["summary"].strip():
            raise ValueError("Empty summary")
        s = r["source"]
        if not re.fullmatch(r"[0-9a-f]{40}", s["commit"]):
            raise ValueError("Invalid commit")
        p = s["path"]
        if not p or p.startswith("/") or ":" in p or chr(92) in p or ".." in p.split("/"):
            raise ValueError("Invalid source path")
        if not isinstance(r["links"], list) or len(set(r["links"])) != len(r["links"]):
            raise ValueError("Invalid links")
    for r in rows:
        if r["id"] in r["links"] or not set(r["links"]) <= ids:
            raise ValueError("Invalid reference")
    tasks = {r["id"]: r for r in rows if r["type"] == "task"}
    for r in tasks.values():
        if r["status"] == "done" and any(
            i in tasks and tasks[i]["status"] != "done" for i in r["links"]
        ):
            raise ValueError("Unfinished dependency")
    return d

def search(d, query, limit=20):
    validate(d)
    terms = query.casefold().split()
    if not terms or not 1 <= limit <= 100:
        raise ValueError("Invalid query or limit")
    return [r for r in d["records"] if all(t in " ".join((r["id"],r["type"],r["status"],r["summary"])).casefold() for t in terms)][:limit]

def traverse(d, start, depth=2, limit=50):
    rows = {r["id"]:r for r in validate(d)["records"]}
    if start not in rows or not 0 <= depth <= 10 or not 1 <= limit <= 100:
        raise ValueError("Invalid traversal")
    q, seen, out = deque([(start,0)]), set(), []
    while q and len(out) < limit:
        i,n = q.popleft()
        if i in seen:
            continue
        seen.add(i)
        out.append(rows[i])
        if n < depth:
            neighbors = set(rows[i]["links"]) | {k for k,r in rows.items() if i in r["links"]}
            q.extend((k,n+1) for k in sorted(neighbors-seen))
    return out

def set_status(d, ident, status):
    import copy
    d = copy.deepcopy(validate(d))
    r = next((r for r in d["records"] if r["id"] == ident), None)
    if r is None or status not in STATES[r["type"]]:
        raise ValueError("Invalid record or status")
    if r["type"] == "task" and status == "done":
        tasks = {x["id"]:x for x in d["records"] if x["type"] == "task"}
        if any(i in tasks and tasks[i]["status"] != "done" for i in r["links"]):
            raise ValueError("Unfinished dependency")
    r["status"] = status
    return validate(d)

def render(d):
    def esc(s):
        return html.escape(s).replace("|","&#124;").replace("\n"," ").replace("\r"," ")
    lines = ["# ANN Mission Control", "", "Generated from brain.json; do not edit manually.", "", "| ID | Type | Status | Summary | Links |", "|---|---|---|---|---|"]
    for r in validate(d)["records"]:
        lines.append("| " + " | ".join(esc(s) for s in (r["id"],r["type"],r["status"],r["summary"],", ".join(r["links"]))) + " |")
    return "\n".join(lines)+"\n"

def locator():
    """UPI guided locator; not a graph freshness or readiness assertion."""
    return {
        "repository": "AcoBenny/BCE-Studio",
        "branch": BRANCH,
        "checkpoint": "docs/ann/CHECKPOINT.md",
        "mission": "docs/ann/MISSION_CONTROL.md",
        "ledger": "docs/ann/brain.json",
        "g01_receipt": "docs/graphify/receipt.json",
        "g01_index": "docs/graphify/INDEX.md",
        "g02_receipt": "docs/graphify/g02/receipt.json",
        "g02_index": "docs/graphify/g02/MICRO_INDEX.md",
        "graph_freshness": "UNKNOWN",
    }

def atomic_write(path, data):
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name): os.unlink(name)

def branch_guard(ledger):
    import subprocess
    branch = subprocess.check_output(
        ["git", "-C", str(ledger.resolve().parent), "branch", "--show-current"],
        text=True).strip()
    if branch != BRANCH:
        raise ValueError("Wrong checkout branch")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ledger", type=Path, default=Path(__file__).with_name("brain.json"))
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate")
    sub.add_parser("locator")
    m = sub.add_parser("mission")
    modes = m.add_mutually_exclusive_group()
    modes.add_argument("--write", action="store_true")
    modes.add_argument("--check", action="store_true")
    s = sub.add_parser("search"); s.add_argument("query")
    t = sub.add_parser("traverse"); t.add_argument("id")
    u = sub.add_parser("status"); u.add_argument("id"); u.add_argument("state")
    a = p.parse_args()
    if a.cmd == "locator":
        print(json.dumps(locator(), ensure_ascii=False))
        return
    raw = a.ledger.read_bytes()
    d = validate(json.loads(raw))
    mission = a.ledger.with_name("MISSION_CONTROL.md")
    if a.cmd == "mission":
        view = render(d).encode("utf-8")
        if a.check:
            if not mission.is_file() or mission.read_bytes() != view:
                p.exit(1, "Mission Control stale or missing; run mission --write\n")
            print("FRESH")
        elif a.write:
            branch_guard(a.ledger)
            if a.ledger.read_bytes() != raw:
                raise ValueError("Concurrent change")
            atomic_write(mission, view)
        else:
            print(render(d), end="")
    elif a.cmd == "validate":
        print("VALID", len(d["records"]))
    elif a.cmd == "search":
        print(json.dumps(search(d,a.query),ensure_ascii=False))
    elif a.cmd == "traverse":
        print(json.dumps(traverse(d,a.id),ensure_ascii=False))
    else:
        branch_guard(a.ledger)
        updated = set_status(d,a.id,a.state)
        if a.ledger.read_bytes() != raw:
            raise ValueError("Concurrent change")
        # Ledger is canonical; a crash between writes is repaired by mission --write.
        atomic_write(a.ledger, (json.dumps(updated,indent=2,ensure_ascii=False)+"\n").encode())
        atomic_write(mission, render(updated).encode("utf-8"))

if __name__ == "__main__":
    main()
