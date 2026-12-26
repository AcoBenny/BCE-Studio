"""Fixed reference-retrieval pilot; measures serialized context bytes, not tokens."""
import json
from pathlib import Path
import statistics
import time

import retrieval as r

CASES = [
    ("macro", "docs/ann/brain.py", None, ["docs/ann/brain.py", "docs/ann/test_brain.py"]),
    ("macro", "docs/ann/test_brain.py", None, ["docs/ann/test_brain.py", "docs/ann/brain.py"]),
    ("macro", "app/alpha/diagnostic.py", None, ["app/alpha/diagnostic.py", "app/alpha/telemetry.py"]),
    ("macro", "app/alpha/telemetry.py", None, ["app/alpha/telemetry.py", "app/alpha/diagnostic.py"]),
    ("micro", "docs/ann/brain.py", "validate", ["docs/ann/brain.py", "validate"]),
    ("micro", "docs/ann/brain.py", "search", ["docs/ann/brain.py", "search"]),
    ("micro", "docs/ann/brain.py", "traverse", ["docs/ann/brain.py", "traverse"]),
    ("micro", "docs/ann/retrieval.py", "Session.retrieve", ["docs/ann/retrieval.py", "Session.retrieve"]),
    ("decision", "D-001", None, ["D-001"]),
    ("decision", "ANS-M02a", None, ["ANS-M02a"]),
    ("decision", "E-003", None, ["E-003"]),
    ("decision", "N-001", None, ["N-001"]),
]


def measure(payload, refs):
    raw = r.encode(payload)
    decoded = raw.decode()
    return dict(bytes=len(raw), refs_found=sum(ref in decoded for ref in refs), refs_total=len(refs))


def run(repo=r.ROOT):
    session = r.Session(repo)
    start = time.perf_counter()
    _, records, links = session.load_graph()
    graph_load_ms = round((time.perf_counter()-start)*1000, 3)
    checkpoint = r.source_bytes(session.repo, r.blob_id(
        session.repo, session.head, session.locator["checkpoint"])).decode()
    outcomes = []
    for mode, query, symbol, refs in CASES:
        started = time.perf_counter()
        if mode == "decision":
            raw = session.ledger
            # Existing graph excludes decision ledger; document fallback is explicit.
            gmm = {"checkpoint": checkpoint}
        else:
            record = records[query]
            source = r.source_bytes(session.repo, record["input"]["blob"]).decode()
            raw = {"path": query, "source": source}
            gmm = {"record": record,
                   "native_dependencies": [x for x in links["native_dependencies"] if query in x[:2]],
                   "cross": [x for x in links["cross"] if query in (x["source"], x["target"])]}
        baseline_ms = round((time.perf_counter()-started)*1000, 3)
        started = time.perf_counter()
        selected = session.retrieve(mode, query, symbol, budget=4096)
        query_ms = round((time.perf_counter()-started)*1000, 3)
        if selected["status"] not in ("OK", "PARTIAL"):
            raise ValueError(f"Pilot unavailable: {mode} {query} {selected}")
        # For micro, confirm actual exact source excerpt, not merely a name.
        if mode == "micro":
            assert any(x["kind"] == "source" and x["text"] for x in selected["items"])
        outcomes.append(dict(mode=mode, query=query, symbol=symbol, expected_refs=refs,
            raw=measure(raw,refs), gmm_only=measure(gmm,refs),
            selective=measure(selected,refs), omitted=selected["omitted"],
            baseline_ms=baseline_ms, query_ms=query_ms))
    summary = {}
    for mode in ("macro","micro","decision","all"):
        rows = [x for x in outcomes if mode == "all" or x["mode"] == mode]
        summary[mode] = {
            k: dict(median_bytes=statistics.median(x[k]["bytes"] for x in rows),
                    total_bytes=sum(x[k]["bytes"] for x in rows),
                    refs_found=sum(x[k]["refs_found"] for x in rows),
                    refs_total=sum(x[k]["refs_total"] for x in rows))
            for k in ("raw","gmm_only","selective")}
        summary[mode]["median_case_reduction_vs_gmm_pct"] = round(statistics.median(
            100*(1-x["selective"]["bytes"]/x["gmm_only"]["bytes"]) for x in rows),2)
    session.ensure_head()
    return dict(revision=session.head, graph_load_ms=graph_load_ms,
                context_budget_bytes=4096, token_count="NOT_RUN", model_answer_quality="NOT_RUN",
                gmm_decision_baseline="full checkpoint fallback (graph does not index ledger)",
                metric="serialized UTF-8 payload bytes and literal expected-reference recall; not disk I/O or model accuracy",
                outcomes=outcomes, summary=summary)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
