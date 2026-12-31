"""Private normalized G00 CPU projections. Structural checks cannot issue a measurement verdict."""
import argparse
import re
from pathlib import Path
from g21_workload import COLLISION, canonical, digest, need, parse, workload

ARCHIVE = "1210d24cd62458225181108ebd71fb80ae58765ff018ebd0865d6577dce6cd91"
ALPHA = "84e592f0f403a6d0b2432e655621c7347bb5bdf01a68e3dcfabb55bf58cf6453"
REVIEW = "REQUIRES_INDEPENDENT_REVIEW"


def fields(obj, names):
    need(type(obj) is dict and obj.keys() == set(names.split()), "HOLD_FIELDS")


def pin(v):
    need(type(v) is str and re.fullmatch("[a-f0-9]{64}", v), "HOLD_DIGEST")
    return v


def integer(n, minimum=0):
    need(type(n) is int and minimum <= n < 2**63, "HOLD_INTEGER")
    return n


def text(s):
    need(type(s) is str and 0 < len(s) <= 8192 and s.strip() and all(ch.isprintable() or ch in " \r\n\t" for ch in s), "HOLD_TEXT")
    return s.strip()


def check_output(task, value):
    k, target = task["id"], task["expected"]
    if k.startswith("N"):
        need(type(value) is list and len(value) == len(task["request"]), "HOLD_SLOT_COUNT")
        texts = [text(s) for s in value]
        if k in ("N1", "N2"):
            obj = parse(texts[0])
            fields(obj, "x sum")
            need(all(type(v) is int for v in obj.values()) and obj == target, "HOLD_JSON_ORACLE")
        elif k == "N3":
            need(texts == [str(i) for i in target], "HOLD_INTEGER_ORACLE")
            if task["gate"] == COLLISION:
                return COLLISION
        else:
            return REVIEW
    elif k.startswith("M"):
        required = "exact" if k == "M1" else "conflict absent"
        fields(value, required + " text")
        text(value["text"])
        for key in required.split():
            need(canonical(value[key]) == canonical(target[key]), "HOLD_MIXED_ORACLE")
        return REVIEW
    else:
        need(canonical(value) == canonical(target), "HOLD_WITNESS")
    return "ORACLE_MATCH"


def controls(p):
    fields(p, "model archive tokenizer host profile calibration oracle package_d peak_scope "
              "commit_limit job_limit disk_limit ram_floor disk_floor")
    for key in "model tokenizer host calibration oracle package_d".split():
        pin(p[key])
    need(p["archive"] == ARCHIVE and p["package_d"] != ALPHA, "HOLD_RUNTIME")
    # Initial G00 CPU profile only. Changing it needs a new, reviewed freeze.
    need(canonical(p["profile"]) == canonical(dict(device="CPU", role="Rapid", context=256, threads=2,
         max_output=64, temperature=0, seed=1, cache_prompt=False, timeout_s=120)), "HOLD_PROFILE")
    need(p["peak_scope"] == "host_commit_and_owned_tree_ws_lifetime", "HOLD_BOUNDARY")
    for key in "commit_limit job_limit disk_limit ram_floor disk_floor".split():
        integer(p[key], 1)


def resources(r, p):
    fields(r, "host_commit owned_ws job_commit ram_free_min disk_free_min disk_peak logical_read "
              "logical_write volume_match medium release cleanup")
    for k in ("host_commit", "owned_ws", "job_commit", "ram_free_min", "disk_free_min"):
        integer(r[k], 1)
    for k in ("logical_read", "logical_write", "disk_peak"):
        integer(r[k])
    need(r["medium"] == "SSD" and r["volume_match"] is True, "HOLD_VOLUME")
    need(r["release"] == "OWNED_JOB_EXIT" and r["cleanup"] is True, "HOLD_RELEASE")
    need(r["host_commit"] <= p["commit_limit"] and r["job_commit"] <= p["job_limit"]
         and r["disk_peak"] <= p["disk_limit"] and r["ram_free_min"] >= p["ram_floor"]
         and r["disk_free_min"] >= p["disk_floor"], "HOLD_RESOURCE_LIMIT")


