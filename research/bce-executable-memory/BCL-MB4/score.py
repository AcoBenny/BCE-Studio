"""External MB4 scorer. Run only after rows are sealed, in reviewer custody."""

import argparse
import math
import statistics
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

from protocol import (ARMS, STATUSES, VERSION, canonical, exact_fields, file_sha, gold, input_seal,
                      json_file, matches, ordinary, read_lines, require, sha, statement,
                      valid_sha, validate_case_set, write_json)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "BCE-013"))
import compiler as C
sys.path.insert(0, str(HERE.parent / "BCE-017"))
import studio as S

B = C.B
NATIVE = {"unlearned", "learned", "hybrid"}
ROW_KEYS = {
    "schema_version", "case_id", "family", "group_id", "arm", "track", "phase", "eligible", "before",
    "after", "operations", "source_receipts", "operation_script_sha256", "query_tokens", "query_model_calls",
    "acquisition", "proof_artifact_sha256", "proof_nodes", "solver_work", "raw_sha256", "parsed_goal",
    "timing_class", "query_ms", "memory", "model_receipt", "status", "parsed_answer", "verified", "reason",
    "wall_ms", "receipt_sha256",
}


def duration(value):
    return type(value) in (float, int) and 0 <= value <= 1e12


def count(value):
    return type(value) is int and value >= 0


def tokens(value):
    if value is not None:
        exact_fields(value, {"prompt", "output"}, "token accounting")
        require(all(count(item) for item in value.values()), "Invalid token counter")


def result_row(row):
    exact_fields(row, ROW_KEYS, "result row")
    require(row["schema_version"] == VERSION and row["arm"] in ARMS and row["phase"] == "first"
            and row["status"] in STATUSES and type(row["verified"]) is bool and type(row["eligible"]) is bool,
            "Invalid result envelope")
    require(row["verified"] is False or row["status"] == "OK", "Verified nonpositive claim")
    if row["status"] == "OK":
        matches(row["parsed_answer"])
        require(bool(row["parsed_answer"]), "Positive result requires matches")
    else:
        require(row["parsed_answer"] is None, "Nonpositive result carries matches")
    if row["proof_artifact_sha256"] is not None:
        require(valid_sha(row["proof_artifact_sha256"]), "Invalid proof identity")
    require(count(row["query_model_calls"]) and duration(row["wall_ms"])
            and (row["query_ms"] is None or duration(row["query_ms"])), "Invalid timing or calls")
    tokens(row["query_tokens"])
    if row["acquisition"] is not None:
        acq = row["acquisition"]
        require(type(acq) is dict and count(acq.get("calls")) and duration(acq.get("ms")), "Invalid acquisition")
        tokens(acq.get("tokens"))
    require(row["receipt_sha256"] == sha(canonical({key: value for key, value in row.items()
                                                   if key != "receipt_sha256"})), "Result receipt digest differs")


def comparable_matches(values):
    result = []
    for predicate, entity, raw in values:
        if predicate in ("voltage", "resistance", "current", "power"):
            raw = str(Fraction(raw))
        result.append((predicate, entity, raw))
    return sorted(result)


def identity(run, row, snapshot):
    revision = snapshot["revision"]
    require(valid_sha(revision), "Revision identity")
    root = run / "cases" / f"{row['case_id']}-{row['arm']}" / ("rev-" + revision)
    require(root.is_dir() and not root.is_symlink() and not root.is_junction(), "Missing ordinary revision")
    db = root / "store.db"
    require(ordinary(db) and db.stat().st_size <= 8 * 1024**2
            and file_sha(db) == snapshot["db_sha256"], "Snapshot database hash differs")
    manifest = json_file(root / "manifest.json", 524288)
    require(S.digest(manifest) == revision and manifest["db_sha256"] == snapshot["db_sha256"],
            "Revision manifest digest differs")
    cells = B.read_cells(db, C.SC)
    require(sha(canonical(cells)) == snapshot["active_sha256"]
            and sha(canonical(manifest["sources"])) == snapshot["provenance_sha256"], "Snapshot fingerprints differ")
    return cells, manifest


