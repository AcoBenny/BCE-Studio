"""Paired native benchmarks that isolate the acquired rule and macros."""

import ctypes
import math
import shutil
import statistics
import time
from collections import Counter
from contextlib import ExitStack
from fractions import Fraction
from unittest.mock import patch

from common import B, S, P, Lab, digest, fresh_readback, identity, initialize, measure, millis, seed, typed, write_json
from catalog import CATALOG_SHA256
from controls import restore, revoke
from coordinator import Coordinator
from protocol import require
import adapter_r2

ARMS = ("unlearned", "rule_only", "rule_macro")
REPETITIONS = 3


def describe(values):
    ranked = sorted(values)
    if not ranked:
        return None
    return {"n": len(ranked), "p50": statistics.median(ranked),
            "p95_nearest_rank": ranked[math.ceil(0.95 * len(ranked)) - 1], "total": sum(ranked)}


def fixture():
    facts, cases = [], []
    for i, (voltage, resistance) in enumerate(((15, 4), (-11, 3), (0, 7), (19, 8), (9, None), (None, 5)), 1):
        entity = f"mb5_at_{i}"
        if voltage is not None:
            facts.append(["voltage", entity, str(voltage)])
        if resistance is not None:
            facts.append(["resistance", entity, str(resistance)])
        goal = ["power", entity, "?v"]
        matches = [] if voltage is None or resistance is None else [
            ["power", entity, str(Fraction(voltage * voltage, resistance))]]
        cases.append(("arithmetic", goal, matches))
    for i, (edges, target) in enumerate((("ab bc", "c"), ("ab bc cd", "d"), ("ab ba ac", "c"),
                                        ("ab bc cb cd", "d"), ("ab cb", "c"), ("ba cb", "c")), 1):
        prefix = f"mb5_gt_{i}"
        links = [tuple(edge) for edge in edges.split()]
        facts.extend(["edge", prefix + a, prefix + b] for a, b in links)
        used = set()
        queue = [b for a, b in links if a == "a"]
        while queue:
            node = queue.pop(0)
            if node not in used:
                used.add(node)
                queue.extend(b for a, b in links if a == node)
        goal = ["reach", prefix + "a", prefix + target]
        cases.append(("graph", goal, [goal] if target in used else []))
    return facts, cases


def working_set():
    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [
            (name, ctypes.c_size_t) for name in (
                "peak_ws", "ws", "peak_pool_paged", "pool_paged", "peak_pool_nonpaged",
                "pool_nonpaged", "page", "peak_page")]

    memory = Counters()
    memory.cb = ctypes.sizeof(memory)
    process = ctypes.c_void_p(-1)
    if ctypes.windll.psapi.GetProcessMemoryInfo(process, ctypes.byref(memory), memory.cb):
        return memory.ws
    return None


def depth(proof):
    if not proof:
        return None
    parents = {tuple(row["atom"]): row["parents"] for row in proof}
    known = {}

    def levels(atom):
        key = tuple(atom)
        if key not in known:
            known[key] = 1 + max((levels(node) for node in parents[key]), default=0)
        return known[key]

    return max(levels(atom) for atom in parents)


def observe_query(lab, goal):
    observed = []
    original = adapter_r2.run_session

    def observe(*args, **kwargs):
        receipt = original(*args, **kwargs)
        observed.append({"spawn_done_ms": receipt.get("io", {}).get("spawn_done_ms"),
                         "cpu_s": receipt.get("job_user_cpu_s"),
                         "job_commit_limit_bytes": receipt.get("limits", {}).get("commit_bytes")})
        return receipt

    with patch.object(adapter_r2, "run_session", observe):
        started = time.monotonic()
        answer = lab.query(goal)
        elapsed = millis(started)
    require(len(observed) == 1, "Expected one measured native session per query")
    return answer, elapsed, observed[0]


