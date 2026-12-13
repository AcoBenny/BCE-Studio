"""Matched native MB6 session, routing and macro opportunity experiments."""

import math
import shutil
import statistics
import time
from collections import Counter
from unittest.mock import patch

from mb6_native import (B, S, Lab, MAX_WORK, POLICY, VERIFIER, binding, digest, initialize, millis,
                        one, require, sessions, status_matches)
from mb6_workload import PER_GOAL, REUSES, ROUNDS, make_lab, repeated, workloads
from coordinator import Coordinator
from common import C, fixture_body, fresh_readback, measure, seed
from controls import restore, revoke
from protocol import write_json


def describe(data):
    observed = sorted(x for x in data if x is not None)
    if not observed:
        return None
    return {"n": len(observed), "p50": statistics.median(observed), "p95": observed[math.ceil(0.95 * len(observed)) - 1],
            "total": sum(observed)}


def difference(baseline, changed):
    require(len(baseline) == len(changed) and baseline, "Matched comparison requires observations")
    wall0, wall1 = (describe([sample["wall_ms"] for sample in samples]) for samples in (baseline, changed))
    median_gain = statistics.median(a["wall_ms"] - b["wall_ms"] for a, b in zip(baseline, changed, strict=True))
    w0, w1 = (sum(sample["charged_work"] or 0 for sample in samples)
              if all(sample["charged_work"] is not None for sample in samples) else None
              for samples in (baseline, changed))
    return {"n": len(baseline), "baseline_wall_ms": wall0, "candidate_wall_ms": wall1,
            "paired_median_saving_ms": median_gain, "median_wall_reduction": median_gain / wall0["p50"],
            "p95_wall_regression": wall1["p95"] / wall0["p95"] - 1,
            "baseline_charged_work": w0, "candidate_charged_work": w1,
            "charged_work_reduction": 1 - w1 / w0 if w0 and w1 is not None else None}


def exact(row, case):
    return (status_matches(row) == (case["status"], sorted(case["matches"]))
            and row["verified"] is (case["status"] == "OK"))


def expect_group(result, cases):
    require(len(result["rows"]) == len(cases) and result["status"] == "OK",
            f"Native session incomplete: {result.get('reason')}")
    require(all(exact(row, case) for row, case in zip(result["rows"], cases, strict=True)),
            "Native status/matches or proof authority disagrees with development oracle")


def groups(lab, cases, arm, current):
    inputs = [(case["goal"], PER_GOAL, "auto") for case in cases]
    require(sum(item[1] for item in inputs) <= MAX_WORK, "Predeclared logical group work")
    begin = time.monotonic()
    if arm == "fresh":
        pieces = [sessions(lab, [item], expected=current) for item in inputs]
    else:
        pieces = [sessions(lab, inputs, cache=(arm == "cache_on"), expected=current)]
    rows = [row for part in pieces for row in part["rows"]]
    charges = [part["charged_work"] for part in pieces]
    return {"rows": rows, "status": "OK" if all(part["status"] == "OK" for part in pieces) else "HOLD",
            "reason": next((part.get("reason") for part in pieces if part["status"] == "HOLD"), None),
            "logical_goals": len(inputs), "frames": sum(part["frames"] for part in pieces),
            "processes": sum(part["processes"] for part in pieces), "allocated_work": sum(item[1] for item in inputs),
            "charged_work": sum(charges) if all(value is not None for value in charges) else None,
            "wall_ms": millis(begin) / len(inputs),
            "components": [{key: value for key, value in part.items() if key != "rows"} for part in pieces]}


