"""G02: incremental, committed-source micro index beside the canonical G01 graph."""
import argparse
import ast
from collections import Counter, defaultdict
import gzip
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile

import g01

SCHEMA = "BCE-GRAPHIFY-G02-1"
SHARDS = 8
ARTIFACTS = {"facts.json.gz", "CROSS_LAYER.json", "COVERAGE.json", "MICRO_INDEX.md"} | {
    f"symbols-{i}.md" for i in range(SHARDS)}
GENERATORS = ("g01.py", "g02.py", "policy.json", "requirements.txt")
MAX = 128 * 1024 * 1024


def extra(path):
    p = PurePosixPath(path)
    return (p.as_posix() == path and not p.is_absolute() and ".." not in p.parts
            and all(ord(c) >= 32 for c in path) and not any(c in path for c in "\\:")
            and ((path.startswith(("app/", "research/", "tools/"))
                  and not path.startswith("tools/graphify/")
                  and (p.suffix in (".html", ".cmd", ".bat", ".toml") or path.endswith(".yml.in")))
                 or (path.startswith("app/") and p.suffix == ".json")
                 or (path.startswith(".github/workflows/") and p.suffix in (".yml", ".yaml"))))


def selected(path):
    return extra(path) or g01.eligible(path, g01.policy())


def inventory(repo):
    head, rows = g01.inventory(repo)
    for entry in g01.git(repo, "ls-tree", "-r", "-z", head).split(b"\0"):
        if not entry:
            continue
        meta, name = entry.split(b"\t", 1)
        path = name.decode()
        if extra(path):
            mode, kind, oid = meta.decode().split()
            g01.require(kind == "blob" and mode in ("100644", "100755"), "nonordinary input")
            rows.append(dict(path=path, mode=mode, blob=oid))
    rows.sort(key=lambda r: r["path"])
    g01.require(len({r["path"].casefold() for r in rows}) == len(rows), "path collision")
    dirty = g01.git(repo, "diff", "--name-only", "-z", "HEAD") + g01.git(
        repo, "ls-files", "--others", "--exclude-standard", "-z")
    g01.require(not any(selected(p.decode()) or p.decode() in
                        {"tools/graphify/" + x for x in GENERATORS}
                        for p in dirty.split(b"\0") if p), "STALE: dirty inputs or generator")
    return head, rows


def fingerprint():
    return g01.sha(g01.canonical({
        "schema": SCHEMA, "python": list(sys.version_info[:2]),
        "generators": {x: g01.sha(Path(__file__).with_name(x).read_bytes()) for x in GENERATORS}}))


def dotted(n):
    if isinstance(n, ast.Name):
        return n.id
    if isinstance(n, ast.Attribute):
        return dotted(n.value) + "." + n.attr
    return "<dynamic>"


def literal(n):
    return n.value if isinstance(n, ast.Constant) and isinstance(n.value, str) else None


def route(n):
    s = literal(n)
    return s if s and re.fullmatch(r"/[A-Za-z0-9_/-]*", s) else None


def strings(n, constants):
    if isinstance(n, (ast.Tuple, ast.List, ast.Set)):
        values = [literal(x) for x in n.elts]
        return set(values) if all(x is not None for x in values) else set()
    if isinstance(n, ast.Name):
        return constants.get(n.id, set())
    if isinstance(n, ast.Call) and dotted(n.func) in ("frozenset", "set") and len(n.args) == 1:
        return strings(n.args[0], constants)
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.BitOr):
        return strings(n.left, constants) | strings(n.right, constants)
    return set()