def train(exe, root, checks):
    paths = {arm: root / arm for arm in ARMS}
    start = time.monotonic()
    with Lab(initialize(paths["unlearned"]), exe) as lab:
        seed(lab, [["voltage", "mb5_seed_u", "10"], ["resistance", "mb5_seed_u", "2"],
                   ["edge", "mb5_seed_a", "mb5_seed_b"], ["edge", "mb5_seed_b", "mb5_seed_c"]],
             ("ohm-current", "reach-direct", "reach-recursive"))
        start_state = identity(lab)
    training = {"shared_rules_and_facts_ms": millis(start)}
    shutil.copytree(paths["unlearned"], paths["rule_only"])
    start = time.monotonic()
    with Lab(paths["rule_only"], exe) as lab:
        checks.check("rule-only arm starts at the same revision", identity(lab) == start_state)
        coordinator = Coordinator(lab)
        permit = coordinator.preauthorize(CATALOG_SHA256, ["power-v1"], ["rule"], 1, confirm=True)
        applied = coordinator.auto_step(["power", "mb5_seed_u", "?v"], permit)
        checks.check("frozen power rule admitted with proof",
                     (applied.get("feedback") or {}).get("resolved") is True,
                     evidence=applied.get("gap"))
        power_cell = next(key for key, body in B.read_cells(lab.open()[1], S.SC).items()
                          if body["kind"] == "rule" and body["head"][0] == "power")
        rule_state = identity(lab)
    training["incremental_power_rule_ms"] = millis(start)
    shutil.copytree(paths["rule_only"], paths["rule_macro"])
    start = time.monotonic()
    macros = []
    with Lab(paths["rule_macro"], exe) as lab:
        checks.check("macro arm starts with identical acquired rule", identity(lab) == rule_state)
        coordinator = Coordinator(lab)
        for goal in (["power", "mb5_seed_u", "?v"], ["reach", "mb5_seed_a", "mb5_seed_c"]):
            revision = lab.open()[0]
            candidates = lab.clues(revision, goal[0])["candidates"]
            chosen = next((item for item in candidates if all(atom[0] != goal[0] for atom in item["macro"]["body"])),
                          None)
            if chosen is None and goal[0] == "reach":
                chosen = next((item for item in candidates if all(atom[0] == "edge" for atom in item["macro"]["body"])),
                              None)
            checks.check("existing explicit " + goal[0] + " structure available", chosen is not None)
            preview = lab.consolidate_preview(revision, chosen["id"], goal)
            observed = coordinator.consolidate(revision, chosen["id"], goal, preview["digest"], confirm=True)
            checks.check("macro exact unfolding and native witness " + goal[0], observed["resolved"])
            macros.append(chosen["id"])
    training["incremental_macro_ms"] = millis(start)
    return paths, training, power_cell, macros