def summarize_groups(groups_by_arm):
    report = {}
    for arm, records in groups_by_arm.items():
        rows = [row for record in records for row in record["rows"]]
        phases = [piece for record in records for piece in record["components"]]
        report[arm] = {"logical_goals": len(rows), "statuses": dict(Counter(row["status"] for row in rows)),
                       "native_frames": sum(record["frames"] for record in records),
                       "native_processes": sum(record["processes"] for record in records),
                       "charged_work": sum(row["charged_work"] for row in rows),
                       "proof_nodes": sum(row["proof_nodes"] for row in rows),
                       "proof_bytes": sum(row["proof_bytes"] for row in rows),
                       "cache_hits": dict(Counter(row["cache_type"] for row in rows if row["cache_type"])),
                       "native_session_ms": describe([item["native_session_ms"] for item in phases]),
                       "startup_ms": describe([item["spawn_done_ms"] for item in phases]),
                       "snapshot_copy_ms": describe([item["snapshot_copy_ms"] for item in phases]),
                       "proof_check_ms": describe([item["proof_check_ms"] for item in phases]),
                       "worker_peak_actual_bytes": None,
                       "wall_ms_per_goal_by_group": describe([record["wall_ms"] for record in records])}
    return report


def session_controls(lab, root, engine, holdout, checks):
    current = binding(lab)[0]
    subset = repeated(holdout)
    batch = sessions(lab, [(case["goal"], PER_GOAL, "auto") for case in subset],
                     cache=False, expected=current, native_batch=True)
    expect_group(batch, subset)
    checks.check("native batch has a verified complete result and charged shared budget",
                 batch["charged_work"] <= batch["allocated_work"] and batch["frames"] == 3)
    first = holdout[0]
    cold, _ = one(lab, first["goal"], budget=20, expected=current)
    warm = sessions(lab, [(first["goal"], 800, "auto"), (first["goal"], 20, "auto")],
                    cache=True, trace=True, expected=current)
    expect_group(warm, [first, first])
    checks.check("cached adequate proof may fit a smaller budget than cold native replay",
                 cold["status"] == "HOLD" and cold["charged_work"] is None
                 and warm["rows"][1]["cache_type"] == "exact" and warm["rows"][1]["charged_work"] <= 20)
    abort = sessions(lab, [(first["goal"], 1, "auto")], cache=False, native_batch=True, expected=current)
    checks.check("low-budget native batch abort has unknown charge and no accepted rows",
                 abort["status"] == "HOLD" and not abort["rows"] and abort["charged_work"] is None)
    checks.deny("combined work allowance enforced before spawn", lab,
                lambda: sessions(lab, [(first["goal"], 11000, "auto"), (first["goal"], 10000, "auto")]),
                "group work limit")
    checks.deny("unsupported predicate refused before spawn", lab,
                lambda: one(lab, ["unregistered", "mb6_witness", "?v"]), "Unsupported")
    checks.deny("forced undeclared route refused", lab,
                lambda: one(lab, first["goal"], route="automatic-model"), "Unsupported")
    with patch("mb6_native.run_session", return_value={"status": "HOLD", "reason": "injected transport loss"}) as inject:
        lost = sessions(lab, [(first["goal"], 800, "auto")], expected=current)
    checks.check("injected partial transport holds without replay",
                 lost["status"] == "HOLD" and lost["charged_work"] is None and not lost["rows"]
                 and inject.call_count == 1 and binding(lab)[0] == current)

    def tamper(arguments, requests, **_kwargs):
        from pathlib import Path
        path = Path(arguments[1])
        path.write_bytes(path.read_bytes() + b"x")
        return {"status": "HOLD", "reason": "injected disposable snapshot tamper"}

    with patch("mb6_native.run_session", side_effect=tamper):
        checks.deny("tampered disposable readback cannot produce an accepted result", lab,
                    lambda: one(lab, first["goal"], expected=current), "snapshot changed")

    with Lab(initialize(root / "revision"), engine) as changing:
        goal = ["voltage", "mb6_rebind", "?v"]
        old = binding(changing)[0]
        initial = sessions(changing, [(goal, 800, "auto")] * 2, cache=True, expected=old)
        checks.check("negative cached only within its actual immutable session",
                     [row["status"] for row in initial["rows"]] == ["UNKNOWN", "UNKNOWN"]
                     and initial["rows"][1]["cache_hit"])
        fact = ["voltage", "mb6_rebind", "17"]
        seed(changing, [fact])
        known = binding(changing)[0]
        checks.deny("old revision cannot serve a newly admitted fact", changing,
                    lambda: one(changing, goal, expected=old), "Stale")
        inform, _ = one(changing, goal, expected=known)
        checks.check("new fact observed cold and verified", inform["verified"] and inform["matches"] == [fact]
                     and not inform["cache_hit"])
        revoke(changing, digest(S.clean_fact(fact)))
        revoked = binding(changing)[0]
        checks.deny("revocation invalidates previously verified binding", changing,
                    lambda: one(changing, goal, expected=known), "Stale")
        deny, _ = one(changing, goal, expected=revoked)
        checks.check("revoked fact cannot use a positive cache entry", deny["status"] == "UNKNOWN" and not deny["cache_hit"])
        restore(changing, known["revision"])
        restored = binding(changing)[0]
        checks.deny("restored DB bytes still require a new revision binding", changing,
                    lambda: one(changing, goal, expected=known), "Stale")
        informed, _ = one(changing, goal, expected=restored)
        checks.check("restored fact has same bytes and newly verified receipt",
                     restored["db_sha256"] == known["db_sha256"] and restored["revision"] != known["revision"]
                     and informed["verified"] and informed["matches"] == [fact] and not informed["cache_hit"])

    with Lab(initialize(root / "negative"), engine) as negative:
        seed(negative, [["voltage", "mb6_conflicting", "2"], ["voltage", "mb6_conflicting", "3"]],
             ("ohm-current",))
        target = ["voltage", "mb6_conflicting", "?v"]
        report = sessions(negative, [(target, 800, "auto")] * 2, cache=True)
        checks.check("native conflicts stay complete and unverified", len(report["rows"]) == 2
                     and all(row["status"] == "CONFLICT" and not row["verified"] for row in report["rows"]))
    with Lab(initialize(root / "opposite"), engine) as opposite:
        seed(opposite, [["edge", "mb6_op_a", "mb6_op_b"]], ("reach-direct", "reach-recursive"))
        fixture_body(opposite, C.fact("!reach", "mb6_op_a", "mb6_op_z"))
        target = ["reach", "mb6_op_a", "mb6_op_z"]
        report = sessions(opposite, [(target, 800, "auto")] * 2, cache=True)
        checks.check("explicit contrary has no positive proof and is not dropped by routing",
                     len(report["rows"]) == 2 and all(row["status"] == "REFUTED" and not row["verified"]
                                                     and row["solver"] != "indexed_bfs" for row in report["rows"]))
    return {"native_batch": {key: batch[key] for key in ("charged_work", "frames", "native_session_ms", "wall_ms")},
            "low_budget": {"cold": cold["status"], "warm": warm["rows"][1]["status"], "warm_charge": warm["rows"][1]["charged_work"],
                           "cold_charge": cold["charged_work"], "aborted_batch_charge": abort["charged_work"]}}