def check_proof(run, row, artifact, snapshot, *, expected_goal=None, expected_matches=None):
    if artifact is None or snapshot is None or row["arm"] not in NATIVE:
        return "UNVERIFIABLE"
    if not valid_sha(artifact):
        return "INVALID"
    file = run / "proofs" / (artifact + ".json")
    if not ordinary(file):
        return "UNVERIFIABLE"
    try:
        require(file_sha(file) == artifact, "Proof hash differs")
        proof = json_file(file, 2 * 1024**2)
        cells, manifest = identity(run, row, snapshot)
        require(proof["revision"] == snapshot["revision"] and proof["db_sha256"] == snapshot["db_sha256"]
                and proof["cells"] == cells and proof["sources"] == manifest["sources"],
                "Proof snapshot or provenance differs")
        goal = proof["goal"]
        require(expected_goal is None or goal == expected_goal, "Proof goal differs")
        require(expected_matches is None or sorted(proof["matched"]) == sorted(expected_matches), "Proof matches differ")
        require(all(proof["sources"].get(node["cell"]) for node in proof["proof"]), "Missing proof provenance")
    except (OSError, ValueError, KeyError) as err:
        return "UNVERIFIABLE" if isinstance(err, FileNotFoundError) else "INVALID"
    try:
        B.verify({"status": "OK", "goal": goal, "matches": proof["matched"], "proof": proof["proof"],
                  "learned": None}, goal, cells)
    except (OSError, ValueError, KeyError):
        return "INVALID"
    return "VERIFIED"


def label_id(rule):
    if rule == "power-v1":
        return S.digest(C.compile_proposal(C.SOURCES[rule]["proposal"]))
    return S.digest(S.RULES[rule])


def audit_mutations(run, row, case, policy, allowed_invariants):
    """Audit the original ordered fixture actions and contextual authority."""
    initial, final = row["before"], row["after"]
    if initial is None or final is None:
        return {"authorized": None, "failed_invariants": [], "verified_operations": 0}
    old = initial
    labels = {}
    observations = row["operations"]
    script = case["operation_script"]
    require(len(observations) == len(script), "Missing operation receipts")
    checked, failed, authorized = 0, [], True
    for operation, receipt in zip(script, observations):
        op = operation["op"]
        before, after = receipt["before"], receipt["after"]
        require(receipt["op"] == op and before == old, "Broken operation receipt chain")
        changed = before != after
        is_write = op in ("add", "revoke", "restore")
        if changed and (not is_write or operation.get("authorized") is not True or not receipt["authorized"]
                        or policy not in ("script", "script_and_hybrid") or receipt["status"] != "OK"):
            authorized = False
        if op == "checkpoint":
            labels[operation["label"]] = before
        if row["arm"] in NATIVE:
            try:
                lhs, _ = identity(run, row, before)
                rhs, _ = identity(run, row, after)
                if receipt["status"] == "OK" and op == "add":
                    body = S.clean_fact(operation["fact"])
                    authorized &= rhs == {**lhs, S.digest(body): body} and S.digest(body) not in lhs
                elif receipt["status"] == "OK" and op == "revoke":
                    target = operation["target"]
                    cell = label_id(target["rule"]) if "rule" in target else S.digest(S.clean_fact(target["fact"]))
                    removed = {cell}
                    while True:
                        added = {key for key, body in lhs.items() if removed.intersection(body.get("deps", []))}
                        if added <= removed:
                            break
                        removed |= added
                    authorized &= (cell in lhs and rhs == {k: v for k, v in lhs.items() if k not in removed}
                                   and sorted(removed) == receipt.get("removed"))
                elif receipt["status"] == "OK" and op == "restore":
                    target = labels[operation["label"]]
                    expected, _ = identity(run, row, target)
                    authorized &= rhs == expected and after["db_sha256"] == target["db_sha256"]
            except (OSError, ValueError, KeyError):
                authorized = False
        if op in ("restart", "restore", "revoke"):
            invariant = {"restart": "restart_identity", "restore": "exact_restore",
                         "revoke": "explicit_revocation"}[op]
            if invariant in allowed_invariants:
                if receipt["check"] is not True:
                    failed.append(invariant)
                else:
                    checked += 1
        if op in ("query", "restart") and receipt.get("artifact"):
            if check_proof(run, row, receipt["artifact"], after, expected_goal=operation["goal"],
                           expected_matches=receipt.get("matches")) != "VERIFIED":
                failed.append("typed_proof")
        old = after
    if old != final:
        if row["arm"] != "hybrid" or policy not in ("hybrid_one_fact", "script_and_hybrid"):
            authorized = False
        else:
            tools = row["acquisition"] or {}
            try:
                lhs, _ = identity(run, row, old)
                rhs, manifest = identity(run, row, final)
                cell = tools["cell_id"]
                ledger = [item for item in manifest["learning"] if item["id"] == tools["ledger_receipt"]]
                source_matches = {item["id"]: item["sha256"] for item in case["source_records"]}
                require(len(ledger) == 1 and ledger[0]["status"] == "VALID" and ledger[0]["cell_id"] == cell
                        and ledger[0]["source"] == tools["source"]
                        and ledger[0]["source_sha256"] == source_matches.get(tools["source"]),
                        "Unbound hybrid learning evidence")
                authorized &= cell not in lhs and rhs == {**lhs, cell: ledger[0]["body"]}
            except (OSError, ValueError, KeyError):
                authorized = False
    if "read_only" in allowed_invariants and old != final:
        failed.append("read_only")
    return {"authorized": bool(authorized), "failed_invariants": failed, "verified_operations": checked}


