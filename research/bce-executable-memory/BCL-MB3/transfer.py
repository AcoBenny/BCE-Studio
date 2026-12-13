"""Transfer and executable compression on visible, author-held synthetic cases."""

import argparse
import json
import statistics
import time
from collections import Counter, deque
from fractions import Fraction
from pathlib import Path

from catalog import CATALOG, CATALOG_SHA256
from coordinator import C, ENGINE_SHA256, Lab, S, Coordinator, digest, initialize, need

ELECTRICAL = (("0", "7"), ("-3", "4"), ("5/2", "2/3"), ("7", "3"), ("1/2", "3/5"), ("11", "7"))
GRAPH = (
    ([(0, 1), (1, 2)], 0, 2),
    ([(0, 1), (1, 2), (2, 3)], 0, 3),
    ([(0, 1), (1, 2), (2, 3), (3, 4)], 0, 4),
    ([(0, 1), (1, 2)], 2, 0),
    ([(0, 1), (1, 2), (2, 0)], 0, 0),
    ([(0, 1), (2, 3)], 0, 3),
)


def graph_oracle(edges, origin, destination):
    queue = deque(b for a, b in edges if a == origin)
    seen = set()
    while queue:
        node = queue.popleft()
        if node == destination:
            return True
        if node not in seen:
            seen.add(node)
            queue.extend(b for a, b in edges if a == node)
    return False


def cases():
    facts, workload = [], []
    for i, (voltage, resistance) in enumerate(ELECTRICAL):
        entity = f"transfer_{i}"
        facts.extend([["voltage", entity, voltage], ["resistance", entity, resistance]])
        workload.append(("arithmetic", ["power", entity, "?v"], (voltage, resistance)))
    for i, (edges, origin, destination) in enumerate(GRAPH):
        names = {node: f"g{i}_{node}" for node in range(5)}
        facts.extend([["edge", names[a], names[b]] for a, b in edges])
        workload.append(("graph", ["reach", names[origin], names[destination]], (edges, origin, destination)))
    return facts, workload


def expect(family, goal, inputs):
    if family == "arithmetic":
        voltage, resistance = map(Fraction, inputs)
        return "OK", [[goal[0], goal[1], str(voltage ** 2 / resistance)]]
    return ("OK", [goal]) if graph_oracle(*inputs) else ("UNKNOWN", [])


def seed(lab, facts, rules=()):
    data = {"source": "synthetic MB3 transfer fixture", "facts": facts, "rules": list(rules)}
    return lab.commit(data, lab.preview(data)["digest"])


def measure(lab):
    rid, db, manifest = lab.open()
    state = lab.state()
    return {"revision": rid, "db_bytes": db.stat().st_size,
            "manifest_bytes": db.with_name("manifest.json").stat().st_size,
            "history_bytes": sum(file.stat().st_size for rev in lab.path.glob("rev-*")
                                 for file in rev.iterdir() if file.is_file()),
            "cells": state["total"], "active_rules": sum(
                row["active"] and row["body"]["kind"] == "rule" for row in state["cells"]),
            "active_macros": sum(row["active"] and row["body"]["kind"] == "macro" for row in state["cells"]),
            "ledger_records": len(manifest["learning"])}