def phase_a(engine, work, checks, deadline):
    work.mkdir()
    facts, training, holdout = workloads()
    write_json(work / "frozen-workload.local.json", {"training": training, "evaluation": holdout,
                                                    "repeated": repeated(holdout), "repetitions": ROUNDS, "budget": PER_GOAL})
    path = make_lab(work / "rules", engine, facts)
    results = {}
    with Lab(path, engine) as lab:
        current = binding(lab)[0]
        # Bound group size using cold receipts from the longest layered and cyclic wildcard fixtures.
        watch = [one(lab, case["goal"], expected=current)[1]["output_bytes"]
                 for case in holdout if case["id"] in ("e_g1", "e_g3")]
        estimate = max(watch) * len(repeated(holdout)) * 4
        checks.check("measured output guard admits the predeclared group without retries",
                     len(watch) == 2 and estimate <= 1024**2)
        for lane, cases in (("unique", holdout), ("repeated", repeated(holdout))):
            by_arm = {arm: [] for arm in ("fresh", "cache_off", "cache_on")}
            arms = tuple(by_arm)
            for repetition in range(ROUNDS):
                for arm in arms[repetition:] + arms[:repetition]:
                    require(time.monotonic() < deadline, "MB6 wall cap")
                    report = groups(lab, cases, arm, current)
                    by_arm[arm].append(report)
                    expect_group(report, cases)
            write_json(work / (lane + "-rows.local.json"), by_arm)
            results[lane] = {"arms": summarize_groups(by_arm),
                             "cached_vs_fresh": difference(by_arm["fresh"], by_arm["cache_on"]),
                             "uncached_session_vs_fresh": difference(by_arm["fresh"], by_arm["cache_off"])}
        checks.check("real native exact and ground/wildcard subsumption hits",
                     all(results["repeated"]["arms"]["cache_on"]["cache_hits"].get(key, 0) > 0
                         for key in ("exact", "subsumed"))
                     and not results["repeated"]["arms"]["cache_off"]["cache_hits"])
        checks.check("all three arms preserve exact status and typed proof authority",
                     results["repeated"]["arms"]["cache_on"]["logical_goals"] == 60
                     and results["unique"]["arms"]["fresh"]["logical_goals"] == 36)
        diagnostics = session_controls(lab, work, engine, holdout, checks)
        checks.check("comparison and adversarial checks did not change shared snapshot", binding(lab)[0] == current)
    speed = results["repeated"]["cached_vs_fresh"]
    return {"status": "PASS", **results, "diagnostics": diagnostics, "target_20_percent": (
        speed["median_wall_reduction"] >= .2 or (speed["charged_work_reduction"] or 0) >= .2),
        "distinct_goals": len(holdout), "repetitions": ROUNDS,
        "output_guard": {"cold_frame_bytes": watch, "conservative_group_bytes": estimate}}, path