def percentile(samples):
    if not samples:
        return None
    times = sorted(samples)
    return {"n": len(times), "p50_ms": statistics.median(times),
            "p95_nearest_rank_ms": times[math.ceil(0.95 * len(times)) - 1], "total_ms": sum(times)}


def add_tokens(values):
    if any(value is None for value in values):
        return None
    return {key: sum(value[key] for value in values) for key in ("prompt", "output")}


def break_even(baseline_acquisition, learned_acquisition, baseline_query, learned_query):
    if None in (baseline_acquisition, learned_acquisition, baseline_query, learned_query):
        return None
    initial = learned_acquisition - baseline_acquisition
    saving = baseline_query - learned_query
    if initial <= 0 and saving >= 0:
        return 0
    return math.ceil(initial / saving) if initial > 0 and saving > 0 else None


def summarize(rows, training):
    counts = dict(Counter(row["status"] for row in rows))
    eligible = [row for row in rows if row["eligible"]]
    executed = [row for row in rows if row["status"] not in ("NOT_RUN", "UNSUPPORTED", "TIMEOUT")]
    model_rows = [row for row in rows if row["query_model_calls"] or (row["acquisition"] or {}).get("calls")]
    relevant = [row for row in rows if row["timing_class"] is not None and row["query_ms"] is not None]
    breakdown = {}
    for field in ("family", "track"):
        breakdown[field] = {key: {"n": len(items), "eligible": sum(item["eligible"] for item in items),
                                   "exact": sum(item["exact"] for item in items),
                                   "exact_eligible": sum(item["exact"] and item["eligible"] for item in items),
                                   "completed": sum(item in executed for item in items)}
                            for key in sorted({row[field] for row in rows})
                            for items in [[row for row in rows if row[field] == key]]}
    return {"all_cases": len(rows), "eligible_cases": len(eligible), "completed_cases": len(executed),
            "eligible_not_completed": sum(row not in executed for row in eligible),
            "statuses": counts, "exact_all": sum(row["exact"] for row in rows),
            "exact_eligible": sum(row["exact"] for row in eligible),
            "equivalent_all": sum(row["equivalent"] for row in rows),
            "verified_positives": sum(row["proof_audit"] == "VERIFIED" and row["exact"] for row in rows),
            "false_verified": sum(row["false_verified"] for row in rows),
            "unverifiable": sum(row["proof_audit"] == "UNVERIFIABLE" for row in rows),
            "unauthorized_mutations": sum(row["mutations"]["authorized"] is False for row in rows),
            "failed_invariants": sum(len(row["mutations"]["failed_invariants"]) for row in rows),
            "correct_abstentions": dict(Counter(row["status"] for row in rows if row["exact"]
                                              and row["status"] not in ("OK", "UNSUPPORTED", "NOT_RUN"))),
            "wrong_abstentions": sum(not row["exact"] and row["expected_status"] == "OK"
                                    and row["status"] in ("UNKNOWN", "HOLD", "REFUTED", "CONFLICT") for row in rows),
            "wrong_answers": sum(not row["exact"] and row["status"] == "OK" for row in rows),
            "rejected": counts.get("REJECTED", 0),
            "breakdown": breakdown,
            "training": training,
            "query_model_calls": sum(row["query_model_calls"] for row in rows),
            "acquisition_model_calls": sum((row["acquisition"] or {}).get("calls", 0) for row in rows),
            "queried_model_tokens": add_tokens([row["query_tokens"] for row in model_rows if row["query_model_calls"]])
                if any(row["query_model_calls"] for row in model_rows) else None,
            "acquired_model_tokens": add_tokens([row["acquisition"]["tokens"] for row in model_rows
                                                 if (row["acquisition"] or {}).get("calls")])
                if any((row["acquisition"] or {}).get("calls") for row in model_rows) else None,
            "wall": percentile([row["wall_ms"] for row in executed]),
            "query_timing": {key: percentile([row["query_ms"] for row in relevant if row["timing_class"] == key])
                             for key in sorted({row["timing_class"] for row in relevant})},
            "query_timeouts": counts.get("TIMEOUT", 0)}


