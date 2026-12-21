"""BCE Graphify G01: committed source only, code-only, no semantic backend."""
import argparse
from collections import Counter
import gzip
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
POLICY = Path(__file__).with_name("policy.json")
LOCK = Path(__file__).with_name("requirements.txt")
OUTPUT = "docs/graphify"
MAX_GRAPH = 128 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=True,
                       separators=(",", ":")) + "\n").encode()


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def policy():
    return json.loads(POLICY.read_bytes())


def eligible(path, p):
    value = PurePosixPath(path)
    return ("\\" not in path and ":" not in path and all(ord(c)>=32 for c in path)
            and value.as_posix() == path and not value.is_absolute() and ".." not in value.parts
            and any(path.startswith(prefix) for prefix in p["roots"])
            and not any(path.startswith(prefix) for prefix in p["exclude_prefixes"])
            and value.suffix.lower() in p["extensions"])


def inventory(repo):
    p = policy()
    head = git(repo, "rev-parse", "HEAD").decode().strip()
    branch = git(repo, "branch", "--show-current").decode().strip()
    require(branch == p["branch"], "wrong development branch")
    rows = []
    for line in git(repo, "ls-tree", "-r", "-z", head).split(b"\0"):
        if not line:
            continue
        meta, raw = line.split(b"\t", 1)
        mode, kind, oid = meta.decode("ascii").split()
        path = raw.decode("utf-8")
        if eligible(path, p):
            require(kind == "blob" and mode in ("100644", "100755"),
                    "selected nonordinary Git object: " + path)
            rows.append({"path": path, "mode": mode, "blob": oid})
    rows.sort(key=lambda row: row["path"])
    require(rows and len({r["path"].casefold() for r in rows}) == len(rows),
            "empty inventory or Windows case collision")
    return head, rows


def dirty(repo):
    p = policy()
    paths = (git(repo, "diff", "--name-only", "-z", "HEAD", "--") +
             git(repo, "ls-files", "--others", "--exclude-standard", "-z"))
    return sorted({x.decode("utf-8") for x in paths.split(b"\0")
                   if x and eligible(x.decode("utf-8"), p)})


def version_check():
    for line in LOCK.read_text(encoding="utf-8").splitlines():
        if line.strip():
            name, version = line.split("==")
            require(importlib.metadata.version(name) == version,
                    "Graphify dependency version mismatch: " + name)
    require(importlib.metadata.version("graphifyy") == policy()["version"],
            "Graphify version mismatch")