class PythonFacts(ast.NodeVisitor):
    def __init__(self):
        self.scope = []
        self.f = dict(symbols=[], calls=[], imports=[], bindings=[], routes=[], operations=[])
        self.constants = {}

    def add(self, key, n, **fields):
        self.f[key].append(dict(line=n.lineno, col=n.col_offset,
                                scope=".".join(self.scope), **fields))

    def definition(self, n):
        q = ".".join(self.scope + [n.name])
        args = getattr(n, "args", None)
        params = ([a.arg for a in args.posonlyargs + args.args + args.kwonlyargs]
                  + [a.arg for a in (args.vararg, args.kwarg) if a]) if args else []
        self.add("symbols", n, name=n.name, qualified=q, kind=type(n).__name__,
                 end=n.end_lineno, params=params,
                 decorators=[d.lineno for d in n.decorator_list])
        self.scope.append(n.name)
        self.generic_visit(n)
        self.scope.pop()

    visit_FunctionDef = visit_AsyncFunctionDef = visit_ClassDef = definition

    def visit_Call(self, n):
        self.add("calls", n, target=dotted(n.func))
        self.generic_visit(n)

    def visit_Import(self, n):
        for a in n.names:
            self.add("imports", n, module=a.name, name="", alias=a.asname)
    def visit_ImportFrom(self, n):
        for a in n.names:
            self.add("imports", n, module="." * n.level + (n.module or ""),
                     name=a.name, alias=a.asname)

    def visit_Assign(self, n):
        for t in n.targets:
            name = dotted(t)
            if name != "<dynamic>":
                self.add("bindings", n, name=name)
            if not self.scope and isinstance(t, ast.Name):
                vals = strings(n.value, self.constants)
                if vals:
                    self.constants[t.id] = vals
            if name in ("operations", "self.operations"):
                values = (strings(n.value.body, self.constants) | strings(n.value.orelse, self.constants)
                          if isinstance(n.value, ast.IfExp) else strings(n.value, self.constants))
                self.add("operations", n, values=sorted(values))
        self.generic_visit(n)

    def visit_DictComp(self, n):
        if isinstance(n.key, ast.BinOp) and isinstance(n.key.op, ast.Add):
            prefix = route(n.key.left)
            if prefix:
                self.add("routes", n, value=prefix, kind="prefix",
                         source=[dotted(g.iter) for g in n.generators])
        self.generic_visit(n)

    def visit_Compare(self, n):
        if dotted(n.left) == "self.path":
            for c in n.comparators:
                if route(c):
                    self.add("routes", n, value=route(c), kind="literal")
        self.generic_visit(n)


class HTMLFacts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.records = []
    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k == "id" and v:
                self.records.append(dict(kind="id", value=v, line=self.getpos()[0]))
            if (tag, k) in (("script", "src"), ("link", "href")) and v and re.fullmatch(
                    r"/?[A-Za-z0-9_./-]+", v):
                self.records.append(dict(kind="asset", value=v, line=self.getpos()[0]))


def js_facts(raw):
    from tree_sitter import Language, Parser
    import tree_sitter_javascript
    tree = Parser(Language(tree_sitter_javascript.language())).parse(raw)
    facts = dict(symbols=[], calls=[])
    def val(n):
        return raw[n.start_byte:n.end_byte].decode("utf-8", "replace")
    def walk(n, scope=""):
        line, col = n.start_point
        if n.type in ("function_declaration", "function_expression", "arrow_function",
                      "method_definition", "generator_function_declaration"):
            name = n.child_by_field_name("name")
            parent = n.parent
            if not name and parent and parent.type in ("variable_declarator", "assignment_expression"):
                name = parent.child_by_field_name("name") or parent.child_by_field_name("left")
            # Avoid literal values in arbitrary expressions.
            label = val(name) if name and name.type in ("identifier", "property_identifier") else f"<callback@{line+1}:{col}>"
            scope = ".".join(filter(None, (scope, label)))
            facts["symbols"].append(dict(name=label, qualified=scope, kind=n.type,
                                         line=line+1, col=col, end=n.end_point[0]+1))
        if n.type == "call_expression":
            target = n.child_by_field_name("function")
            args = n.child_by_field_name("arguments")
            if target:
                name = val(target) if target.type in ("identifier", "member_expression") else "<dynamic>"
                if not re.fullmatch(r"[A-Za-z_$][\w$.]*", name):
                    name = "<dynamic>"
                record = dict(target=name, line=line+1, col=col, scope=scope)
                if name in ("$", "document.getElementById", "call", "request", "fetch") and args and args.named_children:
                    first = args.named_children[0]
                    if first.type == "string" and re.fullmatch(r"""["'][A-Za-z0-9_/-]+["']""", val(first)):
                        record["literal"] = val(first)[1:-1]
                    elif first.type == "binary_expression":
                        left = first.child_by_field_name("left")
                        if left and re.fullmatch(r"""["']/[A-Za-z0-9_/-]+["']""", val(left)):
                            record["prefix"] = val(left)[1:-1]
                facts["calls"].append(record)
        for child in n.named_children:
            walk(child, scope)
    walk(tree.root_node)
    return dict(status="PARSE_ERROR" if tree.root_node.has_error else "JS_AST", **facts)