class CostTable:
    """Session-only plan statistics. No answer contents are stored."""

    def __init__(self, identity):
        self.identity = identity
        self.stats = {}

    @staticmethod
    def key(case):
        return (case["family"], case["goal"][-1] == "?v" if case["family"] == "graph" else True)

    def train(self, case, rows):
        key = self.key(case)
        require(len(self.stats) < 64 or key in self.stats, "Policy class cap")
        volume = sum(len(items) for items in self.stats.values())
        require(volume < 128, "Policy receipt cap")
        entry = {route: {field: value for field, value in row.items()
                         if field in ("wall_ms", "charged_work", "solver", "identity")}
                 for route, row in rows.items()}
        require(all(row["identity"] == self.identity for row in entry.values()), "Calibration revision mismatch")
        self.stats.setdefault(key, []).append(entry)

    def choose(self, case, identity):
        default = {"route": "auto", "alternatives": ["auto", "horn"], "policy": POLICY, "verifier": VERIFIER,
                   "budget": PER_GOAL, "predicted_wall_ms": None, "predicted_work": None, "support": 0}
        if identity != self.identity:
            return {**default, "reason": "revision or provenance changed"}
        samples = self.stats.get(self.key(case), [])
        if len(samples) < 3:
            return {**default, "support": len(samples), "reason": "insufficient calibration for the class"}
        auto, horn = ([item[route] for item in samples] for route in ("auto", "horn"))
        comparison = difference(auto, horn)
        equal_route = all(a["solver"] == b["solver"] and a["charged_work"] == b["charged_work"]
                          for a, b in zip(auto, horn, strict=True))
        material = not equal_route and comparison["p95_wall_regression"] <= .1 and (
            comparison["median_wall_reduction"] >= .1 or (comparison["charged_work_reduction"] or 0) >= .2)
        selected = horn if material else auto
        return {**default, "route": "horn" if material else "auto",
                "support": len(samples), "predicted_wall_ms": statistics.median(x["wall_ms"] for x in selected),
                "predicted_work": statistics.median(x["charged_work"] for x in selected),
                "reason": "calibrated benefit" if material else "same actual solver/work or no material gain",
                "calibration": comparison}


