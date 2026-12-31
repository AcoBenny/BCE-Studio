"""Generate G00 v1 inputs and structural expectations offline. Never dispatch."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random

BASELINE = "e05df0e5d4c16a0a0733cd1dfbd0d18278d70a35"
CONTRACT = Path(__file__).resolve().parents[2] / "docs/nexus-x10/G00_BASELINE_CONTRACT.md"
SEED = 20261228
IDS = "E1 E2 E3 E4 N1 N2 N3 N4 M1 M2".split()
COLLISION = "HOLD_CONTRACT_COLLISION"
PREFIX = ("Read the following synthetic record. The field key is authoritative. "
          "Respond only with its integer value. Record: key=")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=True, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("ascii")


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def unique(pairs):
    out = dict(pairs)
    need(len(out) == len(pairs), "HOLD_DUPLICATE_KEY")
    return out


def parse(raw):
    need(type(raw) in (str, bytes) and 0 < len(raw) <= 16_777_216, "HOLD_JSON_SIZE")
    try:
        return json.loads(raw.decode("utf8") if isinstance(raw, bytes) else raw,
                          object_pairs_hook=unique, parse_constant=lambda _: need(False, "HOLD_NUMBER"))
    except (ValueError, RecursionError):
        raise ValueError("HOLD_JSON") from None


def verify_contract():
    raw = CONTRACT.read_bytes()
    blob = b"blob %d\0" % len(raw) + raw
    need(hashlib.sha1(blob).hexdigest() == BASELINE, "HOLD_CONTRACT_BLOB")


def block(b):
    need(type(b) is int and (0 <= b < 24 or 100 <= b <= 105), "HOLD_BLOCK")
    a, c = b + 10, 2 * b + 7
    ns = f"X_{b}"
    fact = f"key{a}"
    primary, other = ns + ".primary", ns + ".other"
    support = [dict(source=primary, sign=1, revision=1)]
    conflict = [dict(source=primary, sign=-1, revision=2), dict(source=other, sign=1, revision=1)]
    # The G06 positive input is one. Rotate by b then by one to reach (b+1+1)%8.
    # This is a demand template. Only the current FCR reference can bind it.
    def demand(key):
        return dict(schema="BCE-GENESIS-G06-DEMAND-1", family="fcr015-state8-evidence",
                    goal="result", budget=1000, bindings=[dict(input="input", seeds=["root"], fact=key)],
                    operators=dict(rotate=[(i+b) % 8 for i in range(8)], step=[(i+1) % 8 for i in range(8)]),
                    rules=[dict(id="step1", input="input", output="mid", operators=["rotate"]),
                           dict(id="step2", input="mid", output="result", operators=["step"]),
                           dict(id="alternative", input="input", output="result", operators=["rotate", "step"])])
    def packet(signed):
        return dict(nodes=["root", "leaf", "alternate"], edges=[["root", "leaf"], ["root", "alternate"]],
                    facts=[dict(node=n, fact=fact, **signed[i % len(signed)])
                           for i, n in enumerate(("leaf", "alternate"))])
    success = dict(status="OK", value=(b % 8 + 1 + 1) % 8, origins=support,
                   producers=["alternative", "step2"], witness=[1, (b+1) % 8, (b+2) % 8])
    dispute = dict(status="CONFLICT", origins=conflict)
    missing = dict(status="UNKNOWN", fact="missing")
    n1 = f"Return exactly the JSON object with fields x and sum. x is {a}; sum is {a} plus {c}."
    tasks = []

    def add(key, request, oracle, mutation=None):
        tasks.append(dict(id=key, request=request, request_sha256=digest(request), expected=oracle,
                          transition=mutation, gate=COLLISION if key == "N3" and a == c else "GENERATED"))

    add("E1", demand(fact), success, dict(import_initial=packet(support)))
    add("E2", demand(fact), success)
    add("E3", demand(fact), dispute, dict(replace_and_append=packet(conflict), restore_after_query=True))
    add("E4", demand("missing"), missing)
    for name in ("N1", "N2"):
        add(name, [n1], dict(x=a, sum=a+c))
    add("N3", [PREFIX+str(a), PREFIX+str(c)], [a, c])
    add("N4", [f"In one sentence explain why dividing a positive number by itself gives one. "
               f"No other claims. Number: {a}."], "REQUIRES_INDEPENDENT_REVIEW")
    add("M1", dict(exact=demand(fact), instruction="Explain the witnessed state8 value in at most one sentence."),
        dict(exact=success, review=True))
    add("M2", dict(sources=["E3", "E4"], instruction="Summarize both signed sources without resolution "
                  "and state the absence of knowledge of the missing fact."),
        dict(conflict=dispute, absent=missing, review=True))
    return dict(b=b, namespace=ns, order="BA" if b % 2 else "AB", tasks=tasks)


def workload():
    verify_contract()
    rng = random.Random(SEED)
    order = []
    for even in range(0, 24, 2):
        pair = [even, even+1]
        rng.shuffle(pair)
        order.extend(pair)
    return dict(schema="BCE-G00-INPUTS-1", baseline=BASELINE, seed=SEED, arms={"A":"A", "B":"D"},
                calibration=[block(b) for b in range(100, 106)], evaluation=[block(b) for b in order])


def summary(plan):
    need(canonical(plan) == canonical(workload()), "HOLD_INPUT_DRIFT")
    rows = plan["evaluation"]
    tasks = [t for row in rows for t in row["tasks"]]
    return dict(schema="BCE-G00-PLAN-RECEIPT-1", baseline=BASELINE, seed=SEED,
                plan_sha256=digest(plan), calibration=[digest(row) for row in plan["calibration"]],
                evaluation=[dict(b=row["b"], order=row["order"], sha256=digest(row)) for row in rows],
                per_arm=dict(transactions=len(tasks), classes=dict(Counter(t["id"][0] for t in tasks)),
                             neural_slots=sum(len(t["request"]) for t in tasks if t["id"][0] == "N")),
                collisions=[[r["b"], t["id"]] for r in rows for t in r["tasks"] if t["gate"] == COLLISION],
                structure="VALIDATED_STRUCTURE", admission=COLLISION, adapter="UNBOUND",
                independent_review="NOT_RUN", measurements="NOT_RUN", valid_pairs=0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--full", action="store_true", help="emit deterministic inputs, never answers from a model")
    args = cli.parse_args()
    plan = workload()
    receipt = summary(plan)
    print(canonical(plan).decode() if args.full else json.dumps(receipt, sort_keys=True, indent=2))