def summarize(samples):
    times = (sorted(row["ms"] for row in samples))
    return {"cases": len(samples), "exact": sum(row["exact"] for row in samples),
            "verified_positive": sum(row["verified"] and row["exact"] for row in samples),
            "correct_abstentions": sum(row["status"] == "UNKNOWN" and row["exact"] for row in samples),
            "false_verified": sum(row["verified"] and not row["exact"] for row in samples),
            "observed_statuses": dict(Counter(row["status"] for row in samples)),
            "p50_ms": round(statistics.median(times), 4),
            "p95_nearest_rank_ms": round(times[(95 * len(times) + 99) // 100 - 1], 4)}


def transfer(exe, scratch, *, model_diagnostic=None):
    initial = [["voltage", "baseline", "12"], ["resistance", "baseline", "3"],
               ["edge", "seed_a", "seed_b"], ["edge", "seed_b", "seed_c"]]
    facts, workload = cases()
    fixture_rules = ("ohm-current", "reach-direct", "reach-recursive")
    rows = []
    with Lab(initialize(scratch / "learned"), exe) as learned, Lab(initialize(scratch / "unlearned"), exe) as baseline:
        for lab in (learned, baseline):
            seed(lab, initial, fixture_rules)
        co = Coordinator(learned)
        permit = co.preauthorize(CATALOG_SHA256, ["power-v1", "voltage-c0"], ["rule", "fact"], 2, confirm=True)
        power = ["power", "baseline", "?v"]
        start = time.monotonic()
        admission = co.auto_step(power, permit)
        need(admission["feedback"]["resolved"], "Controlled reviewed rule failed to resolve 48 W")
        acquisition_ms = round((time.monotonic() - start) * 1000, 3)
        before_compression = measure(learned)
        macro_data = {}
        for goal in (power, ["reach", "seed_a", "seed_c"]):
            rid = learned.open()[0]
            selected = next(row for row in learned.clues(rid, goal[0])["candidates"]
                            if all(atom[0] != goal[0] for atom in row["macro"]["body"]))
            started = time.monotonic()
            review = learned.consolidate_preview(rid, selected["id"], goal)
            feedback = co.consolidate(rid, selected["id"], goal, review["digest"], confirm=True)
            need(feedback["resolved"], "Macro feedback did not reproduce its original goal")
            macro_data[goal[0]] = {"cell_id": selected["id"], "dependency_ids": review["dependencies"],
                                  "byte_count": len(S.encode(selected["macro"])),
                                  "witness_nodes": len(review["proof"]),
                                  "acquisition_ms": round((time.monotonic() - started) * 1000, 3)}
        after_compression = measure(learned)
        need(after_compression["active_rules"] == before_compression["active_rules"],
             "Source rules disappeared during compression")
        hybrid = {"status": "NOT_RUN", "reason": "No successful local model artifact supplied"}
        if model_diagnostic:
            observed = json.loads((model_diagnostic / "qwen-diagnostic.json").read_bytes())
            if observed["status"] == "PASS_DIAGNOSTIC":
                raw = (model_diagnostic / "approved-representation.local.json").read_bytes()
                meta = CATALOG["voltage-c0"].record()
                need(C.sha(raw) == observed["proposal_sha256"] and observed["cloud_disabled"] is True
                     and observed["engine_sha256"] == ENGINE_SHA256
                     and observed["source_sha256"] == meta["source_sha256"]
                     and observed["contract_sha256"] == meta["contract_sha256"],
                     "Local extraction receipt mismatch")
                cost = {"calls": len(observed["attempts"]),
                        "tokens": sum(row["prompt_eval_count"] + row["eval_count"] for row in observed["attempts"]),
                        "elapsed_ms": sum(row["elapsed_ms"] for row in observed["attempts"])}
                applied = co.auto_step(["voltage", "c0", "?v"], permit, raw=raw, acquisition=cost)
                applied_answer = learned.query(["voltage", "c0", "?v"])
                need(applied["feedback"]["resolved"] and applied_answer["matches"] == [["voltage", "c0", "24"]],
                     "Model-derived representation failed native readback")
                hybrid = {"status": "PASS_SINGLE_REVIEWED_FACT", "acquisition": cost,
                          "verified": applied_answer["verified"], "matches": applied_answer["matches"],
                          "revision": learned.open()[0], "query_model_calls": 0}
            else:
                hybrid = {"status": "HOLD", "reason": "Local model diagnostic did not qualify"}
        # Introduce held-out entities and graphs after learning. The baseline
        # receives the same explicit premises in its own disposable fixture.
        for lab in (learned, baseline):
            for start in range(0, len(facts), 32):
                seed(lab, facts[start:start + 32])
        for phase in ("first_query", "repeat_query"):
            for index, (family, goal, inputs) in enumerate(workload, 1):
                t = time.monotonic()
                wanted, matches = expect(family, goal, inputs)
                rows.append(dict(case=index, family=family, arm="specialized_oracle", phase=phase,
                                 status=wanted, expected=wanted, actual=matches, expected_value=matches,
                                 exact=True, equivalent=True, verified=False, work=None, proof_nodes=None,
                                 model_calls=0, query_tokens=0, ms=(time.monotonic() - t) * 1000))
                for label, lab in (("unlearned", baseline), ("learned", learned)):
                    t = time.monotonic()
                    result = lab.query(goal)
                    exact = result["status"] == wanted and result["matches"] == matches
                    need(not result["verified"] or exact, "A false answer was verified")
                    if label == "learned":
                        need(exact and (result["verified"] == (wanted == "OK")), "Transfer case failed")
                    rows.append(dict(case=index, family=family, arm=label, phase=phase,
                                     status=result["status"], expected=wanted, actual=result["matches"],
                                     expected_value=matches, exact=exact, equivalent=exact,
                                     verified=result["verified"], work=result.get("work"),
                                     proof_nodes=len(result["proof"]), revision=result["revision"],
                                     model_calls=0, query_tokens=0, ms=(time.monotonic() - t) * 1000))
        new_goal = ["power", "transfer_1", "?v"]
        reused = learned.reuse(learned.open()[0], macro_data["power"]["cell_id"], new_goal)
        need(reused["verified"] and reused["matches"] == [["power", "transfer_1", "9/4"]],
             "Parameterized macro failed on the new entity")
        graph_goal = ["reach", "g0_0", "g0_2"]
        graph_reuse = learned.reuse(learned.open()[0], macro_data["reach"]["cell_id"], graph_goal)
        need(graph_reuse["verified"] and graph_reuse["matches"] == [graph_goal],
             "Parameterized graph composition failed on a new graph")
        summary = {phase: {arm: summarize([row for row in rows if row["phase"] == phase and row["arm"] == arm])
                           for arm in ("specialized_oracle", "unlearned", "learned")}
                   for phase in ("first_query", "repeat_query")}
        return {"status": "PASS_VISIBLE", "unique_cases": len(workload), "families": dict(Counter(
                    family for family, _, _ in workload)), "rows": rows, "summary": summary,
                "model_only": {"status": "NOT_RUN", "reason": "One targeted diagnostic, no paired model arm"},
                "hybrid": hybrid, "rule_acquisition": {"calls": 0, "tokens": 0, "elapsed_ms": acquisition_ms},
                "before_compression": before_compression, "after_compression": after_compression,
                "after_transfer": measure(learned), "macros": macro_data,
                "macro_transfer": {"power": reused["matches"], "graph": graph_reuse["matches"],
                                   "power_proof_sha256": digest(reused["proof"]),
                                   "graph_proof_sha256": digest(graph_reuse["proof"])}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--model-diagnostic", type=Path)
    args = parser.parse_args()
    args.work.mkdir()
    result = transfer(args.exe, args.work, model_diagnostic=args.model_diagnostic)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
