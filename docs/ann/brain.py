"""Minimal ANN project memory; standard library only."""
import argparse
import json
import re
import html
import os
import tempfile
import copy
import subprocess
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import quote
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
        if (not p or p == "." or PurePosixPath(p).as_posix() != p
                or p.startswith("/") or ":" in p or chr(92) in p
                or ".." in p.split("/") or any(ord(c) < 32 for c in p)):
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
    # Task-to-task links are dependencies; other typed links are associations.
    pending = {i: {j for j in r["links"] if j in tasks} for i, r in tasks.items()}
    while pending:
        ready = {i for i, deps in pending.items() if not deps}
        if not ready:
            raise ValueError("Cyclic task dependencies")
        pending = {i: deps-ready for i, deps in pending.items() if i not in ready}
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

def find_record(d, ident):
    row = next((r for r in validate(d)["records"] if r["id"] == ident), None)
    if row is None:
        raise ValueError("Unknown record")
    return row

def add_record(d, record):
    updated = copy.deepcopy(validate(d))
    updated["records"].append(copy.deepcopy(record))
    return validate(updated)

def change_link(d, ident, target, remove=False):
    updated = copy.deepcopy(validate(d))
    row = find_record(updated, ident)
    find_record(updated, target)
    if remove:
        if target not in row["links"]:
            raise ValueError("Link does not exist")
        row["links"].remove(target)
    else:
        if target in row["links"]:
            raise ValueError("Link already exists")
        row["links"].append(target)
    return validate(updated)

def queue(d):
    rows = {r["id"]: r for r in validate(d)["records"]}
    lanes = {key: [] for key in ("in_progress", "ready", "waiting", "blocked", "parked", "done")}
    for row in rows.values():
        if row["type"] != "task":
            continue
        waiting = [i for i in row["links"]
                   if rows[i]["type"] == "task" and rows[i]["status"] != "done"]
        if row["status"] in ("done", "blocked", "parked"):
            lane = row["status"]
        elif waiting:
            lane = "waiting"
        elif row["status"] == "in_progress":
            lane = "in_progress"
        else:
            lane = "ready"
        lanes[lane].append(dict(row, waiting_for=waiting))
    return lanes

def render(d):
    def esc(s):
        text = html.escape(s).replace("|", "&#124;").replace("\n", " ").replace("\r", " ")
        return re.sub(r"([\\`*_\[\]~])", r"\\\1", text)
    def source_link(r):
        source = r["source"]
        url = ("https://github.com/AcoBenny/BCE-Studio/blob/" +
               source["commit"] + "/" + quote(source["path"], safe="/"))
        return f"[{source['commit'][:8]}]({url})"
    def table(rows, tasks=False):
        if not rows:
            return ["None.", ""]
        lines = ["| ID | Status | Summary | Links | " +
                 ("Waiting for | " if tasks else "") + "Source |",
                 "|---|---|---|---|" + ("---|" if tasks else "") + "---|"]
        for r in rows:
            cells = [esc(r["id"]), esc(r["status"]), esc(r["summary"]),
                     esc(", ".join(r["links"]))]
            if tasks:
                cells.append(esc(", ".join(r["waiting_for"])))
            lines.append("| " + " | ".join(cells + [source_link(r)]) + " |")
        return lines + [""]
    validate(d)
    lanes = queue(d)
    total = sum(len(rows) for rows in lanes.values())
    lines = ["# ANN Mission Control", "",
             "Generated from brain.json; do not edit manually.", "",
             f"Tasks: {len(lanes['done'])}/{total} done. Ready: {len(lanes['ready'])}. "
             f"In progress: {len(lanes['in_progress'])}. Waiting: {len(lanes['waiting'])}.", ""]
    for lane, rows in lanes.items():
        lines.extend(["## " + lane.replace("_", " ").title(), ""])
        lines.extend(table(rows, tasks=True))
    for kind in ("idea", "note", "decision", "evidence"):
        lines.extend(["## " + ("Evidence" if kind == "evidence" else kind.title() + "s"), ""])
        lines.extend(table([r for r in d["records"] if r["type"] == kind]))
    return "\n".join(lines)

def verify_source(ledger, source):
    """Accept new provenance only when its immutable blob exists locally."""
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    root = str(ledger.resolve().parent)
    def run(*args):
        return subprocess.check_output(["git", "-C", root, *args], env=env,
                                       stderr=subprocess.DEVNULL).decode().strip()
    if run("cat-file", "-t", source["commit"]) != "commit":
        raise ValueError("Source must identify a commit")
    oid = run("rev-parse", "--verify", source["commit"] + ":" + source["path"])
    if run("cat-file", "-t", oid) != "blob":
        raise ValueError("Source must identify a file blob")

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
    show = sub.add_parser("show"); show.add_argument("id")
    sub.add_parser("queue")
    add = sub.add_parser("add")
    add.add_argument("id"); add.add_argument("type", choices=sorted(STATES))
    add.add_argument("state"); add.add_argument("summary")
    add.add_argument("--source-commit", required=True); add.add_argument("--source-path", required=True)
    add.add_argument("--link", action="append", default=[])
    for action in ("link", "unlink"):
        link = sub.add_parser(action); link.add_argument("id"); link.add_argument("target")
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
    elif a.cmd == "show":
        print(json.dumps(find_record(d, a.id), ensure_ascii=False))
    elif a.cmd == "queue":
        print(json.dumps(queue(d), ensure_ascii=False))
    else:
        branch_guard(a.ledger)
        if a.cmd == "status":
            updated = set_status(d,a.id,a.state)
        elif a.cmd == "add":
            record = dict(id=a.id, type=a.type, status=a.state, summary=a.summary,
                          links=a.link, source=dict(commit=a.source_commit, path=a.source_path))
            updated = add_record(d, record)
            verify_source(a.ledger, record["source"])
        else:
            updated = change_link(d, a.id, a.target, remove=a.cmd == "unlink")
        if a.ledger.read_bytes() != raw:
            raise ValueError("Concurrent change")
        # Ledger is canonical; a crash between writes is repaired by mission --write.
        atomic_write(a.ledger, (json.dumps(updated,indent=2,ensure_ascii=False)+"\n").encode())
        atomic_write(mission, render(updated).encode("utf-8"))

if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError:
        print("HOLD: Git source or checkout unavailable locally", file=sys.stderr)
        raise SystemExit(2)
    except (OSError, ValueError, KeyError) as exc:
        print("HOLD:", str(exc), file=sys.stderr)
        raise SystemExit(2)