def compare(exe, root, checks, deadline):
    paths, training, power_rule, macros = train(exe, root, checks)
    facts, cases = fixture()
    evidence = []
    sample_start = time.monotonic()
    snapshots = {}
    with ExitStack() as stack:
        stack.callback(write_json, root / "b1-rows.local.json", evidence)
        labs = {arm: stack.enter_context(Lab(path, exe)) for arm, path in paths.items()}
        for arm, lab in labs.items():
            seed(lab, facts)
            snapshots[arm] = measure(lab)
        for repetition in range(REPETITIONS):
            for index, (family, goal, matches) in enumerate(cases):
                offset = (index + repetition) % len(ARMS)
                for arm in ARMS[offset:] + ARMS[:offset]:
                    require(time.monotonic() < deadline, "Total MB5 wall budget")
                    lab = labs[arm]
                    expected = matches if family != "arithmetic" or arm != "unlearned" else []
                    result, wall, native = observe_query(lab, goal)
                    status = "OK" if expected else "UNKNOWN"
                    same = result["status"] == status and sorted(result["matches"]) == sorted(expected)
                    proof_ids = {node["cell"] for node in result["proof"]}
                    evidence.append({"case": index + 1, "family": family, "arm": arm, "repetition": repetition + 1,
                                     "status": result["status"], "shared_target_exact":
                                         result["status"] == ("OK" if matches else "UNKNOWN")
                                         and sorted(result["matches"]) == sorted(matches),
                                     "arm_expectation_exact": same, "verified": result["verified"],
                                     "wall_ms": wall, "native_startup_plus_ipc_ms": result["diagnostic"]["elapsed_ms"],
                                     "native_spawn_done_ms": native["spawn_done_ms"],
                                     "native_user_cpu_s": native["cpu_s"],
                                     "native_commit_limit_bytes": native["job_commit_limit_bytes"],
                                     "work": result["work"], "nodes": len(result["proof"]),
                                     "depth": depth(result["proof"]), "macro_in_native_proof": bool(proof_ids.intersection(macros)),
                                     "python_operator_working_set_bytes": working_set(),
                                     "proof_sha256": digest(result["proof"]), "matches": result["matches"]})
                    require(not result["verified"] or same, "Unexpected verified ablation result")
                    require(result["verified"] == (result["status"] == "OK"), "Ablation proof authority")
                    require(not result["verified"] or proof_ids and all(node["source"] for node in result["proof"]),
                            "Ablation provenance")
                    if arm == "rule_macro" and proof_ids.intersection(macros):
                        active = B.read_cells(lab.open()[1], S.SC)
                        for macro in proof_ids.intersection(macros):
                            P.macro_check(active[macro], active)
    checks.check("complete balanced ablation", len(evidence) == 108
                 and len({(row["arm"], row["case"], row["repetition"]) for row in evidence}) == 108)
    checks.check("status and proofs on the scope of each arm", all(row["arm_expectation_exact"] for row in evidence))
    with Lab(paths["rule_macro"], exe) as lab:
        target = ["power", "mb5_at_1", "?v"]
        saved = lab.open()[0]
        saved_identity = identity(lab)
        native_before = lab.query(target)
        preview = lab.cascade_preview(saved, power_rule)
        checks.check("power macro exact dependency cascade", macros[0] in preview["removed"])
        revoked = revoke(lab, power_rule)
        checks.check("revoked reason loses power proof", typed(lab, target, "UNKNOWN"))
        restored = restore(lab, saved)
        checks.check("restore reproduces native byte identity and proof", identity(lab)["db"] == saved_identity["db"]
                     and identity(lab)["sources"] == saved_identity["sources"]
                     and lab.query(target)["proof"] == native_before["proof"])
        post = identity(lab)
    reopened = fresh_readback(exe, paths["rule_macro"], target)
    checks.check("macro revision restart", reopened["identity"] == post and reopened["proof"] == native_before["proof"])
    comparisons = {}
    for phase in ("first", "later_fresh_process", "all"):
        observed = [row for row in evidence if phase == "all" or (row["repetition"] == 1) == (phase == "first")]
        pairs = {}
        for row in observed:
            pairs.setdefault((row["case"], row["repetition"]), {})[row["arm"]] = row
        comparable = [(arms["rule_only"], arms["rule_macro"]) for arms in pairs.values()
                      if arms["rule_only"]["shared_target_exact"] and arms["rule_macro"]["shared_target_exact"]]
        right, left = ([item[index] for item in comparable] for index in (1, 0))
        wall_left = describe([row["wall_ms"] for row in left])
        wall_right = describe([row["wall_ms"] for row in right])
        work_left = describe([row["work"] for row in left if row["work"] is not None])
        work_right = describe([row["work"] for row in right if row["work"] is not None])
        denominator = wall_left["p50"] if wall_left else 0
        gain = statistics.median(l["wall_ms"] - r["wall_ms"] for l, r in comparable) if comparable else None
        comparisons[phase] = {"paired_n": len(comparable), "rule_only_wall_ms": wall_left,
                              "rule_macro_wall_ms": wall_right, "rule_only_work": work_left, "rule_macro_work": work_right,
                              "wall_reduction_fraction": gain / denominator if denominator and gain is not None else None,
                              "work_reduction_fraction": 1 - work_right["p50"] / work_left["p50"]
                                  if work_left and work_right and work_left["p50"] else None,
                              "paired_median_difference_ms": gain,
                              "break_even_query_count": math.ceil(training["incremental_macro_ms"] / gain)
                                  if gain is not None and gain > 0 else None}
    summary = {}
    for arm in ARMS:
        rows = [row for row in evidence if row["arm"] == arm]
        summary[arm] = {"rows": len(rows), "exact_to_shared_target": sum(row["shared_target_exact"] for row in rows),
                        "verified": sum(row["verified"] for row in rows), "statuses": dict(Counter(r["status"] for r in rows)),
                        "macro_in_native_proof": sum(row["macro_in_native_proof"] for row in rows),
                        "native_startup_plus_ipc_ms": describe([row["native_startup_plus_ipc_ms"] for row in rows]),
                        "native_spawn_done_ms": describe([row["native_spawn_done_ms"] for row in rows
                                                          if row["native_spawn_done_ms"] is not None]),
                        "native_user_cpu_s": describe([row["native_user_cpu_s"] for row in rows
                                                      if row["native_user_cpu_s"] is not None]),
                        "native_commit_limit_bytes": sorted({row["native_commit_limit_bytes"] for row in rows
                                                            if row["native_commit_limit_bytes"] is not None}),
                        "proof_nodes": describe([row["nodes"] for row in rows if row["verified"]]),
                        "proof_depth": describe([row["depth"] for row in rows if row["depth"] is not None]),
                        "operator_working_set_bytes": describe([row["python_operator_working_set_bytes"]
                                                               for row in rows if row["python_operator_working_set_bytes"]]),
                        "storage": {key: value for key, value in snapshots[arm].items() if key != "revision"}}
    primary = comparisons["all"]
    signal = ((primary["work_reduction_fraction"] or 0) >= 0.20
              or (primary["wall_reduction_fraction"] or 0) >= 0.10)
    return ({"status": "PASS", "tasks": 12, "repetitions": 3, "rows": 108, "arms": summary,
             "acquisition_ms": training, "experiment_wall_ms": millis(sample_start),
             "macro_research_signal": "OBSERVED" if signal else "NOT_OBSERVED",
             "macro_signal_thresholds": {"work_reduction": 0.20, "query_wall_reduction": 0.10},
             "rule_only_additional_exact_rows": summary["rule_only"]["exact_to_shared_target"]
                 - summary["unlearned"]["exact_to_shared_target"],
             "comparisons": comparisons, "native_spawn_method": "R2 session measured from start to Popen return",
             "engine_process_peak_memory_bytes": None},
            paths, {saved: target, revoked: target, restored: target})