def measure_one(lab, case, route, expected, *, trace=False, cap=PER_GOAL):
    row, evidence = one(lab, case["goal"], route=route, trace=trace, budget=cap, expected=expected)
    measured = {**row, "wall_ms": evidence["wall_ms"], "identity": expected,
                "requested_route": route, "startup_ms": evidence["spawn_done_ms"],
                "proof_check_ms": evidence["proof_check_ms"], "native_frames": evidence["frames"],
                "native_processes": evidence["processes"]}
    return measured


def profile(lab):
    identity, _, _, cells = binding(lab)
    counts = dict(Counter(body["kind"] for body in cells.values()))
    deps = {}
    for cell in cells.values():
        if cell["kind"] != "fact":
            deps.setdefault(cell["head"][0], set()).update(atom[0] for atom in cell["body"])
    sizes = {}
    for goal in deps:
        found, queue = {goal}, [goal]
        while queue:
            node = queue.pop()
            for parent in deps.get(node, ()):
                if parent not in found:
                    found.add(parent)
                    queue.append(parent)
        all_symbols = {symbol.lstrip("!") for symbol in found}
        sizes[goal] = 2 * len(all_symbols)
    reach = [body for body in cells.values() if body["kind"] != "fact" and body["head"][0] == "reach"]
    return identity, {"active_counts": counts, "signed_dependency_profile_sizes": sizes,
                      "reach_rule_count": len(reach), "all_reach_rules_plain": all(body["kind"] == "rule" for body in reach)}


def route_summary(records):
    return {name: {"n": len(items), "solvers": dict(Counter(row["solver"] for row in items)),
                   "statuses": dict(Counter(row["status"] for row in items)),
                   "wall_ms": describe([row["wall_ms"] for row in items]),
                   "startup_ms": describe([row["startup_ms"] for row in items]),
                   "proof_check_ms": describe([row["proof_check_ms"] for row in items]),
                   "proof_nodes": describe([row["proof_nodes"] for row in items]),
                   "charged_work": sum(row["charged_work"] for row in items)}
            for name, items in records.items()}


