"""Approved prospective v1.1 delta. No change to v1 or inference authority."""
import argparse
import json
from collections import Counter

import g21_workload as v1
import g21_evidence as checks
from g21_workload import need, digest

PARENT = "5601256c8a5da90a98ebb9fcd4450bedb7a5bea900dc5bfbeef62a31e38a644b"


def workload():
    plan = v1.workload()
    need(digest(plan) == PARENT, "HOLD_PARENT_DRIFT")
    row, = [b for b in plan["evaluation"] if b["b"] == 3]
    task = row["tasks"][6]
    need(task["id"] == "N3" and task["gate"] == v1.COLLISION
         and task["request"] == [v1.PREFIX + "13"] * 2 and task["expected"] == [13, 13],
         "HOLD_N3_SOURCE")
    task["request"][1] = v1.PREFIX + "14"
    task["expected"][1] = 14
    task.update(request_sha256=digest(task["request"]), gate="GENERATED")
    plan.update(schema="BCE-G00-INPUTS-1.1", parent_sha256=PARENT)
    return plan


def summary(plan):
    need(v1.canonical(plan) == v1.canonical(workload()), "HOLD_INPUT_DRIFT")
    rows = plan["evaluation"]
    tasks = [t for row in rows for t in row["tasks"]]
    return dict(schema="BCE-G00-PLAN-RECEIPT-1.1", baseline=v1.BASELINE, parent_sha256=PARENT,
                seed=plan["seed"], plan_sha256=digest(plan), changed_slot=[3, "N3", 2],
                calibration=[digest(row) for row in plan["calibration"]],
                evaluation=[dict(b=row["b"], order=row["order"], sha256=digest(row)) for row in rows],
                per_arm=dict(transactions=len(tasks), classes=dict(Counter(t["id"][0] for t in tasks)),
                             neural_slots=sum(len(t["request"]) for t in tasks if t["id"][0] == "N")),
                structure="VALIDATED_STRUCTURE", tokenizer="HOLD", independent_review="NOT_RUN",
                measurements="NOT_RUN", valid_pairs=0, qualification="HOLD")


def screen(data, control_pin, evidence_pin):
    checks.fields(data, "schema plan_sha256 controls pairs scores")
    plan = workload()
    need(data["schema"] == "BCE-G00-CPU-PROJECTION-1.1" and data["plan_sha256"] == digest(plan)
         and digest(data["controls"]) == checks.pin(control_pin)
         and digest(data) == checks.pin(evidence_pin), "HOLD_INTEGRITY")
    checks.controls(data["controls"])
    pairs = data["pairs"]
    need(type(pairs) is list and len(pairs) == 24, "HOLD_INCOMPLETE")
    seen, reasons = set(), set()
    for pair, spec in zip(pairs, plan["evaluation"]):
        reasons.update(checks.check_pair(pair, spec, data["controls"], seen))
    checks.peak_screen(pairs)
    need(reasons == {"ORACLE_MATCH", checks.REVIEW}, "HOLD_GATE_DRIFT")
    return dict(structure="VALIDATED_STRUCTURE", quality=checks.REVIEW, tokenizer="HOLD",
                p95=checks.timing_screen(pairs), rubric=checks.rubric_screen(pairs, data["scores"]),
                calibration="UNVERIFIED", authority="UNVERIFIED", qualification="HOLD")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--full", action="store_true")
    args = cli.parse_args()
    plan = workload()
    print(v1.canonical(plan).decode() if args.full else json.dumps(summary(plan), sort_keys=True, indent=2))
