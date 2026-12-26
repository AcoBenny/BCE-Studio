"""Bounded read-only UPI-compatible retrieval from the canonical ledger and GMM."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import time

import brain

ROOT = Path(__file__).resolve().parents[2]
INACTIVE = {"superseded", "rejected", "stale"}
MAX_SOURCE = 16 * 1024 * 1024


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def safe_path(path):
    p = PurePosixPath(path)
    if (p.as_posix() != path or p.is_absolute() or path in ("", ".")
            or ".." in p.parts or any(ord(c) < 32 or c in "\\:" for c in path)):
        raise ValueError("Invalid source path")
    return path


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args],
                                   stderr=subprocess.DEVNULL,
                                   env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0"))


def blob_id(repo, revision, path):
    return git(repo, "rev-parse", "--verify", revision + ":" + safe_path(path)).decode().strip()


def source_bytes(repo, oid):
    if int(git(repo, "cat-file", "-s", oid)) > MAX_SOURCE:
        raise ValueError("Source exceeds read cap")
    data = git(repo, "cat-file", "blob", oid)
    actual = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    if actual != oid:
        raise ValueError("Source blob mismatch")
    return data


def decision_items(ledger, query, source_state):
    rows = {r["id"]: r for r in brain.validate(ledger)["records"]}
    exact = [r for r in rows.values() if r["id"].casefold() == query.casefold()]
    selected = exact or brain.search(ledger, query, 100)
    selected = [r for r in selected if exact or r["status"] not in INACTIVE]
    if not selected:
        return []
    result = []
    for r in selected:
        result.append(dict(kind="memory", id=r["id"], type=r["type"], status=r["status"],
                           summary=r["summary"], links=r["links"], source=r["source"],
                           applicability=source_state(r["source"]),
                           inactive=r["status"] in INACTIVE))
    # One-hop context only; no recursive graph expansion on a decision query.
    seen = {r["id"] for r in selected}
    for ident in sorted({i for r in selected for i in r["links"]} - seen):
        r = rows[ident]
        if r["status"] not in INACTIVE:
            result.append(dict(kind="related", id=ident, type=r["type"], status=r["status"],
                               summary=r["summary"], source=r["source"],
                               applicability=source_state(r["source"])))
    return result


def pack(meta, items, budget):
    if not 512 <= budget <= 65536:
        raise ValueError("Context budget must be 512..65536 bytes")
    result = dict(meta, items=[], omitted=len(items))
    if items and meta["status"] == "OK":
        result["status"] = "PARTIAL"
    if len(encode(result)) > budget:
        raise ValueError("Budget too small for result metadata")
    for item in items:
        trial = dict(result, items=result["items"] + [item], omitted=result["omitted"]-1)
        if trial["omitted"] == 0:
            trial["status"] = meta["status"]
        if len(encode(trial)) > budget:
            continue
        result = trial
    return result


class Session:
    def __init__(self, repo=ROOT):
        self.repo = Path(repo).resolve()
        brain.branch_guard(self.repo / "docs/ann/brain.json")
        self.head = git(self.repo, "rev-parse", "HEAD").decode().strip()
        self.locator = brain.locator()
        self.ledger_path = self.repo / self.locator["ledger"]
        data = source_bytes(self.repo, blob_id(self.repo, self.head, self.locator["ledger"]))
        if self.ledger_path.read_bytes() != data:
            raise ValueError("Dirty ledger: commit before retrieval")
        self.ledger = brain.validate(json.loads(data))
        self.graph = None

    def ensure_head(self):
        brain.branch_guard(self.ledger_path)
        if git(self.repo, "rev-parse", "HEAD").decode().strip() != self.head:
            raise ValueError("CONFLICT: checkout changed")
        if self.ledger_path.read_bytes() != source_bytes(
                self.repo, blob_id(self.repo, self.head, self.locator["ledger"])):
            raise ValueError("CONFLICT: ledger changed")

    def historical_state(self, source):
        # A recorded historical claim is not automatically a current source claim.
        try:
            old = blob_id(self.repo, source["commit"], source["path"])
        except (ValueError, subprocess.CalledProcessError):
            return "HISTORICAL_UNVERIFIED"
        try:
            current = blob_id(self.repo, self.head, source["path"])
        except (ValueError, subprocess.CalledProcessError):
            return "HISTORICAL_PATH_MISSING"
        return "SAME_BLOB" if current == old else "HISTORICAL_CHANGED"

    def load_graph(self):
        # The existing G02 checker gates against G01, inventory and receipt hashes.
        # Load once per bounded session; check inventory again before each query.
        if git(self.repo, "status", "--porcelain", "--", "docs/graphify"):
            raise ValueError("STALE: uncommitted graph artifacts")
        if self.graph is None:
            sys.path.insert(0, str(self.repo / "tools/graphify"))
            try:
                import g02
                receipt, records, artifacts = g02.check(self.repo)
                self.graph = (receipt, records, json.loads(artifacts["CROSS_LAYER.json"]), g02)
            finally:
                sys.path.pop(0)
        receipt, records, links, module = self.graph
        _, rows = module.inventory(self.repo)
        if module.g01.sha(module.g01.canonical(rows)) != receipt["inventory_sha256"]:
            raise ValueError("STALE: graph inventory changed")
        return receipt, records, links

    def graph_items(self, mode, path, symbol=None, graph=None):
        path = safe_path(path)
        receipt, records, links = graph if graph is not None else self.load_graph()
        if path not in records:
            raise ValueError("Path not indexed")
        record = records[path]
        oid = record["input"]["blob"]
        if blob_id(self.repo, self.head, path) != oid:
            raise ValueError("STALE: source blob changed")
        ref = dict(commit=self.head, path=path, blob=oid)
        if mode == "macro":
            items = [dict(kind="file", source=ref, status=record["facts"]["status"])]
            for edge in links["native_dependencies"]:
                if path in edge[:2]:
                    items.append(dict(kind="dependency", source_path=edge[0],
                                      target_path=edge[1], relation=edge[2], confidence=edge[3]))
            for edge in links["cross"]:
                if path in (edge["source"], edge["target"]):
                    items.append(dict(kind="candidate", **edge))
            return items
        matches = [s for s in record["facts"].get("symbols", [])
                   if s["qualified"] == symbol]
        if len(matches) != 1:
            raise ValueError("Unknown or ambiguous qualified symbol")
        match = matches[0]
        lines = source_bytes(self.repo, oid).decode("utf-8", errors="strict").splitlines()
        start, end = match["line"], match["end"]
        if not 1 <= start <= end <= len(lines):
            raise ValueError("Invalid source range")
        items = [dict(kind="symbol", qualified=symbol, source=dict(ref, start=start, end=end))]
        # Exact source lines, never generated code; oversized snippets may be omitted.
        items.append(dict(kind="source", source=dict(ref, start=start, end=end),
                          text="\n".join(lines[start-1:end])))
        return items

    def retrieve(self, mode, query, symbol=None, budget=4096):
        self.ensure_head()
        meta = dict(repository=self.locator["repository"], branch=brain.BRANCH,
                    revision=self.head, mode=mode, graph_freshness="NOT_CHECKED", status="OK")
        try:
            if mode == "decision":
                items = decision_items(self.ledger, query, self.historical_state)
            elif mode in ("macro", "micro"):
                graph = self.load_graph()
                meta["graph_freshness"] = "FRESH"
                items = self.graph_items(mode, query, symbol, graph)
            else:
                raise ValueError("Unknown retrieval mode")
            if not items:
                meta["status"] = "NO_MATCH"
        except (OSError, ValueError, KeyError, ImportError, subprocess.CalledProcessError) as exc:
            meta["status"] = "HOLD"
            if mode != "decision" and meta["graph_freshness"] != "FRESH":
                meta["graph_freshness"] = "UNAVAILABLE_OR_STALE"
            meta["reason"] = str(exc)[:160]
            items = []
        self.ensure_head()
        return pack(meta, items, budget)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("decision", "macro", "micro"))
    parser.add_argument("query", help="Decision ID/search, or exact repository file path")
    parser.add_argument("--symbol", help="Exact qualified symbol for micro retrieval")
    parser.add_argument("--budget", type=int, default=4096)
    parser.add_argument("--repo", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        start = time.perf_counter()
        result = Session(args.repo).retrieve(args.mode, args.query, args.symbol, args.budget)
        raw = encode(result)
        print(raw.decode())
        print(f"context_bytes={len(raw)} elapsed_ms={(time.perf_counter()-start)*1000:.2f}", file=sys.stderr)
        return 2 if result["status"] == "HOLD" else 0
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        print("HOLD:", str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