def phase_b(engine, work, rule_path, checks, deadline):
    work.mkdir()
    _, training, evaluation = workloads()
    checks.check("training entities and fixture shape profiles are disjoint",
                 not {case["goal"][1] for case in training} & {case["goal"][1] for case in evaluation}
                 and not {digest(case["shape"]) for case in training} & {digest(case["shape"]) for case in evaluation})
    with Lab(rule_path, engine) as lab:
        identity, features = profile(lab)
        table = CostTable(identity)
        calibration = []
        for index, case in enumerate(training):
            routes = ("auto", "horn") if index % 2 == 0 else ("horn", "auto")
            observed = {route: measure_one(lab, case, route, identity) for route in routes}
            require(all(exact(row, case) for row in observed.values()), "Calibration correctness disagreement")
            table.train(case, observed)
            calibration.append({"case": case["id"], "observations": observed})
        checks.check("cold policy disables forced routes when bound revision differs",
                     table.choose(evaluation[0], {**identity, "revision": "0" * 64})["route"] == "auto")
        checks.check("cold uncalibrated policy defaults to auto", CostTable(identity).choose(evaluation[0], identity)["route"] == "auto")
        rows = []
        for rep in range(ROUNDS):
            for idx, case in enumerate(evaluation):
                require(time.monotonic() < deadline, "MB6 wall cap")
                decision = table.choose(case, identity)
                arm_order = ("auto", "adaptive") if (idx + rep) % 2 == 0 else ("adaptive", "auto")
                pair = {}
                for arm in arm_order:
                    route = "auto" if arm == "auto" else decision["route"]
                    pair[arm] = measure_one(lab, case, route, identity)
                require(all(exact(item, case) for item in pair.values()), "Changed evaluation result or authority")
                rows.append({"pair": pair, "decision": decision, "repetition": rep + 1,
                             "case": case["id"], "family": case["family"]})
        checks.check("complete paired development evaluation on unchanged native snapshot",
                     len(rows) == 36 and binding(lab)[0] == identity)
    write_json(work / "calibration.local.json", calibration)
    write_json(work / "heldout.local.json", rows)
    outcomes = {}
    for label in ("all", "arithmetic", "graph", "first", "later_fresh_process"):
        scope = [item for item in rows if label == "all" or item["family"] == label
                 or (label == "first" and item["repetition"] == 1)
                 or (label == "later_fresh_process" and item["repetition"] > 1)]
        records = {arm: [item["pair"][arm] for item in scope] for arm in ("auto", "adaptive")}
        outcomes[label] = {"comparison": difference(records["auto"], records["adaptive"]), "arms": route_summary(records)}
    switches = sum(row["decision"]["route"] != "auto" for row in rows)
    observed = outcomes["all"]["comparison"]
    signal = switches > 0 and observed["p95_wall_regression"] <= .1 and (
        observed["median_wall_reduction"] >= .1 or (observed["charged_work_reduction"] or 0) >= .2)
    return {"status": "PASS", "development_tasks": 12, "repetitions": 3, "calibration_cases": len(training),
            "features": features, "policy_classes": len(table.stats), "policy": POLICY,
            "switches": switches, "target_signal": "OBSERVED" if signal else "NO_BENEFIT",
            "selection_reasons": dict(Counter(row["decision"]["reason"] for row in rows)),
            "prediction_absolute_error_ms": describe([abs(row["decision"]["predicted_wall_ms"] - row["pair"]["adaptive"]["wall_ms"])
                                                        for row in rows if row["decision"]["predicted_wall_ms"] is not None]),
            "heldout": outcomes, "calibration_regret_reported_as_production": False}


def stage_macro(engine, original, candidate, family, checks):
    shutil.copytree(original, candidate)
    predicate = "power" if family == "arithmetic" else "reach"
    goal = [predicate, "mb6_witness", "?v"] if family == "arithmetic" else ["reach", "mb6_start", "mb6_end"]
    started = time.monotonic()
    with Lab(candidate, engine) as lab:
        revision = binding(lab)[0]["revision"]
        options = lab.clues(revision, predicate)["candidates"]
        choice = next((entry for entry in options if all(atom[0] != predicate for atom in entry["macro"]["body"])), None)
        require(choice is not None, "No existing structural macro for this scoped synthetic candidate")
        preview = lab.consolidate_preview(revision, choice["id"], goal)
        host_scope = (lab.path, revision, choice["id"], preview["digest"])
        grants = {host_scope}
        require(host_scope in grants and lab.path == candidate.resolve(), "Unscoped disposable macro grant")
        grants.remove(host_scope)
        feedback = Coordinator(lab).consolidate(revision, choice["id"], goal, preview["digest"], confirm=True)
        checks.check(f"{family} disposable stage proves exact unfolding with one-use scope",
                     feedback["resolved"] and not grants and binding(lab)[0]["revision"] != revision)
        return choice["id"], millis(started)


def consolidate_policy(comparison, acquisition_ms, expected_reuse, integrity, lost_bfs):
    gain = comparison["paired_median_saving_ms"]
    qualified = comparison["n"] >= 12 and comparison["p95_wall_regression"] <= .10 and (
        comparison["median_wall_reduction"] >= .1 or (comparison["charged_work_reduction"] or 0) >= .2)
    projected = math.ceil(acquisition_ms / gain) if gain > 0 else None
    accepted = bool(integrity and qualified and projected is not None and expected_reuse >= projected)
    return {"decision": "ALLOW_DISPOSABLE" if accepted else "REJECT_COST" if integrity else "HOLD_INTEGRITY",
            "break_even_query_count": projected, "predeclared_reuse_scenario": expected_reuse,
            "native_bfs_lost": lost_bfs, "incremental_acquisition_ms": acquisition_ms}