def check_arm(row, spec, arm, policy, seen):
    fields(row, "arm block_sha256 controls_sha256 package session state_before owner resources tasks "
                "setup_ns cleanup_ns elapsed_ns")
    need(row["arm"] == arm and row["block_sha256"] == digest(spec)
         and row["controls_sha256"] == digest(policy)
         and row["package"] == (ALPHA if arm == "A" else policy["package_d"]), "HOLD_LINEAGE")
    for key in ("owner", "state_before", "session"):
        pin(row[key])
    need(row["session"] not in seen, "HOLD_SESSION_REUSE")
    seen.add(row["session"])
    resources(row["resources"], policy)
    tasks = row["tasks"]
    need(type(tasks) is list and len(tasks) == 10, "HOLD_TASK_COUNT")
    total = integer(row["setup_ns"], 1) + integer(row["cleanup_ns"], 1)
    reasons = set()
    for spec_task, t in zip(spec["tasks"], tasks):
        fields(t, "id input_sha256 output output_sha256 evidence_sha256 revision elapsed_ns "
                  "state attempts ttft_ns effect retries")
        k = spec_task["id"]
        need(t["id"] == k and t["input_sha256"] == digest(spec_task)
             and t["output_sha256"] == digest(t["output"]), "HOLD_TASK_BINDING")
        eid = pin(t["evidence_sha256"])
        need(eid not in seen, "HOLD_REPLAY")
        seen.add(eid)
        pin(t["revision"])
        need(t["effect"] == "VALIDATED" and integer(t["retries"]) == 0, "HOLD_EFFECT")
        elapsed = integer(t["elapsed_ns"], 1)
        total += elapsed
        count = integer(t["attempts"])
        need(count in ((2,) if k == "N3" else (1,) if k.startswith("N") else
                       (0,) if k.startswith("E") else (0, 1)), "HOLD_ATTEMPTS")
        need(t["state"] in (("cold", "warm") if count else ("exact",)), "HOLD_STATE")
        need(type(t["ttft_ns"]) is list and len(t["ttft_ns"]) == count and
             sum(integer(x, 1) for x in t["ttft_ns"]) <= elapsed, "HOLD_TTFT")
        reasons.add(check_output(spec_task, t["output"]))
    need(tasks[0]["revision"] == tasks[1]["revision"] != tasks[2]["revision"], "HOLD_REVISION")
    need(integer(row["elapsed_ns"], 1) >= total, "HOLD_LIFETIME")
    return reasons


def check_pair(pair, spec, policy, seen):
    need(type(pair) is list and len(pair) == 2, "HOLD_PAIR")
    order = spec["order"].replace("B", "D")
    a, d = pair if order == "AD" else reversed(pair)
    reasons = check_arm(a, spec, "A", policy, seen) | check_arm(d, spec, "D", policy, seen)
    for k in ("owner", "state_before"):
        need(a[k] == d[k], "HOLD_PRESTATE")
    for left, right in zip(a["tasks"], d["tasks"]):
        if left["id"].startswith("N"):
            need(left["state"] == right["state"], "HOLD_STATE")
    return reasons


def peak_screen(pairs):
    for k in ("host_commit", "owned_ws"):
        base, candidate = [max(row["resources"][k] for pair in pairs for row in pair if row["arm"] == arm)
                           for arm in ("A", "D")]
        need(20*(candidate-base) <= max(base, 20*64*1024**2), "HOLD_PEAK_REGRESSION")