def extract(path, raw):
    try:
        suffix = PurePosixPath(path).suffix
        if suffix in (".py", ".pyi"):
            visitor = PythonFacts()
            visitor.visit(ast.parse(raw, filename=path))
            return dict(status="PYTHON_AST", **visitor.f)
        if suffix in (".js", ".mjs", ".cjs", ".jsx"):
            return js_facts(raw)
        if suffix == ".html":
            parser = HTMLFacts()
            parser.feed(raw.decode("utf-8"))
            return dict(status="HTML_STRUCTURE", html=parser.records)
        if suffix == ".json":
            obj = json.loads(raw)
            return dict(status="CONFIG_KEYS", keys=sorted(obj) if isinstance(obj, dict) else [])
        if extra(path):
            # Config/launcher references only, never execute or copy commands/values.
            refs = []
            for i, line in enumerate(raw.decode("utf-8").splitlines(), 1):
                for match in re.finditer(r"(?<![\w/])(?:app|research|tools)/[\w./-]+", line):
                    refs.append(dict(line=i, value=match.group()))
            return dict(status="CONFIG_REFERENCES", references=refs)
        return dict(status="G01_NATIVE_ONLY")
    except (SyntaxError, UnicodeError, ValueError, RecursionError):
        return dict(status="PARSE_ERROR")


def reconcile(rows, old, load):
    result, reused = {}, 0
    for row in rows:
        path = row["path"]
        if path in old and old[path]["input"] == row:
            result[path] = old[path]
            reused += 1
        else:
            result[path] = dict(input=row, facts=load(row))
    return result, dict(parsed=len(rows)-reused, reused=reused, removed=len(set(old)-set(result)))