def macro_conflict(engine, root, original, candidate, family, checks):
    observations = []
    for lane, path in (("rule", original), ("macro", candidate)):
        isolated = root / f"{family}-{lane}-conflict"
        shutil.copytree(path, isolated)
        with Lab(isolated, engine) as lab:
            if family == "graph":
                fixture_body(lab, C.fact("!reach", "mb6_start", "mb6_end"))
                goal = ["reach", "mb6_start", "mb6_end"]
            else:
                seed(lab, [["voltage", "mb6_disagree", "4"], ["voltage", "mb6_disagree", "9"]])
                goal = ["voltage", "mb6_disagree", "?v"]
            current = binding(lab)[0]
            row, _ = one(lab, goal, expected=current)
            checks.check(f"{family} {lane} preserves contradictory evidence and forbids positive acceptance",
                         row["status"] == "CONFLICT" and not row["verified"] and binding(lab)[0] == current)
            observations.append(row["status"])
    return observations


def phase_c(engine, work, original, checks, deadline):
    work.mkdir()
    _, _, holdout = workloads()
    result = {}
    initial = None
    for family in ("graph", "arithmetic"):
        candidate = work / (family + "_macro")
        macro, acquisition_ms = stage_macro(engine, original, candidate, family, checks)
        with Lab(original, engine) as plain, Lab(candidate, engine) as merged:
            left, left_features = profile(plain)
            right, right_features = profile(merged)
            initial = left
            active_plain = binding(plain)[3]
            active_merged = binding(merged)[3]
            checks.check(f"{family} staged revision contains all baseline memory plus one macro",
                         active_merged == {**active_plain, macro: active_merged[macro]}
                         and active_merged[macro]["kind"] == "macro")
            records = {f"{arm}_{route}": [] for arm in ("rule", "macro") for route in ("auto", "horn")}
            traces = {}
            for i, case in enumerate(item for item in holdout if item["family"] == family):
                require(time.monotonic() < deadline, "MB6 wall cap")
                for route in ("auto", "horn"):
                    for arm, lab, identity in (("rule", plain, left), ("macro", merged, right)):
                        row = measure_one(lab, case, route, identity, trace=True)
                        require(exact(row, case), f"{family} traced route changed answer")
                        traces.setdefault(f"{arm}_{route}", []).append(row)
                for repetition in range(ROUNDS):
                    pair = (("rule", plain, left), ("macro", merged, right))
                    if (i + repetition) % 2:
                        pair = pair[::-1]
                    for route in ("auto", "horn") if (i + repetition) % 2 == 0 else ("horn", "auto"):
                        for label, lab, identity in pair:
                            row = measure_one(lab, case, route, identity)
                            require(exact(row, case), f"{family} observed route changed answer")
                            records[f"{label}_{route}"].append(row)
            a, b = records["rule_auto"], records["macro_auto"]
            comparison = difference(a, b)
            left_trace = [item for item in traces["rule_auto"] if item["solver"] == "indexed_bfs"]
            right_trace = [item for item in traces["macro_auto"] if item["solver"] == "indexed_bfs"]
            marker = sum(any(event.get("event") == "solver_dispatch" and event.get("solver") == "indexed_bfs"
                             for event in row["events"]) for row in left_trace)
            lost = bool(left_trace and not right_trace)
            if family == "graph":
                checks.check("graph macro disables indexed BFS on matched full native histories",
                             len(left_trace) == 6 and marker == 6 and lost
                             and all(row["solver"] == "horn" for row in traces["rule_horn"] + traces["macro_horn"]
                                     + traces["macro_auto"]))
            scope_goal = next(row["goal"] for row in holdout if row["family"] == family)
            stop_a, _ = one(plain, scope_goal, budget=1, expected=left)
            stop_b, _ = one(merged, scope_goal, budget=1, expected=right)
            checks.check(f"{family} budget HOLD cannot create a verified shortcut",
                         stop_a["status"] == stop_b["status"] == "HOLD"
                         and stop_a["charged_work"] is stop_b["charged_work"] is None)
            for lab, identity in ((plain, left), (merged, right)):
                checks.deny(f"{family} unsupported goal stays rejected with {identity['revision'][:8]}",
                            lab, lambda: one(lab, ["unsupported", "mb6_witness", "?v"]), "Unsupported")
            checks.check(f"{family} compared all 18 observations with immutable revision bindings",
                         comparison["n"] == 18 and left == binding(plain)[0] and right == binding(merged)[0])
            storage = {"rule_only": measure(plain)["history_bytes"], "staged_macro": measure(merged)["history_bytes"]}
            decision = consolidate_policy(comparison, acquisition_ms, REUSES, True, lost)
            if decision["decision"] == "ALLOW_DISPOSABLE":
                target = merged.open()[0]
                authoritative = merged.query(scope_goal)
                revoke(merged, macro)
                require(macro not in binding(merged)[3], "Disposable macro revocation")
                restore(merged, target)
                require(merged.query(scope_goal)["proof"] == authoritative["proof"], "Restored macro proof changed")
            final_stage = binding(merged)[0]
            final_answer = merged.query(scope_goal)
        if decision["decision"] == "ALLOW_DISPOSABLE":
            retry_free = fresh_readback(engine, candidate, scope_goal)
            checks.check("accepted disposable macro fresh-process rebind",
                         retry_free["status"] == final_answer["status"] and retry_free["proof"] == final_answer["proof"]
                         and retry_free["identity"]["db"] == final_stage["db_sha256"])
        conflicts = macro_conflict(engine, work, original, candidate, family, checks)
        write_json(work / f"{family}-causal.local.json", {"timed": records, "traced": traces})
        result[family] = {"comparison": comparison,
                          "forced_horn_comparison": difference(records["rule_horn"], records["macro_horn"]),
                          "offline_rule_route_comparison": difference(records["rule_auto"], records["rule_horn"]),
                          "offline_macro_route_comparison": difference(records["macro_auto"], records["macro_horn"]),
                          "solver_traces": {name: dict(Counter(row["solver"] for row in items)) for name, items in traces.items()},
                          "bfs_dispatch_trace_count": marker, "policy": decision, "storage_bytes": storage,
                          "contradiction_status": conflicts,
                          "plain_features": left_features, "macro_features": right_features,
                          "arms": route_summary(records)}
    plus = {"n": 12, "p95_wall_regression": .05, "median_wall_reduction": .20,
            "charged_work_reduction": .30, "paired_median_saving_ms": 10}
    checks.check("policy rejects insufficient expected reuse and zero saving",
                 consolidate_policy(plus, 300, 29, True, False)["decision"] == "REJECT_COST"
                 and consolidate_policy({**plus, "paired_median_saving_ms": 0}, 300, 120, True, False)["decision"] == "REJECT_COST")
    checks.check("policy boundary requires a real positive denominator and no tail regression",
                 consolidate_policy(plus, 300, 30, True, False)["decision"] == "ALLOW_DISPOSABLE"
                 and consolidate_policy({**plus, "p95_wall_regression": .11}, 300, 30, True, True)["decision"] == "REJECT_COST"
                 and consolidate_policy(plus, 300, 100, False, False)["decision"] == "HOLD_INTEGRITY")
    with Lab(original, engine) as baseline:
        checks.check("consolidation gate leaves original workspace unchanged", binding(baseline)[0] == initial)
    return {"status": "PASS", "candidates": result, "original_macro_admissions": 0, "disposable_stages": len(result),
            "selected_disposable_admissions": sum(item["policy"]["decision"] == "ALLOW_DISPOSABLE" for item in result.values()),
            "thresholds": {"minimum_matched_observations": 12, "min_wall_gain": .10,
                           "min_work_gain": .20, "max_p95_regression": .10}}