def timing_screen(pairs):
    """Nearest-rank p95 for matched task families and comparable states only."""
    samples = {}
    for pair in pairs:
        for row in pair:
            for t in row["tasks"]:
                for metric, sample in (("lifetime", [t["elapsed_ns"]]), ("ttft", t["ttft_ns"])):
                    key = (metric, t["id"][0], t["state"])
                    samples.setdefault(key, {"A": [], "D": []})[row["arm"]].extend(sample)
    unmatched = False
    for group in samples.values():
        a, d = group["A"], group["D"]
        if len(a) != len(d):
            unmatched = True
        elif a:
            idx = (95 * len(a) - 1) // 100
            base = sorted(a)[idx]
            need(20*(sorted(d)[idx]-base) <= max(base, 20*50_000_000), "HOLD_P95")
    return "HOLD_UNMATCHED" if unmatched else "SCREENED"


def rubric_screen(pairs, scores):
    """Check arithmetic after unblinding. No attempt to infer reviewer independence."""
    if scores is None:
        return "HOLD_UNSCORED"
    need(type(scores) is dict, "HOLD_SCORES")
    totals = {"A": 0, "D": 0}
    used = set()
    for family in ("N4", "M1", "M2"):
        sums = {"A": 0, "D": 0}
        for pair in pairs:
            for row in pair:
                for t in row["tasks"]:
                    if t["id"] != family:
                        continue
                    key = t["evidence_sha256"]
                    need(key not in used, "HOLD_SCORE_REUSE")
                    used.add(key)
                    score = scores.get(key)
                    fields(score, "output_sha256 rubric critical_failure")
                    r = score["rubric"]
                    need(score["output_sha256"] == t["output_sha256"] and score["critical_failure"] is False
                         and type(r) is list and len(r) == 4 and all(integer(i) <= 2 for i in r)
                         and r[0] == 2, "HOLD_RUBRIC")
                    sums[row["arm"]] += sum(r)
        need(2*(sums["A"]-sums["D"]) <= len(pairs), "HOLD_FAMILY_SCORE")
        for arm in totals:
            totals[arm] += sums[arm]
    need(used == scores.keys() and 4*(totals["A"]-totals["D"]) <= 3*len(pairs), "HOLD_QUALITY")
    return "ARITHMETIC_ONLY"


def screen(data, trusted_controls, trusted_evidence):
    """Pins come from outside the private file. Never infer authority from a digest."""
    fields(data, "schema plan_sha256 controls pairs scores")
    plan = workload()
    need(data["schema"] == "BCE-G00-CPU-PROJECTION-1" and data["plan_sha256"] == digest(plan)
         and digest(data["controls"]) == pin(trusted_controls) and digest(data) == pin(trusted_evidence),
         "HOLD_INTEGRITY")
    controls(data["controls"])
    pairs = data["pairs"]
    need(type(pairs) is list and len(pairs) == 24, "HOLD_INCOMPLETE")
    seen, reasons = set(), set()
    for pair, spec in zip(pairs, plan["evaluation"]):
        reasons.update(check_pair(pair, spec, data["controls"], seen))
    peak_screen(pairs)
    need(COLLISION in reasons and REVIEW in reasons, "HOLD_GATE_DRIFT")
    return dict(structure="VALIDATED_STRUCTURE", contract=COLLISION, quality=REVIEW,
                p95=timing_screen(pairs), rubric=rubric_screen(pairs, data["scores"]),
                calibration="UNVERIFIED", authority="UNVERIFIED", qualification="HOLD")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("private_file", type=Path)
    cli.add_argument("controls_digest")
    cli.add_argument("projection_digest")
    args = cli.parse_args()
    try:
        with args.private_file.open("rb") as stream:
            report = screen(parse(stream.read(16_777_217)), args.controls_digest, args.projection_digest)
        print(canonical(report).decode())
    except (OSError, ValueError, RecursionError, TypeError, OverflowError):
        print('{"qualification":"HOLD","structure":"INVALID_OR_INCOMPLETE"}')
    raise SystemExit(2)  # v1 cannot qualify even a structurally sound projection