def materialize(repo, rows, stage):
    """Use committed Git blobs, not ignored/untracked/worktree content."""
    proc = subprocess.Popen(["git", "-C", str(repo), "cat-file", "--batch"],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for row in rows:
            oid = row["blob"]
            proc.stdin.write(oid.encode() + b"\n")
            proc.stdin.flush()
            h = proc.stdout.readline().decode().strip().split()
            require(len(h) == 3 and h[:2] == [oid, "blob"], "Git blob unavailable")
            size = int(h[2])
            require(0 <= size <= 16*1024*1024, "source file cap")
            raw = proc.stdout.read(size)
            require(len(raw) == size and proc.stdout.read(1) == b"\n",
                    "incomplete Git blob")
            proof = hashlib.sha1(b"blob " + str(size).encode() + b"\0" + raw).hexdigest()
            require(proof == oid, "Git blob digest mismatch")
            dest = stage / row["path"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as f:
                f.write(raw)
        proc.stdin.close()
        require(proc.wait(timeout=10) == 0, "Git object reader failed")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        proc.stdout.close()
        if not proc.stdin.closed:
            proc.stdin.close()


def validate_graph(raw, rows):
    require(len(raw) <= MAX_GRAPH, "graph size cap")
    graph = json.loads(raw)
    require(graph.get("graph", {}).get("graphify_version") == policy()["version"],
            "graph producer version")
    nodes, edges = graph["nodes"], graph["links"]
    ids = {n["id"] for n in nodes}
    require(len(ids) == len(nodes), "duplicate graph node ID")
    paths = {r["path"] for r in rows}
    seen = {n["source_file"] for n in nodes if n.get("source_file")}
    require(seen <= paths, "node outside admitted source")
    for e in edges:
        require(e["source"] in ids and e["target"] in ids, "dangling graph edge")
        require(not e.get("source_file") or e["source_file"] in paths,
                "edge outside admitted source")
    return graph, sorted(paths - seen)


def summary(graph, rows, missing):
    by_file = Counter(n.get("source_file") for n in graph["nodes"])
    by_edge = Counter(e.get("source_file") for e in graph["links"])
    groups = Counter()
    for r in rows:
        path = r["path"]
        parts = path.split("/")
        key = "/".join(parts[:3]) if parts[0] == "research" else parts[0]
        groups[key] += by_file[path]
    lines = ["# BCE Graphify G01 — compact source index", "",
             "Read receipt.json first. Nodes/edges are navigation hints, not runtime proof.",
             "Use exact source paths and node IDs; confirm inferred edges in source.", "",
             "## Scope by component", "", "| Group | Nodes |", "|---|---:|"]
    lines += [f"| {k} | {v} |" for k,v in sorted(groups.items())]
    lines += ["", "## File index — node / edge counts", ""]
    lines += [f"- `{r['path']}` — {by_file[r['path']]} / {by_edge[r['path']]}" for r in rows]
    lines += ["", "## No modeled node", ""] + [f"- `{x}`" for x in missing]
    return ("\n".join(lines)+"\n").encode()


def focus(graph):
    """Small connector-readable active code map; full graph stays in gzip."""
    prefixes = ("app/", "research/bce-executable-memory/BCE-022-R2/",
                "research/bce-executable-memory/BCE-FCR015/",
                "research/mb2-neural/c17/", "research/mb2-neural/c24/",
                "research/mb2-neural/c25/")
    nodes = {n["id"]: n for n in graph["nodes"]}
    lines = ["# Active product focus — exact Graphify node IDs", "",
             "Use these paths for targeted source reads and local query/impact; "
             "all inferred relationships remain unqualified.", ""]
    for prefix in prefixes:
        lines += ["## " + prefix, ""]
        active = [n for n in nodes.values() if (n.get("source_file") or "").startswith(prefix)
                  and n.get("_callable") and not Path(n["source_file"]).name.startswith("test_")]
        for n in sorted(active,key=lambda n:(n["source_file"],n.get("source_location",""),n["id"])):
            lines.append(f"- `{n['id']}` — {n['source_file']}:{n.get('source_location','?')}")
        lines.append("")
    return ("\n".join(lines)+"\n").encode()


def safe_output(repo):
    root = Path(repo).absolute()
    for path in (root, root/"docs", root/OUTPUT):
        if os.path.lexists(path):
            st = path.lstat()
            require(path.is_dir() and not path.is_symlink() and
                    not getattr(st, "st_file_attributes", 0) & 0x400,
                    "linked/non-directory graph output")
    return root/OUTPUT


def write_owned(path, raw):
    # Replaces only an explicit generated file; no wildcard cleanup.
    path.parent.mkdir(parents=True, exist_ok=True)
    require(not path.is_symlink() and not path.parent.is_symlink(), "linked graph output")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    try:
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()


def seal(repo, head, rows, stage):
    """Seal one completed code-only run after rechecking every staged Git blob."""
    paths = {r["path"] for r in rows}
    manifest = json.loads((stage/"graphify-out"/"manifest.json").read_bytes())
    require(set(manifest) == paths, "Graphify manifest input mismatch")
    for row in rows:
        raw = (stage/row["path"]).read_bytes()
        require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
                == row["blob"], "scan input changed")
    require(inventory(repo) == (head, rows) and not dirty(repo),
            "source changed during graph extraction")
    raw = (stage/"graphify-out"/"graph.json").read_bytes()
    graph, missing = validate_graph(raw, rows)
    report = (stage/"graphify-out"/"GRAPH_REPORT.md").read_bytes()
    require(b"Token cost: 0 input" in report and b"0 output" in report,
            "nonzero or unavailable Graphify token receipt")
    packed = gzip.compress(raw, compresslevel=9, mtime=0)
    inputs = canonical(rows)
    artifacts = {"graph.json.gz": packed, "inputs.json": inputs,
                 "GRAPH_REPORT.md": report, "INDEX.md": summary(graph, rows, missing),
                 "ACTIVE_MAP.md": focus(graph)}
    counts = Counter(e.get("confidence","UNKNOWN") for e in graph["links"])
    receipt = {"schema": policy()["schema"], "source_commit": head,
               "source_tree_sha256": sha(inputs), "policy_sha256": sha(POLICY.read_bytes()),
               "lock_sha256": sha(LOCK.read_bytes()), "graphify_version": policy()["version"],
               "graph_sha256": sha(raw), "graph_bytes": len(raw), "files_admitted": len(rows),
               "files_with_nodes": len(rows)-len(missing), "files_without_nodes": missing,
               "nodes": len(graph["nodes"]), "multigraph_links": len(graph["links"]),
               "edge_confidence": dict(counts), "input_tokens": 0, "output_tokens": 0,
               "commands": ["extract . --code-only --no-cluster --max-workers 4",
                            "cluster-only . --no-label --no-viz"],
               "artifacts": {k: {"sha256": sha(v), "bytes": len(v)} for k,v in artifacts.items()}}
    out = safe_output(repo)
    for name, value in artifacts.items():
        write_owned(out/name,value)
    write_owned(out/"receipt.json",canonical(receipt))  # Publish identity last.
    return receipt


def check(repo):
    head, rows = inventory(repo)
    require(not dirty(repo), "STALE: dirty or untracked admitted source")
    out = safe_output(repo)
    receipt = json.loads((out/"receipt.json").read_bytes())
    require(receipt["schema"] == policy()["schema"] and
            receipt["graphify_version"] == policy()["version"] and
            receipt["policy_sha256"] == sha(POLICY.read_bytes()) and
            receipt["lock_sha256"] == sha(LOCK.read_bytes()), "STALE: policy or lock changed")
    inputs = canonical(rows)
    require(receipt["source_tree_sha256"] == sha(inputs)
            and (out/"inputs.json").read_bytes() == inputs, "STALE: selected source tree changed")
    require(set(receipt["artifacts"]) == {"graph.json.gz","inputs.json","GRAPH_REPORT.md",
                                        "INDEX.md","ACTIVE_MAP.md"}, "invalid receipt artifact set")
    for name, meta in receipt["artifacts"].items():
        raw = (out/name).read_bytes()
        require(len(raw) == meta["bytes"] and sha(raw) == meta["sha256"],
                "invalid artifact: " + name)
    with gzip.open(out/"graph.json.gz","rb") as f:
        graph_raw = f.read(MAX_GRAPH+1)
    require(len(graph_raw) == receipt["graph_bytes"] and sha(graph_raw) == receipt["graph_sha256"],
            "invalid graph digest")
    graph, missing = validate_graph(graph_raw, rows)
    require(receipt["nodes"] == len(graph["nodes"]) and
            receipt["multigraph_links"] == len(graph["links"]) and
            receipt["files_without_nodes"] == missing, "invalid graph counts")
    return receipt, graph_raw


def env_without_backends(home):
    # No inherited API keys, provider config, graph server or semantic backend.
    allowed = {"PATH","SYSTEMROOT","WINDIR","COMSPEC","PATHEXT","TEMP","TMP","TMPDIR",
               "LANG","LC_ALL","LC_CTYPE","TZ"}
    env = {k:v for k,v in os.environ.items() if k.upper() in allowed}
    env.update(HOME=str(home),USERPROFILE=str(home),PYTHONNOUSERSITE="1",
               PYTHONDONTWRITEBYTECODE="1")
    return env


def refresh(repo):
    try:
        current, _ = check(repo)
    except (OSError, ValueError, KeyError):
        pass
    else:
        print("FRESH: unchanged source tree; no extraction",current["source_tree_sha256"])
        return
    version_check()
    head, rows = inventory(repo)
    require(not dirty(repo), "commit admitted changes before refreshing")
    with tempfile.TemporaryDirectory(prefix="bce-graphify-") as tmp:
        temp = Path(tmp)
        stage, home = temp/"scan", temp/"home"
        stage.mkdir();home.mkdir()
        materialize(repo,rows,stage)
        env = env_without_backends(home)
        for args in (["extract",".","--code-only","--no-cluster","--max-workers",
                      str(policy()["max_workers"])],
                     ["cluster-only",".","--no-label","--no-viz"]):
            subprocess.run([sys.executable,"-m","graphify",*args],cwd=stage,env=env,check=True)
        print(json.dumps(seal(repo,head,rows,stage),indent=2))


def query(repo, action, text, seed=None):
    version_check()
    _, raw = check(repo)
    with tempfile.TemporaryDirectory(prefix="bce-graph-query-") as tmp:
        path = Path(tmp)/"graph.json"
        path.write_bytes(raw)
        args = (["query",text,"--budget",str(policy()["query_budget"]),"--depth",
                 str(policy()["query_depth"])] if action=="query" else
                ["affected",text,"--depth",str(policy()["query_depth"])])
        if action=="query" and seed:
            args += ["--seed",seed]
        return subprocess.run([sys.executable,"-m","graphify",*args,"--graph",str(path)],
                    cwd=tmp,env=env_without_backends(tmp)).returncode


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--repo",type=Path,default=ROOT)
    sub=parser.add_subparsers(dest="action",required=True)
    sub.add_parser("check");sub.add_parser("refresh")
    q=sub.add_parser("query");q.add_argument("text");q.add_argument("--seed")
    i=sub.add_parser("impact");i.add_argument("text")
    a=parser.parse_args()
    try:
        if a.action=="check":
            receipt,_=check(a.repo)
            print("FRESH",receipt["source_tree_sha256"],"source",receipt["source_commit"])
        elif a.action=="refresh":
            refresh(a.repo)
        else:
            return query(a.repo,a.action,a.text,getattr(a,"seed",None))
        return 0
    except (OSError,ValueError,KeyError,subprocess.CalledProcessError,
            importlib.metadata.PackageNotFoundError) as exc:
        print("G01 HOLD:",str(exc),file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())