def links_and_coverage(records, graph):
    native = defaultdict(list)
    byid = {n["id"]: n for n in graph["nodes"]}
    for n in byid.values():
        if n.get("source_file"):
            native[n["source_file"]].append(n)
    dependencies = set()
    for e in graph["links"]:
        a, b = (byid[e[k]].get("source_file") for k in ("source", "target"))
        if a and b and a != b:
            dependencies.add((a, b, e["relation"], e.get("confidence", "UNKNOWN")))
    cross = []
    coverage = dict(total=0, matched=0, unmatched=[], by_file={})
    ids, assets, routes, ops, calls = defaultdict(list), [], defaultdict(list), defaultdict(list), []
    for path, rec in records.items():
        f = rec["facts"]
        if f["status"] == "PYTHON_AST":
            lookup = defaultdict(set)
            for n in native[path]:
                label = n.get("label", "").removesuffix("()").lstrip(".")
                m = re.fullmatch(r"L(\d+)(?:-L?\d+)?", n.get("source_location") or "")
                if m:
                    lookup[label].add(int(m[1]))
            total = matched = 0
            for s in f["symbols"]:
                total += 1
                hits = lookup[s["name"]] & set([s["line"]] + s["decorators"])
                if hits:
                    matched += 1
                else:
                    coverage["unmatched"].append(dict(path=path, name=s["qualified"], line=s["line"]))
            coverage["total"] += total
            coverage["matched"] += matched
            coverage["by_file"][path] = dict(total=total, matched=matched)
        for h in f.get("html", []):
            (ids[h["value"]] if h["kind"] == "id" else assets).append((path, h))
        for r in f.get("routes", []):
            routes[r["value"]].append((path, r))
        for op in f.get("operations", []):
            for value in op["values"]:
                ops[value].append((path, op))
        if f["status"] == "JS_AST":
            calls.extend((path, c) for c in f["calls"] if c.get("literal") or c.get("prefix"))
        for ref in f.get("references", []):
            if ref["value"] in records:
                cross.append(dict(source=path, line=ref["line"], target=ref["value"],
                                  relation="config_reference", confidence="EXACT_LITERAL"))
    def edge(path, line, target, target_line, relation, confidence, detail):
        cross.append(dict(source=path, line=line, target=target, target_line=target_line,
                          relation=relation, confidence=confidence, detail=detail))
    for path, a in assets:
        target = str(PurePosixPath(path).parent / a["value"].lstrip("/"))
        if target in records:
            edge(path,a["line"],target,1,"html_asset","CANDIDATE" if a["value"].startswith("/") else "EXACT_LITERAL",a["value"])
    for path, c in calls:
        value = c.get("literal")
        if c["target"] in ("$", "document.getElementById") and value:
            for target, h in ids[value]:
                if PurePosixPath(path).parent == PurePosixPath(target).parent:
                    edge(path,c["line"],target,h["line"],"dom_id","CANDIDATE",value)
        if c["target"] in ("request", "fetch") and value:
            for target, r in routes[value]:
                edge(path,c["line"],target,r["line"],"http_literal","CANDIDATE",value)
        if c["target"] == "call" and value:
            # Only prefixes observed in the same JS source and service dictionary.
            for p, dispatch in calls:
                prefix = dispatch.get("prefix")
                if p != path or not prefix or dispatch["target"] != "request":
                    continue
                for target, r in routes[prefix]:
                    if r["kind"] == "prefix" and r["source"] == ["adapter.operations"]:
                        edge(path,c["line"],target,r["line"],"http_dispatch","CANDIDATE",prefix+value)
                        for adapter, op in ops[value]:
                            edge(target,r["line"],adapter,op["line"],"adapter_operation","CANDIDATE",value)
    # Unique canonical links, independent of input enumeration and previous graph.
    cross = [json.loads(x) for x in sorted({g01.canonical(x).decode() for x in cross})]
    coverage["unmatched_count"] = len(coverage["unmatched"])
    coverage["parse_errors"] = [p for p, r in records.items() if r["facts"]["status"] == "PARSE_ERROR"]
    return dict(cross=cross, native_dependencies=[list(x) for x in sorted(dependencies)]), coverage, native


def output(repo):
    path = g01.safe_output(repo) / "g02"
    if path.exists() or path.is_symlink():
        g01.require(path.is_dir() and not path.is_symlink() and
                    not getattr(path.lstat(),"st_file_attributes",0) & 0x400, "linked G02 output")
    return path


def read_artifacts(out):
    receipt = json.loads((out/"receipt.json").read_bytes())
    g01.require(receipt["schema"] == SCHEMA and set(receipt["artifacts"]) == ARTIFACTS, "bad G02 receipt")
    values = {}
    for name, digest in receipt["artifacts"].items():
        p = out/name
        g01.require(p.is_file() and not p.is_symlink() and
                    not getattr(p.lstat(),"st_file_attributes",0) & 0x400, "linked/missing artifact")
        raw = p.read_bytes()
        g01.require(g01.sha(raw) == digest, "bad artifact: "+name)
        values[name] = raw
    with gzip.open(out/"facts.json.gz","rb") as stream:
        raw = stream.read(MAX+1)
    g01.require(len(raw) <= MAX, "facts cap")
    records = json.loads(raw)
    g01.require(g01.sha(g01.canonical([r["input"] for _,r in sorted(records.items())])) ==
                receipt["inventory_sha256"], "cache inventory mismatch")
    return receipt, records, values


def check(repo):
    _, rows = inventory(repo)
    g1, _ = g01.check(repo)
    r, records, values = read_artifacts(output(repo))
    g01.require(r["extractor"] == fingerprint() and r["inventory_sha256"] == g01.sha(g01.canonical(rows))
                and r["g01_graph_sha256"] == g1["graph_sha256"], "STALE: G02 source/producer/G01")
    return r, records, values