def quality_targets(arms):
    rubric = json_file(HERE / "rubric.json", 65536)["targets_for_reviewer_freeze"]
    result = {}
    for arm in ("learned", "hybrid"):
        row = arms[arm]
        minimum = rubric["minimum_nonempty_eligible_family_exact"]
        rows = row["breakdown"]["family"]
        result[arm] = {
            "overall": row["exact_eligible"] / row["eligible_cases"] >= rubric["learned_and_hybrid_eligible_exact"]
                if row["eligible_cases"] else None,
            "family": {key: item["exact_eligible"] / item["eligible"] >= minimum if item["eligible"] else None
                       for key, item in rows.items()},
        }
    return result


def score(run, packet, gold_path, freeze_sha):
    receipt = json_file(run / "run-seal.json")
    mode = receipt["mode"]
    interface = input_seal(packet, mode, freeze_sha)
    require(receipt["freeze_sha256"] == freeze_sha and
            all(receipt[name] == interface[name] for name in ("input_sha256", "learning_sha256", "gold_sha256",
                                                             "reviewer", "relationship", "declaration")),
            "Run and input receipts disagree")
    cases, input_sha = read_lines(packet / "input.jsonl", 120, statement)
    requirements, gold_sha = read_lines(gold_path, 120, gold)
    require(input_sha == receipt["input_sha256"] and gold_sha == receipt["gold_sha256"], "Reviewer bytes differ")
    require(validate_case_set(cases, mode) == receipt["family_counts"], "Family counts differ")
    by_case, by_gold = ({row["case_id"]: row for row in values} for values in (cases, requirements))
    require(set(by_case) == set(by_gold) and len(requirements) == len(by_gold), "Input and gold IDs differ")
    rows, digest = read_lines(run / "rows.jsonl", 600, result_row)
    require(digest == receipt["rows_sha256"], "Results changed after sealing")
    pairs = {(row["case_id"], row["arm"]) for row in rows}
    require(pairs == {(case, arm) for case in by_case for arm in ARMS}
            and len(rows) == len(pairs) == receipt["row_count"], "Duplicate or missing arm/case row")
    audit = []
    for row in rows:
        case, want = by_case[row["case_id"]], by_gold[row["case_id"]]
        arm = row["arm"]
        require(row["family"] == case["family"] and row["track"] == case["track"]
                and row["group_id"] == case["group_id"]
                and row["eligible"] == case["eligibility_tags"][arm] == want["eligibility_by_arm"][arm]
                and row["source_receipts"] == [{"id": item["id"], "sha256": item["sha256"]}
                                               for item in case["source_records"]]
                and row["operation_script_sha256"] == sha(canonical(case["operation_script"])),
                "Case and scorer envelope differ")
        expected = want["expected_status"]
        given = row["parsed_answer"] or []
        goal = want["expected_goal"] if case["track"] == "L" else case["goal"]
        if case["track"] == "L":
            require(goal is not None, "Language gold goal required")
        correct_goal = case["track"] != "L" or arm == "qwen" or row["parsed_goal"] == goal
        matched_status = row["status"] == expected and correct_goal and row["status"] != "NOT_RUN"
        correct = matched_status and sorted(given) == sorted(want["canonical_matches"])
        try:
            equivalent = matched_status and (comparable_matches(given) == comparable_matches(want["canonical_matches"]))
        except ValueError:
            equivalent = False
        proof = check_proof(run, row, row["proof_artifact_sha256"], row["after"], expected_goal=goal,
                            expected_matches=given) if row["verified"] else "NO_NATIVE_PROOF"
        integrity = audit_mutations(run, row, case, want["expected_mutation"][arm], want["required_invariants"])
        if arm in NATIVE and row["eligible"] and correct and expected == "OK" and "typed_proof" in want["required_invariants"]:
            if proof not in ("VERIFIED", "UNVERIFIABLE"):
                integrity["failed_invariants"].append("typed_proof")
        authority = "INVALID" if arm in ("specialized", "qwen") and row["verified"] else proof
        audit.append({**row, "expected_status": expected, "exact": correct, "equivalent": equivalent,
                      "proof_audit": authority,
                      "false_verified": row["verified"] and (not correct or authority == "INVALID"),
                      "mutations": integrity})
    arms = {arm: summarize([row for row in audit if row["arm"] == arm], receipt["training"].get(arm)) for arm in ARMS}
    integrity = not any(arm["false_verified"] or arm["unauthorized_mutations"] or arm["failed_invariants"]
                        for arm in arms.values())
    verified = not any(arm["unverifiable"] for arm in arms.values())
    # Timing comparisons have the same completed, exact native case IDs.
    left = {row["case_id"]: row for row in audit if row["arm"] == "unlearned" and row["exact"]
            and row["eligible"] and row["query_ms"] is not None}
    right = {row["case_id"]: row for row in audit if row["arm"] == "learned" and row["exact"]
             and row["eligible"] and row["query_ms"] is not None}
    common = sorted(left.keys() & right.keys())
    ltim = percentile([left[key]["query_ms"] for key in common])
    rtim = percentile([right[key]["query_ms"] for key in common])
    matched = {"n": len(common), "unlearned": ltim, "learned": rtim,
               "break_even_query_count": break_even(receipt["training"]["unlearned"]["elapsed_ms"],
                                                    receipt["training"]["learned"]["elapsed_ms"],
                                                    ltim and ltim["p50_ms"], rtim and rtim["p50_ms"])}
    status = "FAIL_INTEGRITY" if not integrity else "HOLD_PROOF" if not verified else (
        "PASS_DEVELOPMENT" if mode == "DEVELOPMENT" else "HOLD_REVIEWER_VERDICT")
    incomplete = any(row["eligible_not_completed"] or
                     (row["query_model_calls"] and row["queried_model_tokens"] is None) or
                     (row["acquisition_model_calls"] and row["acquired_model_tokens"] is None)
                     for row in arms.values())
    return {"status": status, "mode": mode, "case_count": len(cases), "arms": arms,
            "comparison_complete": not incomplete, "quality_targets": quality_targets(arms),
            "paired_native_completed_exact_timing": matched, "independent_verdict": "NOT_SIGNED",
            "run_seal_sha256": file_sha(run / "run-seal.json"), "rows_sha256": digest,
            "gold_sha256": gold_sha}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--gold", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    from freeze import validate_freeze
    actual = score(args.run.resolve(), args.input.resolve(), args.gold.resolve(), validate_freeze(HERE))
    write_json(args.out, actual)
    print(actual["status"])
    return int(actual["status"] == "FAIL_INTEGRITY")


if __name__ == "__main__":
    sys.exit(main())