def render(records, links, coverage, native):
    shards = [["# Micro symbols (source line ranges; G01 IDs where available)", ""] for _ in range(SHARDS)]
    index = ["# G02 micro index", "", "Choose file and shard line, then consult exact committed source.", ""]
    for path, rec in sorted(records.items()):
        f = rec["facts"]
        i = int(g01.sha(path.encode())[:8],16) % SHARDS
        lines = shards[i]
        index.append(f"- `{path}` — [symbols-{i}.md#L{len(lines)+1}](symbols-{i}.md#L{len(lines)+1}) / {f['status']} / {len(f.get('symbols',[]))} micro symbols")
        lines.extend([f"## {path}", ""])
        for s in f.get("symbols", []):
            lines.append(f"- L{s['line']}–{s['end']}:{s['col']} `{s['qualified']}` ({s['kind']})")
        for n in sorted(native[path], key=lambda n:n["id"]):
            lines.append(f"- {n.get('source_location') or '?'} G01 `{n['id']}`")
        lines.append("")
    return {"facts.json.gz":gzip.compress(g01.canonical(records),mtime=0),
            "CROSS_LAYER.json":g01.canonical(links),"COVERAGE.json":g01.canonical(coverage),
            "MICRO_INDEX.md":("\n".join(index)+"\n").encode(),
            **{f"symbols-{i}.md":("\n".join(s)+"\n").encode() for i,s in enumerate(shards)}}


def refresh(repo):
    g01.version_check()
    try:
        r, _, _ = check(repo)
        print("FRESH: unchanged; no extraction",r["inventory_sha256"])
        return r
    except (OSError,ValueError,KeyError):
        pass
    head, rows = inventory(repo)
    producer = fingerprint()
    g01.refresh(repo)
    g1, raw = g01.check(repo)
    out = output(repo)
    old = {}
    try:
        previous, cached, _ = read_artifacts(out)
        if previous["extractor"] == producer:
            old = cached
    except (OSError,ValueError,KeyError):
        pass
    changed = [r for r in rows if r["path"] not in old or old[r["path"]]["input"] != r]
    with tempfile.TemporaryDirectory(prefix="bce-g02-") as tmp:
        stage = Path(tmp)
        g01.materialize(repo, changed, stage)
        records, counts = reconcile(rows, old, lambda row: extract(row["path"],(stage/row["path"]).read_bytes()))
    links, coverage, native = links_and_coverage(records,json.loads(raw))
    artifacts = render(records,links,coverage,native)
    g01.require(inventory(repo) == (head,rows) and fingerprint() == producer and
                g01.check(repo)[0]["graph_sha256"] == g1["graph_sha256"], "inputs changed during refresh")
    r = dict(schema=SCHEMA,source_commit=head,extractor=producer,
             inventory_sha256=g01.sha(g01.canonical(rows)),g01_graph_sha256=g1["graph_sha256"],
             files=len(rows),statuses=dict(Counter(x["facts"]["status"] for x in records.values())),
             incremental=counts,python_symbols=coverage["total"],python_matched=coverage["matched"],
             cross_links=len(links["cross"]),native_file_dependencies=len(links["native_dependencies"]),
             artifacts={k:g01.sha(v) for k,v in artifacts.items()})
    for name, data in artifacts.items():
        g01.write_owned(out/name,data)
    g01.write_owned(out/"receipt.json",g01.canonical(r))
    check(repo)
    return r


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path,default=g01.ROOT)
    sub = parser.add_subparsers(dest="action",required=True)
    for action in ("check","refresh"):
        sub.add_parser(action)
    for action in ("file","impact"):
        sub.add_parser(action).add_argument("path")
    args = parser.parse_args()
    try:
        if args.action == "refresh":
            print(json.dumps(refresh(args.repo),indent=2))
        else:
            r, records, values = check(args.repo)
            if args.action == "check":
                print("FRESH G02",json.dumps(r))
            else:
                g01.require(args.path in records,"unknown indexed path")
                links = json.loads(values["CROSS_LAYER.json"])
                relevant = [x for x in links["cross"] if args.path in (x["source"],x["target"])]
                deps = [x for x in links["native_dependencies"] if args.path in x[:2]]
                result = dict(cross=relevant,native_dependencies=deps)
                if args.action == "file":
                    result["record"] = records[args.path]
                print(json.dumps(result,indent=2))
    except (OSError,ValueError,KeyError,ImportError) as exc:
        print("G02 HOLD:",exc,file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
